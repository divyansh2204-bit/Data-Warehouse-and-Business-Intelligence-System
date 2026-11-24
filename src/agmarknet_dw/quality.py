"""Data-quality framework: declarative checks over the warehouse, stored in audit.dq_* and
rendered to results/DATA_QUALITY_REPORT.md.

Each check yields an observed value and a status:
  severity 'error'   -> status 'fail' when the expectation is violated
  severity 'warning' -> status 'warn' when the expectation is violated
  severity 'info'    -> always 'pass' (informational metric)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.engine import Connection, Engine

from .config import load_config
from .loaders import RI_CHECKS

log = logging.getLogger(__name__)


@dataclass
class CheckResult:
    check_id: str
    category: str
    description: str
    severity: str
    status: str
    observed_value: float | None
    expected: str
    details: str = ""


def _scalar(conn: Connection, sql: str, **params):
    return conn.execute(sa.text(sql), params).scalar()


def _result(check_id, category, description, severity, observed, ok: bool, expected, details="") -> CheckResult:
    if severity == "info":
        status = "pass"
    else:
        status = "pass" if ok else ("fail" if severity == "error" else "warn")
    obs = None if observed is None else float(observed)
    return CheckResult(check_id, category, description, severity, status, obs, expected, details)


def _zero(check_id, category, description, conn, sql, severity="error", details_sql=None) -> CheckResult:
    v = _scalar(conn, sql) or 0
    details = ""
    if v and details_sql:
        rows = conn.execute(sa.text(details_sql)).fetchall()
        details = "; ".join(", ".join(str(x) for x in r) for r in rows[:10])
    return _result(check_id, category, description, severity, v, v == 0, "0", details)


# --------------------------------------------------------------------------- checks
def check_uniqueness(conn: Connection) -> list[CheckResult]:
    out = [_zero("UNQ_FACT_GRAIN", "Uniqueness",
                 "No duplicate fact rows at the grain (date, market, commodity, variety, grade)", conn,
                 RI_CHECKS["fact_duplicate_grain"])]
    pks = {
        "dw.fact_market_prices": "price_fact_id", "dw.dim_date": "date_key", "dw.dim_market": "market_id",
        "dw.dim_commodity": "commodity_id", "dw.dim_variety": "variety_id", "dw.dim_grade": "grade_id",
    }
    for table, pk in pks.items():
        out.append(_zero(f"UNQ_PK_{table.split('.')[1].upper()}", "Uniqueness",
                         f"Primary key {table}.{pk} is unique and not null", conn,
                         f"SELECT count(*) - count(DISTINCT {pk}) + count(*) FILTER (WHERE {pk} IS NULL) FROM {table}"))
    nks = {
        "dw.dim_market": "(state, district, market_name)", "dw.dim_commodity": "commodity_code",
        "dw.dim_variety": "variety_name", "dw.dim_grade": "grade_name", "dw.dim_date": "full_date",
    }
    for table, nk in nks.items():
        out.append(_zero(f"UNQ_NK_{table.split('.')[1].upper()}", "Uniqueness",
                         f"Natural key {nk} of {table} is unique", conn,
                         f"SELECT count(*) - count(DISTINCT {nk}) FROM {table}"))
    out.append(_zero("UNQ_COMMODITY_NAME", "Uniqueness",
                     "Each commodity code maps to exactly one standardised name (and vice versa)", conn,
                     "SELECT count(*) FROM (SELECT commodity_name FROM dw.dim_commodity GROUP BY 1 HAVING count(*) > 1) x",
                     severity="warning",
                     details_sql="SELECT commodity_name, string_agg(commodity_code::text, ',') FROM dw.dim_commodity GROUP BY 1 HAVING count(*) > 1"))
    return out


def check_nulls(conn: Connection) -> list[CheckResult]:
    out = []
    fact_cols = ["date_key", "market_id", "commodity_id", "variety_id", "grade_id", "min_price", "max_price",
                 "modal_price", "source_file_id", "raw_id", "run_id"]
    expr = " + ".join(f"count(*) FILTER (WHERE {c} IS NULL)" for c in fact_cols)
    out.append(_zero("NULL_FACT_REQUIRED", "Completeness", "No NULLs in required fact columns", conn,
                     f"SELECT {expr} FROM dw.fact_market_prices"))
    dims = {"dw.dim_market": ["market_name", "district", "state"],
            "dw.dim_commodity": ["commodity_name", "commodity_group", "price_unit"],
            "dw.dim_variety": ["variety_name"], "dw.dim_grade": ["grade_name", "grade_description"]}
    for table, cols in dims.items():
        expr = " + ".join(f"count(*) FILTER (WHERE {c} IS NULL OR btrim({c}::text) = '')" for c in cols)
        out.append(_zero(f"NULL_{table.split('.')[1].upper()}", "Completeness",
                         f"No NULL/blank descriptive attributes in {table} ({', '.join(cols)})", conn,
                         f"SELECT {expr} FROM {table}"))
    out.append(_result("NULL_UNKNOWN_LABELS", "Completeness",
                       "Fact rows whose variety or grade was blank in the source (labelled 'Unknown')", "info",
                       _scalar(conn, """SELECT count(*) FROM dw.fact_market_prices f JOIN dw.dim_variety v USING (variety_id)
                                        JOIN dw.dim_grade g USING (grade_id)
                                        WHERE v.variety_name = 'Unknown' OR g.grade_name = 'Unknown'"""),
                       True, "informational"))
    generic = _scalar(conn, """SELECT round(avg((v.variety_name = 'Other')::int) * 100, 1)
                               FROM dw.fact_market_prices f JOIN dw.dim_variety v USING (variety_id)""")
    out.append(_result("NULL_VARIETY_OTHER_PCT", "Completeness",
                       "Share of fact rows with the generic variety 'Other' (%)", "info", generic, True, "informational"))
    return out


def check_validity(conn: Connection, cfg: dict) -> list[CheckResult]:
    min_date = cfg["cleaning"]["min_valid_date"]
    out = [
        _zero("VAL_DATE_RANGE", "Validity", f"Fact dates fall between {min_date} and today", conn,
              f"""SELECT count(*) FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)
                  WHERE d.full_date < DATE '{min_date}' OR d.full_date > current_date"""),
        _zero("VAL_DATE_DIM_CONSISTENT", "Validity",
              "dim_date attributes are internally consistent (key, year, month, weekday)", conn,
              """SELECT count(*) FROM dw.dim_date
                 WHERE date_key <> to_char(full_date, 'YYYYMMDD')::int OR year <> extract(year FROM full_date)
                    OR month <> extract(month FROM full_date) OR day_of_week <> extract(isodow FROM full_date)"""),
        _zero("VAL_DATE_DIM_CONTIGUOUS", "Validity", "dim_date has no missing days between its first and last date",
              conn, "SELECT (max(full_date) - min(full_date) + 1) - count(*) FROM dw.dim_date"),
        _zero("VAL_PRICE_POSITIVE", "Validity", "All fact prices are > 0", conn,
              "SELECT count(*) FROM dw.fact_market_prices WHERE min_price <= 0 OR max_price <= 0 OR modal_price <= 0"),
        _zero("VAL_PRICE_ORDER", "Validity", "Min <= Modal <= Max in all fact rows", conn,
              "SELECT count(*) FROM dw.fact_market_prices WHERE NOT (min_price <= modal_price AND modal_price <= max_price)"),
        _result("VAL_QUARANTINED_ROWS", "Validity",
                "Source rows quarantined for invalid dates/prices/missing fields (logged in audit.quarantine_rows)",
                "info", _scalar(conn, "SELECT count(*) FROM audit.quarantine_rows"), True, "informational",
                "; ".join(f"{r}: {n}" for r, n in conn.execute(sa.text(
                    "SELECT reason, count(*) FROM audit.quarantine_rows GROUP BY 1 ORDER BY 2 DESC")).fetchall())),
        _result("VAL_UNIT_KNOWN", "Validity",
                "Commodities whose price unit is unverified (excluded from Rs/quintal comparisons)", "warning",
                _scalar(conn, "SELECT count(*) FROM dw.dim_commodity WHERE price_unit = 'Unverified'"), False,
                "0 (all units verified)",
                ", ".join(r[0] for r in conn.execute(sa.text(
                    "SELECT commodity_name FROM dw.dim_commodity WHERE price_unit = 'Unverified' ORDER BY 1")).fetchall())),
    ]
    ratio = cfg["quality"]["scale_outlier_ratio"]
    n_out = _scalar(conn, """SELECT count(*) FROM analytics.v_price_scale_outliers o
                             JOIN dw.dim_commodity c ON c.commodity_name = o.commodity_name
                             WHERE c.is_quintal_comparable""")
    top = conn.execute(sa.text("""SELECT o.commodity_name, count(*) FROM analytics.v_price_scale_outliers o
                                  JOIN dw.dim_commodity c ON c.commodity_name = o.commodity_name
                                  WHERE c.is_quintal_comparable GROUP BY 1 ORDER BY 2 DESC LIMIT 8""")).fetchall()
    out.append(_result("VAL_SCALE_OUTLIERS", "Validity",
                       f"Rs/quintal reports more than {ratio}x above/below the commodity median (suspected unit errors; flagged, not removed)",
                       "warning", n_out, n_out == 0, "0", "; ".join(f"{a}: {b}" for a, b in top)))
    return out


def check_integrity(conn: Connection) -> list[CheckResult]:
    return [_zero(f"FK_{name.upper()}", "Referential integrity", f"Integrity check '{name}'", conn, sql)
            for name, sql in RI_CHECKS.items() if name != "fact_duplicate_grain"] + [
        _zero("FK_DIM_UNUSED_MARKET", "Referential integrity", "Every market in dim_market has fact rows", conn,
              "SELECT count(*) FROM dw.dim_market m WHERE NOT EXISTS (SELECT 1 FROM dw.fact_market_prices f WHERE f.market_id = m.market_id)",
              severity="warning"),
        _zero("FK_DIM_UNUSED_COMMODITY", "Referential integrity", "Every commodity in dim_commodity has fact rows", conn,
              "SELECT count(*) FROM dw.dim_commodity c WHERE NOT EXISTS (SELECT 1 FROM dw.fact_market_prices f WHERE f.commodity_id = c.commodity_id)",
              severity="warning"),
    ]


def check_reconciliation(conn: Connection) -> list[CheckResult]:
    out = [
        _zero("REC_SOURCE_FILE_ROWS", "Reconciliation", "Raw rows per file equal the row count registered at extraction",
              conn, """SELECT count(*) FROM audit.source_file s
                       LEFT JOIN (SELECT source_file_id, count(*) n FROM raw.market_price_raw GROUP BY 1) r USING (source_file_id)
                       WHERE coalesce(r.n, 0) <> s.row_count""",
              details_sql="SELECT file_name, row_count FROM audit.source_file"),
        _zero("REC_EVERY_RAW_ROW_ACCOUNTED", "Reconciliation",
              "Every raw row has exactly one disposition (loaded / quarantined / duplicate / conflict)", conn,
              """SELECT (SELECT count(*) FROM raw.market_price_raw r
                         WHERE NOT EXISTS (SELECT 1 FROM audit.row_disposition d WHERE d.raw_id = r.raw_id))
                      + (SELECT count(*) FROM audit.row_disposition d
                         WHERE NOT EXISTS (SELECT 1 FROM raw.market_price_raw r WHERE r.raw_id = d.raw_id))"""),
        _zero("REC_LOADED_EQUALS_FACT", "Reconciliation", "Raw rows with disposition 'loaded' equal fact rows (and match by raw_id)",
              conn, """SELECT abs((SELECT count(*) FROM audit.row_disposition WHERE disposition = 'loaded')
                                - (SELECT count(*) FROM dw.fact_market_prices))
                          + (SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN audit.row_disposition d USING (raw_id)
                             WHERE d.disposition IS DISTINCT FROM 'loaded')"""),
        _zero("REC_QUARANTINE_MATCH", "Reconciliation", "Quarantined dispositions equal rows in audit.quarantine_rows",
              conn, """SELECT abs((SELECT count(*) FROM audit.row_disposition WHERE disposition = 'quarantined')
                                - (SELECT count(*) FROM audit.quarantine_rows))"""),
        _zero("REC_CONFLICTS_LOGGED", "Reconciliation",
              "Every discarded conflicting row is present in audit.price_conflicts", conn,
              """SELECT count(*) FROM audit.row_disposition d WHERE d.disposition IN ('conflict_discarded', 'conflict_with_existing')
                 AND NOT EXISTS (SELECT 1 FROM audit.price_conflicts c WHERE c.raw_id = d.raw_id AND NOT c.kept)"""),
    ]
    rows = conn.execute(sa.text("""
        SELECT s.file_name, count(r.raw_id) AS raw_rows,
               count(*) FILTER (WHERE d.disposition = 'loaded') AS loaded,
               count(*) FILTER (WHERE d.disposition = 'quarantined') AS quarantined,
               count(*) FILTER (WHERE d.disposition IN ('exact_duplicate', 'duplicate_of_existing')) AS duplicates,
               count(*) FILTER (WHERE d.disposition IN ('conflict_discarded', 'conflict_with_existing')) AS conflicts
        FROM audit.source_file s LEFT JOIN raw.market_price_raw r USING (source_file_id)
        LEFT JOIN audit.row_disposition d USING (raw_id) GROUP BY s.file_name, s.load_order ORDER BY s.load_order""")).fetchall()
    out.append(_result("REC_FILE_BREAKDOWN", "Reconciliation", "Per-file disposition (raw = loaded + quarantined + duplicates + conflicts)",
                       "info", sum(r[1] for r in rows), True, "informational",
                       "; ".join(f"{r[0]}: raw {r[1]} = loaded {r[2]} + quarantined {r[3]} + duplicates {r[4]} + conflicts {r[5]}"
                                 for r in rows)))
    dup = _scalar(conn, "SELECT count(*) FROM audit.row_disposition WHERE disposition IN ('exact_duplicate','duplicate_of_existing')")
    out.append(_result("REC_EXACT_DUPLICATES", "Reconciliation", "Exact duplicate source rows dropped", "info", dup, True, "informational"))
    groups = _scalar(conn, "SELECT count(DISTINCT (run_id, scope, conflict_group)) FROM audit.price_conflicts")
    out.append(_result("REC_CONFLICT_GROUPS", "Reconciliation",
                       "Conflicting duplicate groups (same grain, different prices; first occurrence kept)",
                       "info", groups, True, "informational"))
    return out


def check_row_count_changes(conn: Connection, cfg: dict) -> list[CheckResult]:
    out = []
    runs = conn.execute(sa.text("""
        SELECT r.run_id, t.row_count,
               (SELECT value FROM audit.etl_step_stats s WHERE s.run_id = r.run_id AND s.step_name = 'fact' AND s.metric = 'rows_inserted') AS inserted,
               (SELECT value FROM audit.etl_step_stats s WHERE s.run_id = r.run_id AND s.step_name = 'extract' AND s.metric = 'rebuild') AS rebuild
        FROM audit.etl_run r JOIN audit.table_row_counts t ON t.run_id = r.run_id AND t.table_name = 'dw.fact_market_prices'
        WHERE r.status IN ('success', 'no_new_data') ORDER BY r.run_id DESC LIMIT 2""")).fetchall()
    if len(runs) >= 1:
        cur = runs[0]
        prev_count = 0 if (cur.rebuild or len(runs) < 2) else runs[1].row_count
        expected = prev_count + (cur.inserted or 0)
        out.append(_result("RC_FACT_DELTA_MATCHES_INSERTS", "Row-count change",
                           "Fact row count after the latest run = previous count + rows inserted by that run",
                           "error", cur.row_count, cur.row_count == expected, str(expected),
                           f"run {cur.run_id}: previous {prev_count}, inserted {cur.inserted or 0}, rebuild={bool(cur.rebuild)}"))
        if len(runs) == 2 and not cur.rebuild:
            out.append(_result("RC_FACT_NOT_DECREASED", "Row-count change", "Fact row count did not decrease between runs",
                               "error", cur.row_count - runs[1].row_count, cur.row_count >= runs[1].row_count, ">= 0"))
    thr = cfg["quality"]["monthly_rowcount_change_warn_pct"]
    months = conn.execute(sa.text("""SELECT year_month, observations_change_pct FROM analytics.v_monthly_coverage_summary
                                     WHERE abs(observations_change_pct) > :t ORDER BY month_start"""), {"t": thr}).fetchall()
    out.append(_result("RC_MONTHLY_SWINGS", "Row-count change",
                       f"Months whose observation count changed by more than {thr}% vs the previous month",
                       "warning", len(months), not months, "0", "; ".join(f"{m}: {p}%" for m, p in months)))
    return out


def check_refresh(conn: Connection, cfg: dict) -> list[CheckResult]:
    last = conn.execute(sa.text("SELECT run_id, status, finished_at FROM audit.etl_run ORDER BY run_id DESC LIMIT 1")).first()
    out = [_result("REF_LAST_RUN_OK", "Refresh consistency", "The latest ETL run completed successfully", "error",
                   None, last is not None and last.status in ("success", "no_new_data"),
                   "success / no_new_data", f"run {last.run_id}: {last.status} at {last.finished_at}" if last else "no runs")]
    out.append(_zero("REF_FACT_RUNS_SUCCESSFUL", "Refresh consistency",
                     "All fact rows were written by runs that completed successfully", conn,
                     """SELECT count(*) FROM dw.fact_market_prices f JOIN audit.etl_run r USING (run_id)
                        WHERE r.status <> 'success'"""))
    out.append(_zero("REF_MAX_DATE_MATCHES_SOURCE", "Refresh consistency",
                     "Latest fact date equals the latest valid date in the raw layer", conn,
                     f"""SELECT abs((SELECT max(d.full_date) FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key))
                               - (SELECT max(to_date(arrival_date, 'DD/MM/YYYY')) FROM raw.market_price_raw r
                                  JOIN audit.row_disposition x USING (raw_id) WHERE x.disposition <> 'quarantined'))"""))
    out.append(_zero("REF_MARKET_DATES_CURRENT", "Refresh consistency",
                     "dim_market first/last report dates agree with the fact table", conn,
                     """SELECT count(*) FROM dw.dim_market m JOIN (
                            SELECT market_id, min(d.full_date) a, max(d.full_date) b
                            FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key) GROUP BY 1) f USING (market_id)
                        WHERE m.first_report_date IS DISTINCT FROM f.a OR m.last_report_date IS DISTINCT FROM f.b"""))
    out.append(_zero("REF_DIM_DATE_COVERS_FACT", "Refresh consistency",
                     "dim_date covers every date present in the fact table", conn,
                     "SELECT count(*) FROM dw.fact_market_prices f WHERE NOT EXISTS (SELECT 1 FROM dw.dim_date d WHERE d.date_key = f.date_key)"))
    out.append(_zero("REF_REFERENCE_CURRENT", "Refresh consistency",
                     "Market names in the warehouse all come from the reviewed alias file (no fallback mapping)", conn,
                     """SELECT count(*) FROM dw.dim_market m WHERE NOT EXISTS
                        (SELECT 1 FROM ref.market_alias a WHERE a.district = m.district AND a.canonical_name = m.market_name)""",
                     severity="warning"))
    return out


def check_coverage(conn: Connection, cfg: dict) -> list[CheckResult]:
    gap_days = cfg["quality"]["reporting_gap_days"]
    gaps = _scalar(conn, "SELECT count(*) FROM analytics.v_market_reporting_gaps WHERE gap_days > :g", g=gap_days)
    low = conn.execute(sa.text("""
        SELECT market_name, trading_day_coverage_pct FROM analytics.v_market_reporting_coverage
        WHERE month_start = (SELECT max(month_start) FROM analytics.v_market_reporting_coverage)
          AND trading_day_coverage_pct < 50 ORDER BY 2""")).fetchall()
    review = conn.execute(sa.text("SELECT market_name FROM dw.dim_market WHERE needs_review ORDER BY 1")).fetchall()
    zero_months = _scalar(conn, "SELECT count(*) FROM analytics.v_market_reporting_coverage WHERE reporting_days = 0")
    return [
        _result("COV_REPORTING_GAPS", "Coverage", f"Market reporting gaps longer than {gap_days} days", "warning",
                gaps, gaps == 0, "0", "see analytics.v_market_reporting_gaps"),
        _result("COV_EMPTY_MARKET_MONTHS", "Coverage",
                "Market-months with no report inside the market's active span (incomplete periods)", "warning",
                zero_months, zero_months == 0, "0", "see analytics.v_market_reporting_coverage"),
        _result("COV_LOW_COVERAGE_LATEST_MONTH", "Coverage",
                "Markets reporting on < 50% of district trading days in the latest month", "warning", len(low), not low,
                "0", "; ".join(f"{m} ({p}%)" for m, p in low[:15])),
        _result("COV_MARKETS_NEED_REVIEW", "Coverage",
                "Canonical markets with a possible (unmerged) rename pending human review", "warning", len(review),
                not review, "0", "; ".join(r[0] for r in review)),
    ]


CHECK_GROUPS: list[Callable] = [check_uniqueness, check_nulls, check_validity, check_integrity,
                                check_reconciliation, check_row_count_changes, check_refresh, check_coverage]


def run_checks(engine: Engine, cfg: dict | None = None) -> list[CheckResult]:
    cfg = cfg or load_config()
    results: list[CheckResult] = []
    with engine.connect() as conn:
        for fn in CHECK_GROUPS:
            results.extend(fn(conn, cfg) if fn.__code__.co_argcount == 2 else fn(conn))
    return results


def store_results(engine: Engine, results: list[CheckResult]) -> int:
    with engine.begin() as conn:
        etl_run = _scalar(conn, "SELECT max(run_id) FROM audit.etl_run")
        counts = {s: sum(r.status == s for r in results) for s in ("pass", "warn", "fail")}
        dq_run_id = conn.execute(sa.text("""INSERT INTO audit.dq_run (etl_run_id, n_pass, n_warn, n_fail)
                                            VALUES (:e, :p, :w, :f) RETURNING dq_run_id"""),
                                 {"e": etl_run, "p": counts["pass"], "w": counts["warn"], "f": counts["fail"]}).scalar_one()
        for r in results:
            conn.execute(sa.text("""INSERT INTO audit.dq_result (dq_run_id, check_id, category, description, severity,
                                    status, observed_value, expected, details)
                                    VALUES (:d, :i, :c, :ds, :sv, :st, :o, :e, :dt)"""),
                         {"d": dq_run_id, "i": r.check_id, "c": r.category, "ds": r.description, "sv": r.severity,
                          "st": r.status, "o": r.observed_value, "e": r.expected, "dt": r.details})
    return dq_run_id


def render_report(results: list[CheckResult], engine: Engine, path: Path) -> None:
    df = pd.DataFrame([r.__dict__ for r in results])
    icon = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
    with engine.connect() as conn:
        kpi = conn.execute(sa.text("SELECT * FROM analytics.v_kpi_overview")).mappings().first()
        stats = pd.read_sql(sa.text("""SELECT step_name, metric, value FROM audit.etl_step_stats
                                       WHERE run_id = (SELECT max(run_id) FROM audit.etl_run WHERE status = 'success')
                                       ORDER BY step_name, metric"""), conn)
    lines = ["# Data quality report", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/run_quality.py`. "
             "Results are also stored in `audit.dq_run` / `audit.dq_result` (view `analytics.v_dq_latest_results`).", "",
             f"**Summary:** {sum(df.status == 'pass')} pass · {sum(df.status == 'warn')} warn · {sum(df.status == 'fail')} fail "
             f"({len(df)} checks)", ""]
    if kpi:
        lines += ["## Warehouse snapshot", "",
                  f"- Observations (fact rows): {kpi['n_observations']:,}",
                  f"- Reporting markets: {kpi['n_reporting_markets']} · commodities: {kpi['n_commodities']} · "
                  f"varieties: {kpi['n_varieties']}",
                  f"- Date range: {kpi['first_date']} to {kpi['last_date']} ({kpi['n_reporting_days']} reporting days)",
                  f"- Observations in non-Rs/quintal commodities: {kpi['observations_non_quintal']:,}", ""]
    for cat, g in df.groupby("category", sort=False):
        lines += [f"## {cat}", "", "| status | check | description | observed | expected | details |",
                  "|---|---|---|---|---|---|"]
        for r in g.itertuples():
            obs = "" if pd.isna(r.observed_value) else (f"{r.observed_value:,.0f}" if float(r.observed_value).is_integer()
                                                        else f"{r.observed_value:,.2f}")
            details = (r.details or "").replace("|", "/")
            if len(details) > 600:
                details = details[:600] + " ..."
            lines.append(f"| {icon[r.status]} | `{r.check_id}` | {r.description} | {obs} | {r.expected} | {details} |")
        lines.append("")
    if not stats.empty:
        lines += ["## Processing statistics of the latest successful load run", "", "| step | metric | value |",
                  "|---|---|---|"] + [f"| {a} | {b} | {c:,} |" for a, b, c in stats.itertuples(index=False)] + [""]
    lines += ["## Interpretation notes", "",
              "- Warnings are expected for this source: unverified price units, suspected unit outliers, "
              "reporting gaps and market renames awaiting review are properties of the published data, "
              "not pipeline failures. They are surfaced so analysts can filter them.",
              "- Any `FAIL` indicates a pipeline or integrity defect and should block publication of the dashboard.", ""]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")

"""Database load steps. Every function takes an open SQLAlchemy Connection so that one
pipeline run executes inside a single transaction (all-or-nothing)."""
from __future__ import annotations

import logging
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
import sqlalchemy as sa
from sqlalchemy.engine import Connection

log = logging.getLogger(__name__)


def _py(v):
    """Convert pandas/numpy scalars (incl. NA/NaT) to plain Python for COPY."""
    if v is None or v is pd.NA or v is pd.NaT:
        return None
    if isinstance(v, float) and np.isnan(v):
        return None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.date()
    return v


def copy_rows(conn: Connection, table: str, columns: Sequence[str], rows: Iterable[Sequence]) -> int:
    """Bulk insert with PostgreSQL COPY on the connection's current transaction."""
    dbapi = conn.connection.driver_connection
    n = 0
    with dbapi.cursor() as cur:
        with cur.copy(f"COPY {table} ({', '.join(columns)}) FROM STDIN") as cp:
            for row in rows:
                cp.write_row([_py(v) for v in row])
                n += 1
    return n


def copy_frame(conn: Connection, table: str, df: pd.DataFrame, columns: Sequence[str] | None = None) -> int:
    columns = list(columns or df.columns)
    return copy_rows(conn, table, columns, df[columns].itertuples(index=False, name=None))


# --------------------------------------------------------------------------- run log
def start_run(engine, version: str) -> int:
    with engine.begin() as conn:
        return conn.execute(sa.text(
            "INSERT INTO audit.etl_run (pipeline_version) VALUES (:v) RETURNING run_id"), {"v": version}).scalar_one()


def finish_run(engine, run_id: int, status: str, files_seen: int | None = None,
               files_loaded: int | None = None, error: str | None = None) -> None:
    with engine.begin() as conn:
        conn.execute(sa.text("""
            UPDATE audit.etl_run SET finished_at = now(), status = :s, files_seen = :fs,
                   files_loaded = :fl, error_message = :e WHERE run_id = :r"""),
            {"s": status, "fs": files_seen, "fl": files_loaded, "e": error, "r": run_id})


def record_stats(conn: Connection, run_id: int, step: str, stats: dict[str, int]) -> None:
    for metric, value in stats.items():
        conn.execute(sa.text("""
            INSERT INTO audit.etl_step_stats (run_id, step_name, metric, value) VALUES (:r, :s, :m, :v)
            ON CONFLICT (run_id, step_name, metric) DO UPDATE SET value = EXCLUDED.value, recorded_at = now()"""),
            {"r": run_id, "s": step, "m": metric, "v": int(value)})


# --------------------------------------------------------------------------- reference
def load_reference_tables(conn: Connection, aliases: pd.DataFrame, commodity_ref: pd.DataFrame,
                          grades: pd.DataFrame) -> dict[str, int]:
    conn.execute(sa.text("TRUNCATE ref.market_alias, ref.commodity, ref.grade"))
    a_cols = ["district", "raw_name", "canonical_name", "state", "rule", "confidence", "review_flag",
              "candidate_match", "notes"]
    c_cols = ["commodity_code", "canonical_name", "name_variants", "price_unit", "unit_confidence",
              "is_quintal_comparable", "commodity_group", "unit_notes"]
    n_a = copy_frame(conn, "ref.market_alias", aliases, a_cols) if not aliases.empty else 0
    n_c = copy_frame(conn, "ref.commodity", commodity_ref, c_cols) if not commodity_ref.empty else 0
    n_g = copy_frame(conn, "ref.grade", grades, ["grade_name", "grade_description", "grade_type"]) if not grades.empty else 0
    return {"market_alias_rows": n_a, "commodity_rows": n_c, "grade_rows": n_g}


# --------------------------------------------------------------------------- extract -> raw
RAW_COLUMNS = ["arrival_date", "commodity", "commodity_code", "district", "grade", "market", "max_price",
               "min_price", "modal_price", "state", "variety"]
SOURCE_COLUMNS = ["Arrival_Date", "Commodity", "Commodity_Code", "District", "Grade", "Market", "Max_Price",
                  "Min_Price", "Modal_Price", "State", "Variety"]


def loaded_hashes(conn: Connection) -> set[str]:
    return set(conn.execute(sa.text("SELECT file_sha256 FROM audit.source_file")).scalars())


def register_source_file(conn: Connection, run_id: int, name: str, sha: str, size: int, rows: int) -> tuple[int, int]:
    order = conn.execute(sa.text("SELECT coalesce(max(load_order), 0) + 1 FROM audit.source_file")).scalar_one()
    fid = conn.execute(sa.text("""
        INSERT INTO audit.source_file (file_name, file_sha256, size_bytes, row_count, load_order, run_id)
        VALUES (:n, :h, :s, :c, :o, :r) RETURNING source_file_id"""),
        {"n": name, "h": sha, "s": size, "c": rows, "o": order, "r": run_id}).scalar_one()
    return fid, order


def load_raw_rows(conn: Connection, run_id: int, source_file_id: int, df: pd.DataFrame) -> int:
    rows = ((source_file_id, rn, run_id, *vals) for rn, *vals in
            df[["source_row_number", *SOURCE_COLUMNS]].itertuples(index=False, name=None))
    return copy_rows(conn, "raw.market_price_raw",
                     ["source_file_id", "source_row_number", "run_id", *RAW_COLUMNS], rows)


def read_raw_for_processing(conn: Connection, run_id: int | None) -> pd.DataFrame:
    """Raw rows of one run (incremental) or of all runs (run_id=None, full rebuild)."""
    where = "WHERE r.run_id = :r" if run_id is not None else ""
    sql = f"""
        SELECT r.raw_id, r.source_file_id, f.load_order AS source_file_order, r.source_row_number,
               {', '.join('r.' + c for c in RAW_COLUMNS)}
        FROM raw.market_price_raw r JOIN audit.source_file f USING (source_file_id)
        {where} ORDER BY f.load_order, r.source_row_number"""
    params = {"r": run_id} if run_id is not None else {}
    df = pd.read_sql(sa.text(sql), conn, params=params, dtype=str)
    for c in ["raw_id", "source_file_id", "source_file_order", "source_row_number"]:
        df[c] = df[c].astype("int64")
    for c in RAW_COLUMNS:
        df[c] = df[c].fillna("")
    return df


# --------------------------------------------------------------------------- staging
def load_staging(conn: Connection, staged: pd.DataFrame) -> int:
    conn.execute(sa.text("TRUNCATE staging.market_price_clean"))
    return copy_frame(conn, "staging.market_price_clean", staged)


def log_quarantine(conn: Connection, run_id: int) -> int:
    res = conn.execute(sa.text("""
        INSERT INTO audit.quarantine_rows (run_id, raw_id, source_file_id, source_row_number, reason,
               arrival_date_raw, market_raw, commodity_raw, commodity_code_raw, variety_raw, grade_raw,
               min_price_raw, max_price_raw, modal_price_raw)
        SELECT :r, r.raw_id, r.source_file_id, r.source_row_number, s.quarantine_reason,
               r.arrival_date, r.market, r.commodity, r.commodity_code, r.variety, r.grade,
               r.min_price, r.max_price, r.modal_price
        FROM staging.market_price_clean s JOIN raw.market_price_raw r USING (raw_id)
        WHERE s.dedup_status = 'quarantined'
        ON CONFLICT (raw_id) DO NOTHING"""), {"r": run_id})
    return res.rowcount


def log_batch_conflicts(conn: Connection, run_id: int, conflicts: pd.DataFrame) -> int:
    if conflicts.empty:
        return 0
    df = conflicts.assign(run_id=run_id, scope="within_batch")
    cols = ["run_id", "scope", "conflict_group", "kept", "arrival_date", "state", "district", "market_name",
            "market_raw", "commodity_code", "variety", "grade", "min_price", "max_price", "modal_price",
            "raw_id", "source_file_id", "source_row_number"]
    return copy_frame(conn, "audit.price_conflicts", df, cols)


# --------------------------------------------------------------------------- dimensions
def load_dimensions(conn: Connection) -> dict[str, int]:
    """Insert new dimension members from kept staging rows; update descriptive attributes (SCD type 1)."""
    stats: dict[str, int] = {}
    bounds = conn.execute(sa.text("""
        SELECT min(arrival_date), max(arrival_date) FROM staging.market_price_clean WHERE dedup_status = 'kept'""")).one()
    if bounds[0] is not None:
        stats["dim_date_inserted"] = conn.execute(sa.text(
            "SELECT dw.ensure_dim_date(make_date(extract(year FROM CAST(:a AS date))::int, 1, 1), "
            "make_date(extract(year FROM CAST(:b AS date))::int, 12, 31))"), {"a": bounds[0], "b": bounds[1]}).scalar_one()

    stats["dim_market_inserted"] = conn.execute(sa.text("""
        INSERT INTO dw.dim_market (market_name, district, state)
        SELECT DISTINCT market_name, district, state FROM staging.market_price_clean WHERE dedup_status = 'kept'
        ON CONFLICT ON CONSTRAINT uq_dim_market_nk DO NOTHING""")).rowcount

    stats["dim_commodity_upserted"] = conn.execute(sa.text("""
        INSERT INTO dw.dim_commodity (commodity_code, commodity_name, commodity_group, price_unit,
                                      unit_confidence, is_quintal_comparable, name_variants)
        SELECT s.commodity_code,
               coalesce(r.canonical_name, s.commodity_name),
               coalesce(r.commodity_group, 'Unclassified'),
               coalesce(r.price_unit, 'Unverified'),
               coalesce(r.unit_confidence, 'not in reference file'),
               coalesce(r.is_quintal_comparable, false),
               coalesce(r.name_variants, s.commodity_name)
        FROM (SELECT DISTINCT ON (commodity_code) commodity_code, commodity_name
              FROM staging.market_price_clean WHERE dedup_status = 'kept' ORDER BY commodity_code) s
        LEFT JOIN ref.commodity r USING (commodity_code)
        ON CONFLICT (commodity_code) DO UPDATE SET
            commodity_name = EXCLUDED.commodity_name, commodity_group = EXCLUDED.commodity_group,
            price_unit = EXCLUDED.price_unit, unit_confidence = EXCLUDED.unit_confidence,
            is_quintal_comparable = EXCLUDED.is_quintal_comparable, name_variants = EXCLUDED.name_variants,
            updated_at = now()
        WHERE (dw.dim_commodity.commodity_name, dw.dim_commodity.commodity_group, dw.dim_commodity.price_unit,
               dw.dim_commodity.is_quintal_comparable, dw.dim_commodity.name_variants)
              IS DISTINCT FROM (EXCLUDED.commodity_name, EXCLUDED.commodity_group, EXCLUDED.price_unit,
               EXCLUDED.is_quintal_comparable, EXCLUDED.name_variants)""")).rowcount

    stats["dim_variety_inserted"] = conn.execute(sa.text("""
        INSERT INTO dw.dim_variety (variety_name, is_generic)
        SELECT DISTINCT variety, variety IN ('Other', 'Unknown')
        FROM staging.market_price_clean WHERE dedup_status = 'kept'
        ON CONFLICT (variety_name) DO NOTHING""")).rowcount

    stats["dim_grade_inserted"] = conn.execute(sa.text("""
        INSERT INTO dw.dim_grade (grade_name, grade_description, grade_type)
        SELECT DISTINCT s.grade, coalesce(g.grade_description, 'Grade ''' || s.grade || ''' (no description)'),
               coalesce(g.grade_type, 'Other')
        FROM staging.market_price_clean s LEFT JOIN ref.grade g ON g.grade_name = s.grade
        WHERE s.dedup_status = 'kept'
        ON CONFLICT (grade_name) DO NOTHING""")).rowcount
    return stats


def refresh_market_attributes(conn: Connection) -> None:
    """Recompute raw-name lineage, review flags and reporting date range on dim_market."""
    conn.execute(sa.text("""
        UPDATE dw.dim_market m SET
            raw_name_count = coalesce(a.n, 1), raw_names = a.names,
            needs_review = coalesce(a.review, false), review_candidates = a.candidates, updated_at = now()
        FROM (SELECT d.market_id, count(DISTINCT x.raw_name) AS n,
                     string_agg(DISTINCT x.raw_name, ' | ') AS names,
                     bool_or(x.review_flag = 'needs_review') AS review,
                     nullif(string_agg(DISTINCT nullif(x.candidate_match, ''), ' | '), '') AS candidates
              FROM dw.dim_market d
              LEFT JOIN ref.market_alias x ON x.district = d.district AND x.canonical_name = d.market_name
              GROUP BY d.market_id) a
        WHERE a.market_id = m.market_id"""))
    conn.execute(sa.text("""
        UPDATE dw.dim_market m SET first_report_date = f.first_d, last_report_date = f.last_d
        FROM (SELECT market_id, min(d.full_date) AS first_d, max(d.full_date) AS last_d
              FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key) GROUP BY market_id) f
        WHERE f.market_id = m.market_id"""))


# --------------------------------------------------------------------------- fact
_KEYED = """
    SELECT s.raw_id, s.source_file_id, s.source_row_number, s.arrival_date, s.state, s.district,
           s.market_name, s.market_raw, s.commodity_code, s.variety, s.grade,
           s.min_price, s.max_price, s.modal_price,
           to_char(s.arrival_date, 'YYYYMMDD')::int AS date_key,
           m.market_id, c.commodity_id, v.variety_id, g.grade_id
    FROM staging.market_price_clean s
    JOIN dw.dim_market m ON (m.state, m.district, m.market_name) = (s.state, s.district, s.market_name)
    JOIN dw.dim_commodity c ON c.commodity_code = s.commodity_code
    JOIN dw.dim_variety v ON v.variety_name = s.variety
    JOIN dw.dim_grade g ON g.grade_name = s.grade
    WHERE s.dedup_status = 'kept'
"""


def load_fact(conn: Connection, run_id: int) -> dict[str, int]:
    """Insert kept staging rows; existing grain rows are never overwritten (first occurrence wins).

    Incoming rows whose grain already exists in the fact table are classified as identical
    (same prices: a duplicate across runs) or conflicting (logged to audit.price_conflicts).
    """
    conn.execute(sa.text(f"CREATE TEMP TABLE tmp_keyed ON COMMIT DROP AS {_KEYED}"))
    n_keyed = conn.execute(sa.text("SELECT count(*) FROM tmp_keyed")).scalar_one()
    n_kept = conn.execute(sa.text(
        "SELECT count(*) FROM staging.market_price_clean WHERE dedup_status = 'kept'")).scalar_one()
    if n_keyed != n_kept:
        raise RuntimeError(f"Dimension lookup lost rows: {n_kept} kept staging rows but {n_keyed} keyed rows")

    conn.execute(sa.text("""
        CREATE TEMP TABLE tmp_existing ON COMMIT DROP AS
        SELECT k.*, f.price_fact_id, f.min_price AS f_min, f.max_price AS f_max, f.modal_price AS f_modal,
               f.source_file_id AS f_file, f.source_row_number AS f_row, f.raw_id AS f_raw,
               (SELECT r.market FROM raw.market_price_raw r WHERE r.raw_id = f.raw_id) AS f_market_raw,
               (k.min_price, k.max_price, k.modal_price) = (f.min_price, f.max_price, f.modal_price) AS identical
        FROM tmp_keyed k JOIN dw.fact_market_prices f
          ON (f.date_key, f.market_id, f.commodity_id, f.variety_id, f.grade_id)
           = (k.date_key, k.market_id, k.commodity_id, k.variety_id, k.grade_id)"""))
    identical = conn.execute(sa.text("SELECT count(*) FROM tmp_existing WHERE identical")).scalar_one()
    conflicting = conn.execute(sa.text("SELECT count(*) FROM tmp_existing WHERE NOT identical")).scalar_one()

    if conflicting:
        base = conn.execute(sa.text(
            "SELECT coalesce(max(conflict_group), 0) FROM audit.price_conflicts WHERE run_id = :r"), {"r": run_id}).scalar_one()
        conn.execute(sa.text("""
            INSERT INTO audit.price_conflicts (run_id, scope, conflict_group, kept, arrival_date, state, district,
                   market_name, market_raw, commodity_code, variety, grade, min_price, max_price, modal_price,
                   raw_id, source_file_id, source_row_number)
            SELECT :r, 'vs_warehouse', :b + grp, kept, arrival_date, state, district, market_name, mraw,
                   commodity_code, variety, grade, mn, mx, md, raw, file, rown
            FROM (SELECT row_number() OVER (ORDER BY raw_id) AS grp, * FROM tmp_existing WHERE NOT identical) e
            CROSS JOIN LATERAL (VALUES
                (true,  f_min, f_max, f_modal, f_raw, f_file, f_row, f_market_raw),
                (false, min_price, max_price, modal_price, raw_id, source_file_id, source_row_number, market_raw)
            ) v(kept, mn, mx, md, raw, file, rown, mraw)"""), {"r": run_id, "b": base})

    inserted = conn.execute(sa.text("""
        INSERT INTO dw.fact_market_prices (date_key, market_id, commodity_id, variety_id, grade_id,
               min_price, max_price, modal_price, source_file_id, source_row_number, raw_id, run_id)
        SELECT date_key, market_id, commodity_id, variety_id, grade_id, min_price, max_price, modal_price,
               source_file_id, source_row_number, raw_id, :r
        FROM tmp_keyed
        ON CONFLICT ON CONSTRAINT uq_fact_grain DO NOTHING"""), {"r": run_id}).rowcount

    # Record the outcome of every staged raw row (used for source-to-warehouse reconciliation).
    conn.execute(sa.text("""
        INSERT INTO audit.row_disposition (raw_id, run_id, disposition)
        SELECT s.raw_id, :r,
               CASE WHEN s.dedup_status <> 'kept' THEN s.dedup_status
                    WHEN f.raw_id IS NOT NULL THEN 'loaded'
                    WHEN e.identical THEN 'duplicate_of_existing'
                    ELSE 'conflict_with_existing' END
        FROM staging.market_price_clean s
        LEFT JOIN dw.fact_market_prices f ON f.raw_id = s.raw_id
        LEFT JOIN tmp_existing e ON e.raw_id = s.raw_id
        ON CONFLICT (raw_id) DO UPDATE SET run_id = EXCLUDED.run_id, disposition = EXCLUDED.disposition"""),
        {"r": run_id})

    stats = {"rows_offered": n_kept, "rows_inserted": inserted,
             "already_in_warehouse_identical": identical, "already_in_warehouse_conflicting": conflicting}
    if inserted + identical + conflicting != n_kept:
        raise RuntimeError(f"Fact reconciliation failed: {stats}")
    return stats


# --------------------------------------------------------------------------- integrity
RI_CHECKS = {
    "fact_orphan_date": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN dw.dim_date d USING (date_key) WHERE d.date_key IS NULL",
    "fact_orphan_market": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN dw.dim_market d USING (market_id) WHERE d.market_id IS NULL",
    "fact_orphan_commodity": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN dw.dim_commodity d USING (commodity_id) WHERE d.commodity_id IS NULL",
    "fact_orphan_variety": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN dw.dim_variety d USING (variety_id) WHERE d.variety_id IS NULL",
    "fact_orphan_grade": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN dw.dim_grade d USING (grade_id) WHERE d.grade_id IS NULL",
    "fact_orphan_source_file": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN audit.source_file s USING (source_file_id) WHERE s.source_file_id IS NULL",
    "fact_orphan_raw_row": "SELECT count(*) FROM dw.fact_market_prices f LEFT JOIN raw.market_price_raw r USING (raw_id) WHERE r.raw_id IS NULL",
    "fact_duplicate_grain": """SELECT count(*) FROM (SELECT 1 FROM dw.fact_market_prices
                               GROUP BY date_key, market_id, commodity_id, variety_id, grade_id HAVING count(*) > 1) x""",
}


def check_referential_integrity(conn: Connection) -> dict[str, int]:
    return {name: int(conn.execute(sa.text(sql)).scalar_one()) for name, sql in RI_CHECKS.items()}


TRACKED_TABLES = ["raw.market_price_raw", "audit.row_disposition", "dw.fact_market_prices", "dw.dim_market", "dw.dim_commodity",
                  "dw.dim_variety", "dw.dim_grade", "dw.dim_date", "audit.quarantine_rows", "audit.price_conflicts"]


def snapshot_row_counts(conn: Connection, run_id: int) -> dict[str, int]:
    counts = {}
    for t in TRACKED_TABLES:
        counts[t] = int(conn.execute(sa.text(f"SELECT count(*) FROM {t}")).scalar_one())
        conn.execute(sa.text("""INSERT INTO audit.table_row_counts (run_id, table_name, row_count) VALUES (:r, :t, :c)
                                ON CONFLICT (run_id, table_name) DO UPDATE SET row_count = EXCLUDED.row_count"""),
                     {"r": run_id, "t": t, "c": counts[t]})
    return counts


def truncate_warehouse(conn: Connection) -> None:
    """For --rebuild: clear derived layers (raw rows and the source-file register are kept)."""
    conn.execute(sa.text("""TRUNCATE dw.fact_market_prices, dw.dim_market, dw.dim_commodity, dw.dim_variety,
                            dw.dim_grade, staging.market_price_clean, audit.quarantine_rows,
                            audit.price_conflicts, audit.row_disposition RESTART IDENTITY"""))

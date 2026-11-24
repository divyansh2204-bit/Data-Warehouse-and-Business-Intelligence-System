"""Parameterised read-only queries used by the Streamlit dashboard (and its tests).

All price figures are UNWEIGHTED averages of market price reports. Price queries always take
commodity ids and return `price_unit`, so callers never mix units.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.engine import Engine


@dataclass(frozen=True)
class Filters:
    states: tuple[str, ...] = ()
    districts: tuple[str, ...] = ()
    start: date | None = None
    end: date | None = None
    grades: tuple[str, ...] = field(default_factory=tuple)

    def where(self, alias: str = "o", date_col: str = "arrival_date") -> tuple[str, dict]:
        """SQL predicate (always starts with TRUE) + bind params for analytics.v_price_observations."""
        parts, params = ["TRUE"], {}
        if self.states:
            parts.append(f"{alias}.state = ANY(:f_states)")
            params["f_states"] = list(self.states)
        if self.districts:
            parts.append(f"{alias}.district = ANY(:f_districts)")
            params["f_districts"] = list(self.districts)
        if self.grades:
            parts.append(f"{alias}.grade_name = ANY(:f_grades)")
            params["f_grades"] = list(self.grades)
        if self.start:
            parts.append(f"{alias}.{date_col} >= :f_start")
            params["f_start"] = self.start
        if self.end:
            parts.append(f"{alias}.{date_col} <= :f_end")
            params["f_end"] = self.end
        return " AND ".join(parts), params

    def where_coverage(self, alias: str = "c") -> tuple[str, dict]:
        """Predicate for analytics.v_market_reporting_coverage (monthly grain, no grade)."""
        sub = Filters(self.states, self.districts,
                      self.start.replace(day=1) if self.start else None, self.end)
        return sub.where(alias, "month_start")


def _df(engine: Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(sa.text(sql), conn, params=params or {})


# --------------------------------------------------------------------------- options
def filter_options(engine: Engine) -> dict:
    geo = _df(engine, "SELECT DISTINCT state, district FROM dw.dim_market ORDER BY 1, 2")
    bounds = _df(engine, """SELECT min(d.full_date) AS first, max(d.full_date) AS last
                            FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key)""").iloc[0]
    grades = _df(engine, "SELECT grade_name FROM dw.dim_grade ORDER BY 1")["grade_name"].tolist()
    return {"geo": geo, "first_date": bounds["first"], "last_date": bounds["last"], "grades": grades}


def commodity_options(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    return _df(engine, f"""
        SELECT o.commodity_id, o.commodity_name, o.commodity_group, o.price_unit, o.is_quintal_comparable,
               count(*) AS n_observations, count(DISTINCT o.market_id) AS n_markets
        FROM analytics.v_price_observations o WHERE {w}
        GROUP BY 1, 2, 3, 4, 5 ORDER BY n_observations DESC""", p)


# --------------------------------------------------------------------------- overview
def kpis(engine: Engine, f: Filters = Filters()) -> dict:
    w, p = f.where()
    row = _df(engine, f"""
        SELECT count(*) AS n_observations, count(DISTINCT o.market_id) AS n_markets,
               count(DISTINCT o.commodity_id) AS n_commodities, count(DISTINCT o.variety_id) AS n_varieties,
               count(DISTINCT o.arrival_date) AS n_reporting_days,
               min(o.arrival_date) AS first_date, max(o.arrival_date) AS last_date,
               count(*) FILTER (WHERE NOT o.is_quintal_comparable) AS n_non_quintal_obs,
               count(DISTINCT o.market_id) FILTER (WHERE o.market_needs_review) AS n_markets_review
        FROM analytics.v_price_observations o WHERE {w}""", p).iloc[0].to_dict()
    cw, cp = f.where_coverage()
    cov = _df(engine, f"""SELECT round(avg(c.trading_day_coverage_pct), 1) AS avg_trading_day_coverage_pct
                          FROM analytics.v_market_reporting_coverage c WHERE {cw}""", cp).iloc[0]
    row["avg_trading_day_coverage_pct"] = cov["avg_trading_day_coverage_pct"]
    return row


def monthly_activity(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    return _df(engine, f"""
        SELECT o.month_start, o.state, count(*) AS n_observations, count(DISTINCT o.market_id) AS n_markets,
               count(DISTINCT o.commodity_id) AS n_commodities
        FROM analytics.v_price_observations o WHERE {w}
        GROUP BY 1, 2 ORDER BY 1, 2""", p)


def market_summary(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    return _df(engine, f"""
        SELECT o.state, o.district, o.market_name, bool_or(o.market_needs_review) AS needs_review,
               count(*) AS n_observations, count(DISTINCT o.commodity_id) AS n_commodities,
               count(DISTINCT o.arrival_date) AS reporting_days, min(o.arrival_date) AS first_report,
               max(o.arrival_date) AS last_report
        FROM analytics.v_price_observations o WHERE {w}
        GROUP BY 1, 2, 3 ORDER BY n_observations DESC""", p)


def group_summary(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    return _df(engine, f"""
        SELECT o.commodity_group, o.price_unit, count(DISTINCT o.commodity_id) AS n_commodities,
               count(*) AS n_observations
        FROM analytics.v_price_observations o WHERE {w}
        GROUP BY 1, 2 ORDER BY n_observations DESC""", p)


# --------------------------------------------------------------------------- commodity
def _ids(commodity_ids) -> list[int]:
    return [int(c) for c in commodity_ids]


def monthly_prices(engine: Engine, commodity_ids, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["ids"] = _ids(commodity_ids)
    return _df(engine, f"""
        SELECT o.commodity_id, o.commodity_name, o.price_unit, o.month_start,
               count(*) AS n_observations, count(DISTINCT o.market_id) AS n_markets,
               round(avg(o.modal_price), 2) AS avg_modal_price,
               round(percentile_cont(0.5) WITHIN GROUP (ORDER BY o.modal_price)::numeric, 2) AS median_modal_price,
               round(avg(o.min_price), 2) AS avg_min_price, round(avg(o.max_price), 2) AS avg_max_price
        FROM analytics.v_price_observations o
        WHERE o.commodity_id = ANY(:ids) AND {w}
        GROUP BY 1, 2, 3, 4 ORDER BY 2, 4""", p)


def daily_rolling(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        WITH daily AS (
            SELECT o.arrival_date, o.price_unit, count(DISTINCT o.market_id) AS n_markets,
                   avg(o.modal_price) AS avg_modal
            FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
            GROUP BY 1, 2)
        SELECT arrival_date, price_unit, n_markets, round(avg_modal, 2) AS avg_modal_price,
               round(avg(avg_modal) OVER (ORDER BY arrival_date RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW), 2) AS rolling_7d_avg,
               round(avg(avg_modal) OVER (ORDER BY arrival_date RANGE BETWEEN INTERVAL '29 days' PRECEDING AND CURRENT ROW), 2) AS rolling_30d_avg
        FROM daily ORDER BY arrival_date""", p)


def mom_changes(engine: Engine, commodity_ids, f: Filters = Filters()) -> pd.DataFrame:
    """Simple and like-for-like (matched-market) month-over-month change under the filters."""
    w, p = f.where()
    p["ids"] = _ids(commodity_ids)
    return _df(engine, f"""
        WITH mm AS (
            SELECT o.commodity_id, o.commodity_name, o.price_unit, o.market_id, o.month_start,
                   avg(o.modal_price) AS avg_modal, count(*) AS n
            FROM analytics.v_price_observations o WHERE o.commodity_id = ANY(:ids) AND {w}
            GROUP BY 1, 2, 3, 4, 5),
        simple AS (
            SELECT commodity_id, commodity_name, price_unit, month_start,
                   sum(avg_modal * n) / sum(n) AS avg_modal, count(*) AS n_markets
            FROM mm GROUP BY 1, 2, 3, 4),
        s2 AS (
            SELECT s.*, CASE WHEN lag(month_start) OVER w = (month_start - interval '1 month')::date
                             THEN lag(avg_modal) OVER w END AS prev_avg
            FROM simple s WINDOW w AS (PARTITION BY commodity_id ORDER BY month_start)),
        lfl AS (
            SELECT c.commodity_id, c.month_start, count(*) AS matched_markets,
                   (avg(c.avg_modal) / nullif(avg(pv.avg_modal), 0) - 1) * 100 AS lfl_pct
            FROM mm c JOIN mm pv ON pv.commodity_id = c.commodity_id AND pv.market_id = c.market_id
                               AND pv.month_start = (c.month_start - interval '1 month')::date
            GROUP BY 1, 2)
        SELECT s2.commodity_name, s2.price_unit, s2.month_start, s2.n_markets,
               round(s2.avg_modal, 2) AS avg_modal_price, round(s2.prev_avg, 2) AS prev_month_avg,
               round((s2.avg_modal / nullif(s2.prev_avg, 0) - 1) * 100, 2) AS mom_change_pct,
               lfl.matched_markets, round(lfl.lfl_pct, 2) AS like_for_like_mom_pct
        FROM s2 LEFT JOIN lfl USING (commodity_id, month_start)
        ORDER BY s2.commodity_name, s2.month_start""", p)


def seasonal_profile(engine: Engine, commodity_ids) -> pd.DataFrame:
    return _df(engine, """
        SELECT commodity_name, price_unit, calendar_month, month_short, n_years, avg_modal_price, seasonal_index
        FROM analytics.v_seasonal_profile WHERE commodity_id = ANY(:ids)
        ORDER BY commodity_name, calendar_month""", {"ids": _ids(commodity_ids)})


def commodity_table(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    return _df(engine, f"""
        SELECT o.commodity_name, o.commodity_group, o.price_unit, count(*) AS n_observations,
               count(DISTINCT o.market_id) AS n_markets, round(avg(o.modal_price), 2) AS avg_modal_price,
               round(percentile_cont(0.5) WITHIN GROUP (ORDER BY o.modal_price)::numeric, 2) AS median_modal_price,
               min(o.min_price) AS lowest_min_price, max(o.max_price) AS highest_max_price
        FROM analytics.v_price_observations o WHERE {w}
        GROUP BY 1, 2, 3 ORDER BY n_observations DESC""", p)


# --------------------------------------------------------------------------- geography
def state_monthly(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        SELECT o.state, o.month_start, o.price_unit, count(*) AS n_observations,
               count(DISTINCT o.market_id) AS n_markets, round(avg(o.modal_price), 2) AS avg_modal_price
        FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
        GROUP BY 1, 2, 3 ORDER BY 1, 2""", p)


def market_ranking(engine: Engine, commodity_id: int, f: Filters = Filters(), min_obs: int = 10) -> pd.DataFrame:
    w, p = f.where()
    p.update({"cid": int(commodity_id), "min_obs": min_obs})
    return _df(engine, f"""
        WITH m AS (
            SELECT o.market_name, o.district, o.state, o.price_unit, count(*) AS n_observations,
                   avg(o.modal_price) AS avg_modal, stddev_samp(o.modal_price) AS sd
            FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
            GROUP BY 1, 2, 3, 4 HAVING count(*) >= :min_obs)
        SELECT market_name, district, state, price_unit, n_observations,
               round(avg_modal, 2) AS avg_modal_price,
               round((avg_modal / avg(avg_modal) OVER () - 1) * 100, 1) AS premium_vs_market_mean_pct,
               round(sd / nullif(avg_modal, 0) * 100, 1) AS within_market_cv_pct
        FROM m ORDER BY avg_modal DESC""", p)


def market_month_matrix(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        SELECT o.market_name, o.district, o.month_start, round(avg(o.modal_price), 2) AS avg_modal_price,
               count(*) AS n_observations
        FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
        GROUP BY 1, 2, 3 ORDER BY 2, 1, 3""", p)


def district_comparison(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        SELECT o.state, o.district, o.price_unit, count(*) AS n_observations, count(DISTINCT o.market_id) AS n_markets,
               round(avg(o.modal_price), 2) AS avg_modal_price,
               round(percentile_cont(0.5) WITHIN GROUP (ORDER BY o.modal_price)::numeric, 2) AS median_modal_price
        FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
        GROUP BY 1, 2, 3 ORDER BY avg_modal_price DESC""", p)


# --------------------------------------------------------------------------- volatility
def dispersion_over_time(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    """Cross-market CV of market monthly means + mean within-report spread, per month."""
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        WITH mm AS (
            SELECT o.month_start, o.market_id, avg(o.modal_price) AS avg_modal,
                   avg(o.spread_pct_of_modal) AS spread_pct
            FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
            GROUP BY 1, 2)
        SELECT month_start, count(*) AS n_markets, round(avg(avg_modal), 2) AS mean_of_market_means,
               round(stddev_samp(avg_modal) / nullif(avg(avg_modal), 0) * 100, 2) AS cv_across_markets_pct,
               round(min(avg_modal), 2) AS lowest_market_mean, round(max(avg_modal), 2) AS highest_market_mean,
               round(avg(spread_pct), 2) AS avg_within_report_spread_pct
        FROM mm GROUP BY 1 ORDER BY 1""", p)


def market_month_distribution(engine: Engine, commodity_id: int, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where()
    p["cid"] = int(commodity_id)
    return _df(engine, f"""
        SELECT o.month_start, o.market_name, round(avg(o.modal_price), 2) AS avg_modal_price
        FROM analytics.v_price_observations o WHERE o.commodity_id = :cid AND {w}
        GROUP BY 1, 2 ORDER BY 1""", p)


def volatility_ranking(engine: Engine, f: Filters = Filters(), min_changes: int = 200) -> pd.DataFrame:
    """Std-dev of day-to-day log changes within market x commodity series (<= 7 days apart)."""
    w, p = f.where()
    p["min_changes"] = min_changes
    return _df(engine, f"""
        WITH s AS (
            SELECT o.market_id, o.commodity_id, o.commodity_name, o.commodity_group, o.price_unit,
                   o.arrival_date, avg(o.modal_price) AS modal
            FROM analytics.v_price_observations o WHERE o.is_quintal_comparable AND {w}
            GROUP BY 1, 2, 3, 4, 5, 6),
        c AS (
            SELECT commodity_name, commodity_group, price_unit, market_id,
                   ln(modal / lag(modal) OVER w) AS lc, arrival_date - lag(arrival_date) OVER w AS gap
            FROM s WINDOW w AS (PARTITION BY market_id, commodity_id ORDER BY arrival_date))
        SELECT commodity_name, commodity_group, price_unit, count(*) AS n_changes,
               count(DISTINCT market_id) AS n_markets,
               round((stddev_samp(lc) * 100)::numeric, 2) AS daily_volatility_pct,
               round((avg(abs(lc)) * 100)::numeric, 2) AS mean_abs_daily_change_pct
        FROM c WHERE lc IS NOT NULL AND gap <= 7
        GROUP BY 1, 2, 3 HAVING count(*) >= :min_changes
        ORDER BY daily_volatility_pct DESC""", p)


# --------------------------------------------------------------------------- data quality
def dq_results(engine: Engine) -> pd.DataFrame:
    return _df(engine, """SELECT check_id, category, description, severity, status, observed_value, expected, details,
                                 checked_at FROM analytics.v_dq_latest_results ORDER BY
                          CASE status WHEN 'fail' THEN 0 WHEN 'warn' THEN 1 ELSE 2 END, category, check_id""")


def load_history(engine: Engine) -> pd.DataFrame:
    return _df(engine, """
        SELECT r.run_id, r.started_at, r.finished_at, r.status, r.files_seen, r.files_loaded,
               max(s.value) FILTER (WHERE s.step_name = 'extract' AND s.metric = 'raw_rows_loaded') AS raw_rows_loaded,
               max(s.value) FILTER (WHERE s.step_name = 'transform' AND s.metric = 'rows_in') AS rows_processed,
               max(s.value) FILTER (WHERE s.step_name = 'fact' AND s.metric = 'rows_inserted') AS fact_rows_inserted,
               max(s.value) FILTER (WHERE s.step_name = 'extract' AND s.metric = 'rebuild') AS rebuild
        FROM audit.etl_run r LEFT JOIN audit.etl_step_stats s USING (run_id)
        GROUP BY 1, 2, 3, 4, 5, 6 ORDER BY r.run_id DESC""")


def disposition_summary(engine: Engine) -> pd.DataFrame:
    return _df(engine, """
        SELECT s.file_name, d.disposition, count(*) AS n_rows
        FROM audit.row_disposition d JOIN raw.market_price_raw r USING (raw_id)
        JOIN audit.source_file s USING (source_file_id)
        GROUP BY 1, 2 ORDER BY 1, 2""")


def quarantine_rows(engine: Engine) -> pd.DataFrame:
    return _df(engine, """SELECT reason, arrival_date_raw, market_raw, commodity_raw, variety_raw, grade_raw,
                                 min_price_raw, max_price_raw, modal_price_raw, source_row_number
                          FROM audit.quarantine_rows ORDER BY reason, arrival_date_raw""")


def conflicts_by_month(engine: Engine) -> pd.DataFrame:
    return _df(engine, "SELECT * FROM analytics.v_dq_conflicts_by_month ORDER BY month_start, scope")


def conflict_examples(engine: Engine, limit: int = 200) -> pd.DataFrame:
    return _df(engine, """
        SELECT conflict_group, kept, arrival_date, district, market_name, market_raw, commodity_code, variety, grade,
               min_price, max_price, modal_price
        FROM audit.price_conflicts ORDER BY run_id, scope, conflict_group, kept DESC LIMIT :l""", {"l": limit})


def coverage_matrix(engine: Engine, f: Filters = Filters()) -> pd.DataFrame:
    w, p = f.where_coverage()
    return _df(engine, f"""
        SELECT c.state, c.district, c.market_name, c.month_start, c.reporting_days, c.district_trading_days,
               c.trading_day_coverage_pct, c.calendar_coverage_pct, c.commodities_reported
        FROM analytics.v_market_reporting_coverage c WHERE {w}
        ORDER BY c.district, c.market_name, c.month_start""", p)


def reporting_gaps(engine: Engine, f: Filters = Filters(), min_gap: int = 14) -> pd.DataFrame:
    parts, p = ["g.gap_days > :g"], {"g": min_gap}
    if f.states:
        parts.append("g.state = ANY(:s)")
        p["s"] = list(f.states)
    if f.districts:
        parts.append("g.district = ANY(:d)")
        p["d"] = list(f.districts)
    return _df(engine, f"""SELECT state, district, market_name, last_report_before_gap, first_report_after_gap, gap_days
                           FROM analytics.v_market_reporting_gaps g WHERE {' AND '.join(parts)}
                           ORDER BY gap_days DESC""", p)


def market_review(engine: Engine) -> pd.DataFrame:
    return _df(engine, """SELECT state, district, market_name, raw_name_count, raw_names, review_candidates,
                                 first_report_date, last_report_date
                          FROM dw.dim_market WHERE needs_review ORDER BY district, market_name""")


def unit_classification(engine: Engine) -> pd.DataFrame:
    return _df(engine, """SELECT c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit, c.unit_confidence,
                                 c.is_quintal_comparable, s.n_observations, s.median_modal_price, r.unit_notes
                          FROM dw.dim_commodity c LEFT JOIN analytics.v_commodity_summary s USING (commodity_id)
                          LEFT JOIN ref.commodity r ON r.commodity_code = c.commodity_code
                          ORDER BY (c.price_unit = 'Rs/quintal'), c.price_unit, c.commodity_name""")


def scale_outliers(engine: Engine) -> pd.DataFrame:
    return _df(engine, """SELECT * FROM analytics.v_price_scale_outliers ORDER BY price_unit, commodity_name, arrival_date""")

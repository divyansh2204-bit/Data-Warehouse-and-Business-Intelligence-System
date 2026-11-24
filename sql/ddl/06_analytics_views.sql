-- ANALYTICAL VIEWS (reusable by the Streamlit dashboard, Power BI and ad-hoc SQL).
--
-- Rules applied in every view:
--   * Prices are UNWEIGHTED averages of market reports (each price report counts once).
--     They are NOT transaction- or arrival-weighted prices: the source has no quantities.
--   * Price aggregates are always partitioned by commodity, and expose price_unit, so prices
--     in different units (Rs/quintal, Rs/head, unverified) are never averaged together.
--
-- The analytics schema is dropped and recreated so view definitions can evolve freely.
DROP SCHEMA IF EXISTS analytics CASCADE;
CREATE SCHEMA analytics;

-- 1. Flat, BI-friendly observation view (one row per fact row).
CREATE VIEW analytics.v_price_observations AS
SELECT f.price_fact_id,
       d.full_date AS arrival_date, d.date_key, d.year, d.quarter, d.month, d.month_name, d.year_month,
       d.month_start, d.day_name, d.fiscal_year, d.imd_season,
       m.market_id, m.market_name, m.district, m.state, m.needs_review AS market_needs_review,
       c.commodity_id, c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit,
       c.is_quintal_comparable,
       v.variety_id, v.variety_name, g.grade_id, g.grade_name,
       f.min_price, f.max_price, f.modal_price, f.price_spread,
       round(f.price_spread / f.modal_price * 100, 2) AS spread_pct_of_modal
FROM dw.fact_market_prices f
JOIN dw.dim_date d      USING (date_key)
JOIN dw.dim_market m    USING (market_id)
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_variety v   USING (variety_id)
JOIN dw.dim_grade g     USING (grade_id);

-- 2. Monthly commodity prices across all markets.
CREATE VIEW analytics.v_monthly_commodity_price AS
SELECT c.commodity_id, c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit,
       c.is_quintal_comparable, d.month_start, d.year_month,
       count(*)                                         AS n_observations,
       count(DISTINCT f.market_id)                      AS n_markets,
       count(DISTINCT f.date_key)                       AS n_reporting_days,
       round(avg(f.modal_price), 2)                     AS avg_modal_price,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.modal_price)::numeric, 2) AS median_modal_price,
       min(f.min_price)                                 AS lowest_min_price,
       max(f.max_price)                                 AS highest_max_price,
       round(stddev_samp(f.modal_price), 2)             AS stddev_modal_price,
       round(stddev_samp(f.modal_price) / nullif(avg(f.modal_price), 0) * 100, 2) AS cv_modal_pct,
       round(avg(f.price_spread), 2)                    AS avg_price_spread
FROM dw.fact_market_prices f
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_date d      USING (date_key)
GROUP BY c.commodity_id, c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit,
         c.is_quintal_comparable, d.month_start, d.year_month;

-- 3. Monthly prices per market x commodity.
CREATE VIEW analytics.v_monthly_market_commodity_price AS
SELECT m.market_id, m.market_name, m.district, m.state,
       c.commodity_id, c.commodity_name, c.commodity_group, c.price_unit, c.is_quintal_comparable,
       d.month_start, d.year_month,
       count(*)                       AS n_observations,
       count(DISTINCT f.date_key)     AS n_reporting_days,
       round(avg(f.modal_price), 2)   AS avg_modal_price,
       min(f.min_price)               AS lowest_min_price,
       max(f.max_price)               AS highest_max_price
FROM dw.fact_market_prices f
JOIN dw.dim_market m    USING (market_id)
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_date d      USING (date_key)
GROUP BY m.market_id, m.market_name, m.district, m.state, c.commodity_id, c.commodity_name,
         c.commodity_group, c.price_unit, c.is_quintal_comparable, d.month_start, d.year_month;

-- 4. Monthly prices per state x commodity.
CREATE VIEW analytics.v_monthly_state_commodity_price AS
SELECT m.state, c.commodity_id, c.commodity_name, c.commodity_group, c.price_unit, c.is_quintal_comparable,
       d.month_start, d.year_month,
       count(*)                     AS n_observations,
       count(DISTINCT f.market_id)  AS n_markets,
       round(avg(f.modal_price), 2) AS avg_modal_price,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.modal_price)::numeric, 2) AS median_modal_price
FROM dw.fact_market_prices f
JOIN dw.dim_market m    USING (market_id)
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_date d      USING (date_key)
GROUP BY m.state, c.commodity_id, c.commodity_name, c.commodity_group, c.price_unit,
         c.is_quintal_comparable, d.month_start, d.year_month;

-- 5. Month-over-month change of the all-market average. Only consecutive months are compared
--    (a gap month yields NULL). Composition-sensitive: markets entering/leaving affect it.
CREATE VIEW analytics.v_commodity_mom_change AS
SELECT x.*,
       round(x.avg_modal_price - x.prev_avg_modal_price, 2) AS mom_change,
       round((x.avg_modal_price / nullif(x.prev_avg_modal_price, 0) - 1) * 100, 2) AS mom_change_pct
FROM (SELECT mc.commodity_id, mc.commodity_name, mc.commodity_group, mc.price_unit, mc.is_quintal_comparable,
             mc.month_start, mc.year_month, mc.n_markets, mc.n_observations, mc.avg_modal_price,
             CASE WHEN lag(mc.month_start) OVER w = (mc.month_start - interval '1 month')::date
                  THEN lag(mc.avg_modal_price) OVER w END AS prev_avg_modal_price
      FROM analytics.v_monthly_commodity_price mc
      WINDOW w AS (PARTITION BY mc.commodity_id ORDER BY mc.month_start)) x;

-- 6. Like-for-like month-over-month change: only markets reporting the commodity in BOTH
--    months are compared (removes market-composition effects).
CREATE VIEW analytics.v_commodity_mom_like_for_like AS
WITH mm AS (
    SELECT market_id, commodity_id, commodity_name, price_unit, is_quintal_comparable, month_start, avg_modal_price
    FROM analytics.v_monthly_market_commodity_price
)
SELECT cur.commodity_id, cur.commodity_name, cur.price_unit, cur.is_quintal_comparable, cur.month_start,
       count(*)                                   AS matched_markets,
       round(avg(cur.avg_modal_price), 2)         AS panel_avg_modal_current,
       round(avg(prev.avg_modal_price), 2)        AS panel_avg_modal_previous,
       round((avg(cur.avg_modal_price) / nullif(avg(prev.avg_modal_price), 0) - 1) * 100, 2) AS panel_mom_change_pct
FROM mm cur
JOIN mm prev ON prev.market_id = cur.market_id AND prev.commodity_id = cur.commodity_id
            AND prev.month_start = (cur.month_start - interval '1 month')::date
GROUP BY cur.commodity_id, cur.commodity_name, cur.price_unit, cur.is_quintal_comparable, cur.month_start;

-- 7. Daily all-market average per commodity with 7- and 30-day rolling averages
--    (calendar windows via RANGE; each reporting day weighs equally).
CREATE VIEW analytics.v_commodity_daily_rolling AS
WITH daily AS (
    SELECT c.commodity_id, c.commodity_name, c.price_unit, c.is_quintal_comparable, d.full_date,
           count(DISTINCT f.market_id) AS n_markets, avg(f.modal_price) AS avg_modal_price
    FROM dw.fact_market_prices f
    JOIN dw.dim_commodity c USING (commodity_id)
    JOIN dw.dim_date d USING (date_key)
    GROUP BY c.commodity_id, c.commodity_name, c.price_unit, c.is_quintal_comparable, d.full_date
)
SELECT commodity_id, commodity_name, price_unit, is_quintal_comparable, full_date, n_markets,
       round(avg_modal_price, 2) AS avg_modal_price,
       round(avg(avg_modal_price) OVER (PARTITION BY commodity_id ORDER BY full_date
             RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW), 2)  AS rolling_7d_avg,
       round(avg(avg_modal_price) OVER (PARTITION BY commodity_id ORDER BY full_date
             RANGE BETWEEN INTERVAL '29 days' PRECEDING AND CURRENT ROW), 2) AS rolling_30d_avg,
       count(*) OVER (PARTITION BY commodity_id ORDER BY full_date
             RANGE BETWEEN INTERVAL '29 days' PRECEDING AND CURRENT ROW)     AS days_in_30d_window
FROM daily;

-- 8. Cross-market price dispersion per commodity and month (based on market monthly means).
CREATE VIEW analytics.v_market_price_dispersion AS
SELECT commodity_id, commodity_name, commodity_group, price_unit, is_quintal_comparable, month_start, year_month,
       count(*)                                                    AS n_markets,
       round(avg(avg_modal_price), 2)                              AS mean_of_market_means,
       round(stddev_samp(avg_modal_price), 2)                      AS stddev_across_markets,
       round(stddev_samp(avg_modal_price) / nullif(avg(avg_modal_price), 0) * 100, 2) AS cv_across_markets_pct,
       min(avg_modal_price)                                        AS lowest_market_mean,
       max(avg_modal_price)                                        AS highest_market_mean,
       round(max(avg_modal_price) / nullif(min(avg_modal_price), 0), 2) AS max_min_ratio,
       round((percentile_cont(0.75) WITHIN GROUP (ORDER BY avg_modal_price)
            - percentile_cont(0.25) WITHIN GROUP (ORDER BY avg_modal_price))::numeric, 2) AS iqr_across_markets
FROM analytics.v_monthly_market_commodity_price
GROUP BY commodity_id, commodity_name, commodity_group, price_unit, is_quintal_comparable, month_start, year_month;

-- 9. Market premium/discount vs the all-market average of the same commodity and month.
CREATE VIEW analytics.v_market_relative_price AS
SELECT mm.*,
       round(avg(mm.avg_modal_price) OVER p, 2) AS all_market_avg_modal,
       round((mm.avg_modal_price / nullif(avg(mm.avg_modal_price) OVER p, 0) - 1) * 100, 2) AS premium_vs_all_markets_pct,
       count(*) OVER p AS markets_in_month
FROM analytics.v_monthly_market_commodity_price mm
WINDOW p AS (PARTITION BY mm.commodity_id, mm.month_start);

-- 10. Seasonal profile: calendar-month index relative to the commodity's mean of monthly averages.
CREATE VIEW analytics.v_seasonal_profile AS
WITH cal AS (
    SELECT commodity_id, commodity_name, commodity_group, price_unit, is_quintal_comparable,
           extract(month FROM month_start)::int AS calendar_month,
           count(*) AS n_years, avg(avg_modal_price) AS avg_modal_price
    FROM analytics.v_monthly_commodity_price
    GROUP BY commodity_id, commodity_name, commodity_group, price_unit, is_quintal_comparable, extract(month FROM month_start)
)
SELECT commodity_id, commodity_name, commodity_group, price_unit, is_quintal_comparable, calendar_month,
       to_char(make_date(2000, calendar_month, 1), 'Mon') AS month_short, n_years,
       round(avg_modal_price, 2) AS avg_modal_price,
       round(avg_modal_price / nullif(avg(avg_modal_price) OVER (PARTITION BY commodity_id), 0) * 100, 1) AS seasonal_index,
       count(*) OVER (PARTITION BY commodity_id) AS months_with_data
FROM cal;

-- 11. Market reporting coverage per month, inside each market's active span.
--     calendar coverage = reporting days / days in month
--     trading-day coverage = reporting days / days on which ANY market of the same district reported
CREATE VIEW analytics.v_market_reporting_coverage AS
WITH months AS (SELECT DISTINCT month_start, (month_start + interval '1 month - 1 day')::date AS month_end
                FROM dw.dim_date),
span AS (SELECT market_id, market_name, district, state,
                date_trunc('month', first_report_date)::date AS first_month,
                date_trunc('month', last_report_date)::date AS last_month
         FROM dw.dim_market WHERE first_report_date IS NOT NULL),
activity AS (SELECT f.market_id, d.month_start, count(DISTINCT f.date_key) AS reporting_days,
                    count(DISTINCT f.commodity_id) AS commodities_reported, count(*) AS n_observations
             FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)
             GROUP BY f.market_id, d.month_start),
district_days AS (SELECT m.district, d.month_start, count(DISTINCT f.date_key) AS district_trading_days
                  FROM dw.fact_market_prices f JOIN dw.dim_market m USING (market_id)
                  JOIN dw.dim_date d USING (date_key) GROUP BY m.district, d.month_start)
SELECT s.market_id, s.market_name, s.district, s.state, mo.month_start, to_char(mo.month_start, 'YYYY-MM') AS year_month,
       extract(day FROM mo.month_end)::int                 AS days_in_month,
       coalesce(dd.district_trading_days, 0)               AS district_trading_days,
       coalesce(a.reporting_days, 0)                       AS reporting_days,
       coalesce(a.commodities_reported, 0)                 AS commodities_reported,
       coalesce(a.n_observations, 0)                       AS n_observations,
       round(coalesce(a.reporting_days, 0)::numeric / extract(day FROM mo.month_end) * 100, 1) AS calendar_coverage_pct,
       round(coalesce(a.reporting_days, 0)::numeric / nullif(dd.district_trading_days, 0) * 100, 1) AS trading_day_coverage_pct
FROM span s
JOIN months mo ON mo.month_start BETWEEN s.first_month AND s.last_month
LEFT JOIN activity a ON a.market_id = s.market_id AND a.month_start = mo.month_start
LEFT JOIN district_days dd ON dd.district = s.district AND dd.month_start = mo.month_start;

-- 12. Reporting gaps: consecutive reporting dates of a market more than 7 days apart.
CREATE VIEW analytics.v_market_reporting_gaps AS
WITH days AS (SELECT DISTINCT f.market_id, d.full_date
              FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)),
seq AS (SELECT market_id, full_date, lag(full_date) OVER (PARTITION BY market_id ORDER BY full_date) AS prev_date
        FROM days)
SELECT m.market_id, m.market_name, m.district, m.state, s.prev_date AS last_report_before_gap,
       s.full_date AS first_report_after_gap, (s.full_date - s.prev_date - 1) AS gap_days
FROM seq s JOIN dw.dim_market m USING (market_id)
WHERE s.prev_date IS NOT NULL AND s.full_date - s.prev_date - 1 > 7;

-- 13. Completeness of each market x commodity series (months reported within its span).
CREATE VIEW analytics.v_series_completeness AS
SELECT market_id, market_name, district, state, commodity_id, commodity_name, price_unit,
       min(month_start) AS first_month, max(month_start) AS last_month,
       (extract(year FROM age(max(month_start), min(month_start))) * 12
        + extract(month FROM age(max(month_start), min(month_start))))::int + 1 AS months_in_span,
       count(*) AS months_reported,
       round(count(*)::numeric / ((extract(year FROM age(max(month_start), min(month_start))) * 12
        + extract(month FROM age(max(month_start), min(month_start)))) + 1) * 100, 1) AS completeness_pct,
       sum(n_observations) AS n_observations
FROM analytics.v_monthly_market_commodity_price
GROUP BY market_id, market_name, district, state, commodity_id, commodity_name, price_unit;

-- 14. Monthly dataset coverage summary (observations, markets, commodities; change vs prior month).
CREATE VIEW analytics.v_monthly_coverage_summary AS
WITH m AS (
    SELECT d.month_start, to_char(d.month_start, 'YYYY-MM') AS year_month, count(*) AS n_observations,
           count(DISTINCT f.market_id) AS reporting_markets, count(DISTINCT f.commodity_id) AS commodities,
           count(DISTINCT f.date_key) AS reporting_days
    FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)
    GROUP BY d.month_start
)
SELECT m.*,
       (SELECT count(*) FROM dw.dim_market dm
         WHERE m.month_start BETWEEN date_trunc('month', dm.first_report_date) AND date_trunc('month', dm.last_report_date)
       ) AS markets_in_active_span,
       lag(n_observations) OVER (ORDER BY month_start) AS prev_n_observations,
       round((n_observations::numeric / nullif(lag(n_observations) OVER (ORDER BY month_start), 0) - 1) * 100, 1)
           AS observations_change_pct
FROM m;

-- 15. Per-commodity summary.
CREATE VIEW analytics.v_commodity_summary AS
SELECT c.commodity_id, c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit, c.unit_confidence,
       c.is_quintal_comparable, c.name_variants,
       count(*) AS n_observations, count(DISTINCT f.market_id) AS n_markets,
       min(d.full_date) AS first_report_date, max(d.full_date) AS last_report_date,
       round(avg(f.modal_price), 2) AS avg_modal_price,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.modal_price)::numeric, 2) AS median_modal_price,
       min(f.min_price) AS lowest_min_price, max(f.max_price) AS highest_max_price,
       round(stddev_samp(f.modal_price) / nullif(avg(f.modal_price), 0) * 100, 2) AS cv_modal_pct
FROM dw.fact_market_prices f
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_date d USING (date_key)
GROUP BY c.commodity_id, c.commodity_code, c.commodity_name, c.commodity_group, c.price_unit, c.unit_confidence,
         c.is_quintal_comparable, c.name_variants;

-- 16. Highest and lowest single reports per commodity (with where/when).
CREATE VIEW analytics.v_price_extremes AS
WITH ranked AS (
    SELECT o.*, row_number() OVER (PARTITION BY commodity_id ORDER BY max_price DESC, arrival_date, price_fact_id) AS r_high,
                row_number() OVER (PARTITION BY commodity_id ORDER BY min_price ASC, arrival_date, price_fact_id)  AS r_low
    FROM analytics.v_price_observations o
)
SELECT commodity_id, commodity_name, price_unit, 'highest_max_price' AS extreme_type, max_price AS price,
       arrival_date, market_name, district, state, variety_name, grade_name
FROM ranked WHERE r_high = 1
UNION ALL
SELECT commodity_id, commodity_name, price_unit, 'lowest_min_price', min_price,
       arrival_date, market_name, district, state, variety_name, grade_name
FROM ranked WHERE r_low = 1;

-- 17. Suspected unit/scale outliers: modal price more than N x above or below the commodity median.
--     Flagged only; rows are kept in the fact table. N = 20 (configs/pipeline.yaml: scale_outlier_ratio).
CREATE VIEW analytics.v_price_scale_outliers AS
WITH med AS (SELECT commodity_id, percentile_cont(0.5) WITHIN GROUP (ORDER BY modal_price) AS median_modal
             FROM dw.fact_market_prices GROUP BY commodity_id)
SELECT o.price_fact_id, o.arrival_date, o.market_name, o.district, o.commodity_name, o.price_unit,
       o.variety_name, o.grade_name, o.modal_price, round(med.median_modal::numeric, 2) AS commodity_median_modal,
       round(o.modal_price / nullif(med.median_modal, 0)::numeric, 3) AS ratio_to_median
FROM analytics.v_price_observations o JOIN med USING (commodity_id)
WHERE o.modal_price > med.median_modal * 20 OR o.modal_price < med.median_modal / 20;

-- 18. Headline KPIs (single row).
CREATE VIEW analytics.v_kpi_overview AS
SELECT (SELECT count(*) FROM dw.fact_market_prices)                                   AS n_observations,
       (SELECT count(DISTINCT market_id) FROM dw.fact_market_prices)                  AS n_reporting_markets,
       (SELECT count(DISTINCT commodity_id) FROM dw.fact_market_prices)               AS n_commodities,
       (SELECT count(DISTINCT variety_id) FROM dw.fact_market_prices)                 AS n_varieties,
       (SELECT count(DISTINCT state) FROM dw.dim_market)                              AS n_states,
       (SELECT count(DISTINCT (state, district)) FROM dw.dim_market)                  AS n_districts,
       (SELECT min(d.full_date) FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key)) AS first_date,
       (SELECT max(d.full_date) FROM dw.fact_market_prices JOIN dw.dim_date d USING (date_key)) AS last_date,
       (SELECT count(DISTINCT date_key) FROM dw.fact_market_prices)                   AS n_reporting_days,
       (SELECT count(*) FROM dw.dim_market WHERE needs_review)                        AS markets_needing_review,
       (SELECT count(*) FROM dw.fact_market_prices f JOIN dw.dim_commodity c USING (commodity_id)
         WHERE NOT c.is_quintal_comparable)                                           AS observations_non_quintal,
       (SELECT count(*) FROM audit.quarantine_rows)                                   AS quarantined_rows,
       (SELECT count(DISTINCT (run_id, scope, conflict_group)) FROM audit.price_conflicts) AS conflict_groups;

-- 19. Data-quality helper views over the audit tables.
CREATE VIEW analytics.v_dq_quarantine_summary AS
SELECT reason, count(*) AS n_rows, min(arrival_date_raw) AS example_date_raw
FROM audit.quarantine_rows GROUP BY reason;

CREATE VIEW analytics.v_dq_conflicts_by_month AS
SELECT date_trunc('month', arrival_date)::date AS month_start, scope,
       count(DISTINCT (run_id, conflict_group)) AS conflict_groups,
       count(*) FILTER (WHERE NOT kept) AS rows_discarded
FROM audit.price_conflicts GROUP BY 1, 2;

CREATE VIEW analytics.v_dq_latest_results AS
SELECT r.dq_run_id, r.checked_at, x.check_id, x.category, x.description, x.severity, x.status,
       x.observed_value, x.expected, x.details
FROM audit.dq_result x JOIN audit.dq_run r USING (dq_run_id)
WHERE r.dq_run_id = (SELECT max(dq_run_id) FROM audit.dq_run);

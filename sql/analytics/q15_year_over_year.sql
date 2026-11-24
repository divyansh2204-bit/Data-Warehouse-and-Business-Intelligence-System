-- Q15 Year-over-year comparison on the same calendar months present in both years
-- (Jan-Oct for this dataset). Technique: CTEs + conditional aggregation.
WITH months_both AS (
    SELECT month FROM dw.dim_date d JOIN dw.fact_market_prices f USING (date_key)
    GROUP BY month HAVING count(DISTINCT year) >= 2
),
ylast AS (SELECT max(year) AS y FROM dw.dim_date d JOIN dw.fact_market_prices f USING (date_key)),
agg AS (
    SELECT c.commodity_name, c.price_unit, d.year, count(*) AS n_obs, avg(f.modal_price) AS avg_modal
    FROM dw.fact_market_prices f
    JOIN dw.dim_date d USING (date_key)
    JOIN dw.dim_commodity c USING (commodity_id)
    WHERE d.month IN (SELECT month FROM months_both) AND c.is_quintal_comparable
    GROUP BY c.commodity_name, c.price_unit, d.year
)
SELECT a.commodity_name, a.price_unit,
       round(max(avg_modal) FILTER (WHERE year = y - 1), 2) AS avg_modal_prev_year,
       round(max(avg_modal) FILTER (WHERE year = y), 2)     AS avg_modal_latest_year,
       round((max(avg_modal) FILTER (WHERE year = y) / nullif(max(avg_modal) FILTER (WHERE year = y - 1), 0) - 1) * 100, 1) AS yoy_change_pct,
       sum(n_obs)::int AS n_observations
FROM agg a CROSS JOIN ylast
GROUP BY a.commodity_name, a.price_unit
HAVING count(*) = 2 AND min(n_obs) >= 100
ORDER BY n_observations DESC
LIMIT 25;

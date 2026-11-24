-- Q02 State-wise comparison: average modal price per state for commodities reported in BOTH
-- states during the last 6 months of data. Technique: CTE + conditional aggregation (FILTER).
WITH bounds AS (
    SELECT (date_trunc('month', max(d.full_date)) - interval '5 months')::date AS from_month
    FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)
),
by_state AS (
    SELECT c.commodity_name, c.price_unit, m.state, count(*) AS n_obs, avg(f.modal_price) AS avg_modal
    FROM dw.fact_market_prices f
    JOIN dw.dim_market m USING (market_id)
    JOIN dw.dim_commodity c USING (commodity_id)
    JOIN dw.dim_date d USING (date_key)
    CROSS JOIN bounds b
    WHERE d.month_start >= b.from_month AND c.is_quintal_comparable
    GROUP BY c.commodity_name, c.price_unit, m.state
)
SELECT commodity_name, price_unit,
       round(avg(avg_modal) FILTER (WHERE state = 'Karnataka'), 2)   AS karnataka_avg_modal,
       round(avg(avg_modal) FILTER (WHERE state = 'Maharashtra'), 2) AS maharashtra_avg_modal,
       sum(n_obs) FILTER (WHERE state = 'Karnataka')::int            AS karnataka_obs,
       sum(n_obs) FILTER (WHERE state = 'Maharashtra')::int          AS maharashtra_obs,
       round((avg(avg_modal) FILTER (WHERE state = 'Karnataka')
            / nullif(avg(avg_modal) FILTER (WHERE state = 'Maharashtra'), 0) - 1) * 100, 1) AS karnataka_vs_maharashtra_pct
FROM by_state
GROUP BY commodity_name, price_unit
HAVING count(DISTINCT state) = 2 AND min(n_obs) >= 30
ORDER BY least(sum(n_obs) FILTER (WHERE state = 'Karnataka'), sum(n_obs) FILTER (WHERE state = 'Maharashtra')) DESC;

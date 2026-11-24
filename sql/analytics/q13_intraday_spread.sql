-- Q13 Within-report price spread (max - min) relative to the modal price, by commodity group
-- (Rs/quintal commodities only). Technique: GROUP BY with percentiles.
SELECT c.commodity_group,
       count(*)                                                                 AS n_observations,
       count(DISTINCT c.commodity_id)                                           AS n_commodities,
       round(avg(f.price_spread / f.modal_price) * 100, 1)                      AS avg_spread_pct_of_modal,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY f.price_spread / f.modal_price) * 100)::numeric, 1) AS median_spread_pct,
       round(avg(CASE WHEN f.price_spread = 0 THEN 1 ELSE 0 END) * 100, 1)      AS pct_reports_with_zero_spread
FROM dw.fact_market_prices f
JOIN dw.dim_commodity c USING (commodity_id)
WHERE c.is_quintal_comparable
GROUP BY c.commodity_group
ORDER BY avg_spread_pct_of_modal DESC;

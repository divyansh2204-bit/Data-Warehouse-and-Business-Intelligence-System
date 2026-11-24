-- Q07 Largest month-over-month changes in the latest month of data (commodities reported in
-- >= 5 markets in both months). Technique: LAG() window function (inside the view) + ranking.
WITH latest AS (SELECT max(month_start) AS m FROM analytics.v_commodity_mom_change)
SELECT commodity_name, price_unit, year_month, n_markets, prev_avg_modal_price, avg_modal_price,
       mom_change, mom_change_pct,
       CASE WHEN mom_change_pct > 0 THEN 'increase' ELSE 'decrease' END AS direction
FROM analytics.v_commodity_mom_change, latest
WHERE month_start = latest.m AND is_quintal_comparable AND n_markets >= 5 AND mom_change_pct IS NOT NULL
ORDER BY abs(mom_change_pct) DESC
LIMIT 20;

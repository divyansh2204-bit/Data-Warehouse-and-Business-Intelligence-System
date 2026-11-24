-- Q09 Daily all-market Tomato price with 7-day and 30-day rolling averages for the last 60
-- days of data. Technique: RANGE-based calendar window frames (inside view).
SELECT commodity_name, price_unit, full_date, n_markets, avg_modal_price, rolling_7d_avg, rolling_30d_avg,
       round((avg_modal_price / nullif(rolling_30d_avg, 0) - 1) * 100, 1) AS pct_vs_30d_avg
FROM analytics.v_commodity_daily_rolling
WHERE commodity_name = 'Tomato'
  AND full_date > (SELECT max(full_date) FROM analytics.v_commodity_daily_rolling) - 60
ORDER BY full_date;

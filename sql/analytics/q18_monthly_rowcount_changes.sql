-- Q18 Monthly observation counts with change versus the previous month and markets active,
-- flagging months whose count moved by more than 20%. Technique: view + CASE.
SELECT year_month, n_observations, prev_n_observations, observations_change_pct,
       reporting_markets, markets_in_active_span, commodities, reporting_days,
       CASE WHEN abs(observations_change_pct) > 20 THEN 'check' ELSE 'ok' END AS flag
FROM analytics.v_monthly_coverage_summary
ORDER BY month_start;

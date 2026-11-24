-- Q11 Reporting coverage of each market over the last 3 months of data: reporting days versus
-- calendar days and versus district trading days. Technique: view with calendar spine.
SELECT state, district, market_name, year_month, reporting_days, days_in_month, district_trading_days,
       calendar_coverage_pct, trading_day_coverage_pct, commodities_reported
FROM analytics.v_market_reporting_coverage
WHERE month_start > (SELECT max(month_start) FROM analytics.v_market_reporting_coverage) - interval '3 months'
ORDER BY trading_day_coverage_pct NULLS FIRST, state, district, market_name, year_month;

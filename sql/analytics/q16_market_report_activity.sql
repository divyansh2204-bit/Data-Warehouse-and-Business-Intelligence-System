-- Q16 Market reporting activity: observations, commodities and reporting days per market.
-- NOTE: these are counts of price REPORTS, not traded volumes or market share.
-- Technique: aggregation + window share of reports + DENSE_RANK within state.
SELECT m.state, m.district, m.market_name, m.raw_name_count, m.needs_review,
       count(*)                                     AS n_observations,
       count(DISTINCT f.commodity_id)               AS n_commodities,
       count(DISTINCT f.date_key)                   AS reporting_days,
       min(d.full_date) AS first_report, max(d.full_date) AS last_report,
       round(count(*)::numeric / sum(count(*)) OVER (PARTITION BY m.state) * 100, 2) AS pct_of_state_reports,
       dense_rank() OVER (PARTITION BY m.state ORDER BY count(*) DESC) AS rank_in_state
FROM dw.fact_market_prices f
JOIN dw.dim_market m USING (market_id)
JOIN dw.dim_date d USING (date_key)
GROUP BY m.state, m.district, m.market_name, m.raw_name_count, m.needs_review
ORDER BY m.state, rank_in_state;

-- Q06 Cross-market price dispersion: the 15 commodity-months with the highest coefficient of
-- variation across markets (at least 5 markets). Technique: view over GROUP BY of market means.
SELECT commodity_name, price_unit, year_month, n_markets, mean_of_market_means,
       stddev_across_markets, cv_across_markets_pct, lowest_market_mean, highest_market_mean, max_min_ratio
FROM analytics.v_market_price_dispersion
WHERE is_quintal_comparable AND n_markets >= 5
ORDER BY cv_across_markets_pct DESC NULLS LAST
LIMIT 15;

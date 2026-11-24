-- Q03 Market-wise variation for Onion: each market's average modal price, its deviation from
-- the cross-market mean and its rank. Technique: aggregation + window functions (AVG OVER, RANK).
WITH per_market AS (
    SELECT m.market_name, m.district, m.state, count(*) AS n_obs,
           avg(f.modal_price) AS avg_modal, stddev_samp(f.modal_price) AS sd_modal
    FROM dw.fact_market_prices f
    JOIN dw.dim_market m USING (market_id)
    JOIN dw.dim_commodity c USING (commodity_id)
    WHERE c.commodity_name = 'Onion'
    GROUP BY m.market_name, m.district, m.state
    HAVING count(*) >= 50
)
SELECT market_name, district, state, n_obs,
       round(avg_modal, 2)                                         AS avg_modal_price,
       round(sd_modal / nullif(avg_modal, 0) * 100, 1)             AS within_market_cv_pct,
       round(avg(avg_modal) OVER (), 2)                            AS cross_market_mean,
       round((avg_modal / avg(avg_modal) OVER () - 1) * 100, 1)    AS deviation_from_mean_pct,
       rank() OVER (ORDER BY avg_modal DESC)                       AS price_rank
FROM per_market
ORDER BY price_rank;

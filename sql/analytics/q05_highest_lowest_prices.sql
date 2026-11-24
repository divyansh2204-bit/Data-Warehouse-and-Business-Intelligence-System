-- Q05 Highest and lowest reported prices per commodity with market and date
-- (top 20 Rs/quintal commodities by observations). Technique: ROW_NUMBER() + CTE.
WITH top AS (
    SELECT commodity_id FROM analytics.v_commodity_summary
    WHERE is_quintal_comparable ORDER BY n_observations DESC LIMIT 20
),
ranked AS (
    SELECT o.commodity_name, o.price_unit, o.arrival_date, o.market_name, o.min_price, o.max_price,
           row_number() OVER (PARTITION BY o.commodity_id ORDER BY o.max_price DESC, o.arrival_date) AS rn_high,
           row_number() OVER (PARTITION BY o.commodity_id ORDER BY o.min_price ASC, o.arrival_date)  AS rn_low
    FROM analytics.v_price_observations o JOIN top USING (commodity_id)
)
SELECT h.commodity_name, h.price_unit,
       h.max_price AS highest_max_price, h.market_name AS highest_market, h.arrival_date AS highest_date,
       l.min_price AS lowest_min_price,  l.market_name AS lowest_market,  l.arrival_date AS lowest_date
FROM ranked h
JOIN ranked l ON l.commodity_name = h.commodity_name AND l.rn_low = 1
WHERE h.rn_high = 1
ORDER BY h.commodity_name;

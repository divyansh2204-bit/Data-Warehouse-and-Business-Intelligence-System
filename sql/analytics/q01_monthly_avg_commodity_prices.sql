-- Q01 Monthly average modal price for the 10 most-reported Rs/quintal commodities.
-- Unweighted mean of market reports. Technique: CTE + join + GROUP BY.
WITH top_commodities AS (
    SELECT f.commodity_id
    FROM dw.fact_market_prices f
    JOIN dw.dim_commodity c USING (commodity_id)
    WHERE c.is_quintal_comparable
    GROUP BY f.commodity_id
    ORDER BY count(*) DESC
    LIMIT 10
)
SELECT c.commodity_name, c.price_unit, d.year_month,
       count(*)                      AS n_observations,
       count(DISTINCT f.market_id)   AS n_markets,
       round(avg(f.modal_price), 2)  AS avg_modal_price
FROM dw.fact_market_prices f
JOIN top_commodities t USING (commodity_id)
JOIN dw.dim_commodity c USING (commodity_id)
JOIN dw.dim_date d USING (date_key)
GROUP BY c.commodity_name, c.price_unit, d.year_month
ORDER BY c.commodity_name, d.year_month;

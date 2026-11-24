-- Q17 Day-to-day price volatility: standard deviation of daily log changes of the modal price
-- within each market x commodity series (consecutive reports <= 7 days apart), summarised per
-- commodity. Technique: LAG() + LN() + nested aggregation.
WITH series AS (
    SELECT f.market_id, f.commodity_id, d.full_date, avg(f.modal_price) AS modal
    FROM dw.fact_market_prices f JOIN dw.dim_date d USING (date_key)
    GROUP BY f.market_id, f.commodity_id, d.full_date
),
chg AS (
    SELECT market_id, commodity_id,
           ln(modal / lag(modal) OVER w) AS log_change,
           full_date - lag(full_date) OVER w AS days_apart
    FROM series WINDOW w AS (PARTITION BY market_id, commodity_id ORDER BY full_date)
)
SELECT c.commodity_name, c.price_unit,
       count(*)                                         AS n_changes,
       count(DISTINCT ch.market_id)                     AS n_markets,
       round((stddev_samp(ch.log_change) * 100)::numeric, 2) AS volatility_pct,
       round((avg(abs(ch.log_change)) * 100)::numeric, 2)    AS mean_abs_change_pct
FROM chg ch JOIN dw.dim_commodity c USING (commodity_id)
WHERE ch.log_change IS NOT NULL AND ch.days_apart <= 7 AND c.is_quintal_comparable
GROUP BY c.commodity_name, c.price_unit
HAVING count(*) >= 500
ORDER BY volatility_pct DESC;

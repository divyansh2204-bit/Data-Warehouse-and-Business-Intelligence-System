-- Q04 Price trend for key vegetables (Onion, Tomato, Potato): monthly mean and a 3-month
-- moving average. Technique: view + window frame ROWS BETWEEN 2 PRECEDING.
SELECT commodity_name, price_unit, year_month, n_markets, avg_modal_price,
       round(avg(avg_modal_price) OVER (PARTITION BY commodity_name ORDER BY month_start
                                        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m,
       count(*) OVER (PARTITION BY commodity_name ORDER BY month_start
                      ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)                         AS months_in_window
FROM analytics.v_monthly_commodity_price
WHERE commodity_name IN ('Onion', 'Tomato', 'Potato')
ORDER BY commodity_name, month_start;

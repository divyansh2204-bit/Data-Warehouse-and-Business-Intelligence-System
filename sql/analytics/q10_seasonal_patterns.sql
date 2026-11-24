-- Q10 Seasonal pattern: calendar-month price index (100 = commodity's mean of monthly averages)
-- for major vegetables, pivoted to one row per commodity. Technique: view + FILTER pivot.
SELECT commodity_name, price_unit,
       max(seasonal_index) FILTER (WHERE calendar_month = 1)  AS jan,
       max(seasonal_index) FILTER (WHERE calendar_month = 2)  AS feb,
       max(seasonal_index) FILTER (WHERE calendar_month = 3)  AS mar,
       max(seasonal_index) FILTER (WHERE calendar_month = 4)  AS apr,
       max(seasonal_index) FILTER (WHERE calendar_month = 5)  AS may,
       max(seasonal_index) FILTER (WHERE calendar_month = 6)  AS jun,
       max(seasonal_index) FILTER (WHERE calendar_month = 7)  AS jul,
       max(seasonal_index) FILTER (WHERE calendar_month = 8)  AS aug,
       max(seasonal_index) FILTER (WHERE calendar_month = 9)  AS sep,
       max(seasonal_index) FILTER (WHERE calendar_month = 10) AS oct,
       max(seasonal_index) FILTER (WHERE calendar_month = 11) AS nov,
       max(seasonal_index) FILTER (WHERE calendar_month = 12) AS dec,
       min(n_years) AS min_years_per_month
FROM analytics.v_seasonal_profile
WHERE commodity_name IN ('Onion', 'Tomato', 'Potato', 'Cabbage', 'Cauliflower', 'Brinjal', 'Green Chilli', 'Garlic')
GROUP BY commodity_name, price_unit
ORDER BY commodity_name;

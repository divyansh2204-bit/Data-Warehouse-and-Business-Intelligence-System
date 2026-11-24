-- Q12 Longest reporting gaps (> 14 days without any report) per market.
-- Technique: LAG() over distinct reporting dates (inside view) + ROW_NUMBER to keep the top 3.
WITH g AS (
    SELECT *, row_number() OVER (PARTITION BY market_id ORDER BY gap_days DESC) AS rn
    FROM analytics.v_market_reporting_gaps
    WHERE gap_days > 14
)
SELECT state, district, market_name, last_report_before_gap, first_report_after_gap, gap_days
FROM g WHERE rn <= 3
ORDER BY gap_days DESC, market_name;

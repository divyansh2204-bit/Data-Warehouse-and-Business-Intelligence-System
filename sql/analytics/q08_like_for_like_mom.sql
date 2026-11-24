-- Q08 Composition-adjusted ("like-for-like") month-over-month change versus the simple
-- all-market change, for Onion. Only markets reporting in both months enter the panel.
-- Technique: self-join of monthly market series (inside view) + join of two views.
SELECT s.commodity_name, s.year_month, s.n_markets AS markets_current_month,
       l.matched_markets, s.mom_change_pct AS simple_mom_pct, l.panel_mom_change_pct AS like_for_like_mom_pct,
       round(s.mom_change_pct - l.panel_mom_change_pct, 2) AS composition_effect_pct_points
FROM analytics.v_commodity_mom_change s
JOIN analytics.v_commodity_mom_like_for_like l USING (commodity_id, month_start)
WHERE s.commodity_name = 'Onion'
ORDER BY s.month_start;

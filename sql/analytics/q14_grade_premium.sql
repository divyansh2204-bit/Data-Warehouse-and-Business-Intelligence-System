-- Q14 Grade premium: FAQ versus Non-FAQ modal price where both grades were reported for the
-- same commodity, market and date. Technique: self-join on the fact table.
SELECT c.commodity_name, c.price_unit,
       count(*)                                          AS matched_pairs,
       count(DISTINCT a.market_id)                       AS n_markets,
       round(avg(a.modal_price), 2)                      AS avg_faq_modal,
       round(avg(b.modal_price), 2)                      AS avg_non_faq_modal,
       round(avg(a.modal_price / b.modal_price - 1) * 100, 1) AS avg_faq_premium_pct
FROM dw.fact_market_prices a
JOIN dw.dim_grade ga ON ga.grade_id = a.grade_id AND ga.grade_name = 'FAQ'
JOIN dw.fact_market_prices b
  ON b.date_key = a.date_key AND b.market_id = a.market_id AND b.commodity_id = a.commodity_id
 AND b.variety_id = a.variety_id
JOIN dw.dim_grade gb ON gb.grade_id = b.grade_id AND gb.grade_name = 'Non-FAQ'
JOIN dw.dim_commodity c ON c.commodity_id = a.commodity_id
GROUP BY c.commodity_name, c.price_unit
HAVING count(*) >= 20
ORDER BY matched_pairs DESC;

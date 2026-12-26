-- Q7: Which city has the most negative contribution margin per night order?
-- Ranked worst (most negative) to best, leading with literal cost_sheet.json (Q6 primary)
-- and showing Option B (22% refund) and Option A (100% refund) side-by-side.
SELECT
    city,
    COUNT(*) AS night_orders,
    ROUND(AVG(night_store_cost), 2) AS avg_store_cost_per_order,
    ROUND(AVG(cm_no_refund), 2) AS cm_per_night_order_literal,
    ROUND(AVG(contribution_margin), 2) AS cm_per_night_order_opt_b_22pct,
    ROUND(AVG(cm_full_refund), 2) AS cm_per_night_order_opt_a_100pct
FROM 'data/clean/margin_by_order.parquet'
WHERE is_post_launch = TRUE
  AND is_night = TRUE
GROUP BY city
ORDER BY cm_per_night_order_literal ASC;

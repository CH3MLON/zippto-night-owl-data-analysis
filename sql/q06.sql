-- Q6: Contribution margin per order for night and day orders since launch.
-- Primary: Literal cost_sheet.json & Q6 wording (0% refund deducted:
--          Net revenue = 22% * (GMV - discount) + delivery_fee).
-- Sensitivity / M2 refund-adjusted columns included side-by-side:
--   - cm_per_order_m2_opt_b_22pct (22% * refund_amount deducted)
--   - cm_per_order_opt_a_100pct   (100% * refund_amount deducted)
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS window_name,
    COUNT(*) AS orders,
    ROUND(AVG(cm_no_refund), 2) AS cm_per_order_literal_cost_sheet,
    ROUND(AVG(contribution_margin), 2) AS cm_per_order_m2_opt_b_22pct,
    ROUND(AVG(cm_full_refund), 2) AS cm_per_order_opt_a_100pct
FROM 'data/clean/margin_by_order.parquet'
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

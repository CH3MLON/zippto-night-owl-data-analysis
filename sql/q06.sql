-- Q6: Contribution margin per order for night and day orders since launch.
-- Primary: Option B (22% x refund_amount). Sensitivity: Option A (100%) and 0%.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS window_name,
    COUNT(*) AS orders,
    ROUND(AVG(contribution_margin), 2) AS cm_per_order_opt_b_22pct,
    ROUND(AVG(cm_full_refund), 2) AS cm_per_order_opt_a_100pct,
    ROUND(AVG(cm_no_refund), 2) AS cm_per_order_no_refund
FROM 'data/clean/margin_by_order.parquet'
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

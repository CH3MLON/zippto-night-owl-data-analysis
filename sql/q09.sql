-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
-- Refunds inherit their parent order's IST window in Stage 01.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS window_name,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM 'data/clean/margin_by_order.parquet'
WHERE is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

-- Q3: Share of orders since launch that are night orders (%).
SELECT
    COUNT(*) AS total_orders,
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
FROM 'data/clean/orders_clean.parquet'
WHERE status = 'DELIVERED'
  AND is_post_launch = TRUE;

-- Q5: On-time % (delivered within the promised minutes) for night and day orders since launch.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS window_name,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM 'data/clean/orders_clean.parquet'
WHERE status = 'DELIVERED'
  AND is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

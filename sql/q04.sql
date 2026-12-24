-- Q4: Average order value (GMV) of night and of day orders since launch.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS window_name,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(MEDIAN(gmv), 2) AS median_gmv
FROM 'data/clean/orders_clean.parquet'
WHERE status = 'DELIVERED'
  AND is_post_launch = TRUE
GROUP BY is_night
ORDER BY is_night DESC;

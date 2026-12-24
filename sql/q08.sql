-- Q8: Night repeat rate: of customers with a night order since launch, what % placed 2 or more?
WITH night_users AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM 'data/clean/orders_clean.parquet'
    WHERE status = 'DELIVERED'
      AND is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM night_users;

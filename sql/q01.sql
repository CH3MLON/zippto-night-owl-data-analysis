-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT
    COUNT(*) AS delivered_orders
FROM 'data/clean/orders_clean.parquet'
WHERE status = 'DELIVERED';

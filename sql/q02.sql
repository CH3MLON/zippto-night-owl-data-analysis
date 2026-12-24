-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    city,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS rank
FROM 'data/clean/margin_by_order.parquet'
WHERE is_post_launch = TRUE
GROUP BY city
ORDER BY net_gmv DESC;

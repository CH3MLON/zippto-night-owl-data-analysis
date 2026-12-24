-- Q12: Experiment: night orders per assigned user in free_delivery and control since launch, and % lift.
-- Denominator is ALL assigned users (42,000), including users with zero orders.
WITH user_night AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM 'data/clean/orders_clean.parquet'
    WHERE status = 'DELIVERED'
      AND is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
),
arm_stats AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(u.night_orders, 0)) AS total_night_orders,
        SUM(COALESCE(u.night_orders, 0)) * 1.0 / COUNT(*) AS night_orders_per_assigned_user
    FROM read_csv_auto('data/raw/experiment_assignment.csv') AS e
    LEFT JOIN user_night AS u
        ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
)
SELECT
    a.experiment_group,
    a.assigned_users,
    a.total_night_orders,
    ROUND(a.night_orders_per_assigned_user, 6) AS night_orders_per_assigned_user,
    ROUND(
        100.0 * (
            a.night_orders_per_assigned_user
            / MAX(CASE WHEN a.experiment_group = 'control' THEN a.night_orders_per_assigned_user END) OVER ()
            - 1.0
        ),
        2
    ) AS pct_lift_vs_control
FROM arm_stats AS a
ORDER BY a.experiment_group DESC;

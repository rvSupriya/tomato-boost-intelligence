SELECT
    SUM(total_orders) AS total_orders,
    SUM(cancelled_orders) AS cancelled_orders,
    SUM(payment_failed_orders) AS payment_failed_orders,

    ROUND(
        100.0 * SUM(cancelled_orders)
        / NULLIF(SUM(total_orders), 0),
        4
    ) AS cancellation_pct,

    ROUND(
        100.0 * SUM(payment_failed_orders)
        / NULLIF(SUM(total_orders), 0),
        4
    ) AS payment_failure_pct

FROM analytics.mart_city_daily;
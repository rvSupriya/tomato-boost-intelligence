CREATE OR REPLACE TABLE analytics.mart_city_platform_daily AS

WITH orders AS (

    SELECT
        city,
        date_key,
        platform,
        app_version,

        SUM(order_count) AS total_orders,

        SUM(delivered_order_count) AS delivered_orders,

        SUM(cancelled_order_count) AS cancelled_orders,

        SUM(payment_failed_order_count) AS payment_failed_orders,

        SUM(delivered_gmv_inr) AS gmv_inr

    FROM analytics.fact_orders

    GROUP BY
        city,
        date_key,
        platform,
        app_version

),

sessions AS (

    SELECT
        city,
        date_key,
        platform,
        app_version,

        SUM(session_count) AS sessions

    FROM analytics.fact_sessions

    GROUP BY
        city,
        date_key,
        platform,
        app_version

),

base AS (

    SELECT
        COALESCE(o.city, s.city) AS city,

        COALESCE(o.date_key, s.date_key) AS date_key,

        COALESCE(o.platform, s.platform) AS platform,

        COALESCE(o.app_version, s.app_version) AS app_version,

        o.total_orders IS NOT NULL AS has_order_records,

        s.sessions IS NOT NULL AS has_session_records,

        COALESCE(o.total_orders, 0) AS total_orders,

        COALESCE(o.delivered_orders, 0) AS delivered_orders,

        COALESCE(o.cancelled_orders, 0) AS cancelled_orders,

        COALESCE(o.payment_failed_orders, 0)
            AS payment_failed_orders,

        COALESCE(o.gmv_inr, 0) AS gmv_inr,

        COALESCE(s.sessions, 0) AS sessions

    FROM orders o

    FULL OUTER JOIN sessions s

        ON o.city = s.city

        AND o.date_key = s.date_key

        AND o.platform IS NOT DISTINCT FROM s.platform

        AND o.app_version IS NOT DISTINCT FROM s.app_version

)

SELECT
    b.*,

    d.dataset_week,

    cd.launch_group,
    cd.is_post_launch,
    cd.rain_mm,
    cd.is_festival,

    b.gmv_inr
        / NULLIF(b.delivered_orders, 0)
        AS aov_inr,

    100.0 * b.delivered_orders
        / NULLIF(b.sessions, 0)
        AS session_conversion_pct,

    100.0 * b.total_orders
        / NULLIF(b.sessions, 0)
        AS order_attempt_pct,

    100.0 * b.delivered_orders
        / NULLIF(b.total_orders, 0)
        AS order_success_pct,

    100.0 * b.payment_failed_orders
        / NULLIF(b.total_orders, 0)
        AS payment_failure_pct,

    100.0 * b.cancelled_orders
        / NULLIF(b.total_orders, 0)
        AS cancellation_pct

FROM base b

JOIN analytics.dim_date d
    ON b.date_key = d.date_key

JOIN analytics.dim_city_day cd
    ON b.city = cd.city
    AND b.date_key = cd.date_key;

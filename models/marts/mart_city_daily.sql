CREATE OR REPLACE TABLE analytics.mart_city_daily AS

WITH restaurants AS (

    SELECT
        city,
        date_key,

        SUM(total_orders) AS total_orders,

        SUM(delivered_orders) AS delivered_orders,

        SUM(cancelled_orders) AS cancelled_orders,

        SUM(payment_failed_orders) AS payment_failed_orders,

        SUM(gmv_inr) AS gmv_inr,

        SUM(net_merchandise_value_inr)
            AS net_merchandise_value_inr,

        SUM(recorded_spend_inr) AS recorded_spend_inr,

        SUM(eligible_spend_inr) AS eligible_spend_inr,

        SUM(excluded_spend_inr) AS excluded_spend_inr,

        SUM(eligible_clicks) AS eligible_clicks,

        SUM(eligible_impressions) AS eligible_impressions,

        SUM(converted_clicks) AS converted_clicks,

        SUM(attributed_orders) AS attributed_orders,

        SUM(attributed_gmv_inr) AS attributed_gmv_inr,

        COUNT(*) FILTER (
            WHERE is_advertising_active
        ) AS active_advertisers,

        COUNT(*) FILTER (
            WHERE is_onboarded
        ) AS onboarded_restaurants

    FROM analytics.mart_restaurant_daily

    GROUP BY city, date_key

),

sessions AS (

    SELECT
        city,
        date_key,

        SUM(session_count) AS sessions

    FROM analytics.fact_sessions

    GROUP BY city, date_key

),

base AS (

    SELECT
        cd.city,
        cd.date_key,
        d.dataset_week,
        d.week_start_date,
        d.is_weekend,

        cd.launch_date,
        cd.launch_group,
        cd.is_post_launch,
        cd.days_since_launch,
        cd.weeks_since_launch,

        cd.rain_mm,
        cd.is_festival,
        cd.festival_name,

        COALESCE(r.total_orders, 0) AS total_orders,

        COALESCE(r.delivered_orders, 0) AS delivered_orders,

        COALESCE(r.cancelled_orders, 0) AS cancelled_orders,

        COALESCE(r.payment_failed_orders, 0)
            AS payment_failed_orders,

        COALESCE(r.gmv_inr, 0) AS gmv_inr,

        COALESCE(r.net_merchandise_value_inr, 0)
            AS net_merchandise_value_inr,

        COALESCE(r.recorded_spend_inr, 0)
            AS recorded_spend_inr,

        COALESCE(r.eligible_spend_inr, 0)
            AS eligible_spend_inr,

        COALESCE(r.excluded_spend_inr, 0)
            AS excluded_spend_inr,

        COALESCE(r.eligible_clicks, 0) AS eligible_clicks,

        COALESCE(r.eligible_impressions, 0)
            AS eligible_impressions,

        COALESCE(r.converted_clicks, 0) AS converted_clicks,

        COALESCE(r.attributed_orders, 0) AS attributed_orders,

        COALESCE(r.attributed_gmv_inr, 0)
            AS attributed_gmv_inr,

        COALESCE(r.active_advertisers, 0)
            AS active_advertisers,

        COALESCE(r.onboarded_restaurants, 0)
            AS onboarded_restaurants,

        COALESCE(s.sessions, 0) AS sessions

    FROM analytics.dim_city_day cd

    JOIN analytics.dim_date d
        ON cd.date_key = d.date_key

    LEFT JOIN restaurants r
        ON cd.city = r.city
        AND cd.date_key = r.date_key

    LEFT JOIN sessions s
        ON cd.city = s.city
        AND cd.date_key = s.date_key

)

SELECT
    *,

    CASE
        WHEN is_post_launch THEN 1
        ELSE 0
    END AS treatment,

    gmv_inr
        / NULLIF(delivered_orders, 0)
        AS aov_inr,

    100.0 * delivered_orders
        / NULLIF(sessions, 0)
        AS session_conversion_pct,

    100.0 * cancelled_orders
        / NULLIF(total_orders, 0)
        AS cancellation_pct,

    100.0 * payment_failed_orders
        / NULLIF(total_orders, 0)
        AS payment_failure_pct,

    100.0 * eligible_clicks
        / NULLIF(eligible_impressions, 0)
        AS ctr_pct,

    100.0 * converted_clicks
        / NULLIF(eligible_clicks, 0)
        AS click_conversion_pct,

    attributed_gmv_inr
        / NULLIF(eligible_spend_inr, 0)
        AS conventional_roas

FROM base;

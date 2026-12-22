CREATE OR REPLACE TABLE analytics.mart_restaurant_daily AS

WITH orders AS (

    SELECT
        restaurant_id,
        date_key,

        SUM(order_count) AS total_orders,

        SUM(delivered_order_count) AS delivered_orders,

        SUM(cancelled_order_count) AS cancelled_orders,

        SUM(payment_failed_order_count)
            AS payment_failed_orders,

        SUM(delivered_gmv_inr) AS gmv_inr,

        SUM(net_merchandise_value_inr)
            AS net_merchandise_value_inr

    FROM analytics.fact_orders

    GROUP BY restaurant_id, date_key

),

ads AS (

    SELECT
        restaurant_id,
        date_key,

        SUM(recorded_spend_inr) AS recorded_spend_inr,

        SUM(eligible_spend_inr) AS eligible_spend_inr,

        SUM(excluded_spend_inr) AS excluded_spend_inr,

        SUM(eligible_clicks) AS eligible_clicks,

        SUM(eligible_impressions) AS eligible_impressions,

        SUM(converted_clicks) AS converted_clicks,

        SUM(attributed_orders) AS attributed_orders,

        SUM(attributed_gmv_inr) AS attributed_gmv_inr,

        COUNT(*) FILTER (
            WHERE is_campaign_active AND is_post_launch
        ) AS active_campaigns

    FROM analytics.mart_campaign_daily

    GROUP BY restaurant_id, date_key

),

advertisers AS (

    SELECT DISTINCT restaurant_id

    FROM analytics.fact_ad_clicks

    WHERE is_eligible

),

base AS (

    SELECT
        r.restaurant_id,
        r.restaurant_name,
        r.city,
        r.cuisine,

        d.date_key,
        d.dataset_week,

        cd.launch_group,
        cd.is_post_launch,

        d.date_key >= r.onboarded_date
            AS is_onboarded,

        adv.restaurant_id IS NOT NULL
            AS ever_advertised,

        COALESCE(o.total_orders, 0) AS total_orders,

        COALESCE(o.delivered_orders, 0) AS delivered_orders,

        COALESCE(o.cancelled_orders, 0) AS cancelled_orders,

        COALESCE(o.payment_failed_orders, 0)
            AS payment_failed_orders,

        COALESCE(o.gmv_inr, 0) AS gmv_inr,

        COALESCE(o.net_merchandise_value_inr, 0)
            AS net_merchandise_value_inr,

        COALESCE(a.recorded_spend_inr, 0)
            AS recorded_spend_inr,

        COALESCE(a.eligible_spend_inr, 0)
            AS eligible_spend_inr,

        COALESCE(a.excluded_spend_inr, 0)
            AS excluded_spend_inr,

        COALESCE(a.eligible_clicks, 0) AS eligible_clicks,

        COALESCE(a.eligible_impressions, 0)
            AS eligible_impressions,

        COALESCE(a.converted_clicks, 0) AS converted_clicks,

        COALESCE(a.attributed_orders, 0) AS attributed_orders,

        COALESCE(a.attributed_gmv_inr, 0)
            AS attributed_gmv_inr,

        COALESCE(a.active_campaigns, 0) AS active_campaigns

    FROM analytics.dim_restaurant r

    CROSS JOIN analytics.dim_date d

    JOIN analytics.dim_city_day cd
        ON r.city = cd.city
        AND d.date_key = cd.date_key

    LEFT JOIN orders o
        ON r.restaurant_id = o.restaurant_id
        AND d.date_key = o.date_key

    LEFT JOIN ads a
        ON r.restaurant_id = a.restaurant_id
        AND d.date_key = a.date_key

    LEFT JOIN advertisers adv
        ON r.restaurant_id = adv.restaurant_id

)

SELECT
    *,

    active_campaigns > 0 AS is_advertising_active,

    gmv_inr
        / NULLIF(delivered_orders, 0)
        AS aov_inr,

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

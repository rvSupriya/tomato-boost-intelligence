CREATE OR REPLACE TABLE analytics.fact_attribution AS

WITH eligible_orders AS (

    SELECT
        order_id,
        restaurant_id,
        customer_id,
        city,
        order_ts,
        date_key,
        platform,
        delivered_gmv_inr,
        net_merchandise_value_inr

    FROM analytics.fact_orders

    WHERE is_attribution_candidate

),

eligible_clicks AS (

    SELECT
        click_id,
        campaign_id,
        restaurant_id,
        customer_id,
        click_ts,
        date_key,
        platform,
        eligible_spend_inr

    FROM analytics.fact_ad_clicks

    WHERE is_attribution_candidate

    -- Resolve clicks with identical timestamps
    -- using a deterministic tie-breaking rule.

    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY
            customer_id,
            restaurant_id,
            click_ts
        ORDER BY click_id DESC
    ) = 1

),

matched_orders AS (

    SELECT
        o.order_id,
        c.click_id,
        c.campaign_id,

        o.restaurant_id,
        o.customer_id,
        o.city,

        o.order_ts,
        c.click_ts,

        o.date_key AS order_date,
        c.date_key AS click_date,

        o.platform AS order_platform,
        c.platform AS click_platform,

        o.delivered_gmv_inr
            AS attributed_gmv_inr,

        o.net_merchandise_value_inr
            AS attributed_net_value_inr,

        c.eligible_spend_inr
            AS matched_click_cost_inr

    FROM eligible_orders o

    ASOF JOIN eligible_clicks c

        ON o.customer_id = c.customer_id

        AND o.restaurant_id = c.restaurant_id

        AND o.order_ts >= c.click_ts

)

SELECT
    *,

    DATE_DIFF(
        'second',
        click_ts,
        order_ts
    ) AS attribution_lag_seconds,

    DATE_DIFF(
        'second',
        click_ts,
        order_ts
    ) / 3600.0 AS attribution_lag_hours,

    24 AS attribution_window_hours,

    1 AS attributed_order_count

FROM matched_orders

WHERE order_ts <= click_ts + INTERVAL '24 hours';

CREATE OR REPLACE TABLE analytics.fact_click_conversion AS

WITH attributed_orders AS (

    SELECT
        click_id,

        COUNT(*) AS attributed_order_count,

        SUM(attributed_gmv_inr)
            AS attributed_gmv_inr,

        SUM(attributed_net_value_inr)
            AS attributed_net_value_inr

    FROM analytics.fact_attribution

    GROUP BY click_id

)

SELECT
    c.click_id,
    c.campaign_id,
    c.restaurant_id,
    c.customer_id,
    c.city,
    c.date_key,
    c.click_ts,
    c.platform,

    c.eligible_spend_inr,

    1 AS eligible_click_count,

    CASE
        WHEN a.click_id IS NOT NULL THEN 1
        ELSE 0
    END AS converted_click_count,

    COALESCE(
        a.attributed_order_count, 0
    ) AS attributed_order_count,

    COALESCE(
        a.attributed_gmv_inr, 0
    ) AS attributed_gmv_inr,

    COALESCE(
        a.attributed_net_value_inr, 0
    ) AS attributed_net_value_inr,

    c.click_ts + INTERVAL '24 hours'
        >= TIMESTAMP '2026-10-05 00:00:00'
        AS is_right_censored

FROM analytics.fact_ad_clicks c

LEFT JOIN attributed_orders a

    ON c.click_id = a.click_id

WHERE c.is_eligible;

CREATE OR REPLACE TABLE analytics.fact_orders AS

SELECT
    order_id,
    restaurant_id,
    customer_id,
    city,

    order_ts,
    order_date AS date_key,

    platform,
    app_version,
    payment_method,
    status,

    items_value_inr,
    delivery_fee_inr,
    discount_inr,

    is_delivered,
    has_customer_id,
    is_attribution_candidate,

    delivered_gmv_inr,

    1 AS order_count,

    CASE
        WHEN status = 'delivered' THEN 1
        ELSE 0
    END AS delivered_order_count,

    CASE
        WHEN status = 'cancelled' THEN 1
        ELSE 0
    END AS cancelled_order_count,

    CASE
        WHEN status = 'payment_failed' THEN 1
        ELSE 0
    END AS payment_failed_order_count,

    CASE
        WHEN status = 'delivered'
        THEN items_value_inr - discount_inr
        ELSE 0
    END AS net_merchandise_value_inr

FROM staging.stg_orders;

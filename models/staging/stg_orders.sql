CREATE OR REPLACE TABLE staging.stg_orders AS

WITH business_records AS (

    SELECT DISTINCT
        order_id,
        restaurant_id,
        customer_id,
        city,
        order_ts,
        order_date,
        platform,
        app_version,
        payment_method,
        items_value_inr,
        delivery_fee_inr,
        discount_inr,
        status

    FROM staging.stg_orders_normalized

),

customer_recovery AS (

    SELECT
        order_id,

        MAX(customer_id) AS recovered_customer_id

    FROM business_records

    GROUP BY order_id

    HAVING COUNT(DISTINCT customer_id) = 1

),

resolved_records AS (

    SELECT
        b.order_id,
        b.restaurant_id,

        COALESCE(
            b.customer_id,
            c.recovered_customer_id
        ) AS customer_id,

        b.city,
        b.order_ts,
        b.order_date,
        b.platform,
        b.app_version,
        b.payment_method,
        b.items_value_inr,
        b.delivery_fee_inr,
        b.discount_inr,
        b.status

    FROM business_records b

    LEFT JOIN customer_recovery c
        ON b.order_id = c.order_id

),

deduplicated AS (

    SELECT DISTINCT *
    FROM resolved_records

)

SELECT
    *,

    status = 'delivered'
        AS is_delivered,

    customer_id IS NOT NULL
        AS has_customer_id,

    (
        status = 'delivered'
        AND customer_id IS NOT NULL
    ) AS is_attribution_candidate,

    CASE
        WHEN status = 'delivered'
        THEN items_value_inr
        ELSE 0
    END AS delivered_gmv_inr

FROM deduplicated;

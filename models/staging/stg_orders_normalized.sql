CREATE OR REPLACE TABLE staging.stg_orders_normalized AS

SELECT
    TRIM(CAST(o.order_id AS VARCHAR))
        AS order_id,

    TRIM(CAST(o.restaurant_id AS VARCHAR))
        AS restaurant_id,

    NULLIF(TRIM(CAST(o.customer_id AS VARCHAR)), '')
        AS customer_id,

    a.canonical_city AS city,

    CAST(o.city AS VARCHAR) AS original_city,

    CAST(o.order_ts AS TIMESTAMP)
        AS order_ts,

    CAST(o.order_ts AS DATE)
        AS order_date,

    LOWER(TRIM(o.platform))
        AS platform,

    TRIM(CAST(o.app_version AS VARCHAR))
        AS app_version,

    LOWER(TRIM(o.payment_method))
        AS payment_method,

    CAST(o.items_value_inr AS DECIMAL(14, 2))
        AS items_value_inr,

    CAST(o.delivery_fee_inr AS DECIMAL(14, 2))
        AS delivery_fee_inr,

    CAST(o.discount_inr AS DECIMAL(14, 2))
        AS discount_inr,

    LOWER(TRIM(o.status))
        AS status,

    o.city IS DISTINCT FROM a.canonical_city
        AS is_city_corrected,

    (
        a.source_city IS NOT NULL
        AND r.restaurant_id IS NOT NULL
        AND a.canonical_city = r.city
    ) AS is_city_valid

FROM raw.orders o

LEFT JOIN staging.stg_city_aliases a
    ON TRIM(o.city) = a.source_city

LEFT JOIN staging.stg_restaurants r
    ON TRIM(o.restaurant_id) = r.restaurant_id;

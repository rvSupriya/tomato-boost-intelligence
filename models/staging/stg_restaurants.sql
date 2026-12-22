CREATE OR REPLACE TABLE staging.stg_restaurants AS

SELECT
    TRIM(CAST(restaurant_id AS VARCHAR)) AS restaurant_id,

    TRIM(CAST(name AS VARCHAR)) AS restaurant_name,

    TRIM(CAST(city AS VARCHAR)) AS city,

    TRIM(CAST(cuisine AS VARCHAR)) AS cuisine,

    CAST(rating AS DOUBLE) AS rating,

    CAST(avg_item_price AS DECIMAL(12, 2))
        AS avg_item_price_inr,

    CAST(onboarded_at AS DATE) AS onboarded_date

FROM raw.restaurants;

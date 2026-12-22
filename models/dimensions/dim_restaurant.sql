CREATE OR REPLACE TABLE analytics.dim_restaurant AS

SELECT
    restaurant_id,
    restaurant_name,
    city,
    cuisine,
    rating,
    avg_item_price_inr,
    onboarded_date

FROM staging.stg_restaurants;
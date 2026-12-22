CREATE OR REPLACE TABLE analytics.dim_city AS

SELECT
    city,
    launch_date,
    launch_group,
    launch_week,
    restaurant_count

FROM staging.stg_cities;
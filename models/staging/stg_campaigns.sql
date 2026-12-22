CREATE OR REPLACE TABLE staging.stg_campaigns AS

SELECT
    TRIM(CAST(c.campaign_id AS VARCHAR))
        AS campaign_id,

    TRIM(CAST(c.restaurant_id AS VARCHAR))
        AS restaurant_id,

    r.city,

    CAST(c.start_date AS DATE)
        AS start_date,

    CAST(c.end_date AS DATE)
        AS end_date,

    CAST(c.cpc_bid_inr AS DECIMAL(12, 2))
        AS cpc_bid_inr,

    CAST(c.daily_budget_inr AS DECIMAL(14, 2))
        AS daily_budget_inr,

    LOWER(TRIM(c.objective))
        AS objective,

    ci.launch_date,

    ci.launch_group,

    DATE_DIFF(
        'day',
        CAST(c.start_date AS DATE),
        CAST(c.end_date AS DATE)
    ) + 1 AS campaign_duration_days,

    (
        CAST(c.start_date AS DATE)
        <= CAST(c.end_date AS DATE)
    ) AS is_valid_date_range,

    (
        c.cpc_bid_inr > 0
        AND c.daily_budget_inr > 0
    ) AS is_valid_pricing,

    r.restaurant_id IS NOT NULL
        AS has_valid_restaurant

FROM raw.campaigns c

LEFT JOIN staging.stg_restaurants r
    ON TRIM(c.restaurant_id) = r.restaurant_id

LEFT JOIN staging.stg_cities ci
    ON r.city = ci.city;

CREATE OR REPLACE TABLE staging.stg_ad_clicks AS

WITH enriched AS (

    SELECT
        TRIM(CAST(a.click_id AS VARCHAR))
            AS click_id,

        TRIM(CAST(a.restaurant_id AS VARCHAR))
            AS restaurant_id,

        NULLIF(
            TRIM(CAST(a.customer_id AS VARCHAR)),
            ''
        ) AS customer_id,

        TRIM(CAST(a.campaign_id AS VARCHAR))
            AS campaign_id,

        CAST(a.click_ts AS TIMESTAMP)
            AS click_ts,

        CAST(a.click_ts AS DATE)
            AS click_date,

        CAST(a.cost_inr AS DECIMAL(12, 2))
            AS cost_inr,

        LOWER(TRIM(a.platform))
            AS platform,

        c.city,
        c.launch_date,
        c.launch_group,

        c.start_date AS campaign_start_date,
        c.end_date AS campaign_end_date,

        c.campaign_id IS NOT NULL
            AS has_valid_campaign,

        COALESCE(
            TRIM(a.restaurant_id) = c.restaurant_id,
            FALSE
        ) AS has_matching_restaurant,

        COALESCE(
            CAST(a.click_ts AS DATE)
                BETWEEN c.start_date AND c.end_date,
            FALSE
        ) AS is_within_campaign,

        COALESCE(
            CAST(a.click_ts AS DATE) >= c.launch_date,
            FALSE
        ) AS is_post_launch,

        COALESCE(
            a.cost_inr >= 0,
            FALSE
        ) AS is_valid_cost,

        COALESCE(
            c.is_valid_date_range
            AND c.is_valid_pricing
            AND c.has_valid_restaurant,
            FALSE
        ) AS is_valid_campaign_config

    FROM raw.ad_clicks a

    LEFT JOIN staging.stg_campaigns c
        ON TRIM(a.campaign_id) = c.campaign_id

),

flagged AS (

    SELECT
        *,

        (
            has_valid_campaign
            AND has_matching_restaurant
            AND is_within_campaign
            AND is_post_launch
            AND is_valid_cost
            AND is_valid_campaign_config
        ) AS is_eligible

    FROM enriched

)

SELECT
    *,

    CASE
        WHEN is_eligible THEN NULL

        ELSE CONCAT_WS(
            '; ',

            CASE WHEN NOT has_valid_campaign
                THEN 'orphan_campaign' END,

            CASE WHEN NOT has_matching_restaurant
                THEN 'restaurant_mismatch' END,

            CASE WHEN NOT is_within_campaign
                THEN 'outside_campaign_dates' END,

            CASE WHEN NOT is_post_launch
                THEN 'before_city_launch' END,

            CASE WHEN NOT is_valid_cost
                THEN 'invalid_click_cost' END,

            CASE WHEN NOT is_valid_campaign_config
                THEN 'invalid_campaign_config' END
        )

    END AS exclusion_reason,

    cost_inr AS recorded_spend_inr,

    CASE
        WHEN is_eligible THEN cost_inr
        ELSE 0
    END AS eligible_spend_inr,

    CASE
        WHEN NOT is_eligible THEN cost_inr
        ELSE 0
    END AS excluded_spend_inr,

    (
        is_eligible
        AND customer_id IS NOT NULL
    ) AS is_attribution_candidate

FROM flagged;

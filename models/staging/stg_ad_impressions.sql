CREATE OR REPLACE TABLE staging.stg_ad_impressions AS

WITH enriched AS (

    SELECT
        TRIM(CAST(i.campaign_id AS VARCHAR))
            AS campaign_id,

        CAST(i.date AS DATE)
            AS impression_date,

        CAST(i.impressions AS BIGINT)
            AS impressions,

        CAST(i.viewable_impressions AS BIGINT)
            AS viewable_impressions,

        c.restaurant_id,
        c.city,
        c.launch_date,
        c.launch_group,

        c.start_date AS campaign_start_date,
        c.end_date AS campaign_end_date,

        c.campaign_id IS NOT NULL
            AS has_valid_campaign,

        COALESCE(
            CAST(i.date AS DATE)
                BETWEEN c.start_date AND c.end_date,
            FALSE
        ) AS is_within_campaign,

        COALESCE(
            CAST(i.date AS DATE) >= c.launch_date,
            FALSE
        ) AS is_post_launch,

        COALESCE(
            i.impressions >= 0
            AND i.viewable_impressions >= 0
            AND i.viewable_impressions <= i.impressions,
            FALSE
        ) AS is_valid_impression_count,

        COALESCE(
            c.is_valid_date_range
            AND c.is_valid_pricing
            AND c.has_valid_restaurant,
            FALSE
        ) AS is_valid_campaign_config

    FROM raw.ad_impressions i

    LEFT JOIN staging.stg_campaigns c
        ON TRIM(i.campaign_id) = c.campaign_id

),

flagged AS (

    SELECT
        *,

        (
            has_valid_campaign
            AND is_within_campaign
            AND is_post_launch
            AND is_valid_impression_count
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

            CASE WHEN NOT is_within_campaign
                THEN 'outside_campaign_dates' END,

            CASE WHEN NOT is_post_launch
                THEN 'before_city_launch' END,

            CASE WHEN NOT is_valid_impression_count
                THEN 'invalid_impression_count' END,

            CASE WHEN NOT is_valid_campaign_config
                THEN 'invalid_campaign_config' END
        )

    END AS exclusion_reason,

    impressions AS recorded_impressions,

    CASE
        WHEN is_eligible THEN impressions
        ELSE 0
    END AS eligible_impressions,

    CASE
        WHEN NOT is_eligible THEN impressions
        ELSE 0
    END AS excluded_impressions,

    CASE
        WHEN is_eligible THEN viewable_impressions
        ELSE 0
    END AS eligible_viewable_impressions

FROM flagged;

CREATE OR REPLACE TABLE analytics.fact_ad_impressions AS

SELECT
    campaign_id,
    restaurant_id,
    city,

    impression_date AS date_key,

    launch_group,

    is_within_campaign,
    is_post_launch,
    is_eligible,
    exclusion_reason,

    recorded_impressions,
    eligible_impressions,
    excluded_impressions,

    viewable_impressions AS recorded_viewable_impressions,

    eligible_viewable_impressions

FROM staging.stg_ad_impressions;

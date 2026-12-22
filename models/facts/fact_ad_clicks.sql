CREATE OR REPLACE TABLE analytics.fact_ad_clicks AS

SELECT
    click_id,
    campaign_id,
    restaurant_id,
    customer_id,
    city,

    click_ts,
    click_date AS date_key,

    platform,

    launch_group,

    is_within_campaign,
    is_post_launch,
    is_eligible,
    is_attribution_candidate,
    exclusion_reason,

    recorded_spend_inr,
    eligible_spend_inr,
    excluded_spend_inr,

    1 AS recorded_click_count,

    CASE
        WHEN is_eligible THEN 1
        ELSE 0
    END AS eligible_click_count,

    CASE
        WHEN NOT is_eligible THEN 1
        ELSE 0
    END AS excluded_click_count

FROM staging.stg_ad_clicks;

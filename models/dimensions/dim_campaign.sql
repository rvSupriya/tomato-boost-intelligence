CREATE OR REPLACE TABLE analytics.dim_campaign AS

SELECT
    campaign_id,
    restaurant_id,
    city,
    start_date,
    end_date,
    cpc_bid_inr,
    daily_budget_inr,
    objective,
    campaign_duration_days,
    launch_date,
    launch_group

FROM staging.stg_campaigns;
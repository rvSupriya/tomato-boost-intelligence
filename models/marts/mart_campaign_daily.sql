CREATE OR REPLACE TABLE analytics.mart_campaign_daily AS

WITH clicks AS (

    SELECT
        campaign_id,
        date_key,

        SUM(recorded_click_count) AS recorded_clicks,
        SUM(eligible_click_count) AS eligible_clicks,
        SUM(excluded_click_count) AS excluded_clicks,

        SUM(recorded_spend_inr) AS recorded_spend_inr,
        SUM(eligible_spend_inr) AS eligible_spend_inr,
        SUM(excluded_spend_inr) AS excluded_spend_inr

    FROM analytics.fact_ad_clicks

    GROUP BY campaign_id, date_key

),

impressions AS (

    SELECT
        campaign_id,
        date_key,

        SUM(recorded_impressions) AS recorded_impressions,
        SUM(eligible_impressions) AS eligible_impressions,
        SUM(excluded_impressions) AS excluded_impressions,

        SUM(eligible_viewable_impressions)
            AS eligible_viewable_impressions

    FROM analytics.fact_ad_impressions

    GROUP BY campaign_id, date_key

),

conversions AS (

    SELECT
        campaign_id,
        date_key,

        SUM(converted_click_count) AS converted_clicks,

        SUM(attributed_order_count) AS attributed_orders,

        SUM(attributed_gmv_inr) AS attributed_gmv_inr,

        SUM(attributed_net_value_inr)
            AS attributed_net_value_inr

    FROM analytics.fact_click_conversion

    GROUP BY campaign_id, date_key

),

campaign_dates AS (

    SELECT campaign_id, date_key FROM clicks

    UNION

    SELECT campaign_id, date_key FROM impressions

    UNION

    SELECT
        c.campaign_id,
        d.date_key

    FROM analytics.dim_campaign c

    CROSS JOIN analytics.dim_date d

    WHERE d.date_key BETWEEN c.start_date AND c.end_date

),

base AS (

    SELECT
        k.campaign_id,
        c.restaurant_id,
        c.city,
        r.cuisine,

        k.date_key,
        d.dataset_week,

        c.launch_group,
        c.objective,
        c.daily_budget_inr,

        k.date_key BETWEEN c.start_date AND c.end_date
            AS is_campaign_active,

        k.date_key >= c.launch_date
            AS is_post_launch,

        COALESCE(cl.recorded_clicks, 0)
            AS recorded_clicks,

        COALESCE(cl.eligible_clicks, 0)
            AS eligible_clicks,

        COALESCE(cl.excluded_clicks, 0)
            AS excluded_clicks,

        COALESCE(cl.recorded_spend_inr, 0)
            AS recorded_spend_inr,

        COALESCE(cl.eligible_spend_inr, 0)
            AS eligible_spend_inr,

        COALESCE(cl.excluded_spend_inr, 0)
            AS excluded_spend_inr,

        COALESCE(i.recorded_impressions, 0)
            AS recorded_impressions,

        COALESCE(i.eligible_impressions, 0)
            AS eligible_impressions,

        COALESCE(i.excluded_impressions, 0)
            AS excluded_impressions,

        COALESCE(i.eligible_viewable_impressions, 0)
            AS eligible_viewable_impressions,

        COALESCE(cv.converted_clicks, 0)
            AS converted_clicks,

        COALESCE(cv.attributed_orders, 0)
            AS attributed_orders,

        COALESCE(cv.attributed_gmv_inr, 0)
            AS attributed_gmv_inr,

        COALESCE(cv.attributed_net_value_inr, 0)
            AS attributed_net_value_inr

    FROM campaign_dates k

    JOIN analytics.dim_campaign c
        ON k.campaign_id = c.campaign_id

    JOIN analytics.dim_restaurant r
        ON c.restaurant_id = r.restaurant_id

    JOIN analytics.dim_date d
        ON k.date_key = d.date_key

    LEFT JOIN clicks cl
    ON k.campaign_id = cl.campaign_id
    AND k.date_key = cl.date_key

    LEFT JOIN impressions i
    ON k.campaign_id = i.campaign_id
    AND k.date_key = i.date_key

    LEFT JOIN conversions cv
    ON k.campaign_id = cv.campaign_id
    AND k.date_key = cv.date_key

)

SELECT
    *,

    100.0 * eligible_clicks
        / NULLIF(eligible_impressions, 0)
        AS ctr_pct,

    100.0 * converted_clicks
        / NULLIF(eligible_clicks, 0)
        AS click_conversion_pct,

    attributed_gmv_inr
        / NULLIF(eligible_spend_inr, 0)
        AS conventional_roas,

    eligible_spend_inr
        / NULLIF(eligible_clicks, 0)
        AS avg_cpc_inr,

    100.0 * eligible_viewable_impressions
        / NULLIF(eligible_impressions, 0)
        AS viewability_pct

FROM base;

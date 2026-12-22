CREATE OR REPLACE TABLE analytics.fact_sessions AS

SELECT
    city,

    session_date AS date_key,

    platform,
    app_version,

    sessions AS session_count,

    launch_group,
    is_post_launch

FROM staging.stg_sessions;

CREATE OR REPLACE TABLE staging.stg_sessions AS

SELECT
    a.canonical_city AS city,

    CAST(s.city AS VARCHAR) AS original_city,

    CAST(s.date AS DATE) AS session_date,

    LOWER(TRIM(s.platform)) AS platform,

    TRIM(CAST(s.app_version AS VARCHAR))
        AS app_version,

    CAST(s.sessions AS BIGINT)
        AS sessions,

    c.launch_date,
    c.launch_group,

    COALESCE(
        CAST(s.date AS DATE) >= c.launch_date,
        FALSE
    ) AS is_post_launch,

    a.source_city IS NOT NULL
        AS is_city_valid,

    COALESCE(
        s.sessions >= 0,
        FALSE
    ) AS is_valid_session_count

FROM raw.sessions s

LEFT JOIN staging.stg_city_aliases a
    ON TRIM(s.city) = a.source_city

LEFT JOIN staging.stg_cities c
    ON a.canonical_city = c.city;

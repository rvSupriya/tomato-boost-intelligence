CREATE OR REPLACE TABLE staging.stg_calendar AS

SELECT
    CAST(cal.date AS DATE)
        AS calendar_date,

    a.canonical_city AS city,

    CAST(cal.rain_mm AS DOUBLE)
        AS rain_mm,

    CAST(cal.is_festival AS BOOLEAN)
        AS is_festival,

    NULLIF(
        TRIM(CAST(cal.festival_name AS VARCHAR)),
        ''
    ) AS festival_name,

    DATE_DIFF(
        'day',
        DATE '2026-04-06',
        CAST(cal.date AS DATE)
    ) // 7 + 1 AS dataset_week,

    DATE_TRUNC(
        'week',
        CAST(cal.date AS DATE)
    )::DATE AS week_start_date,

    EXTRACT(
        'isodow' FROM CAST(cal.date AS DATE)
    ) AS day_of_week,

    EXTRACT(
        'isodow' FROM CAST(cal.date AS DATE)
    ) IN (6, 7) AS is_weekend,

    c.launch_date,
    c.launch_group,

    COALESCE(
        CAST(cal.date AS DATE) >= c.launch_date,
        FALSE
    ) AS is_post_launch,

    a.source_city IS NOT NULL
        AS is_city_valid

FROM raw.calendar cal

LEFT JOIN staging.stg_city_aliases a
    ON TRIM(cal.city) = a.source_city

LEFT JOIN staging.stg_cities c
    ON a.canonical_city = c.city;

CREATE OR REPLACE TABLE analytics.dim_city_day AS

SELECT
    city,

    calendar_date AS date_key,

    rain_mm,

    is_festival,

    festival_name,

    launch_date,

    launch_group,

    is_post_launch,

    DATE_DIFF(
        'day',
        launch_date,
        calendar_date
    ) AS days_since_launch,

    (
        DATE_DIFF(
            'day',
            launch_date,
            calendar_date
        ) / 7.0
    ) AS weeks_since_launch

FROM staging.stg_calendar;
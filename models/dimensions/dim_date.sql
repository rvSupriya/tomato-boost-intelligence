CREATE OR REPLACE TABLE analytics.dim_date AS

SELECT DISTINCT
    calendar_date AS date_key,

    EXTRACT(YEAR FROM calendar_date)::INTEGER
        AS year,

    EXTRACT(MONTH FROM calendar_date)::INTEGER
        AS month,

    STRFTIME(calendar_date, '%B')
        AS month_name,

    EXTRACT(DAY FROM calendar_date)::INTEGER
        AS day_of_month,

    dataset_week,

    week_start_date,

    day_of_week,

    STRFTIME(calendar_date, '%A')
        AS day_name,

    is_weekend

FROM staging.stg_calendar;
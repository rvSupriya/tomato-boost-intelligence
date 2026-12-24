import sys

from pathlib import Path

import pytest
import sqlglot

from app.services.sql_safety import (
    validate_sql,
    SQLSafetyError,
    MAX_RESULT_ROWS,
    MAX_SQL_LENGTH
)


@pytest.mark.parametrize(
    "sql",
    [
        """
        SELECT SUM(gmv_inr) AS total_gmv
        FROM analytics.mart_city_daily
        """,

        """
        SELECT city, SUM(gmv_inr) AS gmv
        FROM analytics.mart_city_daily
        GROUP BY city
        ORDER BY gmv DESC
        LIMIT 5
        """,

        """
        SELECT
            SUM(attributed_gmv_inr)
            / NULLIF(SUM(eligible_spend_inr), 0)
            AS roas
        FROM analytics.mart_campaign_daily
        """,

        """
        SELECT COUNT(*)
        FROM analytics.dim_restaurant
        """,

        """
        SELECT COUNT(DISTINCT restaurant_id)
        FROM analytics.mart_campaign_daily
        """,

        """
        SELECT SUM(gmv_inr)
        FROM analytics.mart_city_daily
        WHERE city = 'Bengaluru'
        """,

        """
        SELECT SUM(gmv_inr)
        FROM analytics.mart_city_daily
        WHERE date_key BETWEEN
            '2026-09-01' AND '2026-09-30'
        """,

        """
        SELECT
            ROUND(SUM(gmv_inr), 2)
        FROM analytics.mart_city_daily
        """,

        """
        SELECT
            cuisine,
            SUM(eligible_clicks)
        FROM analytics.mart_campaign_daily
        GROUP BY cuisine
        """,

        """
        SELECT
            r.restaurant_name,
            SUM(m.gmv_inr) AS gmv
        FROM analytics.mart_restaurant_daily m
        JOIN analytics.dim_restaurant r
            ON m.restaurant_id = r.restaurant_id
        GROUP BY r.restaurant_name
        """,

        """
        SELECT city
        FROM analytics.dim_city;
        """
    ]
)
def test_allowed_queries(sql):

    validated = validate_sql(sql)

    assert validated.startswith("SELECT")

    assert "LIMIT" in validated


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE analytics.mart_city_daily",

        "DELETE FROM analytics.mart_city_daily",

        """
        UPDATE analytics.mart_city_daily
        SET gmv_inr = 0
        """,

        """
        INSERT INTO analytics.dim_city
        VALUES ('Test')
        """,

        "CREATE TABLE test (id INTEGER)",

        "ALTER TABLE analytics.dim_city ADD x INT",

        "TRUNCATE TABLE analytics.dim_city",

        "ATTACH 'other.duckdb' AS external_db",

        "INSTALL httpfs",

        "LOAD httpfs",

        "PRAGMA database_list",

        "SET threads = 100",

        """
        COPY analytics.dim_city
        TO 'export.csv'
        """,

        """
        SELECT city FROM analytics.dim_city;
        DROP TABLE analytics.dim_city;
        """,

        """
        SELECT city FROM analytics.dim_city;
        SELECT city FROM analytics.dim_city;
        """
    ]
)
def test_reject_destructive_queries(sql):

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM raw.orders",

        "SELECT city FROM raw.orders",

        "SELECT city FROM staging.stg_orders",

        """
        SELECT customer_id
        FROM analytics.fact_orders
        """,

        """
        SELECT attributed_gmv_inr
        FROM analytics.fact_attribution
        """,

        """
        SELECT table_name
        FROM information_schema.tables
        """,

        "SELECT name FROM sqlite_master",

        "SELECT city FROM mart_city_daily",

        """
        SELECT city
        FROM other.analytics.mart_city_daily
        """,

        """
        SELECT city
        FROM analytics.unknown_table
        """,

        "SELECT 1"
    ]
)
def test_reject_unapproved_tables(sql):

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        """
        SELECT filename
        FROM read_csv_auto('private.csv')
        """,

        """
        SELECT filename
        FROM read_parquet('private.parquet')
        """,

        """
        SELECT file
        FROM glob('**/*')
        """,

        """
        SELECT read_blob('.env')
        FROM analytics.dim_city
        """,

        """
        SELECT getenv('GEMINI_API_KEY')
        FROM analytics.dim_city
        """,

        """
        SELECT current_setting('home_directory')
        FROM analytics.dim_city
        """,

        """
        SELECT *
        FROM analytics.mart_city_daily
        """,

        """
        SELECT m.*
        FROM analytics.mart_city_daily m
        """,

        """
        SELECT customer_id
        FROM analytics.mart_city_daily
        """,

        """
        SELECT SUM(m.customer_id)
        FROM analytics.mart_city_daily m
        """
    ]
)
def test_reject_sensitive_access(sql):

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        """
        SELECT city
        FROM analytics.dim_city
        LIMIT -1
        """,

        """
        SELECT city
        FROM analytics.dim_city
        LIMIT 0
        """,

        """
        SELECT city
        FROM analytics.dim_city
        LIMIT 10 OFFSET 100
        """,

        """
        SELECT city
        FROM analytics.dim_city
        UNION
        SELECT city
        FROM analytics.dim_restaurant
        """,

        """
        SELECT city
        FROM analytics.dim_city
        WHERE city IN (
            SELECT city
            FROM analytics.dim_restaurant
        )
        """,

        """
        WITH cities AS (
            SELECT city FROM analytics.dim_city
        )
        SELECT city FROM cities
        """,

        """
        SELECT a.city
        FROM analytics.dim_city a
        CROSS JOIN analytics.dim_city b
        """,

        """
        SELECT a.city
        FROM analytics.dim_city a,
             analytics.dim_city b
        """
    ]
)
def test_reject_unsupported_operations(sql):

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


@pytest.mark.parametrize(
    "sql",
    ["", "   ", None, 123, "SELECT FROM"]
)
def test_invalid_sql(sql):

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


def test_maximum_sql_length():

    sql = "SELECT " + (
        "x" * MAX_SQL_LENGTH
    )

    with pytest.raises(
        SQLSafetyError,
        match="maximum length"
    ):

        validate_sql(sql)


@pytest.mark.parametrize(
    "requested, expected",
    [
        (None, MAX_RESULT_ROWS),
        (5, 5),
        (200, 200),
        (10000, MAX_RESULT_ROWS)
    ]
)
def test_result_row_limit(requested, expected):

    sql = """
        SELECT city
        FROM analytics.dim_city
    """

    if requested is not None:

        sql += f" LIMIT {requested}"

    validated = validate_sql(sql)

    parsed = sqlglot.parse_one(
        validated,
        read="duckdb"
    )

    actual = int(
        parsed.args["limit"].expression.this
    )

    assert actual == expected


def test_sql_injection_with_multiple_statements():

    sql = """
        SELECT city
        FROM analytics.dim_city
        WHERE city = 'Kolkata';
        DELETE FROM analytics.dim_city;
    """

    with pytest.raises(SQLSafetyError):

        validate_sql(sql)


def test_keyword_inside_string_is_allowed():

    sql = """
        SELECT city
        FROM analytics.dim_city
        WHERE city = 'DROP TABLE'
    """

    assert validate_sql(sql).startswith("SELECT")

import sys

from pathlib import Path
from datetime import date
from decimal import Decimal

import pytest
import duckdb


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.services import query_executor as qe

from app.services.sql_safety import (
    SQLSafetyError
)


@pytest.mark.parametrize(
    "sql, expected",
    [
        (
            "SELECT SUM(gmv_inr) AS value "
            "FROM analytics.mart_city_daily",
            440228493
        ),
        (
            "SELECT SUM(delivered_orders) AS value "
            "FROM analytics.mart_city_daily",
            766975
        ),
        (
            "SELECT SUM(total_orders) AS value "
            "FROM analytics.mart_city_daily",
            811935
        ),
        (
            "SELECT SUM(eligible_spend_inr) AS value "
            "FROM analytics.mart_campaign_daily",
            7770833.48
        ),
        (
            "SELECT SUM(attributed_gmv_inr) AS value "
            "FROM analytics.mart_campaign_daily",
            24197007
        )
    ]
)
def test_validated_business_answers(sql, expected):

    result = qe.execute_generated_query(sql)

    assert result["row_count"] == 1

    assert result["rows"][0]["value"] == (
        pytest.approx(expected)
    )


def test_conventional_roas():

    result = qe.execute_generated_query("""
        SELECT
            SUM(attributed_gmv_inr)
            / NULLIF(SUM(eligible_spend_inr), 0)
            AS roas
        FROM analytics.mart_campaign_daily
    """)

    assert result["rows"][0]["roas"] == (
        pytest.approx(3.1138, abs=0.0001)
    )


def test_approved_customer_count():

    result = qe.execute_approved_query(
        "attributed_customer_count"
    )

    assert result["rows"][0][
        "attributed_customer_count"
    ] == 34360


def test_unknown_approved_query():

    with pytest.raises(qe.QueryExecutionError):

        qe.execute_approved_query(
            "export_customers"
        )


def test_row_limit():

    result = qe.execute_generated_query("""
        SELECT restaurant_id
        FROM analytics.dim_restaurant
        LIMIT 1000
    """)

    assert result["row_count"] == 200


def test_empty_result():

    result = qe.execute_generated_query("""
        SELECT city
        FROM analytics.dim_city
        WHERE city = 'Unknown City'
    """)

    assert result["row_count"] == 0

    assert result["rows"] == []


def test_invalid_column():

    with pytest.raises(qe.QueryExecutionError):

        qe.execute_generated_query("""
            SELECT nonexistent_column
            FROM analytics.dim_city
        """)


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE analytics.dim_city",
        "SELECT customer_id FROM analytics.fact_orders",
        "SELECT * FROM raw.orders"
    ]
)
def test_unsafe_queries_rejected(sql):

    with pytest.raises(SQLSafetyError):

        qe.execute_generated_query(sql)


@pytest.mark.parametrize(
    "value, expected",
    [
        (None, None),
        (True, True),
        (123, 123),
        ("Kolkata", "Kolkata"),
        (Decimal("12.50"), 12.5),
        (float("nan"), None),
        (float("inf"), None),
        (date(2026, 6, 1), "2026-06-01")
    ]
)
def test_normalize_value(value, expected):

    assert qe.normalize_value(value) == expected


def test_read_only_connection():

    connection = qe.open_connection()

    try:

        with pytest.raises(duckdb.Error):

            connection.execute("""
                CREATE TABLE security_test (
                    id INTEGER
                )
            """)

    finally:

        connection.close()


def test_external_access_disabled():

    connection = qe.open_connection()

    try:

        result = connection.execute("""
            SELECT current_setting(
                'enable_external_access'
            )
        """).fetchone()

        assert result[0] is False

    finally:

        connection.close()


def test_external_file_access_blocked(tmp_path):

    path = tmp_path / "security_test.csv"

    path.write_text(
        "id\n1\n",
        encoding="utf-8"
    )

    connection = qe.open_connection()

    try:

        with pytest.raises(duckdb.Error):

            connection.execute(
                "SELECT * FROM read_csv_auto(?)",
                [str(path)]
            )

    finally:

        connection.close()

import pytest

from app.services.answer_builder import (
    build_answer,
    format_value,
    format_indian_number
)


@pytest.mark.parametrize(
    "value, expected",
    [
        (100, "100"),
        (1000, "1,000"),
        (100000, "1,00,000"),
        (440228493, "44,02,28,493"),
        (7770833.48, "77,70,833.48"),
        (-123456, "-1,23,456")
    ]
)
def test_indian_number_format(value, expected):

    assert format_indian_number(value) == expected


@pytest.mark.parametrize(
    "column, value, expected",
    [
        ("total_gmv", 440228493, "₹44,02,28,493"),
        ("roas", 3.1138, "3.11x"),
        ("ctr_pct", 2.2937, "2.29%"),
        ("delivered_orders", 766975, "7,66,975"),
        ("city", "Kolkata", "Kolkata"),
        ("gmv", None, "Not available"),
        ("is_active", True, "Yes")
    ]
)
def test_metric_formatting(
    column, value, expected
):

    assert format_value(
        column, value
    ) == expected


def test_scalar_answer():

    result = {
        "columns": ["total_gmv"],
        "rows": [
            {"total_gmv": 440228493}
        ],
        "sql": "SELECT SUM(gmv_inr)"
    }

    answer = build_answer(result)

    assert answer["value"] == 440228493

    assert "₹44,02,28,493" in answer["answer"]

    assert set(answer.keys()) == {
        "answer", "value", "sql"
    }


def test_empty_answer():

    result = {
        "columns": ["city"],
        "rows": [],
        "sql": "SELECT city"
    }

    answer = build_answer(result)

    assert answer["value"] is None

    assert "No matching records" in answer["answer"]


def test_multiple_columns():

    result = {
        "columns": ["city", "ctr_pct"],
        "rows": [
            {
                "city": "Ahmedabad",
                "ctr_pct": 3.328
            }
        ],
        "sql": "SELECT city, ctr_pct"
    }

    answer = build_answer(result)

    assert "Ahmedabad" in answer["answer"]

    assert "3.33%" in answer["answer"]


def test_multiple_rows():

    result = {
        "columns": ["city"],
        "rows": [
            {"city": "Kolkata"},
            {"city": "Bengaluru"}
        ],
        "sql": "SELECT city"
    }

    answer = build_answer(result)

    assert "Returned 2 rows" in answer["answer"]

    assert "Kolkata" in answer["answer"]

    assert "Bengaluru" in answer["answer"]


def test_null_scalar():

    result = {
        "columns": ["total_gmv"],
        "rows": [
            {"total_gmv": None}
        ],
        "sql": "SELECT SUM(gmv_inr)"
    }

    answer = build_answer(result)

    assert answer["value"] is None

    assert "Not available" in answer["answer"]

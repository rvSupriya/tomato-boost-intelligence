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

from app.services.answer_builder import extract_headline_value


@pytest.mark.parametrize(
    "question, columns, row, expected",
    [
        (
            "What is Chennai's conventional ROAS?",
            ["city", "conventional_roas"],
            {
                "city": "Chennai",
                "conventional_roas": 2.9528
            },
            2.9528
        ),
        (
            "Which city has the highest CTR?",
            ["city", "ctr_pct"],
            {
                "city": "Ahmedabad",
                "ctr_pct": 3.328
            },
            "Ahmedabad"
        ),
        (
            "Which cuisine has the highest conversion rate?",
            ["cuisine", "conversion_pct"],
            {
                "cuisine": "Pizza",
                "conversion_pct": 5.935
            },
            "Pizza"
        ),
        (
            "Which restaurant has the highest GMV?",
            ["restaurant_name", "gmv_inr"],
            {
                "restaurant_name": "Example Restaurant",
                "gmv_inr": 500000
            },
            "Example Restaurant"
        ),
        (
            "What is the total GMV in Delhi?",
            ["city", "total_gmv"],
            {
                "city": "Delhi",
                "total_gmv": 48135211
            },
            48135211
        ),
        (
            "Compare GMV and advertising spend",
            ["gmv_inr", "eligible_spend_inr"],
            {
                "gmv_inr": 500000,
                "eligible_spend_inr": 10000
            },
            None
        ),
        (
            "What is the total GMV?",
            ["total_gmv"],
            {
                "total_gmv": 440228493
            },
            440228493
        ),
        (
            "Which city performed best?",
            ["city", "launch_group", "gmv_inr"],
            {
                "city": "Delhi",
                "launch_group": "late",
                "gmv_inr": 500000
            },
            None
        )
    ]
)
def test_question_aware_headline(
    question, columns, row, expected
):

    result = {
        "columns": columns,
        "rows": [row],
        "row_count": 1,
        "sql": "SELECT example"
    }

    assert extract_headline_value(
        result,
        question
    ) == expected


def test_multiple_rows_no_headline():

    result = {
        "columns": ["city", "gmv"],
        "rows": [
            {"city": "Delhi", "gmv": 100},
            {"city": "Mumbai", "gmv": 200}
        ]
    }

    assert extract_headline_value(
        result,
        "Compare cities"
    ) is None


def test_empty_rows_no_headline():

    result = {
        "columns": ["city"],
        "rows": []
    }

    assert extract_headline_value(
        result,
        "Which city?"
    ) is None
@pytest.mark.parametrize(
    "question, row, expected",
    [
        (
            "Which city has the highest advertising CTR?",
            {
                "city": "Ahmedabad",
                "click_through_rate": 3.328
            },
            "Ahmedabad"
        ),
        (
            "Which cuisine has the highest conversion rate?",
            {
                "cuisine": "Pizza",
                "click_conversion_rate": 5.935
            },
            "Pizza"
        ),
        (
            "What is Chennai's conventional ROAS?",
            {
                "city": "Chennai",
                "conventional_roas": 2.9528
            },
            2.9528
        ),
        (
            "Which city has the lowest GMV?",
            {
                "city": "Example City",
                "total_gmv_inr": 100000
            },
            "Example City"
        ),
        (
            "What is the total GMV in Example City?",
            {
                "city": "Example City",
                "total_gmv_inr": 100000
            },
            100000
        )
    ]
)
def test_build_answer_question_aware_headline(
    question,
    row,
    expected
):

    result = {
        "columns": list(row.keys()),
        "rows": [row],
        "row_count": 1,
        "sql": "SELECT test_result"
    }

    response = build_answer(
        result,
        question=question
    )

    assert response["value"] == expected

    assert response["sql"] == result["sql"]

from unittest.mock import Mock

import pytest

from fastapi.testclient import TestClient

from app.main import app

from app.routers import analyst as router_module

from app.services.gemini import GeminiError

from app.services.query_planner import (
    QueryPlanningError,
    MAX_QUESTION_LENGTH
)

from app.services.query_executor import (
    QueryExecutionError
)

from app.services.sql_safety import (
    SQLSafetyError
)

from app.services.analytical_intelligence import (
    AnalyticalIntelligenceError
)


client = TestClient(app)


def mock_analyst(monkeypatch, result):

    service = Mock(return_value=result)

    monkeypatch.setattr(
        router_module,
        "analyze_question",
        service
    )

    return service


def test_successful_ask(monkeypatch):

    mock_analyst(
        monkeypatch,
        {
            "answer": "Total GMV: ₹44,02,28,493.",
            "value": 440228493,
            "sql": (
                "SELECT SUM(gmv_inr) "
                "FROM analytics.mart_city_daily"
            )
        }
    )

    response = client.post(
        "/api/ask",
        json={"question": "What is total GMV?"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["value"] == 440228493

    assert set(data.keys()) == {
        "answer", "value", "sql"
    }

    assert data["sql"].startswith("SELECT")


@pytest.mark.parametrize(
    "value",
    [
        440228493,
        3.1138,
        0.5762,
        "Ahmedabad",
        None,
        True,
        0
    ]
)
def test_value_types_preserved(
    monkeypatch, value
):

    mock_analyst(
        monkeypatch,
        {
            "answer": "Analytical result.",
            "value": value,
            "sql": ""
        }
    )

    response = client.post(
        "/api/ask",
        json={"question": "Business question"}
    )

    assert response.status_code == 200

    actual = response.json()["value"]

    assert actual == value

    assert type(actual) is type(value)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"question": ""},
        {"question": "   "},
        {"question": None},
        {"question": 123},
        {"question": []},
        {"question": {}},
        {"question": "x" * (MAX_QUESTION_LENGTH + 1)}
    ]
)
def test_invalid_request(
    monkeypatch, payload
):

    service = Mock()

    monkeypatch.setattr(
        router_module,
        "analyze_question",
        service
    )

    response = client.post(
        "/api/ask",
        json=payload
    )

    assert response.status_code == 422

    service.assert_not_called()


def test_question_trimmed(monkeypatch):

    service = mock_analyst(
        monkeypatch,
        {
            "answer": "Analytical result.",
            "value": 100,
            "sql": ""
        }
    )

    response = client.post(
        "/api/ask",
        json={"question": "  Total GMV?  "}
    )

    assert response.status_code == 200

    service.assert_called_once_with(
        "Total GMV?"
    )


@pytest.mark.parametrize(
    "question, answer",
    [
        (
            "Which restaurant is best?",
            "Please specify the performance metric."
        ),
        (
            "Delete all orders.",
            "I cannot perform this request."
        ),
        (
            "What is Tomato's net profit?",
            "Profit data is unavailable."
        )
    ]
)
def test_non_sql_response(
    monkeypatch, question, answer
):

    mock_analyst(
        monkeypatch,
        {
            "answer": answer,
            "value": None,
            "sql": ""
        }
    )

    response = client.post(
        "/api/ask",
        json={"question": question}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == answer

    assert data["value"] is None

    assert data["sql"] == ""


@pytest.mark.parametrize(
    "error, expected_status",
    [
        (GeminiError("Sensitive internal error"), 503),
        (QueryPlanningError("Sensitive internal error"), 422),
        (QueryExecutionError("Sensitive internal error"), 422),
        (
            AnalyticalIntelligenceError(
                "Sensitive internal error"
            ),
            503
        ),
        (RuntimeError("Sensitive internal error"), 500)
    ]
)
def test_sanitized_error_handling(
    monkeypatch, error, expected_status
):

    monkeypatch.setattr(
        router_module,
        "analyze_question",
        Mock(side_effect=error)
    )

    response = client.post(
        "/api/ask",
        json={"question": "Total GMV?"}
    )

    assert response.status_code == expected_status

    assert "Sensitive internal error" not in response.text


def test_sql_safety_refusal(monkeypatch):

    monkeypatch.setattr(
        router_module,
        "analyze_question",
        Mock(
            side_effect=SQLSafetyError(
                "Unsafe query"
            )
        )
    )

    response = client.post(
        "/api/ask",
        json={"question": "Delete orders"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["sql"] == ""

    assert data["value"] is None

    assert "safety" in data["answer"]


def test_get_method_not_allowed():

    response = client.get("/api/ask")

    assert response.status_code == 405


def test_openapi_contract():

    response = client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()

    assert "/api/ask" in schema["paths"]

    assert "post" in schema["paths"]["/api/ask"]


def test_analyst_page_still_available():

    response = client.get("/analyst")

    assert response.status_code == 200

def test_detailed_ask(monkeypatch):

    result = {
        "answer": "GMV by city.",
        "value": None,
        "sql": (
            "SELECT city, SUM(gmv_inr) AS gmv "
            "FROM analytics.mart_city_daily "
            "GROUP BY city"
        ),
        "intent": "sql",
        "chart_type": "bar",
        "columns": ["city", "gmv"],
        "rows": [
            {
                "city": "Bengaluru",
                "gmv": 100
            },
            {
                "city": "Chennai",
                "gmv": 200
            }
        ],
        "row_count": 2
    }

    service = Mock(return_value=result)

    monkeypatch.setattr(
        router_module,
        "analyze_question_details",
        service
    )

    response = client.post(
        "/api/ask/details",
        json={"question": "Compare GMV by city"}
    )

    assert response.status_code == 200

    assert response.json() == result

    service.assert_called_once_with(
        "Compare GMV by city"
    )


def test_detailed_refusal(monkeypatch):

    monkeypatch.setattr(
        router_module,
        "analyze_question_details",
        Mock(
            side_effect=SQLSafetyError(
                "Unsafe query"
            )
        )
    )

    response = client.post(
        "/api/ask/details",
        json={"question": "Delete all orders"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["intent"] == "refusal"

    assert data["sql"] == ""

    assert data["value"] is None

    assert data["rows"] == []

    assert data["row_count"] == 0

    assert data["chart_type"] == "none"


def test_detailed_invalid_question():

    response = client.post(
        "/api/ask/details",
        json={"question": "   "}
    )

    assert response.status_code == 422


def test_original_contract_preserved(monkeypatch):

    mock_analyst(
        monkeypatch,
        {
            "answer": "Total GMV.",
            "value": 440228493,
            "sql": "SELECT SUM(gmv_inr)",
            "columns": ["gmv"],
            "rows": [{"gmv": 440228493}],
            "chart_type": "none"
        }
    )

    response = client.post(
        "/api/ask",
        json={"question": "What is total GMV?"}
    )

    assert response.status_code == 200

    assert set(response.json()) == {
        "answer",
        "value",
        "sql"
    }


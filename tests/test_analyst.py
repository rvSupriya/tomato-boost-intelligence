from unittest.mock import Mock

import pytest

from app.services import analyst


def test_sql_execution_pipeline(monkeypatch):

    planner = Mock(
        return_value={
            "intent": "sql",
            "sql": (
                "SELECT SUM(gmv_inr) AS total_gmv "
                "FROM analytics.mart_city_daily"
            ),
            "message": "",
            "chart_type": "none",
            "query_id": ""
        }
    )

    monkeypatch.setattr(
        analyst, "plan_question", planner
    )

    result = analyst.analyze_question(
        "What is total GMV?"
    )

    assert result["value"] == 440228493

    assert "₹44,02,28,493" in result["answer"]


def test_approved_query_pipeline(monkeypatch):

    monkeypatch.setattr(
        analyst,
        "plan_question",
        Mock(return_value={
            "intent": "approved_query",
            "sql": "",
            "message": "",
            "chart_type": "none",
            "query_id": "attributed_customer_count"
        })
    )

    result = analyst.analyze_question(
        "Distinct attributed customers?"
    )

    assert result["value"] == 34360


@pytest.mark.parametrize(
    "intent",
    [
        "clarification",
        "refusal",
        "unsupported",
        "causal",
        "rca"
    ]
)
def test_non_sql_requests(
    monkeypatch, intent
):

    monkeypatch.setattr(
        analyst,
        "plan_question",
        Mock(return_value={
            "intent": intent,
            "sql": "",
            "message": "Relevant explanation.",
            "chart_type": "none",
            "query_id": ""
        })
    )

    executor = Mock()

    approved_executor = Mock()

    monkeypatch.setattr(
        analyst,
        "execute_generated_query",
        executor
    )

    monkeypatch.setattr(
        analyst,
        "execute_approved_query",
        approved_executor
    )

    result = analyst.analyze_question(
        "Business question"
    )

    assert result["sql"] == ""

    assert result["value"] is None

    assert result["answer"]

    executor.assert_not_called()

    approved_executor.assert_not_called()
@pytest.mark.parametrize(
    "intent, question, expected",
    [
        (
            "causal",
            "What is incremental ROAS?",
            0.5762
        ),
        (
            "rca",
            "What was the payment failure rate?",
            64.4681
        )
    ]
)
def test_analytical_intelligence_pipeline(
    monkeypatch, intent, question, expected
):

    monkeypatch.setattr(
        analyst,
        "plan_question",
        Mock(return_value={
            "intent": intent,
            "sql": "",
            "message": "Analytical question.",
            "chart_type": "none",
            "query_id": ""
        })
    )

    result = analyst.analyze_question(question)

    assert result["value"] == (
        pytest.approx(expected, abs=0.001)
    )

    assert result["sql"] == ""
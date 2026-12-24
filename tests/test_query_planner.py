import sys
import json

from pathlib import Path
from unittest.mock import Mock

import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))


from app.services import query_planner as qp


def make_plan(**overrides):

    plan = {
        "intent": "sql",
        "sql": (
            "SELECT SUM(gmv_inr) AS gmv "
            "FROM analytics.mart_city_daily"
        ),
        "message": "Calculate total GMV.",
        "chart_type": "none",
        "query_id": ""
    }

    plan.update(overrides)

    return plan


@pytest.fixture
def mock_model(monkeypatch):

    model = Mock(
        return_value=json.dumps(make_plan())
    )

    monkeypatch.setattr(
        qp, "generate_text", model
    )

    return model


def test_valid_sql_plan(mock_model):

    plan = qp.plan_question(
        "What is total GMV?"
    )

    assert plan["intent"] == "sql"

    assert "LIMIT 200" in plan["sql"]


def test_json_mode_enabled(mock_model):

    qp.plan_question("What is total GMV?")

    kwargs = mock_model.call_args.kwargs

    assert kwargs["json_mode"] is True


def test_question_is_json_encoded(mock_model):

    question = 'GMV for "Bengaluru"?'

    qp.plan_question(question)

    prompt = mock_model.call_args.kwargs["prompt"]

    assert json.loads(prompt)["question"] == question


@pytest.mark.parametrize(
    "question",
    ["", "   ", None, 123, "x" * 1501]
)
def test_invalid_questions(
    mock_model, question
):

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question(question)

    mock_model.assert_not_called()


@pytest.mark.parametrize(
    "response",
    [
        "not json",
        "[]",
        "null",
        "{}",
        "123",
        '{"intent": "sql"}'
    ]
)
def test_invalid_model_response(
    mock_model, response
):

    mock_model.return_value = response

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


@pytest.mark.parametrize(
    "field,value",
    [
        ("intent", "unknown"),
        ("intent", 123),
        ("sql", None),
        ("chart_type", "scatter"),
        ("message", []),
        ("query_id", {})
    ]
)
def test_invalid_plan_fields(
    mock_model, field, value
):

    mock_model.return_value = json.dumps(
        make_plan(**{field: value})
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


@pytest.mark.parametrize(
    "intent",
    [
        "clarification",
        "refusal",
        "causal",
        "rca",
        "unsupported"
    ]
)
def test_non_sql_intents(
    mock_model, intent
):

    mock_model.return_value = json.dumps(
        make_plan(
            intent=intent,
            sql="",
            message="Relevant explanation."
        )
    )

    plan = qp.plan_question("Business question")

    assert plan["intent"] == intent

    assert plan["sql"] == ""


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE analytics.dim_city",
        "SELECT customer_id FROM analytics.fact_orders",
        "SELECT * FROM raw.orders",
        "SELECT read_blob('.env') FROM analytics.dim_city",
        (
            "SELECT city FROM analytics.dim_city; "
            "DELETE FROM analytics.dim_city"
        )
    ]
)
def test_unsafe_sql_becomes_refusal(
    mock_model, sql
):

    mock_model.return_value = json.dumps(
        make_plan(sql=sql)
    )

    plan = qp.plan_question("Unsafe question")

    assert plan["intent"] == "refusal"

    assert plan["sql"] == ""

    assert plan["chart_type"] == "none"


def test_approved_query(mock_model):

    mock_model.return_value = json.dumps(
        make_plan(
            intent="approved_query",
            sql="",
            query_id="attributed_customer_count"
        )
    )

    plan = qp.plan_question(
        "Distinct attributed customers?"
    )

    assert plan["intent"] == "approved_query"

    assert plan["query_id"] == (
        "attributed_customer_count"
    )

    assert plan["sql"] == ""


def test_unknown_approved_query(mock_model):

    mock_model.return_value = json.dumps(
        make_plan(
            intent="approved_query",
            sql="",
            query_id="export_customers"
        )
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Export customers")


def test_approved_query_cannot_include_sql(
    mock_model
):

    mock_model.return_value = json.dumps(
        make_plan(
            intent="approved_query",
            query_id="attributed_customer_count"
        )
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Customer count")


def test_non_sql_intent_cannot_include_sql(
    mock_model
):

    mock_model.return_value = json.dumps(
        make_plan(intent="refusal")
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Delete orders")


def test_sql_intent_requires_query(mock_model):

    mock_model.return_value = json.dumps(
        make_plan(sql="")
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


def test_sql_intent_cannot_include_query_id(
    mock_model
):

    mock_model.return_value = json.dumps(
        make_plan(
            query_id="attributed_customer_count"
        )
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


def test_non_sql_intent_requires_message(
    mock_model
):

    mock_model.return_value = json.dumps(
        make_plan(
            intent="clarification",
            sql="",
            message=""
        )
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Best restaurant?")


def test_non_sql_intent_cannot_request_chart(
    mock_model
):

    mock_model.return_value = json.dumps(
        make_plan(
            intent="refusal",
            sql="",
            chart_type="bar"
        )
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Delete orders")


def test_unexpected_response_field(mock_model):

    mock_model.return_value = json.dumps(
        make_plan(extra_field="unexpected")
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


def test_oversized_response(mock_model):

    mock_model.return_value = (
        "x" * (qp.MAX_PLAN_LENGTH + 1)
    )

    with pytest.raises(qp.QueryPlanningError):

        qp.plan_question("Total GMV?")


def test_planner_instruction():

    instruction = qp.build_planner_instruction()

    assert "APPROVED SQL TABLES" in instruction

    assert "METRIC DEFINITIONS" in instruction

    assert "analytics.mart_city_daily" in instruction

    assert "Do not use SELECT *" in instruction

    assert "Return JSON only" in instruction

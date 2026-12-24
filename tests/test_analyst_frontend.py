import pytest

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_workspace_available():

    response = client.get("/analyst")

    assert response.status_code == 200

    assert "AI Analyst" in response.text


@pytest.mark.parametrize(
    "element_id",
    [
        "ai-form",
        "ai-question",
        "ai-submit",
        "ai-conversation",
        "ai-welcome",
        "ai-clear",
        "ai-character-count"
    ]
)
def test_workspace_elements(element_id):

    response = client.get("/analyst")

    assert f'id="{element_id}"' in response.text


def test_suggested_questions():

    response = client.get("/analyst")

    assert response.text.count("data-question=") == 6


def test_plotly_loaded():

    response = client.get("/analyst")

    assert "plotly-2.35.2.min.js" in response.text


def test_analyst_script_referenced():

    response = client.get("/analyst")

    assert "/static/js/analyst.js" in response.text


def test_analyst_script_available():

    response = client.get("/static/js/analyst.js")

    assert response.status_code == 200


def test_detailed_endpoint_used():

    response = client.get("/static/js/analyst.js")

    assert "/api/ask/details" in response.text


@pytest.mark.parametrize(
    "function_name",
    [
        "renderChart",
        "renderTable",
        "renderSQL",
        "renderAnswer",
        "askQuestion",
        "formatValue"
    ]
)
def test_rendering_functions(function_name):

    response = client.get("/static/js/analyst.js")

    assert f"function {function_name}(" in response.text


def test_safe_text_rendering():

    response = client.get("/static/js/analyst.js")

    assert "textContent" in response.text

    assert "innerHTML" not in response.text


def test_loading_and_timeout():

    response = client.get("/static/js/analyst.js")

    assert "AbortController" in response.text

    assert "setBusy" in response.text


def test_workspace_styles_available():

    response = client.get("/static/css/styles.css")

    assert response.status_code == 200

    assert ".ai-workspace" in response.text

    assert ".ai-result-table" in response.text

    assert ".ai-composer" in response.text

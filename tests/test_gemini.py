import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services import gemini


@pytest.fixture(autouse=True)
def configure_gemini(monkeypatch):

    monkeypatch.setattr(
        gemini, "GEMINI_API_KEY", "test-key"
    )

    monkeypatch.setattr(
        gemini, "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    def block_network(*args, **kwargs):
        pytest.fail("Unexpected live API request")

    monkeypatch.setattr(
        gemini.requests, "post", block_network
    )


def mock_response(
    monkeypatch, status_code=200, body=None
):

    response = Mock()

    response.status_code = status_code
    response.ok = 200 <= status_code < 300
    response.json.return_value = body

    post = Mock(return_value=response)

    monkeypatch.setattr(
        gemini.requests, "post", post
    )

    return post


def successful_body(text="CONNECTION_OK"):

    return {
        "candidates": [
            {
                "finishReason": "STOP",
                "content": {
                    "parts": [
                        {"text": text}
                    ]
                }
            }
        ]
    }


def test_successful_generation(monkeypatch):

    mock_response(
        monkeypatch,
        body=successful_body()
    )

    assert gemini.generate_text(
        "Test prompt"
    ) == "CONNECTION_OK"


def test_request_configuration(monkeypatch):

    post = mock_response(
        monkeypatch,
        body=successful_body()
    )

    gemini.generate_text(
        "Test prompt",
        system_instruction="Return valid SQL"
    )

    args, kwargs = post.call_args

    assert args[0].endswith(
        "/models/gemini-3.5-flash-lite:generateContent"
    )

    assert kwargs["headers"]["x-goog-api-key"] == (
        "test-key"
    )

    assert "test-key" not in args[0]

    assert kwargs["timeout"] == (
        gemini.GEMINI_TIMEOUT_SECONDS
    )

    assert kwargs["json"]["contents"][0]["parts"][0][
        "text"
    ] == "Test prompt"

    assert kwargs["json"]["systemInstruction"][
        "parts"
    ][0]["text"] == "Return valid SQL"


def test_missing_api_key(monkeypatch):

    monkeypatch.setattr(
        gemini, "GEMINI_API_KEY", ""
    )

    with pytest.raises(
        gemini.GeminiError,
        match="API key is not configured"
    ):

        gemini.generate_text("Test prompt")


@pytest.mark.parametrize(
    "prompt",
    ["", "   ", None, 123]
)
def test_invalid_prompt(prompt):

    with pytest.raises(
        gemini.GeminiError,
        match="Prompt cannot be empty"
    ):

        gemini.generate_text(prompt)


@pytest.mark.parametrize(
    "status,message",
    [
        (401, "authentication"),
        (403, "permission"),
        (404, "model is unavailable"),
        (429, "quota or rate limit"),
        (500, "HTTP 500"),
        (503, "HTTP 503")
    ]
)
def test_http_errors(
    monkeypatch, status, message
):

    mock_response(
        monkeypatch,
        status_code=status
    )

    with pytest.raises(
        gemini.GeminiError,
        match=message
    ):

        gemini.generate_text("Test prompt")


def test_timeout(monkeypatch):

    monkeypatch.setattr(
        gemini.requests,
        "post",
        Mock(side_effect=requests.Timeout)
    )

    with pytest.raises(
        gemini.GeminiError,
        match="timed out"
    ):

        gemini.generate_text("Test prompt")


def test_connection_error(monkeypatch):

    monkeypatch.setattr(
        gemini.requests,
        "post",
        Mock(side_effect=requests.ConnectionError)
    )

    with pytest.raises(
        gemini.GeminiError,
        match="Unable to connect"
    ):

        gemini.generate_text("Test prompt")


def test_no_candidates(monkeypatch):

    mock_response(
        monkeypatch,
        body={"candidates": []}
    )

    with pytest.raises(
        gemini.GeminiError,
        match="no response candidates"
    ):

        gemini.generate_text("Test prompt")


@pytest.mark.parametrize(
    "reason",
    ["MAX_TOKENS", "SAFETY", "RECITATION"]
)
def test_incomplete_response(
    monkeypatch, reason
):

    body = successful_body()

    body["candidates"][0][
        "finishReason"
    ] = reason

    mock_response(monkeypatch, body=body)

    with pytest.raises(
        gemini.GeminiError,
        match="incomplete or blocked"
    ):

        gemini.generate_text("Test prompt")


def test_empty_response(monkeypatch):

    mock_response(
        monkeypatch,
        body=successful_body(" ")
    )

    with pytest.raises(
        gemini.GeminiError,
        match="empty response"
    ):

        gemini.generate_text("Test prompt")


def test_excludes_thought_parts(monkeypatch):

    body = successful_body()

    body["candidates"][0]["content"]["parts"] = [
        {
            "text": "Internal reasoning",
            "thought": True
        },
        {
            "text": "Final answer"
        }
    ]

    mock_response(monkeypatch, body=body)

    assert gemini.generate_text(
        "Test prompt"
    ) == "Final answer"


def test_multiple_text_parts(monkeypatch):

    body = successful_body()

    body["candidates"][0]["content"]["parts"] = [
        {"text": "First line"},
        {"text": "Second line"}
    ]

    mock_response(monkeypatch, body=body)

    assert gemini.generate_text(
        "Test prompt"
    ) == "First line\nSecond line"


def test_invalid_json(monkeypatch):

    post = mock_response(monkeypatch)

    post.return_value.json.side_effect = ValueError

    with pytest.raises(
        gemini.GeminiError,
        match="Unable to parse"
    ):

        gemini.generate_text("Test prompt")

def test_json_response_mode(monkeypatch):

    post = mock_response(
        monkeypatch,
        body=successful_body('{"status": "ok"}')
    )

    gemini.generate_text(
        "Return JSON",
        json_mode=True
    )

    config = post.call_args.kwargs[
        "json"
    ]["generationConfig"]

    assert config["responseMimeType"] == (
        "application/json"
    )


def test_default_text_response_mode(monkeypatch):

    post = mock_response(
        monkeypatch,
        body=successful_body()
    )

    gemini.generate_text("Return text")

    config = post.call_args.kwargs[
        "json"
    ]["generationConfig"]

    assert "responseMimeType" not in config
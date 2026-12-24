from unittest.mock import Mock, patch

import pytest
import requests

from app.services.gemini import (
    post_with_retry,
    GeminiError
)


def make_response(status_code):

    response = Mock()

    response.status_code = status_code

    return response


def call_gemini():

    return post_with_retry(
        "https://example.com",
        {},
        {}
    )


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_success_without_retry(mock_post, mock_sleep):

    mock_post.return_value = make_response(200)

    result = call_gemini()

    assert result.status_code == 200
    assert mock_post.call_count == 1

    mock_sleep.assert_not_called()


@pytest.mark.parametrize(
    "status_code",
    [429, 500, 502, 503, 504]
)
@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_retryable_status(
    mock_post,
    mock_sleep,
    status_code
):

    mock_post.side_effect = [
        make_response(status_code),
        make_response(200)
    ]

    result = call_gemini()

    assert result.status_code == 200
    assert mock_post.call_count == 2
    assert mock_sleep.call_count == 1


@pytest.mark.parametrize(
    "status_code",
    [400, 401, 403, 404]
)
@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_non_retryable_status(
    mock_post,
    mock_sleep,
    status_code
):

    mock_post.return_value = make_response(
        status_code
    )

    result = call_gemini()

    assert result.status_code == status_code
    assert mock_post.call_count == 1

    mock_sleep.assert_not_called()


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_retry_limit(mock_post, mock_sleep):

    mock_post.return_value = make_response(503)

    result = call_gemini()

    assert result.status_code == 503
    assert mock_post.call_count == 3
    assert mock_sleep.call_count == 2


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_timeout_then_success(mock_post, mock_sleep):

    mock_post.side_effect = [
        requests.exceptions.Timeout(),
        make_response(200)
    ]

    result = call_gemini()

    assert result.status_code == 200
    assert mock_post.call_count == 2


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_connection_error_then_success(
    mock_post,
    mock_sleep
):

    mock_post.side_effect = [
        requests.exceptions.ConnectionError(),
        make_response(200)
    ]

    result = call_gemini()

    assert result.status_code == 200
    assert mock_post.call_count == 2


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_persistent_timeout(mock_post, mock_sleep):

    mock_post.side_effect = (
        requests.exceptions.Timeout()
    )

    with pytest.raises(GeminiError):

        call_gemini()

    assert mock_post.call_count == 3
    assert mock_sleep.call_count == 2


@patch("app.services.gemini.time.sleep")
@patch("app.services.gemini.requests.post")
def test_exponential_backoff(mock_post, mock_sleep):

    mock_post.side_effect = [
        make_response(503),
        make_response(503),
        make_response(200)
    ]

    result = call_gemini()

    delays = [
        call.args[0]
        for call in mock_sleep.call_args_list
    ]

    assert result.status_code == 200
    assert len(delays) == 2

    assert 1.0 <= delays[0] <= 1.25
    assert 2.0 <= delays[1] <= 2.25


@patch("app.services.gemini.time.monotonic")
@patch("app.services.gemini.requests.post")
def test_request_budget_exhausted(
    mock_post,
    mock_monotonic
):

    mock_monotonic.side_effect = [
        0.0,
        66.0
    ]

    with pytest.raises(GeminiError):

        call_gemini()

    mock_post.assert_not_called()

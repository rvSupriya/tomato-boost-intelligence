from unittest.mock import patch

import pytest

from app.services.request_guard import RequestGuard


def make_guard():

    return RequestGuard(
        per_ip_limit=3,
        global_limit=5,
        max_concurrent=2,
        window_seconds=60
    )


def complete_request(guard, client_ip):

    result = guard.acquire(client_ip)

    if result["allowed"]:

        guard.release()

    return result


def test_first_request_allowed():

    guard = make_guard()

    result = guard.acquire("client-a")

    assert result["allowed"] is True

    assert result["status_code"] == 200

    guard.release()


def test_per_ip_limit():

    guard = make_guard()

    for _ in range(3):

        assert complete_request(
            guard,
            "client-a"
        )["allowed"]

    result = guard.acquire("client-a")

    assert result["allowed"] is False

    assert result["status_code"] == 429


def test_different_ip_allowed():

    guard = make_guard()

    for _ in range(3):

        complete_request(
            guard,
            "client-a"
        )

    result = complete_request(
        guard,
        "client-b"
    )

    assert result["allowed"] is True


def test_global_limit():

    guard = make_guard()

    for i in range(5):

        assert complete_request(
            guard,
            f"client-{i}"
        )["allowed"]

    result = guard.acquire("new-client")

    assert result["allowed"] is False

    assert result["status_code"] == 429


def test_concurrency_limit():

    guard = make_guard()

    assert guard.acquire(
        "client-a"
    )["allowed"]

    assert guard.acquire(
        "client-b"
    )["allowed"]

    result = guard.acquire("client-c")

    assert result["allowed"] is False

    assert result["status_code"] == 503

    guard.release()

    guard.release()


def test_release_allows_new_request():

    guard = make_guard()

    guard.acquire("client-a")

    guard.acquire("client-b")

    guard.release()

    result = guard.acquire("client-c")

    assert result["allowed"] is True


def test_release_never_negative():

    guard = make_guard()

    guard.release()

    assert guard.active_requests == 0


def test_rate_limit_expires():

    guard = make_guard()

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=100
    ):

        for _ in range(3):

            complete_request(
                guard,
                "client-a"
            )

        assert not guard.acquire(
            "client-a"
        )["allowed"]

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=161
    ):

        result = complete_request(
            guard,
            "client-a"
        )

        assert result["allowed"] is True


def test_global_limit_expires():

    guard = make_guard()

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=100
    ):

        for i in range(5):

            complete_request(
                guard,
                f"client-{i}"
            )

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=161
    ):

        result = complete_request(
            guard,
            "new-client"
        )

        assert result["allowed"] is True


def test_expired_clients_removed():

    guard = make_guard()

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=100
    ):

        complete_request(
            guard,
            "old-client"
        )

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=161
    ):

        complete_request(
            guard,
            "new-client"
        )

    assert "old-client" not in guard.ip_requests

    assert "new-client" in guard.ip_requests


def test_retry_after_header_value():

    guard = make_guard()

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=100
    ):

        for _ in range(3):

            complete_request(
                guard,
                "client-a"
            )

    with patch(
        "app.services.request_guard.time.monotonic",
        return_value=130
    ):

        result = guard.acquire("client-a")

        assert result["retry_after"] == 30


def test_rejected_requests_not_counted():

    guard = make_guard()

    for _ in range(3):

        complete_request(
            guard,
            "client-a"
        )

    guard.acquire("client-a")

    assert len(guard.global_requests) == 3


def test_concurrency_rejection_not_counted():

    guard = make_guard()

    guard.acquire("client-a")

    guard.acquire("client-b")

    guard.acquire("client-c")

    assert len(guard.global_requests) == 2

    assert "client-c" not in guard.ip_requests


@pytest.mark.parametrize(
    "settings",
    [
        {"per_ip_limit": 0},
        {"global_limit": 0},
        {"max_concurrent": 0},
        {"window_seconds": 0}
    ]
)
def test_invalid_configuration(settings):

    with pytest.raises(ValueError):

        RequestGuard(**settings)

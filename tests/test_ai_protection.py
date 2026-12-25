from fastapi import FastAPI

from fastapi.testclient import TestClient

from app.middleware.ai_protection import (
    AIProtectionMiddleware
)

from app.services.request_guard import (
    RequestGuard,
    MAX_REQUEST_BODY_BYTES
)


def make_client():

    guard = RequestGuard(
        per_ip_limit=3,
        global_limit=10,
        max_concurrent=2,
        window_seconds=60
    )

    app = FastAPI()

    @app.post("/api/ask")
    @app.post("/api/ask/details")
    def ask(payload: dict):

        return {
            "answer": "Test answer",
            "value": 123,
            "sql": "SELECT 123"
        }

    @app.get("/health")
    def health():

        return {
            "status": "healthy"
        }

    app.add_middleware(
        AIProtectionMiddleware,
        guard=guard
    )

    return TestClient(app), guard


def test_normal_request():

    client, guard = make_client()

    response = client.post(
        "/api/ask",
        json={
            "question": "What is total GMV?"
        }
    )

    assert response.status_code == 200

    assert response.json() == {
        "answer": "Test answer",
        "value": 123,
        "sql": "SELECT 123"
    }

    assert guard.active_requests == 0


def test_details_endpoint_protected():

    client, guard = make_client()

    response = client.post(
        "/api/ask/details",
        json={
            "question": "Show city trends"
        }
    )

    assert response.status_code == 200

    assert len(guard.global_requests) == 1


def test_shared_endpoint_rate_limit():

    client, guard = make_client()

    for path in [
        "/api/ask",
        "/api/ask/details",
        "/api/ask"
    ]:

        response = client.post(
            path,
            json={"question": "Test"}
        )

        assert response.status_code == 200

    response = client.post(
        "/api/ask/details",
        json={"question": "Test"}
    )

    assert response.status_code == 429

    assert "retry-after" in response.headers

    assert guard.active_requests == 0


def test_health_not_rate_limited():

    client, guard = make_client()

    for _ in range(20):

        response = client.get("/health")

        assert response.status_code == 200

    assert len(guard.global_requests) == 0


def test_oversized_request():

    client, guard = make_client()

    response = client.post(
        "/api/ask",
        json={
            "question": (
                "x" * MAX_REQUEST_BODY_BYTES
            )
        }
    )

    assert response.status_code == 413

    assert guard.active_requests == 0

    assert len(guard.global_requests) == 0


def test_actual_body_size_enforced():

    client, guard = make_client()

    response = client.post(
        "/api/ask",
        content=(
            b"x" * (MAX_REQUEST_BODY_BYTES + 1)
        ),
        headers={
            "content-length": "1",
            "content-type": "application/json"
        }
    )

    assert response.status_code == 413

    assert guard.active_requests == 0


def test_invalid_content_length():

    client, guard = make_client()

    response = client.post(
        "/api/ask",
        content=b"{}",
        headers={
            "content-length": "invalid"
        }
    )

    assert response.status_code == 400

    assert guard.active_requests == 0


def test_concurrency_rejection():

    client, guard = make_client()

    guard.acquire("client-a")

    guard.acquire("client-b")

    try:

        response = client.post(
            "/api/ask",
            json={"question": "Test"}
        )

        assert response.status_code == 503

        assert (
            response.headers["retry-after"]
            == "5"
        )

    finally:

        guard.release()

        guard.release()

    assert guard.active_requests == 0


def test_invalid_json_releases_slot():

    client, guard = make_client()

    response = client.post(
        "/api/ask",
        content=b"invalid-json",
        headers={
            "content-type": "application/json"
        }
    )

    assert response.status_code == 422

    assert guard.active_requests == 0


def test_forwarded_header_not_trusted():

    client, guard = make_client()

    for i in range(3):

        response = client.post(
            "/api/ask",
            json={"question": "Test"},
            headers={
                "X-Forwarded-For": f"192.0.2.{i}"
            }
        )

        assert response.status_code == 200

    response = client.post(
        "/api/ask",
        json={"question": "Test"},
        headers={
            "X-Forwarded-For": "192.0.2.100"
        }
    )

    assert response.status_code == 429


def test_application_exception_releases_slot():

    guard = RequestGuard()

    app = FastAPI()

    @app.post("/api/ask")
    def ask(payload: dict):

        raise RuntimeError("Test exception")

    app.add_middleware(
        AIProtectionMiddleware,
        guard=guard
    )

    client = TestClient(
        app,
        raise_server_exceptions=False
    )

    response = client.post(
        "/api/ask",
        json={"question": "Test"}
    )

    assert response.status_code == 500

    assert guard.active_requests == 0

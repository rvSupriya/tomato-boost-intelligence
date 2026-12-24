import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    "path, expected_text",
    [
        ("/", "Is restaurant advertising"),
        ("/ads", "Ads Team Dashboard"),
        ("/restaurant", "Restaurant Dashboard"),
        ("/incidents", "Root Cause Intelligence"),
        ("/analyst", "AI Analyst")
    ]
)
def test_html_pages(client, path, expected_text):

    response = client.get(path)

    assert response.status_code == 200

    assert "text/html" in response.headers[
        "content-type"
    ]

    assert expected_text in response.text


def test_stylesheet(client):

    response = client.get(
        "/static/css/styles.css"
    )

    assert response.status_code == 200

    assert "text/css" in response.headers[
        "content-type"
    ]


def test_javascript(client):

    response = client.get(
        "/static/js/common.js"
    )

    assert response.status_code == 200

    assert "fetchJSON" in response.text


def test_navigation_links(client):

    response = client.get("/")

    for path in [
        "/ads",
        "/restaurant",
        "/incidents",
        "/analyst"
    ]:

        assert f'href="{path}"' in response.text


def test_application_info_preserved(client):

    response = client.get("/api/info")

    assert response.status_code == 200

    assert response.json()["application"] == (
        "Tomato Boost Intelligence"
    )


def test_health_preserved(client):

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


def test_ads_api_preserved(client):

    response = client.get("/api/ads/overview")

    assert response.status_code == 200

    assert "metrics" in response.json()


def test_restaurant_api_preserved(client):

    response = client.get(
        "/api/restaurants/RCHE093/overview"
    )

    assert response.status_code == 200

    assert "sales" in response.json()


def test_unknown_page(client):

    response = client.get("/unknown-page")

    assert response.status_code == 404

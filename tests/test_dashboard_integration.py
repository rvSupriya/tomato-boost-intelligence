import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app


START_DATE = "2026-04-06"
END_DATE = "2026-10-04"

PERIOD = {
    "start_date": START_DATE,
    "end_date": END_DATE
}


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    "route",
    [
        "/",
        "/ads",
        "/restaurant",
        "/incidents",
        "/analyst"
    ]
)
def test_workspace_pages(client, route):

    response = client.get(route)

    assert response.status_code == 200

    assert "text/html" in response.headers["content-type"]


@pytest.mark.parametrize(
    "route",
    [
        "/",
        "/ads",
        "/restaurant",
        "/incidents",
        "/analyst"
    ]
)
def test_shared_navigation(client, route):

    response = client.get(route)

    for link in [
        "/",
        "/ads",
        "/restaurant",
        "/incidents",
        "/analyst"
    ]:

        assert f'href="{link}"' in response.text


def test_application_health(client):

    response = client.get("/health")

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "healthy"

    assert result["database"]["read_only"] is True


@pytest.mark.parametrize(
    "route",
    [
        "/api/filters/options",
        "/api/restaurants/options",
        "/api/rca/incident"
    ]
)
def test_supporting_endpoints(client, route):

    response = client.get(route)

    assert response.status_code == 200

    assert "application/json" in response.headers[
        "content-type"
    ]


def test_full_period_ads_metrics(client):

    response = client.get(
        "/api/ads/overview",
        params=PERIOD
    )

    assert response.status_code == 200

    metrics = response.json()["metrics"]

    assert metrics["total_gmv_inr"] == 440228493

    assert metrics["delivered_orders"] == 766975

    assert metrics["eligible_clicks"] == 804508

    assert metrics["eligible_impressions"] == 35075238

    assert metrics["attributed_orders"] == 42014

    assert metrics["eligible_spend_inr"] == pytest.approx(
        7770833.48
    )


def test_city_filter_consistency(client):

    response = client.get(
        "/api/ads/overview",
        params={
            **PERIOD,
            "city": "Kolkata",
            "cuisine": "Chinese"
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["filters"]["city"] == "Kolkata"

    assert result["filters"]["cuisine"] == "Chinese"

    assert result["metrics"]["total_gmv_inr"] == 6988295

    assert result["metrics"]["eligible_spend_inr"] == (
        pytest.approx(57103.97)
    )


def test_objective_preserves_sales_scope(client):

    params = {
        **PERIOD,
        "city": "Bengaluru",
        "cuisine": "Biryani"
    }

    unfiltered = client.get(
        "/api/ads/overview",
        params=params
    )

    filtered = client.get(
        "/api/ads/overview",
        params={
            **params,
            "objective": "visibility"
        }
    )

    assert unfiltered.status_code == 200

    assert filtered.status_code == 200

    before = unfiltered.json()["metrics"]

    after = filtered.json()["metrics"]

    for metric in [
        "total_gmv_inr",
        "total_orders",
        "delivered_orders"
    ]:

        assert before[metric] == after[metric]

    assert after["eligible_spend_inr"] <= (
        before["eligible_spend_inr"]
    )


def test_restaurant_trends_reconcile(client):

    overview = client.get(
        "/api/restaurants/RCHE093/overview",
        params=PERIOD
    )

    trends = client.get(
        "/api/restaurants/RCHE093/trends",
        params=PERIOD
    )

    assert overview.status_code == 200

    assert trends.status_code == 200

    summary = overview.json()

    rows = trends.json()["data"]

    assert len(rows) == 182

    assert sum(
        row["sales"]["gmv_inr"]
        for row in rows
    ) == summary["sales"]["gmv_inr"]

    assert sum(
        row["advertising"]["eligible_spend_inr"]
        for row in rows
    ) == pytest.approx(
        summary["advertising"]["eligible_spend_inr"]
    )


def test_restaurant_date_filter(client):

    full = client.get(
        "/api/restaurants/RCHE093/overview",
        params=PERIOD
    )

    partial = client.get(
        "/api/restaurants/RCHE093/overview",
        params={
            "start_date": "2026-06-01",
            "end_date": "2026-06-30"
        }
    )

    assert full.status_code == 200

    assert partial.status_code == 200

    assert partial.json()["sales"]["gmv_inr"] <= (
        full.json()["sales"]["gmv_inr"]
    )


def test_rca_matches_dashboard_data(client):

    response = client.get("/api/rca/incident")

    assert response.status_code == 200

    incident = response.json()["incident"]

    baseline = client.get(
        "/api/ads/overview",
        params={
            "start_date": "2026-08-17",
            "end_date": "2026-08-23",
            "city": "Kolkata"
        }
    )

    anomaly = client.get(
        "/api/ads/overview",
        params={
            "start_date": "2026-08-24",
            "end_date": "2026-08-30",
            "city": "Kolkata"
        }
    )

    assert baseline.status_code == 200

    assert anomaly.status_code == 200

    decline = (
        baseline.json()["metrics"]["total_gmv_inr"]
        - anomaly.json()["metrics"]["total_gmv_inr"]
    )

    assert decline == pytest.approx(
        incident["observed_gmv_decline_inr"]
    )


@pytest.mark.parametrize(
    "path",
    [
        "/static/css/styles.css",
        "/static/js/ads.js",
        "/static/js/restaurant.js",
        "/static/js/rca.js"
    ]
)
def test_static_assets(client, path):

    response = client.get(path)

    assert response.status_code == 200

    assert len(response.content) > 0


def test_unknown_route(client):

    response = client.get("/unknown-dashboard")

    assert response.status_code == 404

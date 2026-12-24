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


@pytest.fixture(scope="module")
def restaurant_page(client):

    return client.get("/restaurant")


def test_restaurant_page_available(restaurant_page):

    assert restaurant_page.status_code == 200

    assert "text/html" in restaurant_page.headers[
        "content-type"
    ]


def test_restaurant_page_title(restaurant_page):

    assert "Restaurant Intelligence" in restaurant_page.text


@pytest.mark.parametrize(
    "element_id",
    [
        "restaurant-id",
        "start-date",
        "end-date",
        "apply-filters",
        "reset-filters"
    ]
)
def test_filter_controls(restaurant_page, element_id):

    assert f'id="{element_id}"' in restaurant_page.text


@pytest.mark.parametrize(
    "element_id",
    [
        "restaurant-name",
        "restaurant-profile",
        "restaurant-activity"
    ]
)
def test_restaurant_profile(restaurant_page, element_id):

    assert f'id="{element_id}"' in restaurant_page.text


@pytest.mark.parametrize(
    "element_id",
    [
        "restaurant-kpis",
        "peer-kpis"
    ]
)
def test_kpi_containers(restaurant_page, element_id):

    assert f'id="{element_id}"' in restaurant_page.text


@pytest.mark.parametrize(
    "chart_id",
    [
        "restaurant-gmv-chart",
        "restaurant-ads-chart",
        "order-outcomes-chart",
        "restaurant-funnel-chart",
        "peer-gmv-chart",
        "peer-roas-chart"
    ]
)
def test_chart_containers(restaurant_page, chart_id):

    assert f'id="{chart_id}"' in restaurant_page.text


def test_peer_description(restaurant_page):

    assert 'id="peer-description"' in restaurant_page.text


def test_causal_disclosure(restaurant_page):

    assert (
        "Restaurant-level incrementality has not been estimated"
        in restaurant_page.text
    )


def test_plotly_included(restaurant_page):

    assert "plotly-2.35.2.min.js" in restaurant_page.text


def test_restaurant_javascript(client):

    response = client.get("/static/js/restaurant.js")

    assert response.status_code == 200

    assert "loadRestaurantDashboard" in response.text

    assert "renderPeerComparison" in response.text


def test_restaurant_options(client):

    response = client.get("/api/restaurants/options")

    assert response.status_code == 200

    result = response.json()

    assert result["count"] == 1080

    assert len(result["data"]) == 1080


def test_restaurant_options_unique(client):

    response = client.get("/api/restaurants/options")

    rows = response.json()["data"]

    ids = [row["restaurant_id"] for row in rows]

    assert len(ids) == len(set(ids))


def test_restaurant_options_cities(client):

    response = client.get("/api/restaurants/options")

    rows = response.json()["data"]

    cities = {row["city"] for row in rows}

    assert len(cities) == 9


def test_default_restaurant_available(client):

    response = client.get("/api/restaurants/options")

    rows = response.json()["data"]

    matches = [
        row for row in rows
        if row["restaurant_id"] == "RCHE093"
    ]

    assert len(matches) == 1

    assert matches[0]["city"] == "Chennai"

    assert matches[0]["cuisine"] == "Street Food"


def test_restaurant_overview_values(client):

    response = client.get(
        "/api/restaurants/RCHE093/overview",
        params={
            "start_date": "2026-04-06",
            "end_date": "2026-10-04"
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["sales"]["gmv_inr"] == 967046

    assert result["sales"]["delivered_orders"] == 2739

    assert result["advertising"][
        "eligible_spend_inr"
    ] == pytest.approx(40734.36)

    assert result["advertising"][
        "conventional_roas"
    ] == pytest.approx(4.0288591744)


def test_advertising_funnel_consistency(client):

    response = client.get(
        "/api/restaurants/RCHE093/overview",
        params={
            "start_date": "2026-04-06",
            "end_date": "2026-10-04"
        }
    )

    assert response.status_code == 200

    advertising = response.json()["advertising"]

    assert advertising["eligible_impressions"] == 122373

    assert advertising["eligible_clicks"] == 3341

    assert advertising["converted_clicks"] == 467

    assert advertising["attributed_orders"] == 470

    assert (
        advertising["converted_clicks"]
        <= advertising["eligible_clicks"]
        <= advertising["eligible_impressions"]
    )


def test_peer_benchmark_values(client):

    response = client.get(
        "/api/restaurants/RCHE093/peers",
        params={
            "start_date": "2026-04-06",
            "end_date": "2026-10-04"
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["peer_count"] == 15

    assert result["peer_definition"][
        "excludes_selected_restaurant"
    ] is True

    assert result["comparison"][
        "restaurant_daily_gmv_inr"
    ] == pytest.approx(5313.43956043956)

    assert result["comparison"][
        "peer_daily_gmv_inr"
    ] == pytest.approx(1158.2091575091576)

    assert result["comparison"][
        "daily_gmv_difference_pct"
    ] == pytest.approx(358.7633870782574)
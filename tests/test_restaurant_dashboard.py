import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app

from app.services.restaurants import (
    get_restaurant_profile,
    get_restaurant_overview,
    get_restaurant_trends,
    get_restaurant_peers
)


RESTAURANT_ID = "RCHE093"


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def overview():

    return get_restaurant_overview(
        RESTAURANT_ID
    )


@pytest.fixture(scope="module")
def trends():

    return get_restaurant_trends(
        RESTAURANT_ID
    )


@pytest.fixture(scope="module")
def peers():

    return get_restaurant_peers(
        RESTAURANT_ID
    )


def test_restaurant_profile():

    profile = get_restaurant_profile(
        RESTAURANT_ID
    )

    assert profile["restaurant_id"] == RESTAURANT_ID

    assert profile["city"] == "Chennai"

    assert profile["cuisine"] == "Street Food"


def test_restaurant_name(overview):

    assert overview["restaurant"]["restaurant_name"] == (
        "Che Street Food Kitchen 93"
    )


def test_total_orders(overview):

    assert overview["sales"]["total_orders"] == 2897


def test_delivered_orders(overview):

    assert overview["sales"]["delivered_orders"] == 2739


def test_gmv(overview):

    assert overview["sales"]["gmv_inr"] == 967046


def test_order_reconciliation(overview):

    sales = overview["sales"]

    assert sales["total_orders"] == (
        sales["delivered_orders"]
        + sales["cancelled_orders"]
        + sales["payment_failed_orders"]
    )


def test_average_order_value(overview):

    sales = overview["sales"]

    assert sales["aov_inr"] == pytest.approx(
        sales["gmv_inr"]
        / sales["delivered_orders"]
    )


def test_order_success_rate(overview):

    sales = overview["sales"]

    assert sales["order_success_pct"] == pytest.approx(
        sales["delivered_orders"]
        / sales["total_orders"]
        * 100
    )


def test_outcome_rates_reconcile(overview):

    sales = overview["sales"]

    total = (
        sales["order_success_pct"]
        + sales["cancellation_pct"]
        + sales["payment_failure_pct"]
    )

    assert total == pytest.approx(100)


def test_advertising_spend(overview):

    assert overview["advertising"][
        "eligible_spend_inr"
    ] == pytest.approx(40734.36)


def test_attributed_gmv(overview):

    assert overview["advertising"][
        "attributed_gmv_inr"
    ] == 164113


def test_attributed_orders(overview):

    assert overview["advertising"][
        "attributed_orders"
    ] == 470


def test_converted_clicks(overview):

    assert overview["advertising"][
        "converted_clicks"
    ] == 467


def test_restaurant_roas(overview):

    advertising = overview["advertising"]

    assert advertising["conventional_roas"] == pytest.approx(
        advertising["attributed_gmv_inr"]
        / advertising["eligible_spend_inr"]
    )


def test_restaurant_ctr(overview):

    advertising = overview["advertising"]

    assert advertising["ctr_pct"] == pytest.approx(
        advertising["eligible_clicks"]
        / advertising["eligible_impressions"]
        * 100
    )


def test_click_conversion(overview):

    advertising = overview["advertising"]

    assert advertising["click_conversion_pct"] == pytest.approx(
        advertising["converted_clicks"]
        / advertising["eligible_clicks"]
        * 100
    )


def test_onboarded_days(overview):

    assert overview["activity"]["onboarded_days"] == 182


def test_advertising_days(overview):

    assert overview["activity"]["advertising_days"] == 111


def test_daily_trend_count(trends):

    assert trends["count"] == 182


def test_daily_trend_boundaries(trends):

    assert trends["data"][0]["date"] == "2026-04-06"

    assert trends["data"][-1]["date"] == "2026-10-04"


def test_trend_gmv_reconciliation(
    trends,
    overview
):

    total = sum(
        row["sales"]["gmv_inr"]
        for row in trends["data"]
    )

    assert total == pytest.approx(
        overview["sales"]["gmv_inr"]
    )


def test_trend_spend_reconciliation(
    trends,
    overview
):

    total = sum(
        row["advertising"]["eligible_spend_inr"]
        for row in trends["data"]
    )

    assert total == pytest.approx(
        overview["advertising"]["eligible_spend_inr"]
    )


def test_filtered_trend_count():

    result = get_restaurant_trends(
        RESTAURANT_ID,
        "2026-06-01",
        "2026-06-30"
    )

    assert result["count"] == 30


def test_peer_count(peers):

    assert peers["peer_count"] == 15


def test_peer_definition(peers):

    definition = peers["peer_definition"]

    assert definition["city"] == "Chennai"

    assert definition["cuisine"] == "Street Food"

    assert definition["excludes_selected_restaurant"] is True


def test_peer_average_gmv(peers):

    assert peers["peer_metrics"][
        "average_gmv_inr"
    ] == pytest.approx(210794.06666666668)


def test_peer_median_gmv(peers):

    assert peers["peer_metrics"][
        "median_gmv_inr"
    ] == 165417


def test_peer_advertisers(peers):

    assert peers["peer_metrics"][
        "spending_advertisers"
    ] == 8


def test_peer_roas(peers):

    assert peers["peer_metrics"][
        "pooled_conventional_roas"
    ] == pytest.approx(1.3554628650656257)


def test_restaurant_daily_gmv(
    peers,
    overview
):

    expected = (
        overview["sales"]["gmv_inr"]
        / overview["activity"]["onboarded_days"]
    )

    assert peers["comparison"][
        "restaurant_daily_gmv_inr"
    ] == pytest.approx(expected)


def test_peer_difference(peers):

    comparison = peers["comparison"]

    expected = (
        (
            comparison["restaurant_daily_gmv_inr"]
            - comparison["peer_daily_gmv_inr"]
        )
        / comparison["peer_daily_gmv_inr"]
        * 100
    )

    assert comparison[
        "daily_gmv_difference_pct"
    ] == pytest.approx(expected)


def test_invalid_restaurant():

    with pytest.raises(ValueError):

        get_restaurant_overview("UNKNOWN")


def test_invalid_date_range():

    with pytest.raises(ValueError):

        get_restaurant_overview(
            RESTAURANT_ID,
            "2026-09-01",
            "2026-08-01"
        )


def test_overview_endpoint(client):

    response = client.get(
        "/api/restaurants/RCHE093/overview"
    )

    assert response.status_code == 200

    assert response.json()["sales"][
        "gmv_inr"
    ] == 967046


def test_trends_endpoint(client):

    response = client.get(
        "/api/restaurants/RCHE093/trends"
    )

    assert response.status_code == 200

    assert response.json()["count"] == 182


def test_peers_endpoint(client):

    response = client.get(
        "/api/restaurants/RCHE093/peers"
    )

    assert response.status_code == 200

    assert response.json()["peer_count"] == 15


def test_invalid_restaurant_endpoint(client):

    response = client.get(
        "/api/restaurants/UNKNOWN/overview"
    )

    assert response.status_code == 400


def test_invalid_date_endpoint(client):

    response = client.get(
        "/api/restaurants/RCHE093/overview",
        params={
            "start_date": "2026-09-01",
            "end_date": "2026-08-01"
        }
    )

    assert response.status_code == 400

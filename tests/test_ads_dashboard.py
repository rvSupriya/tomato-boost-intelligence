import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import app

from app.services.ads import (
    safe_ratio,
    get_ads_overview,
    get_ads_breakdown,
    get_incrementality
)

from app.services.filters import get_filter_options


@pytest.fixture(scope="module")
def client():

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="module")
def overall():

    return get_ads_overview()["metrics"]


@pytest.fixture(scope="module")
def filtered():

    return get_ads_overview(
        city="Kolkata",
        cuisine="Chinese"
    )["metrics"]


@pytest.fixture(scope="module")
def city_breakdown():

    return get_ads_breakdown(
        group_by="city"
    )


def test_safe_ratio():

    assert safe_ratio(10, 2) == 5


def test_zero_denominator():

    assert safe_ratio(10, 0) is None


def test_total_gmv(overall):

    assert overall["total_gmv_inr"] == 440228493


def test_total_orders(overall):

    assert overall["total_orders"] == 811935


def test_delivered_orders(overall):

    assert overall["delivered_orders"] == 766975


def test_eligible_spend(overall):

    assert overall["eligible_spend_inr"] == pytest.approx(
        7770833.48
    )


def test_eligible_clicks(overall):

    assert overall["eligible_clicks"] == 804508


def test_eligible_impressions(overall):

    assert overall["eligible_impressions"] == 35075238


def test_converted_clicks(overall):

    assert overall["converted_clicks"] == 41988


def test_attributed_orders(overall):

    assert overall["attributed_orders"] == 42014


def test_attributed_gmv(overall):

    assert overall["attributed_gmv_inr"] == 24197007


def test_ctr(overall):

    expected = (
        overall["eligible_clicks"]
        / overall["eligible_impressions"]
        * 100
    )

    assert overall["ctr_pct"] == pytest.approx(
        expected
    )


def test_click_conversion(overall):

    expected = (
        overall["converted_clicks"]
        / overall["eligible_clicks"]
        * 100
    )

    assert overall["click_conversion_pct"] == pytest.approx(
        expected
    )


def test_conventional_roas(overall):

    expected = (
        overall["attributed_gmv_inr"]
        / overall["eligible_spend_inr"]
    )

    assert overall["conventional_roas"] == pytest.approx(
        expected
    )


def test_average_cpc(overall):

    expected = (
        overall["eligible_spend_inr"]
        / overall["eligible_clicks"]
    )

    assert overall["average_cpc_inr"] == pytest.approx(
        expected
    )


def test_combined_filter_gmv(filtered):

    assert filtered["total_gmv_inr"] == 6988295


def test_combined_filter_spend(filtered):

    assert filtered["eligible_spend_inr"] == pytest.approx(
        57103.97
    )


def test_combined_filter_attributed_orders(filtered):

    assert filtered["attributed_orders"] == 250


def test_combined_filter_advertisers(filtered):

    assert filtered["spending_advertisers"] == 4


def test_city_breakdown_count(city_breakdown):

    assert city_breakdown["count"] == 9


def test_city_spend_reconciliation(
    city_breakdown,
    overall
):

    total = sum(
        row["eligible_spend_inr"]
        for row in city_breakdown["data"]
    )

    assert total == pytest.approx(
        overall["eligible_spend_inr"]
    )


def test_city_attribution_reconciliation(
    city_breakdown,
    overall
):

    total = sum(
        row["attributed_gmv_inr"]
        for row in city_breakdown["data"]
    )

    assert total == pytest.approx(
        overall["attributed_gmv_inr"]
    )


def test_invalid_breakdown():

    with pytest.raises(ValueError):

        get_ads_breakdown(
            group_by="invalid"
        )


def test_invalid_city():

    with pytest.raises(ValueError):

        get_ads_overview(city="London")


def test_objective_does_not_filter_total_gmv(overall):

    objective = get_filter_options()["objectives"][0]

    result = get_ads_overview(
        objective=objective
    )["metrics"]

    assert result["total_gmv_inr"] == (
        overall["total_gmv_inr"]
    )

    assert result["eligible_spend_inr"] <= (
        overall["eligible_spend_inr"]
    )


def test_incrementality_fixed_scope():

    result = get_incrementality()

    assert result["filterable"] is False

    assert result["results"]["period_start"] == (
        "2026-06-01"
    )

    assert result["results"]["period_end"] == (
        "2026-07-26"
    )


def test_incrementality_roas():

    result = get_incrementality()["results"]

    assert result["advertising"][
        "incremental_roas"
    ] == pytest.approx(
        0.576154593,
        abs=0.000001
    )


def test_overview_endpoint(client):

    response = client.get(
        "/api/ads/overview"
    )

    assert response.status_code == 200

    assert "metrics" in response.json()


def test_filtered_overview_endpoint(client):

    response = client.get(
        "/api/ads/overview",
        params={
            "city": "Kolkata",
            "cuisine": "Chinese"
        }
    )

    assert response.status_code == 200

    assert response.json()["metrics"][
        "attributed_orders"
    ] == 250


def test_breakdown_endpoint(client):

    response = client.get(
        "/api/ads/breakdown",
        params={"group_by": "city"}
    )

    assert response.status_code == 200

    assert response.json()["count"] == 9


def test_incrementality_endpoint(client):

    response = client.get(
        "/api/ads/incrementality"
    )

    assert response.status_code == 200

    assert response.json()["filterable"] is False


def test_invalid_filter_endpoint(client):

    response = client.get(
        "/api/ads/overview",
        params={"city": "London"}
    )

    assert response.status_code == 400


def test_invalid_date_endpoint(client):

    response = client.get(
        "/api/ads/overview",
        params={
            "start_date": "2026-09-01",
            "end_date": "2026-08-01"
        }
    )

    assert response.status_code == 400

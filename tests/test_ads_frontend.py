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
def ads_page(client):

    return client.get("/ads")


def test_ads_page_available(ads_page):

    assert ads_page.status_code == 200

    assert "text/html" in ads_page.headers[
        "content-type"
    ]


def test_ads_page_title(ads_page):

    assert "Advertising Intelligence" in ads_page.text


@pytest.mark.parametrize(
    "element_id",
    [
        "start-date",
        "end-date",
        "city",
        "cuisine",
        "objective",
        "apply-filters",
        "reset-filters"
    ]
)
def test_filter_controls(ads_page, element_id):

    assert f'id="{element_id}"' in ads_page.text


def test_kpi_container(ads_page):

    assert 'id="ads-kpis"' in ads_page.text


@pytest.mark.parametrize(
    "chart_id",
    [
        "daily-value-chart",
        "daily-roas-chart",
        "city-roas-chart",
        "cuisine-chart",
        "incrementality-chart"
    ]
)
def test_chart_containers(ads_page, chart_id):

    assert f'id="{chart_id}"' in ads_page.text


def test_city_table(ads_page):

    assert 'id="city-table"' in ads_page.text


def test_causal_kpi_container(ads_page):

    assert 'id="causal-kpis"' in ads_page.text


def test_causal_evidence_container(ads_page):

    assert 'id="causal-evidence"' in ads_page.text


def test_causal_scope_disclosure(ads_page):

    assert (
        "not affected by dashboard filters"
        in ads_page.text
    )


def test_objective_scope_disclosure(ads_page):

    assert (
        "Campaign objective filters advertising metrics only"
        in ads_page.text
    )


def test_causal_interpretation(ads_page):

    assert (
        "not proof of wasted advertising spend"
        in ads_page.text
    )


def test_plotly_included(ads_page):

    assert "plotly-2.35.2.min.js" in ads_page.text


def test_ads_javascript(client):

    response = client.get("/static/js/ads.js")

    assert response.status_code == 200

    assert "loadAdsDashboard" in response.text

    assert "loadIncrementality" in response.text


def test_filtered_overview(client):

    response = client.get(
        "/api/ads/overview",
        params={
            "start_date": "2026-04-06",
            "end_date": "2026-10-04",
            "city": "Kolkata",
            "cuisine": "Chinese"
        }
    )

    assert response.status_code == 200

    metrics = response.json()["metrics"]

    assert metrics["eligible_spend_inr"] == (
        pytest.approx(57103.97)
    )

    assert metrics["attributed_orders"] == 250

    assert metrics["total_gmv_inr"] == 6988295


def test_incrementality_preserved(client):

    response = client.get(
        "/api/ads/incrementality"
    )

    assert response.status_code == 200

    results = response.json()["results"]

    assert results["advertising"][
        "incremental_roas"
    ] == pytest.approx(0.576154593)

    assert results["period_start"] == "2026-06-01"

    assert results["period_end"] == "2026-07-26"

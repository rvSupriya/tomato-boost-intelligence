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
def rca_page(client):

    return client.get("/incidents")


@pytest.fixture(scope="module")
def rca_data(client):

    response = client.get("/api/rca/incident")

    assert response.status_code == 200

    return response.json()


def test_rca_page_available(rca_page):

    assert rca_page.status_code == 200

    assert "text/html" in rca_page.headers["content-type"]


def test_rca_page_title(rca_page):

    assert "Anomaly & Root Cause Intelligence" in rca_page.text


@pytest.mark.parametrize(
    "element_id",
    [
        "rca-status",
        "rca-kpis",
        "rca-filter-city",
        "rca-filter-week",
        "rca-filter-severity",
        "rca-filter-metric",
        "rca-alert-table",
        "rca-investigate-city",
        "rca-investigate-week",
        "rca-segment-table",
        "rca-decomposition-table",
        "rca-validated-case",
        "rca-segment-kpis",
        "rca-impact-kpis",
        "rca-segment-name",
        "rca-evidence",
        "rca-controls-table",
        "rca-limitations"
    ]
)
def test_rca_containers(rca_page, element_id):

    assert f'id="{element_id}"' in rca_page.text


@pytest.mark.parametrize(
    "chart_id",
    [
        "rca-gmv-chart",
        "rca-failure-chart",
        "rca-waterfall-chart",
        "rca-impact-chart"
    ]
)
def test_rca_chart_containers(rca_page, chart_id):

    assert f'id="{chart_id}"' in rca_page.text


def test_rca_javascript(client):

    response = client.get("/static/js/rca.js")

    assert response.status_code == 200

    assert "loadRcaDashboard" in response.text


def test_plotly_included(rca_page):

    assert "plotly-2.35.2.min.js" in rca_page.text


def test_causal_disclosure(rca_page):

    assert "underlying technical defect is not verified" in (
        " ".join(rca_page.text.split())
    )


def test_rca_response_structure(rca_data):

    expected_keys = {
        "incident",
        "daily_metrics",
        "city_comparison",
        "metric_comparison",
        "decomposition",
        "daily_segment",
        "payment_controls",
        "impact_scenarios"
    }

    assert set(rca_data.keys()) == expected_keys


def test_incident_identity(rca_data):

    incident = rca_data["incident"]

    assert incident["city"] == "Kolkata"

    assert incident["baseline_week"] == 20

    assert incident["anomaly_week"] == 21


def test_gmv_decline(rca_data):

    assert rca_data["incident"][
        "observed_gmv_decline_inr"
    ] == pytest.approx(396176)


def test_segment_attempts(rca_data):

    assert rca_data["incident"][
        "segment_attempts"
    ] == 940


def test_segment_failures(rca_data):

    assert rca_data["incident"][
        "segment_payment_failures"
    ] == 606


def test_observed_failure_rate(rca_data):

    assert rca_data["incident"][
        "observed_failure_rate_pct"
    ] == pytest.approx(64.4680851)


def test_benchmark_failure_rate(rca_data):

    assert rca_data["incident"][
        "benchmark_failure_rate_pct"
    ] == pytest.approx(1.4305177)


def test_excess_failures(rca_data):

    incident = rca_data["incident"]

    assert incident[
        "benchmark_excess_failures"
    ] == pytest.approx(592.5531335)


def test_decomposition_reconciliation(rca_data):

    total = sum(
        float(row["contribution_inr"])
        for row in rca_data["decomposition"]
    )

    assert total == pytest.approx(-396176)


def test_financial_impact(rca_data):

    scenario = rca_data["incident"][
        "full_recovery_benchmark_scenario"
    ]

    assert scenario[
        "estimated_recovered_gmv_inr"
    ] == pytest.approx(335795.4662)

    assert scenario[
        "share_of_observed_decline_pct"
    ] == pytest.approx(84.7592)


def test_technical_cause_not_verified(rca_data):

    assert rca_data["incident"][
        "technical_cause_verified"
    ] is False


def test_evidence_status(rca_data):

    assert rca_data["incident"][
        "evidence_status"
    ] == "strong_observational_evidence"


def test_recovery_scenarios(rca_data):

    assert len(rca_data["impact_scenarios"]) == 9


def test_daily_metrics_available(rca_data):

    assert len(rca_data["daily_metrics"]) == 42


def test_limitations_available(rca_data):

    assert len(rca_data["incident"]["limitations"]) > 0


# These tests use the actual project database on the participant's laptop.
def test_monitor_covers_all_city_weeks(client):
    response = client.get("/api/rca/monitor")
    assert response.status_code == 200
    data = response.json()
    assert data["summary"]["cities"] == 9
    assert data["summary"]["city_weeks"] == 234
    assert len(data["coverage"]) == 234
    assert data["summary"]["comparable_city_weeks"] == 225


def test_monitor_discovers_kolkata_without_special_detection(client):
    response = client.get("/api/rca/monitor")
    assert response.status_code == 200
    incident = next(row for row in response.json()["incidents"]
                    if row["city"] == "Kolkata" and row["dataset_week"] == 21)
    assert incident["status"] == "high"
    assert incident["gmv_change_inr"] == pytest.approx(-396176)
    assert any(signal["key"] == "payment_failure_pct" for signal in incident["signals"])


def test_dynamic_kolkata_reconciles_to_validated_case(client):
    result = client.get("/api/rca/investigate", params={
        "city": "Kolkata", "week_start": "2026-08-24"
    })
    assert result.status_code == 200
    data = result.json()
    assert data["validated_case"] is True
    assert data["baseline"]["gmv_inr"] == pytest.approx(1895020)
    assert data["current"]["gmv_inr"] == pytest.approx(1498844)
    assert data["decomposition"]["net_change_inr"] == pytest.approx(-396176)
    assert sum(row["contribution_inr"] for row in data["decomposition"]["factors"]) == pytest.approx(-396176)
    assert sum(row["payment_failures"] for row in data["segments"]) == 648


def test_generic_other_city_investigation(client):
    result = client.get("/api/rca/investigate", params={
        "city": "Pune", "week_start": "2026-08-24"
    })
    assert result.status_code == 200
    data = result.json()
    assert data["current"]["city"] == "Pune"
    assert data["validated_case"] is False
    assert data["baseline"]["week_start_date"] == "2026-08-17"
    assert len(data["daily"]) == 14


def test_monitor_unknown_city_returns_404(client):
    result = client.get("/api/rca/investigate", params={
        "city": "Missing", "week_start": "2026-08-24"
    })
    assert result.status_code == 404

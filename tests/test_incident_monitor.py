"""Synthetic regression tests: no private data or generated outputs needed.

Use DuckDB when installed (the project runtime); SQLite only provides a
portable test fallback for the standard SQL used by this module.
"""

import json
import sqlite3
import unittest
from contextlib import contextmanager
from datetime import date, timedelta
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.services import incident_monitor as monitor
from app.routers import rca

try:
    import duckdb
except ImportError:
    duckdb = None


def create_test_db():
    if duckdb is not None:
        con = duckdb.connect(":memory:")
        con.execute("CREATE SCHEMA analytics")
    else:
        con = sqlite3.connect(":memory:", check_same_thread=False)
        con.execute("ATTACH DATABASE ':memory:' AS analytics")
    con.execute("""
        CREATE TABLE analytics.mart_city_daily (
            city VARCHAR, dataset_week INTEGER, week_start_date DATE, date_key DATE,
            sessions INTEGER, total_orders INTEGER, delivered_orders INTEGER,
            cancelled_orders INTEGER, payment_failed_orders INTEGER, gmv_inr DOUBLE,
            eligible_spend_inr DOUBLE, attributed_gmv_inr DOUBLE,
            eligible_clicks INTEGER, eligible_impressions INTEGER, converted_clicks INTEGER,
            rain_mm DOUBLE, is_festival BOOLEAN, is_post_launch BOOLEAN
        )
    """)
    con.execute("""
        CREATE TABLE analytics.mart_city_platform_daily (
            city VARCHAR, date_key DATE, platform VARCHAR, app_version VARCHAR,
            total_orders INTEGER, delivered_orders INTEGER, payment_failed_orders INTEGER,
            cancelled_orders INTEGER, gmv_inr DOUBLE
        )
    """)
    return con


def split(total, day):
    # Exactly reconcile integer totals across seven days.
    return total // 7 + int(day < total % 7)


def insert_week(con, city, week, start, gmv=1400000, sessions=19600, attempts=3500,
                delivered=3300, failures=60, spend=70000, attributed=210000,
                days=7, launched=True, version="7.3.4"):
    start_date = date.fromisoformat(start)
    cancellations = attempts - delivered - failures
    for i in range(days):
        day = (start_date + timedelta(days=i)).isoformat()
        session = split(sessions, i)
        completed = split(delivered, i)
        failure = split(failures, i)
        cancelled = split(cancellations, i)
        total = completed + failure + cancelled
        value = split(gmv, i)
        con.execute(
            "INSERT INTO analytics.mart_city_daily VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [city, week, start, day, session, total, completed, cancelled, failure,
             value, split(spend, i), split(attributed, i), 100, 5000, 10, 3.0, False, launched]
        )
        con.execute("INSERT INTO analytics.mart_city_platform_daily VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [city, day, "android", version, total, completed, failure, cancelled, value])


def populate_fixture(con):
    # Reproduce only known weekly aggregate totals, not individual real orders.
    insert_week(con, "Kolkata", 20, "2026-08-17", gmv=1895020, sessions=19664,
                attempts=3523, delivered=3344, failures=53)
    insert_week(con, "Kolkata", 21, "2026-08-24", gmv=1498844, sessions=19382,
                attempts=3485, delivered=2704, failures=648, version="7.4.0")
    insert_week(con, "Pune", 20, "2026-08-17")
    insert_week(con, "Pune", 21, "2026-08-24")
    # A future incident outside the competition dataset.
    insert_week(con, "Pune", 27, "2026-10-05")
    insert_week(con, "Pune", 28, "2026-10-12", gmv=700000, delivered=2200, failures=1100)
    insert_week(con, "Pune", 29, "2026-10-19", days=3)


class IncidentMonitorTests(unittest.TestCase):
    def setUp(self):
        self.con = create_test_db()
        populate_fixture(self.con)

        @contextmanager
        def test_connection():
            yield self.con

        self.mock_connection = patch.object(monitor, "monitor_connection", test_connection)
        self.mock_connection.start()
        self.addCleanup(self.mock_connection.stop)
        self.addCleanup(self.con.close)
        self.app = FastAPI()
        self.app.include_router(rca.router)
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def by_key(self, city, start):
        return next(row for row in monitor.get_monitor()["coverage"]
                    if row["city"] == city and row["week_start_date"] == start)

    def test_detects_known_and_future_incidents(self):
        result = monitor.get_monitor()
        self.assertEqual(result["summary"]["city_weeks"], 7)
        self.assertEqual(result["summary"]["high"], 2)
        incidents = {(row["city"], row["dataset_week"]): row for row in result["incidents"]}
        self.assertIn(("Pune", 28), incidents)
        self.assertIn(("Kolkata", 21), incidents)
        self.assertFalse(incidents[("Pune", 28)]["validated_case"])
        self.assertAlmostEqual(incidents[("Kolkata", 21)]["gmv_change_inr"], -396176)

    def test_future_date_not_hardcoded(self):
        self.assertEqual(self.by_key("Pune", "2026-10-12")["status"], "high")

    def test_normal_week_not_flagged(self):
        self.assertEqual(self.by_key("Pune", "2026-08-24")["status"], "clear")

    def test_first_missing_and_partial_weeks_excluded(self):
        for city, start in [("Kolkata", "2026-08-17"), ("Pune", "2026-10-05"), ("Pune", "2026-10-19")]:
            self.assertEqual(self.by_key(city, start)["status"], "not_comparable")

    def test_gmv_decomposition_and_weighted_rates(self):
        detail = monitor.get_detail("Kolkata", date(2026, 8, 24))
        self.assertAlmostEqual(detail["current"]["payment_failure_pct"], 648 / 3485 * 100)
        self.assertAlmostEqual(detail["baseline"]["session_conversion_pct"], 3344 / 19664 * 100)
        self.assertEqual(detail["decomposition"]["net_change_inr"], -396176)
        actual = sum(row["contribution_inr"] for row in detail["decomposition"]["factors"])
        self.assertAlmostEqual(actual, -396176, places=2)
        self.assertEqual(len(detail["daily"]), 14)

    def test_new_segment_no_fabricated_baseline(self):
        detail = monitor.get_detail("Kolkata", date(2026, 8, 24))
        new = next(row for row in detail["segments"] if row["app_version"] == "7.4.0")
        self.assertEqual(new["payment_failures"], 648)
        self.assertEqual(new["comparison_status"], "no_baseline")
        self.assertIsNone(new["baseline_failure_pct"])
        self.assertIsNone(new["change_pp"])

    def test_historical_reference_has_no_future_leakage(self):
        detail = monitor.get_detail("Pune", date(2026, 10, 12))
        self.assertEqual(detail["historical_reference"]["weeks"], 1)
        self.assertEqual(detail["historical_reference"]["gmv_inr"], 1400000)

    def test_missing_baseline_has_no_decomposition(self):
        detail = monitor.get_detail("Pune", date(2026, 10, 5))
        self.assertIsNone(detail["baseline"])
        self.assertIsNone(detail["decomposition"])

    def test_partial_week_has_no_decomposition(self):
        detail = monitor.get_detail("Pune", date(2026, 10, 19))
        self.assertIsNone(detail["baseline"])
        self.assertIsNone(detail["decomposition"])
        self.assertEqual(len(detail["daily"]), 3)

    def test_zero_denominators_and_launch_guard(self):
        old = monitor.add_rates({"gmv_inr": 1400000, "sessions": 20000, "total_orders": 3500,
                                 "delivered_orders": 3300, "eligible_spend_inr": 70000,
                                 "attributed_gmv_inr": 210000, "complete": True, "launched_days": 7})
        new = monitor.add_rates({"complete": True, "launched_days": 0})
        result = monitor.assess_week(old, new)
        self.assertEqual(result["status"], "high")  # Total traffic/GMV collapse is still detected.
        by_name = {row["key"]: row for row in result["checks"]}
        self.assertEqual(by_name["payment_failure_pct"]["severity"], "not_evaluated")
        self.assertEqual(by_name["conventional_roas"]["severity"], "not_evaluated")
        self.assertIsNone(monitor.shapley_change(old, new))

    def test_low_volume_payment_rate_not_flagged(self):
        old = monitor.add_rates({"total_orders": 10, "payment_failed_orders": 0, "complete": True})
        new = monitor.add_rates({"total_orders": 10, "payment_failed_orders": 8, "complete": True})
        check = next(row for row in monitor.assess_week(old, new)["checks"] if row["key"] == "payment_failure_pct")
        self.assertEqual(check["severity"], "not_evaluated")

    def test_watch_threshold_and_severity_priority(self):
        old = monitor.add_rates({"gmv_inr": 100000, "total_orders": 500,
                                 "delivered_orders": 470, "sessions": 3000,
                                 "payment_failed_orders": 10, "complete": True})
        new = dict(old, gmv_inr=90000)
        result = monitor.assess_week(old, new)
        self.assertEqual(result["status"], "watch")
        self.assertEqual(result["signals"][0]["key"], "gmv_inr")
        new["gmv_inr"] = 80000
        self.assertEqual(monitor.assess_week(old, new)["status"], "high")

    def test_roas_threshold_requires_full_launch_weeks(self):
        old = monitor.add_rates({"eligible_spend_inr": 10000, "attributed_gmv_inr": 30000,
                                 "complete": True, "launched_days": 7})
        new = monitor.add_rates({"eligible_spend_inr": 10000, "attributed_gmv_inr": 15000,
                                 "complete": True, "launched_days": 6})
        result = monitor.assess_week(old, new)
        check = next(row for row in result["checks"] if row["key"] == "conventional_roas")
        self.assertEqual(check["severity"], "not_evaluated")
        new["launched_days"] = 7
        result = monitor.assess_week(old, new)
        self.assertEqual(result["status"], "high")

    def test_api_unavailable_does_not_disclose_internal_error(self):
        with patch.object(rca, "get_monitor", side_effect=RuntimeError("private path")):
            response = self.client.get("/api/rca/monitor")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("private path", response.text)

    def test_api_serializable_and_future_date(self):
        response = self.client.get("/api/rca/monitor")
        self.assertEqual(response.status_code, 200)
        json.dumps(response.json(), allow_nan=False)
        response = self.client.get("/api/rca/investigate", params={"city": "Pune", "week_start": "2026-10-12"})
        self.assertEqual(response.status_code, 200)
        detail = response.json()
        json.dumps(detail, allow_nan=False)
        self.assertFalse(detail["validated_case"])
        self.assertEqual(detail["assessment"]["status"], "high")

    def test_api_unknown_city_is_404(self):
        response = self.client.get("/api/rca/investigate", params={"city": "Pune' OR 1=1 --", "week_start": "2026-10-12"})
        self.assertEqual(response.status_code, 404)

    def test_api_validates_date(self):
        response = self.client.get("/api/rca/investigate", params={"city": "Pune", "week_start": "bad"})
        self.assertEqual(response.status_code, 422)

    def test_archive_route_remains_separate(self):
        with patch.object(rca, "get_rca_results", return_value={"incident": {"city": "Kolkata"}}):
            response = self.client.get("/api/rca/incident")
            self.assertEqual(response.json(), {"incident": {"city": "Kolkata"}})


if __name__ == "__main__":
    unittest.main()

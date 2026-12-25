"""Read-only incident monitoring over existing public analytical marts.

Alerts are deterministic triage signals, not causal claims. Each complete
city-week is compared only with its immediately preceding complete week.
"""

from datetime import date, timedelta
from itertools import permutations
from math import factorial, prod
from statistics import median
from collections import defaultdict
from contextlib import contextmanager


# Policy thresholds, not fitted statistical significance levels.
# For "relative", change is percent; for "pp", percentage points.
RULES = (
    {"key": "gmv_inr", "label": "GMV", "unit": "relative", "direction": "down",
     "watch": 10, "high": 20, "minimum": "baseline_gmv"},
    {"key": "sessions", "label": "Traffic", "unit": "relative", "direction": "down",
     "watch": 15, "high": 25, "minimum": "baseline_sessions"},
    {"key": "delivered_orders", "label": "Delivered orders", "unit": "relative",
     "direction": "down", "watch": 10, "high": 20, "minimum": "baseline_orders"},
    {"key": "session_conversion_pct", "label": "Session conversion", "unit": "pp",
     "direction": "down", "watch": 2, "high": 4, "minimum": "sessions"},
    {"key": "payment_failure_pct", "label": "Payment failure rate", "unit": "pp",
     "direction": "up", "watch": 3, "high": 8, "minimum": "orders"},
    {"key": "cancellation_pct", "label": "Cancellation rate", "unit": "pp",
     "direction": "up", "watch": 2, "high": 5, "minimum": "orders"},
    {"key": "conventional_roas", "label": "Conventional ROAS", "unit": "relative",
     "direction": "down", "watch": 20, "high": 40, "minimum": "spend"},
)

# This identity is used ONLY to link the existing archived investigation.
# It is not used by the alert detector or GMV decomposition.
ARCHIVED_CASE = ("Kolkata", "2026-08-24")

COUNT_FIELDS = (
    "sessions", "total_orders", "delivered_orders", "cancelled_orders",
    "payment_failed_orders", "eligible_clicks", "eligible_impressions",
    "converted_clicks",
)
MONEY_FIELDS = ("gmv_inr", "eligible_spend_inr", "attributed_gmv_inr")
SUM_FIELDS = COUNT_FIELDS + MONEY_FIELDS


@contextmanager
def monitor_connection():
    # Keep calculations independently testable without opening the real DB.
    from app.services.database import database_connection
    with database_connection() as con:
        yield con


def rows_from_query(con, sql, parameters=()):
    cursor = con.execute(sql, list(parameters))
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else str(value)[:10]


def ratio(numerator, denominator, multiplier=1):
    return multiplier * numerator / denominator if denominator > 0 else None


def relative_change(before, after):
    return (after - before) / before * 100 if before is not None and after is not None and before > 0 else None


def add_rates(row):
    result = dict(row)
    for field in COUNT_FIELDS:
        result[field] = int(result.get(field) or 0)
    for field in MONEY_FIELDS:
        result[field] = float(result.get(field) or 0)
    result.update({
        "session_conversion_pct": ratio(result["delivered_orders"], result["sessions"], 100),
        "payment_failure_pct": ratio(result["payment_failed_orders"], result["total_orders"], 100),
        "cancellation_pct": ratio(result["cancelled_orders"], result["total_orders"], 100),
        "order_attempt_pct": ratio(result["total_orders"], result["sessions"], 100),
        "order_success_pct": ratio(result["delivered_orders"], result["total_orders"], 100),
        "aov_inr": ratio(result["gmv_inr"], result["delivered_orders"]),
        "ctr_pct": ratio(result["eligible_clicks"], result["eligible_impressions"], 100),
        "click_conversion_pct": ratio(result["converted_clicks"], result["eligible_clicks"], 100),
        "conventional_roas": ratio(result["attributed_gmv_inr"], result["eligible_spend_inr"]),
    })
    return result


def load_weekly(con):
    # Column names are trusted constants, never supplied by API callers.
    sums = ", ".join("SUM(" + name + ") AS " + name for name in SUM_FIELDS)
    rows = rows_from_query(con, """
        SELECT city, dataset_week, week_start_date,
               COUNT(DISTINCT date_key) AS days,
               MIN(date_key) AS first_date, MAX(date_key) AS last_date,
               """ + sums + """,
               AVG(rain_mm) AS avg_rain_mm,
               SUM(CASE WHEN is_festival THEN 1 ELSE 0 END) AS festival_days,
               SUM(CASE WHEN is_post_launch THEN 1 ELSE 0 END) AS launched_days
        FROM analytics.mart_city_daily
        GROUP BY city, dataset_week, week_start_date
        ORDER BY city, week_start_date
    """)
    result = []
    for row in rows:
        week = date.fromisoformat(iso(row["week_start_date"]))
        record = add_rates(row)
        record["week_start_date"] = week.isoformat()
        record["week_end_date"] = (week + timedelta(days=6)).isoformat()
        record["first_date"] = iso(row["first_date"])
        record["last_date"] = iso(row["last_date"])
        record["dataset_week"] = int(row["dataset_week"])
        record["days"] = int(row["days"])
        record["complete"] = (
            record["days"] == 7
            and record["first_date"] == record["week_start_date"]
            and record["last_date"] == record["week_end_date"]
        )
        record["avg_rain_mm"] = (
            float(row["avg_rain_mm"]) if row["avg_rain_mm"] is not None else None
        )
        record["festival_days"] = int(row["festival_days"] or 0)
        record["launched_days"] = int(row["launched_days"] or 0)
        result.append(record)
    return result


def week_key(row):
    return row["city"], row["week_start_date"]


def previous_key(row):
    before = date.fromisoformat(row["week_start_date"]) - timedelta(days=7)
    return row["city"], before.isoformat()


def adequate_volume(rule, before, after):
    kind = rule["minimum"]
    if kind == "baseline_gmv":
        return before["gmv_inr"] > 0 and before["total_orders"] >= 100
    if kind == "baseline_sessions":
        return before["sessions"] >= 100
    if kind == "baseline_orders":
        return before["delivered_orders"] >= 100
    if kind == "sessions":
        return min(before["sessions"], after["sessions"]) >= 100
    if kind == "orders":
        return min(before["total_orders"], after["total_orders"]) >= 100
    if kind == "spend":
        # Avoid alerting on a launch week or tiny/zero spend denominators.
        return (
            min(before["eligible_spend_inr"], after["eligible_spend_inr"]) >= 1000
            and min(before["launched_days"], after["launched_days"]) == 7
        )
    raise ValueError("Unknown volume rule")


def assess_week(before, after):
    if not after["complete"] or before is None or not before["complete"]:
        return {"status": "not_comparable", "signals": [], "checks": []}

    signals, checks = [], []
    for rule in RULES:
        key = rule["key"]
        baseline, current = before[key], after[key]
        change = (
            relative_change(baseline, current)
            if rule["unit"] == "relative"
            else current - baseline if baseline is not None and current is not None else None
        )
        eligible = change is not None and adequate_volume(rule, before, after)
        severity = "not_evaluated"
        if eligible:
            magnitude = -change if rule["direction"] == "down" else change
            # Tiny tolerance avoids floating-point boundary errors.
            severity = (
                "high" if magnitude + 1e-9 >= rule["high"] else
                "watch" if magnitude + 1e-9 >= rule["watch"] else "clear"
            )
        check = {
            "key": key, "label": rule["label"], "unit": rule["unit"],
            "baseline": baseline, "current": current, "change": change,
            "severity": severity,
        }
        checks.append(check)
        if severity in ("watch", "high"):
            signals.append(check)
    status = (
        "high" if any(s["severity"] == "high" for s in signals)
        else "watch" if signals
        else "clear" if any(c["severity"] == "clear" for c in checks)
        else "not_comparable"
    )
    return {"status": status, "signals": signals, "checks": checks}


def median_reference(row, lookup):
    """Context only: up to four preceding consecutive complete weeks."""
    prior = []
    start = date.fromisoformat(row["week_start_date"])
    for distance in range(1, 5):
        key = row["city"], (start - timedelta(days=7 * distance)).isoformat()
        previous = lookup.get(key)
        if previous is None or not previous["complete"]:
            break
        prior.append(previous)
    return {
        "weeks": len(prior),
        "gmv_inr": median([p["gmv_inr"] for p in prior]) if prior else None
    }


def build_monitor(weekly):
    lookup = {week_key(row): row for row in weekly}
    coverage, incidents = [], []
    for row in weekly:
        before = lookup.get(previous_key(row))
        assessment = assess_week(before, row)
        record = {
            "city": row["city"], "dataset_week": row["dataset_week"],
            "week_start_date": row["week_start_date"], "week_end_date": row["week_end_date"],
            "days": row["days"], "status": assessment["status"],
            "validated_case": week_key(row) == ARCHIVED_CASE,
        }
        coverage.append(record)
        if assessment["signals"]:
            record = dict(record)
            record.update({
                "signals": assessment["signals"],
                "gmv_change_inr": row["gmv_inr"] - before["gmv_inr"],
                "gmv_change_pct": relative_change(before["gmv_inr"], row["gmv_inr"]),
            })
            incidents.append(record)
    incidents.sort(key=lambda r: (
        0 if r["status"] == "high" else 1,
        # Rank equally severe alerts by absolute GMV decline, then by date.
        r["gmv_change_inr"], -len(r["signals"]), r["week_start_date"], r["city"]
    ))
    return {
        "coverage": coverage, "incidents": incidents, "rules": list(RULES),
        "summary": {
            "cities": len({r["city"] for r in weekly}),
            "city_weeks": len(weekly),
            "comparable_city_weeks": sum(r["status"] != "not_comparable" for r in coverage),
            "high": sum(r["status"] == "high" for r in incidents),
            "watch": sum(r["status"] == "watch" for r in incidents),
            "available_from": min((r["first_date"] for r in weekly), default=None),
            "available_through": max((r["last_date"] for r in weekly), default=None),
        },
    }


def get_monitor():
    with monitor_connection() as con:
        return build_monitor(load_weekly(con))


def shapley_change(before, after):
    """Four-factor accounting identity, with no causal interpretation."""
    if before is None or not before["complete"] or not after["complete"]:
        return None
    if any(row[key] <= 0 for row in (before, after)
           for key in ("sessions", "total_orders", "delivered_orders")):
        # AOV or an intermediate ratio is undefined.
        return None

    def factors(row):
        return {
            "traffic": row["sessions"],
            "order_attempt_rate": row["total_orders"] / row["sessions"],
            "order_success_rate": row["delivered_orders"] / row["total_orders"],
            "aov": row["gmv_inr"] / row["delivered_orders"],
        }

    old, new = factors(before), factors(after)
    contributions = dict.fromkeys(old, 0.0)
    for ordering in permutations(old):
        running = dict(old)
        for key in ordering:
            prior = prod(running.values())
            running[key] = new[key]
            contributions[key] += (prod(running.values()) - prior) / factorial(len(old))
    total = after["gmv_inr"] - before["gmv_inr"]
    if abs(sum(contributions.values()) - total) > 0.01:
        raise ArithmeticError("GMV decomposition does not reconcile")
    return {
        "net_change_inr": total,
        "factors": [{"factor": key, "contribution_inr": value,
                     "baseline_value": old[key], "current_value": new[key]}
                    for key, value in contributions.items()],
    }


def load_daily(con, current, before):
    start = current["week_start_date"]
    end = current["week_end_date"]
    if before is not None and before["complete"]:
        start = before["week_start_date"]
    rows = rows_from_query(con, """
        SELECT date_key, sessions, total_orders, delivered_orders,
               cancelled_orders, payment_failed_orders, gmv_inr,
               eligible_spend_inr, attributed_gmv_inr, eligible_clicks,
               eligible_impressions, converted_clicks, rain_mm, is_festival
        FROM analytics.mart_city_daily
        WHERE city = ? AND date_key >= ? AND date_key <= ?
        ORDER BY date_key
    """, (current["city"], date.fromisoformat(start), date.fromisoformat(end)))
    result = []
    for row in rows:
        item = add_rates(row)
        item["date_key"] = iso(row["date_key"])
        item["rain_mm"] = float(row["rain_mm"]) if row["rain_mm"] is not None else None
        item["is_festival"] = bool(row["is_festival"])
        result.append(item)
    return result


def load_segments(con, current, before):
    start = current["week_start_date"]
    end = current["week_end_date"]
    baseline_start = before["week_start_date"] if before is not None and before["complete"] else start
    rows = rows_from_query(con, """
        SELECT platform, app_version,
               CASE WHEN date_key >= ? THEN 'current' ELSE 'baseline' END AS period,
               SUM(total_orders) AS attempts, SUM(delivered_orders) AS delivered,
               SUM(payment_failed_orders) AS failures, SUM(cancelled_orders) AS cancellations,
               SUM(gmv_inr) AS gmv
        FROM analytics.mart_city_platform_daily
        WHERE city = ? AND date_key >= ? AND date_key <= ?
        GROUP BY platform, app_version, period
    """, (date.fromisoformat(start), current["city"],
          date.fromisoformat(baseline_start), date.fromisoformat(end)))
    grouped = defaultdict(dict)
    for row in rows:
        grouped[(row["platform"] or "Unknown", row["app_version"] or "Unknown")][row["period"]] = row
    result = []
    for (platform, version), periods in grouped.items():
        now, old = periods.get("current"), periods.get("baseline")
        attempts = int(now["attempts"] or 0) if now else 0
        failures = int(now["failures"] or 0) if now else 0
        cancellations = int(now["cancellations"] or 0) if now else 0
        delivered = int(now["delivered"] or 0) if now else 0
        gmv = float(now["gmv"] or 0) if now else 0
        past_attempts = int(old["attempts"] or 0) if old else 0
        past_failures = int(old["failures"] or 0) if old else 0
        rate, previous_rate = ratio(failures, attempts, 100), ratio(past_failures, past_attempts, 100)
        delta = rate - previous_rate if rate is not None and previous_rate is not None else None
        result.append({
            "platform": platform, "app_version": version,
            "attempts": attempts, "delivered": delivered, "payment_failures": failures,
            "cancellations": cancellations, "gmv_inr": gmv,
            "baseline_attempts": past_attempts, "baseline_failure_pct": previous_rate,
            "failure_pct": rate, "change_pp": delta,
            "failure_share_pct": ratio(failures, current["payment_failed_orders"], 100),
            "comparison_status": "comparable" if min(attempts, past_attempts) >= 20
                else "no_baseline" if past_attempts == 0 else "low_volume",
        })
    return sorted(result, key=lambda row: (-row["payment_failures"], -row["attempts"], row["platform"], row["app_version"]))


def suggested_checks(signals):
    advice = {
        "gmv_inr": "Inspect traffic, conversion and order value contributions.",
        "sessions": "Check demand, weather, festivals and traffic instrumentation.",
        "delivered_orders": "Compare order attempts, payment failures and cancellations.",
        "session_conversion_pct": "Check order-attempt and order-success rates across platforms.",
        "payment_failure_pct": "Inspect release and payment gateway logs; compare platform and app-version failure rates.",
        "cancellation_pct": "Check fulfillment, restaurant availability and cancellation reasons.",
        "conventional_roas": "Review spend, attributed GMV, click conversion and attribution scope; this is not incremental ROAS.",
    }
    return [advice[signal["key"]] for signal in signals]


def get_detail(city, week_start):
    with monitor_connection() as con:
        weekly = load_weekly(con)
        lookup = {week_key(row): row for row in weekly}
        current = lookup.get((city, iso(week_start)))
        if current is None:
            return None
        before = lookup.get(previous_key(current))
        if before is not None and not before["complete"]:
            before = None
        assessed = assess_week(before, current)
        comparable = before is not None and current["complete"]
        peers = []
        for peer in weekly:
            if peer["week_start_date"] != current["week_start_date"]:
                continue
            past = lookup.get(previous_key(peer))
            if not peer["complete"] or past is None or not past["complete"]:
                continue
            peers.append({
                "city": peer["city"],
                "gmv_change_inr": peer["gmv_inr"] - past["gmv_inr"],
                "gmv_change_pct": relative_change(past["gmv_inr"], peer["gmv_inr"]),
                "failure_pct": peer["payment_failure_pct"],
            })
        return {
            "current": current, "baseline": before if comparable else None,
            "assessment": assessed,
            "historical_reference": median_reference(current, lookup),
            "daily": load_daily(con, current, before if comparable else None),
            "segments": load_segments(con, current, before if comparable else None),
            "decomposition": shapley_change(before, current),
            "city_comparison": sorted(peers, key=lambda r: r["gmv_change_inr"]),
            "suggested_checks": suggested_checks(assessed["signals"]),
            "validated_case": week_key(current) == ARCHIVED_CASE,
        }

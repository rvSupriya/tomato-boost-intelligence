# Anomaly and root cause intelligence

The public `/incidents` page is a reusable incident monitor, not a fixed case-study page. It uses the existing production serving database and does not require additional tables, packages, tokens or a new data bundle.

## Architecture

- `app/services/incident_monitor.py` groups `analytics.mart_city_daily` by city and week start. All counts and monetary values are summed; rates are calculated from pooled numerators and denominators.
- `GET /api/rca/monitor` returns coverage, rules and one alert per flagged city-week. Multiple metric breaches are included in each alert.
- `GET /api/rca/investigate?city=Kolkata&week_start=2026-08-24` returns the selected week, available comparison, daily rows, city/segment context, decomposition and suggested checks. Missing city-weeks return 404; malformed dates return 422. SQL uses bound parameters for selected city and dates.
- `GET /api/rca/incident` is unchanged and serves the original validated M4 investigation. Only the archived Kolkata example exposes its independently computed payment-method and recovery evidence.

## Detection policy

A comparable week has exactly seven distinct dates, starting at the dataset week-start date and ending six days later. The immediately preceding week must also be complete. The first week, gaps and incomplete weeks are not compared. At least one eligible metric must exist. No future observations are used to set the baseline.

Thresholds are proposed operational rules, not fitted confidence bounds or proof of statistically unusual behavior. Rules may be tuned with incident labels in a later version.

| Signal | Direction | Watch | High | Minimum volume |
|---|---|---:|---:|---|
| GMV | decline | 10% | 20% | Prior GMV > 0 and prior attempts ≥ 100 |
| Sessions | decline | 15% | 25% | Prior sessions ≥ 100 |
| Delivered orders | decline | 10% | 20% | Prior delivered orders ≥ 100 |
| Session conversion | decline | 2 pp | 4 pp | Both weeks ≥ 100 sessions |
| Payment failures / attempts | increase | 3 pp | 8 pp | Both weeks ≥ 100 attempts |
| Cancellations / attempts | increase | 2 pp | 5 pp | Both weeks ≥ 100 attempts |
| Conventional ROAS | decline | 20% | 40% | Both weeks ≥ ₹1,000 eligible spend and 7 launched days |

Percent change = (current - previous) / previous × 100; rate changes are percentage points. Undefined relative changes (including zero baseline) are not evaluated. Thresholds are inclusive. An incident's severity is the highest signal severity; equally severe alerts are ranked by GMV change (most negative first), then signal count and date/city. Unflagged weeks are still investigable, and a zero-alert week is not proof that no issue occurred.

Historical context is the median GMV of up to four preceding consecutive complete weeks. It is displayed for context, not used in the rule. Thresholds can flag seasonal changes and may miss gradual degradation. No false-positive rate or detection recall is claimed without a validated incident-label dataset.

## Investigation

GMV = sessions × attempts/sessions × delivered/attempts × GMV/delivered. The Shapley algorithm averages changes over all 24 orders of replacing the four factors. Contributions reconcile to observed GMV change; they are descriptive, not causal. If either week's denominators are nonpositive, decomposition is unavailable.

Platform/version detail comes from `analytics.mart_city_platform_daily`. Attempts, delivered orders, payment failures, GMV and pooled failure rates are grouped by platform and version. Comparison is limited for fewer than 20 attempts in either week; absent historical versions do not receive invented rates. The serving mart does not contain payment-method segmentation for arbitrary investigations. The Kolkata archive retains independently computed UPI evidence. Weather, festival and cross-city comparisons provide context but cannot prove the technical cause.

## Future data

This is snapshot-based monitoring, not live ingestion or alert delivery. The page reads the latest available mart on refresh and accepts any available week-start date dynamically. For a new data period, the upstream ingestion, calendar/date models, mart builds and serving bundle must first be extended and rebuilt. The new monitor itself is not restricted to Apr–Oct 2026. Review thresholds and data freshness before using alerts operationally. The AI Analyst's separately validated RCA response remains scoped to the archived Kolkata investigation.

## Validation

```powershell
python -m pytest tests/test_incident_monitor.py tests/test_rca_frontend.py -q
python -m pytest tests/ -q
```

Synthetic tests include a future Pune incident, normal weeks, partial/missing weeks, comparisons with no previous denominator, low-volume rates, date validation, and exact Kolkata weekly GMV accounting. They use DuckDB when available (SQLite test fallback for standard SQL in environments without DuckDB). The integration tests verify real-dataset coverage (234 city-weeks, 9 cities), discover Kolkata W21 and reconcile its exact GMV change to the original investigation. Run with the actual project database and previously generated RCA outputs before deployment.

No original RCA output, raw data, serving archive, AI endpoint, or other dashboard is replaced.

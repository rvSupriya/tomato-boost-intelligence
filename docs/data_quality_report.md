# Tomato Boost Intelligence: Data Quality Report

## 1. Objective

Assess the completeness, consistency, uniqueness, referential integrity and temporal validity of the source datasets before building analytical models.

## 2. Source inventory

| Dataset | Raw records |
|---|---:|
| Restaurants | 1,080 |
| Campaigns | 411 |
| Calendar | 1,638 |
| Sessions | 4,920 |
| Ad impressions | 30,821 |
| Ad clicks | 804,876 |
| Orders | 813,135 |
| **Total** | **1,656,881** |

## 3. Data quality register

| ID | Issue | Observed impact | Proposed treatment | Status |
|---|---|---|---|---|
| DQ001 | Exact duplicate orders | 1,195 excess rows | Remove identical records | Identified |
| DQ002 | Conflicting order IDs | 5 IDs, 10 distinct rows | Normalize city names and recover populated customer IDs where other attributes agree | Identified |
| DQ003 | New Delhi city alias | 102 raw records | Standardize to Delhi | Identified |
| DQ004 | Calcutta city alias | 100 raw records | Standardize to Kolkata | Identified |
| DQ005 | Bangalore city alias | 86 raw records | Standardize to Bengaluru | Identified |
| DQ006 | Bombay city alias | 81 raw records | Standardize to Mumbai | Identified |
| DQ007 | Missing customer IDs | 400 raw records | Recover from matching duplicate records where possible; retain unresolved orders but exclude from customer-level attribution | Identified |
| DQ008 | Missing festival names | 1,618 records | Preserve intentional NULL values on non-festival days | Accepted |
| DQ009 | Clicks outside campaign dates | 368 clicks; INR 3,560.54 recorded spend | Flag and exclude from eligible advertising metrics | Identified |
| DQ010 | Impressions outside campaign dates | 271 rows; 15,400 impressions | Flag and exclude from eligible advertising metrics | Identified |
| DQ011 | Pre-launch clicks | 36 clicks; INR 337.97 recorded spend | Flag and exclude from eligible advertising metrics | Identified |
| DQ012 | Pre-launch impressions | 25 rows; 1,546 impressions | Flag and exclude from eligible advertising metrics | Identified |

Issue counts may overlap and must not be summed to estimate the total number of affected records.

## 4. Order integrity

The raw orders table contains 813,135 records and 811,935 distinct order IDs.

There are 1,195 exact duplicate rows and five additional conflicting records after exact deduplication.

The five conflicting order IDs consist of:

- Two city naming inconsistencies.
- Three missing versus populated customer ID inconsistencies.

All five conflicting orders have matching monetary values, timestamps and order statuses.

The five excess conflicting records represent INR 2,728 in delivered merchandise value.

The expected cleaned order count is 811,935, subject to successful validation.

## 5. City consistency

A total of 369 raw order records contain city aliases inconsistent with the restaurant master table.

The restaurant master contains nine canonical cities, with 120 restaurants per city.

The restaurant master will be used as the authoritative city reference after validating restaurant relationships and recognized aliases.

Unexpected city inconsistencies will be flagged rather than silently corrected.

## 6. Missing customer information

There are 400 raw order records with missing customer IDs, representing approximately 0.0492% of all raw order records.

| Order status | Missing customer IDs |
|---|---:|
| Delivered | 385 |
| Cancelled | 12 |
| Payment failed | 3 |

Delivered records with missing customer IDs represent INR 217,404 in gross merchandise item value before deduplication.

Valid orders will remain eligible for applicable financial and operational metrics. Orders without recoverable customer IDs will not be eligible for customer-level click-to-order attribution.

## 7. Campaign integrity

The campaign investigation identified:

- Zero invalid campaign date ranges.
- Zero non-positive campaign budgets.
- Zero non-positive CPC bids.
- Zero orphan advertising clicks.
- Zero click-to-campaign restaurant mismatches.
- Zero negative click costs.
- Zero negative impression counts.
- Zero records where viewable impressions exceed total impressions.

These checks establish initial integrity but do not replace comprehensive primary-key, nullability and relationship tests.

## 8. Advertising temporal validity

Advertising activity was recorded before campaign start dates and official city launch dates.

Official launch dates:

- June 1, 2026: Bengaluru, Hyderabad, Pune and Chennai.
- July 27, 2026: Ahmedabad, Delhi, Jaipur, Kolkata and Mumbai.

Recorded advertising activity will be preserved for reconciliation.

Analytical eligibility will require valid campaign dates, valid relationships and activity on or after the official city launch.

Campaign-date and launch-date violations may overlap. Combined exclusion counts will be calculated using row-level eligibility flags.

The observed pre-launch activity will also be disclosed as a limitation of the causal analysis.

## 9. Cleaning acceptance criteria

| Validation | Target |
|---|---|
| Cleaned order records | 811,935 |
| Duplicate cleaned order IDs | 0 |
| Null cleaned order IDs | 0 |
| Unresolved conflicting order IDs | 0 |
| Unresolved city inconsistencies | 0 |
| Orphan fact-to-dimension relationships | 0 |
| Eligible clicks outside campaign dates | 0 |
| Eligible impressions outside campaign dates | 0 |
| Eligible advertising activity before city launch | 0 |
| Recorded spend reconciliation | Pass |
| Order value reconciliation | Pass |

All acceptance criteria are pending implementation and automated testing.

## 10. Data governance

Raw datasets remain unchanged.

Cleaning transformations will be implemented in reproducible SQL staging models.

Missing customer identifiers will not be fabricated.

Advertising anomalies will be flagged rather than silently deleted.

Financial metrics will distinguish recorded advertising spend from analytically eligible spend.

All cleaning decisions and validation results will be documented and version-controlled.

## Final Financial and Volume Reconciliation

| Metric | Recorded | Cleaned / Eligible | Difference |
|---|---:|---:|---:|
| Order records | 813135 | 811935 | 1200 |
| Delivered GMV (INR) | 440875709 | 440228493 | 647216 |
| Ad clicks | 804876 | 804508 | 368 |
| Ad spend (INR) | 7774394.02 | 7770833.48 | 3560.54 |
| Impressions | 35090638 | 35075238 | 15400 |
| Sessions | 4520144 | 4520144 | 0 |

## Remaining Data Limitations

- 397 cleaned orders have missing customer identifiers.
- Of these, 382 are delivered orders.
- Delivered orders without customer identifiers contribute
  to GMV but cannot participate in customer-level attribution.
- Ineligible advertising events remain available for auditing.
- Excluded advertising spend is not assumed to be refunded.
- Pre-launch violations overlap with campaign-date violations
  and must not be counted twice.
- Expected source counts are specific to this dataset snapshot.
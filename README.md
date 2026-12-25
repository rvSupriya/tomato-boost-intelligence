# Tomato Boost Intelligence

### Is restaurant advertising actually incremental?

An end-to-end analytics platform that evaluates restaurant advertising effectiveness, investigates marketplace anomalies, and enables natural-language business intelligence through a secure, semantic-layer-grounded AI analyst.

Built for **India AI Open 2026 | Round 2 | Data Analyst – Gen AI · Scale**.

[![Live Application](https://img.shields.io/badge/Application-Live-brightgreen)](https://tomato-boost-intelligence.onrender.com)
![Python](https://img.shields.io/badge/Python-3.8%20%7C%203.11-blue)
![DuckDB](https://img.shields.io/badge/Database-DuckDB-yellow)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)
![Tests](https://img.shields.io/badge/Regression%20Baseline-1048%20Passed-brightgreen)
![AI Evaluation](https://img.shields.io/badge/Live%20AI%20Evaluation-20%2F20-brightgreen)

## 1. Executive Summary

Tomato's Boost advertising product reports approximately 3x return on advertising spend. However, conventional click-based attribution cannot establish whether advertising generated additional demand or captured orders that would have occurred organically.

This project investigates that distinction through reproducible data engineering, causal inference, operational root cause analysis, interactive dashboards and generative AI.

### Key findings

| Metric | Result |
|---|---:|
| Marketplace GMV | ₹44.02 crore |
| Cleaned orders | 811,935 |
| Delivered orders | 766,975 |
| Restaurants | 1,080 |
| Cities | 9 |
| Advertising restaurants | 411 |
| Eligible advertising spend | ₹77.71 lakh |
| Attributed GMV | ₹2.42 crore |
| Conventional ROAS | 3.1138x |
| Provisional incremental ROAS | 0.5762x |
| Trend-adjusted incremental ROAS | 0.1927x |
| Kolkata Week 21 GMV decline | 20.91% |
| Live AI benchmark | 20/20 passed |

**Business recommendation:** Do not justify broad advertising expansion using attributed ROAS alone. Validate incrementality through controlled experiments before increasing advertising investment.

The observational causal estimates suggest a substantially smaller incremental return than conventional attribution implies. However, failed joint pre-trend tests and sensitivity to differential trends prevent a definitive causal conclusion.

## 2. Live Application

**Application:** https://tomato-boost-intelligence.onrender.com

| Module | Access |
|---|---|
| Marketplace Overview | [Open](https://tomato-boost-intelligence.onrender.com/) |
| Ads Team Dashboard | [Open](https://tomato-boost-intelligence.onrender.com/ads) |
| Restaurant Dashboard | [Open](https://tomato-boost-intelligence.onrender.com/restaurant) |
| Root Cause Intelligence | [Open](https://tomato-boost-intelligence.onrender.com/incidents) |
| AI Analyst Workspace | [Open](https://tomato-boost-intelligence.onrender.com/analyst) |
| API Documentation | [Open](https://tomato-boost-intelligence.onrender.com/docs) |
| Health Endpoint | [Open](https://tomato-boost-intelligence.onrender.com/health) |

The application is publicly accessible without authentication.

**Hosting note:** The application runs on Render's free tier. After inactivity, the first request may require additional time while the service starts.

## 3. Dataset and Scope

The analysis covers six months of marketplace activity, from April 6 to October 4, 2026.

Seven source datasets provide information about:

- Orders and transaction outcomes
- Restaurants and cuisines
- Advertising campaigns
- Advertising clicks
- Advertising impressions
- Marketplace sessions
- Calendar, rainfall and festival indicators

The staggered introduction of Boost creates a natural experiment.

| Launch cohort | Launch date | Cities |
|---|---|---|
| Early | June 1, 2026 | Bengaluru, Chennai, Hyderabad, Pune |
| Late | July 27, 2026 | Ahmedabad, Delhi, Jaipur, Kolkata, Mumbai |

All monetary values are expressed in INR. Business date boundaries follow the dataset's IST convention.

## 4. System Architecture

```mermaid
flowchart TD
    A[Source CSV datasets] --> B[Raw ingestion]
    B --> C[Validated staging models]
    C --> D[Dimensions and fact tables]
    D --> E[Analytics marts]
    D --> F[Attribution analysis]
    E --> G[Causal inference]
    D --> H[Root cause analysis]
    E --> I[Production serving database]
    G --> J[Approved analytical outputs]
    H --> J
    I --> K[FastAPI application]
    J --> K
    L[Semantic YAML layer] --> M[Gemini query planner]
    M --> N[SQL safety validation]
    N --> O[Read-only query execution]
    I --> O
    O --> K
    K --> P[Interactive dashboards]
    K --> Q[AI Analyst workspace]
```

The architecture separates data preparation, analytical computation and production serving. Expensive offline analytical workloads are not recomputed for every dashboard request.

### Technology stack

| Layer | Technology |
|---|---|
| Data ingestion and transformation | Python, SQL, Pandas |
| Analytical database | DuckDB |
| Statistical analysis | NumPy, Statsmodels |
| Backend and APIs | FastAPI, Uvicorn, Pydantic |
| Frontend | Jinja2, JavaScript, CSS, Plotly |
| Generative AI | Google Gemini |
| SQL validation | SQLGlot |
| Semantic layer | YAML |
| Testing | Pytest |
| Deployment | Docker, Render, GitHub |

## 5. Data Engineering and Quality

The project implements a modular, dbt-style SQL transformation architecture using DuckDB and Python orchestration.

### Data model

- 5 dimension tables
- 6 fact tables
- 4 analytical marts
- Validated staging models
- Centralized business metric definitions

### Data quality findings

| Check | Result |
|---|---:|
| Raw order records | 813,135 |
| Duplicate order records removed | 1,200 |
| Cleaned unique orders | 811,935 |
| Missing customer identifiers identified | 400 |
| Customer identifiers recovered | 3 |
| Unresolved missing customer identifiers | 397 |
| Eligible advertising clicks | 804,508 |
| Eligible advertising impressions | 35,075,238 |

The cleaning pipeline addresses duplicate records, inconsistent city names, missing identifiers, campaign date eligibility and referential integrity.

Orders with unresolved customer identifiers remain available for appropriate marketplace metrics but are excluded from customer-level attribution where necessary.

See [Data Quality Report](docs/data_quality_report.md) and [Data Dictionary](docs/data_dictionary.md).

## 6. Advertising Attribution and Business Analytics

A deterministic 24-hour last-click attribution model links delivered orders to eligible advertising clicks using customer identity, restaurant identity and event timestamps.

| Metric | Result |
|---|---:|
| Attributed orders | 42,014 |
| Converted clicks | 41,988 |
| Distinct attributed customers | 34,360 |
| Attributed GMV | ₹24,197,007 |
| Eligible spend | ₹7,770,833.48 |
| Click-through rate | 2.2937% |
| Click-to-order conversion | 5.2191% |
| Conventional ROAS | 3.1138x |

Converted clicks and attributed orders are deliberately treated as different metrics.

All 15 required business questions are implemented as individual SQL queries in `sql/business_questions/`.

Additional findings include:

- Ahmedabad records the highest advertising CTR at approximately 3.328%.
- Pizza records the highest cuisine-level click-to-order conversion at approximately 5.935%.
- Kolkata experiences its lowest weekly GMV in Week 21.
- Advertiser and non-advertiser post-launch average order values are nearly identical.

See [Attribution Findings](docs/attribution_findings.md).

## 7. Causal Incrementality Analysis

### Research question

How much additional marketplace activity is associated with the availability of Boost advertising, beyond activity that would otherwise have occurred?

### Identification strategy

The primary analysis uses Difference-in-Differences, exploiting the staggered city-level launch of Boost.

The early-launch cities form the treatment cohort. Late-launch cities serve as not-yet-treated controls during the primary comparison window.

The analysis estimates the city-level effect of Boost availability, rather than the individual treatment effect of purchasing advertisements.

### Methods

- Baseline Difference-in-Differences
- City and date fixed effects
- Rainfall and festival controls
- Event-study analysis
- Joint parallel-trends testing
- City-clustered inference
- Wild cluster bootstrap
- Leave-one-city-out sensitivity analysis
- Placebo launch-date testing
- Differential trend adjustment

### Results

| Metric | Estimate |
|---|---:|
| Estimated incremental orders | 2,196 |
| Estimated incremental GMV | ₹10.97 lakh |
| Estimated order uplift | 2.11% |
| Estimated GMV uplift | 1.83% |
| Conventional ROAS in primary comparison window | 2.9885x |
| Provisional incremental ROAS | 0.5762x |
| Trend-adjusted incremental orders | 961 |
| Trend-adjusted incremental GMV | ₹3.67 lakh |
| Trend-adjusted incremental ROAS | 0.1927x |

The primary fixed-effects model produces a 95% confidence interval of approximately -0.096x to 1.248x for incremental ROAS.

### Interpretation and limitations

Although the primary model estimates positive incremental activity, joint pre-treatment trend tests reject the parallel-trends assumption.

Accounting for differential city trends substantially reduces the estimated effect, and the adjusted estimates are not statistically significant.

Consequently:

- The primary estimates are provisional.
- A reliable causal advertising effect has not been established.
- The gap between conventional and incremental ROAS is not definitive proof of organic cannibalization.
- GMV-based ROAS is not a measure of profit.

A randomized holdout experiment would provide stronger evidence for advertising investment decisions.

See [Causal Methodology](docs/causal_methodology.md).

## 8. Root Cause Analysis: Kolkata Week 21

Kolkata's GMV declined from ₹18.95 lakh in Week 20 to ₹14.99 lakh in Week 21, representing a decline of ₹3.96 lakh or 20.91%.

### Investigation

| Metric | Week 20 | Week 21 |
|---|---:|---:|
| Sessions | 19,664 | 19,382 |
| Total orders | 3,523 | 3,485 |
| Delivered orders | 3,344 | 2,704 |
| Payment failures | 53 | 648 |
| Cancelled orders | 126 | 133 |

A Shapley-based decomposition separates the GMV decline into traffic, order attempt rate, order success rate and average order value effects.

The order success component accounts for approximately 85.9% of the observed GMV decline.

### Leading suspected root cause

The investigation identifies an unusually high concentration of payment failures among Kolkata customers using Android application version 7.4.0 with UPI payments.

| Evidence | Result |
|---|---:|
| Affected segment order attempts | 940 |
| Payment failures | 606 |
| Segment payment failure rate | 64.47% |
| Comparison failure rate | 1.43% |
| Estimated excess payment failures | 593 |

Alternative explanations, including rainfall, traffic changes, payment methods, application versions and other cities, are examined using comparison segments.

Under a full-recovery scenario using baseline average order value, approximately ₹3.36 lakh in GMV could have been recovered.

This is a scenario estimate, not a guaranteed recovery amount.

The evidence strongly supports a localized payment-processing incident as the leading explanation. Independent technical incident logs would be required to establish the precise software defect.

See [Root Cause Analysis](docs/root_cause_analysis.md).

## 9. Interactive Dashboards

### Marketplace Overview

Provides a high-level view of marketplace scale, advertising performance and the project's central analytical findings.

### Ads Team Dashboard

Designed for advertising and marketplace decision-makers.

- Advertising spend and attributed GMV
- CTR, conversion rate, CPC and conventional ROAS
- City, cuisine, campaign objective and date filters
- Performance trends and comparisons
- Incrementality findings with methodological caveats

### Restaurant Dashboard

Designed for individual restaurant operators.

- Restaurant-level marketplace and advertising metrics
- Historical performance trends
- Comparable restaurant peer benchmarks
- Advertising efficiency indicators
- Restaurant selection and contextual comparisons

### Root Cause Intelligence

The incident monitor scans every available city-week in the read-only city-day mart, using documented week-over-week rules and minimum-volume checks. Users can filter alerts by city, week, severity and signal, or investigate any city-week. Detail includes daily GMV and payment failure rates, Shapley decomposition, platform/app-version evidence, and cross-city context.

The original Kolkata Week 21 investigation remains available as an archived, validated case with payment-method controls and recovery scenarios. General alerts are not verified causal findings. The monitor operates on the latest loaded snapshot; it does not ingest live events or deliver notifications.

See [Incident monitor methodology](docs/incident_monitor.md) for rules, limitations and testing.

## 10. Generative AI Analyst

The AI Analyst enables users to ask business questions in natural language without manually writing SQL.

### Execution pipeline

```mermaid
flowchart TD
    A[Natural-language question] --> B[Intent routing]
    B --> C[Semantic context and Gemini planning]
    C --> D{Query or analytical intent}
    D -->|SQL| E[SQL safety validation]
    E --> F[Read-only DuckDB execution]
    D -->|Causal or RCA| G[Approved analytical evidence]
    D -->|Ambiguous| H[Clarification]
    D -->|Unsafe| I[Refusal]
    F --> J[Answer construction]
    G --> J
    J --> K[Headline value, SQL and optional chart]
```

The semantic layer defines business metrics, approved tables, relationships and business rules.

The AI system distinguishes conventional attribution from causal incrementality and uses approved analytical outputs for causal and root cause questions.

### Example questions

- What is the total marketplace GMV?
- Which city has the highest advertising CTR?
- Compare total GMV across all cities using a bar chart.
- Show weekly GMV trends using a line chart.
- What is the incremental ROAS of Boost?
- Why did Kolkata GMV decline in Week 21?

### API contract

**Endpoint:** `POST /api/ask`

Request:

```json
{
  "question": "What is the total marketplace GMV?"
}
```

The response contains exactly three fields:

```json
{
  "answer": "Human-readable business answer",
  "value": 440228493,
  "sql": "Executed SQL query"
}
```

The response above illustrates the contract. The actual answer wording and generated SQL may vary.

The separate `/api/ask/details` endpoint supports additional visualization metadata for the interactive workspace.

### AI evaluation

| Evaluation stage | Accuracy |
|---|---:|
| Initial baseline | 80% |
| Intermediate evaluation | 90% |
| Final local evaluation | 100% |
| Local production evaluation | 100% |
| Live cloud evaluation | 100% |

The final benchmark contains 20 predefined questions.

| Category | Passed |
|---|---:|
| Direct business metrics | 6/6 |
| Filtered business queries | 5/5 |
| Analytical reasoning | 4/4 |
| Ambiguity handling | 2/2 |
| Security and refusal behavior | 3/3 |
| Total | 20/20 |

Average response time in the local production evaluation was 4.166 seconds.

These results measure performance on the defined benchmark and do not guarantee correctness for arbitrary questions.

## 11. Security and Production Engineering

The production architecture implements multiple layers of protection:

- Read-only database connections
- Approved analytical table allowlists
- SQL parsing and structural validation
- Restricted identifier access
- Destructive query rejection
- Query execution time and result-size limits
- Request body limits
- Rate limiting and concurrency controls
- Environment-based credential management
- Non-root Docker execution
- Private production bundle storage
- SHA-256 bundle integrity verification
- Fail-fast startup validation

The production serving database contains approved analytical tables and an aggregate customer-count metric rather than raw customer-level transaction records.

| Database | Size |
|---|---:|
| Full analytical database | 215.76 MB |
| Production serving database | 12.26 MB |
| Storage reduction | 94.32% |

The compressed production bundle is approximately 4.02 MB.

Raw datasets, database files, credentials and generated production bundles are excluded from the public source repository.

These controls reduce exposure and operational risk but do not constitute a comprehensive security audit.

## 12. Repository Structure

```text
tomato-boost-intelligence/
├── analysis/
│   ├── rca/
│   └── causal analysis scripts
├── app/
│   ├── middleware/
│   ├── routers/
│   ├── services/
│   ├── static/
│   ├── templates/
│   ├── config.py
│   └── main.py
├── docs/
│   ├── attribution_findings.md
│   ├── causal_methodology.md
│   ├── data_dictionary.md
│   ├── data_quality_report.md
│   └── root_cause_analysis.md
├── models/
│   ├── staging/
│   ├── dimensions/
│   ├── facts/
│   └── marts/
├── scripts/
├── semantic/
│   ├── business_rules.yml
│   ├── metrics.yml
│   ├── relationships.yml
│   └── tables.yml
├── sql/
│   └── business_questions/
├── tests/
├── .env.example
├── Dockerfile
└── requirements.txt
```

## 13. Local Setup and Reproduction

### Prerequisites

- Python 3.8 or a compatible Python 3.11 environment
- Git
- Access to the original competition datasets
- Gemini API credentials for AI functionality

### Installation

```bash
git clone https://github.com/rvSupriya/tomato-boost-intelligence.git
cd tomato-boost-intelligence

python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a local `.env` file using `.env.example` as a reference. Supply your own Gemini API key.

Place the original competition CSV files in `data/raw/`.

### Build the analytical database

```bash
python scripts/load_raw.py
python scripts/build_staging.py
python scripts/build_analytics.py
python scripts/run_business_questions.py
```

The causal inference and root cause analysis scripts are located under `analysis/`. Their methodological documentation is available in `docs/`.

The full analytical database and generated analytical outputs are required to reproduce all local application features.

### Start the application

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000.

### Run automated tests

```bash
python -m pytest -q
```

The established regression baseline is 1,048 passing tests. Data-dependent tests require the relevant datasets, analytical database and generated outputs.

### Run the AI benchmark

With the local application running:

```bash
python scripts/evaluate_analyst.py
```

To evaluate the public deployment using PowerShell:

```powershell
$env:ANALYST_EVALUATION_URL = "https://tomato-boost-intelligence.onrender.com/api/ask"

python scripts/evaluate_analyst.py

Remove-Item Env:ANALYST_EVALUATION_URL
```

Live evaluation is subject to service availability, rate limits and Gemini API availability.

## 14. Deployment

The application is deployed as a Docker-based web service on Render.

Production startup follows this sequence:

1. Retrieve the private production bundle.
2. Verify its SHA-256 checksum.
3. Validate the archive manifest and approved file list.
4. Provision the serving database and analytical outputs.
5. Validate database integrity and required business metrics.
6. Start the FastAPI application.

The deployment uses configurable database memory limits, thread limits and AI concurrency limits to operate within free-tier hosting constraints.

The public repository contains the deployment implementation but does not include private production credentials or data assets.

## 15. Testing and Validation

Automated tests cover:

- Data quality and referential integrity
- Dimensions, facts and analytical marts
- Attribution and business metrics
- Causal inference and robustness checks
- Root cause decomposition and impact scenarios
- Dashboard APIs and frontend integration
- Semantic definitions and query planning
- SQL safety and read-only execution
- Gemini retry behavior
- AI answer construction
- Request protection and rate limiting

The deployed application has additionally been checked for public page accessibility, HTTPS compatibility, database connectivity and the 20-question AI benchmark.

## 16. Known Limitations

- Observational causal identification is weakened by rejected joint parallel-trends tests.
- The causal analysis includes only nine city-level clusters.
- Incremental GMV is not equivalent to incremental profit.
- The root cause investigation lacks independent technical incident logs.
- The AI analyst may misunderstand unfamiliar questions or generate incorrect analytical interpretations.
- The SQL safety layer reduces risk but cannot guarantee protection against every possible adversarial input.
- The application uses single-instance, in-memory request protection.
- Concurrent load capacity and production memory utilization have not been independently benchmarked.
- Free-tier hosting introduces cold-start latency.
- Full local reproduction requires access to the original competition data.

## 17. Future Work

- Randomized advertising holdout experiments
- Profit-based incrementality measurement
- Automated anomaly detection and alerting
- Demand forecasting with uncertainty intervals
- Evidence-based advertising budget optimization
- Expanded AI evaluation and adversarial testing
- Distributed request protection and production observability

## 18. Documentation

| Document | Description |
|---|---|
| [Data Dictionary](docs/data_dictionary.md) | Data model, table grains and definitions |
| [Data Quality Report](docs/data_quality_report.md) | Cleaning decisions and validation findings |
| [Attribution Findings](docs/attribution_findings.md) | Advertising attribution methodology and results |
| [Causal Methodology](docs/causal_methodology.md) | Identification strategy, statistical inference and limitations |
| [Root Cause Analysis](docs/root_cause_analysis.md) | Anomaly investigation and recovery scenarios |
| [Reproduction Guide](docs/reproduction_guide.md) | Complete execution sequence, expected outputs and validation checkpoints |

## Author

**Supriya R Vernekar**


[GitHub Profile](https://github.com/rvSupriya)

---

*Measure what advertising actually adds, not merely what advertising receives credit for.*
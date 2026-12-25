# Reproduction Guide

## 1. Purpose

This guide describes how to reproduce the data engineering pipeline, business analytics, causal incrementality analysis, root cause investigation, interactive dashboards and AI Analyst implemented in Tomato Boost Intelligence.

The public repository contains the implementation. Original competition datasets, generated databases, analytical outputs and production credentials are excluded.

## 2. Environment

### Development environment

- Windows
- Python 3.8.8
- 8 GB RAM
- DuckDB
- Python virtual environment

### Production environment

- Linux
- Python 3.11
- Docker
- Render Free web service
- 128 MB DuckDB memory configuration
- One DuckDB execution thread
- One Uvicorn worker
- One concurrent AI request

## 3. Installation

Clone the repository:

```powershell
git clone https://github.com/rvSupriya/tomato-boost-intelligence.git
cd tomato-boost-intelligence
```

Create and activate a virtual environment:

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt

python -m pip check
```

Create the local environment configuration:

```powershell
Copy-Item .env.example .env
```

Configure a valid Gemini API key in `.env` for AI functionality.

Never commit the populated `.env` file.

All subsequent commands should be executed from the repository root.

## 4. Source Data Preparation

Create the required local directories:

```powershell
New-Item -ItemType Directory -Force -Path data/raw, data/processed, outputs
```

Place the seven original competition CSV files inside `data/raw/`:

| File | Description |
|---|---|
| orders.csv | Marketplace transactions |
| restaurants.csv | Restaurant attributes |
| campaigns.csv | Advertising campaigns |
| ad_clicks.csv | Advertising click events |
| ad_impressions.csv | Advertising impression aggregates |
| sessions.csv | Marketplace traffic |
| calendar.csv | Calendar and environmental indicators |

Preserve the original source filenames and contents.

## 5. Data Engineering Pipeline

Run the following scripts in sequence:

```powershell
python scripts/check_setup.py

python scripts/load_raw.py

python scripts/profile_data.py

python scripts/build_staging.py

python scripts/build_analytics.py
```

The pipeline creates a persistent DuckDB analytical database at:

`data/processed/tomato.duckdb`

The analytical model contains:

- 5 dimension tables
- 6 fact tables
- 4 analytical marts

### Expected data quality checkpoints

| Metric | Expected result |
|---|---:|
| Raw orders | 813,135 |
| Duplicate orders removed | 1,200 |
| Cleaned orders | 811,935 |
| Delivered orders | 766,975 |
| Restaurants | 1,080 |
| Cities | 9 |
| Campaigns | 411 |
| Eligible advertising clicks | 804,508 |
| Eligible advertising impressions | 35,075,238 |
| Delivered marketplace GMV | 440,228,493 INR |

Refer to `docs/data_quality_report.md` for cleaning decisions and validation details.

## 6. Business Question Reproduction

Execute all 15 business questions:

```powershell
python scripts/run_business_questions.py
```

Expected output:

`outputs/business_answers.csv`

Individual SQL implementations are available in:

`sql/business_questions/q01.sql` through `q15.sql`.

### Attribution checkpoints

| Metric | Expected result |
|---|---:|
| Attributed orders | 42,014 |
| Converted clicks | 41,988 |
| Distinct attributed customers | 34,360 |
| Attributed GMV | 24,197,007 INR |
| Eligible advertising spend | 7,770,833.48 INR |
| Conventional ROAS | 3.1138x |
| CTR | 2.2937% |
| Click-to-order conversion | 5.2191% |

Small floating-point differences may occur across environments.

## 7. Causal Incrementality Analysis

Run the causal analysis scripts in the following order.

### 7.1 Prepare the city-day panel

```powershell
python analysis/prepare_causal_panel.py
```

Principal outputs:

- causal_panel.csv
- causal_group_summary.csv

Expected primary panel size: 1,008 city-day observations.

### 7.2 Baseline Difference-in-Differences

```powershell
python analysis/baseline_did.py
```

Principal outputs:

- baseline_did.csv
- baseline_roas.csv

### 7.3 Parallel trends diagnostics

```powershell
python analysis/parallel_trends.py
```

Principal outputs:

- weekly_causal_trends.csv
- pretrend_tests.csv
- parallel_trends.png

### 7.4 Fixed-effects estimation

```powershell
python analysis/fixed_effects_did.py
```

Principal outputs:

- fixed_effects_did.csv
- adjusted_roas.csv

### 7.5 Event-study analysis

```powershell
python analysis/event_study.py
```

Principal outputs:

- event_study.csv
- event_study.png

### 7.6 Wild cluster bootstrap

```powershell
python analysis/wild_cluster_bootstrap.py
```

Principal output:

- wild_bootstrap.csv

### 7.7 Robustness checks

```powershell
python analysis/robustness_checks.py
```

Principal outputs:

- robustness_leave_one_out.csv
- robustness_placebo.csv
- robustness_trend.csv
- robustness_boundary.csv
- robustness_joint_pretrend.csv

### 7.8 Consolidate incrementality findings

```powershell
python analysis/incrementality_summary.py
```

Principal output:

- incrementality_summary.json

This script must run after the preceding analyses because it consolidates their generated results.

All analytical outputs are written to the `outputs/` directory.

### Expected causal findings

| Metric | Expected approximate result |
|---|---:|
| Primary incremental orders | 2,196 |
| Primary incremental GMV | 1,097,381 INR |
| Primary incremental ROAS | 0.5762x |
| Conventional ROAS in comparison window | 2.9885x |
| Trend-adjusted incremental orders | 961 |
| Trend-adjusted incremental GMV | 366,962 INR |
| Trend-adjusted incremental ROAS | 0.1927x |

The primary estimates are provisional because joint pre-treatment trend tests reject the parallel-trends assumption and differential trend adjustment substantially reduces the estimated effect.

Reproduction of these estimates does not establish their causal validity.

See `docs/causal_methodology.md`.

## 8. Root Cause Analysis

Execute the following scripts in sequence.

### 8.1 Profile the anomaly

```powershell
python analysis/rca/profile_anomaly.py
```

Principal outputs:

- rca_weekly_metrics.csv
- rca_daily_metrics.csv
- rca_city_comparison.csv
- rca_metric_comparison.csv
- rca_anomaly_profile.png

### 8.2 Decompose the GMV decline

```powershell
python analysis/rca/decompose_gmv.py
```

Principal outputs:

- rca_decomposition_level_1.csv
- rca_decomposition_level_2.csv
- rca_order_reconciliation.csv
- rca_waterfall_level_1.png
- rca_waterfall_level_2.png

### 8.3 Investigate affected segments

```powershell
python analysis/rca/investigate_segments.py
```

Principal outputs:

- rca_segment_platform.csv
- rca_segment_app_version.csv
- rca_segment_payment_method.csv
- rca_segment_combined.csv
- rca_segment_cross_city.csv
- rca_segment_daily.csv
- rca_segment_findings.png

### 8.4 Evaluate alternative explanations

```powershell
python analysis/rca/alternative_explanations.py
```

Principal outputs:

- rca_weather_comparison.csv
- rca_weather_correlation.csv
- rca_demand_advertising.csv
- rca_payment_controls.csv
- rca_restaurant_concentration.csv
- rca_restaurant_summary.csv

### 8.5 Estimate incident impact

```powershell
python analysis/rca/estimate_incident_impact.py
```

Principal outputs:

- rca_impact_scenarios.csv
- rca_daily_impact.csv
- rca_incident_summary.json

### Expected RCA findings

| Metric | Expected result |
|---|---:|
| Kolkata Week 20 GMV | 1,895,020 INR |
| Kolkata Week 21 GMV | 1,498,844 INR |
| GMV decline | 396,176 INR |
| Percentage decline | 20.91% |
| Week 20 payment failures | 53 |
| Week 21 payment failures | 648 |
| Suspected segment order attempts | 940 |
| Suspected segment payment failures | 606 |
| Suspected segment failure rate | 64.47% |
| Comparison failure rate | 1.43% |
| Estimated excess failures | Approximately 593 |
| Full-recovery scenario GMV | Approximately 335,795 INR |

The leading suspected incident affects Android application version 7.4.0 with UPI payments in Kolkata.

This conclusion is based on observational evidence and comparison segments. Independent technical incident logs are required to confirm the underlying software defect.

See `docs/root_cause_analysis.md`.

## 9. Automated Validation

After generating the analytical database and required outputs, execute:

```powershell
python -m pytest -q
```

Established regression baseline:

**1,048 passing tests.**

The suite covers data quality, attribution, business metrics, causal analysis, RCA, dashboard APIs, frontend behavior, semantic definitions, AI planning, SQL safety and request protection.

## 10. Run the Local Application

Configure the local `.env` file with:

```text
APP_DATABASE_MODE=development
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_TIMEOUT_SECONDS=60
```

Supply a valid `GEMINI_API_KEY` separately.

Verify Gemini connectivity:

```powershell
python scripts/check_gemini.py
```

Start the application:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open:

http://127.0.0.1:8000

| Route | Module |
|---|---|
| / | Marketplace Overview |
| /ads | Ads Team Dashboard |
| /restaurant | Restaurant Dashboard |
| /incidents | Root Cause Intelligence |
| /analyst | AI Analyst |
| /docs | API Documentation |
| /health | Health Endpoint |

## 11. Evaluate the AI Analyst

Keep the application running and open a separate terminal with the virtual environment activated.

```powershell
python scripts/evaluate_analyst.py
```

The evaluation produces:

- outputs/ai_evaluation_results.csv
- outputs/ai_evaluation_summary.json

The benchmark contains 20 predefined questions covering direct metrics, filtered queries, analytical reasoning, ambiguity handling and security.

### Established benchmark results

| Environment | Result |
|---|---:|
| Final local evaluation | 20/20 |
| Local production evaluation | 20/20 |
| Live cloud evaluation | 20/20 |

Generative AI results may vary between runs because of model behavior, API availability and service conditions.

## 12. Production Database and Bundle

Stop the local application before rebuilding production assets.

Generate the restricted serving database:

```powershell
python scripts/build_serving_database.py
```

Expected database:

`data/processed/tomato_serving.duckdb`

The serving database contains nine approved analytical tables and one aggregate metrics table.

Build the production bundle:

```powershell
python scripts/build_production_bundle.py
```

Expected archive:

`deployment/tomato_production_bundle.zip`

The archive contains ten required runtime files and a verification manifest.

### Required runtime files

```text
data/processed/tomato_serving.duckdb
outputs/incrementality_summary.json
outputs/rca_incident_summary.json
outputs/rca_daily_metrics.csv
outputs/rca_city_comparison.csv
outputs/rca_metric_comparison.csv
outputs/rca_decomposition_level_2.csv
outputs/rca_segment_daily.csv
outputs/rca_payment_controls.csv
outputs/rca_impact_scenarios.csv
```

Calculate the archive checksum:

```powershell
(Get-FileHash deployment/tomato_production_bundle.zip -Algorithm SHA256).Hash.ToLower()
```

The original production bundle is approximately 4.02 MB. Exact archive sizes and checksums may differ when regenerated.

## 13. Local Production Validation

Configure the production environment:

```powershell
$env:APP_DATABASE_MODE = "production"
$env:DUCKDB_MEMORY_LIMIT = "128MB"
$env:DUCKDB_THREADS = "1"
$env:AI_MAX_CONCURRENT_REQUESTS = "1"
```

Validate the production environment:

```powershell
python scripts/validate_production.py
```

Expected startup validation marker:

`PRODUCTION_STARTUP_READY`

Start the application:

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers
```

Run the AI evaluation from another terminal.

After testing, stop the server and restore the default development configuration:

```powershell
Remove-Item Env:APP_DATABASE_MODE -ErrorAction SilentlyContinue
Remove-Item Env:DUCKDB_MEMORY_LIMIT -ErrorAction SilentlyContinue
Remove-Item Env:DUCKDB_THREADS -ErrorAction SilentlyContinue
Remove-Item Env:AI_MAX_CONCURRENT_REQUESTS -ErrorAction SilentlyContinue
```

## 14. Live Production Verification

Public application:

https://tomato-boost-intelligence.onrender.com

Health check:

```powershell
Invoke-RestMethod `
    -Uri "https://tomato-boost-intelligence.onrender.com/health" `
    -TimeoutSec 120
```

Evaluate the live AI endpoint:

```powershell
$env:ANALYST_EVALUATION_URL = "https://tomato-boost-intelligence.onrender.com/api/ask"

python scripts/evaluate_analyst.py

Remove-Item Env:ANALYST_EVALUATION_URL
```

The evaluator writes its results to the same default output filenames used for local evaluation. Preserve previous results separately if comparisons are required.

Avoid concurrent manual AI requests during benchmark execution because the public application enforces rate limits.

## 15. Reproducibility Boundaries

- Original competition datasets must be obtained separately.
- Private production credentials and assets are not distributed through the public repository.
- The documented pipeline reflects the development execution sequence and observed generated artifacts.
- A fresh-clone, end-to-end reproduction of this final guide has not been independently verified.
- Statistical results may exhibit minor numerical differences across platforms.
- Generative AI responses are not guaranteed to be deterministic.
- Free-tier hosting may introduce cold starts and service availability constraints.
- Concurrent production load capacity has not been benchmarked.

## 16. Supporting Documentation

- [Data Dictionary](data_dictionary.md)
- [Data Quality Report](data_quality_report.md)
- [Attribution Findings](attribution_findings.md)
- [Causal Methodology](causal_methodology.md)
- [Root Cause Analysis](root_cause_analysis.md)

The supporting documents explain the analytical decisions, metric definitions, assumptions and limitations underlying the reproduced results.
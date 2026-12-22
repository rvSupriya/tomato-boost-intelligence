# Root Cause Analysis: Kolkata Week 21 GMV Anomaly

## 1. Executive Summary

Kolkata experienced a 20.91% week-over-week decline in delivered GMV during Week 21 (August 24–30, 2026), falling from INR 1,895,020 to INR 1,498,844.

The investigation identifies a payment failure anomaly concentrated in Android application version 7.4.0 with UPI payments as the strongest explanation for the decline.

The affected segment recorded 606 payment failures across 940 order attempts, corresponding to a failure rate of 64.47%, compared with a historical benchmark of 1.43%.

The evidence strongly supports a release-specific payment regression hypothesis. However, the underlying technical defect cannot be verified without application logs, payment gateway records and release documentation.

## 2. Investigation Scope

- Target city: Kolkata
- Baseline: Week 20, August 17–23, 2026
- Anomaly: Week 21, August 24–30, 2026
- Extended investigation window: Weeks 18–23
- Comparison population: Nine cities
- Data sources: Orders, sessions, calendar, advertising clicks, advertising impressions and restaurant dimensions

All calculations use cleaned analytical models rather than raw source records.

## 3. Anomaly Detection

| Metric | Week 20 | Week 21 | Change |
|---|---:|---:|---:|
| GMV (INR) | 1,895,020 | 1,498,844 | -20.91% |
| Sessions | 19,664 | 19,382 | -1.43% |
| Order attempts | 3,523 | 3,485 | -1.08% |
| Delivered orders | 3,344 | 2,704 | -19.14% |
| Payment failures | 53 | 648 | +595 |
| Cancelled orders | 126 | 133 | +7 |
| Average order value (INR) | 566.69 | 554.31 | -2.19% |
| Payment failure rate | 1.50% | 18.59% | +17.09 pp |
| Order attempt rate | 17.92% | 17.98% | +0.06 pp |

The anomaly was geographically concentrated. National GMV increased by INR 114,736 during the same period, while the remaining eight cities collectively gained INR 510,912.

Consequently, national aggregate performance masked the Kolkata incident.

## 4. GMV Decomposition

GMV was decomposed using two multiplicative identities:

Level 1:

GMV = Sessions × Session Conversion Rate × Average Order Value

Level 2:

GMV = Sessions × Order Attempt Rate × Order Success Rate × Average Order Value

An exact Shapley decomposition was implemented to allocate interaction effects fairly across factors by averaging marginal contributions over all possible factor orderings.

### Level 1 Results

| Factor | GMV contribution (INR) | Share of net decline |
|---|---:|---:|
| Traffic | -24,474.17 | 6.18% |
| Session conversion | -334,263.23 | 84.37% |
| Average order value | -37,438.60 | 9.45% |
| Total | -396,176.00 | 100.00% |

### Level 2 Results

| Factor | GMV contribution (INR) | Share of net decline |
|---|---:|---:|
| Traffic | -24,477.12 | 6.18% |
| Order attempt rate | +6,102.29 | -1.54% |
| Order success rate | -340,358.06 | 85.91% |
| Average order value | -37,443.12 | 9.45% |
| Total | -396,176.00 | 100.00% |

The dominant accounting driver was deteriorating order success rather than reduced traffic or customer willingness to place orders.

Shapley contributions describe observed changes and should not be interpreted as causal effects.

## 5. Delivered Order Reconciliation

The decline of 640 delivered orders reconciles exactly as follows:

| Component | Contribution |
|---|---:|
| Reduced order attempts | -38 |
| Additional cancellations | -7 |
| Additional payment failures | -595 |
| Total delivered-order change | -640 |

Additional payment failures account for 92.97% of the net delivered-order decline as an accounting contribution.

## 6. Segment-Level Investigation

Payment failures were examined across platform, application version, payment method and their combined dimensions.

The leading suspect segment was:

- City: Kolkata
- Platform: Android
- Application version: 7.4.0
- Payment method: UPI

| Metric | Value |
|---|---:|
| Order attempts | 940 |
| Payment failures | 606 |
| Observed failure rate | 64.47% |
| Share of Kolkata order attempts | 26.97% |
| Share of Kolkata payment failures | 93.52% |

### Hierarchical Baseline Selection

A newly introduced application version may not have historical observations. Requiring an exact historical segment match would incorrectly exclude such releases from anomaly detection.

The implemented screening methodology uses:

1. Exact historical segment failure rate when at least 30 baseline attempts exist.
2. Historical failure rate for the same platform and payment method across application versions when the exact baseline is insufficient.
3. An unavailable benchmark when neither comparison has sufficient observations.

At least 30 anomaly-period attempts are required for screening eligibility.

For Android 7.4.0 with UPI, the fallback benchmark was calculated using 21 failures across 1,468 historical Android UPI attempts.

Historical benchmark failure rate: 1.4305%.

Expected failures: 940 × 21 / 1,468 = 13.4469.

Benchmark-adjusted excess failures: 606 - 13.4469 = 592.5531.

This benchmark is a descriptive historical comparison, not a randomized counterfactual.

## 7. Observational Comparison Groups

| Comparison group | Attempts | Failures | Failure rate |
|---|---:|---:|---:|
| Android 7.4.0 + UPI, Kolkata | 940 | 606 | 64.47% |
| Android + UPI, other versions | 583 | 9 | 1.54% |
| Same version, other payment methods | 434 | 12 | 2.76% |
| UPI, other platforms | 880 | 14 | 1.59% |
| Android + UPI, other cities | 10,834 | 196 | 1.81% |

The anomaly was concentrated at the intersection of application version, platform and payment method.

The exact affected segment was not observed in other cities during the comparison weeks. Cross-city comparisons therefore use Android UPI activity across available application versions rather than claiming an exact release-level comparison.

## 8. Incident Timeline

| Date | Attempts | Payment failures | Failure rate |
|---|---:|---:|---:|
| August 24 | 62 | 37 | 59.68% |
| August 25 | 133 | 91 | 68.42% |
| August 26 | 160 | 94 | 58.75% |
| August 27 | 185 | 122 | 65.95% |
| August 28 | 181 | 119 | 65.75% |
| August 29 | 219 | 143 | 65.30% |
| August 30 | 0 | 0 | Undefined |

The affected segment was observed over six consecutive days, with consistently elevated failure rates.

On August 30, the segment had no recorded order attempts, while the overall Kolkata payment failure rate returned to approximately 1.54%.

This pattern is consistent with a release-related incident ending, but does not independently establish that a rollback or software patch occurred.

## 9. Alternative Explanations

### 9.1 Weather

Average rainfall increased from 12.97 mm to 34.39 mm.

Pearson correlations between rainfall and payment failure rate were:

- All six weeks: 0.5211
- Excluding Week 21: -0.1142
- Week 21 only: 0.3198

The positive association is sensitive to the inclusion of the anomaly week.

Rainfall remains a possible contributing factor, but the evidence does not establish it as the primary cause.

### 9.2 Customer Demand

Sessions declined by 1.43%, and order attempts declined by 1.08%. However, the order attempt rate increased slightly.

Reduced customer demand contributed to the observed decline but does not explain the disproportionate deterioration in order completion.

### 9.3 Advertising Performance

Eligible advertising spend declined by 3.74%, clicks by 4.25% and impressions by 3.77%.

CTR remained relatively stable, decreasing from 2.6666% to 2.6532%.

Attributed GMV declined by 28.07%, while conventional ROAS declined from 3.09x to 2.31x.

These downstream advertising metrics may have been affected by the payment incident. The observational evidence does not establish that advertising deterioration caused the GMV anomaly.

### 9.4 Restaurant-Specific Problems

The affected segment recorded orders across 117 restaurants, all of which experienced payment failures.

Failures were distributed across eight cuisines. The ten restaurants with the highest failure counts accounted for only 24.59% of affected-segment failures.

This distribution supports a shared application or payment-related issue rather than an isolated restaurant problem.

### 9.5 Festival Effects

No festival days were recorded in Kolkata during either comparison week.

The available calendar data therefore does not support a festival-based explanation.

## 10. Potential Financial Impact

Potential recoverable GMV was estimated using:

Recoverable GMV = Benchmark Excess Failures × Assumed Recovery Rate × Assumed Average Order Value

Three observed AOV benchmarks were evaluated:

- Affected segment AOV: INR 585.28
- Unaffected segment AOV: INR 550.18
- Baseline city AOV: INR 566.69

### Recovery Scenarios

| Recovery assumption | Lower AOV scenario | Baseline AOV scenario | Higher AOV scenario |
|---|---:|---:|---:|
| 50% | 163,005 | 167,898 | 173,406 |
| 75% | 244,507 | 251,847 | 260,108 |
| 100% | 326,010 | 335,795 | 346,811 |

All amounts are in INR.

Under the baseline city AOV and full-recovery assumption, approximately 592.55 additional deliveries and INR 335,795 in GMV could potentially have been recovered.

This represents 84.76% of the observed weekly GMV decline under the stated assumptions.

These estimates are scenario-based opportunity estimates, not verified causal losses, statistical confidence intervals or guaranteed recoveries.

## 11. Root Cause Assessment

Evidence status: Strong observational evidence.

Likely root cause: A payment failure anomaly concentrated in Android application version 7.4.0 with UPI payments in Kolkata.

Technical cause verified: No.

The conclusion is supported by:

- Exact delivered-order reconciliation.
- Shapley decomposition identifying order success as the dominant accounting driver.
- Extreme payment failure concentration in one combined segment.
- Relatively normal failure rates in observational comparison groups.
- Consistent daily failure patterns.
- Broad restaurant and cuisine coverage.
- Recovery of aggregate payment performance when the affected segment disappeared.

The precise technical mechanism remains unknown.

## 12. Recommended Actions

### Immediate Incident Response

- Investigate application and payment gateway logs for the affected version.
- Review release deployment and rollback records.
- Examine UPI transaction error codes and payment provider responses.
- Evaluate disabling the affected payment flow or rolling back the release if technical investigation confirms the defect.
- Assess customer communication and safe payment retry options.

### Preventive Controls

- Monitor payment failure rates by city, platform, application version and payment method.
- Apply hierarchical benchmarks to newly introduced releases.
- Establish minimum-volume requirements for anomaly alerts.
- Introduce staged release rollouts and payment-flow regression tests.
- Monitor conversion and payment performance alongside advertising metrics.

### Business Reporting

- Display operational incidents alongside advertising performance.
- Avoid attributing all conversion deterioration to advertising effectiveness.
- Distinguish observed GMV declines, accounting contributions and scenario-based recoverable GMV.
- Validate incident-related exclusions or adjustments before using them in causal advertising analyses.

## 13. Limitations

- The analysis is observational.
- Historical benchmarks may not represent the true counterfactual.
- Payment failures are order-attempt records, not necessarily unique lost customers.
- Some failed payments may have been retried successfully.
- Not all excess failures would necessarily become delivered orders.
- Recovery estimates depend on assumed AOV and recovery rates.
- GMV does not measure profit or net revenue.
- Technical logs and release records are unavailable.
- Weather may still have contributed to the decline.
- The disappearance of the affected segment does not prove that a software patch resolved the incident.

## 14. Reproducibility

Analysis scripts:

- `analysis/rca/profile_anomaly.py`
- `analysis/rca/decompose_gmv.py`
- `analysis/rca/investigate_segments.py`
- `analysis/rca/alternative_explanations.py`
- `analysis/rca/estimate_incident_impact.py`

Validation tests:

- `tests/test_rca_profile.py`
- `tests/test_rca_decomposition.py`
- `tests/test_rca_segments.py`
- `tests/test_rca_alternatives.py`
- `tests/test_rca_impact.py`

Machine-readable incident summary:

- `outputs/rca_incident_summary.json`

Generated analytical outputs can be reproduced by executing the analysis scripts in sequence against the cleaned analytical database.

At the completion of this milestone, the project successfully passed 424 automated tests.

## 15. Final Conclusion

The Kolkata Week 21 GMV anomaly was primarily associated with deteriorating order completion rather than a substantial reduction in customer demand.

The concentration of payment failures in Android version 7.4.0 with UPI provides strong observational evidence of a release-specific payment incident.

The investigation quantifies the observed decline, identifies the leading suspect segment, evaluates competing explanations and estimates potential financial recovery while explicitly distinguishing observational evidence from verified technical causation.
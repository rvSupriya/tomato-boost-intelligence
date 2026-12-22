# Boost Incrementality: Causal Methodology

## Experimental Design

The staggered rollout of Boost provides a quasi-experimental setting for estimating the incremental effect of advertising availability.

The treatment group consists of Bengaluru, Chennai, Hyderabad and Pune, where Boost launched on June 1, 2026.

The comparison group consists of Ahmedabad, Delhi, Jaipur, Kolkata and Mumbai, where Boost launched on July 27, 2026.

The primary analysis uses Weeks 1–16:

- Pre-treatment period: April 6 to May 31.
- Treatment period: June 1 to July 26.
- Total observations: 1,008 city-days.
- Treated observations: 224 city-days.
- Untreated observations: 784 city-days.

Weeks 17–26 are excluded from the primary estimation because no untreated cities remain.

## Parallel Trends Assessment

Visual inspection indicates broadly similar pre-launch movements, with some temporary divergence between treatment and comparison cities.

A pre-treatment regression incorporating city fixed effects, date fixed effects, rainfall and festival indicators was estimated for both outcomes. Standard errors were clustered at the city level.

| Outcome | Daily differential trend | 95% confidence interval | p-value |
|---|---:|---:|---:|
| Delivered orders | 0.0242 | [-0.1922, 0.2406] | 0.8032 |
| GMV (INR) | 64.2434 | [-60.2103, 188.6971] | 0.2680 |

Neither outcome exhibits a statistically significant linear differential pre-treatment trend at the 5% significance level.

These results support proceeding with Difference-in-Differences as the primary estimation method, subject to additional robustness checks.

## Identification Limitations

- City rollout assignment was not confirmed to be randomized.
- Only nine independent city clusters are available.
- Failure to reject differential pre-trends does not prove parallel trends.
- Unobserved city-specific shocks may influence estimated treatment effects.
- The estimand represents the city-level effect of Boost availability, rather than the individual effect of purchasing advertising.
- Conventional attribution-based ROAS must not be interpreted as incremental ROAS.

Further analysis will include fixed-effects estimation, event-study diagnostics, uncertainty quantification and sensitivity checks.

## Adjusted Difference-in-Differences Results

The primary specification (M3) includes city fixed effects, date fixed effects, rainfall and festival indicators. The specification was selected before inspecting the regression results.

The primary comparison covers June 1 to July 26, 2026, with four early rollout cities and five not-yet-treated control cities.

| Metric | Primary estimate |
|---|---:|
| Incremental delivered orders | 2,195.60 |
| Order uplift | 2.1134% |
| Incremental GMV | INR 1,097,380.70 |
| GMV uplift | 1.8327% |
| Eligible advertising spend | INR 1,904,663.64 |
| Attributed GMV | INR 5,692,062.00 |
| Conventional ROAS | 2.9885x |
| Incremental ROAS | 0.5762x |

## Statistical Inference

| Outcome | Conventional 95% CI | Clustered p-value | Wild bootstrap p-value |
|---|---|---:|---:|
| Incremental orders | [397.41, 3993.80] | 0.022645 | 0.031250 |
| Incremental GMV | [-182344.07, 2377105.47] | 0.083380 | 0.078125 |

The conventional 95% confidence interval for incremental ROAS is [-0.0957, 1.2480].

Wild cluster bootstrap inference enumerates all 512 Rademacher sign combinations across nine city clusters under the restricted null model.

The order effect is statistically significant under both inference methods within the primary specification. The GMV effect is not statistically significant at the 5% level.

## Event Study

Week 8 is the omitted reference period. All eight post-launch coefficients are positive for both outcomes. None of the individual pre-launch or post-launch coefficients is statistically significant at the 5% level.

The confidence intervals are pointwise rather than simultaneous.

## Robustness and Sensitivity Analysis

### Leave-One-City-Out

All nine city exclusions preserve the positive direction of the estimated treatment effect for both outcomes.

Estimated daily order effects range from 7.9471 to 11.8874. Estimated daily GMV effects range from INR 3,210.09 to INR 6,199.09.

Statistical significance is sensitive to the excluded city.

### Placebo Launch

A placebo launch date of May 4, 2026, divides the untreated period into two equal four-week windows.

The placebo order effect is 1.8717 orders per city-day (p = 0.7077). The placebo GMV effect is INR 2,159.61 per city-day (p = 0.4930).

Neither placebo effect is statistically significant.

### Differential Trend Adjustment

Adding an early-group-specific linear trend reduces estimated incremental orders to 961.41 and incremental GMV to INR 366,961.52.

The resulting incremental ROAS is approximately 0.1927x.

Neither outcome remains statistically significant. The primary results are therefore sensitive to differential growth assumptions. The alternative trend specification may also absorb genuine dynamic treatment effects.

### Attribution Boundary

A total of 57 attributed orders representing INR 32,776 in GMV occur after the primary causal comparison period.

This represents 0.5758% of attributed GMV. Restricting attributed orders to the outcome period reduces conventional ROAS from 2.9885x to 2.9713x.

The attribution boundary does not materially explain the discrepancy between conventional and estimated incremental ROAS.

### Joint Pre-Trend Diagnostic

The joint test of seven pre-treatment event coefficients rejects the null for both outcomes under conventional clustered inference.

The order F-statistic is 14.8703 (p approximately 0.0005). The GMV F-statistic is 176.3605 (p below 0.0001).

These findings conflict with the non-significant linear pre-trend and individual event-study tests.

Inference is potentially unstable because the joint test uses seven restrictions with only nine city clusters. Nevertheless, the rejection constitutes a material identification concern and cannot be disregarded.

## Final Interpretation

The primary adjusted DiD model estimates an incremental ROAS of 0.5762x, compared with conventional attribution-based ROAS of 2.9885x.

The direction of estimated effects is consistently positive across the examined specifications and city exclusions. However, differential trend sensitivity, mixed pre-trend diagnostics, non-random rollout assignment and limited city clusters prevent a definitive causal conclusion.

The primary estimate should be presented as a provisional, assumption-dependent estimate rather than a proven causal return.

Conventional attribution measures orders associated with advertising clicks, not necessarily orders created by advertising.

The analysis estimates the city-level effect of Boost availability, not the causal effect of an individual restaurant purchasing advertisements.

## Business Recommendations

1. Avoid scaling advertising budgets solely on the basis of conventional attributed ROAS.
2. Conduct randomized geographic or restaurant-level holdout experiments.
3. Collect additional pre-treatment observations and increase the number of independent experimental units.
4. Monitor incremental delivered orders and GMV alongside conventional attribution metrics.
5. Obtain restaurant margin and platform commission data before making profitability claims.

## Limitations

- Non-randomized rollout assignment.
- Only nine independent city clusters.
- Mixed evidence regarding parallel trends.
- Sensitivity to differential growth assumptions.
- Approximate clustered and bootstrap inference.
- No restaurant-level randomized treatment assignment.
- GMV is not platform revenue or profit.
- No extrapolation beyond the primary rollout comparison period.
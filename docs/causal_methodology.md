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
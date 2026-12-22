# Advertising Attribution Findings

## Methodology

A deterministic 24-hour last-click attribution model was implemented using DuckDB ASOF JOIN. Attribution requires matching customer and restaurant identifiers, an eligible advertising click, a delivered order and a non-negative time difference of no more than 24 hours.

## Baseline Results

| Metric | Value |
|---|---:|
| Eligible clicks | 804508 |
| Converted clicks | 41988 |
| Attributed orders | 42014 |
| Distinct attributed customers | 34360 |
| Attributed restaurants | 411 |
| Attributed GMV (INR) | 24197007 |
| Eligible ad spend (INR) | 7770833.48 |
| Click conversion rate | 5.2191% |
| Conventional ROAS | 3.1138x |
| Mean attribution lag | 11.99 hours |
| Median attribution lag | 12 hours |

## Key Observations

1. Conventional ROAS is consistent with the sales team's reported approximate 3x return.
2. Approximately half of attributed orders occur between 12 and 24 hours after the matched click.
3. Attribution counts increase approximately proportionally with the attribution window.
4. The observed lag distribution motivates further investigation into coincidental attribution and advertising incrementality.
5. Excluding right-censored clicks increases conversion from 5.2191% to 5.2299%, indicating limited sensitivity to this observation-window boundary.

## Limitations

- Attributed GMV does not establish incremental GMV.
- The 24-hour attribution window is an analytical assumption.
- Restaurant advertising participation is self-selected.
- Missing customer identifiers prevent attribution for some delivered orders.
- Conventional ROAS uses gross delivered item value rather than platform revenue or profit.
- Causal analysis is required before concluding that advertising generated additional demand.
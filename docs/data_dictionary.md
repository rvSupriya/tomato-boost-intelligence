# Tomato Boost Intelligence: Data Dictionary

## Dataset Scope

- Observation period: April 6 to October 4, 2026.
- Currency: Indian Rupees (INR).
- Timezone: IST.
- Coverage: 9 cities, 1,080 restaurants and 411 campaigns.
- Dataset weeks: 26, beginning Monday, April 6, 2026.

## Analytical Models

| Table | Grain | Rows |
|---|---|---:|
| dim_restaurant | Restaurant | 1,080 |
| dim_city | City | 9 |
| dim_campaign | Campaign | 411 |
| dim_date | Date | 182 |
| dim_city_day | City and date | 1,638 |
| fact_orders | Order | 811,935 |
| fact_ad_clicks | Click | 804,876 |
| fact_ad_impressions | Campaign and date | 30,821 |
| fact_sessions | City, date, platform, app version | 4,920 |
| fact_attribution | Attributed order | 42,014 |
| fact_click_conversion | Eligible click | 804,508 |
| mart_campaign_daily | Campaign and date | 30,821 |
| mart_restaurant_daily | Restaurant and date | 196,560 |
| mart_city_daily | City and date | 1,638 |
| mart_city_platform_daily | City, date, platform, app version | 4,920 |

## Common Business Fields

| Field | Meaning |
|---|---|
| restaurant_id | Unique restaurant identifier |
| campaign_id | Unique advertising campaign identifier |
| customer_id | Customer identifier used internally for attribution |
| date_key | Date associated with the fact or mart grain |
| dataset_week | Sequential dataset week, from 1 to 26 |
| city | Canonical city name |
| cuisine | Restaurant cuisine category |
| platform | Application platform |
| app_version | Application version |
| launch_group | Early or late Boost rollout group |
| treatment | Binary indicator of Boost availability |
| is_post_launch | Whether the observation is on or after city launch |
| is_eligible | Whether an advertising event satisfies eligibility rules |
| ever_advertised | Whether a restaurant recorded an eligible click anywhere in the dataset |
| is_right_censored | Whether a click's full attribution window extends beyond the observation period |

## Metric Definitions

| Metric | Definition |
|---|---|
| GMV | Gross delivered item value before discounts, excluding delivery fees |
| Total orders | All deduplicated order attempts |
| AOV | GMV divided by delivered orders |
| Recorded ad spend | All recorded advertising click costs |
| Eligible ad spend | Advertising costs satisfying eligibility rules |
| CTR | Eligible clicks divided by eligible served impressions |
| Click conversion rate | Converted clicks divided by eligible clicks |
| Attributed GMV | Delivered GMV matched using 24-hour last-click attribution |
| Conventional ROAS | Attributed GMV divided by eligible spend |
| Session conversion rate | Delivered orders divided by aggregate sessions |
| Cancellation rate | Cancelled orders divided by total orders |
| Payment failure rate | Payment-failed orders divided by total orders |
| Incremental GMV | Estimated GMV caused by Boost availability |
| Incremental ROAS | Estimated incremental GMV divided by aligned eligible spend |

## Aggregation and Date Rules

- Calculate ratios using summed numerators and denominators.
- Return NULL when a denominator is zero.
- Recalculate distinct counts for the requested population.
- Order metrics use order dates.
- Advertising attribution metrics in daily marts use click dates.
- Do not sum attributed click costs from the order-grain attribution table.
- Aggregate facts to compatible grains before joining.

## Data Quality and Limitations

The analytical layer preserves recorded advertising events while separately identifying eligible activity. Orders are deduplicated and city aliases standardized.

The attribution model uses a 24-hour window, which is an analytical assumption rather than a confirmed business policy.

Advertising participation is self-selected. Conventional ROAS must not be interpreted as causal return.

All 4,920 city-date-platform-version segments have matching order and session records. This supports aggregate root cause analysis but does not establish individual session-to-order linkage.

Individual customer identifiers must not be exposed by public dashboards or the AI analyst.

Machine-readable metric definitions, relationships and business rules are maintained in the semantic directory.
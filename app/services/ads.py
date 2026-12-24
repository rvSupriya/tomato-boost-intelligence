import json

from app.config import (
    DATA_START_DATE,
    DATA_END_DATE,
    OUTPUT_DIR
)

from app.services.database import database_connection

from app.services.filters import build_dashboard_filters


def safe_ratio(numerator, denominator, multiplier=1):

    if not denominator:
        return None

    return float(numerator / denominator * multiplier)


def calculate_ad_metrics(row):

    spend = float(row[0] or 0)
    clicks = int(row[1] or 0)
    impressions = int(row[2] or 0)
    converted_clicks = int(row[3] or 0)
    attributed_orders = int(row[4] or 0)
    attributed_gmv = float(row[5] or 0)

    return {
        "eligible_spend_inr": spend,
        "eligible_clicks": clicks,
        "eligible_impressions": impressions,
        "converted_clicks": converted_clicks,
        "attributed_orders": attributed_orders,
        "attributed_gmv_inr": attributed_gmv,
        "ctr_pct": safe_ratio(
            clicks, impressions, 100
        ),
        "click_conversion_pct": safe_ratio(
            converted_clicks, clicks, 100
        ),
        "conventional_roas": safe_ratio(
            attributed_gmv, spend
        ),
        "average_cpc_inr": safe_ratio(
            spend, clicks
        )
    }


AD_AGGREGATIONS = """
    SUM(eligible_spend_inr),
    SUM(eligible_clicks),
    SUM(eligible_impressions),
    SUM(converted_clicks),
    SUM(attributed_orders),
    SUM(attributed_gmv_inr)
"""


def get_ads_overview(
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE,
    city=None,
    cuisine=None,
    objective=None
):

    campaign_where, campaign_params = (
        build_dashboard_filters(
            start_date=start_date,
            end_date=end_date,
            city=city,
            cuisine=cuisine,
            objective=objective,
            table="campaign"
        )
    )

    restaurant_where, restaurant_params = (
        build_dashboard_filters(
            start_date=start_date,
            end_date=end_date,
            city=city,
            cuisine=cuisine,
            table="restaurant"
        )
    )

    with database_connection() as con:

        ad_row = con.execute(
            """
            SELECT
            """ + AD_AGGREGATIONS + """
            FROM analytics.mart_campaign_daily
            """ + campaign_where,
            campaign_params
        ).fetchone()

        order_row = con.execute(
            """
            SELECT
                SUM(gmv_inr),
                SUM(total_orders),
                SUM(delivered_orders)

            FROM analytics.mart_restaurant_daily
            """ + restaurant_where,
            restaurant_params
        ).fetchone()

        advertisers = con.execute(
            """
            SELECT COUNT(DISTINCT restaurant_id)

            FROM analytics.mart_campaign_daily
            """ + campaign_where + """
            AND eligible_spend_inr > 0
            """,
            campaign_params
        ).fetchone()[0]

    metrics = calculate_ad_metrics(ad_row)

    metrics.update({
        "total_gmv_inr": float(order_row[0] or 0),
        "total_orders": int(order_row[1] or 0),
        "delivered_orders": int(order_row[2] or 0),
        "spending_advertisers": int(advertisers)
    })

    return {
        "filters": {
            "start_date": start_date,
            "end_date": end_date,
            "city": city,
            "cuisine": cuisine,
            "objective": objective
        },
        "metrics": metrics,
        "scope_notes": {
            "order_metrics": (
                "All restaurants matching date, city "
                "and cuisine filters."
            ),
            "advertising_metrics": (
                "Eligible advertising activity matching "
                "all selected filters."
            ),
            "objective_filter": (
                "Campaign objective filters advertising "
                "metrics only, not total restaurant GMV "
                "or order metrics."
            ),
            "attribution_date_basis": "Click date",
            "roas_definition": (
                "Attributed GMV divided by eligible "
                "advertising spend."
            )
        }
    }


def get_ads_breakdown(
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE,
    city=None,
    cuisine=None,
    objective=None,
    group_by="date"
):

    supported_groups = {
        "date": "date_key",
        "city": "city",
        "cuisine": "cuisine",
        "objective": "objective"
    }

    if group_by not in supported_groups:
        raise ValueError("Invalid breakdown dimension.")

    column = supported_groups[group_by]

    where, params = build_dashboard_filters(
        start_date=start_date,
        end_date=end_date,
        city=city,
        cuisine=cuisine,
        objective=objective,
        table="campaign"
    )

    query = """
        SELECT
            """ + column + """,
            """ + AD_AGGREGATIONS + """

        FROM analytics.mart_campaign_daily
        """ + where + """

        GROUP BY 1
        ORDER BY 1
    """

    with database_connection() as con:

        rows = con.execute(
            query,
            params
        ).fetchall()

    results = []

    for row in rows:

        item = {
            "group": str(row[0])
        }

        item.update(
            calculate_ad_metrics(row[1:])
        )

        results.append(item)

    return {
        "group_by": group_by,
        "count": len(results),
        "data": results
    }


def get_incrementality():

    path = OUTPUT_DIR / "incrementality_summary.json"

    if not path.exists():

        raise FileNotFoundError(
            "Incrementality results are unavailable."
        )

    with path.open("r", encoding="utf-8") as file:

        summary = json.load(file)

    return {
        "filterable": False,
        "scope_note": (
            "Fixed early-launch study. Dashboard filters "
            "do not change these estimates."
        ),
        "results": summary
    }

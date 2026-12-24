from app.config import (
    DATA_START_DATE,
    DATA_END_DATE
)

from app.services.database import database_connection

from app.services.filters import (
    validate_restaurant,
    build_dashboard_filters
)

from app.services.ads import (
    safe_ratio,
    calculate_ad_metrics,
    AD_AGGREGATIONS
)


def get_restaurant_profile(restaurant_id):

    validate_restaurant(restaurant_id)

    with database_connection() as con:

        row = con.execute("""
            SELECT
                restaurant_id,
                restaurant_name,
                city,
                cuisine,
                rating,
                avg_item_price_inr,
                onboarded_date

            FROM analytics.dim_restaurant

            WHERE restaurant_id = ?
        """, [restaurant_id]).fetchone()

    return {
        "restaurant_id": row[0],
        "restaurant_name": row[1],
        "city": row[2],
        "cuisine": row[3],
        "rating": float(row[4]) if row[4] is not None else None,
        "avg_item_price_inr": float(row[5]) if row[5] is not None else None,
        "onboarded_date": str(row[6])
    }


def calculate_restaurant_metrics(row):

    total_orders = int(row[0] or 0)
    delivered_orders = int(row[1] or 0)
    cancelled_orders = int(row[2] or 0)
    payment_failed_orders = int(row[3] or 0)
    gmv = float(row[4] or 0)

    return {
        "total_orders": total_orders,
        "delivered_orders": delivered_orders,
        "cancelled_orders": cancelled_orders,
        "payment_failed_orders": payment_failed_orders,
        "gmv_inr": gmv,
        "aov_inr": safe_ratio(
            gmv, delivered_orders
        ),
        "order_success_pct": safe_ratio(
            delivered_orders, total_orders, 100
        ),
        "cancellation_pct": safe_ratio(
            cancelled_orders, total_orders, 100
        ),
        "payment_failure_pct": safe_ratio(
            payment_failed_orders, total_orders, 100
        )
    }


ORDER_AGGREGATIONS = """
    SUM(total_orders),
    SUM(delivered_orders),
    SUM(cancelled_orders),
    SUM(payment_failed_orders),
    SUM(gmv_inr)
"""


def get_restaurant_overview(
    restaurant_id,
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE
):

    profile = get_restaurant_profile(
        restaurant_id
    )

    where, params = build_dashboard_filters(
        start_date=start_date,
        end_date=end_date,
        restaurant_id=restaurant_id,
        table="restaurant"
    )

    with database_connection() as con:

        order_row = con.execute(
            """
            SELECT
            """ + ORDER_AGGREGATIONS + """

            FROM analytics.mart_restaurant_daily
            """ + where,
            params
        ).fetchone()

        ad_row = con.execute(
            """
            SELECT
            """ + AD_AGGREGATIONS + """

            FROM analytics.mart_restaurant_daily
            """ + where,
            params
        ).fetchone()

        activity = con.execute(
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE is_onboarded
                ),

                COUNT(*) FILTER (
                    WHERE is_advertising_active
                )

            FROM analytics.mart_restaurant_daily
            """ + where,
            params
        ).fetchone()

    return {
        "restaurant": profile,
        "period": {
            "start_date": start_date,
            "end_date": end_date
        },
        "sales": calculate_restaurant_metrics(
            order_row
        ),
        "advertising": calculate_ad_metrics(
            ad_row
        ),
        "activity": {
            "onboarded_days": int(activity[0]),
            "advertising_days": int(activity[1])
        },
        "scope_notes": {
            "sales_date_basis": "Order date",
            "attribution_date_basis": "Click date",
            "incrementality": (
                "Restaurant-level causal effects "
                "have not been estimated."
            )
        }
    }


def get_restaurant_trends(
    restaurant_id,
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE
):

    where, params = build_dashboard_filters(
        start_date=start_date,
        end_date=end_date,
        restaurant_id=restaurant_id,
        table="restaurant"
    )

    with database_connection() as con:

        rows = con.execute(
            """
            SELECT
                date_key,
            """ + ORDER_AGGREGATIONS + """,
            """ + AD_AGGREGATIONS + """

            FROM analytics.mart_restaurant_daily
            """ + where + """

            GROUP BY date_key
            ORDER BY date_key
            """,
            params
        ).fetchall()

    results = []

    for row in rows:

        results.append({
            "date": str(row[0]),
            "sales": calculate_restaurant_metrics(
                row[1:6]
            ),
            "advertising": calculate_ad_metrics(
                row[6:]
            )
        })

    return {
        "restaurant_id": restaurant_id,
        "count": len(results),
        "data": results
    }


def get_restaurant_peers(
    restaurant_id,
    start_date=DATA_START_DATE,
    end_date=DATA_END_DATE
):

    profile = get_restaurant_profile(
        restaurant_id
    )

    where, params = build_dashboard_filters(
        start_date=start_date,
        end_date=end_date,
        city=profile["city"],
        cuisine=profile["cuisine"],
        table="restaurant"
    )

    query = """
        WITH peer_totals AS (

            SELECT
                restaurant_id,
                SUM(gmv_inr) AS gmv,
                SUM(delivered_orders) AS orders,
                SUM(eligible_spend_inr) AS spend,
                SUM(attributed_gmv_inr) AS attributed_gmv,
                COUNT(*) FILTER (
                    WHERE is_onboarded
                ) AS onboarded_days

            FROM analytics.mart_restaurant_daily
    """ + where + """

            AND restaurant_id <> ?

            GROUP BY restaurant_id

            HAVING COUNT(*) FILTER (
                WHERE is_onboarded
            ) > 0
        )

        SELECT
            COUNT(*),
            AVG(gmv),
            MEDIAN(gmv),
            AVG(orders),
            AVG(gmv / NULLIF(onboarded_days, 0)),
            COUNT(*) FILTER (WHERE spend > 0),
            SUM(attributed_gmv) FILTER (
                WHERE spend > 0
            ),
            SUM(spend) FILTER (
                WHERE spend > 0
            )

        FROM peer_totals
    """

    with database_connection() as con:

        row = con.execute(
            query,
            params + [restaurant_id]
        ).fetchone()

    overview = get_restaurant_overview(
        restaurant_id,
        start_date,
        end_date
    )

    restaurant_daily_gmv = safe_ratio(
        overview["sales"]["gmv_inr"],
        overview["activity"]["onboarded_days"]
    )

    peer_daily_gmv = (
        float(row[4])
        if row[4] is not None
        else None
    )

    difference_pct = None

    if (
        restaurant_daily_gmv is not None
        and peer_daily_gmv is not None
        and peer_daily_gmv > 0
    ):

        difference_pct = (
            (restaurant_daily_gmv - peer_daily_gmv)
            / peer_daily_gmv
            * 100
        )

    return {
        "restaurant_id": restaurant_id,
        "peer_definition": {
            "city": profile["city"],
            "cuisine": profile["cuisine"],
            "excludes_selected_restaurant": True
        },
        "peer_count": int(row[0]),
        "peer_metrics": {
            "average_gmv_inr": (
                float(row[1])
                if row[1] is not None else None
            ),
            "median_gmv_inr": (
                float(row[2])
                if row[2] is not None else None
            ),
            "average_delivered_orders": (
                float(row[3])
                if row[3] is not None else None
            ),
            "average_daily_gmv_inr": peer_daily_gmv,
            "spending_advertisers": int(row[5]),
            "pooled_conventional_roas": safe_ratio(
                float(row[6] or 0),
                float(row[7] or 0)
            )
        },
        "comparison": {
            "restaurant_daily_gmv_inr": (
                restaurant_daily_gmv
            ),
            "peer_daily_gmv_inr": peer_daily_gmv,
            "daily_gmv_difference_pct": difference_pct
        },
        "interpretation": (
            "Descriptive peer comparison. Differences "
            "do not establish causal advertising effects."
        )
    }
def get_restaurant_options():

    with database_connection() as con:

        rows = con.execute("""
            SELECT
                restaurant_id,
                restaurant_name,
                city,
                cuisine

            FROM analytics.dim_restaurant

            ORDER BY city, restaurant_name, restaurant_id
        """).fetchall()

    return {
        "count": len(rows),
        "data": [
            {
                "restaurant_id": row[0],
                "restaurant_name": row[1],
                "city": row[2],
                "cuisine": row[3]
            }
            for row in rows
        ]
    }
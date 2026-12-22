import pytest


# -----------------------------------
# 1. Expected row counts
# -----------------------------------

@pytest.mark.parametrize(
    "table,expected",
    [
        ("stg_restaurants", 1080),
        ("stg_cities", 9),
        ("stg_city_aliases", 13),
        ("stg_orders_normalized", 813135),
        ("stg_orders", 811935),
        ("stg_campaigns", 411),
        ("stg_ad_clicks", 804876),
        ("stg_ad_impressions", 30821),
        ("stg_sessions", 4920),
        ("stg_calendar", 1638),
    ]
)
def test_row_count(con, table, expected):

    actual = con.execute(
        f"SELECT COUNT(*) FROM staging.{table}"
    ).fetchone()[0]

    assert actual == expected


# -----------------------------------
# 2. Primary and composite keys
# -----------------------------------

@pytest.mark.parametrize(
    "table,keys",
    [
        ("stg_restaurants", ["restaurant_id"]),
        ("stg_cities", ["city"]),
        ("stg_city_aliases", ["source_city"]),
        ("stg_orders", ["order_id"]),
        ("stg_campaigns", ["campaign_id"]),
        ("stg_ad_clicks", ["click_id"]),
        (
            "stg_ad_impressions",
            ["campaign_id", "impression_date"]
        ),
        (
            "stg_sessions",
            [
                "city",
                "session_date",
                "platform",
                "app_version"
            ]
        ),
        (
            "stg_calendar",
            ["city", "calendar_date"]
        ),
    ]
)
def test_unique_keys(con, table, keys):

    key_columns = ", ".join(keys)

    duplicates = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_columns}
            FROM staging.{table}
            GROUP BY {key_columns}
            HAVING COUNT(*) > 1
        ) duplicate_keys
    """).fetchone()[0]

    assert duplicates == 0


@pytest.mark.parametrize(
    "table,keys",
    [
        ("stg_restaurants", ["restaurant_id"]),
        ("stg_cities", ["city"]),
        ("stg_city_aliases", ["source_city"]),
        ("stg_orders", ["order_id"]),
        ("stg_campaigns", ["campaign_id"]),
        ("stg_ad_clicks", ["click_id"]),
        (
            "stg_ad_impressions",
            ["campaign_id", "impression_date"]
        ),
        (
            "stg_sessions",
            [
                "city",
                "session_date",
                "platform",
                "app_version"
            ]
        ),
        (
            "stg_calendar",
            ["city", "calendar_date"]
        ),
    ]
)
def test_not_null_keys(con, table, keys):

    condition = " OR ".join(
        f"{key} IS NULL" for key in keys
    )

    missing = con.execute(f"""
        SELECT COUNT(*)
        FROM staging.{table}
        WHERE {condition}
    """).fetchone()[0]

    assert missing == 0


# -----------------------------------
# 3. Referential integrity
# -----------------------------------

@pytest.mark.parametrize(
    "child,parent,key",
    [
        (
            "stg_orders",
            "stg_restaurants",
            "restaurant_id"
        ),
        (
            "stg_campaigns",
            "stg_restaurants",
            "restaurant_id"
        ),
        (
            "stg_ad_clicks",
            "stg_campaigns",
            "campaign_id"
        ),
        (
            "stg_ad_clicks",
            "stg_restaurants",
            "restaurant_id"
        ),
        (
            "stg_ad_impressions",
            "stg_campaigns",
            "campaign_id"
        ),
        (
            "stg_restaurants",
            "stg_cities",
            "city"
        ),
        (
            "stg_sessions",
            "stg_cities",
            "city"
        ),
        (
            "stg_calendar",
            "stg_cities",
            "city"
        ),
    ]
)
def test_relationships(con, child, parent, key):

    orphans = con.execute(f"""
        SELECT COUNT(*)
        FROM staging.{child} c

        LEFT JOIN staging.{parent} p
            ON c.{key} = p.{key}

        WHERE p.{key} IS NULL
    """).fetchone()[0]

    assert orphans == 0


# -----------------------------------
# 4. Business integrity rules
# -----------------------------------

@pytest.mark.parametrize(
    "table,condition",
    [
        (
            "stg_orders",
            "status IS NULL OR status NOT IN "
            "('delivered', 'cancelled', 'payment_failed')"
        ),
        (
            "stg_orders",
            "items_value_inr IS NULL "
            "OR items_value_inr < 0"
        ),
        (
            "stg_orders",
            "delivery_fee_inr IS NULL "
            "OR delivery_fee_inr < 0"
        ),
        (
            "stg_orders",
            "discount_inr IS NULL "
            "OR discount_inr < 0"
        ),
        (
            "stg_campaigns",
            "is_valid_date_range IS NOT TRUE "
            "OR is_valid_pricing IS NOT TRUE"
        ),
        (
            "stg_ad_clicks",
            "is_valid_cost IS NOT TRUE"
        ),
        (
            "stg_ad_clicks",
            "has_matching_restaurant IS NOT TRUE"
        ),
        (
            "stg_ad_impressions",
            "is_valid_impression_count IS NOT TRUE"
        ),
        (
            "stg_sessions",
            "is_valid_session_count IS NOT TRUE"
        ),
        (
            "stg_calendar",
            "rain_mm IS NULL OR rain_mm < 0"
        ),
        (
            "stg_calendar",
            "is_festival IS NULL OR "
            "(is_festival AND festival_name IS NULL)"
        ),
        (
            "stg_orders_normalized",
            "is_city_valid IS NOT TRUE"
        ),
    ]
)
def test_business_rules(con, table, condition):

    invalid = con.execute(f"""
        SELECT COUNT(*)
        FROM staging.{table}
        WHERE {condition}
    """).fetchone()[0]

    assert invalid == 0


# -----------------------------------
# 5. Advertising eligibility
# -----------------------------------

@pytest.mark.parametrize(
    "table,date_column",
    [
        ("stg_ad_clicks", "click_date"),
        (
            "stg_ad_impressions",
            "impression_date"
        ),
    ]
)
def test_eligible_ad_dates(
    con, table, date_column
):

    violations = con.execute(f"""
        SELECT COUNT(*)
        FROM staging.{table}

        WHERE is_eligible
          AND (
              {date_column} IS NULL
              OR campaign_start_date IS NULL
              OR campaign_end_date IS NULL
              OR launch_date IS NULL
              OR {date_column} < campaign_start_date
              OR {date_column} > campaign_end_date
              OR {date_column} < launch_date
          )
    """).fetchone()[0]

    assert violations == 0


# -----------------------------------
# 6. Financial reconciliation
# -----------------------------------

def test_ad_spend_reconciliation(con):

    recorded, eligible, excluded = con.execute("""
        SELECT
            SUM(recorded_spend_inr),
            SUM(eligible_spend_inr),
            SUM(excluded_spend_inr)

        FROM staging.stg_ad_clicks
    """).fetchone()

    assert recorded == eligible + excluded

    raw_spend = con.execute("""
        SELECT SUM(
            CAST(cost_inr AS DECIMAL(12, 2))
        )
        FROM raw.ad_clicks
    """).fetchone()[0]

    assert recorded == raw_spend


def test_impression_reconciliation(con):

    recorded, eligible, excluded = con.execute("""
        SELECT
            SUM(recorded_impressions),
            SUM(eligible_impressions),
            SUM(excluded_impressions)

        FROM staging.stg_ad_impressions
    """).fetchone()

    assert recorded == eligible + excluded

    raw_impressions = con.execute("""
        SELECT SUM(impressions)
        FROM raw.ad_impressions
    """).fetchone()[0]

    assert recorded == raw_impressions


def test_session_reconciliation(con):

    difference = con.execute("""
        SELECT
            (SELECT SUM(sessions)
             FROM raw.sessions)
            -
            (SELECT SUM(sessions)
             FROM staging.stg_sessions)
    """).fetchone()[0]

    assert difference == 0


def test_order_reconciliation(con):

    removed = con.execute("""
        SELECT
            (SELECT COUNT(*) FROM raw.orders)
            -
            (SELECT COUNT(*)
             FROM staging.stg_orders)
    """).fetchone()[0]

    assert removed == 1200


def test_cleaned_gmv(con):

    gmv = con.execute("""
        SELECT SUM(delivered_gmv_inr)
        FROM staging.stg_orders
    """).fetchone()[0]

    assert gmv == 440228493


# -----------------------------------
# 7. Attribution candidate integrity
# -----------------------------------

def test_order_attribution_candidates(con):

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM staging.stg_orders

        WHERE is_attribution_candidate
          AND (
              customer_id IS NULL
              OR status IS DISTINCT FROM 'delivered'
          )
    """).fetchone()[0]

    assert invalid == 0


def test_click_attribution_candidates(con):

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM staging.stg_ad_clicks

        WHERE is_attribution_candidate
          AND (
              customer_id IS NULL
              OR is_eligible IS NOT TRUE
          )
    """).fetchone()[0]

    assert invalid == 0


# -----------------------------------
# 8. Canonical city consistency
# -----------------------------------

def test_order_city_consistency(con):

    mismatches = con.execute("""
        SELECT COUNT(*)
        FROM staging.stg_orders o

        JOIN staging.stg_restaurants r
            ON o.restaurant_id = r.restaurant_id

        WHERE o.city IS DISTINCT FROM r.city
    """).fetchone()[0]

    assert mismatches == 0

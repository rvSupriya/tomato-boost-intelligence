import pytest


@pytest.mark.parametrize(
    "table,keys,expected",
    [
        ("dim_restaurant", ["restaurant_id"], 1080),
        ("dim_city", ["city"], 9),
        ("dim_campaign", ["campaign_id"], 411),
        ("dim_date", ["date_key"], 182),
        ("dim_city_day", ["city", "date_key"], 1638),
    ]
)
def test_dimension_grain(con, table, keys, expected):

    key_columns = ", ".join(keys)

    null_condition = " OR ".join(
        f"{key} IS NULL" for key in keys
    )

    total = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
    """).fetchone()[0]

    duplicates = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT {key_columns}
            FROM analytics.{table}
            GROUP BY {key_columns}
            HAVING COUNT(*) > 1
        ) duplicate_keys
    """).fetchone()[0]

    missing = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{table}
        WHERE {null_condition}
    """).fetchone()[0]

    assert total == expected
    assert duplicates == 0
    assert missing == 0


@pytest.mark.parametrize(
    "child,parent,key",
    [
        ("dim_restaurant", "dim_city", "city"),
        ("dim_campaign", "dim_restaurant", "restaurant_id"),
        ("dim_campaign", "dim_city", "city"),
        ("dim_city_day", "dim_city", "city"),
        ("dim_city_day", "dim_date", "date_key"),
    ]
)
def test_dimension_relationships(
    con, child, parent, key
):

    orphans = con.execute(f"""
        SELECT COUNT(*)
        FROM analytics.{child} c

        LEFT JOIN analytics.{parent} p
            ON c.{key} = p.{key}

        WHERE p.{key} IS NULL
    """).fetchone()[0]

    assert orphans == 0


def test_launch_group_distribution(con):

    groups = dict(con.execute("""
        SELECT
            launch_group,
            COUNT(*)

        FROM analytics.dim_city
        GROUP BY launch_group
    """).fetchall())

    assert groups == {
        "early": 4,
        "late": 5
    }


def test_treatment_status(con):

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM analytics.dim_city_day

        WHERE is_post_launch IS DISTINCT FROM
            (date_key >= launch_date)
    """).fetchone()[0]

    assert invalid == 0


def test_treatment_day_counts(con):

    groups = dict(con.execute("""
        SELECT
            launch_group,
            COUNT(*)

        FROM analytics.dim_city_day

        WHERE is_post_launch

        GROUP BY launch_group
    """).fetchall())

    assert groups == {
        "early": 504,
        "late": 350
    }


def test_complete_city_date_coverage(con):

    missing = con.execute("""
        SELECT COUNT(*)

        FROM analytics.dim_city c

        CROSS JOIN analytics.dim_date d

        LEFT JOIN analytics.dim_city_day cd
            ON c.city = cd.city
            AND d.date_key = cd.date_key

        WHERE cd.city IS NULL
    """).fetchone()[0]

    assert missing == 0

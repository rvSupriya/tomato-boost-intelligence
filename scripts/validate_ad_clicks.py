from db import get_connection


def validate_ad_clicks():

    con = get_connection(read_only=True)

    try:

        print("CAMPAIGN VALIDATION")
        print("=" * 60)

        campaigns = con.execute("""
            SELECT
                COUNT(*) AS total_campaigns,

                COUNT(DISTINCT campaign_id)
                    AS unique_campaigns,

                COUNT(*) FILTER (
                    WHERE is_valid_date_range
                        IS NOT TRUE
                ) AS invalid_dates,

                COUNT(*) FILTER (
                    WHERE is_valid_pricing
                        IS NOT TRUE
                ) AS invalid_pricing,

                COUNT(*) FILTER (
                    WHERE has_valid_restaurant
                        IS NOT TRUE
                ) AS orphan_campaigns,

                COUNT(*) FILTER (
                    WHERE launch_date IS NULL
                ) AS missing_launch_dates

            FROM staging.stg_campaigns
        """).df()

        print(campaigns.to_string(index=False))

        print("\nCLICK ELIGIBILITY SUMMARY")

        clicks = con.execute("""
            SELECT
                COUNT(*) AS total_clicks,

                COUNT(DISTINCT click_id)
                    AS unique_clicks,

                COUNT(*) FILTER (
                    WHERE is_eligible
                ) AS eligible_clicks,

                COUNT(*) FILTER (
                    WHERE NOT is_eligible
                ) AS excluded_clicks,

                COUNT(*) FILTER (
                    WHERE NOT is_within_campaign
                ) AS outside_campaign,

                COUNT(*) FILTER (
                    WHERE NOT is_post_launch
                ) AS prelaunch_clicks,

                COUNT(*) FILTER (
                    WHERE NOT is_within_campaign
                      AND NOT is_post_launch
                ) AS overlapping_violations,

                COUNT(*) FILTER (
                    WHERE is_attribution_candidate
                ) AS attribution_candidates

            FROM staging.stg_ad_clicks
        """).df()

        print(clicks.to_string(index=False))

        print("\nEXCLUSION BREAKDOWN")

        exclusions = con.execute("""
            SELECT
                exclusion_reason,
                COUNT(*) AS clicks,
                SUM(recorded_spend_inr) AS spend_inr

            FROM staging.stg_ad_clicks

            WHERE NOT is_eligible

            GROUP BY exclusion_reason
            ORDER BY clicks DESC
        """).df()

        print(exclusions.to_string(index=False))

        print("\nAD SPEND RECONCILIATION")

        spend = con.execute("""
            SELECT
                SUM(recorded_spend_inr)
                    AS recorded_spend,

                SUM(eligible_spend_inr)
                    AS eligible_spend,

                SUM(excluded_spend_inr)
                    AS excluded_spend,

                SUM(recorded_spend_inr)
                - SUM(eligible_spend_inr)
                - SUM(excluded_spend_inr)
                    AS reconciliation_difference,

                (
                    SELECT SUM(
                        CAST(cost_inr AS DECIMAL(12, 2))
                    )
                    FROM raw.ad_clicks
                ) - SUM(recorded_spend_inr)
                    AS source_difference

            FROM staging.stg_ad_clicks
        """).df()

        print(spend.to_string(index=False))

        print("\nAUTOMATED VALIDATION TESTS")
        print("=" * 60)

        c = campaigns.iloc[0]
        a = clicks.iloc[0]
        s = spend.iloc[0]

        tests = {

            "Expected campaign count":
                c["total_campaigns"] == 411,

            "Unique campaign IDs":
                c["unique_campaigns"]
                == c["total_campaigns"],

            "Valid campaign configuration":
                c["invalid_dates"] == 0
                and c["invalid_pricing"] == 0,

            "Valid campaign relationships":
                c["orphan_campaigns"] == 0
                and c["missing_launch_dates"] == 0,

            "All raw clicks preserved":
                a["total_clicks"] == 804876,

            "Unique click IDs":
                a["unique_clicks"]
                == a["total_clicks"],

            "Campaign date violations confirmed":
                a["outside_campaign"] == 368,

            "Prelaunch violations confirmed":
                a["prelaunch_clicks"] == 36,

            "No double-counting of violations":
                a["excluded_clicks"]
                == (
                    a["outside_campaign"]
                    + a["prelaunch_clicks"]
                    - a["overlapping_violations"]
                ),

            "Click count reconciliation":
                a["total_clicks"]
                == (
                    a["eligible_clicks"]
                    + a["excluded_clicks"]
                ),

            "Spend reconciliation":
                s["reconciliation_difference"] == 0,

            "Source spend preserved":
                s["source_difference"] == 0

        }

        failed = []

        for name, passed in tests.items():

            print(
                f"{'PASS' if passed else 'FAIL'}: {name}"
            )

            if not passed:
                failed.append(name)

        if failed:
            raise AssertionError(
                f"Failed tests: {failed}"
            )

        print("\nAll advertising validation tests passed.")

    finally:
        con.close()


if __name__ == "__main__":
    validate_ad_clicks()

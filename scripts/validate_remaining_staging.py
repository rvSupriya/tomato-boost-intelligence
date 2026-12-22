from db import get_connection


def validate_remaining_staging():

    con = get_connection(read_only=True)

    try:

        print("IMPRESSION VALIDATION")
        print("=" * 60)

        impressions = con.execute("""
            SELECT
                COUNT(*) AS total_rows,

                COUNT(DISTINCT (
                    campaign_id,
                    impression_date
                )) AS unique_grain,

                COUNT(*) FILTER (
                    WHERE is_eligible
                ) AS eligible_rows,

                COUNT(*) FILTER (
                    WHERE NOT is_eligible
                ) AS excluded_rows,

                COUNT(*) FILTER (
                    WHERE NOT is_within_campaign
                ) AS outside_campaign,

                COUNT(*) FILTER (
                    WHERE NOT is_post_launch
                ) AS prelaunch_rows,

                COUNT(*) FILTER (
                    WHERE NOT is_within_campaign
                      AND NOT is_post_launch
                ) AS overlapping_violations,

                COUNT(*) FILTER (
                    WHERE NOT has_valid_campaign
                ) AS orphan_rows,

                COUNT(*) FILTER (
                    WHERE NOT is_valid_impression_count
                ) AS invalid_counts,

                SUM(recorded_impressions)
                    AS recorded_impressions,

                SUM(eligible_impressions)
                    AS eligible_impressions,

                SUM(excluded_impressions)
                    AS excluded_impressions

            FROM staging.stg_ad_impressions
        """).df()

        print(impressions.to_string(index=False))

        print("\nIMPRESSION EXCLUSION BREAKDOWN")

        print(con.execute("""
            SELECT
                exclusion_reason,
                COUNT(*) AS affected_rows,
                SUM(impressions) AS impressions

            FROM staging.stg_ad_impressions

            WHERE NOT is_eligible

            GROUP BY exclusion_reason
        """).df().to_string(index=False))

        print("\nSESSION VALIDATION")
        print("=" * 60)

        sessions = con.execute("""
            SELECT
                COUNT(*) AS total_rows,

                COUNT(DISTINCT (
                    city,
                    session_date,
                    platform,
                    app_version
                )) AS unique_grain,

                COUNT(*) FILTER (
                    WHERE is_city_valid IS NOT TRUE
                ) AS invalid_cities,

                COUNT(*) FILTER (
                    WHERE is_valid_session_count
                        IS NOT TRUE
                ) AS invalid_counts,

                SUM(sessions) AS total_sessions

            FROM staging.stg_sessions
        """).df()

        print(sessions.to_string(index=False))

        print("\nCALENDAR VALIDATION")
        print("=" * 60)

        calendar = con.execute("""
            SELECT
                COUNT(*) AS total_rows,

                COUNT(DISTINCT (
                    city,
                    calendar_date
                )) AS unique_grain,

                COUNT(DISTINCT city)
                    AS unique_cities,

                COUNT(DISTINCT calendar_date)
                    AS unique_dates,

                COUNT(DISTINCT dataset_week)
                    AS unique_weeks,

                MIN(calendar_date) AS first_date,

                MAX(calendar_date) AS last_date,

                COUNT(*) FILTER (
                    WHERE is_city_valid IS NOT TRUE
                ) AS invalid_cities,

                COUNT(*) FILTER (
                    WHERE rain_mm IS NULL
                       OR rain_mm < 0
                ) AS invalid_rainfall,

                COUNT(*) FILTER (
                    WHERE is_festival
                      AND festival_name IS NULL
                ) AS missing_festival_names,

                COUNT(*) FILTER (
                    WHERE NOT is_festival
                      AND festival_name IS NULL
                ) AS intentional_nulls

            FROM staging.stg_calendar
        """).df()

        print(calendar.to_string(index=False))

        print("\nSOURCE RECONCILIATION")

        reconciliation = con.execute("""
            SELECT
                (
                    SELECT SUM(impressions)
                    FROM raw.ad_impressions
                ) - (
                    SELECT SUM(recorded_impressions)
                    FROM staging.stg_ad_impressions
                ) AS impression_difference,

                (
                    SELECT SUM(sessions)
                    FROM raw.sessions
                ) - (
                    SELECT SUM(sessions)
                    FROM staging.stg_sessions
                ) AS session_difference
        """).df()

        print(reconciliation.to_string(index=False))

        i = impressions.iloc[0]
        s = sessions.iloc[0]
        c = calendar.iloc[0]
        r = reconciliation.iloc[0]

        tests = {

            "All impression rows preserved":
                i["total_rows"] == 30821,

            "Unique impression grain":
                i["total_rows"] == i["unique_grain"],

            "No orphan impression campaigns":
                i["orphan_rows"] == 0,

            "Valid impression counts":
                i["invalid_counts"] == 0,

            "Campaign violations confirmed":
                i["outside_campaign"] == 271,

            "Prelaunch violations confirmed":
                i["prelaunch_rows"] == 25,

            "No double-counting of violations":
                i["excluded_rows"] == (
                    i["outside_campaign"]
                    + i["prelaunch_rows"]
                    - i["overlapping_violations"]
                ),

            "Impression row reconciliation":
                i["total_rows"] == (
                    i["eligible_rows"]
                    + i["excluded_rows"]
                ),

            "Impression volume reconciliation":
                i["recorded_impressions"] == (
                    i["eligible_impressions"]
                    + i["excluded_impressions"]
                ),

            "All session rows preserved":
                s["total_rows"] == 4920,

            "Unique session grain":
                s["total_rows"] == s["unique_grain"],

            "Valid session data":
                s["invalid_cities"] == 0
                and s["invalid_counts"] == 0,

            "All calendar rows preserved":
                c["total_rows"] == 1638,

            "Unique calendar grain":
                c["total_rows"] == c["unique_grain"],

            "Complete calendar coverage":
                c["unique_cities"] == 9
                and c["unique_dates"] == 182
                and c["unique_weeks"] == 26,

            "Valid calendar data":
                c["invalid_cities"] == 0
                and c["invalid_rainfall"] == 0,

            "Festival names preserved correctly":
                c["missing_festival_names"] == 0
                and c["intentional_nulls"] == 1618,

            "Source totals preserved":
                r["impression_difference"] == 0
                and r["session_difference"] == 0

        }

        print("\nAUTOMATED VALIDATION TESTS")
        print("=" * 60)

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

        print(
            "\nAll remaining staging validation "
            "tests passed."
        )

    finally:
        con.close()


if __name__ == "__main__":
    validate_remaining_staging()

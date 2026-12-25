import hashlib
import json
import zipfile

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]

DEPLOYMENT_DIR = ROOT_DIR / "deployment"

BUNDLE_PATH = (
    DEPLOYMENT_DIR / "tomato_production_bundle.zip"
)

MANIFEST_PATH = (
    DEPLOYMENT_DIR / "production_manifest.json"
)


REQUIRED_FILES = [

    "data/processed/tomato_serving.duckdb",

    "outputs/incrementality_summary.json",

    "outputs/rca_incident_summary.json",

    "outputs/rca_daily_metrics.csv",

    "outputs/rca_city_comparison.csv",

    "outputs/rca_metric_comparison.csv",

    "outputs/rca_decomposition_level_2.csv",

    "outputs/rca_segment_daily.csv",

    "outputs/rca_payment_controls.csv",

    "outputs/rca_impact_scenarios.csv"

]


def calculate_sha256(file_path):

    checksum = hashlib.sha256()

    with file_path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            checksum.update(chunk)

    return checksum.hexdigest()


def validate_required_files():

    missing = []

    for relative_path in REQUIRED_FILES:

        file_path = ROOT_DIR / relative_path

        if (
            not file_path.is_file()
            or file_path.stat().st_size == 0
        ):

            missing.append(relative_path)

    if missing:

        raise RuntimeError(
            "Missing or empty production files:\n"
            + "\n".join(missing)
        )


def build_bundle():

    validate_required_files()

    DEPLOYMENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    manifest = {
        "application": "Tomato Boost Intelligence",
        "bundle_version": "1.0.0",
        "file_count": len(REQUIRED_FILES),
        "files": []
    }

    total_bytes = 0

    print("\nPRODUCTION FILES")
    print("-" * 65)

    with zipfile.ZipFile(
        BUNDLE_PATH,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=6
    ) as archive:

        for relative_path in REQUIRED_FILES:

            file_path = ROOT_DIR / relative_path

            size = file_path.stat().st_size

            checksum = calculate_sha256(
                file_path
            )

            archive.write(
                file_path,
                arcname=relative_path
            )

            manifest["files"].append({
                "path": relative_path,
                "size_bytes": size,
                "sha256": checksum
            })

            total_bytes += size

            print(
                f"{relative_path}: "
                f"{size / 1024:.2f} KB"
            )

        manifest["total_uncompressed_bytes"] = (
            total_bytes
        )

        archive.writestr(
            "production_manifest.json",
            json.dumps(manifest, indent=4)
        )

    with MANIFEST_PATH.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4
        )

    verify_bundle(manifest)

    compressed_size = (
        BUNDLE_PATH.stat().st_size
    )

    print("\nBUNDLE SUMMARY")
    print("-" * 65)

    print(
        f"Runtime files: {len(REQUIRED_FILES)}"
    )

    print(
        f"Uncompressed size: "
        f"{total_bytes / (1024 ** 2):.2f} MB"
    )

    print(
        f"Compressed size: "
        f"{compressed_size / (1024 ** 2):.2f} MB"
    )

    print(f"Bundle path: {BUNDLE_PATH}")

    print(
        f"Bundle SHA-256: "
        f"{calculate_sha256(BUNDLE_PATH)}"
    )

    print("\nPRODUCTION_BUNDLE_OK")


def verify_bundle(manifest):

    expected_files = set(REQUIRED_FILES)

    expected_files.add(
        "production_manifest.json"
    )

    with zipfile.ZipFile(
        BUNDLE_PATH,
        mode="r"
    ) as archive:

        actual_files = archive.namelist()

        if (
            set(actual_files) != expected_files
            or len(actual_files) != len(expected_files)
        ):

            raise RuntimeError(
                "Unexpected bundle contents."
            )

        if archive.testzip() is not None:

            raise RuntimeError(
                "ZIP integrity verification failed."
            )

        for entry in manifest["files"]:

            checksum = hashlib.sha256()

            with archive.open(
                entry["path"]
            ) as file:

                for chunk in iter(
                    lambda: file.read(1024 * 1024),
                    b""
                ):

                    checksum.update(chunk)

            if (
                checksum.hexdigest()
                != entry["sha256"]
            ):

                raise RuntimeError(
                    "Checksum mismatch: "
                    + entry["path"]
                )

    print("\nBundle integrity verification passed.")


if __name__ == "__main__":

    build_bundle()

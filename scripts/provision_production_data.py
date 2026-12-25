import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile

from pathlib import Path

from build_production_bundle import REQUIRED_FILES


ROOT_DIR = Path(__file__).resolve().parents[1]

DEFAULT_BUNDLE_PATH = (
    ROOT_DIR
    / "deployment"
    / "tomato_production_bundle.zip"
)

MANIFEST_NAME = "production_manifest.json"

MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024


def calculate_sha256(file_path):

    checksum = hashlib.sha256()

    with file_path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            checksum.update(chunk)

    return checksum.hexdigest()


def validate_archive(archive):

    expected_files = set(REQUIRED_FILES)

    expected_files.add(MANIFEST_NAME)

    actual_files = archive.namelist()

    if (
        set(actual_files) != expected_files
        or len(actual_files) != len(expected_files)
    ):

        raise RuntimeError(
            "Bundle contains missing, duplicate "
            "or unexpected files."
        )

    total_size = sum(
        item.file_size
        for item in archive.infolist()
    )

    if total_size > MAX_UNCOMPRESSED_BYTES:

        raise RuntimeError(
            "Bundle exceeds maximum allowed size."
        )

    if archive.testzip() is not None:

        raise RuntimeError(
            "Bundle integrity check failed."
        )

    manifest = json.loads(
        archive.read(MANIFEST_NAME)
    )

    if manifest.get("bundle_version") != "1.0.0":

        raise RuntimeError(
            "Unsupported bundle version."
        )

    entries = manifest.get("files", [])

    paths = [
        entry["path"]
        for entry in entries
    ]

    if (
        set(paths) != set(REQUIRED_FILES)
        or len(paths) != len(REQUIRED_FILES)
        or manifest.get("file_count")
            != len(REQUIRED_FILES)
    ):

        raise RuntimeError(
            "Manifest does not match required files."
        )

    return entries


def provision_data(bundle_path, target_dir):

    bundle_path = Path(bundle_path).resolve()

    target_dir = Path(target_dir).resolve()

    if not bundle_path.is_file():

        raise RuntimeError(
            f"Production bundle not found: "
            f"{bundle_path}"
        )

    target_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nVALIDATING PRODUCTION BUNDLE")
    print("-" * 60)

    with zipfile.ZipFile(
        bundle_path,
        mode="r"
    ) as archive:

        entries = validate_archive(archive)

        with tempfile.TemporaryDirectory(
            prefix="tomato_provision_",
            dir=str(target_dir)
        ) as temp_directory:

            staging_dir = Path(temp_directory)

            # Validate every file before installation.

            for entry in entries:

                relative_path = entry["path"]

                staged_file = (
                    staging_dir / relative_path
                )

                staged_file.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                with archive.open(
                    relative_path
                ) as source:

                    with staged_file.open(
                        "wb"
                    ) as destination:

                        shutil.copyfileobj(
                            source,
                            destination
                        )

                actual_size = (
                    staged_file.stat().st_size
                )

                if (
                    actual_size == 0
                    or actual_size
                    != entry["size_bytes"]
                ):

                    raise RuntimeError(
                        "File size mismatch: "
                        + relative_path
                    )

                actual_checksum = (
                    calculate_sha256(staged_file)
                )

                if (
                    actual_checksum
                    != entry["sha256"]
                ):

                    raise RuntimeError(
                        "Checksum mismatch: "
                        + relative_path
                    )

                print(
                    f"VERIFIED: {relative_path}"
                )

            print("\nINSTALLING RUNTIME FILES")
            print("-" * 60)

            for entry in entries:

                relative_path = entry["path"]

                source = (
                    staging_dir / relative_path
                )

                destination = (
                    target_dir / relative_path
                )

                destination.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                source.replace(destination)

                print(
                    f"INSTALLED: {relative_path}"
                )

    print("\nPROVISIONING SUMMARY")
    print("-" * 60)

    print(
        f"Runtime files installed: "
        f"{len(REQUIRED_FILES)}"
    )

    print(f"Target directory: {target_dir}")

    print("\nPRODUCTION_DATA_READY")


def main():

    parser = argparse.ArgumentParser(
        description=(
            "Provision verified production "
            "runtime files."
        )
    )

    parser.add_argument(
        "--bundle",
        type=Path,
        default=DEFAULT_BUNDLE_PATH
    )

    parser.add_argument(
        "--target",
        type=Path,
        default=ROOT_DIR
    )

    args = parser.parse_args()

    provision_data(
        args.bundle,
        args.target
    )


if __name__ == "__main__":

    main()

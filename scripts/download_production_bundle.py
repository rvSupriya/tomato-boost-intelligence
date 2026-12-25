import hashlib
import os
import re
import sys
import tempfile

from pathlib import Path
from urllib.parse import urlsplit

import requests


ROOT_DIR = Path(__file__).resolve().parents[1]

DEPLOYMENT_DIR = ROOT_DIR / "deployment"

BUNDLE_PATH = (
    DEPLOYMENT_DIR / "tomato_production_bundle.zip"
)

MAX_DOWNLOAD_BYTES = 50 * 1024 * 1024

CHUNK_SIZE = 64 * 1024

APPROVED_GITHUB_PATH = (
    "/repos/rvSupriya/tomato-production-assets"
    "/contents/tomato_production_bundle.zip"
)


def calculate_sha256(file_path):

    checksum = hashlib.sha256()

    with file_path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(CHUNK_SIZE),
            b""
        ):

            checksum.update(chunk)

    return checksum.hexdigest()


def validate_configuration():

    url = os.getenv(
        "PRODUCTION_BUNDLE_URL", ""
    ).strip()

    token = os.getenv(
        "PRODUCTION_BUNDLE_TOKEN", ""
    ).strip()

    expected_checksum = os.getenv(
        "PRODUCTION_BUNDLE_SHA256", ""
    ).strip().lower()

    if not re.fullmatch(
        r"[a-f0-9]{64}",
        expected_checksum
    ):

        raise RuntimeError(
            "A valid production bundle "
            "SHA-256 checksum is required."
        )

    if url:

        parsed = urlsplit(url)

        if (
            parsed.scheme != "https"
            or parsed.netloc != "api.github.com"
            or parsed.path != APPROVED_GITHUB_PATH
            or parsed.query
            or parsed.fragment
        ):

            raise RuntimeError(
                "Bundle URL must match the "
                "approved GitHub API endpoint."
            )

    return url, token, expected_checksum


def download_bundle():

    url, token, expected_checksum = (
        validate_configuration()
    )

    DEPLOYMENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Reuse a verified local bundle if available.

    if BUNDLE_PATH.is_file():

        if (
            BUNDLE_PATH.stat().st_size
            <= MAX_DOWNLOAD_BYTES
            and calculate_sha256(BUNDLE_PATH)
            == expected_checksum
        ):

            print(
                "Verified production bundle "
                "already available."
            )

            print("PRODUCTION_DOWNLOAD_READY")

            return BUNDLE_PATH

    if not url:

        raise RuntimeError(
            "Production bundle URL is required."
        )

    if not token:

        raise RuntimeError(
            "Production bundle access token "
            "is required."
        )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Tomato-Boost-Intelligence"
    }

    print(
        "Downloading production bundle "
        "from private storage..."
    )

    temporary_path = None

    try:

        with tempfile.NamedTemporaryFile(
            dir=str(DEPLOYMENT_DIR),
            suffix=".part",
            delete=False
        ) as temporary_file:

            temporary_path = Path(
                temporary_file.name
            )

            with requests.get(
                url,
                headers=headers,
                stream=True,
                timeout=(10, 30),
                allow_redirects=False
            ) as response:

                if response.status_code != 200:

                    raise RuntimeError(
                        "Bundle download failed "
                        f"with HTTP status "
                        f"{response.status_code}."
                    )

                downloaded_bytes = 0

                checksum = hashlib.sha256()

                for chunk in response.iter_content(
                    chunk_size=CHUNK_SIZE
                ):

                    if not chunk:

                        continue

                    downloaded_bytes += len(chunk)

                    if (
                        downloaded_bytes
                        > MAX_DOWNLOAD_BYTES
                    ):

                        raise RuntimeError(
                            "Bundle exceeds "
                            "maximum download size."
                        )

                    temporary_file.write(chunk)

                    checksum.update(chunk)

        if downloaded_bytes == 0:

            raise RuntimeError(
                "Downloaded bundle is empty."
            )

        if (
            checksum.hexdigest()
            != expected_checksum
        ):

            raise RuntimeError(
                "Production bundle "
                "checksum mismatch."
            )

        temporary_path.replace(BUNDLE_PATH)

        print(
            f"Downloaded size: "
            f"{downloaded_bytes / (1024 ** 2):.2f} MB"
        )

        print("SHA-256 verification passed.")

        print("PRODUCTION_DOWNLOAD_READY")

        return BUNDLE_PATH

    except requests.RequestException:

        raise RuntimeError(
            "Production bundle download "
            "failed due to a network error."
        ) from None

    finally:

        if (
            temporary_path is not None
            and temporary_path.exists()
        ):

            temporary_path.unlink()


def main():

    try:

        download_bundle()

    except RuntimeError as error:

        print(
            f"STARTUP ERROR: {error}",
            file=sys.stderr
        )

        sys.exit(1)


if __name__ == "__main__":

    main()

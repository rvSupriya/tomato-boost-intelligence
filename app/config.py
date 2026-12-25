import os

from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]

APP_DIR = ROOT_DIR / "app"

TEMPLATES_DIR = APP_DIR / "templates"

STATIC_DIR = APP_DIR / "static"

OUTPUT_DIR = ROOT_DIR / "outputs"

SEMANTIC_DIR = ROOT_DIR / "semantic"

DATABASE_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "tomato.duckdb"
)

APP_NAME = "Tomato Boost Intelligence"

APP_VERSION = "1.0.0"

DATA_START_DATE = "2026-04-06"

DATA_END_DATE = "2026-10-04"

CURRENCY = "INR"

# Gemini API configuration

load_dotenv(ROOT_DIR / ".env")

GEMINI_API_KEY = os.getenv(
    "GEMINI_API_KEY", ""
).strip()

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
).strip()

GEMINI_TIMEOUT_SECONDS = int(
    os.getenv("GEMINI_TIMEOUT_SECONDS", "60")
)

GEMINI_API_BASE_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
)
# Application database configuration.

APP_DATABASE_MODE = os.getenv(
    "APP_DATABASE_MODE",
    "development"
).strip().lower()


if APP_DATABASE_MODE not in (
    "development",
    "production"
):

    raise RuntimeError(
        "Invalid APP_DATABASE_MODE configuration."
    )


SERVING_DATABASE_PATH = (
    ROOT_DIR
    / "data"
    / "processed"
    / "tomato_serving.duckdb"
)


APP_DATABASE_PATH = (
    SERVING_DATABASE_PATH
    if APP_DATABASE_MODE == "production"
    else DATABASE_PATH
)

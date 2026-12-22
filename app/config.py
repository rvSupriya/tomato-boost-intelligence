from pathlib import Path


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

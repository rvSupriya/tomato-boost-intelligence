import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from db import get_connection


@pytest.fixture(scope="session")
def con():

    connection = get_connection(read_only=True)

    yield connection

    connection.close()
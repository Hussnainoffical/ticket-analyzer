import csv
from pathlib import Path

import pytest

from analyzer.local_model import LocalModel

DATA = Path(__file__).parent.parent / "data"


@pytest.fixture(scope="session")
def model():
    return LocalModel()


@pytest.fixture(scope="session")
def edge_cases():
    with open(DATA / "edge_cases.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

"""Tests for tech/layermap.csv and the files that depend on it."""

import csv
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def rows():
    with open(REPO / "tech" / "layermap.csv", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_names_and_numbers_are_unique():
    names = [row["name"] for row in rows()]
    numbers = [(row["gds"], row["datatype"]) for row in rows()]
    assert len(set(names)) == len(names)
    assert len(set(numbers)) == len(numbers)


def test_numbers_and_status_are_valid():
    for row in rows():
        assert row["status"] in ("used", "reserved"), row
        # Some tools accept only 0 to 255.
        assert 0 <= int(row["gds"]) <= 255 and 0 <= int(row["datatype"]) <= 255, row


@pytest.mark.parametrize("name", ["make_layer_properties.py", "make_layer_stack.py"])
def test_generated_files_are_up_to_date(name):
    script = REPO / "tools" / name
    result = subprocess.run([sys.executable, script, "--check"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout

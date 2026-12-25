"""Tests for tools/check_provenance.py. Each test runs the script as a user does."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
FIXTURES = REPO / "tests/fixtures"


def run(root, *options):
    command = [sys.executable, REPO / "tools/check_provenance.py", "--root", root, *options]
    return subprocess.run(command, capture_output=True, text=True)


@pytest.fixture
def make_tree(tmp_path):
    """Return a function that builds the valid tree plus the files of one case."""

    def make(case="valid"):
        shutil.copytree(FIXTURES / "valid", tmp_path, dirs_exist_ok=True)
        shutil.copytree(FIXTURES / case, tmp_path, dirs_exist_ok=True)
        shutil.copy(REPO / "provenance/schema.json", tmp_path / "provenance/schema.json")
        return tmp_path

    return make


def test_valid_tree(make_tree):
    result = run(make_tree(), "--strict")
    assert result.returncode == 0, result.stdout
    assert result.stdout.splitlines()[-1] == "entries=2 params=1 errors=0 warnings=0"


def test_unused_entry_is_information_only(make_tree):
    result = run(make_tree(), "--strict")
    assert result.returncode == 0
    assert "INFO: provenance entry 'layer.density.data2021' is not used" in result.stdout


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("duplicate_id", "duplicate id"),
        ("missing_source", "source 'nobody1999' is not in sources.bib"),
        ("derived_without_derivation", "layer.other: derivation: None is not of type 'string'"),
        ("digitized_without_tool", "layer.other: notes: '' does not match"),
        ("measured_without_dataset", "a measured value needs a @misc or @dataset source"),
        ("unknown_provenance_id", "provenance id 'layer.does.not.exist' does not exist"),
        ("unknown_unit", "'furlong' is not one of"),
        ("unit_mismatch", "unit 'um' differs from unit 'nm'"),
        ("source_without_reason", "site2022: needs a doi, an isbn, or a url plus a note"),
        ("broken_bibtex", "broken2023: cannot read this entry"),
    ],
)
def test_error(make_tree, case, message):
    result = run(make_tree(case))
    assert result.returncode == 1
    errors = [line for line in result.stdout.splitlines() if line.startswith("ERROR: ")]
    assert len(errors) == 1, result.stdout
    assert message in errors[0]


def test_conversion_note_allows_a_different_unit(make_tree):
    root = make_tree("unit_mismatch")
    with (root / "params/layer.yaml").open("a", encoding="utf-8") as file:
        file.write('  conversion: "1 um = 1000 nm"\n')
    assert run(root).returncode == 0


def test_source_without_doi_is_a_warning(make_tree):
    root = make_tree("source_without_doi")
    result = run(root)
    assert result.returncode == 0
    assert "WARNING: sources.bib: site2022: no doi or isbn" in result.stdout
    assert "errors=0 warnings=1" in result.stdout
    assert run(root, "--strict").returncode == 1


def test_json_output(make_tree):
    result = run(make_tree("duplicate_id"), "--format", "json")
    assert result.returncode == 1
    output = json.loads(result.stdout)
    assert output["ok"] is False
    assert output["summary"] == {"entries": 3, "params": 1, "errors": 1, "warnings": 0}
    assert len(output["errors"]) == 1


def test_missing_schema_is_an_error(tmp_path):
    assert run(tmp_path).returncode == 1


def test_seed_data_passes_strict(tmp_path):
    """This is check G0.5. It covers only the seed files, not data from later phases."""
    for name in [
        "provenance/schema.json",
        "provenance/sources.bib",
        "provenance/entries/example.yaml",
        "params/example.yaml",
    ]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / name, tmp_path / name)
    result = run(tmp_path, "--strict")
    assert result.returncode == 0, result.stdout

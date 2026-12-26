"""Tests for tools/make_benchmark.py."""

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def run(root, *options):
    command = [sys.executable, str(REPO / "tools/make_benchmark.py"), "--root", str(root)]
    return subprocess.run([*command, *options], capture_output=True, text=True)


def make_tree(root, sources, unit="V", reasons="{}"):
    (root / "provenance/entries").mkdir(parents=True)
    (root / "data").mkdir()
    (root / "data/fewer_sources.yaml").write_text(reasons, encoding="utf-8")
    text = ""
    for number, source in enumerate(sources):
        text += (
            f"- {{id: hemt.vth.s{number}, quantity: Threshold voltage, value: {number + 1}, "
            f"unit: {unit if number == 0 else 'V'}, uncertainty: null, conditions: {{T: RT}}, "
            f"source: {source}, method: reported}}\n"
        )
    (root / "provenance/entries/hemt.yaml").write_text(text, encoding="utf-8")


def test_repository_tables_are_up_to_date():
    result = run(REPO, "--check")
    assert result.returncode == 0, result.stdout


def test_spread(tmp_path):
    make_tree(tmp_path, ["a", "b", "c", "d"])
    assert run(tmp_path).returncode == 0
    rows = (tmp_path / "data/spread.csv").read_text(encoding="utf-8").splitlines()
    assert rows[1] == "hemt.vth,Threshold voltage,V,4,1,2.5,4,"
    assert run(tmp_path, "--check").returncode == 0
    (tmp_path / "data/spread.csv").write_text("old", encoding="utf-8")
    assert run(tmp_path, "--check").returncode == 1


@pytest.mark.parametrize(
    ("tree", "message"),
    [
        ({"sources": ["a", "b"]}, "fewer than 3 sources"),
        ({"sources": ["a", "a", "b", "c"]}, "more than one entry"),
        ({"sources": ["a", "b", "c"], "unit": "mA"}, "different units"),
        ({"sources": ["a", "b", "c"], "reasons": "hemt.vth: rare"}, "remove the reason"),
        ({"sources": ["a", "b", "c"], "reasons": "hemt.ron: rare"}, "no entries"),
    ],
)
def test_problems(tmp_path, tree, message):
    make_tree(tmp_path, **tree)
    result = run(tmp_path)
    assert result.returncode == 1
    assert message in result.stdout


def test_a_reason_allows_fewer_sources(tmp_path):
    make_tree(tmp_path, ["a"], reasons="hemt.vth: rare")
    assert run(tmp_path).returncode == 0

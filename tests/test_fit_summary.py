"""Check the committed model cards against the limits of Gate 2 and against the fit report."""

import json
import re
from pathlib import Path

import pytest
import yaml

MODELS = Path(__file__).resolve().parents[1] / "models"
TARGETS = yaml.safe_load((MODELS / "fit" / "targets.yaml").read_text(encoding="utf-8"))
SUMMARY = json.loads((MODELS / "fit" / "summary.json").read_text(encoding="utf-8"))
CARDS = [name for name, target in TARGETS.items() if target.get("card", True)]


def test_every_target_has_a_result():
    assert set(SUMMARY) == set(TARGETS)


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
def test_no_card_without_a_target(simulator):
    assert {path.stem for path in (MODELS / "cards" / simulator).glob("*.lib")} == set(CARDS)


@pytest.mark.parametrize("name", CARDS)
def test_gate_2_limits(name):
    result = SUMMARY[name]
    assert result["on_rms_percent"] <= 10
    assert result["cv_rms_percent"] is None or result["cv_rms_percent"] <= 15
    for measured, simulated in result["threshold_V"].values():
        assert abs(simulated - measured) <= 0.1


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
@pytest.mark.parametrize("name", CARDS)
def test_card_has_the_fitted_values(name, simulator):
    text = (MODELS / "cards" / simulator / f"{name}.lib").read_text(encoding="utf-8")
    card = dict(re.findall(r"(\w+)=([-+.\deE]+)(?=\s)", text))
    for parameter, value in SUMMARY[name]["free"].items():
        assert float(card[parameter]) == pytest.approx(value, rel=1e-3), parameter

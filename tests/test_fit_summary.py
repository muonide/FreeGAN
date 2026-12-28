"""Check the committed model cards against the limits of Gate 2 and against the fit report."""

import json
import re
from pathlib import Path

import pytest
import yaml

MODELS = Path(__file__).resolve().parents[1] / "models"
TARGETS = yaml.safe_load((MODELS / "fit" / "targets.yaml").read_text(encoding="utf-8"))
SUMMARY = json.loads((MODELS / "fit" / "summary.json").read_text(encoding="utf-8"))
# {card name: target name}
CARDS = {t.get("card", name): name for name, t in TARGETS.items() if t.get("card", name)}


def test_every_target_has_a_result():
    assert set(SUMMARY) == set(TARGETS)


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
def test_no_card_without_a_target(simulator):
    files = {path.stem for path in (MODELS / "cards" / simulator).glob("*.lib")}
    assert files == {*CARDS, "corners", "hemt_p", "passives"}


@pytest.mark.parametrize("name", CARDS)
def test_gate_2_limits(name):
    result = SUMMARY[CARDS[name]]
    assert result["on_rms_percent"] <= 10
    assert result["cv_rms_percent"] is None or result["cv_rms_percent"] <= 15
    for measured, simulated in result["threshold_V"].values():
        assert abs(simulated - measured) <= 0.1


def card_values(name, simulator):
    text = (MODELS / "cards" / simulator / f"{name}.lib").read_text(encoding="utf-8")
    # The card gives tss as a factor of ss: ss={0.1*(1+0.002*(temper-25))}
    text = re.sub(r"\{([\d.e-]+)\*\(1\+([\d.e-]+)\*\(\w+-25\)\)\}", r"\1 tss=\2", text)
    return dict(re.findall(r"(\w+)=([-+.\deE]+)(?=\s)", text))


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
@pytest.mark.parametrize("name", CARDS)
def test_card_has_the_fitted_values(name, simulator):
    card = card_values(name, simulator)
    for parameter, value in SUMMARY[CARDS[name]]["free"].items():
        assert float(card[parameter]) == pytest.approx(value, rel=1e-3), parameter


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
def test_power_card(simulator):
    """hemt_p meets the limits of Gate 2, except the one for the threshold voltage."""
    result = json.loads((MODELS / "fit" / "power" / "summary.json").read_text(encoding="utf-8"))
    gate, drain = result["gate_region"], result["drain_region"]
    assert gate["on_rms_percent"] <= 10
    assert max(drain["rms_percent"].values()) <= 15
    # The published on-resistance of the 100 V transistor. The fit does not use it.
    assert result["checks"]["100v"]["ron_ohm_mm_vgs7_25C"] == pytest.approx(4.69, rel=0.1)
    card = card_values("hemt_p", simulator)
    for parameter, value in (gate["free"] | drain["free"]).items():
        assert float(card[parameter]) == pytest.approx(value, rel=1e-3), parameter


@pytest.mark.parametrize("simulator", ["ngspice", "xyce"])
def test_corners(simulator):
    """The typical corner has the fitted cards, and the other corners move the right way."""
    folder = MODELS / "cards" / simulator
    text = (folder / "corners.lib").read_text(encoding="utf-8")
    sections = dict(re.findall(r"^\.lib (\w+)\n(.*?)^\.endl", text, re.MULTILINE | re.DOTALL))
    assert list(sections) == ["tt", "ff", "ss", "fs", "sf"]
    typical = [(folder / f"{name}.lib").read_text("utf-8") for name in ("hemt_e", "hemt_d")]
    values = {}
    for corner, section in sections.items():
        assert section.count(".subckt") == 2
        for name in ("vto", "mu0"):
            values[corner, name] = [float(v) for v in re.findall(rf"\s{name}=(\S+)", section)]
    assert values["tt", "vto"] == [float(re.search(r"\svto=(\S+)", t)[1]) for t in typical]
    order = {"f": 1, "t": 0, "s": -1}
    for corner in sections:
        for device, letter in enumerate(corner):
            shift = values[corner, "vto"][device] - values["tt", "vto"][device]
            ratio = values[corner, "mu0"][device] / values["tt", "mu0"][device]
            assert shift == pytest.approx(-order[letter] * 0.282, abs=1e-3)
            assert (ratio > 1.05) - (ratio < 0.95) == order[letter]

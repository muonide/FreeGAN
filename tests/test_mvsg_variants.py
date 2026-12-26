"""Tests for models/mvsg/make_variants.py."""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "models" / "mvsg" / "make_variants.py"


def test_variants_are_marked_and_edited(tmp_path):
    subprocess.run([sys.executable, SCRIPT, tmp_path], check=True)
    ngspice = (tmp_path / "mvsg_ngspice.va").read_text(encoding="utf-8")
    xyce = (tmp_path / "mvsg_xyce.va").read_text(encoding="utf-8")
    for text in (ngspice, xyce):
        assert text.startswith("// MODIFIED FILE")
        assert "Educational Community License" in text
        assert "csh * ddt(V(gi2,gi2p))" not in text
    assert "module mvsg_cmc (" in ngspice
    assert "module mvsg_cmc_320 (" in xyce

"""The stored results of prediction test E must match the stored predictions and data."""

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_results_are_current(tmp_path):
    out = tmp_path / "results.csv"
    script = REPO / "validation" / "compare_open_papers.py"
    subprocess.run([sys.executable, script, "--out", out], check=True)
    stored = REPO / "validation" / "open_papers" / "results.csv"
    assert out.read_text(encoding="utf-8") == stored.read_text(encoding="utf-8")

"""Tests for tools/new_gate_record.py."""

import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def git(root, *args):
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.org"]
    signing = ["-c", "commit.gpgsign=false"]
    command = ["git", "-C", root, *identity, *signing, *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def root(tmp_path):
    (tmp_path / "docs/gates").mkdir(parents=True)
    shutil.copy(REPO / "docs/gates/TEMPLATE.md", tmp_path / "docs/gates/TEMPLATE.md")
    git(tmp_path, "init")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-m", "Start")
    return tmp_path


def run(root, *options):
    command = [sys.executable, REPO / "tools/new_gate_record.py", "--root", root, *options]
    return subprocess.run(command, capture_output=True, text=True)


def test_gate_0_record(root):
    result = run(root, "--gate", "0")
    assert result.returncode == 0, result.stderr
    today = date.today().isoformat()
    text = (root / f"docs/gates/gate-0-{today}.md").read_text(encoding="utf-8")
    assert "# Gate 0 record" in text
    assert f"- **Date:** {today}" in text
    assert git(root, "rev-parse", "HEAD") in text
    assert "{{" not in text
    for number in range(1, 7):
        assert f"| G0.{number} |" in text


def test_existing_record_is_kept(root):
    assert run(root, "--gate", "0").returncode == 0
    assert run(root, "--gate", "0").returncode == 1
    assert run(root, "--gate", "0", "--force").returncode == 0

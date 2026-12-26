#!/usr/bin/env python3
"""Create a gate record from docs/gates/TEMPLATE.md.

The script fills in the gate number, the date, the commit hash, and the checks.
A person fills in the results, because a gate needs a judgement.
"""

import argparse
import subprocess
import sys
from datetime import date
from pathlib import Path

# (check ID, description). Add the checks of a later gate when its phase starts.
CHECKS = {
    0: [
        ("G0.1", "No OPEN item in the process spec is needed by Phase 1"),
        (
            "G0.2",
            "Outside reviewer 1 (device) reviewed the spec; comments closed or recorded",
        ),
        ("G0.3", "Outside reviewer 2 (EDA) reviewed the spec; comments closed or recorded"),
        ("G0.4", "CI passes on a clean checkout of `main`"),
        ("G0.5", "Provenance checker passes with `--strict` on seed data"),
        ("G0.6", "Smoke test proves Verilog-A → OSDI → ngspice works"),
    ],
}


def git(root, *args):
    """Run git in root and return its output."""
    result = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create a gate record from the template.")
    parser.add_argument("--gate", type=int, required=True, help="gate number, for example 0")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository to use (default: the repository that holds this script)",
    )
    parser.add_argument("--force", action="store_true", help="replace a record from the same day")
    args = parser.parse_args(argv)

    try:
        commit = git(args.root, "rev-parse", "HEAD")
        changed = git(args.root, "status", "--porcelain")
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"ERROR: cannot read the git commit: {error}", file=sys.stderr)
        return 1
    if changed:
        print("WARNING: the checkout has changes that are not in the commit", file=sys.stderr)

    today = date.today().isoformat()
    record = args.root / f"docs/gates/gate-{args.gate}-{today}.md"
    if record.exists() and not args.force:
        print(f"ERROR: {record} exists; use --force to replace it", file=sys.stderr)
        return 1

    checks = CHECKS.get(args.gate, [(f"G{args.gate}.1", "Describe the check")])
    rows = "\n".join(f"| {check_id} | {text} | | |" for check_id, text in checks)
    text = (args.root / "docs/gates/TEMPLATE.md").read_text(encoding="utf-8")
    for field, value in [
        ("{{GATE}}", str(args.gate)),
        ("{{DATE}}", today),
        ("{{COMMIT}}", commit),
        ("| {{CHECKS}} | | | |", rows),
    ]:
        text = text.replace(field, value)
    record.write_text(text, encoding="utf-8")
    print(record)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Compare the sources of each quantity and write the benchmark tables.

The tool reads provenance/entries/*.yaml. The id of an entry without its last part is its group,
for example hemt_e.vth. The tool writes data/benchmark.csv with all the values and
data/spread.csv with the minimum, the median, and the maximum of each group.

A group with fewer than three sources needs a reason in data/fewer_sources.yaml.
"""

import argparse
import csv
import io
import statistics
import sys
from pathlib import Path

import yaml
from check_provenance import Loader

MIN_SOURCES = 3


def load_groups(root):
    """Return the provenance entries by group."""
    groups = {}
    for path in sorted((root / "provenance/entries").glob("*.yaml")):
        for entry in yaml.load(path.read_text(encoding="utf-8"), Loader=Loader):
            groups.setdefault(entry["id"].rpartition(".")[0], []).append(entry)
    return groups


def find_problems(groups, reasons):
    problems = []
    for group, entries in groups.items():
        sources = {entry["source"] for entry in entries}
        if len({entry["unit"] for entry in entries}) > 1:
            problems.append(f"{group}: the entries have different units")
        if len(sources) < len(entries):
            problems.append(f"{group}: a source has more than one entry")
        if len(sources) < MIN_SOURCES and not reasons.get(group):
            problems.append(f"{group}: fewer than {MIN_SOURCES} sources and no reason")
        if len(sources) >= MIN_SOURCES and group in reasons:
            problems.append(f"{group}: has enough sources; remove the reason")
    for group in reasons.keys() - groups.keys():
        problems.append(f"{group}: has a reason but no entries")
    return problems


def to_csv(rows):
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows(rows)
    return text.getvalue()


def make_tables(groups, reasons):
    """Return the text of each output file by name."""
    values = [
        ["group", "quantity", "source", "value", "uncertainty", "unit", "conditions", "method"]
    ]
    spread = [["group", "quantity", "unit", "sources", "min", "median", "max", "reason"]]
    for group, entries in groups.items():
        quantity, unit = entries[0]["quantity"], entries[0]["unit"]
        for entry in entries:
            conditions = "; ".join(f"{name} = {x}" for name, x in entry["conditions"].items())
            uncertainty = "" if entry["uncertainty"] is None else entry["uncertainty"]
            values.append(
                [group, quantity, entry["source"], entry["value"], uncertainty, unit]
                + [conditions, entry["method"]]
            )
        numbers = [entry["value"] for entry in entries]
        limits = [min(numbers), statistics.median(numbers), max(numbers)]
        limits = [f"{number:.4g}" for number in limits]
        spread.append([group, quantity, unit, len(entries), *limits, reasons.get(group, "")])
    return {"benchmark.csv": to_csv(values), "spread.csv": to_csv(spread)}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write data/benchmark.csv and data/spread.csv.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository to read (default: the repository that holds this script)",
    )
    parser.add_argument(
        "--check", action="store_true", help="compare with the stored tables and write nothing"
    )
    args = parser.parse_args(argv)

    groups = load_groups(args.root)
    reasons_file = args.root / "data/fewer_sources.yaml"
    reasons = yaml.safe_load(reasons_file.read_text(encoding="utf-8")) or {}
    problems = find_problems(groups, reasons)
    if not problems:
        for name, text in make_tables(groups, reasons).items():
            path = args.root / "data" / name
            if not args.check:
                path.write_text(text, encoding="utf-8")
            elif not path.is_file() or path.read_text(encoding="utf-8") != text:
                problems.append(f"data/{name}: out of date; run tools/make_benchmark.py")
    for problem in problems:
        print(f"ERROR: {problem}")
    print(f"groups={len(groups)} errors={len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

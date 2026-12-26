#!/usr/bin/env python3
"""Check that every number in the kit traces back to a public source.

The checker reads provenance/schema.json, provenance/sources.bib,
provenance/entries/*.yaml, and params/*.yaml. It needs no network access.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import bibtexparser
import yaml
from bibtexparser.bparser import BibTexParser
from jsonschema import Draft202012Validator, FormatChecker


class Report:
    """Collect the messages and the counts of one run."""

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.info = []
        self.entries = 0
        self.params = 0

    def summary(self):
        return {
            "entries": self.entries,
            "params": self.params,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
        }


class Loader(yaml.SafeLoader):
    """A YAML loader with two changes that suit this project.

    Dates stay text, so that the JSON Schema can check them. Numbers such as
    1e13 are numbers. Plain PyYAML reads them as text, because YAML 1.1 wants
    1.0e+13.
    """


Loader.yaml_implicit_resolvers = {
    first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(r"^[-+]?[0-9]+(\.[0-9]*)?[eE][-+]?[0-9]+$"),
    list("-+0123456789"),
)


def load_items(folder, validator, name_field, root, report):
    """Return (label, item) pairs for the valid items in the YAML files of a folder."""
    items = []
    for path in sorted([*folder.glob("*.yaml"), *folder.glob("*.yml")]):
        file_label = path.relative_to(root).as_posix()
        try:
            content = yaml.load(path.read_text(encoding="utf-8"), Loader=Loader)
        except (yaml.YAMLError, ValueError) as error:
            report.errors.append(f"{file_label}: cannot read the YAML: {error}")
            continue
        if not isinstance(content, list):
            report.errors.append(f"{file_label}: the file must contain a list")
            continue
        for number, item in enumerate(content, start=1):
            name = item.get(name_field) if isinstance(item, dict) else None
            label = f"{file_label}: {name or f'item {number}'}"
            problems = sorted(validator.iter_errors(item), key=lambda e: e.json_path)
            for problem in problems:
                field = problem.json_path.removeprefix("$").lstrip(".")
                report.errors.append(f"{label}: {field + ': ' if field else ''}{problem.message}")
            items.append((label, item, not problems))
    return items


def load_sources(path, report):
    """Return the BibTeX entries by key, and report entries that break the rules."""
    if not path.is_file():
        report.errors.append("provenance/sources.bib: the file is missing")
        return {}
    text = path.read_text(encoding="utf-8")
    # By default bibtexparser drops types that it does not know, such as @dataset.
    parser = BibTexParser(common_strings=True, ignore_nonstandard_types=False)
    entries = bibtexparser.loads(text, parser=parser).entries

    sources = {}
    for entry in entries:
        if entry["ID"] in sources:
            report.errors.append(f"sources.bib: {entry['ID']}: the key is used more than once")
        sources[entry["ID"]] = entry
    # bibtexparser skips an entry with broken syntax and says nothing.
    for key in re.findall(r"^\s*@\w+\s*\{\s*([^\s,={}]+)\s*,", text, flags=re.MULTILINE):
        if key not in sources:
            report.errors.append(f"sources.bib: {key}: cannot read this entry; check its syntax")

    for key, entry in sources.items():
        if entry.get("doi") or entry.get("isbn"):
            continue
        if entry.get("url") and entry.get("note"):
            report.warnings.append(
                f"sources.bib: {key}: no doi or isbn; the entry has url and note"
            )
        else:
            report.errors.append(f"sources.bib: {key}: needs a doi, an isbn, or a url plus a note")
    return sources


def check_entries(items, sources, report):
    """Check the provenance entries and return them by id."""
    entries = {}
    for label, entry, valid in items:
        entry_id = entry.get("id") if isinstance(entry, dict) else None
        if isinstance(entry_id, str):
            if entry_id in entries:
                report.errors.append(f"{label}: duplicate id")
            entries[entry_id] = entry
        if not valid:
            continue
        source = sources.get(entry["source"])
        if source is None:
            report.errors.append(f"{label}: source '{entry['source']}' is not in sources.bib")
        elif entry["method"] == "measured" and not (
            source["ENTRYTYPE"] in ("misc", "dataset") and source.get("doi")
        ):
            report.errors.append(
                f"{label}: a measured value needs a @misc or @dataset source with a doi"
            )
    return entries


def check_params(items, entries, report):
    """Check the parameters and report the entries that no parameter uses."""
    names = set()
    used = set()
    for label, param, valid in items:
        if not valid:
            continue
        if param["name"] in names:
            report.errors.append(f"{label}: duplicate parameter name")
        names.add(param["name"])
        for entry_id in param["provenance"]:
            used.add(entry_id)
            if entry_id not in entries:
                report.errors.append(f"{label}: provenance id '{entry_id}' does not exist")
                continue
            entry_unit = entries[entry_id].get("unit")
            if entry_unit != param["unit"] and not param.get("conversion"):
                report.errors.append(
                    f"{label}: unit '{param['unit']}' differs from unit '{entry_unit}' of "
                    f"'{entry_id}'; add a conversion note"
                )
    for entry_id in sorted(entries.keys() - used):
        report.info.append(f"provenance entry '{entry_id}' is not used by a parameter")


def check(root):
    """Run every check on the repository at root and return the report."""
    report = Report()
    try:
        schema = json.loads((root / "provenance/schema.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        report.errors.append(f"provenance/schema.json: cannot read the schema: {error}")
        return report

    def validator(definition):
        return Draft202012Validator(
            {"$ref": f"#/$defs/{definition}", "$defs": schema["$defs"]},
            format_checker=FormatChecker(),
        )

    sources = load_sources(root / "provenance/sources.bib", report)
    entry_items = load_items(root / "provenance/entries", validator("entry"), "id", root, report)
    param_items = load_items(root / "params", validator("parameter"), "name", root, report)
    report.entries = len(entry_items)
    report.params = len(param_items)
    check_params(param_items, check_entries(entry_items, sources, report), report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check the provenance entries and parameters.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository to check (default: the repository that holds this script)",
    )
    parser.add_argument("--strict", action="store_true", help="exit with 1 on warnings too")
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="output format (default: text)"
    )
    args = parser.parse_args(argv)

    report = check(args.root)
    failed = bool(report.errors or (args.strict and report.warnings))
    if args.format == "json":
        result = {
            "ok": not failed,
            "summary": report.summary(),
            "errors": report.errors,
            "warnings": report.warnings,
            "info": report.info,
        }
        print(json.dumps(result, indent=2))
    else:
        for kind, messages in [
            ("ERROR", report.errors),
            ("WARNING", report.warnings),
            ("INFO", report.info),
        ]:
            for message in messages:
                print(f"{kind}: {message}")
        print(" ".join(f"{name}={count}" for name, count in report.summary().items()))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

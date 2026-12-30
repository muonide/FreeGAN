#!/usr/bin/env python3
"""Run the commands of the quick start and the labs, and check the results that they promise.

The script copies the repository to a new directory and runs every `bash` block there, in order.
A `text` block after them holds lines that the output must contain. Numbers can differ by 2 %.
Where a student writes a netlist, a block in an HTML comment copies the answer instead.
The script skips the blocks for the computer outside the container.

Run it in the tool container.
"""

import argparse
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
# The tests in the README run in their own CI steps.
DOCUMENTS = [("README.md", "## Run the tests"), ("docs/labs/lab_a.md", None)]
DOCUMENTS += [(f"docs/labs/lab_{letter}.md", None) for letter in "bcde"]
DOCUMENTS += [("examples/inverter/README.md", None), ("examples/follower/README.md", None)]
DOCUMENTS += [("examples/rc_filter/README.md", None), ("examples/routed_adder/README.md", None)]
OUTSIDE = ("docker ", "git clone")
NUMBER = re.compile(r"[-+−]?\d+(?:\.\d+)?(?:e[-+]\d+)?")


def same(expected, line):
    """Compare two lines. Ignore the amount of space, and allow a small numeric difference."""

    def split(text):
        numbers = [float(n.replace("−", "-")) for n in NUMBER.findall(text)]
        return NUMBER.sub("#", " ".join(text.split())), numbers

    (text, wanted), (other, found) = split(expected), split(line)
    # The outputs have two decimals, so also allow a difference in the last one.
    return text == other and all(
        math.isclose(a, b, rel_tol=0.02, abs_tol=0.0101) for a, b in zip(wanted, found, strict=True)
    )


def run_document(folder, name, stop):
    """Run one document. Return the number of failures."""
    text = (folder / name).read_text(encoding="utf-8")
    text = text.split(stop)[0] if stop else text
    failures, output = 0, ""
    for kind, block in re.findall(r"^```(bash|text)\n(.*?)^```$", text, re.MULTILINE | re.DOTALL):
        if kind == "bash":
            if any(command in block for command in OUTSIDE):
                continue
            run = subprocess.run(
                ["bash", "-e", "-c", block], cwd=folder, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600,
            )  # fmt: skip
            output = run.stdout
            problem = f"exit code {run.returncode}\n{output}" if run.returncode else ""
            title = block.replace("\\\n", " ").splitlines()[0]
        else:
            lines = output.splitlines()
            missing = [
                expected
                for expected in block.splitlines()
                if expected.strip() and not any(same(expected, line) for line in lines)
            ]
            problem = "\n".join(["not in the output:", *missing, "output:", output])
            problem = problem if missing else ""
            title = f"expected: {block.splitlines()[0].strip()}"
        failures += bool(problem)
        print(f"{'FAIL' if problem else 'PASS'}  {name}: {title}", flush=True)
        if problem:
            print(problem)
    return failures


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--only", help="run the quick start, and only the documents with this text")
    args = parser.parse_args()
    # The quick start compiles the model, so the other documents need it.
    documents = DOCUMENTS[:1] + [document for document in DOCUMENTS[1:]
                                 if not args.only or args.only in document[0]]  # fmt: skip
    if len(documents) == 1:
        parser.error(f"no document has {args.only} in its path")
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "freegan"
        shutil.copytree(REPO, folder, ignore=shutil.ignore_patterns(".git", "build", ".venv"))
        os.environ["OMP_NUM_THREADS"] = "1"
        failures = sum(run_document(folder, name, stop) for name, stop in documents)
    print(f"{failures} failure(s)" if failures else "Every command works as the documents say")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

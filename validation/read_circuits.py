#!/usr/bin/env python3
"""Print the circuit descriptions of a paper for test F, and hide its results.

    validation/read_circuits.py PAPER.pdf --outline     headings and captions, without numbers
    validation/read_circuits.py PAPER.pdf --pages 2-3   sentences, without those about results

The script hides a sentence if it mentions a closed figure or table, or a word for a result, and
it prints only the reason. It hides the lines of tables and figures, because a table can have
results. Read a figure only as a picture of its own area. It needs pdftotext (poppler).
"""

import argparse
import re
import subprocess

CLOSED = {
    "WiPDA": r"Figs?\. ?(12|16|17)\b|(Figs?\. ?\d+ (and|to|-) ?(12|16|17)\b)|Table IV\b|TABLE IV\b",
    "ESSDERC": r"Figs?\. ?(9|11)\b|Figs?\. ?\d+ (and|to|-) ?(9|11)\b",
}
# With --masked, a sentence with one of these words appears, but with all its numbers hidden.
SOFT = r"measure[dms]|measurement|experiment|waveform|demonstrat|obtain|delay|result"
RESULT = (
    r"measure[dms]|measurement|result|experiment|waveform|achiev|demonstrat|confirm|agree|"
    r"accura|error|deviation|observ|obtain|respectively|compar|faster|slower|shorter|longer|"
    r"rise time|fall time|turn-on time|turn-off time|delay|loss|efficien|overshoot|ringing|"
    r"\d ?(ns|ps|V/ns|nJ|uJ|µJ|%)"
)


def text(path, first, last):
    command = ["pdftotext", "-f", str(first), "-l", str(last), path, "-"]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def mask(line):
    return re.sub(r"\d+(\.\d+)?(?= ?[a-zA-Zµ%/Ω])", "#", line)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paper")
    parser.add_argument("--outline", action="store_true")
    parser.add_argument("--pages", default="1-99", help="for example 2-3")
    parser.add_argument("--masked", action="store_true", help="show more, without numbers")
    args = parser.parse_args()
    first, last = (int(n) for n in args.pages.split("-"))
    closed = next(rule for name, rule in CLOSED.items() if name in args.paper)
    if args.outline:
        for page in range(first, 20):
            try:
                lines = text(args.paper, page, page).splitlines()
            except subprocess.CalledProcessError:
                break
            for line in lines:
                if re.match(r"([IVX]+\.|[A-Z]\.|[1-9]\.) ?[A-Z]|Fig\. ?\d+\.|TABLE|Table", line):
                    print(page, mask(line))
        return
    body = text(args.paper, first, last)
    body = re.sub(r"-\n(?=[a-z])", "", body)
    paragraphs = re.split(r"\n\s*\n", body)
    for paragraph in paragraphs:
        paragraph = " ".join(paragraph.split())
        if len(paragraph) < 60 or not re.search(r"[a-z]{3,} [a-z]{2,} [a-z]{2,}", paragraph):
            continue  # Parts of figures and tables
        for sentence in re.split(r"(?<=[a-z\])]\.) (?=[A-Z])", paragraph):
            hit = re.search(closed, sentence) or re.search(RESULT, sentence, re.IGNORECASE)
            others = re.sub(SOFT, "", sentence, flags=re.IGNORECASE)
            soft = not re.search(closed, sentence) and not re.search(RESULT, others, re.IGNORECASE)
            if hit and soft and args.masked:
                print(f"  [masked] {re.sub(r'[0-9][0-9.]*', '#', sentence)}")
                continue
            print(
                f"  [hidden: {re.sub(r'[0-9]+(?= ?[a-zA-Z%])', '#', hit[0])}]" if hit else sentence
            )
        print()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Search OpenAlex and Crossref for papers on GaN transistors and logic circuits.

The script writes records.csv (one row per paper) and search_log.json (the queries, the date,
and the number of records at each step). It does not store abstracts.
"""

import argparse
import csv
import datetime
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPENALEX = "https://api.openalex.org/works"
CROSSREF = "https://api.crossref.org/works"

MATERIAL = ["GaN", "gallium nitride", "AlGaN", "InAlN", "III-nitride"]
CIRCUIT = [
    "inverter",
    "inverters",
    "ring oscillator",
    "ring oscillators",
    "logic gate",
    "logic gates",
    "logic circuit",
    "logic circuits",
    "digital circuits",
    "digital integrated circuits",
    "direct-coupled FET logic",
    "DCFL",
    "flip-flop",
    "SRAM",
    "NAND",
    "complementary logic",
    "monolithic integration",
    "monolithically integrated",
    "integrated circuits",
]
DEVICE = ["HEMT", "HEMTs", "transistor", "transistors", "MIS-HEMT", "FET", "FETs", "MOSFET"]
CROSSREF_QUERIES = [
    "GaN HEMT inverter enhancement depletion mode monolithic",
    "AlGaN/GaN ring oscillator direct-coupled FET logic",
    "GaN digital integrated circuits high temperature logic",
    "GaN complementary logic inverter p-channel n-channel",
    "GaN E/D-mode logic gates NAND NOR flip-flop",
    "GaN MIS-HEMT monolithic inverter recessed gate",
    "InAlN GaN ring oscillator inverter logic",
    "p-GaN gate HEMT DCFL inverter integrated logic",
]

# A record must pass each of these patterns in its title or abstract.
PASS_MATERIAL = re.compile(r"\bGaN\b|gallium nitride|nitride", re.I)
PASS_DEVICE = re.compile(r"transistor|logic|CMOS|HEMT|\bFETs?\b|HFET|MOSFET|MISFET|[ED]-mode", re.I)
PASS_CIRCUIT = re.compile(
    r"\binverters?\b|ring[- ]oscillator|logic|flip[- ]?flop|\bS?RAM\b|NAND|DCFL|"
    r"digital (integrated )?circuit|comparator|integrated circuit|monolithic",
    re.I,
)
# These words in a title mean a power converter or another material, not a logic circuit.
FAIL_TITLE = re.compile(
    r"three[- ]phase|motor|photovoltaic|\bPV\b|multilevel|grid[- ]|traction|class[- ]?[DEF]\b|"
    r"light[- ]emitting|\bLEDs?\b|power amplifier|\bMMIC|solar|wireless power|DC[-/]DC|"
    r"full[- ]bridge|T-type|voltage[- ]source inverter|low[- ]noise amplifier|resonant inverter|"
    r"PWM inverter|microinverter|phase-leg|carbon nanotube|Ga2O3|perovskite",
    re.I,
)


def get(url, params):
    """Return the JSON answer of a server. Try again after a short wait if it fails."""
    address = url + "?" + urllib.parse.urlencode(params)
    for wait in (2, 5, 15, 40, None):
        try:
            with urllib.request.urlopen(address, timeout=60) as reply:
                return json.load(reply)
        except OSError as error:
            if wait is None or getattr(error, "code", 500) in (400, 401, 403, 404):
                raise
            time.sleep(wait)


def several(function, items):
    """Call the function for each item, at most four at a time. Keep the order."""
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(function, items))


def abstract(work):
    """Return the abstract. OpenAlex stores it as a list of positions for each word."""
    index = work.get("abstract_inverted_index") or {}
    words = sorted((place, word) for word, places in index.items() for place in places)
    return " ".join(word for _, word in words)


def record(work):
    """Return the fields that the review needs from one OpenAlex record."""
    place = work.get("best_oa_location") or {}
    source = (work.get("primary_location") or {}).get("source") or {}
    return {
        "openalex": work["id"].rsplit("/", 1)[-1],
        "doi": (work.get("doi") or "").removeprefix("https://doi.org/").lower(),
        "year": work.get("publication_year") or "",
        "title": re.sub(r"<[^>]+>|\s+", " ", work.get("title") or "").strip(),
        "venue": source.get("display_name") or "",
        "type": work.get("type") or "",
        "language": work.get("language") or "",
        "oa_status": (work.get("open_access") or {}).get("oa_status") or "",
        "oa_url": place.get("pdf_url") or place.get("landing_page_url") or "",
        "license": place.get("license") or "",
        "cited_by": work.get("cited_by_count", 0),
        "abstract": abstract(work),
        "references": [r.rsplit("/", 1)[-1] for r in work.get("referenced_works") or []],
    }


def openalex(filters):
    """Return all the records for one filter, and the number that the server reports.

    Without an API key, the server gives the first 10,000 records, 200 on each page.
    """
    first = get(OPENALEX, {"filter": filters, "per-page": 200})
    count = first["meta"]["count"]
    works = [record(w) for w in first["results"]]
    rest = [
        {"filter": filters, "per-page": 200, "page": number}
        for number in range(2, min(count, 10000) // 200 + 2)
    ]
    for page in several(lambda params: get(OPENALEX, params), rest):
        works += [record(w) for w in page["results"]]
    return works, count


def by_ids(kind, values):
    """Return the records for a list of DOIs or OpenAlex numbers."""
    groups = [f"{kind}:" + "|".join(values[i : i + 50]) for i in range(0, len(values), 50)]
    return [work for works, _ in several(openalex, groups) for work in works]


def terms(words):
    return "(" + " OR ".join(f'"{w}"' for w in words) + ")"


def passes(work):
    text = work["title"] + " . " + work["abstract"]
    tests = (PASS_MATERIAL, PASS_DEVICE, PASS_CIRCUIT)
    return all(t.search(text) for t in tests) and not FAIL_TITLE.search(work["title"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("/tmp/review_cache.json"))
    parser.add_argument("--seeds", type=Path, help="file with one OpenAlex number per line")
    args = parser.parse_args()

    log = {"date": datetime.date.today().isoformat(), "steps": []}
    records = {}

    def add(works, origin):
        new = 0
        for work in works:
            old = records.setdefault(work["openalex"], work | {"found_by": []})
            new += not old["found_by"]
            if origin not in old["found_by"]:
                old["found_by"].append(origin)
        return new

    query = " AND ".join(terms(t) for t in (MATERIAL, DEVICE, CIRCUIT))
    works, count = openalex(f"title_and_abstract.search:{query}")
    add(works, "openalex")
    log["steps"].append(
        {"source": "OpenAlex", "query": query, "server_count": count, "records": len(works)}
    )

    dois = []
    answers = several(
        lambda q: get(CROSSREF, {"query.bibliographic": q, "rows": 200, "select": "DOI,title"}),
        CROSSREF_QUERIES,
    )
    for query, answer in zip(CROSSREF_QUERIES, answers, strict=True):
        items = answer["message"]["items"]
        new = [
            i["DOI"].lower() for i in items if PASS_MATERIAL.search(" ".join(i.get("title", [])))
        ]
        dois += new
        log["steps"].append(
            {
                "source": "Crossref",
                "query": query,
                "records": len(items),
                "with_material_in_title": len(new),
            }
        )
    have = {w["doi"] for w in records.values()}
    missing = sorted({d for d in dois if d not in have and "," not in d and "|" not in d})
    new = add(by_ids("doi", missing), "crossref")
    log["steps"].append({"source": "Crossref", "query": "all, new records only", "records": new})

    if args.seeds:
        seeds = args.seeds.read_text().split()
        works = by_ids("openalex", seeds)
        backward = sorted({r for w in works for r in w["references"]})
        new = add(by_ids("openalex", backward), "references")
        log["steps"].append(
            {"source": "References", "seeds": len(works), "records": len(backward), "new": new}
        )
        citing = [w for found, _ in several(openalex, [f"cites:{s}" for s in seeds]) for w in found]
        new = add(citing, "citations")
        log["steps"].append(
            {
                "source": "Citations",
                "seeds": len(works),
                "records": len({w["openalex"] for w in citing}),
                "new": new,
            }
        )

    kept = [w for w in records.values() if passes(w)]
    log["unique_records"] = len(records)
    log["after_word_filter"] = len(kept)
    args.cache.write_text(json.dumps(list(records.values())))
    fields = [
        "openalex",
        "doi",
        "year",
        "title",
        "venue",
        "type",
        "language",
        "oa_status",
        "oa_url",
        "license",
        "cited_by",
        "found_by",
    ]
    with open(HERE / "records.csv", "w", newline="") as file:
        writer = csv.DictWriter(file, fields, extrasaction="ignore")
        writer.writeheader()
        for work in sorted(kept, key=lambda w: (str(w["year"]), w["openalex"])):
            writer.writerow(work | {"found_by": " ".join(work["found_by"])})
    (HERE / "search_log.json").write_text(json.dumps(log, indent=2) + "\n")
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()

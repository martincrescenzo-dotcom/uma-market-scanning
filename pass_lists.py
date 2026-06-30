#!/usr/bin/env python3
"""
pass_lists.py — optional per-run PASS hand-off, projected from a verified harvest.

The single source of truth is `master_contacts.csv`. It already holds every
person with their `state` (PASS / FAIL / NEEDS_REVIEW / ENRICHED / …) and the
verifier's `notes` (why a FAIL failed). There are deliberately NO standing
roster files (no master_pass.csv / master_fail.csv) and NO per-day fail files —
to see PASS or FAIL, filter the master by `state`, e.g.:

    python -c "import csv;[print(r['state'],r['first_name'],r['last_name'],r['notes']) \
        for r in csv.DictReader(open('master_contacts.csv',encoding='utf-8')) \
        if r['state']=='FAIL']"

This tool remains only to emit a one-off PASS slice for a SPECIFIC verified
harvest (handy when handing one batch to someone). It writes nothing unless you
pass --harvest. Enrichment does NOT read this — it reads the master's PASS state.

Usage:
  python pass_lists.py --harvest harvests/harvest_XXXX.csv   # that run's _PASS.csv
"""

import argparse
import csv
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
from master_store import normalize_url


def parse_name(title: str):
    raw = title.split(" - ", 1)[0].split(" – ", 1)[0].strip()
    w = raw.split()
    return (w[0] if w else "", " ".join(w[1:]) if len(w) > 1 else "")


def write_run_pass(harvest_path: str) -> str:
    rows = list(csv.DictReader(open(harvest_path, encoding="utf-8")))
    pas = [r for r in rows if r.get("verification_status") == "PASS"]
    # dedup within the run by NORMALIZED URL (same person can hit multiple dorks
    # under different encodings/subdomains — raw-string compare would miss those)
    seen, out = set(), []
    for r in pas:
        k = normalize_url(r["url"])
        if k in seen:
            continue
        seen.add(k)
        first, last = parse_name(r.get("title", ""))
        out.append({"first_name": first, "last_name": last, "url": r["url"],
                    "dork_id": r.get("dork_id", ""), "notes": r.get("notes", "")})
    stem = os.path.splitext(harvest_path)[0]
    path = f"{stem}_PASS.csv"
    cols = ["first_name", "last_name", "url", "dork_id", "notes"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader(); w.writerows(out)
    print(f"per-run PASS: {len(out)} contacts → {path}")
    return path


def main():
    ap = argparse.ArgumentParser(description="Optional per-run PASS slice (master is the truth)")
    ap.add_argument("--harvest", help="Verified harvest CSV → write its <stem>_PASS.csv")
    args = ap.parse_args()
    if not args.harvest:
        sys.exit("Nothing to do: the master is the single roster. Filter "
                 "master_contacts.csv by state (see module docstring), or pass "
                 "--harvest <csv> for a one-off per-run PASS slice.")
    write_run_pass(args.harvest)


if __name__ == "__main__":
    main()

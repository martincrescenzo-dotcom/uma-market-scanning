#!/usr/bin/env python3
"""
sync_master.py — fold every artifact into master_contacts.csv.

Idempotent: run it as often as you like. It scans harvests, verified harvests,
the intermediate flagged/ready files, and the enriched outputs, maps each row's
columns flexibly (schemas differ across the project's history), and upserts each
person into the master with the correct state. Re-running never double-counts
(dedup is by normalized URL) and never regresses a person's state.

It also appends two yield logs that drive the daily protocol:
  logs/batch_log.csv  — one line per sync: totals + master state breakdown
  logs/dork_yield.csv — per (harvest_file × dork_id): gross vs new-unique

Usage:
  python sync_master.py                 # ingest everything, write master + logs
  python sync_master.py --dry-run       # report what would change, write nothing
  python sync_master.py --rebuild       # start the master from scratch first
"""

import argparse
import csv
import glob
import os
import sys
from datetime import datetime

try:                                  # Windows consoles default to cp1252
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from master_store import MasterStore, MASTER_FILE, normalize_url, is_profile_url
import categories

LOG_DIR = "logs"


# Source globs, in ingest order (cheap → authoritative). Later sources refine
# state via monotonic upsert, so order only affects provenance ties, not state.
SOURCES = [
    "harvests/harvest_*.csv",
    "intermediate/harvest_*_flagged.csv",
    "intermediate/enrichment_ready*.csv",
    "enriched/enriched_*.csv",
    "enriched/enrichment_ready_results.csv",
]


def _first(row: dict, *names) -> str:
    for n in names:
        v = row.get(n)
        if v not in (None, ""):
            return v.strip()
    return ""


def _split_name(title: str) -> tuple[str, str]:
    """'First Last - Role chez Co' / 'First Last – Role' → ('First', 'Last ...').
    The one place names are parsed from a harvest title, so the master always
    carries a name even for harvest-only cohorts (no first_name column)."""
    raw = title.split(" - ", 1)[0].split(" – ", 1)[0].strip()
    w = raw.split()
    return (w[0] if w else "", " ".join(w[1:]) if len(w) > 1 else "")


def derive_state(row: dict, email: str, is_enriched_source: bool) -> str:
    """Map a heterogeneous source row to a master state."""
    if email:
        return "ENRICHED"
    if is_enriched_source:
        return "NO_CONTACT"               # came from an enriched file but no email
    status = _first(row, "verification_status", "status").upper()
    if status == "PASS":
        return "PASS"
    if status.startswith("FAIL"):
        return "FAIL"
    if status in ("NEEDS_REVIEW", "NEEDS_ENRICH"):   # NEEDS_ENRICH = legacy name
        return "NEEDS_REVIEW"
    return "HARVESTED"


def ingest_file(path: str, store: MasterStore, dork_yield: dict) -> dict:
    """Upsert one source file. Returns {gross, new, profiles} for this file."""
    is_enriched_source = path.replace("\\", "/").split("/")[0] == "enriched"
    stats = {"gross": 0, "new": 0, "profiles": 0}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            url = _first(row, "url", "linkedin_url")
            if not url or not is_profile_url(url):
                continue
            stats["gross"] += 1
            stats["profiles"] += 1

            email = _first(row, "most_probable_email")
            all_emails = _first(row, "all_emails")
            email = email or all_emails
            state = derive_state(row, email, is_enriched_source)
            dork_id = _first(row, "dork_id", "dork")
            # No 'module' column in harvests → derive from dork_id prefix
            # (e.g. '2A.D003' -> '2'); fall back to '1' only if truly unknown.
            module = _first(row, "module")
            if not module:
                module = dork_id[0] if (dork_id and dork_id[0].isdigit()) else "1"

            # Names: explicit columns win; otherwise parse from the harvest title.
            first_name = _first(row, "first_name", "firstname")
            last_name = _first(row, "last_name", "lastname")
            if not (first_name or last_name):
                first_name, last_name = _split_name(_first(row, "title"))

            is_new = store.upsert(
                url,
                state=state,
                module=module,
                dork_id=dork_id,
                harvest_date=_first(row, "harvest_date"),
                verification_status=_first(row, "verification_status", "status"),
                hook_density=_first(row, "hook_density"),
                route_to_module=_first(row, "route_to_module"),
                first_name=first_name,
                last_name=last_name,
                company=_first(row, "company"),
                most_probable_email=_first(row, "most_probable_email"),
                all_emails=all_emails,
                most_probable_phone=_first(row, "most_probable_phone"),
                phones=_first(row, "phones"),
                notes=_first(row, "notes"),
            )
            if is_new:
                stats["new"] += 1

            # per-dork yield is only meaningful for raw harvest files
            if dork_id and "harvest_" in path and "_flagged" not in path:
                key = (os.path.basename(path), dork_id)
                d = dork_yield.setdefault(key, {"gross": 0, "new": 0})
                d["gross"] += 1
                d["new"] += int(is_new)
    return stats


def write_logs(totals: dict, store: MasterStore, dork_yield: dict):
    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    counts = store.counts_by_state()

    batch_path = os.path.join(LOG_DIR, "batch_log.csv")
    new_file = not os.path.exists(batch_path)
    fields = ["timestamp", "files", "gross_rows", "new_people", "master_total"] + \
             [s.lower() for s in counts]
    with open(batch_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new_file:
            w.writeheader()
        rec = {
            "timestamp": ts,
            "files": totals["files"],
            "gross_rows": totals["gross"],
            "new_people": totals["new"],
            "master_total": sum(counts.values()),
        }
        rec.update({s.lower(): n for s, n in counts.items()})
        w.writerow(rec)

    yield_path = os.path.join(LOG_DIR, "dork_yield.csv")
    new_file = not os.path.exists(yield_path)
    with open(yield_path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["timestamp", "harvest_file", "dork_id",
                                          "gross", "new_unique"])
        if new_file:
            w.writeheader()
        for (hfile, dork_id), d in sorted(dork_yield.items()):
            w.writerow({"timestamp": ts, "harvest_file": hfile, "dork_id": dork_id,
                        "gross": d["gross"], "new_unique": d["new"]})


def main():
    ap = argparse.ArgumentParser(description="Fold all artifacts into master_contacts.csv")
    ap.add_argument("--dry-run", action="store_true", help="Report only, write nothing")
    ap.add_argument("--rebuild", action="store_true", help="Start master from scratch")
    args = ap.parse_args()

    if args.rebuild and not args.dry_run and os.path.exists(MASTER_FILE):
        os.remove(MASTER_FILE)

    store = MasterStore()
    before = len(store.rows)

    files = []
    for pattern in SOURCES:
        files.extend(sorted(glob.glob(pattern)))

    totals = {"files": 0, "gross": 0, "new": 0}
    dork_yield: dict = {}
    for path in files:
        try:
            s = ingest_file(path, store, dork_yield)
        except OSError as e:
            print(f"  skip {path}: {e}")
            continue
        totals["files"] += 1
        totals["gross"] += s["gross"]
        totals["new"] += s["new"]
        print(f"  {path}: {s['profiles']} profile rows, {s['new']} new")

    counts = store.counts_by_state()
    print(f"\nMaster: {before} → {len(store.rows)} people "
          f"(+{len(store.rows) - before} this sync)")
    print("  by state: " + "  ".join(f"{s}={counts[s]}" for s in counts if counts[s]))

    labeled = categories.apply_to_master(store)   # natural-language category on ENRICHED rows
    print(f"  category labeled on {labeled} ENRICHED contacts")

    if args.dry_run:
        print("\nDRY RUN — master_contacts.csv and logs NOT written.")
        return

    store.save()
    write_logs(totals, store, dork_yield)
    print(f"\nWrote {MASTER_FILE} and logs/ (batch_log.csv, dork_yield.csv)")


if __name__ == "__main__":
    main()

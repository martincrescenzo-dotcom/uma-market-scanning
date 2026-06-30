#!/usr/bin/env python3
"""
export_ready.py — the deliverable is a PROJECTION of the master, never a file
you edit by hand. Filters master_contacts.csv to enriched contacts with a real
email, carries provenance, and is deduped by construction (one row per person).

Usage:
  python export_ready.py                       # → enriched/export_ready_<date>.csv
  python export_ready.py --state PASS          # export a different state slice
  python export_ready.py --out path.csv
"""

import argparse
import csv
import os
import sys
from datetime import date

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from master_store import MasterStore, STATE_RANK

EXPORT_COLUMNS = [
    "first_name", "last_name", "company", "raw_url",
    "most_probable_email", "all_emails", "most_probable_phone", "phones",
    "hook_density", "module", "dork_id", "harvest_date", "notes",
]


def main():
    ap = argparse.ArgumentParser(description="Project master_contacts.csv to an export view")
    ap.add_argument("--state", default="ENRICHED",
                    help="State to export (default ENRICHED). Use ALL for everything.")
    ap.add_argument("--require-email", action="store_true", default=True)
    ap.add_argument("--no-require-email", dest="require_email", action="store_false")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    store = MasterStore()
    rows = []
    for r in store.rows.values():
        if args.state != "ALL" and r.get("state") != args.state:
            continue
        if args.require_email and not (r.get("most_probable_email") or r.get("all_emails")):
            continue
        rows.append(r)

    rows.sort(key=lambda r: (-STATE_RANK.get(r.get("state", ""), 0),
                             r.get("company", ""), r.get("last_name", "")))

    out = args.out or os.path.join("enriched", f"export_ready_{date.today():%Y%m%d}.csv")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=EXPORT_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    print(f"Exported {len(rows)} contacts (state={args.state}, "
          f"email_required={args.require_email}) → {out}")


if __name__ == "__main__":
    main()

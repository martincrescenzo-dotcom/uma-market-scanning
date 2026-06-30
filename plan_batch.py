#!/usr/bin/env python3
"""
plan_batch.py — pick the day's dork slice. NOT random.

The slice is chosen by an explicit two-phase policy:

  PHASE 1 — EXPLORATION (cold registry).
  You cannot allocate intelligently before you know each dork's real yield. So
  any dork that has never produced a measured new-unique count is top priority.
  Run breadth-first until every active dork has at least one logged run.

  PHASE 2 — EXPLOITATION (warm registry).
  Once dorks have history (logs/dork_yield.csv), score each by its expected NEW
  yield — recent new-unique, decayed for staleness — times a module-depth
  weight. Run the highest-scoring dorks; skip exhausted/dead; let thin dorks
  starve. This is "dive deeper in deep populations, limit others" made literal.

The slice SIZE is not a magic number. 15-30 dorks is the default because it
keeps Agent 2 (verify) within a single ~15-30 min run and the credit spend
bounded. The real target is "expected new-uniques ≈ your daily verify+enrich
capacity" — tune --size to that, don't worship 20.

Usage:
  python plan_batch.py                      # all modules, default size
  python plan_batch.py --module 3 --size 25
  python plan_batch.py --emit-ids           # print comma-joined ids for --dork-id
"""

import argparse
import csv
import os
import sys
from collections import defaultdict

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# Module depth weights. Raise a module to harvest it harder; lower to park it.
# Start equal; re-weight from logs/batch_log.csv PASS-rate per module as data lands.
MODULE_WEIGHT = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0}

RUNNABLE = {"active"}            # 'backup' only via run_dorks --include-backup
PARKED = {"exhausted", "dead", "skipped"}


def load_yield_history() -> dict:
    """dork_id -> recent new_unique (last logged run wins)."""
    hist = {}
    path = "logs/dork_yield.csv"
    if not os.path.exists(path):
        return hist
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):          # file is append-order = chronological
            try:
                hist[row["dork_id"]] = int(row["new_unique"])
            except (ValueError, KeyError):
                continue
    return hist


def score(row: dict, hist: dict) -> tuple:
    """Sort key (higher first). Phase 1 unrun dorks beat all Phase 2 dorks."""
    module = int(row.get("module", 1) or 1)
    weight = MODULE_WEIGHT.get(module, 1.0)
    seen = row["dork_id"] in hist
    if not seen:
        # exploration: never measured → run it, biased by module weight
        return (1, weight, 0)
    # exploitation: expected new yield × module weight
    return (0, hist[row["dork_id"]] * weight, hist[row["dork_id"]])


def main():
    ap = argparse.ArgumentParser(description="Pick the day's dork slice")
    ap.add_argument("--module", type=int, default=None, help="Limit to one module")
    ap.add_argument("--size", type=int, default=20, help="Dorks in the slice")
    ap.add_argument("--emit-ids", action="store_true",
                    help="Print only comma-joined dork_ids (feed to run_dorks --dork-id)")
    args = ap.parse_args()

    hist = load_yield_history()
    modules = [args.module] if args.module else [1, 2, 3, 4, 5, 6]

    candidates = []
    for m in modules:
        reg = f"module{m}_dork_registry.csv"
        if not os.path.exists(reg):
            continue
        with open(reg, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if (row.get("status") or "").strip().lower() in RUNNABLE:
                    candidates.append(row)

    candidates.sort(key=lambda r: score(r, hist), reverse=True)
    slice_ = candidates[:args.size]

    if args.emit_ids:
        print(",".join(r["dork_id"] for r in slice_))
        return

    n_explore = sum(1 for r in slice_ if r["dork_id"] not in hist)
    print(f"Slice: {len(slice_)} dorks  ({n_explore} exploration, "
          f"{len(slice_) - n_explore} by yield)\n")
    by_mod = defaultdict(list)
    for r in slice_:
        by_mod[int(r.get("module", 1) or 1)].append(r)
    for m in sorted(by_mod):
        ids = ", ".join(f"{r['dork_id']}({hist.get(r['dork_id'], '·')})" for r in by_mod[m])
        print(f"  M{m}: {ids}")
    print("\n(value in parens = last logged new-unique; '·' = never run)")
    print("Run it:  python run_dorks.py --module N --dork-id "
          "$(python plan_batch.py --module N --emit-ids)")


if __name__ == "__main__":
    main()

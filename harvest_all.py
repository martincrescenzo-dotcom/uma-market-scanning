#!/usr/bin/env python3
"""
harvest_all.py — unsupervised, methodical, crash-proof sweep of the COLD dork
inventory.

Design goals (per the operating contract + explicit user directive):

  * NO SILENT STOPS. Every dork runs in its OWN subprocess. A crash, hang, or
    non-zero exit on any single dork is caught, logged, and skipped — it can
    never take down the rest of the run. A per-dork wall-clock timeout kills a
    hung dork rather than letting it freeze the day.
  * NOT BERZERK. Strictly sequential — one dork after the other. It relies on
    run_dorks.py's own between-call rate-limit pacing and adds a short pause
    between dorks. No parallelism, no flooding.
  * METHODICAL + AUDITABLE. Every step is logged (unbuffered) to both stdout and
    a timestamped logs/harvest_all_*.log with a heartbeat per dork, so progress
    is always visible and the run is resumable by inspection.
  * APPEND-ONLY + IDEMPOTENT. Harvests dedup against master_contacts.csv via
    run_dorks. Folds everything into the master with sync_master.py at the end.

Scope: modules 3,4,5,6 (never harvested). Module 1 is exhausted, module 2 ran
2026-06-20 — re-running them only manufactures duplicates. Override with --modules.
"""

import argparse
import csv
import os
import subprocess
import sys
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

DEFAULT_MODULES = [3, 4, 5, 6]
PER_DORK_TIMEOUT = 420        # s — a single dork (all geos x 2 pages) never needs this long
PAUSE_BETWEEN_DORKS = 5       # s — methodical spacing on top of run_dorks' own pacing
PYTHON = sys.executable or "python"

_STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
_LOG_PATH = os.path.join("logs", f"harvest_all_{_STAMP}.log")


def log(msg: str) -> None:
    """Write a timestamped line to stdout AND the run log, flushed immediately."""
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def active_dorks(module: int) -> list:
    """Active dork_ids for a module, in registry order."""
    path = f"module{module}_dork_registry.csv"
    if not os.path.exists(path):
        log(f"WARN  registry not found: {path} — module {module} skipped")
        return []
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (row.get("status") or "").strip().lower() == "active":
                out.append(row["dork_id"])
    return out


def run_one_dork(module: int, dork_id: str) -> str:
    """Run a single dork in an isolated subprocess. Returns a short outcome tag.
    NEVER raises — every failure mode is caught and turned into a logged tag."""
    cmd = [PYTHON, "-u", "run_dorks.py", "--module", str(module),
           "--dork-id", dork_id]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=PER_DORK_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        log(f"  TIMEOUT  {dork_id} exceeded {PER_DORK_TIMEOUT}s — killed, continuing")
        return "timeout"
    except Exception as e:  # noqa: BLE001 — orchestrator must survive anything
        log(f"  ERROR    {dork_id} subprocess failed: {type(e).__name__}: {e} — continuing")
        return "error"

    # Surface run_dorks' own summary/error lines into our log without dumping everything.
    tail = [ln for ln in (proc.stdout or "").splitlines() if ln.strip()]
    summary = next((ln for ln in reversed(tail) if "rows this run" in ln or "Done." in ln), None)
    if summary:
        log(f"  ok       {dork_id}: {summary.strip()}")
    else:
        # No summary line — show the last informative line so nothing is silent.
        last = tail[-1].strip() if tail else "(no output)"
        log(f"  ran      {dork_id} [exit {proc.returncode}]: {last}")
    if proc.returncode != 0:
        err = (proc.stderr or "").strip().splitlines()
        log(f"  WARN     {dork_id} exit {proc.returncode}: {err[-1] if err else 'see log'}")
        return "nonzero"
    return "ok"


def main() -> None:
    ap = argparse.ArgumentParser(description="Crash-proof sequential sweep of cold dorks")
    ap.add_argument("--modules", default=",".join(map(str, DEFAULT_MODULES)),
                    help="Comma-separated module numbers (default: cold modules 3,4,5,6)")
    ap.add_argument("--no-sync", action="store_true",
                    help="Skip the final sync_master.py fold")
    args = ap.parse_args()
    modules = [int(m) for m in args.modules.split(",") if m.strip()]

    os.makedirs("logs", exist_ok=True)
    worklist = [(m, d) for m in modules for d in active_dorks(m)]
    log(f"=== harvest_all START — {len(worklist)} dorks across modules {modules} ===")
    log(f"=== log: {_LOG_PATH} | per-dork timeout {PER_DORK_TIMEOUT}s | "
        f"pause {PAUSE_BETWEEN_DORKS}s ===")

    tally = {}
    for i, (module, dork_id) in enumerate(worklist, 1):
        log(f"[{i}/{len(worklist)}] M{module} {dork_id} ...")
        outcome = run_one_dork(module, dork_id)
        tally[outcome] = tally.get(outcome, 0) + 1
        if i < len(worklist):
            import time
            time.sleep(PAUSE_BETWEEN_DORKS)

    log(f"=== harvest done — outcomes: {tally} ===")

    if args.no_sync:
        log("=== --no-sync set; skipping master fold. Run sync_master.py manually. ===")
        return

    log("=== folding into master_contacts.csv (sync_master.py) ===")
    try:
        proc = subprocess.run([PYTHON, "-u", "sync_master.py"],
                              capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=600)
        for ln in (proc.stdout or "").splitlines():
            if ln.strip():
                log(f"  sync| {ln.rstrip()}")
        if proc.returncode != 0:
            log(f"  WARN sync exited {proc.returncode}: {(proc.stderr or '').strip()[-300:]}")
    except Exception as e:  # noqa: BLE001
        log(f"  ERROR sync_master failed: {type(e).__name__}: {e} — run it manually")

    log("=== harvest_all COMPLETE ===")


if __name__ == "__main__":
    main()

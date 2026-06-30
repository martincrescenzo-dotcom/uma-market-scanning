#!/usr/bin/env python3
"""
agent2_verifier.py — Module N harvest verifier (Agent 2).

Reads a raw harvest CSV from run_dorks.py and classifies each row through two
filter gates, writing the result back into the SAME CSV in place (so Agent 3 /
agent3_fullenrich.py can read PASS rows straight from url/title/snippet):

  Gate 1 — institution prestige   (whitelist-first, else Claude)
  Gate 2 — personal agency        (Claude; MECE routing to other modules)
  Gate 3 — hook density           NOT automated. hook_density is left BLANK;
                                   the human ranks PASS rows by hand.

Statuses written to verification_status:
  PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE / NEEDS_REVIEW / ERROR

NEEDS_REVIEW = current employer not determinable from title+snippet. Missing
data is a deferral to enrichment/human, NOT a rejection.

Inputs (working directory):
  harvests/harvest_*.csv            — raw harvest (default: latest)
  module{N}_prestige_whitelist.csv  — Gate 1 whitelist
  module{N}_verification_spec.md    — Gate 1 & 2 criteria (verbatim into prompts)
  module{N}_icp.md                  — MECE exclusions for WRONG_MODULE routing
  .env                              — ANTHROPIC_API_KEY (required; no SerpAPI)

Usage:
  python agent2_verifier.py --harvest harvests/harvest_20260614.csv
  python agent2_verifier.py --module 1            # latest harvest, module 1
  python agent2_verifier.py --dry-run             # classify nothing, just report
  python agent2_verifier.py --reverify            # re-do already-verified rows
  python agent2_verifier.py --limit 50            # first 50 unverified (testing)

Requires the `anthropic` SDK (pip install anthropic).
"""

import argparse
import csv
import glob
import json
import os
import re
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# Windows consoles default to cp1252; titles carry accented/JP characters.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

MODEL = "claude-sonnet-4-6"   # classification, not generation — Sonnet is enough
MAX_WORKERS = 5               # concurrency cap (agent rule 5)
MAX_TOKENS = 400              # JSON verdict is small
SNIPPET_CAP = 1500            # ~token budget guard (agent rule 4)
FLUSH_EVERY = 25              # write-back cadence for resumability
NEW_COLUMNS = ["verification_status", "hook_density", "route_to_module", "notes"]

_write_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# .env loader (no python-dotenv dependency)
# --------------------------------------------------------------------------- #
def load_env(path=".env"):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


# --------------------------------------------------------------------------- #
# Spec / ICP / whitelist loading
# --------------------------------------------------------------------------- #
def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def extract_section(text, start_needle, stop_prefixes):
    """Return the block of `text` from the line containing start_needle up to
    (but not including) the next line starting with any of stop_prefixes. Falls
    back to '' if the start marker is not found."""
    lines = text.splitlines()
    needle = start_needle.lower()
    # Prefer a markdown header line (e.g. '### Gate 2 — ...') over a prose
    # mention of the same words in an intro paragraph.
    start = next((i for i, ln in enumerate(lines)
                  if ln.lstrip().startswith("#") and needle in ln.lower()), None)
    if start is None:
        start = next((i for i, ln in enumerate(lines) if needle in ln.lower()), None)
    if start is None:
        return ""
    out = [lines[start]]
    for ln in lines[start + 1:]:
        if any(ln.startswith(p) for p in stop_prefixes):
            break
        out.append(ln)
    return "\n".join(out).strip()


def load_criteria(module):
    """Pull Gate 1 / Gate 2 criteria from the verification spec and the MECE
    exclusions from the ICP. Robust across modules; falls back to the whole
    file if a section header can't be located."""
    spec = read_text(f"module{module}_verification_spec.md")
    icp = read_text(f"module{module}_icp.md")
    gate1 = extract_section(spec, "Gate 1", ["### Gate 2", "## ", "---"]) or spec
    gate2 = extract_section(spec, "Gate 2", ["### Gate 3", "## ", "---"]) or spec
    mece = extract_section(icp, "MECE", ["## ", "---"]) or ""
    return gate1, gate2, mece


def normalize(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", (s or "").lower())).strip()


def load_whitelist(module):
    """Return list of (normalized_institution, whitelist_id), longest first, so
    a substring scan prefers the most specific match. Names <5 chars are dropped
    to avoid spurious substring hits — those fall through to the Claude call."""
    rows = []
    with open(f"module{module}_prestige_whitelist.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            inst = normalize(r.get("institution"))
            if len(inst) >= 5:
                rows.append((inst, (r.get("whitelist_id") or "").strip()))
    rows.sort(key=lambda x: len(x[0]), reverse=True)
    return rows


def whitelist_hit(haystack, whitelist):
    h = normalize(haystack)
    for inst, wid in whitelist:
        if inst in h:
            return wid or inst
    return None


# --------------------------------------------------------------------------- #
# Title parsing helpers
# --------------------------------------------------------------------------- #
def split_title(title):
    """LinkedIn titles vary wildly and are often truncated. Standard shape is
    'Name - Role - Institution | LinkedIn', but many are 'Name - Role' (no
    employer) or use an em dash. Return (role_segment, full) best-effort; the
    Claude gates do the real extraction, this is only for the prompt context."""
    t = re.split(r"\s*\|\s*LinkedIn.*$", title)[0].strip()
    # normalise the various dash separators to ' - '
    t = re.sub(r"\s+[–—]\s+", " - ", t)
    return t


# --------------------------------------------------------------------------- #
# Claude
# --------------------------------------------------------------------------- #
def build_prompts(gate1, gate2, mece):
    g1_sys = (
        "You decide whether a person's CURRENT employer passes an institution-"
        "prestige gate for a luxury food & beverage outreach pipeline.\n\n"
        "CRITERIA (verbatim from the verification spec):\n"
        f"{gate1}\n\n"
        "ADDITIONAL RULINGS:\n"
        "- Luxury hotel chains ARE in scope: a property of Ritz-Carlton, Four "
        "Seasons, Mandarin Oriental, Aman, Peninsula, Belmond, etc. PASSES when "
        "it meets a recognised mark (Forbes 5-Star, Leading Hotels of the World, "
        "Michelin dining). Do not reject merely for being a chain rather than an "
        "independent maison. Mass-market/airport/business hotels still FAIL.\n"
        "- The snippet is UNRELIABLE for the current employer: it may omit it or "
        "lead with a PAST employer. If you cannot identify the CURRENT employer "
        "with reasonable confidence, return NEEDS_REVIEW — do NOT guess and do "
        "NOT fail.\n\n"
        'Return ONLY minified JSON: {"gate1":"PASS"|"FAIL"|"NEEDS_REVIEW",'
        '"institution":"<current employer or empty>","reasoning":"one sentence"}'
    )
    g2_sys = (
        "You decide whether a person has personal agency (decision authority or "
        "demonstrable access to it) for a luxury food & beverage outreach "
        "pipeline, and whether they actually belong to a different module.\n\n"
        "CRITERIA (verbatim from the verification spec):\n"
        f"{gate2}\n\n"
        "MECE EXCLUSIONS — route to another module instead of passing:\n"
        f"{mece}\n\n"
        "Map: chef/kitchen/culinary creation -> 3; founder/distributor/broker/"
        "investor -> 6; F&F house employee (sourcer/perfumer/flavorist) -> 2; "
        "academic (research) -> 4; writer/journalist -> 5.\n\n"
        'Return ONLY minified JSON: {"gate2":"PASS"|"FAIL"|"WRONG_MODULE",'
        '"route_to_module":null|2|3|4|5|6,"reasoning":"one sentence"}'
    )
    return g1_sys, g2_sys


def claude_json(client, system, user):
    """One Claude call returning parsed JSON. Raises on API or parse failure
    (caller turns that into an ERROR row — no retries, per agent rule 6)."""
    resp = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    text = "".join(getattr(b, "text", "") for b in resp.content)
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError(f"no JSON in Claude response: {text[:160]!r}")
    return json.loads(m.group(0))


def verify_row(row, client, whitelist, g1_sys, g2_sys):
    """Classify one row. Pure function (no shared mutation): returns
    (result_dict, log_dict). result_dict has the four NEW_COLUMNS."""
    title = (row.get("title") or "").strip()
    snippet = (row.get("snippet") or "")[:SNIPPET_CAP]
    url = (row.get("url") or "").strip()
    log = {"url": url, "title": title}

    def result(status, notes, route=""):
        return ({"verification_status": status, "hook_density": "",
                 "route_to_module": str(route) if route else "", "notes": notes[:300]}, log)

    if not title or normalize(title) in ("", "linkedin"):
        log["error"] = "title empty / unparseable"
        return result("ERROR", "title empty or unparseable — could not extract institution/role")

    ctx = f"LinkedIn title: {split_title(title)}\nSnippet: {snippet}"

    # ---- Gate 1: whitelist-first, else Claude --------------------------------
    wid = whitelist_hit(f"{title} {snippet}", whitelist)
    if wid:
        log["gate1"] = {"decision": "PASS", "via": "whitelist", "whitelist_id": wid}
        g1_reason = f"whitelist match: {wid}"
    else:
        g1 = claude_json(client, g1_sys, ctx)
        decision = (g1.get("gate1") or "").upper()
        g1_reason = g1.get("reasoning", "")
        log["gate1"] = {"decision": decision, "institution": g1.get("institution", ""),
                        "reasoning": g1_reason, "via": "claude"}
        if decision == "NEEDS_REVIEW":
            return result("NEEDS_REVIEW", g1_reason or "current employer not determinable from snippet")
        if decision == "FAIL":
            return result("FAIL_GATE1", g1_reason or "institution fails prestige gate")
        if decision != "PASS":
            log["error"] = f"unexpected gate1 value: {decision!r}"
            return result("ERROR", f"unexpected Gate 1 verdict: {decision!r}")

    # ---- Gate 2: personal agency + MECE routing ------------------------------
    g2 = claude_json(client, g2_sys, ctx)
    decision = (g2.get("gate2") or "").upper()
    g2_reason = g2.get("reasoning", "")
    route = g2.get("route_to_module")
    log["gate2"] = {"decision": decision, "route_to_module": route, "reasoning": g2_reason}
    if decision == "WRONG_MODULE":
        return result("WRONG_MODULE", g2_reason or "belongs to another module", route or "")
    if decision == "FAIL":
        return result("FAIL_GATE2", g2_reason or "insufficient personal agency")
    if decision == "PASS":
        note = f"G1: {g1_reason} | G2: {g2_reason}".strip(" |")
        return result("PASS", note)
    log["error"] = f"unexpected gate2 value: {decision!r}"
    return result("ERROR", f"unexpected Gate 2 verdict: {decision!r}")


# --------------------------------------------------------------------------- #
# Harvest IO
# --------------------------------------------------------------------------- #
def latest_harvest(output_dir="harvests"):
    files = sorted(glob.glob(os.path.join(output_dir, "harvest_*.csv")),
                   key=os.path.getmtime, reverse=True)
    # exclude already-suffixed derivatives so --harvest default is a raw harvest
    files = [f for f in files if not f.endswith(("_verified.csv", "_flagged.csv"))]
    return files[0] if files else None


def read_harvest(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    for col in NEW_COLUMNS:
        if col not in fieldnames:
            fieldnames.append(col)
    for r in rows:
        for col in NEW_COLUMNS:
            r.setdefault(col, "")
    return fieldnames, rows


def flush(path, fieldnames, rows):
    with _write_lock:
        tmp = path + ".tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        os.replace(tmp, path)


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Module N harvest verifier (Agent 2).")
    ap.add_argument("--module", type=int, default=1)
    ap.add_argument("--harvest", default=None, help="Harvest CSV (default: latest in harvests/)")
    ap.add_argument("--dry-run", action="store_true", help="Report what would run; no Claude calls, no write-back")
    ap.add_argument("--reverify", action="store_true", help="Re-process already-verified rows")
    ap.add_argument("--limit", type=int, default=None, help="Process only the first N rows needing verification")
    args = ap.parse_args()

    load_env()

    harvest_path = args.harvest or latest_harvest()
    if not harvest_path or not os.path.exists(harvest_path):
        sys.exit("No harvest CSV found. Pass --harvest or run run_dorks.py first.")

    for ref in (f"module{args.module}_verification_spec.md",
                f"module{args.module}_prestige_whitelist.csv",
                f"module{args.module}_icp.md"):
        if not os.path.exists(ref):
            sys.exit(f"Missing reference file: {ref}")

    fieldnames, rows = read_harvest(harvest_path)
    whitelist = load_whitelist(args.module)
    gate1, gate2, mece = load_criteria(args.module)

    needs = [i for i, r in enumerate(rows)
             if args.reverify or not (r.get("verification_status") or "").strip()]
    already = len(rows) - len(needs)            # genuinely already-verified (pre-limit)
    todo = needs[:args.limit] if args.limit else needs
    deferred = len(needs) - len(todo)           # left for a later run by --limit

    print(f"Harvest:    {harvest_path}")
    print(f"Module:     {args.module}  |  whitelist institutions: {len(whitelist)}")
    print(f"Rows:       {len(rows)} total  |  already verified: {already}  |  to process: {len(todo)}"
          + (f"  |  deferred by --limit: {deferred}" if deferred else ""))

    if not todo:
        print("Nothing to verify.")
        return

    if args.dry_run:
        wl = sum(1 for i in todo if whitelist_hit(f"{rows[i].get('title','')} {rows[i].get('snippet','')}", whitelist))
        print(f"\n[dry-run] {len(todo)} rows would be processed.")
        print(f"          ~{wl} expected whitelist Gate-1 passes (no Claude call).")
        print(f"          up to ~{2*len(todo) - wl} Claude calls (Gate 1 miss => 2 calls, hit => 1).")
        return

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        sys.exit("ANTHROPIC_API_KEY not set. Add it to .env (the verifier needs no SerpAPI key).")

    try:
        from anthropic import Anthropic
    except ImportError:
        sys.exit("The 'anthropic' package is required: pip install anthropic")
    client = Anthropic(api_key=api_key, max_retries=0)

    g1_sys, g2_sys = build_prompts(gate1, gate2, mece)
    logs = []
    done = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(verify_row, rows[i], client, whitelist, g1_sys, g2_sys): i for i in todo}
        for fut in as_completed(futs):
            i = futs[fut]
            try:
                res, log = fut.result()
            except Exception as e:  # noqa: BLE001 — no retries; mark ERROR, continue
                res = {"verification_status": "ERROR", "hook_density": "",
                       "route_to_module": "", "notes": f"{type(e).__name__}: {e}"[:300]}
                log = {"url": rows[i].get("url", ""), "error": str(e)}
            rows[i].update(res)
            logs.append(log)
            done += 1
            if done % FLUSH_EVERY == 0:
                flush(harvest_path, fieldnames, rows)
                print(f"  ... {done}/{len(todo)} verified (checkpoint saved)")

    flush(harvest_path, fieldnames, rows)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(os.path.dirname(harvest_path) or ".", f"verification_log_{stamp}.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

    # --- summary (agent rule: print gate failure breakdown) -------------------
    status = Counter((rows[i].get("verification_status") or "").strip() for i in todo)
    routes = Counter((rows[i].get("route_to_module") or "").strip()
                     for i in todo if (rows[i].get("verification_status") or "").strip() == "WRONG_MODULE")
    n = max(1, len(todo))
    print("\n=== Verification summary ===")
    for s in ("PASS", "FAIL_GATE1", "FAIL_GATE2", "WRONG_MODULE", "NEEDS_REVIEW", "ERROR"):
        if status.get(s):
            print(f"  {s:13} {status[s]:4}  ({100*status[s]//n}%)")
    if routes:
        print(f"  WRONG_MODULE routes: {dict(routes)}")
    print(f"\nWritten back -> {harvest_path}")
    print(f"Audit log    -> {log_path}")
    if status.get("FAIL_GATE1", 0) > 0.70 * n:
        print("\n[!] >70% FAIL_GATE1 — dorks are pulling wannabe-luxury institutions; tighten institution clusters toward whitelist IDs.")
    if status.get("FAIL_GATE2", 0) > 0.70 * n:
        print("\n[!] >70% FAIL_GATE2 — wrong seniority in title clusters; narrow titles or add negative filters.")
    if status.get("NEEDS_REVIEW", 0) > 0.40 * n:
        print("\n[!] High NEEDS_REVIEW — harvest snippets are thin on employer; these rows need profile enrichment before they can be judged.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
run_dorks.py — Module 1 pilot harvester.

Dorks in -> LinkedIn URLs out. Reads moduleN_dork_registry.csv, runs each
active dork against a search engine (2-page cap), writes
harvests/harvest_YYYYMMDD.csv, and updates the registry in place.

Engines:
  serpapi (default) — real Google. Takes full dorks as-is. ~2 searches/dork
                      (one per page). Best yield; watch the SerpAPI quota.
  brave             — Brave Search API. Cheap but thin index and a ~38-word
                      query cliff, so dorks are auto-chunked. Fallback only.

Stdlib only. No pip install needed.

Usage:
    python run_dorks.py --module 1                 # serpapi, 2 pages
    python run_dorks.py --module 1 --pages 1       # halve SerpAPI usage
    python run_dorks.py --module 1 --engine brave
    python run_dorks.py --module 1 --dry-run
    python run_dorks.py --module 1 --include-backup
    python run_dorks.py --module 1 --dork-id 1A.D001
"""

import argparse
import csv
import glob
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.error
from datetime import date, datetime

import master_store   # normalized dedup key + master contact store

# Windows consoles default to cp1252; dork strings contain JP/accented chars.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

BRAVE_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"
SERPAPI_ENDPOINT = "https://serpapi.com/search.json"
COUNT = 20            # 2-page cap (Brave count / SerpAPI 2x10). Do not exceed.
PAGE_SIZE = 10        # Google/SerpAPI results per page
SLEEP_SECONDS = 1.0   # Brave free tier: 1 query/second.
SERPAPI_SLEEP = 2.0   # pace between calls
RETRY_BACKOFF = 4.0   # wait before retrying an empty page
WORD_BUDGET = 33      # Brave returns 0 past ~38 words/query; chunk under that.
MAX_SUBQUERIES = 12   # safety cap on sub-queries per dork (brave only)
HARVEST_COLUMNS = ["dork_id", "url", "title", "snippet", "harvest_date", "duplicate"]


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
# Brave call
# --------------------------------------------------------------------------- #
def brave_search(query, api_key):
    """Return list of {url,title,snippet} (max COUNT). Raises on API error."""
    params = urllib.parse.urlencode({"q": query, "count": COUNT})
    req = urllib.request.Request(
        f"{BRAVE_ENDPOINT}?{params}",
        headers={"X-Subscription-Token": api_key, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    results = (data.get("web") or {}).get("results") or []
    out = []
    for r in results[:COUNT]:          # discard anything past the first 20
        out.append({
            "url": r.get("url", ""),
            "title": r.get("title", ""),
            "snippet": r.get("description", ""),
        })
    return out


def _serpapi_page(query, api_key, start, gl, hl):
    """Fetch one SerpAPI page in a given geo/language. Returns organic_results.
    gl/hl come from the registry per dork — NOT hard-coded to us/en. Forcing
    gl=us/hl=en biases results toward US/English profiles and breaks non-English
    dorks (Google reads 'Directeur' as an English dictionary term and ignores
    site:linkedin.com/in/). Omit a param when blank to let Google default."""
    q = {
        "engine": "google",
        "q": query,
        "num": PAGE_SIZE,
        "start": start,
        "google_domain": "google.com",
        "api_key": api_key,
    }
    if gl:
        q["gl"] = gl
    if hl:
        q["hl"] = hl
    with urllib.request.urlopen(f"{SERPAPI_ENDPOINT}?{urllib.parse.urlencode(q)}", timeout=40) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("error"):
        raise RuntimeError(data["error"])
    return data.get("organic_results") or []


def serpapi_search(query, api_key, pages, gl, hl):
    """Run a full dork on Google via SerpAPI for one geo. Fetches `pages` pages
    of 10 (2-page cap), combines, returns [{url,title,snippet}]. Retries an
    empty page once — Google/SerpAPI intermittently returns a blank page under
    load, a transient throttle, not a genuine zero-result dork."""
    # NOTE: an empty page is almost always deterministic — that geo's Google
    # ignored site:linkedin for this query and served local pages we filter out.
    # It is NOT a transient throttle, so we do not retry (a retry just re-bills
    # the same empty). The geo sweep is the redundancy: another geo honors site:.
    out = []
    for page in range(pages):
        page_results = _serpapi_page(query, api_key, page * PAGE_SIZE, gl, hl)
        for r in page_results:
            out.append({
                "url": r.get("link", ""),
                "title": r.get("title", ""),
                "snippet": r.get("snippet", ""),
            })
        if len(page_results) < PAGE_SIZE:
            break                # no more pages available
    return out[:COUNT]


def parse_geos(gl_country, max_geos):
    """Registry gl_country is an ordered comma list ('fr,us,uk'). Return the
    list of country codes, capped at max_geos. Empty -> [None] (Google default,
    no forced geo)."""
    geos = [g.strip().lower() for g in (gl_country or "").split(",") if g.strip()]
    if not geos:
        return [None]
    return geos[:max_geos] if max_geos else geos


# --------------------------------------------------------------------------- #
# Dedup against prior harvests AND the master contact store.
# Keys are NORMALIZED (master_store.normalize_url) so the same profile written
# with different encoding / subdomain / trailing slash dedups correctly. The
# master is the authority; harvest files are folded in as a belt-and-braces
# backstop in case the master hasn't been synced since the last harvest.
# --------------------------------------------------------------------------- #
def load_seen_urls(output_dir):
    seen = set(master_store.load_seen_keys())
    for fp in glob.glob(os.path.join(output_dir, "harvest_*.csv")):
        try:
            with open(fp, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    k = master_store.normalize_url(row.get("url") or "")
                    if k:
                        seen.add(k)
        except OSError:
            continue
    return seen


# --------------------------------------------------------------------------- #
# Registry helpers
# --------------------------------------------------------------------------- #
def read_registry(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def write_registry(path, fieldnames, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def should_run(row, include_backup, dork_ids):
    if dork_ids:
        return row["dork_id"] in dork_ids
    status = (row.get("status") or "").strip().lower()
    if status == "active":
        return True
    if status == "backup" and include_backup:
        return True
    return False


def keeps_only_linkedin(dork_string):
    """LinkedIn-restricted dorks keep only /in/ URLs; trade-press dorks keep all."""
    return "linkedin.com/in/" in dork_string.lower()


# --------------------------------------------------------------------------- #
# Query chunking — adapt rich Google-style dorks to Brave's ~38-word limit
# --------------------------------------------------------------------------- #
def _wc(s):
    return len(s.split())


def _pack(phrases, cap_words):
    """Greedily pack OR-phrases into chunks whose '(... OR ...)' stays <= cap_words."""
    chunks, cur = [], []
    for p in phrases:
        trial = "(" + " OR ".join(cur + [p]) + ")"
        if cur and _wc(trial) > cap_words:
            chunks.append(cur)
            cur = [p]
        else:
            cur.append(p)
    if cur:
        chunks.append(cur)
    return chunks


def chunk_dork(dork, budget=WORD_BUDGET):
    """
    Split a dork into Brave-sized sub-queries. Parses the standard
    'PREFIX (group) (group) ... SUFFIX' shape, chunks each parenthesised
    OR-group, and returns the cartesian product of chunks. Falls back to
    [dork] if it can't parse or is already small enough.
    """
    if _wc(dork) <= budget:
        return [dork]
    groups = re.findall(r"\(([^()]*)\)", dork)
    if not groups:
        return [dork]

    prefix = dork[:dork.index("(")].strip()
    suffix = dork[dork.rindex(")") + 1:].strip()
    overhead = _wc(prefix) + _wc(suffix)
    cap = max(4, (budget - overhead) // len(groups))

    group_chunks = [_pack([p.strip() for p in g.split(" OR ")], cap) for g in groups]

    # cartesian product of one chunk per group
    combos = [[]]
    for gc in group_chunks:
        combos = [c + [chunk] for c in combos for chunk in gc]

    queries = []
    for combo in combos:
        parts = ([prefix] if prefix else [])
        parts += ["(" + " OR ".join(chunk) + ")" for chunk in combo]
        if suffix:
            parts.append(suffix)
        queries.append(" ".join(parts))

    if len(queries) > MAX_SUBQUERIES:   # too granular — bail to single call
        return [dork]
    return queries


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Module N dork harvester (Google via SerpAPI, or Brave).")
    ap.add_argument("--module", type=int, default=1)
    ap.add_argument("--engine", choices=["serpapi", "brave"], default="serpapi")
    ap.add_argument("--pages", type=int, default=2,
                    help="SerpAPI pages of 10 to fetch per dork (1 or 2; 2-page cap).")
    ap.add_argument("--max-geos", type=int, default=0,
                    help="Cap geos run per dork from its gl_country list (0 = all). "
                         "Lower to save SerpAPI quota; first-listed geo is the dork's primary market.")
    ap.add_argument("--batch-size", type=int, default=20,
                    help="Accepted for interface compatibility; result cap is fixed at 20.")
    ap.add_argument("--output", default="harvests/")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--include-backup", action="store_true")
    ap.add_argument("--dork-id", default=None,
                    help="Run only these dork(s); comma-separated for several. Merges into the day's harvest.")
    args = ap.parse_args()
    args.pages = max(1, min(2, args.pages))   # enforce 2-page cap
    dork_ids = {d.strip() for d in args.dork_id.split(",")} if args.dork_id else None

    load_env()
    registry_path = f"module{args.module}_dork_registry.csv"
    if not os.path.exists(registry_path):
        sys.exit(f"Registry not found: {registry_path}")

    fieldnames, rows = read_registry(registry_path)
    to_run = [r for r in rows if should_run(r, args.include_backup, dork_ids)]

    if not to_run:
        sys.exit("No dorks matched the run criteria.")

    def subqueries_for(dork):
        # SerpAPI (Google) takes full dorks; Brave needs chunking under its word cliff.
        return [dork] if args.engine == "serpapi" else chunk_dork(dork)

    if args.dry_run:
        print(f"DRY RUN [{args.engine}] — {len(to_run)} dork(s) would run:\n")
        total = 0
        for r in to_run:
            mode = "LinkedIn-only" if keeps_only_linkedin(r["dork_string"]) else "ALL urls (trade press)"
            if args.engine == "serpapi":
                geos = parse_geos(r.get("gl_country"), args.max_geos)
                n = len(geos) * args.pages
                detail = f"geos={','.join(g or 'default' for g in geos)} hl={r.get('hl_language') or 'default'} x{args.pages}p -> {n} calls"
            else:
                n = len(chunk_dork(r["dork_string"]))
                detail = f"{n} sub-quer(ies)"
            total += n
            print(f"  {r['dork_id']}  [{r.get('status')}]  ({mode})  {detail}")
        print(f"\nEstimated API calls this batch: {total}")
        return

    if args.engine == "serpapi":
        api_key = os.environ.get("SERPAPI_KEY")
        if not api_key:
            sys.exit("SERPAPI_KEY not set. Add it to .env or the environment.")
    else:
        api_key = os.environ.get("BRAVE_API_KEY")
        if not api_key:
            sys.exit("BRAVE_API_KEY not set. Add it to .env or the environment.")

    os.makedirs(args.output, exist_ok=True)
    seen = load_seen_urls(args.output)
    today = date.today().strftime("%Y%m%d")
    # Timestamped filename (date + time) so a re-run NEVER overwrites a prior
    # harvest. Date-only names previously let a same-day re-run clobber the file
    # and silently drop rows (lost the provenance of an entire enriched batch).
    # Harvests are now immutable per run; dedup across files is handled by
    # load_seen_urls(), and downstream globs harvest_*.csv regardless of suffix.
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    harvest_path = os.path.join(args.output, f"harvest_{stamp}.csv")

    harvested = []
    first_call = True
    pace = SERPAPI_SLEEP if args.engine == "serpapi" else SLEEP_SECONDS
    for r in to_run:
        dork_id = r["dork_id"]
        linkedin_only = keeps_only_linkedin(r["dork_string"])

        # One call per (sub-query x geo). SerpAPI uses per-dork gl/hl from the
        # registry and sweeps every listed geo; Brave ignores geo (one set of chunks).
        if args.engine == "serpapi":
            hl = (r.get("hl_language") or "").strip() or None
            calls = [(r["dork_string"], geo, hl)
                     for geo in parse_geos(r.get("gl_country"), args.max_geos)]
        else:
            calls = [(sq, None, None) for sq in chunk_dork(r["dork_string"])]

        merged = {}   # url -> result, deduped within this dork across calls
        for query, gl, hl in calls:
            if not first_call:
                time.sleep(pace)   # rate limit between every API call
            first_call = False
            try:
                if args.engine == "serpapi":
                    results = serpapi_search(query, api_key, args.pages, gl, hl)
                else:
                    results = brave_search(query, api_key)
            except urllib.error.HTTPError as e:
                tag = f"/{gl}" if gl else ""
                print(f"  [{dork_id}{tag}] HTTP {e.code} {e.reason} — call skipped (not retried)")
                continue
            except Exception as e:  # noqa: BLE001 — log and continue, fix dorks manually
                tag = f"/{gl}" if gl else ""
                print(f"  [{dork_id}{tag}] ERROR {type(e).__name__}: {e} — call skipped")
                continue
            for res in results:
                merged.setdefault(res["url"], res)

        kept = 0
        for url, res in merged.items():
            if linkedin_only and "linkedin.com/in/" not in url.lower():
                continue
            norm = master_store.normalize_url(url)
            is_dup = norm in seen
            harvested.append({
                "dork_id": dork_id,
                "url": url,
                "title": res["title"],
                "snippet": res["snippet"],
                "harvest_date": today,
                "duplicate": "true" if is_dup else "false",
            })
            seen.add(norm)
            kept += 1

        r["last_run_date"] = today
        r["pages_harvested"] = str(args.pages if args.engine == "serpapi" else 2)
        r["urls_harvested"] = str(kept)
        tag = f" ({len(calls)} calls)" if len(calls) > 1 else ""
        print(f"  [{dork_id}] {kept} url(s) kept{tag}")

    # The harvest filename is timestamped per run, so under normal use this file
    # does not yet exist and nothing is preserved/merged. The merge is kept only
    # as a safety net for the rare case of two runs colliding within the same
    # second: even then we never drop rows — we preserve any rows from dorks not
    # re-run this time and append the new ones.
    ran_ids = {h["dork_id"] for h in harvested}
    preserved = []
    if os.path.exists(harvest_path):
        with open(harvest_path, newline="", encoding="utf-8") as f:
            preserved = [row for row in csv.DictReader(f) if row.get("dork_id") not in ran_ids]
    final_rows = preserved + harvested

    with open(harvest_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HARVEST_COLUMNS)
        writer.writeheader()
        writer.writerows(final_rows)

    # Update registry in place
    write_registry(registry_path, fieldnames, rows)

    new_this_run = sum(1 for h in harvested if h["duplicate"] == "false")
    print(f"\nDone. {len(harvested)} rows this run ({new_this_run} new); "
          f"{len(final_rows)} total in {harvest_path}")
    print(f"Registry updated -> {registry_path}")


if __name__ == "__main__":
    main()

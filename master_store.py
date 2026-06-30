#!/usr/bin/env python3
"""
master_store.py — the single source of truth for every contact in the pipeline.

One row per *person*, keyed by a NORMALIZED LinkedIn URL so the same profile is
never counted, verified, or enriched twice — regardless of how the URL was
written (encoding, www/country subdomain, trailing slash, query string).

This is a library, not a CLI. Stdlib only.
  - run_dorks.py    imports normalize_url + seen-set helpers (harvest dedup)
  - agent3          imports the submitted-set helper (enrichment dedup)
  - sync_master.py  imports MasterStore to ingest harvests/verified/enriched
  - export_ready.py imports MasterStore to project the export view

The master file itself is plain CSV (master_contacts.csv) so it stays diffable
and openable in a spreadsheet. Append-only in spirit: we rewrite the whole file
on save, but never drop a known person and never regress a person's state.
"""

import csv
import os
import re
import urllib.parse
from datetime import date

MASTER_FILE = "master_contacts.csv"

MASTER_COLUMNS = [
    "category",            # natural-language "who is this" — filled for ENRICHED only (categories.py)
    "norm_url",            # dedup key — canonical linkedin.com/in/<slug>
    "raw_url",             # the URL as first harvested (for opening in a browser)
    "module",
    "dork_id",
    "harvest_date",
    "first_seen",          # YYYYMMDD this person entered the master
    "last_seen",           # YYYYMMDD this person was last touched
    "state",               # see STATE_ORDER
    "verification_status", # PASS / FAIL_GATE1 / FAIL_GATE2 / NEEDS_REVIEW / ...
    "hook_density",        # human-assessed (Gate 3)
    "route_to_module",
    "first_name",
    "last_name",
    "company",
    "most_probable_email",
    "all_emails",
    "most_probable_phone",
    "phones",
    "notes",
]

# State machine. Rank is monotonic: a person never moves DOWN this ladder, so
# re-ingesting an old harvest can't un-enrich someone. Higher rank wins on merge.
STATE_ORDER = [
    "HARVESTED",      # found by a dork, not yet verified
    "NEEDS_REVIEW",   # verifier couldn't determine employer — needs a look
    "FAIL",           # failed Gate 1 or Gate 2
    "PASS",           # passed verification, eligible to enrich
    "ENRICH_QUEUED",  # submitted to FullEnrich, result pending
    "NO_CONTACT",     # enrichment ran, returned no deliverable email (credits spent)
    "ENRICHED",       # enrichment ran, deliverable email found  ← the goal
]
STATE_RANK = {s: i for i, s in enumerate(STATE_ORDER)}

# A person in any of these states has already cost (or committed) FullEnrich
# credits — Agent 3 must never resubmit them.
SUBMITTED_STATES = {"ENRICH_QUEUED", "NO_CONTACT", "ENRICHED"}


# --------------------------------------------------------------------------- #
# Normalization — the heart of "without duplicating"
# --------------------------------------------------------------------------- #
def normalize_url(url: str) -> str:
    """Canonicalize a URL into a stable dedup key.

    For LinkedIn profiles, every form of the same person collapses to
    `linkedin.com/in/<slug>`:
      https://www.linkedin.com/in/S%C3%A9bastien-Labe-643a0527/?utm=x
      https://fr.linkedin.com/in/sébastien-labe-643a0527
      linkedin.com/in/sébastien-labe-643a0527/
    all → `linkedin.com/in/sébastien-labe-643a0527`
    (The /in/ slug is globally unique; the subdomain is just localization.)

    Non-LinkedIn URLs (trade-press dorks) get a lighter generic normalization.
    Returns "" for empty input.
    """
    if not url:
        return ""
    u = urllib.parse.unquote(url.strip())   # %C3%A9 → é
    u = u.lower()
    u = re.sub(r"^[a-z][a-z0-9+.-]*://", "", u)   # strip scheme
    u = u.split("?", 1)[0].split("#", 1)[0]       # drop query/fragment
    u = u.rstrip("/")
    m = re.search(r"linkedin\.com/in/([^/]+)", u)
    if m:
        return f"linkedin.com/in/{m.group(1)}"
    return re.sub(r"^www\.", "", u)


def is_profile_url(url: str) -> bool:
    """True only for LinkedIn /in/ profile URLs (what the contact master holds)."""
    return "linkedin.com/in/" in (url or "").lower()


# --------------------------------------------------------------------------- #
# The store
# --------------------------------------------------------------------------- #
class MasterStore:
    def __init__(self, path: str = MASTER_FILE):
        self.path = path
        self.rows: dict[str, dict] = {}   # norm_url -> row dict
        self.load()

    def load(self):
        if not os.path.exists(self.path):
            return
        with open(self.path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                key = row.get("norm_url") or normalize_url(row.get("raw_url", ""))
                if key:
                    self.rows[key] = {c: row.get(c, "") for c in MASTER_COLUMNS}

    def save(self):
        # Sort by state (goal first) then norm_url for a stable, reviewable file.
        ordered = sorted(
            self.rows.values(),
            key=lambda r: (-STATE_RANK.get(r.get("state", "HARVESTED"), 0), r["norm_url"]),
        )
        with open(self.path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=MASTER_COLUMNS, extrasaction="ignore")
            w.writeheader()
            w.writerows(ordered)

    # -- dedup helpers consumed by the agents -------------------------------- #
    def seen_keys(self) -> set:
        """Every person already known (for harvest dedup)."""
        return set(self.rows.keys())

    def submitted_keys(self) -> set:
        """Every person already sent to enrichment (for credit dedup)."""
        return {k for k, r in self.rows.items()
                if r.get("state") in SUBMITTED_STATES}

    def contains(self, raw_url: str) -> bool:
        return normalize_url(raw_url) in self.rows

    # -- the only write path ------------------------------------------------- #
    def upsert(self, raw_url: str, state: str = "HARVESTED", **fields) -> bool:
        """Insert or merge a person. Returns True if this was a NEW person.

        Merge rules:
          - first_seen is set once; last_seen always advances to today.
          - provenance (module/dork_id/harvest_date) is filled if missing, never
            overwritten — the dork that FIRST found someone owns the credit.
          - other non-empty incoming fields overwrite empty existing ones, and
            also overwrite when explicitly provided (later data is fresher).
          - state only ever moves UP the STATE_ORDER ladder.
        """
        key = normalize_url(raw_url)
        if not key:
            return False
        today = date.today().strftime("%Y%m%d")
        is_new = key not in self.rows

        if is_new:
            row = {c: "" for c in MASTER_COLUMNS}
            row["norm_url"] = key
            row["raw_url"] = raw_url.strip()
            row["first_seen"] = today
            row["state"] = "HARVESTED"
            self.rows[key] = row
        row = self.rows[key]
        row["last_seen"] = today

        # provenance: write-once
        for p in ("module", "dork_id", "harvest_date"):
            if not row.get(p) and fields.get(p):
                row[p] = str(fields[p])

        # other fields: fill/refresh with any non-empty incoming value
        for c in MASTER_COLUMNS:
            if c in ("norm_url", "raw_url", "first_seen", "last_seen", "state",
                     "module", "dork_id", "harvest_date"):
                continue
            v = fields.get(c)
            if v not in (None, ""):
                row[c] = str(v)

        # state: monotonic advance only
        if STATE_RANK.get(state, 0) > STATE_RANK.get(row.get("state", "HARVESTED"), 0):
            row["state"] = state

        return is_new

    # -- reporting ----------------------------------------------------------- #
    def counts_by_state(self) -> dict:
        out = {s: 0 for s in STATE_ORDER}
        for r in self.rows.values():
            out[r.get("state", "HARVESTED")] = out.get(r.get("state", "HARVESTED"), 0) + 1
        return out


# Convenience for agents that only need the dedup sets without holding the object.
def load_seen_keys(path: str = MASTER_FILE) -> set:
    return MasterStore(path).seen_keys()


def load_submitted_keys(path: str = MASTER_FILE) -> set:
    return MasterStore(path).submitted_keys()

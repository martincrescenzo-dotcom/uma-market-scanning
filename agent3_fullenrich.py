#!/usr/bin/env python3
"""
Agent 3 — FullEnrich enrichment.

The enrichment queue is the MASTER, and nothing else: every person with
state == PASS in master_contacts.csv that has not already been submitted.
Because the master is keyed by a normalized URL, the queue is inherently
deduped (no internal duplicates, no cross-file "orphan" misses) and a person
who has already cost credits (ENRICH_QUEUED / NO_CONTACT / ENRICHED) is never
in it. There is no harvest-reading path and no submitted_urls.txt — the master
is the single source of truth for "who still needs an email" and "who has
already been billed".

Results are written two ways:
  • enriched/enriched_YYYYMMDD.csv  — raw audit trail (append)
  • master_contacts.csv             — each person advanced to ENRICHED (email
                                      found) or NO_CONTACT (none), in place

So the only step after this is export_ready.py. (sync_master.py stays for the
harvest→verify→PASS half of the pipeline.)

Usage:
  python agent3_fullenrich.py --dry-run        # preview the queue, no API calls
  python agent3_fullenrich.py --limit 10       # cap rows submitted (test spend)
  python agent3_fullenrich.py                   # enrich the whole PASS queue
"""

import os
import sys
import csv
import time
import argparse
from datetime import datetime
from pathlib import Path

try:                                  # Windows consoles default to cp1252
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

import requests

from master_store import MasterStore   # the single source of truth
import categories                        # natural-language category for ENRICHED rows

# ── Config ────────────────────────────────────────────────────────────────────
ENRICHED_DIR   = Path("enriched")

BULK_POST_URL = "https://app.fullenrich.com/api/v2/contact/enrich/bulk"
BULK_GET_URL  = "https://app.fullenrich.com/api/v1/contact/enrich/bulk/{id}"

BATCH_SIZE    = 100   # FullEnrich max per call
POLL_INTERVAL = 30    # seconds between status checks
POLL_TIMEOUT  = 600   # 10 min max wait per batch

# "full enrich" — work email (1cr), personal email (3cr), phone (10cr).
# Work email only by user instruction (2026-06-20): cheapest, ≤1cr/contact, phone off.
ENRICH_FIELDS = ["contact.work_emails"]

# ── Bootstrap ─────────────────────────────────────────────────────────────────

def _load_dotenv():
    p = Path(".env")
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())

_load_dotenv()
API_KEY = os.environ.get("FULLENRICH_API_KEY", "")

# ── Helpers ───────────────────────────────────────────────────────────────────

def _headers():
    return {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}


def _clip(s: str, max_bytes: int = 95) -> str:
    """FullEnrich caps each custom value at 100 *bytes* (not chars). Truncate by
    UTF-8 byte length so accented/CJK values don't trip error.custom.value.exceeded."""
    b = (s or "").encode("utf-8")
    if len(b) <= max_bytes:
        return s or ""
    return b[:max_bytes].decode("utf-8", "ignore")


def load_pass_queue(store: MasterStore) -> list[dict]:
    """The enrichment queue: every PASS person in the master. Inherently unique
    (master is keyed by normalized URL) and already free of anyone billed before
    (those have a higher state than PASS). Carries the master's parsed name."""
    return [r for r in store.rows.values() if r.get("state") == "PASS"]


def submit_batch(contacts: list, name: str, dry_run: bool) -> str | None:
    if dry_run:
        print(f"  [dry-run] {len(contacts)} contacts → '{name}'")
        for c in contacts[:3]:
            print(f"    {c['first_name']} {c['last_name']} — {c['linkedin_url']}")
        if len(contacts) > 3:
            print(f"    ... and {len(contacts) - 3} more")
        return None

    resp = requests.post(
        BULK_POST_URL,
        headers=_headers(),
        json={"name": name, "data": contacts},
        timeout=30,
    )
    if resp.status_code == 401:
        raise SystemExit("FullEnrich API key rejected (401) — check FULLENRICH_API_KEY in .env")
    if resp.status_code == 402:
        raise SystemExit("FullEnrich credits exhausted (402) — top up at app.fullenrich.com")
    resp.raise_for_status()
    return resp.json()["enrichment_id"]


class CreditsExhausted(Exception):
    """Credit drought mid-batch. Carries the partial datas FullEnrich already
    returned (a 402 body still includes `datas`), so the caller can capture the
    contacts that WERE billed before stopping — never lose paid-for results."""
    def __init__(self, datas):
        super().__init__("FullEnrich credits exhausted (402 / CREDITS_INSUFFICIENT)")
        self.datas = datas or []


def _was_processed(item: dict) -> bool:
    """True if FullEnrich actually ran its waterfall on this contact (and thus
    billed it). On a credit-drought partial batch, unprocessed contacts come back
    with empty status/domain — those must stay PASS, not be marked NO_CONTACT."""
    c = item.get("contact", {})
    return bool((c.get("most_probable_email_status") or "").strip()
                or (c.get("most_probable_personal_email_status") or "").strip()
                or c.get("most_probable_email") or c.get("domain")
                or c.get("most_probable_phone"))


def poll_until_done(enrichment_id: str) -> list[dict]:
    deadline = time.time() + POLL_TIMEOUT
    while time.time() < deadline:
        try:
            resp = requests.get(
                BULK_GET_URL.format(id=enrichment_id),
                headers=_headers(),
                timeout=30,
            )
        except requests.exceptions.RequestException as e:
            # Transient network/SSL blip — GET is idempotent, so just retry.
            # Never let a flaky connection abandon an in-flight (billed) job.
            print(f"    network blip ({type(e).__name__}) — retrying in 10s")
            time.sleep(10)
            continue
        if resp.status_code == 400:
            print(f"    Still processing — retrying in {POLL_INTERVAL}s")
            time.sleep(POLL_INTERVAL)
            continue
        # Credit drought: a 402 body STILL carries the partial `datas`. Surface
        # them so the caller captures the billed contacts, rather than crashing.
        if resp.status_code == 402:
            body = {}
            try:
                body = resp.json()
            except Exception:
                pass
            raise CreditsExhausted(body.get("datas", []))
        resp.raise_for_status()
        body = resp.json()
        status = body.get("status", "")
        if status == "FINISHED":
            return body.get("datas", [])
        if status == "CREDITS_INSUFFICIENT":
            raise CreditsExhausted(body.get("datas", []))
        if status in ("CANCELED", "UNKNOWN"):
            raise RuntimeError(f"Enrichment {enrichment_id} failed with status: {status}")
        print(f"    Status: {status} — waiting {POLL_INTERVAL}s")
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Enrichment {enrichment_id} timed out after {POLL_TIMEOUT}s")


RESULT_FIELDS = [
    "linkedin_url", "first_name", "last_name", "company",
    "hook_density", "dork_id", "harvest_date",
    "most_probable_email", "most_probable_phone",
    "all_emails", "phones", "notes",
]


def _result_record(item: dict) -> dict:
    """Flatten one FullEnrich result item into our flat record shape."""
    c = item.get("contact", {})
    custom = item.get("custom", {})
    deliverable = [
        e["email"] for e in c.get("emails", [])
        if e.get("status") in ("DELIVERABLE", "HIGH_PROBABILITY")
    ]
    phones = [p["number"] for p in c.get("phones", [])]
    return {
        "linkedin_url":        custom.get("linkedin_url", ""),
        "first_name":          c.get("firstname") or custom.get("first_name", ""),
        "last_name":           c.get("lastname")  or custom.get("last_name", ""),
        "company":             custom.get("company", ""),
        "hook_density":        custom.get("hook_density", ""),
        "dork_id":             custom.get("dork_id", ""),
        "harvest_date":        custom.get("harvest_date", ""),
        "most_probable_email": c.get("most_probable_email", ""),
        "most_probable_phone": c.get("most_probable_phone", ""),
        "all_emails":          "; ".join(deliverable),
        "phones":              "; ".join(phones),
        "notes":               custom.get("notes", ""),
    }


def write_results(records: list[dict], out_path: Path):
    """Append the raw audit trail."""
    new_file = not out_path.exists()
    with open(out_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=RESULT_FIELDS, extrasaction="ignore")
        if new_file:
            writer.writeheader()
        writer.writerows(records)


def fold_into_master(records: list[dict], store: MasterStore):
    """Advance each enriched person in the master to ENRICHED (email found) or
    NO_CONTACT (none). This is what makes submitted_urls.txt unnecessary: a
    billed person now carries a billed state and falls out of the PASS queue."""
    for rec in records:
        email = rec["most_probable_email"] or rec["all_emails"]
        state = "ENRICHED" if email else "NO_CONTACT"
        store.upsert(
            rec["linkedin_url"],
            state=state,
            most_probable_email=rec["most_probable_email"],
            all_emails=rec["all_emails"],
            most_probable_phone=rec["most_probable_phone"],
            phones=rec["phones"],
        )

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Agent 3 — FullEnrich (queue = master PASS)")
    parser.add_argument("--dry-run", action="store_true", help="Preview the queue, no API calls or writes")
    parser.add_argument("--limit", type=int, help="Cap rows submitted (for testing credit usage)")
    args = parser.parse_args()

    if not API_KEY and not args.dry_run:
        raise SystemExit("FULLENRICH_API_KEY not set in .env")

    store = MasterStore()
    queue = load_pass_queue(store)
    if args.limit:
        queue = queue[:args.limit]

    print(f"Enrichment queue (master PASS, not yet billed): {len(queue)} contacts")
    if not queue:
        print("Nothing to enrich.")
        return

    ENRICHED_DIR.mkdir(exist_ok=True)
    date_str = datetime.now().strftime("%Y%m%d")
    out_path = ENRICHED_DIR / f"enriched_{date_str}.csv"

    batches = [queue[i:i + BATCH_SIZE] for i in range(0, len(queue), BATCH_SIZE)]

    for i, batch in enumerate(batches, 1):
        print(f"\nBatch {i}/{len(batches)}  ({len(batch)} contacts)")

        contacts = []
        for row in batch:
            first, last = row.get("first_name", ""), row.get("last_name", "")
            company = row.get("company", "")
            url = row.get("raw_url", "")
            contacts.append({
                "first_name":   first,
                "last_name":    last,
                "linkedin_url": url,
                "company_name": company,
                "enrich_fields": ENRICH_FIELDS,
                "custom": {
                    "linkedin_url": _clip(url),
                    "first_name":   _clip(first),
                    "last_name":    _clip(last),
                    "company":      _clip(company),
                    "dork_id":      _clip(row.get("dork_id", "")),
                    "hook_density": _clip(row.get("hook_density", "")),
                    "harvest_date": _clip(row.get("harvest_date", "")),
                    "notes":        _clip(row.get("notes", "")),
                },
            })

        # batch label reflects the modules actually in the batch
        mods = "".join(sorted({(row.get("module") or "?") for row in batch}))
        batch_name = f"M{mods}_{date_str}_b{i}"
        eid = submit_batch(contacts, batch_name, args.dry_run)
        if args.dry_run:
            continue

        print(f"  enrichment_id: {eid}")
        try:
            results = poll_until_done(eid)
        except CreditsExhausted as e:
            # Credit drought mid-batch: capture only the contacts FullEnrich
            # actually processed (billed); leave the rest PASS for a top-up re-run.
            processed = [it for it in e.datas if _was_processed(it)]
            recs = [_result_record(it) for it in processed]
            write_results(recs, out_path)
            fold_into_master(recs, store)
            categories.apply_to_master(store)
            store.save()
            found = sum(1 for r in recs if r["most_probable_email"] or r["all_emails"])
            print(f"  CREDIT DROUGHT — captured {len(processed)} billed "
                  f"({found} ENRICHED); {len(batch) - len(processed)} unbilled stay PASS")
            print(f"\nStopped on credit drought. {out_path}")
            print("Top up FullEnrich and re-run to continue the remaining PASS queue.")
            return
        print(f"  Finished — {len(results)} results")
        records = [_result_record(it) for it in results]
        write_results(records, out_path)
        fold_into_master(records, store)
        categories.apply_to_master(store)   # label the newly-enriched rows
        store.save()   # persist after every batch so a crash never re-bills
        found = sum(1 for r in records if r["most_probable_email"] or r["all_emails"])
        print(f"  Master updated: {found} ENRICHED, {len(records) - found} NO_CONTACT")

    if not args.dry_run:
        print(f"\nResults → {out_path}")
        print("Master is up to date — contacts ready to draft (ENRICHED rows carry email + category).")


if __name__ == "__main__":
    main()

# V1 Pilot Script Specification
## For Claude Code to build

---

## Goal

A Python script that reads the dork registry, runs dorks via Brave Search API, harvests LinkedIn URLs respecting the 2-page cap, and outputs results for downstream enrichment.

---

## Inputs

- `module1_dork_registry.csv` — registry of dorks (one row per dork)
- `.env` with `BRAVE_API_KEY`

---

## Outputs

- `harvest_YYYYMMDD.csv` — one row per harvested URL
  - Columns: `dork_id, url, title, snippet, harvest_date`
- Updated `module1_dork_registry.csv` with these columns filled per dork run:
  - `last_run_date, pages_harvested, urls_harvested, signal_density_pct` (latter left blank for manual entry)

---

## Operational rules (hard-coded into the script)

1. **2-page cap, no exceptions.** Each dork queries Brave with `count=20`, no pagination beyond that. Even if Brave returns more results, the script discards everything past the first 20.

2. **Only run dorks with `status=active`.** Skip rows where status is `skipped`, `exhausted`, or `backup` (backup only runs if a separate flag is passed).

3. **Rate limit safe.** 1 second sleep between dorks. Brave free tier allows 1 query/second.

4. **Deduplication.** If a URL was harvested before for any dork (check against historical `harvest_*.csv` files in `harvests/` folder), tag it but still log it — the script doesn't decide what's a duplicate, the downstream Clay table does.

5. **Failure handling.** If Brave returns an error for a dork, log the dork_id and error, continue. Do not retry — bad dorks get fixed manually.

6. **LinkedIn URL filtering.** Only retain results where URL matches `linkedin.com/in/` pattern. Drop everything else. Exception: dorks tagged as `trade_press` (none in current registry, but will exist) retain non-LinkedIn URLs.

---

## Command-line interface

```
python run_dorks.py --module 1 --batch-size 20 --output harvests/
```

Optional flags:
- `--dry-run` — print dorks that would run, don't execute
- `--include-backup` — also run backup-status dorks
- `--dork-id 1A.D001` — run a single specific dork (for testing)

---

## Brave API endpoint

```
https://api.search.brave.com/res/v1/web/search
```

Headers:
```
X-Subscription-Token: <BRAVE_API_KEY>
Accept: application/json
```

Query params:
- `q` = the dork string from the registry
- `count` = 20 (hard-coded, do not change)
- `country` = leave default (US) for global coverage
- `freshness` = no filter (some dorks need historical results)

---

## Scope

The pilot script's only job is: dorks in, LinkedIn URLs out, registry updated. Enrichment, email resolution, hook generation, scoring, and outreach are all downstream of the script and are not part of V1.

---

## Estimated build time

2-3 hours with Claude Code. The script is straightforward — the operational discipline lives in the CSV registry, not in the code.

---

## Estimated runtime per full Module 1 batch

- 28 active dorks × 2 seconds per call = ~1 minute per batch
- Expected total URLs harvested per batch: 300-700
- Expected unique LinkedIn URLs after dedup: 200-500

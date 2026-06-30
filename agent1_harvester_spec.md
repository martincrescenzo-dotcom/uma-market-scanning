# AGENT 1 — HARVESTER
## Specification for Claude Code

---

## Identity

Agent 1 is the **harvester**. Single job: dorks in → LinkedIn URLs out.

Agent 1 does not verify, score, enrich, or rank. Those are Agent 2's responsibility. Agent 1 produces raw harvest. Whether the URLs are good is not its concern.

---

## Inputs

- `module1_dork_registry.csv` — dork registry with `gl_country` and `hl_language` per row
- `.env` with `SERPAPI_API_KEY`

---

## Outputs

- `harvests/harvest_YYYYMMDD_HHMM.csv` — raw harvest, one row per URL
  - Columns: `harvest_id, dork_id, url, title, snippet, gl_country, hl_language, harvest_date, dedupe_flag`
  - `verification_status` column added as blank (for Agent 2 to fill)
  - `hook_density` column added as blank (for Agent 2 to fill)
  - `route_to_module` column added as blank (for Agent 2 to fill)
  - `notes` column added as blank (for Agent 2 to fill)
- Updated `module1_dork_registry.csv` — fills `last_run_date`, `pages_harvested`, `urls_harvested` per dork

---

## Hard-coded operational rules

1. **2-page cap.** `num=20` per SerpAPI call, never paginate further.
2. **Active dorks only.** Skip `status` ≠ `active` (unless `--include-backup` flag).
3. **Per-dork geographic targeting.** Pass `gl` and `hl` from the registry row to SerpAPI. Multi-country dorks (e.g. `gl_country=fr,it,uk`) run once per country, results merged.
4. **Rate limit safe.** 1 second sleep between calls.
5. **Deduplication tagging.** Mark `dedupe_flag=1` if URL already in any historical harvest CSV. Do not skip — Agent 2 decides what to do with duplicates.
6. **Failure handling.** Log dork_id + error, continue. No retries.
7. **LinkedIn filter.** Retain only `linkedin.com/in/` URLs unless dork tagged `trade_press`.

---

## CLI

```
python agent1_harvester.py --module 1 --output harvests/
```

Optional flags:
- `--dry-run` — print dorks that would run
- `--include-backup` — include backup-status dorks
- `--dork-id 1A.D001` — single dork test

---

## SerpAPI call

```
https://serpapi.com/search.json
```

Params per call:
- `q` = dork_string from registry
- `engine` = `google`
- `num` = 20
- `gl` = country code from row
- `hl` = language code from row
- `api_key` = from .env

---

## Out of scope

- Verification (Agent 2)
- Enrichment (downstream, V3)
- Hook discovery (Agent 2)
- Ranking (Agent 2)
- Outreach (downstream)

---

## Estimated build and run time

- Build via Claude Code: 2-3 hours
- Runtime per Module 1 batch: ~1.5 minutes
- Output volume per batch: 200-500 unique LinkedIn URLs

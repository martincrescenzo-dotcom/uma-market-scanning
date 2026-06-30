# CHANGELOG — Market Scanning pipeline

A dated record of structural changes. The **operating contract** (how to run the
pipeline) lives in [`CLAUDE.md`](CLAUDE.md); the gap audit in
[`DISCREPANCIES.md`](DISCREPANCIES.md). This file is "what happened & why."

---

## 2026-06-21 (late) — Master-only consolidation, state rename, integrity proof

- **Consolidated to the master only.** Removed the standing roster files
  (`master_pass.csv`, `master_fail.csv`) and per-day fail exports
  (`verify/FAILS_*.csv`) and the verify-chunk scratch. `master_contacts.csv` is
  the single file holding PASS / FAIL / NEEDS_REVIEW / ENRICHED with the
  verifier's `notes` (why a FAIL failed). To review, filter the master by
  `state`. `pass_lists.py` reduced to an optional per-run PASS slice only.
- **Renamed state `NEEDS_ENRICH` → `NEEDS_REVIEW`** everywhere (code, docs, agent
  def, the 88 existing master rows) to stop confusion with FullEnrich contact
  *enrichment*. It means "verifier couldn't determine the employer from the
  snippet — needs a closer look." `sync_master.derive_state` keeps back-compat
  (still accepts a legacy `NEEDS_ENRICH` value).
- **Integrity proof after parallel harvest+enrich.** A user-run reharvest + sync
  grew the master 1,415 → 2,172 mid-edit. Full check: 2,172 rows / 2,172 unique
  keys / 0 dups; `norm_url == normalize_url(raw_url)` on every row (0 column
  shifts); 0 state↔field contradictions; enriched artifacts 138/138 + 161/161
  aligned to the right person by URL. **No misalignment is possible by
  construction** — the store merges by normalized-URL key, so re-sorting moves
  whole rows, never columns. The only parallel-run risk is whole-row loss on a
  write collision → added the **single-writer** non-negotiable (CLAUDE.md §5).

---

## 2026-06-21 (PM) — Cold-module sweep, SerpAPI false-zeros, parallel Max verify

### Harvest: cold modules 3–6, and a throttle that masqueraded as success
- Built **`harvest_all.py`** — a crash-proof, unsupervised sweep that runs ONE
  dork per isolated subprocess (a crash/hang/non-zero on any single dork is
  logged and skipped, never stopping the run), with a 420s per-dork timeout, a
  per-dork heartbeat log, and an auto-`sync_master.py` at the end. Strictly
  sequential (no parallelism), so it cannot flood SerpAPI.
- Swept the never-harvested inventory (M3,4,5,6 — 94 dorks). Master 813 → 1,415
  (+602 new). **BUT** the SerpAPI Starter **200-requests/hour** cap tripped
  mid–Module 4 (account emailed the block at ~req 201). Because `run_dorks.py`
  has **no 429 backoff**, every dork after the block returned a **false zero**
  logged as "ok, 0 rows" — see DISCREPANCIES #10. Reality: M3 + first ~3 M4
  dorks are genuine; **~65 dorks across M4(rest)/M5/M6 were never harvested** and
  must be re-run in ≤200-req hourly chunks after the backoff fix.

### Verify: chunked, parallel, on the Max plan ($0)
- Verified the 602 genuinely-harvested rows (M3 553 + M4 49) by splitting them
  into 5 chunk CSVs and running **5 `market-scan-verifier` subagents in parallel,
  in-session on Max** (no `agent2_verifier.py`, no billed API, no web calls —
  classification over `title`+`snippet` only). Each wrote `verification_status /
  hook_density / route_to_module / notes` in place; folded via `sync_master.py`.
- Result: **134 PASS** (M3 126, M4 8), 379 FAIL, 93 NEEDS_REVIEW, 5 WRONG_MODULE.
  Master state: PASS 138 · FAIL 601 · NEEDS_REVIEW 88 · ENRICHED 139 · HARVESTED
  417. PASS roster refreshed to `master_pass.csv`. Today's FAIL rows with
  reasons exported to `verify/FAILS_20260621.csv`.
- *Approach to reuse:* for a large HARVESTED batch, chunk by ~140 rows and fan
  out parallel `market-scan-verifier` agents on Max; deterministic whitelist
  (Gate 1) first, then judge Gate 2; employer indeterminable from snippet →
  NEEDS_REVIEW, never FAIL. Copy verified chunks into `harvests/harvest_*.csv`
  so the `sync_master` glob folds them.

---

## 2026-06-21 — Lean-up: the master is the only read-source

Audit of the harvest→verify→enrich flow found the fact "this person is PASS"
could live in 3+ files, split by cohort (June-14 PASS lived only in
`intermediate/harvest_20260614_flagged.csv`; June-15 PASS in
`harvests/…_224859.csv`). `agent3_fullenrich.py` read only `harvests/`, so it
silently skipped 47 qualified "orphan" contacts. Root cause: per-stage files,
not the master, were being read for enrichment.

### Changed — collapse every downstream read onto `master_contacts.csv`
- **`agent3_fullenrich.py`** — enrichment queue is now `state==PASS` in the
  master (inherently deduped; no internal dups, no orphan misses). Results are
  written **back into the master** (`ENRICHED`/`NO_CONTACT`) per batch, so a
  billed person leaves the queue at once. Removed: the harvest-reading path,
  `submitted_urls.txt` read/write, and the title-parsing helpers (dead code).
  Re-bill safety now rests solely on the master's state, not a side file.
- **`sync_master.py`** — parses `first_name`/`last_name` from the harvest `title`
  when no name columns exist, so the master always carries a name (one place for
  name parsing; enrichment no longer depends on a harvest's title).
- **`pass_lists.py`** — per-run dedup now normalizes the URL (was raw-string),
  matching the rest of the pipeline. `master_pass.csv` is now just a
  human-readable roster, no longer the enrichment queue.
- **Enrich → work email only**, phone off (user instruction 2026-06-20).
- **Docs** — CLAUDE.md §4/§5/§7 + quick reference updated: harvests are verified
  *in place*, the master is the only immutable truth and the only thing read for
  enrich/export; `enrich → export` (no mandatory intervening sync).

*Net effect:* one answer to "which file holds the truth?", and the orphan class
of bug is structurally impossible.

---

## 2026-06-15 / 06-16 — Master store, Max-plan verify, Module 2 build-out

### New: single source of truth + idempotent pipeline
- **`master_store.py`** — `master_contacts.csv` is now the source of truth: one
  row per person, keyed by a **normalized** LinkedIn URL (`normalize_url`:
  decode `%xx`, strip scheme/sub-domain/`www`/query/slash → `linkedin.com/in/<slug>`),
  carrying a **state** (`HARVESTED→PASS/FAIL/NEEDS_REVIEW→ENRICH_QUEUED→ENRICHED/NO_CONTACT`)
  and provenance (`dork_id, module, harvest_date`). State only moves *up* the
  ladder, so re-ingesting old data can't un-enrich anyone.
  *Why:* prior dedup compared raw URL strings across scattered files and let the
  same person back in as "new" (the core "without duplicating" defect).
- **`sync_master.py`** — folds every artifact (harvests, verified, intermediate,
  enriched) into the master; idempotent; logs per-dork yield + state mix.
- **`plan_batch.py`** — picks the daily dork slice: exploration-first (unrun
  dorks), then yield-weighted by module (`MODULE_WEIGHT`). Not random.
- **`pass_lists.py`** — PASS-only outputs: per-run `<harvest>_PASS.csv` + the
  deduped `master_pass.csv` (doubles as the enrichment queue).
- **`export_ready.py`** — the enriched deliverable as a projection of the master
  (`enriched/export_ready_<date>.csv`), never a hand-edited file.

### Changed: agents dedup through the master (normalized)
- **`run_dorks.py`** — `load_seen_urls` now seeds from the master + normalizes
  all keys; harvest dup-flagging uses `normalize_url`.
- **`agent3_fullenrich.py`** — enrichment dedup unions the master's submitted-set
  (normalized) with the legacy `submitted_urls.txt`; added cp1252 stdout guard.
- **`sync_master.py`** — derives `module` from the `dork_id` prefix when harvests
  carry no module column (fixed M2 people being mislabeled module 1).

### Verification moved to the Max plan (no paid API)
- Gates 1 & 2 run over `title`+`snippet` already in the harvest (no live web,
  no SerpAPI), so they run **in a Claude Code session on the Max plan — $0**.
  `ANTHROPIC_API_KEY` is now **optional**; `agent2_verifier.py` is the optional
  headless/billed path. Documented in `CLAUDE.md` §4b.
  *Why:* user is on Max and won't pay per-token for the verifier.

### Backfill + first real Module 2 run
- Backfilled the master from existing artifacts: **1,054 gross rows → 385 unique
  people**, recovering the `dork_id` provenance the enriched list had lost.
- Harvested Module 2 dorks **D001–D015** (SerpAPI). **D016–D030 hit SerpAPI rate
  limits (HTTP 429) and returned false zeros** — their registry run-stats were
  reverted to "unrun" so they aren't mistaken for dead. *Still need a re-run.*
- Verified all new M2 rows on the Max plan, then ran a **targeted WebSearch pass**
  on ~22 ambiguous profiles to confirm off-whitelist houses on ICP merit
  (Döhler, Lionel Hitchen, Iberchem/Parfex, LUZI, Tiziana Terenzi, Fragrance
  Science, Parkim, Vibrant Ingredients, Narici). This corrected several earlier
  over-rigid FAILs (Döhler sourcing/flavorist roles → PASS).
- **Current master state: 570 people — 161 PASS (54 M1 + 107 M2), 6 NEEDS_REVIEW,
  9 ENRICHED, 1 NO_CONTACT, rest HARVESTED/FAIL.** Nothing new enriched this
  session (credit gate held).

### Docs / agent
- **`CLAUDE.md`** created — operating contract: 1,000-enriched objective +
  retrocalculated funnel (~10k gross → 1k enriched), capacity reality
  ("dive deeper in deep modules"), master store, daily protocol, Max-plan verify,
  PASS files, non-negotiables (credit gate, no paid API, de-bias, normalize).
- **`market-scan-dork-curator`** agent — added the deep-population allocation
  strategy and yield-driven dork lifecycle.

### Known issues / open work
- **M2 incomplete:** D016–D030 rate-limited — re-run after a SerpAPI cooldown.
- **`run_dorks.py` has no 429 backoff** — it skips throttled calls (the cause of
  the false zeros). Add pause-and-retry before the re-run.
- **M2 registry dorks `2A.D004/D005/D025` use `hl=fr`** — breaks `site:` (curator
  rule is `hl=en`); they yield 0 until fixed.
- **6 NEEDS_REVIEW** unresolved by web (LinkedIn-walled / generic houses).
- **Enrichment never run cleanly this session** — 161 PASS await the credit gate
  (~644 FullEnrich credits for all).

---

## (pre-2026-06-15) — see DISCREPANCIES.md
Initial pilot: harvester (`run_dorks.py`), verifier spec, `agent3_fullenrich.py`,
six per-module data files (M1 complete, M2–6 partial), and the first 20260614
end-to-end run (10 enriched). Audit of that era's gaps is in `DISCREPANCIES.md`.

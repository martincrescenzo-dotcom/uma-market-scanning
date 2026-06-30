# CLAUDE.md — Operating Contract for Market Scanning

This file is the tight operating contract for this pipeline. Read it first.
The map of files lives in `README.md`; how dorks are designed in
`dork_methodology.md`; the audit of known gaps in `DISCREPANCIES.md`; the dated
record of structural changes in `CHANGELOG.md`.
This file overrides looser language in `workflow.md` where they conflict.

---

## 0. The objective (the only number that matters)

**Target: 1,000 enriched contacts** — i.e. 1,000 verified-PASS profiles that
came back from FullEnrich **with a deliverable email**. Phone is a bonus, not
the bar. Everything below is sized to this number.

This is a *campaign* target, not a daily one. The job is to reach it without
(a) re-processing the same person, (b) burning credits on junk, or (c) losing
the provenance that proves a contact is real.

---

## 1. The funnel — retrocalculated from real data

Rates are from the **one real end-to-end run (20260614)**. n is small, so two
columns: **Observed** (what we saw) and **Plan** (conservative; what to budget
against). Recalibrate these from `master_contacts.csv` after every ~500 gross
rows — they are assumptions until the data says otherwise.

| Stage | Observed rate | Plan rate | Why the gap |
|---|---|---|---|
| Gross harvested links → unique profile | 45% new (123/274) | **50%** | repeat-day dedup; first-touch dorks run higher |
| Unique profile → PASS (Gate 1+2) | 30% (64/216) | **30%** | stable; this is the real selectivity |
| PASS → enriched-with-email | 90% (9/10) | **70%** | n=10 is luck; sustained cold rate will fall |

**Working backward from 1,000 enriched (Plan rates):**

```
1,000 enriched (with email)
  ÷ 0.70 email-hit     →  ~1,430 PASS rows to enrich
  ÷ 0.30 verify PASS   →  ~4,800 unique profiles to verify
  ÷ 0.50 unique rate   →  ~9,500 gross harvested links
```

**Plan for ~9,500–10,000 gross harvested links.** Best case (Observed rates
90/30/55) is ~6,700. Budget for 10k, celebrate at 7k.

### Credit budget (gate this — see §5)
Enriching ~1,430 PASS rows at work+personal email (1cr+3cr = up to 4cr each)
≈ **~5,700 FullEnrich credits** for emails alone. Phone (10cr) is **off by
default** — it would more than triple the bill. Do not enable phone without an
explicit instruction.

---

## 2. Capacity reality — why "dive deeper, limit others" is correct

The current **148 active dorks at a 2-page cap** cannot reach the target on
their own. SerpAPI returns ~10 results/page → ~20/dork → ~2,960 gross per full
sweep, and a *first* sweep is mostly unique:

> **Current dork inventory ceiling ≈ 2,500–3,000 unique profiles.**
> The target needs ~4,800. Re-running the same dorks daily does **not** close
> the gap — it just manufactures duplicates (already visible: 55% dup on day 2).

So the only ways to add genuinely new unique profiles are:
1. **Deepen page caps** in modules with deep addressable populations.
2. **Add dorks** (new title × institution combinations) in those same modules.
3. **Stop spending sweeps** on thin/exhausted modules and dorks.

This is the standing strategy: **allocate harvesting effort proportional to a
module's measured `unique-yield-per-dork × PASS-rate`, not equally.** Deep
modules earn more dorks and deeper pages; thin ones get capped or parked. Use
the `market-scan-dork-curator` agent to author the new dorks; let the per-dork
yield data (§4) decide where.

---

## 3. The master contact store (built — this is the source of truth)

`master_contacts.csv` is the single source of truth: **one row per person**,
keyed by a **normalized** LinkedIn URL, carrying a **state** and full
**provenance** (`dork_id`, `module`, `harvest_date`). Managed by
`master_store.py`; everything else is derived from it.

- **Dedup key** (`master_store.normalize_url`): URL-decode (`%C3%A9`→é),
  lowercase, strip scheme + any sub/`www.` domain, drop query/fragment + trailing
  slash, collapse to `linkedin.com/in/<slug>` (the slug is globally unique).
  All of these are the same person:
  `https://www.linkedin.com/in/S%C3%A9bastien-Labe-643a0527/?utm=x`,
  `https://fr.linkedin.com/in/sébastien-labe-643a0527` →
  `linkedin.com/in/sébastien-labe-643a0527`.
- The old raw-string dedup (`harvest_*.csv` + `submitted_urls.txt`) let the same
  person back in as "new." `run_dorks.py` and `agent3_fullenrich.py` now dedup
  through the master via normalized keys. **(Fixes the core "without
  duplicating" defect.)**

### Per-contact state machine (makes every batch idempotent)
```
HARVESTED → PASS | FAIL | NEEDS_REVIEW              (Agent 2)
PASS      → ENRICH_QUEUED → ENRICHED | NO_CONTACT   (Agent 3)
```
State only ever moves **up** this ladder (`master_store.STATE_ORDER`), so
re-ingesting an old artifact can never un-enrich someone or resurrect a FAIL.
A re-run is always safe: rows are skipped by state, not by luck.

### The `category` column (first column — for drafting)
`master_contacts.csv`'s first column is `category`: a natural-language label of
*who* the contact is (e.g. "Master perfumers", "Palace-hotel executive chefs"),
derived from the dork's `sub_segment` via `categories.py`. It is filled **only on
`ENRICHED` rows** — the people you'll actually email — so you can read the master
and immediately know each person's type when drafting. `sync_master.py` and
`agent3_fullenrich.py` both apply it automatically; to re-label after editing the
`categories.SEGMENT_LABELS` map, just re-run `sync_master.py`.

### Keeping it in sync
`sync_master.py` folds every artifact (harvests, verified harvests, intermediate,
enriched) into the master. It is idempotent — run it after every stage. The
backfill already reconstructed 385 people from 1,054 gross rows and recovered the
`dork_id` provenance the enriched list had lost (DISCREPANCIES #3).

---

## 4. The daily protocol — swift, bounded, idempotent

A daily batch is **a slice, not the whole registry.** Running all 148 dorks
every day is the wrong instinct — it floods the funnel with duplicates. Do this:

1. **Pick the slice** → `plan_batch.py` (see §4a for *how* it picks). ~15–30 dorks.
2. **Harvest** → `run_dorks.py --dork-id <ids>`. Dedups against the master via
   normalized keys; writes a timestamped CSV.
3. **Verify in a Claude Code session** (see §4b) — Gates 1 & 2 over `title` +
   `snippet`, writing `verification_status` / `route_to_module` / `notes` into the
   harvest CSV. This runs on the **Max plan, $0 marginal** — *not* the billed API.
   Human ranks PASS by hook density (Gate 3 stays human, by design).
4. **Sync** → `sync_master.py`. Folds harvest + verification into the master,
   logs per-dork new-vs-dup yield (`logs/dork_yield.csv`) and the state mix.
5. **PASS lists** → `pass_lists.py --harvest <csv>`. Writes the run's
   `<harvest>_PASS.csv` (what this batch qualified) and refreshes
   `master_pass.csv` (the deduped roster of everyone qualified so far). §7.
6. **Enrich** → `agent3_fullenrich.py`, **capped at a fixed daily credit budget**
   (§5). The queue *is* the master: every `state==PASS` person, deduped by
   construction. It writes results straight back into the master (→ `ENRICHED` /
   `NO_CONTACT`) and stamps the natural-language `category` on each new ENRICHED
   row, so a billed person leaves the queue immediately — no `submitted_urls.txt`,
   no orphan misses. **The loop ends here.**

That's the whole loop. The master IS the contact book: `ENRICHED` rows carry the
deliverable email (and a `category` saying who they are), ready to draft against
directly. There is **no required export step** — `export_ready.py` still exists as
an *optional* "give me a flat CSV to hand off" button (§7), but the day-to-day
workflow (drafting emails from the master) never needs it.

Sustained ~50 enriched/day clears the campaign in ~3 working weeks — but only
while the dork inventory is being widened (§2). When daily new-unique yield
falls, the bottleneck is dorks, not effort. `logs/batch_log.csv` is the
recalibration data for the §1 rates — check it as the master grows.

### 4a. How the slice is chosen — NOT random

`plan_batch.py` uses an explicit two-phase policy:

- **Phase 1 — exploration (cold).** You cannot allocate intelligently before you
  know each dork's real yield, so any dork never logged in `dork_yield.csv` is
  top priority. Run breadth-first until every active dork has ≥1 measured run.
- **Phase 2 — exploitation (warm).** Score each dork by recent **new-unique
  yield × module-depth weight** (`plan_batch.MODULE_WEIGHT`). Highest scores
  run; exhausted/dead are parked; thin dorks starve. This *is* §2 in code.

Slice **size** is a capacity budget, not a magic number: 15–30 keeps one verify
run light and bounds credit spend. The real rule is *expected new-uniques ≈ your
daily verify+enrich capacity* — tune `--size` to that. Raise a deep module's
weight in `MODULE_WEIGHT` to harvest it harder; lower a thin one's to park it.

### 4b. Verification runs on the Max plan, not the paid API

The only LLM step is classification over `title` + `snippet` already in the
harvest (no live web calls). So it runs inside a **Claude Code session on the Max
plan — zero marginal cost**. `ANTHROPIC_API_KEY` is **not required**.

How to verify a harvest (default path):
1. Open the harvest CSV. For each unverified row, apply the module's
   `verification_spec.md`:
   - **Gate 1 (institution prestige)** — first a deterministic check against
     `module{N}_prestige_whitelist.csv` (a string match = instant PASS, no
     judgment). Only rows whose employer isn't a whitelist hit need a call.
   - **Gate 2 (personal agency)** — judge from title/snippet per the spec.
   - Employer not determinable from title+snippet → `NEEDS_REVIEW`, not FAIL.
2. Write `verification_status` (PASS / FAIL_GATE1 / FAIL_GATE2 / NEEDS_REVIEW),
   `route_to_module`, and a short `notes` into the harvest CSV in place. Leave
   `hook_density` blank (human-assessed, Gate 3).
3. The `market-scan-verifier` subagent can do this end-to-end — it also runs on
   the Max plan.

`agent2_verifier.py` is the **optional headless path** for the same gates via the
billed Anthropic API — only worth it for unattended cron automation with API
budget. For the human-paced daily loop, use the session path above and skip it.

---

## 5. Non-negotiables

- **Credit gate.** FullEnrich spends real money per contact. Never enrich
  without (a) confirming the row count and (b) a credit cap. Phone enrichment
  stays off unless explicitly requested. (User memory: "always ask before
  spending credits.")
- **Don't pay for the Anthropic API.** The user is on the Max plan; verification
  runs in-session on Max (§4b), not via `ANTHROPIC_API_KEY`. Don't reach for the
  billed API path unless the user explicitly asks for headless automation.
- **The master is the only source of truth — and the only thing read for
  enrichment/export.** Harvests are *verified in place* (the verifier adds
  `verification_status` to the harvest CSV); only `sync_master.py` then folds
  them into the master. No other stage reads a harvest or intermediate file, so
  "which file holds the truth?" always has one answer. Never re-`--rebuild` the
  master without every historical source present, and never hand-edit it.
- **Single writer to the master.** `master_contacts.csv` is rewritten whole on
  every save (rows re-sorted by state-rank then `norm_url` — the file is *not*
  append-only, so new rows are interleaved alphabetically, not added at the end).
  Two processes writing it at once (e.g. a `sync_master`/`agent3` run while
  someone edits or migrates it) is last-writer-wins and can silently drop whole
  rows. Run master-writing steps **one at a time**; never edit/migrate the master
  while a harvest/verify/enrich is in flight. (Alignment itself is safe: the
  store merges by normalized-URL *key*, so a row's fields always travel together
  — re-sorting can lose a row but can never scramble columns. Verified
  2026-06-21: 0 column mismatches, 0 misaligned enriched rows across 2,172.)
- **Provenance always travels.** A contact with no `dork_id`/`module` is a bug,
  not a contact.
- **No US/English default.** Honor each dork's real `gl_country`/`hl_language`.
  De-biasing toward the dork's true geo/language is mandatory, not optional.
  (User memory: de-bias US/English.)
- **Platform names ≠ scope.** "FullEnrich" is a vendor, not an instruction to
  enrich every field. Confirm scope before acting. (User memory.)
- **Normalize before you dedup.** Raw-string URL comparison is not dedup.

---

## 6. Dork lifecycle

Statuses (`module{N}_dork_registry.csv`): `active` · `backup` · `skipped` ·
`exhausted` · `dead`. Drive transitions from data, not feel:
- **`exhausted`** when new-unique yield declines across 3+ runs
  (`dork_methodology.md` §8). Exhausted dorks waste sweeps — park them.
- **`dead`** when consistently 0 results.
- Track `urls_harvested` and the per-dork new-vs-dup ratio (§4 step 3) so these
  calls are evidence-based.

To add or retire dorks, use the **`market-scan-dork-curator`** agent. To verify a
harvest, use **`market-scan-verifier`** (classifies on the Max plan, §4b). Don't
hand-edit the registry or verifier logic when an agent owns that surface.

---

## 7. The master is the deliverable; projections are optional

The enriched contacts live in the master with their email **and** a `category`
(§3) — that *is* the contact book you draft emails from. You don't export to use
them; you read `master_contacts.csv`, filter `state==ENRICHED`, and write.

The files below are **optional projections** of the master, regenerated on demand,
never hand-edited. Use them only if you specifically want a flat hand-off CSV:

| File | Tool | Contents | Needed? |
|---|---|---|---|
| `<harvest>_PASS.csv` | `pass_lists.py --harvest <csv>` | this run's PASS contacts | optional |
| `master_pass.csv` | `pass_lists.py` | every PASS person, deduped (roster) | optional |
| `enriched/export_ready_<date>.csv` | `export_ready.py` | ENRICHED **with email**, flat | optional hand-off |

`master_pass.csv` is a **human-readable roster projection** (PASS people with
parsed names + `state`), handy for eyeballing who qualified. It is *not* the
enrichment queue anymore — `agent3_fullenrich.py` reads the master directly, so
you never have to remember to refresh `master_pass.csv` before enriching. The
old `enriched/enrichment_ready_results.csv` and `enriched/submitted_urls.txt` are
superseded by the master's state (`ENRICHED`/`NO_CONTACT` = already billed).

---

## 8. Module status

Module 1 (Institutional Luxury) is the complete reference (all six data files).
Modules 2–6 have `dork_registry`, `prestige_whitelist`, `verification_spec`,
and now `icp`/`title_bank`/`institution_clusters`. Verify a module's six files
exist before authoring dorks against it (DISCREPANCIES #7).

---

## Quick reference

```bash
python plan_batch.py --module N --size 20       # pick today's dork slice (§4a)
python run_dorks.py --module N --dork-id <ids>  # harvest (dedups via master)
# verify: Claude Code session on Max (§4b) — writes status into the harvest CSV
python sync_master.py                           # fold into master_contacts.csv + logs
python pass_lists.py --harvest <csv>            # per-run + master PASS-only rosters (optional, human view)
python agent3_fullenrich.py --dry-run           # preview enrichment queue (= master PASS)
python agent3_fullenrich.py --limit N           # enrich PASS rows (CREDITS) — writes results + category into the master
# loop ends here — ENRICHED rows in master_contacts.csv carry email + category, ready to draft
# python export_ready.py                         # OPTIONAL flat hand-off CSV (not needed to draft)
# python agent2_verifier.py --harvest <csv>     # OPTIONAL headless verify (billed API)
```
All dedup/state lives in `master_contacts.csv` (via `master_store.py`) — it is
both the harvest dedup set and the "already billed" set (no `submitted_urls.txt`).
Logs in `logs/`. Keys in `.env`: `SERPAPI_KEY` (harvest) + `FULLENRICH_API_KEY` (enrich)
are required; `ANTHROPIC_API_KEY` is **optional** (only the headless verify path);
`BRAVE_API_KEY` is a harvest fallback. `master_contacts.csv` is the source of
truth — do not hand-edit; let the scripts write it.
Funnel to memorize:  10k gross  →  4.8k unique  →  1.4k PASS  →  1k enriched
Stage rates (Plan):   50% new       30% PASS        70% email
```

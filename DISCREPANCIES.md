# Discrepancy Audit — Market Scanning pipeline

Tracing the system from **definition** (specs/docs) → **workflow** (scripts) →
**final verified, enriched list of contacts**. Status as of audit date.

Severity: 🔴 breaks reproducibility/correctness · 🟠 inconsistency to reconcile · 🟡 cleanup.

> **Update (post-rulings).** User rulings since first audit: live **SerpAPI is the
> true process**; **enrichment is now in scope** (not V3); the **12-column enriched
> file is kept**; **Modules 2–6 helper files are now provided** (all six per module).
> Also, the `market-scan-verifier` agent definition supersedes the in-folder spec:
> **`hook_density` is human-assessed and left blank by the verifier — that was never
> the script's job**, which corrects item #1 below. Net effect:
> **#5, #7, #8 resolved; #4 = retire pilot spec (done); #6 = keep as-is.**
> **Open blockers before next run: #1 (build verifier) and #3 (stop harvest overwrite).**

---

## 🔴 1 — Agent 2 (Verifier) is not built, and two incompatible verification outputs exist

- `agent2_verifier_spec.md` defines the verifier, but **no `agent2_verifier.py` exists** in the folder. The only scripts are `run_dorks.py` (Agent 1) and `agent3_fullenrich.py` (Agent 3).
- Two divergent verification artifacts for the same batch:
  - `harvests/harvest_20260614_verified.csv` — **correct spec schema** (`verification_status, hook_density, route_to_module, notes`) but **252 of 274 rows are blank**; only 10 PASS / 7 FAIL_GATE1 / 4 FAIL_GATE2 / 1 ERROR. Looks like an aborted run.
  - `harvest_20260614_flagged.csv` — **different schema** (`firstname,lastname,company,linkedin_url,status,dork`), fully classified (64 PASS / 152 FAIL), and this is the one that actually fed enrichment.
- Consequence: **Gate 3 (hook density) was never applied** to the list that went downstream. The flagged file has no `hook_density`, so the tiered-outreach ranking (Tier A–D) defined in `module1_verification_spec.md` and `workflow.md` cannot exist. The "rank, don't filter" design goal was dropped.
- **Fix:** build `agent2_verifier.py` from the spec (a `market-scan-verifier` agent exists for exactly this), settle on the spec's schema, and re-verify a harvest end-to-end.

## 🔴 2 — `run_dorks.py` output does not match `agent1_harvester_spec.md`

| | Spec (`agent1_harvester_spec.md`) | Actual (`run_dorks.py`) |
|---|---|---|
| Columns | `harvest_id, dork_id, url, title, snippet, gl_country, hl_language, harvest_date, dedupe_flag` + blank `verification_status/hook_density/route_to_module/notes` | `dork_id, url, title, snippet, harvest_date, duplicate` |
| Filename | `harvest_YYYYMMDD_HHMM.csv` | `harvest_YYYYMMDD.csv` (date only) |
| Dedup field | `dedupe_flag` (0/1) | `duplicate` (true/false) |
| Registry update | `last_run_date, pages_harvested, urls_harvested` | same ✅ |

- The missing blank verification columns are why Agent 2's spec-schema output had to be created separately rather than filled in place.
- **Fix:** reconcile spec ↔ code. Either update `run_dorks.py` to emit the spec columns (preferred — Agent 2 expects them) or update the spec to match the leaner reality.

## 🔴 3 — Provenance gap: the enriched list cannot be reproduced from preserved harvests

- Of 216 contacts in `harvest_20260614_flagged.csv`, **only 45 appear in `harvest_20260614.csv` and 0 are unique to `harvest_20260613.csv`** — **171 trace to no preserved harvest** (checked with URL normalization, so not a formatting artifact).
- Likely root cause: `run_dorks.py` names harvests by **date only** and, on a same-day re-run, rewrites `harvest_YYYYMMDD.csv` (it preserves only the dorks *not* re-run). The larger harvest that produced the flagged list was overwritten/shrunk.
- Consequence: the final enriched list is not auditable back to its dorks — you can't tell which dork sourced 171 of the contacts.
- **Fix:** timestamp harvests (`_HHMM`, as the spec already says) so same-day runs never clobber; treat harvests as append-only.

## 🟠 4 — `pilot_script_spec.md` is superseded and contradicts the live design

- It describes a **single** script using **Brave as the primary engine** with `BRAVE_API_KEY`, country defaulting to US, and the leaner `dork_id,url,title,snippet,harvest_date` schema.
- The live system is **two/three agents**, **SerpAPI-default** (`SERPAPI_KEY`; Brave is the documented *fallback*), and Exigence 1.3 in `dork_methodology.md` explicitly warns against US/English defaulting.
- **Fix:** move to `0. Old Do Not Use/` (an older copy is already there) or add a "SUPERSEDED" banner. The README already flags it.

## 🟠 5 — Agent 3 exists ahead of its documented scope

- `workflow.md` repeatedly places enrichment in **"V3 territory — out of pilot scope"**, yet `agent3_fullenrich.py` is built and has already run (10 enriched rows).
- The harvester/verifier specs are numbered "Agent 1/2"; enrichment is "Agent 3" — but `workflow.md`'s "two-agent pilot" framing never mentions Agent 3.
- Also note the user memory: *"FullEnrich = platform name, not enrich-all-fields; always ask before spending credits."* Agent 3 spends credits per contact.
- **Fix:** update `workflow.md` to acknowledge Agent 3 as the built enrichment stage, with an explicit credit-cost gate.

## 🟠 6 — Final enriched output filename/schema differs from what Agent 3 writes

- `agent3_fullenrich.py` writes `enriched/enriched_YYYYMMDD.csv` with 12 columns (incl. `hook_density, dork_id, harvest_date, notes`).
- The actual file on disk is `enriched/enrichment_ready_results.csv` with **6** columns (`first_name,last_name,company,linkedin_url,most_probable_email,all_emails`) and only 10 rows.
- So the present enriched file is **also an ad-hoc/manual artifact**, not a clean Agent 3 run — consistent with Agent 2 never having produced `hook_density` (#1).
- **Fix:** once #1 is resolved, run Agent 3 properly so the enriched file carries hook/dork provenance.

## 🟠 7 — Modules 2–6 are only half-specified

- Each of M2–M6 has `dork_registry`, `prestige_whitelist`, `verification_spec` — but **no `title_bank`, `institution_clusters`, or `icp`** (M1 has all six).
- `workflow.md` says the "eight-file structure scales… only new content needed," and the dork-authoring loop in both `workflow.md` and `dork_methodology.md` *requires* the title bank and clusters. That loop can't be followed for M2–M6 as-is.
- **Fix:** either backfill the three missing files per module, or document that M2–M6 dorks were authored directly and the helper files are intentionally M1-only.

## 🟡 8 — Spec file had shell heredoc leakage (fixed)

- `agent2_verifier_spec.md` ended with stray `EOF` and `echo "agent 2 spec written"` lines — leftover from being written via a shell heredoc. **Removed during this audit.**

## 🟡 9 — Harvest duplicate volume is high

- `harvest_20260614.csv`: 151 of 274 rows are `duplicate=true` (only 123 new). Expected as dorks overlap across days, but worth watching against the methodology's "mark `exhausted` after 3+ declining runs" rule (`dork_methodology.md` §8).
- **Fix:** track new-vs-duplicate yield per dork over runs to drive `exhausted` decisions.

## 🔴 10 — `run_dorks.py` has no 429 backoff → SerpAPI throttle = silent false zeros

- SerpAPI Starter plan enforces **200 requests/hour**. On the 2026-06-21 cold
  sweep the cap tripped mid–Module 4 (~request 201; account emailed the block).
- `run_dorks.py` catches the throttle as a skipped call and the dork finishes
  "ok" with **0 rows** — indistinguishable in the log from a genuinely empty
  dork. Net: **72 of 94 dorks reported 0 rows in one contiguous block** (all of
  M5 and M6, most of M4) — they were *never actually harvested*, not exhausted.
- This is the same failure class as the 2026-06-15 M2 D016–D030 episode (HTTP
  429 false zeros), still unfixed.
- **Consequence:** "all dorks used / inventory exhausted" reads as TRUE when it
  is false. Yield logs for the throttled dorks are bogus zeros.
- **Fix:** add pause-and-retry (exponential backoff on 429 / SerpAPI throttle
  error) to `_serpapi_page`; treat a throttled call as *retry*, never as a
  zero-result. Cap the orchestrator at ≤200 requests/hour. Until then,
  `harvest_all.py` must run M4(rest)/M5/M6 in separate hourly windows. Re-run
  those ~65 dorks before trusting any exhaustion claim.

## 🟠 11 — Misfiring Module 3 dorks (verifier-surfaced, 2026-06-21)

The parallel Max verification of the M3 harvest flagged dorks whose results are
dominated by gate failures — keyword matches catching the wrong population:

| Dork | Symptom | Suggested fix |
|---|---|---|
| 3A.D004 | ~89% FAIL_GATE1 — "St"/"Saint" token pulls St Andrews, colleges, hospitals, golf clubs | retire or rewrite to whitelist institution names |
| 3A.D006 | ~80% FAIL_GATE1 — "Corporate Executive Chef" pulls cruise/catering/chains (MSC, Veratour, Aramark) | add `-cruise -catering -"tour operator"` |
| 3A.D010 | ~100% FAIL_GATE2 — junior/pastry sous at right hotels, wrong seniority | add `-"Junior Sous" -"Pastry Sous" -Commis` |
| 3A.D011 | FAIL_GATE1 — pastry *maisons* (Ladurée/Fauchon/Lenôtre/Hermé) aren't Michelin/50Best | whitelist/spec decision: do pastry maisons qualify? |
| 3A.D014 | mostly FAIL_GATE2 — generic hospitality/ops consultants, not 3C chef-consultants | tighten to named qualifying clients |
| 3A.D015 | FAIL — Per Se / EMP names are *past* tenure; current = kitchen mgr/line/student | add `-"kitchen manager" -"line cook" -"student"` |
| 3A.D017 | FAIL_GATE2 — matches "économe"/purchasing, not kitchen leadership | add `-"Économe" -"économat" -"achat"` |

Also recurring **homonym traps** across dorks (Den, Maido, Masa, Quince, Cheval
Blanc, Odette have non-prestige namesakes in other cities) — tighten with geo or
full-name qualifiers. **Owner:** `market-scan-dork-curator`, before re-harvest.

---

## Suggested remediation order

1. **#3 + #2** — timestamp harvests and align harvester columns (stops further provenance loss; cheap).
2. **#1** — build `agent2_verifier.py` from spec; re-verify a fresh harvest so `hook_density` exists.
3. **#6 + #5** — run Agent 3 cleanly on verified PASS rows; update `workflow.md` to include Agent 3 + credit gate.
4. **#4 + #7 + #8** — doc hygiene: retire the pilot spec, decide M2–6 file scope, (heredoc already fixed).

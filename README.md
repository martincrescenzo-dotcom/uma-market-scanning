> ⚠️ **Anonymized public copy.** All contact data in this repository has been
> stripped of personal information — names, job titles, employers, email
> addresses, and phone numbers are blanked. LinkedIn profile URLs and aggregate
> pipeline statistics (yield, state counts) are retained. API keys (`.env`) are
> excluded. This repo is published to share the *methodology and code*, not the
> contact data.

# Market Scanning — Folder Map & Operating Guide

> **What this folder is.** A lead-generation pipeline that finds high-value
> contacts in the luxury / fine-food & fragrance world. It does this in three
> stages: **harvest** LinkedIn profiles with Google "dorks" → **verify** them
> against prestige + seniority gates → **enrich** the survivors with email/phone.
> The work is split into six market **modules** (segments of the addressable
> population); Module 1 (Institutional Luxury) is the built reference, Modules
> 2–6 currently have data but no module-specific reference docs yet.

This README is the index for both humans and agents. Read it first, then the
two orientation docs: [`workflow.md`](workflow.md) (how the pipeline runs) and
[`dork_methodology.md`](dork_methodology.md) (how dorks are designed).

---

## The pipeline (as actually built)

```
 module{N}_dork_registry.csv          ← the dorks (one row each), per module
        │
        ▼
 run_dorks.py  (Agent 1 — Harvester)  ← SerpAPI/Google, 2-page cap
        │
        ▼
 harvests/harvest_YYYYMMDD.csv         ← raw LinkedIn URLs + title/snippet
        │
        ▼
 agent2_verifier.py   (Agent 2)        ← Gates 1 & 2 (Claude). Writes columns
        │                                 IN PLACE into the harvest CSV.
        │                                 hook_density left BLANK by design
        │                                 (human ranks it). Adds NEEDS_REVIEW.
        ▼
 verified harvest (PASS/FAIL/NEEDS_REVIEW, in-place columns)
        │
        ▼
 agent3_fullenrich.py  (Agent 3)       ← FullEnrich email/phone waterfall
        │                                 (spends credits — see memory note)
        ▼
 enriched/enriched_YYYYMMDD.csv         ← final enriched contact list
```

### Run order

```bash
python run_dorks.py --module 1 --dry-run                          # preview cost first
python run_dorks.py --module 1                                    # harvest → harvests/harvest_YYYYMMDD_HHMMSS.csv
python agent2_verifier.py --harvest harvests/harvest_…csv --dry-run   # preview verify
python agent2_verifier.py --harvest harvests/harvest_…csv             # verify in place (PASS/FAIL/…)
# human ranks PASS rows by hook density (Gate 3 — see verification spec)
python agent3_fullenrich.py --dry-run                            # preview enrichment
python agent3_fullenrich.py --limit 10                           # enrich PASS rows (credits!)
```

Keys live in `.env` (`SERPAPI_KEY`, `BRAVE_API_KEY`, `ANTHROPIC_API_KEY`, `FULLENRICH_API_KEY`).
See `.env.example`. **The verifier needs `ANTHROPIC_API_KEY` — not yet in `.env`; add it before running Agent 2.**

---

## File inventory

### Orientation docs (read these to understand the system)
| File | What it is |
|---|---|
| `README.md` | This map. |
| `workflow.md` | The two-agent operating workflow and the "eight files" model. |
| `dork_methodology.md` | Design principles for writing/critiquing dorks (Modules 1–6). |

### Specs (read by a builder agent; describe scripts to be built)
| File | Builds / describes |
|---|---|
| `agent1_harvester_spec.md` | Harvester → built as `run_dorks.py` (with deviations, see #2). |
| `agent2_verifier_spec.md` | Verifier → built as `agent2_verifier.py` (per the `market-scan-verifier` agent definition, which supersedes this spec on hook_density + NEEDS_REVIEW). |
| *(pilot_script_spec.md)* | ⚠ **Superseded** Brave-only single-script design; predates the two-agent split. Moved to `0. Old Do Not Use/pilot_script_spec_root_superseded.md`. |

### Scripts (the actual code)
| File | Stage | Reads | Writes |
|---|---|---|---|
| `run_dorks.py` | Harvest (Agent 1) | `module{N}_dork_registry.csv`, `.env` | `harvests/harvest_YYYYMMDD_HHMMSS.csv`; updates registry |
| `agent2_verifier.py` | Verify (Agent 2) | a harvest CSV, `module{N}_{prestige_whitelist.csv,verification_spec.md,icp.md}`, `.env` | same harvest CSV (adds `verification_status, hook_density, route_to_module, notes`); `verification_log_*.json` |
| `agent3_fullenrich.py` | Enrich (Agent 3) | latest/`--harvest` PASS rows, `.env` | `enriched/enriched_YYYYMMDD.csv`, `enriched/submitted_urls.txt` |

### Module data (the "eight files" — Module 1 only is complete)
Scripts find these by name in the folder root, so **filenames and location are
load-bearing** — `run_dorks.py` opens `module{N}_dork_registry.csv` from the
working directory.

| File pattern | Purpose | Edited by | Used by | M1 | M2–6 |
|---|---|---|---|:--:|:--:|
| `moduleN_dork_registry.csv` | Active dorks + geo/lang + run stats | Human | Agent 1 | ✅ | ✅ |
| `moduleN_prestige_whitelist.csv` | Vetted institutions (Gate 1) | Human | Agent 2 | ✅ | ✅ |
| `moduleN_verification_spec.md` | Three-gate filter+rank criteria | Human | Agent 2 | ✅ | ✅ |
| `moduleN_title_bank.csv` | Title vocabulary by seniority/lang | Human | Human (dork authoring) | ✅ | ✅ |
| `moduleN_institution_clusters.csv` | Loose clusters for dork composition | Human | Human (dork authoring) | ✅ | ✅ |
| `moduleN_icp.md` | Full ICP defs (downstream scoring) | Human | Downstream | ✅ | ✅ |

Dork counts: M1 28 (26 active), M2 30 (28), M3 28 (26), M4 21 (21), M5 24 (23), M6 26 (24).

### Outputs
| Path | Contents |
|---|---|
| `harvests/harvest_20260613.csv` | Raw harvest, 293 rows |
| `harvests/harvest_20260614.csv` | Raw harvest, 274 rows |
| `harvests/harvest_20260614_verified.csv` | Spec-schema verify attempt — **only 22 of 274 rows filled** (see #1) |
| `enriched/enrichment_ready_results.csv` | Final enriched contacts — 10 rows, 9 with email |

### `intermediate/` — ad-hoc artifacts of the 20260614 run (not produced by any current script)
The real lineage of the enriched list, but don't match any script's schema (see #1, #3). See `intermediate/README.md`.
- `intermediate/harvest_20260614_flagged.csv` — 216 contacts (`firstname,lastname,company,linkedin_url,status,dork`); **64 PASS / 152 FAIL**, no hook_density. This is what actually fed enrichment.
- `intermediate/enrichment_ready.csv` — the 64 PASS rows.
- `intermediate/enrichment_ready_full_name.csv` — same 64 + a `full_name` column.

Lineage confirmed: `flagged (64 PASS)` ⊆ `enrichment_ready (64)` ⊆ `enriched (10 done)`.

### `0. Old Do Not Use/`
Superseded copies (older registry, clusters, title bank, pilot spec, workflow,
zipped snapshots). Not read by anything. Differs from current — do not use.

---

## Known discrepancies — definition → workflow → final list

See [`DISCREPANCIES.md`](DISCREPANCIES.md) for the full audit. Headline items:

1. ✅ **FIXED — `agent2_verifier.py` built.** Gates 1 & 2 (Claude `claude-sonnet-4-6`), whitelist-first, writes columns *in place* into the harvest CSV, `hook_density` left blank by design, `NEEDS_REVIEW` for undeterminable employers, resumable. **Needs `ANTHROPIC_API_KEY` in `.env` to run.**
2. ✅ **FIXED — harvest overwrite.** `run_dorks.py` now writes `harvest_YYYYMMDD_HHMMSS.csv`; harvests are immutable per run, so a re-run can no longer clobber prior data.
3. ✅ **FIXED — FullEnrich dedup backfilled.** `enriched/submitted_urls.txt` now lists the 10 already-enriched URLs, so Agent 3 won't re-bill them on the next run.
4. 🟠 **`agent1_harvester_spec.md` is the stale doc, not the code** — `run_dorks.py`'s schema is the source of truth (the verifier is built against it; SerpAPI is the true engine). Update or demote the spec.
5. 🟡 **`workflow.md` still calls enrichment "out of pilot scope (V3)"** and never mentions Agent 3 — per ruling, enrichment is now in scope. Update the doc.

*Resolved since first audit:* `pilot_script_spec.md` retired to `0. Old Do Not Use/`; Modules 2–6 now have all six files; verifier `hook_density` question settled (human-assessed).

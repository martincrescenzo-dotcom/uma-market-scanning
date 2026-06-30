# MODULE 1 — Operational Workflow
## Two-agent pilot

---

## Two-agent architecture

The pipeline has two distinct agents, each with its own spec, scope, and failure modes.

```
[Dork registry]
      ↓
  AGENT 1 (Harvester) — SerpAPI calls per dork
      ↓
[Raw harvest CSV with LinkedIn URLs]
      ↓
  AGENT 2 (Verifier) — Claude API + Google search per row
      ↓
[Verified + ranked harvest CSV]
      ↓
  [Downstream — V3, Clay etc. — out of pilot scope]
```

The agents run separately, can be invoked independently, and have different cost profiles and runtime characteristics.

---

## The eight files

| File | Purpose | Edited by | Used by |
|---|---|---|---|
| `module1_institution_clusters.csv` | Loose institution clusters for dork composition | Human | Human writing new dorks |
| `module1_prestige_whitelist.csv` | Vetted institutions with verification source | Human | Agent 2 (Gate 1) |
| `module1_title_bank.csv` | Title vocabulary by seniority and language | Human | Human writing new dorks |
| `module1_dork_registry.csv` | Active dorks with geo/lang per row | Human | Agent 1 |
| `module1_verification_spec.md` | Three-gate criteria (filter + ranking) | Human | Agent 2 |
| `module1_icp.md` | Full ICP definitions (downstream V3 use) | Human | Downstream scoring step |
| `agent1_harvester_spec.md` | Agent 1 specification | Human (once) | Claude Code (builder) |
| `agent2_verifier_spec.md` | Agent 2 specification | Human (once) | Claude Code (builder) |

---

## V1 pilot workflow

### Setup phase
- Claude Code reads `agent1_harvester_spec.md` and builds `agent1_harvester.py`
- Claude Code reads `agent2_verifier_spec.md` and builds `agent2_verifier.py`

### Operational loop

**1 — Run Agent 1 (Harvester)**
```
python agent1_harvester.py --module 1 --output harvests/
```
Outputs `harvests/harvest_YYYYMMDD_HHMM.csv` with raw URLs + blank verification columns. Updates dork registry with run stats.

**2 — Run Agent 2 (Verifier)**
```
python agent2_verifier.py --harvest harvests/harvest_YYYYMMDD_HHMM.csv
```
Fills verification_status, hook_density, route_to_module, notes columns in place. Writes audit log.

**3 — Human review (optional, sample-based)**
Spot-check Agent 2's decisions, especially borderline cases. Override where needed by editing the CSV directly.

**4 — Downstream handoff (V3 territory)**
Filter to PASS rows. Sort by hook_density (HOOK_STRONG first). Push to whatever enrichment stack handles V3.

**5 — Update registry**
Status changes (`active` → `skipped` / `exhausted` / `dead`) are manual decisions based on harvest yield.

---

## Why two agents (not one script)

- **Different cost profiles.** Agent 1 costs SerpAPI credits (cheap, per query). Agent 2 costs Claude API tokens (more variable, per row). Different optimisation pressures.
- **Different runtime.** Agent 1 runs in ~1.5 minutes. Agent 2 runs in 15-30 minutes. Coupling them means slow batches even when the harvest stage is fast.
- **Different failure modes.** Agent 1 fails on SerpAPI errors. Agent 2 fails on Claude rate limits or bad classification. Debug independently.
- **Different iteration speed.** Agent 1's logic rarely changes (just SerpAPI parameters). Agent 2's logic evolves as the verification spec sharpens. Decoupling lets Agent 2 be tuned without breaking Agent 1.
- **Resumability.** Agent 2 can be re-run on the same harvest if verification logic improves, without re-running expensive SerpAPI calls.

---

## How to add a new dork

1. Identify gap (sub-segment, language, country, institution cluster underrepresented in recent verified harvests)
2. Pull titles from `module1_title_bank.csv`
3. Pull institutions from `module1_prestige_whitelist.csv` (preferred — Agent 2 will pass Gate 1 quickly) or `module1_institution_clusters.csv`
4. Compose dork string: `site:linkedin.com/in/ (title cluster) (institution cluster)`
5. Add row to `module1_dork_registry.csv` with `status=active`, unique `dork_id`, correct `gl_country` and `hl_language`
6. Runs automatically next time Agent 1 executes

---

## How to retire a dork

Set `status`:
- `active` — runs on next batch
- `backup` — runs only with `--include-backup` flag
- `skipped` — kept for record, don't run
- `exhausted` — yielding same people repeatedly
- `dead` — returns 0 results consistently

Retired dorks stay in the registry.

---

## V3 — when verification has proven the pipeline

Once Agent 2 PASS yield is stable across multiple runs, automation extends downstream:
- Verified PASS rows → Clay (or equivalent) for Proxycurl enrichment + email waterfall
- Tier A profiles (HOOK_STRONG) → personalised email outreach
- Tier B profiles (HOOK_MODERATE) → personalised email with the one hook found
- Tier C profiles (HOOK_WEAK) → LinkedIn DM track
- Tier D profiles (HOOK_NONE) → LinkedIn network-building track

The eight pilot files stay unchanged. V3 adds infrastructure downstream of Agent 2.

---

## When to extend to Modules 2-6

The eight-file structure scales. Modules 2-6 each get their own set of six data/spec files. The two agent scripts read `--module N` and work identically on the new files. No new code needed — only new content.

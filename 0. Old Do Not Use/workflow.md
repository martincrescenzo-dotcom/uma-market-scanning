# MODULE 1 — Operational Workflow
## V1 Pilot → V2 Automation

---

## The four files

| File | Purpose | Edited by | Read by |
|---|---|---|---|
| `module1_institution_clusters.csv` | Reference layer of named institutions grouped into clusters | Human (occasionally) | Human writing new dorks |
| `module1_title_bank.csv` | Title vocabulary across seniority and language | Human (occasionally) | Human writing new dorks |
| `module1_dork_registry.csv` | Active dorks ready to run | Human (frequently — adding, refining) | Pilot script |
| `module1_icp.md` | ICP definitions and relevance criteria | Human (once, then stable) | Used downstream when enrichment + scoring is added |

---

## V1 Pilot workflow

The pilot scope is **dorks in → LinkedIn URLs out**. Enrichment, email resolution, hook generation, and outreach happen downstream, separately, on whatever stack you choose. The pilot does not plug into Clay or any enrichment provider.

### Step 1 — Build the pilot script via Claude Code
Claude Code reads `pilot_script_spec.md` and builds `run_dorks.py`.

### Step 2 — Run the pilot
Execute the script. It reads `module1_dork_registry.csv`, runs all dorks where `status=active` against the Brave Search API with `count=20` (2-page cap), and outputs `harvests/harvest_YYYYMMDD.csv` containing harvested LinkedIn URLs.

### Step 3 — Update the registry
The script writes `last_run_date`, `pages_harvested`, `urls_harvested` back into the registry per dork. Status changes (`active` → `skipped` / `exhausted` / `dead`) are made manually by the human.

### Step 4 — Hand off the harvest
The harvest CSV is the deliverable. Hand it to whatever downstream process you choose for enrichment, scoring, and outreach.

---

## V2 Automation — when V1 has stabilised

Once the dork registry is tuned and the harvest is reliable, automation can extend into the downstream stages: Clay for enrichment + email + scoring + hook generation. This is out of scope for V1.

### What stays the same between V1 and V2
- The four files. Same registry, same ICP definitions.
- The 2-page discipline. Hard-coded `count=20`.

### What changes in V2
- Downstream enrichment automated via Clay (or equivalent)
- Scheduled execution rather than manual triggering
- Daily output rather than batch output

---

## How to add a new dork

1. Identify gap (a sub-segment, language, or institution cluster underrepresented in current harvest)
2. Pull titles from `module1_title_bank.csv` matching the seniority and language needed
3. Pull institutions from `module1_institution_clusters.csv` matching the cluster needed
4. Compose dork string in the format: `site:linkedin.com/in/ (title cluster) (institution cluster)`
5. Add row to `module1_dork_registry.csv` with status `active` and a unique dork_id
6. Run via pilot script next batch

---

## How to retire a dork

Set `status` field in the registry:
- `active` — run on next batch
- `backup` — only run if main set underyields
- `skipped` — do not run, kept for historical record
- `exhausted` — same people repeating, kept for historical record
- `dead` — returns 0 results consistently, kept for historical record

Retired dorks stay in the registry. They are not deleted.

---

## When to extend to Modules 2-6

The four-file structure scales — Modules 2-6 each get their own quadruplet:
- `module2_institution_clusters.csv` / `module2_title_bank.csv` / `module2_dork_registry.csv` / `module2_icp.md`

The pilot script reads `--module 2` and works identically on the new files.

# AGENT 2 — VERIFIER
## Specification for Claude Code

---

## Identity

Agent 2 is the **verifier**. Reads Agent 1's raw harvest, applies the three gates from `module1_verification_spec.md`, writes verification status and ranking tags back into the harvest CSV.

Agent 2 does not run dorks, does not enrich with Proxycurl, does not generate hooks beyond classification. Its job is filter + rank.

---

## Inputs

- `harvests/harvest_YYYYMMDD_HHMM.csv` — raw harvest from Agent 1
- `module1_prestige_whitelist.csv` — vetted institutions with verification source
- `module1_verification_spec.md` — three-gate criteria (Gates 1, 2 as filter; Gate 3 as ranking)
- `.env` with `ANTHROPIC_API_KEY` and optionally `SERPAPI_API_KEY` (for Google search per profile to find hooks)

---

## Outputs

- Same harvest CSV, columns filled in:
  - `verification_status` — PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE
  - `hook_density` — HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE (PASS rows only)
  - `route_to_module` — 2/3/4/5/6 if WRONG_MODULE
  - `notes` — Claude's reasoning per row (one sentence)

- `verification_log_YYYYMMDD_HHMM.json` — audit log
  - Per row: input snippet, gate scores, Claude reasoning, search queries run

---

## How verification works per row

For each row in the harvest CSV, Agent 2 executes this sequence:

### Step 1 — Gate 1 (institution prestige)

Extract the institution name from the LinkedIn `title` field. The title format is typically: `"Name - Role - Institution | LinkedIn"`.

Check institution against `module1_prestige_whitelist.csv`:
- If exact or fuzzy match found → Gate 1 PASS, note the whitelist_id
- If no match → run Claude API with the institution name + the Gate 1 criteria from `module1_verification_spec.md` to decide PASS or FAIL_GATE1
- If FAIL_GATE1 → write status, skip Gates 2 and 3

### Step 2 — Gate 2 (personal agency)

Extract the role title from the LinkedIn `title` field.

Run Claude API with the role + Gate 2 criteria:
- If clearly target/+1/+2 seniority → PASS
- If clearly assistant/coordinator/PR/marketing → FAIL_GATE2
- If clearly chef or culinary creation → WRONG_MODULE, set `route_to_module=3`
- If founder/distributor/investor → WRONG_MODULE, set `route_to_module=6`
- Borderline -1 cases at Tier 1 institutions → PASS

If FAIL_GATE2 or WRONG_MODULE → write status, skip Gate 3.

### Step 3 — Gate 3 (hook density) — only for PASS rows

Run a Google search for: `"<name>" "<institution>"` to find press mentions, events, publications.

Optionally also: `"<name>" interview OR speaker OR panel` to surface event appearances.

Pass results + the LinkedIn snippet to Claude API with the hook criteria:
- Count specific named things (producer, event, publication, decision)
- 2+ specific → HOOK_STRONG
- 1 specific → HOOK_MODERATE
- Generic mentions only → HOOK_WEAK
- Nothing found / profile stripped → HOOK_NONE

### Step 4 — Write back

Update the harvest CSV row with verification_status, hook_density, route_to_module, notes.

---

## Hard-coded operational rules

1. **Whitelist-first.** Always check the whitelist before calling Claude — saves tokens on the easy cases.
2. **Gate sequence is strict.** Fail-fast: if Gate 1 fails, do not run Gate 2 or 3. Saves tokens and time.
3. **Hook search is optional per row.** Only run Google search for hook discovery on rows that pass Gates 1 and 2. For rows where the LinkedIn snippet itself already contains a specific named thing, skip the search and classify directly.
4. **Token budget per row.** Hard cap of ~2000 input tokens per Claude call. If profile snippet plus context exceeds, truncate.
5. **Rate limit safe.** Respect Anthropic API rate limits. Default to 5 concurrent calls maximum.
6. **No retries on Claude failures.** Log error, mark row as `verification_status=ERROR`, continue.
7. **Resumability.** If interrupted, Agent 2 can resume from where it left off — skip rows where `verification_status` is already filled.

---

## CLI

```
python agent2_verifier.py --harvest harvests/harvest_YYYYMMDD_HHMM.csv
```

Optional flags:
- `--dry-run` — classify but don't write back
- `--skip-hook-search` — only run Gates 1 and 2, leave hook_density blank
- `--reverify` — re-run on already-verified rows
- `--limit 50` — verify only N rows (for testing)

---

## Anthropic API call shape

For Gate 1 and 2 classification, the system prompt contains the verification spec. The user message contains the row's title, snippet, and any whitelist match data. Claude returns structured JSON with gate decisions and reasoning.

Use Claude Sonnet for cost efficiency. Verification is classification, not generation — Sonnet's accuracy is sufficient and the cost is ~3-5x lower than Opus.

---

## Estimated build and run time

- Build via Claude Code: 4-6 hours (more complex than Agent 1 due to multi-step classification + structured output)
- Runtime per Module 1 batch of 300 URLs: ~15-30 minutes
- Cost per batch: ~$1-3 in Claude API tokens, ~$0.50-1 in SerpAPI for hook searches

---

## What Agent 2 outputs to the human

After running, the harvest CSV is sortable/filterable by:
- `verification_status = PASS` → ready for outreach pipeline
- `hook_density = HOOK_STRONG` → Tier A priority outreach
- `route_to_module = 3` → routed to chef module's verification queue
- `verification_status = FAIL_GATE1` → review the institution to decide if whitelist needs updating

The human's job is to spot-check Agent 2's decisions (especially borderline cases marked with low confidence in notes) and override where needed.

---

## Out of scope

- Running new dorks (Agent 1)
- Proxycurl enrichment (downstream, V3)
- Email resolution (downstream, V3)
- Generating outreach copy (downstream, V3)
- Decision on what to do with FAIL rows (human)
# Intermediate artifacts — 20260614 run

These are **one-off byproducts** of the 20260614 batch, not output of any current
script. They are kept because they are the **actual lineage of the enriched list**
(`../enriched/enrichment_ready_results.csv`).

- `harvest_20260614_flagged.csv` — 216 contacts verified ad-hoc (64 PASS / 152 FAIL). Schema `firstname,lastname,company,linkedin_url,status,dork` — note it has **no hook_density** (see `../DISCREPANCIES.md` #1).
- `enrichment_ready.csv` — the 64 PASS rows, ready for FullEnrich.
- `enrichment_ready_full_name.csv` — same 64 + a `full_name` column.

Lineage: flagged (64 PASS) → enrichment_ready (64) → enriched (10 done, 9 with email).

⚠ 171 of these 216 contacts do not trace back to any preserved harvest in
`../harvests/` (see `../DISCREPANCIES.md` #3). Once Agent 2 is built and harvests
are timestamped, this whole folder should be regenerable and can be retired.

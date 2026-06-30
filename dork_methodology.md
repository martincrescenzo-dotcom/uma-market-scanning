# Dork Construction Methodology
## Reference document for the dork-improving agent

---

## 0 — Purpose of this file

This document is read by an agent (human or AI) tasked with **extending, refining, or critiquing the dork registries** across Modules 1-6. It encodes the principles, exigencies, and complementarity logic that the existing dorks already embody so that additions and revisions stay coherent with the system.

This is not a tutorial on Google dork syntax. It assumes the reader knows `site:`, `intitle:`, Boolean `OR`, quoted strings, exclusion `-`. It covers the **system design choices** — what's deliberate, what's load-bearing, and what the failure modes look like.

---

## 1 — Core exigencies (the standards every dork must meet)

These are non-negotiable. A dork that violates any of them is bad even if it yields results.

### Exigence 1.1 — Both axes locked

**Every dork combines a title cluster AND an institution cluster.** Never title-only, never institution-only.

- Title-only: searches for "Senior Sourcing Manager" return every sourcing manager in the world. Useless.
- Institution-only: searches for "Givaudan" return all 16,000 Givaudan employees regardless of role. Useless.
- Combined: title cluster `("Head of Naturals Sourcing" OR "Director Naturals Sourcing")` × institution cluster `("Givaudan" OR "Firmenich" OR "IFF")` returns the ~30 people we actually want.

The early Module 1 test showed why this matters. Dork 1A.D02 used `"F&B Manager" OR "Restaurant Manager"` without institution lock — yielded bar staff and chain restaurant managers. The fix was locking those title variants to the institution cluster.

**Exception:** trade-press cross-reference dorks (e.g. 1A.D015, 2A.D024) deliberately don't return LinkedIn URLs — they return articles. They use title × publication site filter instead of title × institution. These are tagged differently and the harvester treats them differently.

### Exigence 1.2 — Two-page cap absolute

Every dork is set to harvest at most 20 results (Google's first 2 pages). This is hard-coded in the harvester (`num=20` for SerpAPI). It is never relaxed.

The rationale: pages 3+ have rapidly degrading signal density. Going to page 10 doesn't give you 5× more relevant profiles, it gives you 5× more noise plus marginal relevant profiles. Better signal comes from **writing a new dork** that surfaces a different slice of the population.

If a dork is yielding only 5 relevant results in 2 pages, that's a signal to write 3 narrower dorks, not to harvest 5 more pages.

### Exigence 1.3 — Language is institution-coupled, not geography-coupled

The Tokyo lesson from the Module 1 test: a Japanese-character dork (`料理長` etc.) on `gl=jp` correctly returns Japanese-domestic luxury staff but misses the international hotel chains in Tokyo (Aman, Bulgari, Mandarin Oriental) where the same professionals write their LinkedIn titles in English.

Decision rule: for each institution cluster, pick the language(s) that the **professionals at that cluster actually use on LinkedIn**, not the language of the country.

| Cluster type | Language choice |
|---|---|
| French heritage maisons (Ladurée, Pierre Hermé) | French primary |
| Italian heritage maisons (Cova, Marchesi) | Italian primary |
| Japanese international luxury (Aman Tokyo) | English |
| Japanese domestic luxury (Toraya, Sugalabo) | Japanese + English |
| Big 6 F&F houses | English (industry common language) |
| Grasse heritage F&F | French |
| Spanish/Iberian luxury | Spanish |
| German DACH luxury | German + English (backup) |
| US/UK premium publications | English |
| Latin American academic | Spanish |

The `language` field in the dork registry holds this decision. The `gl_country` and `hl_language` are the SerpAPI parameters that pass through to Google. They must match the language choice, not the country of the people.

### Exigence 1.4 — Adjacent seniority included deliberately

Each sub-segment has dorks at four seniority bands:
- **-1** (one level below target) — more reachable, often more responsive to outreach
- **target** — the primary persona
- **+1** (one level above) — strategic context, more famous but less reachable
- **+2** (CEO / Founder / GM at the institution) — the person above the +1

Don't collapse these. -1 and +2 catch people who aren't on target dorks, and the priority of outreach should differ across bands. The reachable -1 is often more valuable than the famous +2.

### Exigence 1.5 — Underdog clusters explicitly included

Each module has at least one cluster of "underdog" institutions — small, family-run, less famous, but ingredient-serious. Examples:
- Module 1: private member clubs, fashion house cafés, spirits hospitality
- Module 2: independent naturals brokers, truffle specialists, single-origin ingredient houses
- Module 3: 2-star ingredient-driven independents outside the obvious 3-star elite
- Module 6: heritage family specialty ingredient houses

Underdog clusters exist because the obvious institutions are also the most over-indexed by competitors. Underdog dorks catch the people who actually have time to reply.

### Exigence 1.6 — Trade-press cross-reference dorks are separate

Each module has 1-3 dorks of the form `(title) (institution) site:tradepress1.com OR site:tradepress2.com`. These return articles where named individuals are quoted, not LinkedIn profiles.

These dorks have different downstream handling: the harvester extracts named individuals from the article, then the verifier does a LinkedIn lookup on the name + institution. They are tagged in the registry so the harvester knows not to filter out non-LinkedIn URLs.

Don't merge these with LinkedIn-targeted dorks. The yield shape and downstream processing differ.

### Exigence 1.7 — Recency cap on appointment dorks

Appointment dorks (e.g. `("appointed" OR "named") (title) (institution) 2024 OR 2025 OR 2026`) are the single highest-quality dork type per yield, because every result is:
- A verified current role at a named institution
- A built-in hook (the appointment itself)
- Often includes contact info in the press release

But these dorks must always include a recency operator (`2024 OR 2025 OR 2026`). Without it, you get historical appointments from 2018 that are no longer current.

Recency window: typically last 24 months. Update the years quarterly as the system runs.

---

## 2 — The dork construction grammar

Every dork in the registry follows this pattern:

```
site:linkedin.com/in/ (TITLE_CLUSTER) (INSTITUTION_CLUSTER)
```

Where:
- `TITLE_CLUSTER` = 4-10 title variants from the title bank, OR'd together, all in quotes, drawn from the same seniority band where possible
- `INSTITUTION_CLUSTER` = 5-15 institution names from one cluster (or 2 closely-related clusters), OR'd together, in quotes where multi-word

Variations on this pattern:
- **Trade-press dorks:** drop `site:linkedin.com/in/`, replace with `site:tradepress1.com OR site:tradepress2.com`
- **Appointment dorks:** wrap with `("appointed" OR "named" OR "joins as")` prefix and `2024 OR 2025 OR 2026` recency suffix
- **Award/event dorks:** replace institution cluster with award/event names (e.g. Sophie Coe Prize, Esxence, Bocuse d'Or, James Beard Award)

### Construction order

When writing a new dork:
1. Pick the gap to fill (sub-segment × cluster × seniority × language)
2. Pull 4-10 title variants from `title_bank.csv` matching seniority + language
3. Pull 5-15 institutions from `institution_clusters.csv` or `prestige_whitelist.csv`
4. Set `gl_country` and `hl_language` per Exigence 1.3
5. Test in Google manually (paste the dork, check first page relevance)
6. If first-page signal density is <50%, the dork is wrong — debug before adding to registry

### Token count

Each dork should stay under ~300 characters total (Google's effective query length limit is around 32 words). If a title cluster has 10 variants and an institution cluster has 15, the dork may exceed this. In that case split into two narrower dorks rather than one over-long dork.

---

## 3 — Seniority architecture

For each sub-segment, the title bank defines 4 seniority bands. Their roles in the system:

### -1 (assistant / deputy / sous / junior at qualifying institution)
- **More reachable** than target seniority
- Often more responsive to outreach (less inundated)
- Often promoted to target within 18 months
- **Critical:** -1 titles MUST be locked to a qualifying institution. "Sous Chef" alone returns every cook in the world. "Sous Chef" + qualifying restaurant name returns the right person.

### target (the primary persona)
- Most dorks live here
- Standard outreach approach
- Public footprint usually sufficient for hook discovery

### +1 (group / VP / senior director / chief)
- Strategic context — often informs who the target persona reports to
- Less reachable (more inundated, more gatekeepers)
- Useful for understanding institutional priorities

### +2 (GM / Managing Director / CEO / Founder)
- The person above +1
- Especially relevant for small institutions where the CEO is the decision-maker
- For maisons / palace hotels: the GM personally drives F&B at smaller properties
- For founders (Module 6): this IS the target

Decision rule per module:
- Modules with **large organisations** (Big 6 F&F, hotel groups): heaviest weight on -1 and target dorks. +2 is occasional.
- Modules with **small organisations** (Module 6 founders, Module 2 niche perfumery, Module 2 independent brokers): heaviest weight on +2 (which IS the target there).
- Modules with **academic structure** (Module 4): different bands entirely — Assistant/Associate/Full Professor + Postdoc + Dean/Director. The academic ladder doesn't map to the corporate -1/+1/+2 cleanly.

---

## 4 — Complementarity logic

The dorks are not standalone. They are a **complementary set** that achieves coverage through diversity, not through individual dork breadth.

### Why narrow dorks beat broad dorks

A broad dork returning 200 results has perhaps 30% signal density and is dominated by the most famous individuals (who are also the hardest to reach).

A set of 10 narrow dorks each returning 20 results has 70%+ signal density and surfaces working-level professionals.

Narrow dorks beat broad dorks at:
- Total relevant volume (10 × 14 relevant > 1 × 60 relevant)
- Working-level vs famous-level discovery
- Signal-to-noise ratio for downstream verification
- Cost efficiency (Brave/SerpAPI billing per query, narrow dorks waste less)

### How the dorks complement each other

Four orthogonal axes of diversification produce the complementarity:

**Axis 1 — Institution cluster.** Different clusters surface different populations. A Module 1 dork against LVMH portfolio surfaces different people than against private member clubs, even with the same title cluster.

**Axis 2 — Seniority band.** -1 and target dorks at the same cluster return mostly different people (some overlap at senior sous chefs who are about to be promoted).

**Axis 3 — Language.** A French-language dork against French maisons surfaces French nationals; an English-language dork against the same maisons surfaces the international staff. Different populations, both relevant.

**Axis 4 — Dork type.** LinkedIn-targeted, trade-press cross-reference, and appointment dorks return different shapes of data and different individuals. A target seniority person at LVMH might be invisible on a LinkedIn dork (private profile) but visible on an appointment dork (their hiring was covered in WWD).

For a sub-segment to be well-covered, dorks must span all four axes.

### When two dorks overlap

If dork A and dork B return >50% of the same URLs, they are redundant. The fix is to narrow one of them on a different axis (different language, different cluster sub-tier, different seniority band). Don't delete the redundant dork — first try narrowing.

---

## 5 — Yield expectations

Calibrate against these numbers. If a dork's yield falls outside the range, investigate.

### Yield per dork

| Dork type | Expected URLs in 2 pages |
|---|---|
| Target seniority × Big-name cluster (e.g. LVMH F&B) | 20-40 |
| Target seniority × Tier 2 cluster | 10-25 |
| -1 seniority × Tier 1 cluster | 15-30 (more people, lower seniority) |
| +1 seniority × Big-name cluster | 5-15 |
| +2 seniority × Tier 1 cluster | 10-25 |
| Underdog cluster (any seniority) | 5-15 |
| Trade press cross-reference | 5-20 articles |
| Appointment recency | 10-25 |
| Award/event jury | 5-15 |
| Backup language (DE / ES at large scope) | 5-15 |

### Yield per module per batch

| Module | Expected unique LinkedIn URLs per batch (28-30 dorks) |
|---|---|
| 1 — Institutional Luxury | 200-500 |
| 2 — F&F Industry | 200-450 |
| 3 — Chef & Kitchen | 250-550 |
| 4 — Academic | 80-150 (smaller pool, structurally) |
| 5 — Media & Writing | 150-300 |
| 6 — Commercial & Investment | 200-400 |

### Verified PASS rates after Agent 2

| Module | Expected PASS rate |
|---|---|
| 1 | 40-55% |
| 2 | 45-55% |
| 3 | 35-50% |
| 4 | 30-50% (academics harder to verify) |
| 5 | 35-50% (Substack tier raises FAIL_GATE1) |
| 6 | 25-35% (broadest pool, hardest to filter) |

A Module 6 batch yielding 30% PASS is not a failure — it's a property of the segment. A Module 1 batch yielding 30% PASS is a sign of dork degradation.

---

## 6 — Failure modes and fixes

When dorks underperform, the symptom maps to a specific cause.

### Symptom: dork returns <5 results
**Likely cause:** title cluster too narrow OR institution cluster too narrow OR both.
**Fix:** expand title or institution cluster. If the institution cluster is small (e.g. 3 names), try combining with adjacent cluster.

### Symptom: dork returns 100+ pages of mixed results
**Likely cause:** title or institution cluster too broad, OR axes not locked (Exigence 1.1 violation).
**Fix:** verify both axes are locked. If both axes are locked and yield is still noisy, narrow the institution cluster — likely it includes a generic term (e.g. "Hotel" rather than specific hotel names).

### Symptom: dork returns mostly noise unrelated to sub-segment
**Likely cause:** title cluster uses common terms outside the F&F/luxury/food context (e.g. "Manager" alone catches every manager).
**Fix:** require institution name in every result. Add negative filters (`-"sales" -"retail" -"banking"`) if specific industries are leaking through.

### Symptom: dork returns relevant people but mostly at wrong sub-segment
**Likely cause:** title cluster spans multiple sub-segments (e.g. "Director of Hospitality" returns both Module 1 maison F&B directors AND Module 3 palace hotel exec chefs).
**Fix:** add MECE exclusion to title cluster (e.g. `-"Chef"`). If exclusion isn't possible, accept the leak and let verification route at Gate 2.

### Symptom: dork returns relevant institution but wrong tier
**Likely cause:** institution cluster includes both Tier 1 and Tier 2/3 institutions OR includes self-described "luxury" that fails Gate 1.
**Fix:** verify each institution in the cluster against the prestige whitelist. Remove non-whitelist entries OR move them to a separate cluster with a different dork.

### Symptom: dork yields decline over successive runs
**Likely cause:** dork is exhausting its addressable population. Same people keep appearing.
**Fix:** mark `status=exhausted`. Write new dorks at different axes — different language, different sub-tier of institutions, adjacent seniority.

### Symptom: results are present but all old / no longer at named institutions
**Likely cause:** dork captures legacy profiles where the person has moved on.
**Fix:** add recency filter or appointment-based dork variant. For LinkedIn dorks, Google's freshness handling is limited — instead, increase verification weight on Agent 2's "current role" check.

---

## 7 — Expansion guidance

When adding new dorks, prioritise in this order:

### Priority 1 — Fill seniority gaps within existing clusters
If a sub-segment has target and -1 dorks but no +2 dorks, write the +2 dorks first. This expands surface without requiring new research.

### Priority 2 — Add language variants for existing clusters
French heritage maison clusters with only English dorks miss French-speaking professionals. Add the French-language equivalent dorks.

### Priority 3 — Add underdog clusters
For each module, identify institutions in the verification spec or ICP that aren't yet in any cluster. Add them as a new cluster + matching dork.

### Priority 4 — Add adjacent-domain crossover dorks
Module 1 maisons employ people via Module 3 chef networks. Cross-reference dorks (e.g. "joined from [previous Michelin restaurant] to [maison F&B role]") catch career transitions.

### Priority 5 — Add new modules or sub-segments
Lowest priority. Only do this if existing modules are fully exhausted and the user has identified a new persona that doesn't fit anywhere.

### Always avoid

- Adding a dork that overlaps >50% with an existing dork (redundant)
- Adding a dork without testing it manually first (risk of polluting harvest)
- Adding a dork without specifying gl_country and hl_language correctly
- Adding a dork that violates Exigence 1.1 (both axes locked)

---

## 8 — Retirement logic

Use the `status` field:

| Status | Meaning | When to apply |
|---|---|---|
| `active` | Runs every batch | Default for verified dorks |
| `backup` | Runs only with `--include-backup` flag | Low-confidence dorks worth keeping in reserve, or language variants for less-prioritised markets |
| `skipped` | Not run, kept for historical reference | Tested and found to underperform, kept to avoid re-trying |
| `exhausted` | Same population repeating, dork has reached saturation | Mark after 3+ runs of declining new URLs |
| `dead` | Returns 0 results consistently | Mark after 3+ runs of empty yield |

Don't delete retired dorks. They're part of the institutional memory — knowing what was tried prevents re-discovery.

---

## 9 — Module-specific adaptations

### Module 1 (Institutional Luxury) — the reference
Largest dork count, deepest institution coverage. Use as the template for the others.

### Module 2 (F&F Industry) — at reference depth
Industry has a well-defined player set (Big 6 + Tier 2 + Grasse heritage + niche prestige). MECE rule: independent brokers go to sub-segment 2E, not Module 6.

### Module 3 (Chef and Kitchen) — at reference depth
Larger global pool than Module 1 due to Michelin chef count. MECE rule: claims all chefs including those at palace hotels (which Module 1 routes here).

### Module 4 (Academic) — structurally adapted
Smaller pool (~100-200 globally relevant scholars). Reduced dork count (21 vs 28). Different platforms — Academia.edu, ResearchGate, Google Scholar matter as much as LinkedIn. Hook density taxonomy differs: peer-reviewed work + book + general-audience output, not "trade press appearance."

### Module 5 (Media and Writing) — at reference depth
3 sub-segments — staff editors, freelance/cookbook authors, Substack/podcast. Whitelist verification harder for Substack tier (no institutional scaffolding) — uses paid subscriber count + masthead crossover as proxies.

### Module 6 (Commercial and Investment) — broader pool, lower PASS rate
Hardest module to whitelist cleanly. "Premium" is a marketing term used by mass-market brands. Verification leans on **ingredient seriousness** (direct trade, single origin, DOP/PGI, Slow Food, B Corp) more than institutional prestige. Expect 25-35% PASS rate; this is the segment's property, not a dork failure.

---

## 10 — Known gaps and open questions

These are unresolved as of this writing. An improving agent should consider them.

### Gap 1 — Title variants in additional languages
Current title banks cover EN / FR / IT / ES / DE / JA primarily. Korean, Chinese (Mandarin), Portuguese (BR/PT), Russian, Arabic — all relevant for at least some sub-segments and not yet covered.

### Gap 2 — Underdog institutions in non-French/Italian markets
Module 1's Tier 2 underdogs (private member clubs, fashion house cafés) are skewed toward UK/France/US. Equivalent underdog institutions exist in Asia, Latin America, Middle East but are not yet in clusters.

### Gap 3 — Female-led / underrepresented founders in Module 6
Module 6's prestige whitelist over-indexes on male founders / European/US institutions. Not a verification problem; a coverage problem. Adding clusters for African, South Asian, Latin American premium food founders is open work.

### Gap 4 — Distributor dorks have thin LinkedIn coverage
Module 6 sub-segment 6B (specialty distributors) is structurally thin on LinkedIn — many distributors are older, family-run, low online profile. LinkedIn-targeted dorks may underyield here. Cross-source dorks (Specialty Food Magazine, Fancy Food Show exhibitor lists) may be needed.

### Gap 5 — Academic platform dorks
Module 4's existing dorks are LinkedIn-heavy. Adding Academia.edu and ResearchGate-targeted dorks would improve yield, but those platforms don't accept site: queries in the same way Google does — would need a different harvester step.

### Gap 6 — Recency on non-appointment dorks
LinkedIn dorks don't have a built-in freshness mechanism. A profile from 2018 that hasn't been updated still appears in results. The current system relies on Agent 2 verifying current role. A future improvement: time-bound dorks using LinkedIn's `last updated` or similar signals where possible.

### Gap 7 — Cross-platform identity matching
The same person sometimes has different presence on different platforms. The current pipeline treats each platform independently. A future improvement: a cross-platform identity layer that joins LinkedIn + Twitter + Instagram + personal website findings for the same person.

---

## 11 — What this file is NOT

- Not a substitute for the verification spec. Dorks deliver candidate URLs; verification is where prestige and personal-agency judgment happens. Don't try to build verification logic into dorks.
- Not a substitute for the ICP file. ICP definitions inform what we're looking for; dorks are the mechanism for finding it.
- Not a list of all dorks. The dorks themselves live in the registries. This file explains the design choices.
- Not stable. As the system runs and learns, this file will need to be updated. Treat the principles as load-bearing; treat the specific numbers (yield ranges, PASS rates) as calibration to revisit.

---

## 12 — Operating principle for the improving agent

The default action is **conservative addition**. Add new dorks at the margin. Don't restructure the system.

Restructure only if:
- A specific exigence (1.1 through 1.7) is being violated systematically
- A core architectural decision (two-agent split, hook-density-as-ranking-not-filter, prestige-whitelist-verified-by-third-party-body) has been demonstrated to be wrong
- A new persona requires a new module that doesn't fit existing structure

Otherwise: add new dorks, mark old ones `exhausted` or `dead` as evidence accumulates, update language variants, fill gaps in seniority bands. The system improves through accretion, not through redesign.

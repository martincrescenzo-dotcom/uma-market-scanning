# MODULE 6 — Commercial and Investment — Verification Spec

This module has the loosest prestige boundaries of all six modules. The whitelist plays a smaller role than in Modules 1-3. Verification leans heavily on **ingredient seriousness** rather than institutional prestige.

---

## The two filter gates (exclusion)

### Gate 1 — Institution / business prestige

For **6A founders**, pass if the brand meets at least one of:
- On `module6_prestige_whitelist.csv`
- Documented single-origin or direct-trade sourcing model
- Slow Food Presidium / Ark of Taste partner
- B Corp Certified with food/ingredient focus
- DOP / PGI / PDO designation (the brand itself or its key ingredient)
- Featured in Restaurant Magazine / Eater / Le Monde / FT How To Spend It in last 36 months for ingredient story
- Sold through Module 1 prestige channels (Harrods Food Hall, Lafayette Gourmet, Le Bon Marché, etc.)
- Sold to Module 3 prestige restaurants (Michelin or 50 Best)
- LVMH / Kering / Richemont / similar luxury group portfolio

For **6B distributors**, pass if the distributor:
- Is on the whitelist
- Has a documented customer list including Module 1 retailers or Module 3 restaurants
- Specialises in named premium category (truffle, caviar, single-origin chocolate, specialty cheese, etc.)
- Operates as the sole or main distributor of a recognised premium maison

For **6C investors**, pass if the firm:
- Is on the whitelist
- Has investments in named premium food/ingredient brands (verifiable in Crunchbase or press)
- Has explicit "premium food" / "specialty food" / "luxury consumer" / "food provenance" thesis statement
- Operates corp dev arm at a major luxury or food group

**Disqualifiers at Gate 1:**
- Mass-market CPG without specific ingredient narrative
- Commodity distributor (no specialty or named-producer dimension)
- Generalist VC with no food / consumer / luxury thesis
- Self-described "premium" without third-party verification, channel evidence, or ingredient story

### Gate 2 — Personal agency

Pass:
- **6A**: Founder, Co-Founder, CEO, Owner — primary creator/decision-maker
- **6A** -1: Chief Brand Officer, Head of Sourcing, Head of Ingredients, VP Product at qualifying brand
- **6A** +1: Chairman / Board Director / Founder Partner at qualifying brand
- **6B**: Founder, CEO, Owner, Managing Director, Director of Buying, Specialty Foods Director
- **6B** specialist: Truffle Buyer, Caviar Buyer, Cheese Buyer at qualifying distributor
- **6C**: General Partner, Managing Partner, Partner, Investment Director, Principal
- **6C** -1: Senior Associate, Associate, Investment Manager at qualifying VC (often very reachable)
- **6C** corp dev: VP / Director Corporate Development at major group with food focus

**Disqualifiers at Gate 2:**
- Junior marketing, brand assistant, PR at a brand (without senior decision-making)
- Sales reps without sourcing/category remit
- Account managers at distributors without buying/category remit
- Investment Analyst at a generalist fund (no food specialism)
- Operations / supply chain / logistics roles without ingredient decision authority

---

## Module-specific MECE exclusions (route to other modules)

- **Module 1** — Buyers and category managers at retailers (Harrods, Erewhon, etc.) — they are buyers not founders/distributors
- **Module 2** — Employees inside F&F houses
- **Module 3** — Chef-founders whose primary identity is the restaurant
- **Module 4** — Founders who pivoted to food research/academia
- **Module 5** — Founders who pivoted to food writing/media

Edge cases:
- A chef who founded a CPG line and now spends >50% of time on the product → **Module 6** (6A founder)
- A chef who founded a CPG line but still primarily runs the restaurant → **Module 3**
- An independent F&F naturals broker → **Module 2** (sub-segment 2E)
- A truffle/caviar/saffron specialist broker → **Module 6** (sub-segment 6B)

---

## Gate 3 — Hook density (ranking)

- **HOOK_STRONG** — multiple specific named things (specific ingredient, specific producer, specific restaurant customer, specific investor, specific publication, specific origin)
- **HOOK_MODERATE** — one specific named thing
- **HOOK_WEAK** — generic founder/investor profile without specific references
- **HOOK_NONE** — LinkedIn stripped or no public footprint

**Hook examples for this module:**
- "Founded Norohy as Moët Hennessy's direct-trade Madagascar vanilla brand — built relationship with [named cooperative]"
- "Led S2G's investment in [named ingredient brand], wrote on Medium about [specific ingredient supply chain]"
- "Sources directly from [named region] — featured in Eater on [specific topic]"
- "Spoke at Fancy Food Show 2024 about [specific ingredient]"
- "Investor in [named Tier 1 brand] cited in [named publication]"

**Specifically does NOT count:**
- "Founded a premium chocolate brand"
- "Invests in food companies"
- "Specialty distributor"
- "Background in luxury consumer"

---

## Verification output columns

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE |
| `route_to_module` | 1/2/3/4/5 if WRONG_MODULE |
| `notes` | One sentence reasoning |

---

## Priority ranking for outreach

| Tier | Rows | Approach |
|---|---|---|
| Tier A | HOOK_STRONG | Personalised email citing specific ingredient, deal, or partnership |
| Tier B | HOOK_MODERATE | Personalised email with the one hook found |
| Tier C | HOOK_WEAK | LinkedIn DM, no claim of personal knowledge |
| Tier D | HOOK_NONE | Connect on LinkedIn, no immediate outreach |

Investors (6C) generally have richer public footprints than founders (6A small brands). Distributors (6B) often have the thinnest LinkedIn presence — for 6B Tier C/D may dominate and that's expected.

---

## When the harvest is mostly failing

- >70% FAIL_GATE1: dorks catching wannabe-premium brands. Tighten to whitelist + explicit channel evidence (e.g. require "Harrods" OR "Erewhon" OR "Michelin" in the search context, or DOP/PGI/Slow Food/B Corp evidence).
- >70% FAIL_GATE2: dorks catching junior brand/PR roles. Tighten title clusters to founder/CEO/partner level only.
- >70% HOOK_NONE: distributors and small founders often have thin LinkedIn. Switch to Crunchbase, brand website "Our Story" pages, Slow Food partner pages, Fancy Food Show speaker lists.

---

## Special note on Module 6 economics

Module 6's pool is broader and noisier than Modules 1-3. Expect higher FAIL rates at Gate 1 (more wannabe-premium SMEs in the world). Acceptable PASS rate is 25-35% (vs 40-50% in other modules). This is a property of the segment, not a failure of the dorks.

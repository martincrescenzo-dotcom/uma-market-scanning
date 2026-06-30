# MODULE 1 — Institutional Luxury — ICP Definitions

This file is used by the relevance-scoring step of the pipeline. After Clay/Proxycurl enriches a LinkedIn URL with profile data, this file is passed to Claude with the profile to score H/M/L on relevance.

---

## SUB-SEGMENTS

**1A — Luxury maison F&B operations directors.** Non-chef executives running F&B inside luxury maisons with food verticals. Includes adjacent +2 (GM, Managing Director, CEO of food maison) and -1 (Assistant F&B Director, F&B Manager at relevant institution).

**1B — Palace hotel F&B directors.** Non-chef Directors of F&B at palace-tier hotels.

**1C — Prestige food retail category buyers.** Category managers and buyers at prestige food halls and specialty retailers.

**1D — Luxury food maison sourcing & procurement heads.** In-house sourcing and procurement leaders at established luxury food maisons.

**1E — Private clienteling advisors with food dimension.** Senior client advisors at luxury maisons with food/hospitality remit.

---

## MECE EXCLUSIONS (route to other modules)

- Anyone whose primary identity is cooking, kitchen leadership, or culinary creation → **Module 3**
- Independent founders, distributors, brokers, investors → **Module 6**
- Employees inside F&F houses (sourcers, perfumers, flavorists) → **Module 2**
- Academics whose primary identity is research → **Module 4**
- Writers and journalists whose primary identity is writing → **Module 5**

---

## RELEVANCE SCORING CRITERIA

Score each enriched profile as **H / M / L / OUT**.

**H (high):** clearly matches one sub-segment, current role title aligns, institution is in scope, public footprint shows ingredient/sourcing/taste dimension, contact resolvable.

**M (medium):** matches a sub-segment but with caveats — borderline institution, role title adjacent to target, public footprint thin but exists.

**L (low):** matches a sub-segment loosely — institution is in scope but role is junior, or role is senior but institution is mid-market, or no public ingredient/sourcing dimension found.

**OUT:** belongs in another module, or fails MECE exclusion, or institution is mass-market, or role is purely operational with no taste dimension.

---

## RECOGNITION SIGNALS (positive)

- Public quote about supplier choice, ingredient category direction, or taste philosophy
- Documented producer relationship or sourcing mission
- Named producer/region/terroir referenced in their public footprint
- Awards jury membership, conference panel participation, trade press appearance
- LinkedIn activity references suppliers, producers, ingredients (not just openings and events)
- Career trajectory across multiple palace/maison-tier institutions

---

## DISQUALIFICATION SIGNALS (negative)

- Public profile dominated by RevPAR, F&B contribution metrics, cost ratios
- Background in volume hospitality (cruise lines, casinos, business hotel chains)
- Role title contains F&B/Hospitality but actual work is events, PR, brand activations
- Mass-market or mid-market institution
- Recently transferred from unrelated industry, no track record yet
- All public coverage about openings, never about what is served or how it is sourced

---

## HOOK QUALITY BAR

A profile only goes to outreach if a hook exists that references **a specific named thing** — a producer, a region, a partnership, a publication, an event, a sourcing initiative.

Generic descriptors fail the bar:
- "Has been in F&B for 15 years" → FAIL
- "Director of F&B at the Ritz" → FAIL
- "Talks about luxury hospitality" → FAIL

Specific references pass the bar:
- "Discussed the partnership with Bordier butter in last month's Hospitality Insights interview" → PASS
- "Sourced the new tea program from Postcard Teas London for the Connaught afternoon service" → PASS
- "Spoke at SIRHA 2025 about the single-origin chocolate program at La Maison du Chocolat" → PASS

---

## OUTPUT EXPECTED

For each enriched profile, Claude returns a row with:
- sub_segment (1A / 1B / 1C / 1D / 1E)
- relevance_score (H / M / L / OUT)
- relevance_reasoning (one sentence)
- hook (2-3 sentences or "NO HOOK FOUND")
- hook_specificity_score (PASS / FAIL)
- opening_line (one sentence or empty if no hook)
- contact_quality (email_verified / linkedin_only / no_contact)

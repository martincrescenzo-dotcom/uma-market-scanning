# MODULE 2 — F&F Industry — Verification Spec
## Pre-Clay harvest filter + ranking

---

## The two filter gates (exclusion)

### Gate 1 — Institution prestige

The person's current employer must be **on `module2_prestige_whitelist.csv`** OR meet at least one of these criteria:

- IFRA (International Fragrance Association) member
- IOFI (International Organization of the Flavor Industry) member
- IFEAT (International Federation of Essential Oils and Aroma Trades) member
- Société Française des Parfumeurs member maison
- Comité Colbert member with internal perfumery (Hermès Parfums, Guerlain, Cartier Parfums, etc.)
- Grasse-based heritage essential oil house founded >50 years ago
- Specialty truffle / saffron / vanilla / olive oil house with PDO/PGI/Slow Food Presidium status
- Subsidiary/portfolio company of any Big 6 F&F house (Givaudan, Firmenich/DSM-Firmenich, IFF, Symrise, Mane, Robertet, Takasago)

**Disqualifiers at Gate 1:**
- Generic flavor or fragrance company without IFRA/IOFI/IFEAT membership
- Pure aroma chemical synthesis house (no naturals dimension at all)
- Mass-market cosmetics company without serious R&D depth
- Recently founded (<10 years) fragrance brand with no prestige credentials
- Self-described "natural" without third-party verification (organic certification, Slow Food, PDO/PGI, IFEAT, etc.)

### Gate 2 — Personal agency

Pass:
- Target seniority: Master Perfumer, Master Flavorist, Head of Naturals Sourcing, Head of Raw Materials, Creative Director Perfumery
- +1: VP/Global Head/Chief Perfumer at qualifying institution
- +2: General Manager/CEO of qualifying maison
- -1: Senior Perfumer, Senior Flavorist, Senior Sourcing Manager at Tier 1 institution
- 2D mid-senior: Senior Application Perfumer, Lead Flavor Applications at qualifying institution
- 2E independent: Founder/Owner/CEO of qualifying broker/specialty house

**Disqualifiers at Gate 2:**
- Pure regulatory affairs roles (no creative or sourcing remit)
- Sales rep at F&F house with no sourcing or formulation function
- Marketing/communications dressed up with "Perfumery" or "Naturals"
- Operations roles (logistics, supply chain ops, QA) without creative or sourcing dimension
- Recently joined (<6 months) without prior-tier track record
- Pure aroma chemicals creators with no naturals work (Gate 1 catches most, this is the secondary filter)

---

## Module-specific MECE exclusions (route to other modules)

- **Module 1** — Sommeliers, F&B operations at hotels/maisons
- **Module 3** — Chefs (even if they do flavor consulting)
- **Module 6** — Founders of premium F&B brands (CPG, beverages, ingredients sold to consumers — distinct from F&F industrial supply)

Edge cases:
- A perfumer who founded their own niche maison and is the in-house perfumer → **stay in Module 2** (2B sub-segment)
- A chef who consults on flavor development for an F&F house → **Module 3** (chef primary identity)
- A pure ingredient supplier to CPG (e.g. a hot sauce ingredient distributor) → **Module 6** (commercial actor)

---

## Gate 3 — Hook density (ranking, not filter)

Mark each PASS profile:

- **HOOK_STRONG** — multiple specific named things (specific ingredient, origin trip, conference talk, trade publication appearance, fragrance/flavor authored)
- **HOOK_MODERATE** — one specific named thing findable
- **HOOK_WEAK** — generic role footprint, no specific references
- **HOOK_NONE** — LinkedIn stripped or no public footprint beyond title

**What counts as a hook in F&F context:**
- Named ingredient/material referenced in a Perfumer & Flavorist interview, Now Smell This profile, Bois de Jasmin review, Fragrantica article, ScentHive feature
- Documented sourcing mission (e.g. visited a specific cooperative, named country/region)
- Speaker at Esxence, World Perfumery Congress, IFRA conference, IFEAT congress, Bean-to-Bar Symposium
- Authored a specific fragrance (named perfume + named house)
- Authored a specific flavor application (CPG product launch, beverage flavor, etc.)
- Membership in Société Française des Parfumeurs Académie des Parfumeurs (rare but signals top-tier)
- Award winner: FiFi Award, Olfactorama, Art and Olfaction Awards
- Recent (<24 months) press appointment announcement at a Big 6 or named heritage house

**Specifically does NOT count as a hook:**
- "Has worked at [house] for 15 years"
- "Specialises in naturals"
- Generic descriptions without named ingredients, fragrances, or missions

---

## Verification output columns

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE |
| `route_to_module` | 1/3/4/5/6 if WRONG_MODULE |
| `notes` | One sentence reasoning |

---

## Priority ranking for outreach

| Tier | Rows | Approach |
|---|---|---|
| Tier A | HOOK_STRONG | Personalised email citing specific fragrance, flavor, or sourcing mission |
| Tier B | HOOK_MODERATE | Personalised email with the one hook found |
| Tier C | HOOK_WEAK | LinkedIn DM, no claim of personal knowledge |
| Tier D | HOOK_NONE | Connect on LinkedIn, no immediate outreach |

---

## When the harvest is mostly failing

If >70% FAIL_GATE1, tighten dorks to whitelist institutions only.
If >70% FAIL_GATE2, the dorks are catching sales reps or regulatory roles — add negative filters or tighten title clusters.
If >70% HOOK_NONE, F&F professionals often have thin LinkedIn footprints — accept Tier C/D track as normal. Search alternative sources: Société Française des Parfumeurs profiles, Perfumer & Flavorist articles, Académie du Parfum membership lists.

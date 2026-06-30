# MODULE 3 — Chef and Kitchen World — Verification Spec

---

## The two filter gates (exclusion)

### Gate 1 — Institution prestige

Pass if the person's current restaurant or institution meets at least one of:

- 1, 2, or 3 Michelin Stars (current edition)
- World's 50 Best Restaurants list (current OR previous 5 years)
- World's 50 Best Restaurants Academy member restaurant
- La Liste top 1000 (top 500 preferred)
- Asia 50 Best Restaurants list
- Latin America 50 Best Restaurants list
- North America 50 Best Restaurants list
- Relais & Châteaux Grand Chefs member property
- Palace hotel restaurant at Atout France Palace-classified hotel
- Forbes Travel Guide 5-Star hotel restaurant
- Master Chef France (Maître Cuisinier de France) chef-owner
- Bocuse d'Or laureate or finalist chef-owner
- Slow Food Cooks' Alliance member restaurant
- Identified luxury maison with culinary direction (per Module 1 prestige whitelist)
- For consultancy roles: established chef-led consulting firm with verifiable client list of qualifying restaurants/hotels

**Disqualifiers at Gate 1:**
- Restaurant not on any of the above lists
- Hotel restaurant where the hotel is not on Forbes 5-Star or palace lists
- Casual concept, bistro, or chain (even at top tier — they don't qualify here)
- Mass-market restaurant chain
- Catering company
- Self-described "fine dining" without third-party verification
- Cooking school / culinary academy without chef-owner identity at qualifying restaurant

### Gate 2 — Personal agency

Pass:
- **3A** target: Chef-Owner, Head Chef, Executive Chef at qualifying restaurant
- **3A** -1: Sous Chef or Chef de Cuisine at 3-Michelin-star restaurant (very reachable)
- **3A** +1: Group Executive Chef, Culinary Director at multi-property chef brand
- **3B** target: Executive Chef at palace hotel, Director of Culinary at luxury maison
- **3B** -1: Senior Sous Chef at palace hotel
- **3B** +1: Group Culinary Director at hotel group
- **3C** target: Senior Culinary Consultant at established consulting firm OR independent chef-consultant with documented client base
- **3D** target: Director of Sourcing or Head Buyer at qualifying restaurant; Forager at Noma-tier restaurant

**Disqualifiers at Gate 2:**
- Line cook, commis chef, junior position with no public footprint
- Pastry chef at standalone bakery (route to Module 6 if founder, otherwise out)
- Restaurant manager (non-chef, F&B operations side — could route to Module 1 if at maison)
- Recently hired (<6 months) with no public footprint at qualifying tier
- Self-described chef without verifiable restaurant
- Personal chef / private chef without public restaurant tenure

---

## Module-specific MECE exclusions (route to other modules)

- **Module 1** — Non-chef F&B Directors at maisons or hotels
- **Module 2** — F&F house employees including naturals-focused chefs who joined an F&F house
- **Module 4** — Chefs who transitioned primarily into food anthropology research
- **Module 5** — Chefs who transitioned primarily into food writing
- **Module 6** — Chef-restaurateurs whose primary current identity is the packaged-product brand (CPG line)

Edge cases:
- A chef who consults for an F&F house but still runs their restaurant → **Module 3** (primary identity)
- A chef who owns a restaurant AND has a product line, but primarily known for the restaurant → **Module 3**
- A chef whose primary current activity is writing a cookbook and TV appearances → **Module 5**

---

## Gate 3 — Hook density (ranking)

- **HOOK_STRONG** — multiple specific named things (specific dish, specific ingredient, specific producer named, specific publication appearance, specific event)
- **HOOK_MODERATE** — one specific named thing
- **HOOK_WEAK** — generic chef profile without specific references
- **HOOK_NONE** — LinkedIn stripped or no public footprint

**Hook examples for chefs:**
- "Created the signature dish around vinaigrette of [producer name] olive oil"
- "Featured in Le Monde / Eater / FT How To Spend It about cooking with [specific ingredient]"
- "Spoke at MAD Symposium / Cook It Raw / Identità Golose / Madrid Fusión on [specific topic]"
- "Won Bocuse d'Or 2023" / "Named Best Female Chef World's 50 Best 2024"
- "Documentary subject — Chef's Table episode 2024"
- "Partnered with [named producer] for [specific dish or menu]"
- "Restored / sources from [specific named farm]"

**Specifically does NOT count:**
- "Michelin-starred chef"
- "Known for ingredient-driven cooking"
- "Trained at El Bulli" (without specific follow-up)
- Generic biography without specific creative output

---

## Verification output columns

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE |
| `route_to_module` | 1/2/4/5/6 if WRONG_MODULE |
| `notes` | One sentence reasoning |

---

## Priority ranking for outreach

| Tier | Rows | Approach |
|---|---|---|
| Tier A | HOOK_STRONG | Personalised email citing specific dish, producer, event, or publication |
| Tier B | HOOK_MODERATE | Personalised email with the one hook found |
| Tier C | HOOK_WEAK | LinkedIn DM or restaurant general inbox if LinkedIn weak |
| Tier D | HOOK_NONE | Restaurant address letter or LinkedIn follow if profile exists |

Chefs often have weak LinkedIn presence but strong Instagram. For Tier C/D, Instagram DM may be more effective than LinkedIn for outreach.

---

## When the harvest is mostly failing

- >70% FAIL_GATE1: dorks catching non-Michelin/non-50-Best restaurants. Tighten institution clusters to whitelist only.
- >70% FAIL_GATE2: dorks catching line cooks or sous chefs at wrong tier. Add `-"Stage"` and `-"Commis"` negative filters.
- >70% HOOK_NONE: chefs often have minimal LinkedIn activity but rich Instagram/press footprints. Switch hook search to include Instagram + press searches per profile.

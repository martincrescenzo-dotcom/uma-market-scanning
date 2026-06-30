# MODULE 4 — Academic and Intellectual — Verification Spec

This module has a smaller pool than the others (~100-200 globally-relevant scholars). The verification bar is academic credibility — not commercial prestige.

---

## Structural note

Module 4 differs from Modules 1-3 in two ways:

1. **Scale.** Realistic relevant pool is ~100-200 people globally. Daily volume targets here are 3-5 verified profiles, not 10. Forcing 10/day risks adding noise.

2. **Platforms.** Academics live on Academia.edu, ResearchGate, Google Scholar, and university faculty pages more than on LinkedIn. Some have stripped or minimal LinkedIn profiles despite being world-class scholars. For Module 4, HOOK_NONE is more common than in other modules and is not a disqualifier.

---

## The two filter gates (exclusion)

### Gate 1 — Institutional prestige and academic credibility

Pass if the person meets at least one of:

- Tenured or tenure-track faculty at institution on `module4_prestige_whitelist.csv`
- Editorial board member of journal on the whitelist (Food Culture and Society, Gastronomica, Anthropology of Food, Petits Propos Culinaires, Food Foodways, Journal of Ethnobiology, Journal of Ethnopharmacology, Heritage Science)
- Sophie Coe Prize / André Simon Award / Glenfiddich Food Writing Award winner (academic category)
- Active member of academic society: ASFS, AFHVS, ICREFH, Société Française de l'Alimentation
- Oxford Symposium on Food and Cookery regular speaker or organising committee
- Senior position at Slow Food Foundation, UNISG Pollenzo, or equivalent food academic institution
- Published peer-reviewed work on food anthropology / culinary anthropology / ethnobotany / food history with ingredient or provenance angle
- Independent scholar with published book on relevant topic at academic press (Reaktion, UC Press, Berghahn, Routledge, OUP, CUP, Polity, Brill)

**Disqualifiers at Gate 1:**
- Pure nutrition science researcher with no cultural dimension
- Food safety / regulatory affairs researcher
- Pure agricultural economics or food policy researcher with no cultural angle
- PhD student or candidate without independent publication track record (postdocs OK)
- Faculty at institution with no documented food research depth
- Self-styled "food scholar" without academic affiliation or published work

### Gate 2 — Personal academic agency

Pass:
- **4A** target: Full Professor, Associate Professor, Senior Lecturer, Reader, Senior Researcher, Research Director at qualifying institution
- **4A** -1: Assistant Professor, Postdoctoral Researcher, Lecturer at top-tier institution (reachable + still actively publishing)
- **4A** +1: Dean, Director of Centre, Director of Institute at qualifying institution
- **4B** target: Independent Researcher, Senior Fellow, Curator, Editor of qualifying academic journal

**Disqualifiers at Gate 2:**
- PhD candidate without independent publications (too junior for outreach)
- Visiting student researcher
- Administrative roles at academic institutions without research portfolio
- Adjunct without research output

---

## Module-specific MECE exclusions (route to other modules)

- Academics who became primarily food writers (Bee Wilson e.g.) → **Module 5** verify primary current identity
- Academics who founded food brands → **Module 6** if brand is dominant activity
- Chef-academics whose primary current work is the restaurant → **Module 3**

---

## Gate 3 — Hook density (ranking)

For academics, hook signals look different than for other modules. Adjust accordingly:

- **HOOK_STRONG** — published peer-reviewed work + recent book + general-audience writing or conference talk on a specific ingredient/region/culture
- **HOOK_MODERATE** — published peer-reviewed work on a specific topic + at least one public-facing element
- **HOOK_WEAK** — published peer-reviewed work but no specific topic that connects to ingredients/provenance
- **HOOK_NONE** — published work in adjacent field but no clear food/ingredient focus visible

**Hook examples for academics:**
- "Published 'Cumin, Camels, and Caravans' (Gary Paul Nabhan, UC Press) on Silk Road spice culture"
- "Author of 'Spice: The History of a Temptation' (Jack Turner) — Oxford symposium speaker"
- "Recent paper in Anthropology of Food on the politics of Iranian saffron production"
- "Sophie Coe Prize 2023 for paper on indigenous Mesoamerican cacao cultivation"
- "Slow Food Foundation Ark of Taste contributor for [specific endangered ingredient]"

**Does NOT count:**
- "Professor of Food Studies"
- "Published in academic journals"
- "Researches food culture"

---

## Verification output columns

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE |
| `route_to_module` | 1/2/3/5/6 if WRONG_MODULE |
| `notes` | One sentence reasoning |

---

## Priority ranking for outreach

| Tier | Rows | Approach |
|---|---|---|
| Tier A | HOOK_STRONG | Personalised email citing specific paper/book/topic |
| Tier B | HOOK_MODERATE | Personalised email with the one piece of work found |
| Tier C | HOOK_WEAK | University email via faculty page, mention general research area |
| Tier D | HOOK_NONE | University email via faculty page, request general academic conversation |

Academics generally respond to substantive engagement with their actual research more than any other module. Hook quality determines reply rates. Better to have 20 HOOK_STRONG academics than 100 HOOK_NONE.

---

## When the harvest is mostly failing

- >70% FAIL_GATE1: dorks catching unaffiliated researchers. Tighten to whitelist institutions + journal editorial boards.
- >70% FAIL_GATE2: dorks catching PhD students. Add `-"PhD student"` `-"Doctoral candidate"` negative filters.
- >70% HOOK_NONE: academics often have stripped LinkedIn. Search hook via Google Scholar, university faculty page, recent journal publications by name.

---

## Expected output volume

3-5 verified profiles per Module 4 batch is normal. 10/day is aspirational and likely not sustainable. Quality over quantity is the explicit standard here.

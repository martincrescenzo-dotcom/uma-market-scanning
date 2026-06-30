# MODULE 5 — Media and Writing — Verification Spec

---

## The two filter gates (exclusion)

### Gate 1 — Institution / output prestige

Pass if the writer's current publication, output, or platform meets at least one of:

- On `module5_prestige_whitelist.csv`
- Staff at major newspaper of record food section (NYT, WSJ, FT, Guardian, Observer, Le Monde, Libération, Le Figaro, Corriere della Sera, El País)
- Staff at premium food magazine (Saveur, Bon Appétit, Cherry Bombe, Eater editorial, Food and Wine, Identità Golose, Le Fooding, Omnivore, Dancyu)
- Staff at premium lifestyle/travel publication with serious food section (Monocle, FT How To Spend It, Robb Report, Departures, Air Mail, Conde Nast Traveller)
- Independent food journalist with documented bylines (3+ pieces in last 24 months) in any of the above publications
- Cookbook author published by premier food publisher (Phaidon, Penguin Random House, Ten Speed Press, Quadrille, Hardie Grant, Marabout)
- Substack with documented paid subscribers in food/ingredient niche (Vittles is the gold standard)
- Food podcast host on platform with measurable audience (top 200 podcasts on Apple Food category, or named in NYT/Guardian podcast lists)
- Wine writer with Master of Wine credential or Decanter/Wine Spectator/Vinous staff position
- Food writing award winner: IACP Award, James Beard Award, André Simon Award, Guild of Food Writers Award

**Disqualifiers at Gate 1:**
- Personal food blog without measurable readership or publication track record
- Self-published cookbook without distribution through serious channels
- Restaurant review blog without serious editorial standards
- "Foodie" influencer with social media following but no editorial track record
- Recipe-only writer with no editorial, analytical, or provenance dimension
- TV food personality without serious writing or journalism credentials

### Gate 2 — Personal agency and editorial track record

Pass:
- **5A** target: Editor-in-Chief, Editorial Director, Food Editor, Food Director, Senior Food Editor at qualifying publication
- **5A** -1: Senior Writer, Staff Writer, Contributing Editor at qualifying publication
- **5A** +1: Group Editorial Director or Publisher of qualifying food publication
- **5B** target: Established freelance journalist with 3+ bylines in last 24 months in qualifying publications, OR cookbook author published by premier publisher, OR established food columnist
- **5C** target: Founder or Editor of Substack publication with documented subscriber count, OR Podcast Host of recognized food podcast

**Disqualifiers at Gate 2:**
- Editorial Assistant, Junior Editor, Intern (unless explicitly at top-tier publication for outreach to learn)
- Marketing / branded content editor (sponsored content rather than editorial)
- Social media manager at a publication (not editorial role)
- Self-described "food writer" without verifiable bylines or publications
- TV chef or celebrity chef without serious writing credentials
- One-time contributor without consistent track record

---

## Module-specific MECE exclusions (route to other modules)

- **Module 1** — Buyers and operators at retailers/maisons/hotels (even if they sometimes write press)
- **Module 2** — F&F industry employees (even if they publish in perfumery/flavor trade press)
- **Module 3** — Chefs (even if they've written a cookbook — primary identity is the restaurant)
- **Module 4** — Academic food researchers (even if they write for general press occasionally — primary identity is research)
- **Module 6** — Founders/investors (even if they have a Substack — primary identity is the brand/firm)

Edge cases:
- A chef who became primarily a food writer (Anthony Bourdain after Kitchen Confidential) → **Module 5**
- An academic who became primarily a food writer (Bee Wilson) → **Module 5** (verify primary current identity)
- A food writer who founded a publication (Jonathan Nunn / Vittles) → **Module 5** (5C sub-segment)
- A food writer who also owns a small CPG brand → **Module 5** if writing dominant, **Module 6** if brand dominant

---

## Gate 3 — Hook density (ranking)

- **HOOK_STRONG** — multiple specific named pieces, ingredients, regions, producers covered in their writing
- **HOOK_MODERATE** — one specific named piece with ingredient/provenance focus
- **HOOK_WEAK** — generic food writing profile without specific ingredient angles
- **HOOK_NONE** — LinkedIn stripped or no visible track record

**Hook examples for food writers:**
- "Authored 3,000-word piece in Vittles on the [specific producer] making [specific ingredient] in [specific region]"
- "Cookbook 'Summer Kitchens' on Ukrainian preserving traditions (Olia Hercules)"
- "James Beard Award winner 2024 for piece on [specific topic]"
- "Hosted [named guest] on The Sporkful podcast episode on [specific topic]"
- "Recent FT How To Spend It piece on the last family producing Calabrian bergamot for fine fragrance"

**Specifically does NOT count:**
- "Food writer for the Guardian"
- "Cookbook author"
- "Substack newsletter on food"

---

## Verification output columns

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE |
| `route_to_module` | 1/2/3/4/6 if WRONG_MODULE |
| `notes` | One sentence reasoning |

---

## Priority ranking for outreach

| Tier | Rows | Approach |
|---|---|---|
| Tier A | HOOK_STRONG | Personalised email citing a specific piece they wrote |
| Tier B | HOOK_MODERATE | Personalised email with the one piece found |
| Tier C | HOOK_WEAK | Email via publication or LinkedIn DM |
| Tier D | HOOK_NONE | Connect on LinkedIn or follow their work first |

Food writers often respond well to outreach that demonstrates having read their work. Hook quality matters more here than in any other module — a writer who sees you've actually read them is more likely to reply than someone with verified contact but no demonstrated engagement.

---

## When the harvest is mostly failing

- >70% FAIL_GATE1: dorks catching personal food bloggers and influencers. Tighten to whitelist publications or require byline evidence.
- >70% FAIL_GATE2: dorks catching marketing/branded content editors. Add `-"branded"` and `-"marketing"` negative filters.
- >70% HOOK_NONE: writers often have low LinkedIn activity but high published output. Switch hook search to Google search for the writer's name + last 24 months bylines.

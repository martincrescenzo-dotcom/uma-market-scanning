# MODULE 1 — Verification Spec
## Pre-Clay harvest filter + ranking

Verification happens **after** the pilot script outputs the harvest CSV and **before** anything is pushed downstream. Verification does two things:

1. **Filter** out wannabe-luxury SMEs and wrong-function people (Gates 1 and 2)
2. **Rank** the remaining profiles by hook density (Gate 3 as ranking tag, not filter)

This file is the criteria the human applies during verification.

---

## The two filter gates (exclusion)

A profile must pass **both** Gate 1 and Gate 2 to remain in the pipeline.

### Gate 1 — Institution prestige

The person's current employer must be **on `module1_prestige_whitelist.csv`** OR meet at least one of these criteria:

- Member of a recognised prestige body: **Comité Colbert · Altagamma · Walpole British Luxury · Leading Hotels of the World · Relais & Châteaux · Forbes Travel Guide 5-Star · Atout France Palace classification**
- Royal Warrant holder (UK)
- Recognised heritage maison founded >50 years ago AND with current top-tier press coverage
- Subsidiary/portfolio brand of LVMH, Kering, Richemont, Hermès, Prada Group, Loro Piana, or Brunello Cucinelli

**Disqualifiers at Gate 1:**
- Self-described "luxury" SME without third-party verification
- Boutique hotel <5 stars and not on a prestige list
- "Premium" branded restaurant chain without heritage or trade recognition
- LinkedIn company page <50 employees AND no member of any prestige body
- Founded <10 years ago AND no significant capital backing visible

### Gate 2 — Personal agency

The person must show **either** decision authority **or** demonstrable access to it.

Pass:
- Target seniority titles (Director / Head of / VP)
- +1 seniority (Group Director / VP / CEO of food division)
- +2 seniority (GM / Managing Director / CEO at qualifying institution)
- -1 seniority (Assistant Director / Deputy Director) **only if** at Tier 1 prestige institution

Disqualifiers at Gate 2:
- Assistant / coordinator / executive assistant titles
- Pure operational roles (Banquet Manager, Conference Sales) without strategic remit
- Marketing, PR, communications, brand activation roles dressed up with "F&B" or "Hospitality"
- Recently-joined (<6 months) without visible track record at prior tier
- Anyone whose role is clearly chef or culinary creation (route to Module 3)

---

## The ranking signal (no exclusion)

### Gate 3 — Hook density

This is a **ranking tag**, not a filter. Profiles with thin or no hooks remain in the pipeline — they become a lower-priority outreach track (LinkedIn DM rather than hook-driven email).

Mark each PASS profile with a hook density score:

- **HOOK_STRONG** — multiple specific named things (producer, event, publication, decision) findable in public footprint
- **HOOK_MODERATE** — one specific named thing findable
- **HOOK_WEAK** — generic role footprint, no specific references found
- **HOOK_NONE** — LinkedIn private/stripped, no public footprint beyond title

What counts as a hook:
- Specific producer/supplier mentioned in a post, article, or interview
- Documented appearance at a named trade event, jury, or panel
- Quoted in a named trade publication (Robb Report, How To Spend It, Monocle, BoF, etc.)
- Recent (<24 months) press appointment announcement
- LinkedIn post in last 12 months referencing a specific ingredient, terroir, partnership, or sourcing decision

---

## Verification output columns

Add these columns to the harvest CSV before downstream push:

| Column | Values |
|---|---|
| `verification_status` | PASS / FAIL_GATE1 / FAIL_GATE2 / WRONG_MODULE |
| `hook_density` | HOOK_STRONG / HOOK_MODERATE / HOOK_WEAK / HOOK_NONE *(only for PASS rows)* |
| `route_to_module` | If WRONG_MODULE, which module — 2/3/4/5/6 |
| `notes` | Free text for borderline cases |

---

## Priority ranking for outreach

After verification, sort PASS rows by hook density:

| Tier | Rows | Outreach approach |
|---|---|---|
| Tier A — Priority | HOOK_STRONG | Personalised email with specific hook reference |
| Tier B — Standard | HOOK_MODERATE | Personalised email with the one hook found |
| Tier C — LinkedIn-first | HOOK_WEAK | LinkedIn DM, no claim of personal knowledge |
| Tier D — Network only | HOOK_NONE | Connect on LinkedIn, no immediate outreach — wait for indirect signal |

This means no profile is wasted. The pipeline produces a tiered priority queue, not a binary pass/reject.

---

## Time budget

Verification time per profile scales with difficulty:
- Obvious PASS or obvious FAIL: a few seconds — visible from the LinkedIn snippet alone
- Borderline cases: take whatever time is needed to decide

The discipline is the **batch time budget**, not per-profile time. Set a total batch verification window (e.g. 2 hours for 200 URLs) and stop when it's up — unverified rows stay in the harvest CSV with blank status for the next session.

---

## When the harvest is mostly failing

If >70% of a harvest is FAIL_GATE1, the dorks are returning wannabe-luxury institutions — tighten dork institution clusters to reference whitelist IDs only.

If >70% is FAIL_GATE2, the dorks are catching wrong seniority — tighten title clusters or add negative filters.

If >70% is HOOK_NONE among PASS rows, the institution and seniority are right but the people have thin public footprints. This is a real phenomenon — most working professionals don't have rich public footprints. Accept the Tier C/D outreach track as part of the operation, not a failure mode.

# Outreach & Insight Pipeline — Leanest 80/20 Recommendation

> **The question behind the question.** You asked whether a CRM-like table would
> be easier, and whether you need *skills, agents, or cron*. Short answers:
> **(1) you already have both halves of the system** — a CSV lead funnel and a
> typed Obsidian graph — and the missing piece is only the *bridge* between them;
> **(2) it's a false choice** — an Obsidian **Bases** table *is* your CRM, sitting
> on top of the notes you already write; **(3) you need all three primitives, but
> in very specific, minimal roles** (skills do the work, subagents are the engine
> inside them, cron does exactly one thing). Detail below.
>
> North star kept throughout: **maximise insight per unit of money / time / pain.**

---

## 1. Where you are vs. what's missing

You have built **two systems that don't yet touch**:

**A — The lead funnel** (`Market scanning/`, Python + master store).
Harvest (Google dorks → SerpAPI) → verify (3 gates, Max plan, $0) → enrich
(FullEnrich email). Source of truth = `master_contacts.csv` (one row/person,
normalized-URL key, state machine, provenance). Deliverable =
`enriched/export_ready_<date>.csv` — PASS contacts **with a deliverable email**,
already tagged with `hook_density` (Tier A/B/C/D).

**B — The knowledge graph** (the vault: `Wiki/`, `Meta/` templates).
`Fact → Insight → Hypothesis` on the research side; `Company → People → Contact
→ Meeting` on the relationship side. Currently **hand-curated** at a handful of
people (a few named contacts…).

**The gap = everything downstream of `export_ready.csv`** — exactly your
`workflow.md` "V3" section, never built:

```
draft email  →  track send  →  track response (by channel + content)  →  mine insight
```

That bridge is the whole job. Nothing upstream needs rebuilding.

---

## 2. The one decision that keeps it lean: don't pour the funnel into the vault

The trap is turning 1,000 enriched leads into 1,000 Obsidian notes. That bloats
the graph and destroys the thing that makes it valuable — it's a *curated insight*
store, not a contact dump.

**Rule: the vault only gets a node at the moments that create insight.**

| Stage | Lives where | Why |
|---|---|---|
| Harvested / verified / enriched lead | **CSV master** (as today) | Bulk, disposable, provenance-tracked. Scales to 10k cheaply. |
| You actually email someone | **`Wiki/Contacts/<name>.md`** (lightweight) | The outreach log + the message + the angle. This is your CRM row. |
| They **reply** | **`Wiki/People/<name>.md`** (full node) + **Meeting** note + mined `Fact`/`Insight` | A reply is the first real signal → it earns a rich, linked node. |

This is already exactly how a contact who replied (→ full People node + interview
Meeting) differs from the 500 leads sitting in CSV. We're just automating the
promotion ladder you already use by hand.

**So "CRM table vs notes" dissolves:** your CRM = an **Obsidian Bases view over
the Contact notes** (the contacted subset, tens–hundreds), *not* over the 1,000
raw leads. Zero new app, zero migration, full [[linkability]] into companies and
insights.

---

## 3. Recommended architecture (end to end)

```
[KEEP — already built. Just wrap as ONE command.]
 plan_batch → run_dorks → verify(Max,$0) → sync → pass_lists → enrich(credit-gated) → export_ready.csv
        ⇒  SKILL "scan-batch"  (your single on-demand command)

[BUILD — the bridge]
 export_ready_<date>.csv   (each row carries hook_density → Tier A/B/C/D)
        │
        │   you supply the ANGLE (per segment or per person)   ← your only creative input
        ▼
  SKILL "draft-outreach"
        ├─ Tier A / B → personalised EMAIL in your voice → Gmail DRAFT (you review + send)
        │                                                → Wiki/Contacts/<name>.md  (Result: 0, angle, content)
        └─ Tier C / D → LinkedIn DM text (no email path)  → Contact note flagged channel: linkedin
        │
        ▼   you hit send
  Contact note → marked sent
        │
        ▼
  CRON  "reply-watch"  (daily scheduled task)
        searches Gmail for replies to outreach
        → flips Contact Result 0 → 1
        → CASCADE: full People node + Meeting note + extracted Fact/Insight (queued for your review)
        → logs reply + which angle/tier/module        → feeds analytics
        │
        ▼
  VIEW  Obsidian Bases
        • Contacts table = your CRM (status, channel, date, angle)
        • reply-rate by ANGLE × TIER × MODULE  = "response vs channel and content"
```

Your manual surface shrinks to three things you already do: **write the angle,
hit send, rank hooks (Gate 3).** Everything else is one command + one daily job.

---

## 4. Skills vs agents vs cron — your explicit question, answered

You already use this stack (you have `market-scan-verifier` and
`market-scan-dork-curator` subagents + a `CLAUDE.md` operating contract), so this
is consistent with how you work, not new machinery.

| Primitive | Role here | Concretely |
|---|---|---|
| **Skill** *(primary)* | The reusable "one command." Encodes an SOP against your templates. | `scan-batch` (wrap the existing funnel) · `draft-outreach` (CSV → drafts + Contact notes) · `mine-reply` (reply → People/Meeting/Insight) |
| **Subagent** *(engine)* | Fan-out *inside* a skill when a batch is big (your 0→500 weeks). You never manage them. | a drafter subagent per N contacts; a reply-miner per thread. Same pattern as your verifier. |
| **Cron** *(exactly one)* | The **only** genuinely time-recurring step: watch for replies + cascade. | one daily scheduled task. **Scanning stays on-demand** — your volume is bursty, so scheduling the *harvest* would just manufacture duplicates (your own CLAUDE.md §2). |

So: **skills for the work, subagents to scale them, cron for reply-watching
only.** Note: I can build a skill and hand it to you as a one-click installable
file, but I can't silently install it into your settings from here.

---

## 5. Email drafting — your focus area

- **Input:** an `export_ready.csv` row (name, company, email, `hook_density`) + the
  **angle** you supply.
- **Voice:** templated on your two real sends (two early contacts) — short, warm,
  French by default, a specific reason-for-reaching-out, a 20-minute call ask,
  signed *Martin*. De-biased to each contact's real geo/language (your
  non-negotiable).
- **Tiering drives personalisation depth** (straight from your verification spec):
  - **Tier A (HOOK_STRONG)** → email referencing the specific hook found.
  - **Tier B (HOOK_MODERATE)** → email with the one hook.
  - **Tier C (HOOK_WEAK)** → LinkedIn DM text, no claim of personal knowledge.
  - **Tier D (HOOK_NONE)** → connect-only, no immediate outreach.
- **Output per contact:** a **Gmail draft** (I draft, never send) **+** a Contact
  note with `content`, `angle`, `way`, `contact`, `Result: 0`, `contact_date`.
- **Insight-first sizing:** don't cold-email all 1,000. Personalised Tier A/B is
  where replies (= insight) come from; let volume track hooks, not the raw list.

---

## 6. Tracking & analytics — "response vs channel and content"

Reply detection runs in the daily cron via Gmail thread search, matched to the
Contact note by recipient address (`contact`) — optionally hardened with a stored
`thread_id`. On a reply: `Result → 1`, timestamp, then the cascade fires.

The analytic you want is **reply-rate by message angle** (and by tier, module,
channel). That needs exactly one new field on the Contact note — `angle` — and
then it's a saved Bases view. No spreadsheet, no external tool.

**Honest scope boundary:** email is fully automatable (draft + reply-detect).
**LinkedIn DMs can be drafted but not sent or auto-detected** — those stay manual
to log. Email is where the automation pays off.

---

## 7. Schema change (small, backward-compatible)

Your `Meta/Contact Property Template.md` today: `id, person, way, contact,
content, Result, contact_date`. Proposed additions (all optional, nothing
breaks):

```yaml
angle:        # message angle/variant — the analytics key
tier:         # HOOK_STRONG / MODERATE / WEAK / NONE (from the funnel)
module:       # 1–6, provenance carried from the funnel
status:       # drafted / sent / replied / bounced / no_reply  (human-readable Result)
sent_date:
reply_date:
thread_id:    # optional, robust reply matching
```

`Result` keeps its current meaning (0 = sent/no reply, 1 = replied) for backward
compatibility; `status` is just the legible version.

---

## 8. Build order (phased — stop wherever the value plateaus)

| Phase | Deliverable | Effort | New $ cost |
|---|---|---|---|
| **0** | This doc + confirm decisions (§10) | — | 0 |
| **1** | Extend Contact template + **Bases CRM view** (incl. reply-rate-by-angle) | ~30 min | 0 |
| **2** | **`draft-outreach`** skill: `export_ready.csv` + angle → Gmail drafts + Contact notes. Prove on ~5 real Tier-A contacts | ~half day | 0 (Gmail drafts free) |
| **3** | **`reply-watch`** daily cron + **`mine-reply`** cascade (People + Meeting + Insight) | ~half day | 0 |
| **4** | Wrap the existing funnel as **`scan-batch`** one-command | ~2–3 h | 0 (Max plan) |

Phases 1–3 are the 80/20 (they close the actual gap). Phase 4 is convenience.
The only money anywhere in the system stays where it already is — FullEnrich
credits, already behind your credit gate.

---

## 9. Why this is the lean choice (money / time / pain)

- **Money:** no new SaaS (no Clay, Airtable, Notion). Gmail drafts free, verify on
  Max free, Bases free. Only existing FullEnrich credits cost — unchanged.
- **Time:** your manual surface = write angle, send, rank hooks. The rest is one
  command + one daily job.
- **Pain:** everything stays in tools you already run (Obsidian + Gmail + your
  Python). No migration, no second source of truth, no context-switching.

---

## 10. Open decisions to confirm before building

1. **Default outreach language** — French unless the contact's geo/language says
   otherwise? (Matches your sample sends + de-bias rule.)
2. **Email volume policy** — Tier A/B only, or also batch-email Tier C? (Recommend
   A/B email, C/D LinkedIn.)
3. **Contact-note granularity** — a note per *send* (matches your model, but means
   hundreds of notes if you email at scale), or note-on-reply-only with un-replied
   sends staying as CSV rows? (Recommend note-per-send; Bases handles the volume.)
4. **Cascade autonomy** — on a reply, should I auto-create the People/Meeting/
   Insight nodes for your review, or only draft them and wait? (Recommend
   auto-create as *drafts/low-confidence*, you confirm.)
5. **Follow-ups** — want the cron to also draft a follow-up when there's no reply
   after N days?

Answer these (even just "your recommendations are fine") and I'll start at Phase 1.
```
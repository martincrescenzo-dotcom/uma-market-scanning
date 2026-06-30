---
name: outreach-log
description: >-
  Log UMA outreach from Gmail into Obsidian Contact notes, on demand. Trigger
  when Martin says "log my outreach", "record who I contacted", "update my
  contacts", "refresh contact replies", or right after he sends a batch of
  outreach emails. Reads Gmail Sent, matches recipients to the Market scanning
  enriched roster, creates one Contact note per send (Result 0), and flips
  Result to 1 + sets reply_date when a contact has replied. Idempotent and
  append-only — safe to run repeatedly.
---

# Outreach Log

Turn **what is actually in Gmail Sent** into one Obsidian **Contact note per
send**, and keep reply status current. Run it whenever Martin asks — this is
**on-demand, not scheduled**.

Scope discipline: this skill only **records** outreach. It does **not** draft
emails and does **not** create People / Meeting / Insight notes — a People node
is created later, by hand, only after a meeting has happened. Do not scope-creep.

## The Contact note it writes

`<vault>/Wiki/Contacts/<First Last>.md` — frontmatter only, this exact schema:

```
id:
person:
  - "[[First Last]]"
role:                 # LinkedIn title from master notes (reliable); reply sig may refine
company: "[[Company]]"  # employer as a clickable wikilink; from roster / master notes
way:
  - email
contact: <recipient email>
content: |-
  <the exact outreach body that was sent>
Result: 0             # 0 = sent, no reply | 1 = replied (genuine human reply only)
contact_date: <YYYY-MM-DD you sent it>
module: <1-6 from the enriched roster>
reply_date:           # <YYYY-MM-DD of their first reply, if any>
```

Source of truth is Gmail Sent. Never invent a contact — log only what truly
left the mailbox.

## Procedure

1. **Find the vault** — the connected folder that contains both `Wiki/Contacts/`
   and `Market scanning/`. Use its absolute path as `<vault>`.

2. **Load the enriched roster** (who we meant to contact + their module + role):
   - newest `<vault>/Market scanning/enriched/export_ready_*.csv`
   - `<vault>/Market scanning/master_pass.csv`
   - `<vault>/Market scanning/master_contacts.csv` — the master also carries a
     `notes` field with the person's LinkedIn-derived title (e.g. "Senior Perfumer
     at Givaudan (WL)").
   Build `email -> {first_name, last_name, company, module, role}`. **Fill both
   `role` and `company`** on the note from this roster (company comes from the
   roster's `company` column, or the "at <Company>" clause in the master `notes`).
   **Fill `role`
   from the LinkedIn title in the master's `notes`** (strip the trailing
   "at <company> (...)" qualifier — keep just the title, e.g. "Senior Perfumer").
   Martin's standing instruction: LinkedIn titles are reliable enough to use, so
   do NOT leave `role` blank when the master has a title. Only fall back to blank
   when no title exists; a reply signature may later override it.

3. **Find outreach sends in Gmail** (`search_threads`):
   - If Martin names a batch/subject, use it (e.g.
     `in:sent "meaningful food experiences"`).
   - Otherwise `in:sent newer_than:30d`, then keep threads whose `toRecipients`
     intersect a roster email. Log a roster recipient even if the subject differs.

4. **Per matched thread, extract:**
   - `contact_date` = date of the **earliest** message sent by
     your-address@example.com in that thread.
   - `content` = the **plaintextBody of that earliest sent message** (it carries
     no quoted history — use it verbatim; never the follow-ups).
   - `result` = 1 if the thread has any message whose `sender` is the contact (an
     inbound reply), else 0. **Do NOT count automatic replies as a reply.** An
     auto-reply does not flip `Result` to 1: skip messages that are
     out-of-office / vacation / auto-responder (`Auto-Submitted` header other than
     `no`, `Precedence: auto_reply/bulk`, an `X-Autoreply`/`X-Autorespond` header,
     or subjects/bodies like "Out of Office", "Automatic reply", "absence",
     "réponse automatique", "I am currently away"). Only a genuine human reply
     counts. When unsure, read the body and judge — never upgrade on an
     auto-responder.
   - `reply_date` = date of that first **genuine** (non-automatic) inbound reply
     (blank if none).
   - `role` = from the master's LinkedIn title (step 2); a reply signature may
     refine it.
   - `company` = employer from the roster (step 2).
   Use `get_thread` (FULL_CONTENT) only when you need the `content` (first time a
   contact is logged). For a pure reply-status refresh, the thread's message list
   (labels + sender) is enough — don't re-read bodies.

5. **Write a temp JSON array**, one object per contact:
   `{"first","last","email","role","company","module","contact_date","content","result","reply_date"}`
   then run the writer:
   ```
   python scripts/sync_contacts.py --contacts-dir "<vault>/Wiki/Contacts" --records <temp.json>
   ```
   It is **idempotent and append-only**:
   - new person → full note created
   - existing note → only `Result` (upgraded 0→1, never 1→0), `reply_date`, and
     still-blank `role`/`company`/`module` are touched (a missing `company:` line
     is inserted); `content` and `contact_date` are never overwritten.

6. **Report** to Martin: a short table (name · Result · reply_date), the
   **reply rate** (Result=1 / total), and flag any send to someone not in the
   roster (logged with blank module/role).

## Non-negotiables (inherited from the pipeline CLAUDE.md)
- Append-only — never clobber existing `content` or `contact_date`.
- `Result` only moves up (0→1), never down.
- `Result` upgrades only on a **genuine human reply** — automatic replies
  (out-of-office, vacation, auto-responders) do NOT count.
- Fill `role` from the master's LinkedIn title — don't leave it blank when a
  title exists (Martin: LinkedIn is reliable).
- Don't invent contacts — only what is truly in Gmail Sent.
- English is the default outreach language; log `content` verbatim, never rewrite it.
- The dedup key is the **person**, so a follow-up to the same person updates their
  one note rather than creating a second.

## Standalone use (without invoking the skill)
The writer is plain stdlib Python. Build a records JSON yourself and run:
`python scripts/sync_contacts.py --contacts-dir "<vault>/Wiki/Contacts" --records recs.json`

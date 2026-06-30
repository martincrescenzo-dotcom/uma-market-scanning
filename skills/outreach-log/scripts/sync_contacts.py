#!/usr/bin/env python3
"""Idempotent writer: outreach records -> Obsidian Contact notes.

Creates one note per contact at <contacts-dir>/<First Last>.md. On re-run it
only updates Result (upgraded 0->1, never downgraded), reply_date, and blank
role/company/module. It NEVER overwrites content or contact_date. Stdlib only.

Usage:
    python sync_contacts.py --contacts-dir "<vault>/Wiki/Contacts" --records recs.json

records JSON = list of objects:
    {"first","last","email","role","company","module","contact_date","content","result","reply_date"}
"""
import argparse
import json
import os
import re

NOTE_TEMPLATE = """---
id:
person:
  - "[[{name}]]"
role:{role_sfx}
company:{company_sfx}
way:
  - email
contact: {email}
content: |-
{content}
Result: {result}
contact_date: {contact_date}
module:{module_sfx}
reply_date:{reply_sfx}
---
"""


def indent_body(body, n=2):
    pad = " " * n
    out = []
    for line in str(body).replace("\r\n", "\n").split("\n"):
        out.append(pad + line if line.strip() else "")
    return "\n".join(out)


def make_note(rec):
    name = f"{rec.get('first', '').strip()} {rec.get('last', '').strip()}".strip()
    role = (rec.get("role") or "").strip()
    role_sfx = f' "{role}"' if role else ""
    company = (rec.get("company") or "").strip()
    company_sfx = f' "[[{company}]]"' if company else ""
    module = rec.get("module")
    module_sfx = f" {module}" if module not in (None, "") else ""
    reply = (rec.get("reply_date") or "").strip()
    reply_sfx = f" {reply}" if reply else ""
    content = indent_body((rec.get("content") or "").rstrip("\n"))
    return NOTE_TEMPLATE.format(
        name=name,
        role_sfx=role_sfx,
        company_sfx=company_sfx,
        email=(rec.get("email") or "").strip(),
        content=content,
        result=int(rec.get("result", 0) or 0),
        contact_date=(rec.get("contact_date") or "").strip(),
        module_sfx=module_sfx,
        reply_sfx=reply_sfx,
    )


def update_existing(text, rec):
    changed = False

    # Result: upgrade only (0 -> 1), never downgrade.
    m = re.search(r"(?m)^Result:\s*(\d+)\s*$", text)
    if m:
        old = int(m.group(1))
        up = max(old, int(rec.get("result", 0) or 0))
        if up != old:
            text = text[: m.start()] + f"Result: {up}" + text[m.end():]
            changed = True

    # reply_date: fill only if currently empty.
    reply = (rec.get("reply_date") or "").strip()
    if reply:
        m = re.search(r"(?m)^reply_date:[ \t]*(.*)$", text)
        if m and not m.group(1).strip():
            text = text[: m.start()] + f"reply_date: {reply}" + text[m.end():]
            changed = True

    # role: fill only if currently empty.
    role = (rec.get("role") or "").strip()
    if role:
        m = re.search(r"(?m)^role:[ \t]*(.*)$", text)
        if m and not m.group(1).strip():
            text = text[: m.start()] + f'role: "{role}"' + text[m.end():]
            changed = True

    # company: clickable wikilink. Fill if empty; if the line is absent entirely
    # (notes written before the company field existed), insert it before way:
    # (a line both the current and the older note schemas share).
    company = (rec.get("company") or "").strip()
    if company:
        link = f'"[[{company}]]"'
        m = re.search(r"(?m)^company:[ \t]*(.*)$", text)
        if m:
            if not m.group(1).strip():
                text = text[: m.start()] + f"company: {link}" + text[m.end():]
                changed = True
        else:
            wm = re.search(r"(?m)^way:.*$", text)
            if wm:
                text = text[: wm.start()] + f"company: {link}\n" + text[wm.start():]
                changed = True

    # module: fill only if currently empty.
    module = rec.get("module")
    if module not in (None, ""):
        m = re.search(r"(?m)^module:[ \t]*(.*)$", text)
        if m and not m.group(1).strip():
            text = text[: m.start()] + f"module: {module}" + text[m.end():]
            changed = True

    return text, changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--contacts-dir", required=True)
    ap.add_argument("--records", required=True)
    args = ap.parse_args()

    with open(args.records, encoding="utf-8") as f:
        records = json.load(f)
    os.makedirs(args.contacts_dir, exist_ok=True)

    created = updated = replied = 0
    rows = []
    for rec in records:
        name = f"{rec.get('first', '').strip()} {rec.get('last', '').strip()}".strip()
        if not name:
            continue
        path = os.path.join(args.contacts_dir, name + ".md")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                text = f.read()
            new_text, changed = update_existing(text, rec)
            if changed:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new_text)
                updated += 1
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(make_note(rec))
            created += 1
        r = int(rec.get("result", 0) or 0)
        if r == 1:
            replied += 1
        rows.append((name, r, (rec.get("reply_date") or "").strip()))

    total = len(rows)
    rate = (replied / total * 100) if total else 0
    print(f"created={created} updated={updated} total={total} replied={replied} reply_rate={rate:.0f}%")
    for name, r, rd in rows:
        tag = "REPLIED" if r == 1 else "sent   "
        print(f"  {tag}  {name}{'  ' + rd if rd else ''}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
categories.py — natural-language "who is this person" label for the master.

The master's `category` column answers, at a glance, what TYPE of contact a row
is (for email drafting), derived from the dork that found them. The real signal
is the dork's `sub_segment` in moduleN_dork_registry.csv (the dork_id PREFIX
lies — e.g. 2A.D011 is a perfumer (2B), 2A.D015 a flavorist (2C)), so we read the
registries to resolve it.

By design `category` is filled ONLY for ENRICHED contacts — the people you'll
actually write to. Everyone else is left blank.

One home for the labels: both sync_master.py and agent3_fullenrich.py call
apply_to_master() before saving, so the column stays current automatically.
"""

import csv
import glob

# sub_segment → human label. Clean text (registry `notes` carry mojibake; we don't).
SEGMENT_LABELS = {
    "1A": "Luxury maisons & fashion-house hospitality (F&B leadership)",
    "2A": "Fragrance & flavour houses — sourcing & commercial",
    "2B": "Master perfumers",
    "2C": "Master flavorists",
    "2D": "Fragrance & flavour — creative & application",
    "2E": "Independent naturals brokers",
    "3A": "Michelin-starred restaurant chefs",
    "3B": "Palace-hotel executive chefs",
    "3C": "Chef consultancies & culinary studios",
    "3D": "Restaurant-side ingredient buyers",
    "4A": "Academic food-studies professors",
    "4B": "Independent food scholars",
    "5A": "Premium food-media editors",
    "5B": "Cookbook authors",
    "5C": "Indie food writers & newsletters",
    "6A": "Premium food & ingredient founders",
    "6B": "Premium specialty distributors",
    "6C": "Food VC & investors",
}

# Fallback for combo segments (e.g. "3A+3B") and cross-segment "all" dorks.
MODULE_THEME = {
    "1": "Luxury maisons & hospitality",
    "2": "Fragrance & flavour industry",
    "3": "Fine-dining chefs & culinary",
    "4": "Food academia",
    "5": "Food media & writing",
    "6": "Premium food founders & investors",
}


def load_dork_labels(pattern: str = "module*_dork_registry.csv") -> dict:
    """dork_id → natural-language label, resolved from each dork's sub_segment."""
    labels = {}
    for f in sorted(glob.glob(pattern)):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            did = r.get("dork_id", "")
            if not did:
                continue
            seg = (r.get("sub_segment") or "").strip()
            module = (r.get("module") or "").strip()
            labels[did] = SEGMENT_LABELS.get(seg) or MODULE_THEME.get(module, "")
    return labels


def label_for(dork_id: str, module: str, dork_labels: dict) -> str:
    """Label for one contact: prefer the dork's segment label, else module theme."""
    return dork_labels.get(dork_id) or MODULE_THEME.get((module or "").strip(), "")


def apply_to_master(store) -> int:
    """Set `category` on every ENRICHED row (only). Returns how many were labeled."""
    dork_labels = load_dork_labels()
    n = 0
    for row in store.rows.values():
        if row.get("state") != "ENRICHED":
            continue
        row["category"] = label_for(row.get("dork_id", ""), row.get("module", ""), dork_labels)
        n += 1
    return n

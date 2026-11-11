#!/usr/bin/env python3
"""One-shot: generate listing copy via Claude CLI."""
import json, re, subprocess, sys
from pathlib import Path

# Load VOC context
out = None
for d in Path("output").iterdir():
    if d.is_dir() and "父体" in d.name:
        fj = d / "analysis_findings.json"
        if fj.exists():
            out = d
            break
if not out:
    print("No analysis_findings.json found")
    sys.exit(1)

data = json.loads(fj.read_text(encoding="utf-8"))
stats = data.get("statistics", {})
dim_stats = stats.get("dimensional_stats", {})
trimmed_dims = {}
for i, (k, v) in enumerate(dim_stats.items()):
    if i < 10:
        trimmed_dims[k] = dict(sorted(v.items(), key=lambda x: -x[1])[:10])
stats["dimensional_stats"] = trimmed_dims
stats.pop("top_tags", None)

# Product facts (from Feishu listing data) — non-negotiable
product_facts = {
    "brand": "haisstronica",  # lowercase per brand convention
    "quantity": "260 PCS",
    "critical_spec": "22-10 AWG",
    "category": "Heat Shrink Spade Connectors",
    "product_type": "consumables",  # connectors = consumables
}

# Load original listing from Feishu data as reference
original_listing = ""
listing_input = out / "feishu_listing_input.txt"
if listing_input.exists():
    original_listing = listing_input.read_text(encoding="utf-8")[:4000]
    print(f"Original listing loaded: {len(original_listing)} chars")
else:
    print("WARNING: feishu_listing_input.txt not found — generating without original reference")

voc = {
    "tagged_stats": stats,
    "core_thesis": data.get("core_thesis", "Users buy electrical connection reliability, not terminals. The #1 failure mode is crimp looseness from oversized barrel ID on red terminals (22-18 AWG)."),
    "personas": data.get("personas", [])[:3],
    "product_facts": product_facts,
}

# Load listing-generator rules directly - no interpretation, just the rules as written
rules_md = Path("../listing-generator/docs/title-highlights-bullets-generator-rules.md").read_text(encoding="utf-8")
ctx_json = json.dumps(voc, ensure_ascii=False, indent=2)

original_section = ""
if original_listing:
    original_section = (
        "\n\n## Original Listing Content — Compress into ≤75 chars preserving ALL product-defining information\n"
        "```\n" + original_listing + "\n```\n"
    )

extra = (
    "\n\n## Task — Generate listing copy following the Rules above"
    "\n"
    "\n### Product Facts (non-negotiable)"
    "\n- brand: haisstronica (always lowercase)"
    "\n- category: Heat Shrink Spade Connectors"
    "\n- quantity: 260 PCS"
    "\n- critical_spec: 22-10 AWG"
    "\n- product_type: consumables (per user spec: quantity + spec BOTH required in title)"
    "\n"
    "\n### Original Title (reference — preserve product-defining info)"
    "\n'haisstronica 260PCS Heat Shrink Spade Connectors - Quick Disconnect Female & Male Spade Terminals for Watercraft, Electronics & Automotive'"
    "\n"
    "\n### Title Compression (157 → ≤75 chars)"
    "\nWHAT TO CUT (in order):"
    "\n  1. Use cases / audience descriptors: 'for Watercraft, Electronics & Automotive'"
    "\n  2. Repeated category words: 'Spade Terminals' is already covered by 'Spade Connectors'"
    "\nWHAT TO KEEP (non-negotiable):"
    "\n  - Haisstronica (brand)"
    "\n  - Heat Shrink Spade Connectors (category)"
    "\n  - 260 PCS (quantity)"
    "\n  - 22-10 AWG (critical spec)"
    "\n  - Quick Disconnect (mechanism — product-defining word)"
    "\n  - Male Female → include ONLY if space allows after above items"
    "\n"
    "\nApply §1.3 Structure ordering, §1.4 First 50 chars rule, §1.5 Forbidden list."
    "\nHighlights: apply §2.3 priority order and §2.4 Forbidden list. §4.4 Duplication: no Title words in Highlights."
    "\nBullets: apply §3.2 order and §3.3 NLG Flow. §3.6 No phrase stacks."
    "\nReturn ONLY the JSON object."
)
full = rules_md + original_section + "\n\n## VOC Data (evidence pool only — do not invent claims outside this)\n```json\n" + ctx_json + "\n```\n" + extra

print(f"Prompt: {len(full)} chars, calling Claude...")
result = subprocess.run(
    [r"C:\Users\Administrator\AppData\Roaming\npm\claude.CMD", "--print", "--dangerously-skip-permissions"],
    input=full, capture_output=True, text=True, encoding="utf-8", timeout=600,
)

output = result.stdout.strip()
(out / "listing_copy_raw.txt").write_text(output, encoding="utf-8")
print(f"Raw: {len(output)} chars")

# Parse
listing = None
try:
    listing = json.loads(output)
except json.JSONDecodeError:
    pass

# Try extracting from markdown code block or raw text
if not listing:
    # Try code block
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", output)
    if m:
        try:
            listing = json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass
    # Try last { ... } block (Claude sometimes appends text after JSON)
    if not listing:
        for m in re.finditer(r"\{[\s\S]*?\}", output):
            try:
                candidate = json.loads(m.group(0))
                if "title" in candidate and "bullet_points" in candidate:
                    listing = candidate
            except json.JSONDecodeError:
                continue
    # Try finding the largest JSON block
    if not listing:
        m = re.search(r"\{[\s\S]*\}", output)
        if m:
            try:
                listing = json.loads(m.group(0))
            except json.JSONDecodeError:
                pass

if not listing:
    print("FAILED to parse JSON")
    print(output[:800])
    sys.exit(1)

# Normalize: Claude may output flat fields or nested dicts
if isinstance(listing.get("title"), str):
    listing["title"] = {"text": listing["title"], "char_count": len(listing["title"])}
if isinstance(listing.get("item_highlights"), str):
    listing["item_highlights"] = {"text": listing["item_highlights"], "char_count": len(listing["item_highlights"])}
if isinstance(listing.get("bullet_points"), list):
    listing["bullet_points"] = {"bullets": listing["bullet_points"], "char_counts": [len(b) for b in listing["bullet_points"]]}
if isinstance(listing.get("search_terms"), str):
    listing["search_terms"] = {"text": listing["search_terms"], "byte_count": len(listing["search_terms"].encode("utf-8"))}
if isinstance(listing.get("product_description"), str):
    listing["product_description"] = {"text": listing["product_description"], "char_count": len(listing["product_description"])}

t = listing.get("title", {}).get("text", "?")
h = listing.get("item_highlights", {}).get("text", "?")
bullets = listing.get("bullet_points", {}).get("bullets", [])

# Cross-module dedup check
t_words = set(t.lower().replace(",", "").replace("-", " ").split())
h_words = set(h.lower().replace(",", "").split())
stop = {"and", "for", "the", "of", "in", "with", "to", "a", "an", "or", "is"}
overlap = t_words & h_words - stop

print(f"\nTitle ({len(t)}c): {t}")
print(f"\nHighlights ({len(h)}/125c): {h}")
print(f"\nTitle/Highlights overlap: {sorted(overlap) if overlap else 'NONE - clean!'}")
for i, bl in enumerate(bullets):
    print(f"  B{i+1} ({len(bl)}c): {bl[:130]}...")

(out / "listing_copy.json").write_text(json.dumps(listing, ensure_ascii=False, indent=2), encoding="utf-8")
print("\nSaved: listing_copy.json")

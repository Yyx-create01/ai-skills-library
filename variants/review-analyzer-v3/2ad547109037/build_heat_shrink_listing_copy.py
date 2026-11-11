"""Generate evidence-scoped Listing copy for 113 heat-shrink child ASINs."""

from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from src.listing_generator.generator import run_copy_integrity_check
from src.listing_generator.schemas import (
    BulletSection,
    ClaimLedgerEntry,
    DescriptionSection,
    HighlightsSection,
    ListingCopy,
    SearchTermsSection,
    TitleSection,
)


COLOR_AWG = {"Red": "22-16 AWG", "Blue": "16-14 AWG", "Yellow": "12-10 AWG"}
RISK_CLAIMS = {
    "absolute_waterproof": r"watertight forever|complete environmental seal|indestructible waterproof",
    "overprecise_copper_purity": r"99\.9%|pure copper|red copper",
    "vague_certification": r"all electrical standards|all relevant standards",
    "absolute_retention": r"never slip|never fall|indestructible|rock-solid|every time",
    "corrosion": r"corrosion resistant|salt[- ]resistance|anti oxidation|rust",
    "electrical_rating": r"\b\d+\s*(?:a|amp|amps|v|volt|volts)\b",
    "temperature_or_fire": r"flame retardant|high temperature|heat resistance",
}

FAMILY_LABELS = {
    "ring": "Ring Terminals",
    "fork": "Fork Terminals",
    "spade": "Spade Connectors",
    "bullet": "Bullet Connectors",
    "butt": "Butt Connectors",
    "piggyback": "Piggyback Spade Connectors",
    "mixed": "Wire Connectors Kit",
    "non_insulated": "Non-Insulated Terminals",
}

HIGHLIGHT_FEATURES = {
    "removable_bins": {
        "label": "可拆取规格盒",
        "phrase": "Removable Storage Bins",
        "patterns": [r"removable compartment", r"removable bin", r"pull out the wire connectors you need"],
        "weight": 105,
        "packages": {"Storage Case"},
        "phrase_source": "US listing and US review language",
        "source_text": "removable storage bins; hinged case with removable compartments",
        "normalization_type": "standard US product phrase",
    },
    "refillable_case": {
        "label": "可补充复用收纳盒",
        "phrase": "Reusable Storage Case",
        "patterns": [r"refill", r"reuse", r"supplement", r"补充", r"复用"],
        "weight": 100,
        "packages": {"Storage Case"},
        "phrase_source": "US review and current listing language",
        "source_text": "reuse the box; case will continue to be used for connectors",
        "normalization_type": "minimal noun-phrase normalization",
    },
    "separated_compartments": {
        "label": "独立分格收纳",
        "phrase": "Individual Compartments",
        "patterns": [r"compartment", r"divider", r"separate(?:d)? section", r"own section", r"分格", r"隔板"],
        "weight": 95,
        "packages": {"Storage Case"},
        "phrase_source": "US listing language",
        "source_text": "individually removable compartments; its own individual compartments",
        "normalization_type": "minimal noun-phrase normalization",
    },
    "brazed_seam": {
        "label": "Brazed-Seam管体",
        "phrase": "Brazed-Seam Barrels",
        "patterns": [r"brazed[- ]?seam"],
        "weight": 90,
        "families": {"ring", "fork", "spade", "bullet", "butt", "piggyback", "mixed", "non_insulated"},
        "phrase_source": "US electrical product terminology",
        "source_text": "brazed-seam barrel",
        "normalization_type": "standard technical noun phrase",
    },
    "ip67": {
        "label": "IP67等级",
        "phrase": "IP67 Rated",
        "patterns": [r"\bip\s*67\b"],
        "weight": 82,
        "families": {"ring", "fork", "spade", "bullet", "butt", "piggyback", "mixed"},
        "phrase_source": "confirmed product rating and US listing terminology",
        "source_text": "IP67 rated",
        "normalization_type": "capitalization only",
    },
    "visual_inspection": {
        "label": "连接状态可视检查",
        "phrase": "Translucent Tubing",
        "patterns": [r"visual inspection", r"see (?:the |your )?connection", r"translucent", r"transparent"],
        "weight": 78,
        "families": {"ring", "fork", "spade", "bullet", "butt", "piggyback", "mixed"},
        "phrase_source": "US listing and US review language",
        "source_text": "translucent heat shrink tubing; quick visual inspection",
        "normalization_type": "standard US product phrase",
    },
    "three_to_one": {
        "label": "3:1收缩比",
        "phrase": "3:1 Heat Shrink",
        "patterns": [r"3\s*:\s*1"],
        "weight": 72,
        "families": {"ring", "fork", "spade", "bullet", "butt", "piggyback", "mixed"},
        "phrase_source": "confirmed product specification",
        "source_text": "3:1 heat shrink",
        "normalization_type": "capitalization only",
    },
    "tinned_copper": {
        "label": "镀锡铜触点",
        "phrase": "Tinned Copper Contacts",
        "patterns": [r"tinned copper", r"tin[- ]plated copper", r"copper tinned", r"镀锡铜"],
        "weight": 66,
        "families": {"ring", "fork", "spade", "bullet", "butt", "piggyback", "mixed", "non_insulated"},
        "phrase_source": "US electrical product terminology and current listing",
        "source_text": "tinned copper contacts",
        "normalization_type": "capitalization only",
    },
    "storage_case": {
        "label": "收纳盒包装",
        "phrase": "Storage Case Included",
        "patterns": [r"storage case", r"tool case", r"organizer", r"plastic case", r"盒装", r"收纳盒"],
        "weight": 48,
        "packages": {"Storage Case"},
        "phrase_source": "US listing terminology",
        "source_text": "storage case included",
        "normalization_type": "standard package-content phrase",
    },
}

VISUAL_FEATURE_OVERRIDES = {
    "B0BZNK59P3|盒装混装热缩": {
        "own_all": {"separated_compartments"},
        "competitor_counts": {"separated_compartments": 4},
        "competitor_scope": 4,
        "refs": [
            "image:B08JGFGQXL:main",
            "image:B07ZPD8V5W:main",
            "image:B0BFW5LLQ6:main",
            "image:B0C6KDLC6R:main",
        ],
    },
    "B0CGLMXVVX|盒装混装热缩": {
        "own_all": {"separated_compartments"},
        "competitor_counts": {"separated_compartments": 4},
        "competitor_scope": 4,
        "refs": [
            "image:B08JGFGQXL:main",
            "image:B07ZPD8V5W:main",
            "image:B0BFW5LLQ6:main",
            "image:B0C6KDLC6R:main",
        ],
    },
    "B0D8BG67G8|盒装混装热缩-蓝黄": {
        "own_all": {"removable_bins", "separated_compartments"},
        "competitor_counts": {"removable_bins": 0, "separated_compartments": 4},
        "competitor_scope": 4,
        "refs": [
            "image:B09ZXHZDXH:main",
            "image:B09KBF7T6R:main",
            "image:B09ZX7YMJC:main",
            "image:B09ZXFFJ1S:main",
            "image:B07ZPD8V5W:main",
            "image:B0BFW5LLQ6:main",
            "image:B0C6KDLC6R:main",
        ],
    },
}

DIFFERENTIATION_RANK = {
    "verified_differentiator": 5,
    "relative_advantage_candidate": 4,
    "comparison_relevant": 3,
    "comparison_unknown": 2,
    "category_common": 1,
    "not_applicable": 0,
}

STRUCTURAL_DIFFERENTIATOR_FEATURES = {
    "removable_bins",
    "refillable_case",
}

SCENE_LABELS = {
    "inventory_stock": "Toolbox Restocking",
    "marine_outdoor": "Boat Wiring Repairs",
    "automotive_wiring": "Automotive Wiring Repairs",
    "trailer_rv": "Trailer and RV Wiring Repairs",
    "workshop_general": "General Wiring Repairs",
    "audio_electronics": "Car Audio Wiring",
    "battery_power": "Battery and Power Connections",
    "appliance_hvac": "HVAC and Appliance Wiring Repairs",
}

FORBIDDEN_PUBLISH_CLAIMS = [
    "Waterproof, watertight, or environmental-seal promises beyond the confirmed IP67 rating and installation conditions",
    "99.9% purity, pure-copper absolutes, or unsupported wall-thickness claims; use Tinned Copper Contacts instead",
    "All standards or all certifications wording; keep only the certification abbreviations already present on the child ASIN",
    "Universal crimper compatibility, pull-force, current, voltage, temperature, lifetime, or never-pulls-out claims",
]


def clean(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def rich_text(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(clean(item.get("text")) for item in value if isinstance(item, dict) and item.get("text"))
    return clean(value)


def load_tasks(path: Path) -> list[dict]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    if "ASIN匹配明细" in workbook.sheetnames:
        sheet = workbook["ASIN匹配明细"]
    elif "ASIN核心词" in workbook.sheetnames:
        sheet = workbook["ASIN核心词"]
    else:
        raise ValueError("Task workbook must contain ASIN匹配明细 or ASIN核心词")
    rows = sheet.iter_rows(values_only=True)
    header = [clean(value) for value in next(rows, [])]
    positions = {name: index for index, name in enumerate(header)}
    fields = ["父ASIN", "ASIN", "SKU", "店铺", "品名", "listing标签/产品线", "品类", "品牌"]
    output = []
    for row in rows:
        if clean(row[positions["listing标签/产品线"]]) != "热缩接线端子":
            continue
        output.append({name: clean(row[positions[name]]) for name in fields})
    return output


def load_feishu(path: Path) -> dict[str, dict]:
    records = json.loads(path.read_text(encoding="utf-8"))
    output = {}
    for record in records:
        fields = record.get("fields", {})
        asin = clean(fields.get("ASIN"))
        if asin:
            output[asin] = {"record_id": record.get("record_id") or record.get("id") or "", **fields}
    return output


def load_voc(path: Path) -> dict[str, dict]:
    analyses = json.loads(path.read_text(encoding="utf-8"))["analyses"]
    return {item["unit_id"]: item for item in analyses}


def load_ledger(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def listing_text(fields: dict) -> str:
    values = [
        rich_text(fields.get("品名")),
        rich_text(fields.get("品类")),
        clean(fields.get("标题")),
        *(clean(fields.get(f"五点{index}")) for index in range(1, 6)),
    ]
    return " ".join(value for value in values if value)


def detects_feature(feature_id: str, fields: dict, category: str = "") -> bool:
    definition = HIGHLIGHT_FEATURES[feature_id]
    text = f"{category} {listing_text(fields)}"
    return any(re.search(pattern, text, re.I) for pattern in definition["patterns"])


def feature_applies(feature_id: str, family: str, package: str) -> bool:
    definition = HIGHLIGHT_FEATURES[feature_id]
    families = definition.get("families")
    packages = definition.get("packages")
    return (not families or family in families) and (not packages or package in packages)


def own_feature_confirmed(feature_id: str, facts: dict, fields: dict) -> tuple[bool, str]:
    if not feature_applies(feature_id, facts["family"], facts["package"]):
        return False, "not_applicable"
    confirmed_fact_map = {
        "brazed_seam": facts["confirmed_brazed_seam"],
        "ip67": facts["confirmed_ip67"],
        "three_to_one": bool(facts["confirmed_shrink_ratio"]),
        "tinned_copper": facts["confirmed_tinned_copper"],
        "storage_case": facts["package"] == "Storage Case",
    }
    if feature_id in confirmed_fact_map and confirmed_fact_map[feature_id]:
        source = "product_owner_confirmation" if feature_id != "storage_case" else "task_category_and_current_listing"
        return True, source
    if detects_feature(feature_id, fields, facts.get("category", "")):
        return True, "current_listing"
    return False, "not_confirmed"


def competitor_asin_counts(category: str, ledger: list[dict]) -> Counter:
    counts = Counter()
    for row in ledger:
        if row.get("source") != "competitor":
            continue
        mapped_sheets = row.get("mapped_sheets") or [row.get("sheet")]
        if category in mapped_sheets and row.get("asin"):
            counts[row["asin"]] += 1
    return counts


def competitor_feature_scope(category: str, ledger: list[dict], feishu: dict[str, dict]) -> dict:
    asin_counts = competitor_asin_counts(category, ledger)
    matched = []
    missing = []
    for asin in sorted(asin_counts):
        fields = feishu.get(asin)
        if not fields:
            missing.append(asin)
            continue
        brand = rich_text(fields.get("品牌")) or clean(fields.get("卖家/品牌"))
        if brand.casefold() == "haisstronica":
            continue
        matched.append({
            "asin": asin,
            "brand": brand,
            "review_sample_rows": asin_counts[asin],
            "fields": fields,
        })
    return {
        "review_competitor_asins": len(asin_counts),
        "listing_matched_competitors": len(matched),
        "listing_missing_asins": missing,
        "matched": matched,
    }


def differentiation_status(own_confirmed: bool, matched_count: int, competitor_count: int) -> str:
    if not own_confirmed:
        return "not_applicable"
    if matched_count == 0:
        return "comparison_unknown"
    coverage = competitor_count / matched_count
    if matched_count >= 2 and competitor_count == 0:
        return "verified_differentiator"
    if coverage < 0.34:
        return "relative_advantage_candidate"
    if coverage < 0.67:
        return "comparison_relevant"
    return "category_common"


def scene_source_text(scene: dict) -> str:
    parts = []
    for example in scene.get("examples", []):
        parts.extend(clean(example.get(key)) for key in ("quote", "action", "result", "root_cause_chain"))
    return " ".join(part for part in parts if part).casefold()


def ledger_scene_text(row: dict) -> str:
    return " ".join(
        clean(row.get(key)) for key in (
            "body", "person", "moment", "environment", "constraint", "action", "result",
            "consequence", "root_cause_chain", "buyer_language",
        ) if clean(row.get(key))
    ).casefold()


def ledger_us_language_text(row: dict) -> str:
    return " ".join(
        clean(row.get(key)) for key in (
            "title", "body", "evidence_quote", "buyer_language",
        ) if clean(row.get(key))
    ).casefold()


def specific_scene_phrase(scene: dict, family: str, ledger_lookup: dict[str, dict]) -> tuple[str, int, list[str], int]:
    scene_id = clean(scene.get("id"))
    rows = []
    for review_id in scene.get("review_ids", []):
        row = ledger_lookup.get(review_id)
        if row:
            rows.append((review_id, ledger_us_language_text(row)))
    candidates: list[tuple[str, str, int]] = [
        (r"christmas light|outdoor light", "Outdoor Lighting Connections", 4),
        (r"solar generator|solar power", "Solar Power Wiring", 4),
        (r"motorcycle|scooter", "Motorcycle Harness Repairs", 4),
        (r"tractor|farm equipment|john deere|\butv\b", "Tractor and UTV Wiring", 4),
    ]
    if scene_id == "marine_outdoor":
        if family == "ring":
            candidates.extend([
                (r"fuse box", "Boat Fuse Box Wiring", 5),
                (r"power block", "Boat Power Block Wiring", 5),
            ])
        if family in {"spade", "bullet", "piggyback"}:
            candidates.append((r"male|female|disconnect|plug|insert", "Boat Quick-Disconnect Wiring", 5))
        candidates.extend([
            (r"power block|outlet|accessor", "Boat Power and Accessory Wiring", 4),
            (r"rewir(?:e|ed|ing).{0,30}boat|entire boat", "Boat Rewiring Projects", 4),
        ])
    elif scene_id == "automotive_wiring":
        candidates.extend([
            (r"street rod|model a|wire harness|wiring harness|custom vehicle|rewir(?:e|ed|ing).{0,30}(?:car|vehicle)", "Vehicle Harness Rewiring", 5),
            (r"car audio|amp install|stereo", "Car Audio Installation", 5),
            (r"box truck|truck conversion", "Truck Conversion Wiring", 5),
            (r"relay|auxiliary light|add lights", "Relay and Auxiliary Light Wiring", 4),
            (r"ground wiring|ground connection", "Vehicle Ground Wiring", 4),
        ])
    elif scene_id == "trailer_rv":
        candidates.extend([
            (r"submersible|ready for the water", "Submersible Trailer Light Rewiring", 5),
            (r"clearance light|trailer light|rv light", "Trailer Light Repairs", 4),
            (r"underneath a trailer|under-trailer|michigan winter", "Under-Trailer Wiring Repairs", 4),
        ])
    elif scene_id == "audio_electronics":
        if family in {"spade", "bullet", "piggyback"}:
            candidates.append((r"speaker|car radio|quick disconnect", "Speaker Wiring", 5))
        candidates.append((r"car audio|amp|stereo", "Car Audio and Electronics Wiring", 5))
    elif scene_id == "workshop_general":
        candidates.append((r"\b12v\b|12 volt", "12V Wiring Projects", 3))

    matched_candidates = []
    for pattern, phrase, specificity in candidates:
        review_ids = [review_id for review_id, text in rows if re.search(pattern, text, re.I)]
        if not review_ids:
            continue
        adjusted_specificity = specificity if len(review_ids) >= 2 else min(specificity, 2)
        selection_score = adjusted_specificity * 2 + min(len(review_ids), 5)
        matched_candidates.append((selection_score, len(review_ids), phrase, adjusted_specificity, review_ids))
    if matched_candidates:
        matched_candidates.sort(reverse=True)
        selection_score, _, phrase, specificity, review_ids = matched_candidates[0]
        return phrase, specificity, review_ids, selection_score

    fallback_patterns = {
        "inventory_stock": r"toolbox|restock|stock up|inventory|keep on hand",
        "marine_outdoor": r"boat|marine|watercraft|outboard",
        "automotive_wiring": r"automotive|vehicle|car|truck|motorcycle|harness",
        "trailer_rv": r"trailer|\brv\b|camper",
        "workshop_general": r"workbench|shop|wiring project|electrical project|repair",
        "audio_electronics": r"car audio|stereo|speaker|car radio|amplifier|\bamp\b",
        "battery_power": r"battery|power block|fuse block|bus bar|buss bar",
        "appliance_hvac": r"hvac|appliance|furnace|air conditioner|compressor",
    }
    fallback = SCENE_LABELS.get(scene_id, "")
    fallback_pattern = fallback_patterns.get(scene_id)
    if not fallback or not fallback_pattern:
        return "", 0, [], 0
    review_ids = [review_id for review_id, text in rows if re.search(fallback_pattern, text, re.I)][:8]
    if not review_ids:
        return "", 0, [], 0
    fallback_specificity = 1 if scene_id == "workshop_general" else 2
    selection_score = fallback_specificity * 2 + min(len(review_ids), 5)
    return fallback, fallback_specificity, review_ids, selection_score


def build_scene_candidates(analysis: dict, family: str, ledger_lookup: dict[str, dict]) -> list[dict]:
    candidates = []
    seen = set()
    for scene in analysis.get("scenes", []):
        if scene.get("id") in {"product_evaluation", "insufficient"}:
            continue
        phrase, specificity, review_ids, selection_score = specific_scene_phrase(scene, family, ledger_lookup)
        if not phrase or phrase in seen:
            continue
        seen.add(phrase)
        support_patterns = {
            "Outdoor Lighting Connections": r"christmas light|outdoor light",
            "Solar Power Wiring": r"solar generator|solar power",
            "Motorcycle Harness Repairs": r"motorcycle|scooter|wire harness",
            "Tractor and UTV Wiring": r"tractor|farm equipment|john deere|\butv\b",
            "Boat Fuse Box Wiring": r"boat.{0,80}fuse|fuse.{0,80}boat|fuse box",
            "Boat Power Block Wiring": r"boat.{0,80}power block|power block.{0,80}boat",
            "Boat Quick-Disconnect Wiring": r"boat|marine|watercraft|outboard",
            "Boat Power and Accessory Wiring": r"boat|marine|watercraft|outboard",
            "Boat Rewiring Projects": r"rewir(?:e|ed|ing).{0,40}boat|boat.{0,40}rewir",
            "Vehicle Harness Rewiring": r"wire harness|wiring harness|custom vehicle|street rod|model a",
            "Car Audio Installation": r"car audio|amp install|stereo",
            "Truck Conversion Wiring": r"box truck|truck conversion",
            "Relay and Auxiliary Light Wiring": r"relay|auxiliary light|add lights",
            "Vehicle Ground Wiring": r"ground wiring|ground connection",
            "Submersible Trailer Light Rewiring": r"submersible|ready for the water",
            "Trailer Light Repairs": r"clearance light|trailer light|rv light",
            "Under-Trailer Wiring Repairs": r"underneath a trailer|under-trailer|michigan winter",
            "Speaker Wiring": r"speaker|car radio|quick disconnect",
            "Car Audio and Electronics Wiring": r"car audio|amp|stereo",
            "12V Wiring Projects": r"\b12v\b|12 volt",
            "Toolbox Restocking": r"toolbox|restock|stock up|inventory|keep on hand",
            "Boat Wiring Repairs": r"boat|marine|watercraft|outboard",
            "Automotive Wiring Repairs": r"automotive|vehicle|car|truck|motorcycle|harness",
            "Trailer and RV Wiring Repairs": r"trailer|\brv\b|camper",
            "General Wiring Repairs": r"workbench|shop|wiring project|electrical project|repair",
            "Car Audio Wiring": r"car audio|stereo|speaker|car radio|amplifier|\bamp\b",
            "Battery and Power Connections": r"battery|power block|fuse block|bus bar|buss bar",
            "HVAC and Appliance Wiring Repairs": r"hvac|appliance|furnace|air conditioner|compressor",
        }
        support_pattern = support_patterns.get(phrase, r".+")
        source_texts = []
        for review_id in review_ids[:3]:
            row = ledger_lookup.get(review_id, {})
            source = ""
            for key in ("evidence_quote", "body", "title", "buyer_language"):
                candidate = clean(row.get(key))
                if candidate and re.search(support_pattern, candidate, re.I):
                    source = candidate
                    break
            if source:
                source_texts.append(source)
        if not source_texts:
            continue
        candidates.append({
            "scene_id": scene.get("id", ""),
            "scene_label": scene.get("label", ""),
            "phrase": phrase,
            "sample_count": int(scene.get("count") or 0),
            "specificity_score": specificity,
            "selection_score": selection_score,
            "review_ids": review_ids,
            "evidence_scope": analysis.get("analysis_status", ""),
            "phrase_source": "US review language",
            "source_text": " | ".join(source_texts),
            "normalization_type": "review action compressed to a natural US task phrase",
            "us_expression_status": "source_anchored_us_task_phrase",
        })
    candidates.sort(key=lambda item: (-item["selection_score"], -item["sample_count"], item["phrase"]))
    return candidates


def build_highlight_strategy(
    unit: tuple[str, str],
    tasks: list[dict],
    feishu: dict[str, dict],
    analysis: dict,
    ledger: list[dict],
) -> dict:
    parent_asin, category = unit
    unit_id = f"{parent_asin}|{category}"
    family = family_for(category)
    package = package_for(category)
    child_records = []
    for task in tasks:
        fields = feishu[task["ASIN"]]
        facts = parse_facts(task, fields)
        facts["category"] = category
        child_records.append((task, fields, facts))
    comparison_category = category.replace("-蓝黄", "")
    competitor_scope = competitor_feature_scope(comparison_category, ledger, feishu)
    visual_override = VISUAL_FEATURE_OVERRIDES.get(unit_id, {})
    feature_matrix = []
    for feature_id, definition in HIGHLIGHT_FEATURES.items():
        child_status = [own_feature_confirmed(feature_id, facts, fields) for _, fields, facts in child_records]
        own_count = sum(status[0] for status in child_status)
        if feature_id in visual_override.get("own_all", set()):
            own_count = len(child_status)
            child_status = [(True, "main_image_visual_check") for _ in child_status]
        own_confirmed = bool(child_status) and own_count == len(child_status)
        own_child_specific = 0 < own_count < len(child_status)
        competitor_rows = [
            item for item in competitor_scope["matched"]
            if detects_feature(feature_id, item["fields"], comparison_category)
        ]
        competitor_match_count = len(competitor_rows)
        competitor_scope_count = len(competitor_scope["matched"])
        if feature_id in visual_override.get("competitor_counts", {}):
            competitor_match_count = visual_override["competitor_counts"][feature_id]
            competitor_scope_count = visual_override.get("competitor_scope", competitor_scope_count)
        status = differentiation_status(own_confirmed, competitor_scope_count, competitor_match_count)
        if own_child_specific:
            status = "comparison_unknown"
        coverage = round(competitor_match_count / competitor_scope_count * 100, 1) if competitor_scope_count else None
        differentiator_eligible = (
            feature_id in STRUCTURAL_DIFFERENTIATOR_FEATURES
            and own_confirmed
            and status in {"verified_differentiator", "relative_advantage_candidate", "comparison_relevant"}
            and competitor_scope_count >= 3
        )
        feature_matrix.append({
            "feature_id": feature_id,
            "feature_label": definition["label"],
            "highlight_phrase": definition["phrase"],
            "own_confirmed_all_children": own_confirmed,
            "own_confirmed_children": own_count,
            "own_child_count": len(child_status),
            "own_child_specific": own_child_specific,
            "own_sources": sorted({source for confirmed, source in child_status if confirmed}),
            "competitor_listing_matches": competitor_match_count,
            "competitor_listing_scope": competitor_scope_count,
            "competitor_coverage_pct": coverage,
            "competitor_examples": [f"{item['asin']} {item['brand']}".strip() for item in competitor_rows[:5]],
            "visual_evidence_refs": visual_override.get("refs", []) if feature_id in visual_override.get("own_all", set()) or feature_id in visual_override.get("competitor_counts", {}) else [],
            "differentiation_status": status,
            "differentiator_eligible": differentiator_eligible,
            "weight": definition["weight"],
            "selected": False,
        })
    highlight_eligible = [
        item for item in feature_matrix
        if item["differentiator_eligible"]
    ]
    highlight_eligible.sort(key=lambda item: (-DIFFERENTIATION_RANK[item["differentiation_status"]], -item["weight"]))
    highlight_selected = highlight_eligible[:2]
    for item in highlight_selected:
        item["selected"] = True

    decision_eligible = [
        item for item in feature_matrix
        if item["own_confirmed_all_children"] and item["differentiation_status"] != "not_applicable"
    ]
    decision_eligible.sort(key=lambda item: (-DIFFERENTIATION_RANK[item["differentiation_status"]], -item["weight"]))
    decision_selected = []
    for item in decision_eligible:
        if item["differentiation_status"] == "category_common":
            continue
        decision_selected.append(item)
        if len(decision_selected) == 2:
            break
    if not decision_selected and decision_eligible:
        decision_selected.append(decision_eligible[0])
    ledger_lookup = {row.get("review_id"): row for row in ledger if row.get("review_id")}
    scenes = build_scene_candidates(analysis, family, ledger_lookup)
    selected_scenes = scenes[:2]
    return {
        "unit_id": unit_id,
        "parent_asin": parent_asin,
        "category": category,
        "family": family,
        "package": package,
        "product_fact_rule": "原Listing/飞书/产品方确认用于证明产品真实具备；评论不是产品事实的唯一来源。",
        "voc_rule": "评论用于判断买家在什么具体任务中重视该事实，以及获得或未获得什么结果。",
        "comparison_rule": "竞品Listing文字、品名/品类和评论库映射用于判断相对覆盖；未匹配Listing不视为竞品没有。",
        "comparison_category": comparison_category,
        "competitor_scope": {
            key: value for key, value in competitor_scope.items() if key != "matched"
        } | {
            "matched_competitors": [f"{item['asin']} {item['brand']}".strip() for item in competitor_scope["matched"]]
        },
        "feature_matrix": feature_matrix,
        "selected_features": [item["feature_id"] for item in decision_selected],
        "highlight_selected_features": [item["feature_id"] for item in highlight_selected],
        "scene_candidates": scenes,
        "selected_scenes": selected_scenes,
        "scene_evidence_status": "available" if selected_scenes else "insufficient_specific_scene_evidence",
        "keyword_tail_status": "evaluated_at_child_asin_level",
    }


def load_search_terms(path: Path | None) -> list[str]:
    if not path or not path.exists():
        return []
    frame = pd.read_csv(path, dtype=str, encoding="gb18030")
    if "搜索查询" not in frame.columns:
        return []
    terms = []
    seen = set()
    relevant = re.compile(
        r"heat shrink|wire connector|ring terminal|spade connector|fork terminal|"
        r"bullet connector|butt connector|crimp terminal|electrical connector",
        re.I,
    )
    for value in frame["搜索查询"].dropna().astype(str):
        term = clean(value).casefold()
        if term and term not in seen and relevant.search(term):
            seen.add(term)
            terms.append(term)
    return terms


def load_core_keywords(path: Path | None) -> dict[str, dict]:
    if not path or not path.exists():
        return {}
    workbook = load_workbook(path, read_only=True, data_only=True)
    if "ASIN对比总表" in workbook.sheetnames and "关键词交叉矩阵" in workbook.sheetnames:
        evidence_sheet = workbook["关键词交叉矩阵"]
        evidence_rows = evidence_sheet.iter_rows(values_only=True)
        evidence_header = [clean(value) for value in next(evidence_rows, [])]
        evidence_pos = {name: index for index, name in enumerate(evidence_header)}
        evidence = {}
        direct_counts = Counter()
        borrowed_sources: dict[str, set[str]] = defaultdict(set)
        for row in evidence_rows:
            asin = clean(row[evidence_pos["ASIN"]])
            term = clean(row[evidence_pos["关键词"]]).casefold()
            if not asin or not term:
                continue
            source_type = clean(row[evidence_pos["广告来源类型"]])
            source_asin = clean(row[evidence_pos["广告来源ASIN"]])
            if source_type == "直接":
                direct_counts[asin] += 1
            elif source_type == "同父体借用" and source_asin:
                borrowed_sources[asin].add(source_asin)
            evidence[(asin, term)] = {
                "source_type": source_type or "卖家精灵市场词",
                "source_asin": source_asin,
                "impressions": float(row[evidence_pos["广告曝光"]] or 0),
                "clicks": float(row[evidence_pos["广告点击"]] or 0),
                "orders": float(row[evidence_pos["广告订单"]] or 0),
                "sales": float(row[evidence_pos["广告销售额"]] or 0),
                "cvr": float(row[evidence_pos["广告CVR"]] or 0),
                "score": float(row[evidence_pos["综合优先分"]] or 0),
                "market_rank": int(row[evidence_pos["卖家精灵排名"]] or 0),
                "traffic_share": float(row[evidence_pos["流量占比"]] or 0),
                "classification": clean(row[evidence_pos["分类"]]),
                "recommended_action": clean(row[evidence_pos["建议动作"]]),
                "attribute_risk": clean(row[evidence_pos["属性风险"]]),
            }

        sheet = workbook["ASIN对比总表"]
        rows = sheet.iter_rows(values_only=True)
        header = [clean(value) for value in next(rows, [])]
        positions = {name: index for index, name in enumerate(header)}
        output = {}
        for row in rows:
            asin = clean(row[positions["ASIN"]])
            if not asin:
                continue
            terms = []
            for rank in range(1, 11):
                term = clean(row[positions[f"建议核心词{rank}"]]).casefold()
                if not term:
                    continue
                metrics = evidence.get((asin, term), {})
                terms.append({"rank": rank, "term": term, **metrics})
            output[asin] = {
                "status": clean(row[positions["原广告数据状态"]]),
                "direct_rows": direct_counts[asin],
                "borrowed_from_asin": ", ".join(sorted(borrowed_sources[asin])),
                "strict_retained_count": int(row[positions["严格审核后保留数"]] or 0),
                "terms": terms,
            }
        return output

    evidence_sheet = workbook["核心词证据"]
    evidence_rows = evidence_sheet.iter_rows(values_only=True)
    evidence_header = [clean(value) for value in next(evidence_rows, [])]
    evidence_pos = {name: index for index, name in enumerate(evidence_header)}
    evidence = {}
    for row in evidence_rows:
        asin = clean(row[evidence_pos["ASIN"]])
        term = clean(row[evidence_pos["核心用户搜索词"]]).casefold()
        if asin and term:
            evidence[(asin, term)] = {
                "rank": int(row[evidence_pos["排名"]] or 0),
                "source_type": clean(row[evidence_pos["来源类型"]]),
                "source_asin": clean(row[evidence_pos["来源ASIN"]]),
                "impressions": float(row[evidence_pos["曝光量"]] or 0),
                "clicks": float(row[evidence_pos["点击"]] or 0),
                "orders": float(row[evidence_pos["广告订单"]] or 0),
                "sales": float(row[evidence_pos["广告销售额"]] or 0),
                "cvr": float(row[evidence_pos["CVR"]] or 0),
                "score": float(row[evidence_pos["综合分"]] or 0),
            }
    sheet = workbook["ASIN核心词"]
    rows = sheet.iter_rows(values_only=True)
    header = [clean(value) for value in next(rows, [])]
    positions = {name: index for index, name in enumerate(header)}
    output = {}
    for row in rows:
        asin = clean(row[positions["ASIN"]])
        terms = []
        for rank in range(1, 11):
            term = clean(row[positions[f"核心用户搜索词{rank}"]]).casefold()
            if not term:
                continue
            metrics = evidence.get((asin, term), {})
            terms.append({"rank": rank, "term": term, **metrics})
        output[asin] = {
            "status": clean(row[positions["广告数据状态"]]),
            "direct_rows": int(row[positions["直接数据行数"]] or 0),
            "borrowed_from_asin": clean(row[positions["借用来源ASIN"]]),
            "terms": terms,
        }
    return output


def load_title_keyword_evidence(path: Path | None) -> tuple[dict[str, dict], list[dict]]:
    if not path or not path.exists():
        return {}, []
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook["113个子ASIN最终文案"]
    rows = sheet.iter_rows(values_only=True)
    header = [clean(value) for value in next(rows, [])]
    positions = {name: index for index, name in enumerate(header)}
    required = [
        "ASIN", "Title", "卖家精灵标题主词", "标题主词ABA排名", "标题主词月搜索量",
        "标题主词月购买量", "标题主词购买率", "卖家精灵数据月", "标题词形判断",
    ]
    missing = [name for name in required if name not in positions]
    if missing:
        raise ValueError(f"Title keyword evidence workbook is missing columns: {', '.join(missing)}")
    records = {}
    for row in rows:
        asin = clean(row[positions["ASIN"]])
        if not asin:
            continue
        records[asin] = {
            "candidate_title": clean(row[positions["Title"]]),
            "main_term": clean(row[positions["卖家精灵标题主词"]]).casefold(),
            "aba_rank": int(row[positions["标题主词ABA排名"]] or 0),
            "monthly_searches": int(row[positions["标题主词月搜索量"]] or 0),
            "monthly_purchases": int(row[positions["标题主词月购买量"]] or 0),
            "purchase_rate": float(row[positions["标题主词购买率"]] or 0),
            "data_month": clean(row[positions["卖家精灵数据月"]]),
            "decision_note": clean(row[positions["标题词形判断"]]),
            "source_file": path.name,
        }
    basis = []
    if "卖家精灵标题关键词依据" in workbook.sheetnames:
        basis_sheet = workbook["卖家精灵标题关键词依据"]
        basis_rows = basis_sheet.iter_rows(values_only=True)
        basis_header = [clean(value) for value in next(basis_rows, [])]
        for row in basis_rows:
            basis.append({basis_header[index]: row[index] for index in range(len(basis_header))})
    return records, basis


def normalized_keyword(value: str) -> str:
    text = value.casefold().replace("+", " ")
    text = re.sub(r"[^a-z0-9#./\-\s]", " ", text)
    text = re.sub(r"\bconnectors\b", "connector", text)
    text = re.sub(r"\bterminals\b", "terminal", text)
    return re.sub(r"\s+", " ", text).strip()


def explicit_keyword_families(term: str) -> set[str]:
    patterns = {
        "ring": r"\bring\b|eyelet|\blug\b",
        "fork": r"\bfork\b|u[- ]?type",
        "spade": r"\bspade\b|female connector|male connector|quick disconnect",
        "bullet": r"\bbullet\b",
        "butt": r"\bbutt\b|\bsplice\b",
        "piggyback": r"piggy\s*back|piggyback",
    }
    return {family for family, pattern in patterns.items() if re.search(pattern, term, re.I)}


def strip_attribute_tokens(term: str) -> str:
    text = re.sub(r"\b(?:red|blue|yellow|yello|yelow|white|pink|green)\b", " ", term, flags=re.I)
    text = re.sub(r"\b\d{1,2}\s*(?:-|to)\s*\d{1,2}(?:\s*(?:awg|gauge))?\b", " ", text, flags=re.I)
    text = re.sub(r"\b\d{1,2}\s*(?:awg|gauge)\b", " ", text, flags=re.I)
    text = re.sub(r"\b\d{2,4}\s*pcs\b", " ", text, flags=re.I)
    text = re.sub(r"(?<!\w)#\d+\b|\b\d+/\d+\b", " ", text, flags=re.I)
    text = re.sub(r"\b(?:8|10)\s+(?=(?:fork|ring)\b)", " ", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" -")


def keyword_awg_specs(term: str) -> tuple[set[str], set[int]]:
    ranges = set()
    range_pattern = re.compile(
        r"\b(\d{1,2})\s*(?:-|to)\s*(\d{1,2})(?:\s*(?:awg|gauge)|\s+(?=spade|ring|fork|bullet|butt|wire|connector|terminal))",
        re.I,
    )
    for first, second in range_pattern.findall(term):
        ranges.add(f"{int(first)}-{int(second)} AWG")
    singles = {int(value) for value in re.findall(r"\b(\d{1,2})\s*(?:awg|gauge)\b", term, re.I)}
    return ranges, singles


def classify_keyword(item: dict, facts: dict) -> dict:
    term = normalized_keyword(item["term"])
    original = item["term"]
    result = {**item, "normalized_term": term, "sanitized_term": term, "eligibility": "eligible_exact", "reason": "Matches the child product and attributes.", "root_cluster": "", "assigned_module": ""}
    if clean(item.get("recommended_action")).startswith("剔除"):
        result.update(eligibility="excluded", reason=clean(item.get("attribute_risk")) or "The strict keyword audit excludes this term.", assigned_module="Excluded")
        return result
    if re.search(r"\bB0[A-Z0-9]{8}\b", original, re.I):
        result.update(eligibility="excluded", reason="Contains an ASIN.", assigned_module="Excluded")
        return result
    if re.search(r"\bwirefy\b|\bteansic\b|\bqibaok\b", term, re.I):
        result.update(eligibility="excluded", reason="Contains a competitor trademark.", assigned_module="Excluded")
        return result
    if "haisstronica" in term:
        result.update(eligibility="brand_redundant", reason="Own brand is already present in Title and should not consume another keyword slot.", assigned_module="Brand already in Title")
        return result
    if re.search(r"\b(?:heat shrink gun|heat gun|crimper|crimping tool|crimp tool)\b", term, re.I):
        result.update(eligibility="excluded", reason="Tool-shopping intent does not describe the connector product.", assigned_module="Excluded")
        return result
    if re.search(r"\b(?:heat shrink tubing|shrink tubing|shrink tube|tubing roll)\b", term, re.I) and not re.search(r"connector|terminal", term, re.I):
        result.update(eligibility="excluded", reason="Tubing-only intent is a different product type.", assigned_module="Excluded")
        return result
    if re.search(r"\bsolder|self solder", term, re.I) and not (
        facts["family"] == "mixed" and "Solder Seal" in facts.get("styles", [])
    ):
        result.update(eligibility="excluded", reason="Solder/seal function does not match this crimp-terminal child.", assigned_module="Excluded")
        return result
    families = explicit_keyword_families(term)
    target_family = facts["family"]
    allowed = {target_family}
    if target_family == "piggyback":
        allowed.add("spade")
    if target_family == "mixed":
        allowed |= {"ring", "fork", "spade", "bullet", "butt", "piggyback"}
    if target_family == "non_insulated":
        allowed |= {"ring", "fork"}
    wrong_families = families - allowed
    if wrong_families:
        result.update(eligibility="excluded", reason=f"Wrong connector family for this child: {', '.join(sorted(wrong_families))}.", assigned_module="Excluded")
        return result

    attribute_mismatch = []
    quantities = {int(value) for value in re.findall(r"\b(\d{2,4})\s*pcs\b", term, re.I)}
    if quantities and facts["quantity"] and facts["quantity"] not in quantities:
        attribute_mismatch.append("quantity")
    color_aliases = {"yello": "Yellow", "yelow": "Yellow"}
    colors = {
        color_aliases.get(value.casefold(), value.capitalize())
        for value in re.findall(r"\b(red|blue|yellow|yello|yelow|white|pink|green)\b", term, re.I)
    }
    if colors and facts["color"] in {"Red", "Blue", "Yellow"} and facts["color"] not in colors:
        attribute_mismatch.append("color")
    term_ranges, term_single_awg = keyword_awg_specs(term)
    if term_ranges and facts["awg"] and facts["awg"] not in term_ranges:
        attribute_mismatch.append("AWG")
    if term_single_awg and facts["awg"]:
        match = re.match(r"(\d{1,2})-(\d{1,2}) AWG", facts["awg"])
        if match:
            high, low = int(match.group(1)), int(match.group(2))
            if any(not low <= value <= high for value in term_single_awg):
                attribute_mismatch.append("AWG")
    term_studs = set(re.findall(r"(?<!\w)#\d+\b|\b\d+/\d+\b", term, re.I))
    fact_stud = facts["stud"].replace(" in", "")
    if term_studs and fact_stud and fact_stud not in term_studs:
        attribute_mismatch.append("stud size")
    bare_studs = {f"#{value}" for value in re.findall(r"\b(8|10)\s+(?=(?:fork|ring)\b)", term, re.I)}
    if bare_studs and fact_stud and fact_stud not in bare_studs:
        attribute_mismatch.append("stud size")
    if "female" in term and facts["gender"] == "Male":
        attribute_mismatch.append("gender")
    if "male" in term and "female" not in term and facts["gender"] == "Female":
        attribute_mismatch.append("gender")
    if attribute_mismatch:
        attribute_mismatch = list(dict.fromkeys(attribute_mismatch))
        sanitized = strip_attribute_tokens(term)
        result.update(
            eligibility="eligible_root_only",
            reason=f"The search produced behavior, but its {', '.join(attribute_mismatch)} does not match this child; only the compatible root is retained.",
            sanitized_term=sanitized,
        )

    if families:
        result["root_cluster"] = f"{target_family}_product_identity"
    elif re.search(r"heat shrink|waterproof|marine", term):
        result["root_cluster"] = "function_or_environment"
    elif re.search(r"wire connector|electrical connector|\bterminal\b", term):
        result["root_cluster"] = "generic_connector_language"
    else:
        result["root_cluster"] = "long_tail_or_other"

    source_type = clean(item.get("source_type"))
    direct = source_type == "直接"
    if result["root_cluster"].endswith("product_identity") and direct and item["rank"] <= 3:
        result["assigned_module"] = "Title"
    elif re.search(r"pcs|awg|gauge|#\d+|\d+/\d+|female|male|red|blue|yellow", term, re.I):
        result["assigned_module"] = "Bullet 1-2"
    elif result["root_cluster"] == "function_or_environment":
        result["assigned_module"] = "Highlights / Bullet 3-4"
    elif result["root_cluster"] == "generic_connector_language":
        result["assigned_module"] = "Description or Search Terms"
    else:
        result["assigned_module"] = "Description or Search Terms"
    return result


def analyze_core_keywords(record: dict | None, facts: dict) -> dict:
    if not record:
        return {"status": "not_provided", "direct_rows": 0, "borrowed_from_asin": "", "title_keyword_basis": "", "terms": []}
    terms = [classify_keyword(item, facts) for item in record["terms"]]
    identity_terms = [
        item for item in terms
        if item["eligibility"] in {"eligible_exact", "eligible_root_only"}
        and item["root_cluster"].endswith("product_identity")
    ]
    direct_identity = [item for item in identity_terms if item.get("source_type") == "直接"]
    title_candidate = max(
        direct_identity,
        key=lambda item: (
            item["eligibility"] == "eligible_exact",
            item.get("orders", 0), item.get("sales", 0), item.get("score", 0), -item["rank"],
        ),
        default=None,
    )
    if not title_candidate and identity_terms:
        title_candidate = min(identity_terms, key=lambda item: (item["eligibility"] != "eligible_exact", item["rank"]))
    title_basis = title_candidate["sanitized_term"] if title_candidate else ""
    for item in identity_terms:
        has_attribute = bool(re.search(r"pcs|awg|gauge|#\d+|\d+/\d+|female|male|red|blue|yellow|yello|pink", item["normalized_term"], re.I))
        if item is title_candidate:
            item["assigned_module"] = "Title" if item.get("source_type") == "直接" else "Title direction only"
        elif has_attribute:
            item["assigned_module"] = "Bullet 1-2"
        else:
            item["assigned_module"] = "Covered by Title root"
    return {
        **{key: record[key] for key in ("status", "direct_rows", "borrowed_from_asin")},
        "family": facts["family"],
        "strict_retained_count": record.get("strict_retained_count", len(terms)),
        "title_keyword_basis": title_basis,
        "terms": terms,
    }


def family_for(category: str) -> str:
    if "裸端子" in category:
        return "non_insulated"
    if "肩背" in category:
        return "piggyback"
    if "混装" in category:
        return "mixed"
    if "圆形" in category:
        return "ring"
    if "叉型" in category:
        return "fork"
    if "子弹头" in category:
        return "bullet"
    if "BHT" in category:
        return "butt"
    if "铲型" in category:
        return "spade"
    return "mixed"


def package_for(category: str) -> str:
    if "盒装" in category or "盒子" in category:
        return "Storage Case"
    if "瓶装" in category:
        return "Bottle Pack"
    return "Refill Pack"


def extract_quantity(name: str, title: str) -> int | None:
    for text in (name, title):
        match = re.search(r"\b(\d{2,4})\s*pcs\b", text, re.I)
        if match:
            return int(match.group(1))
    return None


def extract_color(name: str, title: str) -> str:
    variant_match = re.search(r"-(红|蓝|黄)$", name)
    if variant_match:
        return {"红": "Red", "蓝": "Blue", "黄": "Yellow"}[variant_match.group(1)]
    if re.search(r"3\s*Colors?|Blue Red Yellow", title, re.I):
        return "Mixed Colors"
    if re.search(r"4\s*Colors?", title, re.I):
        return "Four Colors"
    return ""


def extract_awg(name: str, title: str, bullets: str, color: str) -> tuple[str, str]:
    if color in COLOR_AWG:
        mapped = COLOR_AWG[color]
        if mapped.replace(" AWG", "") in f"{title} {bullets}" or re.search(r"AWG\s*" + re.escape(mapped.replace(" AWG", "")), f"{title} {bullets}", re.I):
            return mapped, "verified_from_color_and_current_listing"
    text = f"{title} {bullets}"
    ranges = []
    for first, second in re.findall(r"(?<!\d)(\d{1,2})\s*[-–]\s*(\d{1,2})(?!\d)", text):
        first_num, second_num = int(first), int(second)
        if 8 <= first_num <= 30 and 8 <= second_num <= 30:
            ranges.append((first_num, second_num))
    if not ranges:
        return "", "missing"
    normalized_ranges = {(max(a, b), min(a, b)) for a, b in ranges}
    if (26, 10) in normalized_ranges:
        return "26-10 AWG", "verified_from_current_title"
    if (22, 10) in normalized_ranges or {(22, 16), (16, 14), (12, 10)}.issubset(normalized_ranges):
        return "22-10 AWG", "verified_from_current_title"
    first, second = ranges[0]
    return f"{first}-{second} AWG", "verified_from_current_title"


def extract_stud(name: str, title: str) -> str:
    match = re.search(r"(#\d+|\d+/\d+)\s*(?:\"|in)?", name)
    if not match:
        match = re.search(r"(#\d+|\d+/\d+)\s*(?:\"|in)?", title)
    if not match:
        return ""
    value = match.group(1)
    return value if value.startswith("#") else f"{value} in"


def extract_gender(name: str, title: str, family: str) -> str:
    if family == "piggyback":
        return ""
    if "公母" in name or re.search(r"male\s*(?:&|and|/)?\s*female|female\s*(?:&|and|/)?\s*male", title, re.I):
        return "Male/Female"
    if re.search(r"(?:^|-)母(?:-|热缩|\d)", name) or re.search(r"\bFemale\b", title, re.I):
        return "Female"
    if re.search(r"(?:^|-)公(?:-|热缩|\d)", name) or re.search(r"\bMale\b", title, re.I):
        return "Male"
    return ""


def extract_styles(title: str, bullet1: str) -> tuple[list[str], str]:
    labels = [
        ("Ring", r"\bring\b"), ("Fork", r"\bfork\b"), ("Spade", r"\bspade\b"),
        ("Bullet", r"\bbullet\b"), ("Butt", r"\bbutt\b"), ("Solder Seal", r"solder seal|solder butt"),
    ]
    title_styles = {label for label, pattern in labels if re.search(pattern, title, re.I)}
    bullet_styles = {label for label, pattern in labels if re.search(pattern, bullet1, re.I)}
    status = "consistent" if title_styles == bullet_styles or not title_styles or not bullet_styles else "conflict_title_vs_bullet1"
    return sorted(title_styles | bullet_styles), status


def extract_risk_claims(fields: dict) -> list[str]:
    content = " ".join(clean(fields.get(key)) for key in ["标题", "五点1", "五点2", "五点3", "五点4", "五点5"])
    return [claim for claim, pattern in RISK_CLAIMS.items() if re.search(pattern, content, re.I)]


def extract_certifications(content: str) -> list[str]:
    certifications = []
    patterns = [
        ("RoHS", r"\bRoHS\b"),
        ("CE", r"\bCE\b"),
        ("SGS", r"\bSGS\b"),
        ("ISO 9001", r"\bISO\s*9001(?:\s*:\s*\d{4})?\b"),
    ]
    for label, pattern in patterns:
        if re.search(pattern, content, re.I):
            certifications.append(label)
    return certifications


def parse_facts(task: dict, fields: dict) -> dict:
    title = clean(fields.get("标题"))
    bullets = " ".join(clean(fields.get(f"五点{index}")) for index in range(1, 6))
    family = family_for(task["品类"])
    color = extract_color(task["品名"], title)
    awg, awg_status = extract_awg(task["品名"], title, bullets, color)
    styles, style_status = extract_styles(title, clean(fields.get("五点1"))) if family == "mixed" else ([], "not_applicable")
    package = package_for(task["品类"])
    stud_title_source = "" if package == "Storage Case" else title
    current_content = f"{title} {bullets}"
    is_heat_shrink = family != "non_insulated"
    return {
        "family": family,
        "package": package,
        "quantity": extract_quantity(task["品名"], title),
        "color": color,
        "awg": awg,
        "awg_status": awg_status,
        "stud": extract_stud(task["品名"], stud_title_source) if family in {"ring", "fork"} else "",
        "gender": extract_gender(task["品名"], title, family) if family in {"spade", "bullet"} else "",
        "styles": styles,
        "style_status": style_status,
        "risk_claims_in_current_listing": extract_risk_claims(fields),
        "confirmed_ip67": is_heat_shrink,
        "confirmed_marine_grade": is_heat_shrink,
        "confirmed_shrink_ratio": "3:1" if is_heat_shrink else "",
        "confirmed_tinned_copper": bool(re.search(r"tinned|tin-plated|tin plated", current_content, re.I)) or is_heat_shrink,
        "confirmed_brazed_seam": True,
        "confirmed_compliance": extract_certifications(current_content),
        "confirmation_source": "product_owner_confirmation_2026-07-23",
        "current_title": title,
        "current_bullets": [clean(fields.get(f"五点{index}")) for index in range(1, 6)],
        "feishu_rating": clean(fields.get("评分")),
        "feishu_review_count": clean(fields.get("评论数")),
        "record_id": clean(fields.get("record_id")),
    }


def fit_title(parts: list[str], family: str) -> str:
    title = ", ".join(part for part in parts if part)
    replacements = [
        ("Heat Shrink Ring Terminal Pack", "Heat Shrink Ring Pack"),
        ("Heat Shrink Fork Terminal Pack", "Heat Shrink Fork Pack"),
        ("Heat Shrink Spade Connector Pack", "Heat Shrink Spade Pack"),
        ("Heat Shrink Bullet Connector Pack", "Heat Shrink Bullet Pack"),
        ("Heat Shrink Butt Connector Pack", "Heat Shrink Butt Pack"),
        ("Heat Shrink Piggyback Spade Kit", "Heat Shrink Piggyback Kit"),
        ("Non-Insulated Terminal Kit", "Non-Insulated Terminals Kit"),
    ]
    for old, new in replacements:
        if len(title) <= 75:
            break
        title = title.replace(old, new)
    if len(title) > 75 and parts[-1] in {"Red", "Blue", "Yellow", "Mixed Colors", "Four Colors"}:
        parts = parts[:-1]
        title = ", ".join(part for part in parts if part)
        for old, new in replacements:
            if len(title) <= 75:
                break
            title = title.replace(old, new)
    if len(title) > 75 and "Male/Female" in title:
        title = title.replace(", Male/Female", ", M/F")
    if len(title) > 75:
        title = title.replace(" Wire Connector Kit", " Connector Kit")
    if len(title) > 75:
        raise ValueError(f"Title cannot be compressed to 75 chars: {title}")
    return title


def build_title(facts: dict, keyword_analysis: dict | None = None) -> str:
    qty = f"{facts['quantity']}PCS" if facts["quantity"] else ""
    family = facts["family"]
    package = facts["package"]
    gender_in_identity = False
    if family == "ring":
        identity = "Heat Shrink Ring Terminals"
    elif family == "fork":
        identity = "Heat Shrink Fork Terminals"
    elif family == "spade":
        gender = facts["gender"] if facts["gender"] in {"Male", "Female"} else ""
        identity = f"Heat Shrink {gender} Spade Connectors".replace("  ", " ")
        gender_in_identity = bool(gender)
    elif family == "bullet":
        gender = facts["gender"] if facts["gender"] in {"Male", "Female"} else ""
        identity = f"Heat Shrink {gender} Bullet Connectors".replace("  ", " ")
        gender_in_identity = bool(gender)
    elif family == "butt":
        identity = "Heat Shrink Butt Connectors"
    elif family == "piggyback":
        identity = "Heat Shrink Piggyback Spades"
    elif family == "non_insulated":
        identity = "Non-Insulated Terminal Assortment"
    else:
        identity = "Heat Shrink Wire Connector Kit"
    parts = [f"haisstronica {qty} {identity}".replace("  ", " ").strip(), facts["awg"]]
    if facts["stud"]:
        parts.append(facts["stud"])
    if facts["gender"] and not gender_in_identity:
        parts.append(facts["gender"])
    if facts["color"] and facts["color"] not in {"Mixed Colors", "Four Colors"}:
        parts.append(facts["color"])
    return fit_title(parts, family)


def apply_title_keyword_evidence(facts: dict, fallback_title: str, evidence: dict | None) -> tuple[str, dict]:
    if not evidence or not evidence.get("candidate_title"):
        return fallback_title, {
            "status": "fallback_generator_title",
            "candidate_title": "",
            "final_title": fallback_title,
            "corrections": [],
        }
    candidate = clean(evidence["candidate_title"])
    title = candidate
    corrections = []
    family = facts["family"]
    qty = f"{facts['quantity']}PCS" if facts["quantity"] else ""
    awg = facts["awg"]

    if family == "piggyback":
        base = f"haisstronica {qty} {awg} Heat Shrink Piggyback Spade Connectors".replace("  ", " ")
        color = facts["color"] if facts["color"] in {"Red", "Blue", "Yellow"} else ""
        title = f"{base}, {color}" if color and len(f"{base}, {color}") <= 75 else base
        if title != candidate:
            corrections.append("统一采用卖家精灵验证词形 Piggyback Spade Connectors，并按75字符决定是否保留颜色")

    if family == "non_insulated":
        title = f"haisstronica {qty} {awg} Non-Insulated Ring and Fork Terminals".replace("  ", " ")
        corrections.append("保留准确产品身份 Ring and Fork Terminals；泛词 non insulated wire connectors 转入非Title模块")

    if family == "mixed" and facts.get("style_status") != "consistent":
        stripped = re.sub(
            r",?\s*(?:(?:\d+\s+Colors?)|(?:Red|Blue|Yellow))\s+\d+\s+Sizes?$",
            "",
            title,
            flags=re.I,
        ).strip(" ,")
        if stripped != title:
            title = stripped
            corrections.append("BOM冲突未解决，移除未经确认的颜色数和尺寸数")

    if len(title) > 75:
        without_color = re.sub(r",\s*(?:Red|Blue|Yellow)$", "", title, flags=re.I)
        if len(without_color) <= 75:
            title = without_color
            corrections.append("为满足75字符移除末尾颜色，颜色仍由变体与结构化属性承载")
    if len(title) > 75:
        raise ValueError(f"SellerSprite-calibrated title exceeds 75 characters: {title}")
    return title, {
        "status": "seller_sprite_title_evidence_applied",
        "candidate_title": candidate,
        "final_title": title,
        "corrections": corrections,
        **{key: value for key, value in evidence.items() if key != "candidate_title"},
    }


def keyword_content_tokens(value: str) -> set[str]:
    stop = {
        "a", "an", "and", "for", "in", "of", "the", "to", "with",
        "connector", "connectors", "terminal", "terminals", "wire", "wires",
        "heat", "shrink", "kit", "pack", "pcs",
    }
    return {
        token for token in normalized_keyword(value).split()
        if token not in stop and not token.isdigit()
    }


def build_value_candidates(facts: dict, fields: dict, selected_feature_ids: list[str]) -> list[dict]:
    current_text = " ".join([
        clean(fields.get("标题")),
        *(clean(fields.get(f"五点{index}")) for index in range(1, 6)),
    ])
    candidates = []
    if re.search(r"color[- ]coded", current_text, re.I):
        candidates.append({
            "phrase": "Color-Coded for Easy Identification",
            "type": "value_phrase",
            "phrase_class": "value_benefit",
            "status": "product_fact_and_buyer_value",
            "phrase_source": "US listing and US review language",
            "source_text": "Color-coded for easy identification of wire gauge",
            "normalization_type": "capitalization and punctuation only",
            "us_expression_status": "attested_us_market_expression",
            "evidence_refs": [facts["confirmation_source"], "US review: color-coded for easy identification of wire gauge"],
        })
    if "visual_inspection" not in selected_feature_ids and re.search(r"visual inspection|see easily|translucent", current_text, re.I):
        candidates.append({
            "phrase": "Easy Visual Inspection",
            "type": "value_phrase",
            "phrase_class": "value_benefit",
            "status": "product_fact_and_buyer_value",
            "phrase_source": "US listing and US review language",
            "source_text": "clear tubing enables quick visual inspection; you can see easily if you're getting a good connection",
            "normalization_type": "minimal adjective normalization",
            "us_expression_status": "attested_us_market_expression",
            "evidence_refs": [facts["confirmation_source"], "US listing: quick visual inspection"],
        })
    if facts["package"] == "Storage Case" and not set(selected_feature_ids) & {"removable_bins", "refillable_case", "separated_compartments"}:
        candidates.append({
            "phrase": "Easy Storage and Organization",
            "type": "value_phrase",
            "phrase_class": "value_benefit",
            "status": "buyer_value",
            "phrase_source": "US review language",
            "source_text": "easy storage and organization",
            "normalization_type": "capitalization only",
            "us_expression_status": "attested_us_buyer_expression",
            "evidence_refs": ["US review: easy storage and organization"],
        })
    return candidates


def search_phrase_is_frontend_natural(term: str) -> bool:
    return bool(re.fullmatch(
        r"(?:quick[- ]disconnects?|(?:marine|automotive|boat|trailer|rv|car audio|speaker) wiring)",
        term.strip(),
        re.I,
    ))


def keyword_tail_candidate(keyword_analysis: dict, title: str, existing_phrases: list[str]) -> dict | None:
    visible = " ".join([title, *existing_phrases])
    visible_norm = normalized_keyword(visible)
    visible_tokens = set(visible_norm.split())
    for item in keyword_analysis.get("terms", []):
        if item["eligibility"] != "eligible_exact":
            continue
        if not item.get("seller_sprite_verified") or not isinstance(item.get("aba_rank"), (int, float)) or item.get("aba_rank") <= 0:
            continue
        term = clean(item["term"]).casefold()
        if item["root_cluster"] == "generic_connector_language":
            continue
        if term in visible_norm:
            continue
        content_tokens = keyword_content_tokens(term)
        if not content_tokens or content_tokens <= visible_tokens:
            continue
        if re.search(r"\bwaterproof\b", term, re.I):
            continue
        if re.search(r"\bkits?\b|assortment", term, re.I):
            continue
        if not search_phrase_is_frontend_natural(term):
            continue
        title_owned = re.compile(r"\b(?:heat|shrink|wire|connector|connectors|terminal|terminals|ring|fork|spade|bullet|butt|piggyback|awg|pcs)\b", re.I)
        if title_owned.search(term):
            continue
        phrase = " ".join(token.capitalize() for token in term.split())
        phrase = re.sub(r"\bQuick Disconnects\b", "Quick-Disconnects", phrase, flags=re.I)
        phrase = re.sub(r"\bQuick Disconnect\b", "Quick-Disconnect", phrase, flags=re.I)
        return {
            "phrase": phrase,
            "type": "keyword_tail",
            "phrase_class": "traffic_term",
            "status": item.get("classification") or item.get("source_type") or "strict_core_keyword",
            "phrase_source": "target ASIN SellerSprite traffic keyword",
            "source_text": item["term"],
            "normalization_type": "capitalization and standard hyphenation only",
            "us_expression_status": "real_us_search_query_frontend_readable",
            "evidence_refs": [
                f"keyword:{item['term']}",
                f"source:{item.get('source_type') or 'market'}",
                f"source_asin:{item.get('source_asin') or 'self_or_market'}",
            ],
            "keyword": item["term"],
            "aba_rank": item["aba_rank"],
            "traffic_source_status": item.get("traffic_source_status") or "target_asin_exact",
        }
    return None


def matching_listing_source(fields: dict, pattern: str) -> str:
    for key in ("标题", "五点1", "五点2", "五点3", "五点4", "五点5"):
        value = clean(fields.get(key))
        if value and re.search(pattern, value, re.I):
            return value
    return ""


def build_asin_differentiator_candidates(facts: dict, fields: dict, title: str) -> list[dict]:
    candidates = []

    def add(
        phrase: str,
        status: str,
        source_text: str,
        normalization_type: str,
        evidence_refs: list[str],
    ) -> None:
        if not source_text:
            return
        candidates.append({
            "phrase": phrase,
            "type": "asin_differentiator",
            "phrase_class": "differentiated_selling_point",
            "status": status,
            "phrase_source": "current US listing and confirmed product configuration",
            "source_text": source_text,
            "normalization_type": normalization_type,
            "us_expression_status": "source_anchored_us_product_phrase",
            "evidence_refs": evidence_refs,
            "differentiation_basis": status,
        })

    if facts["family"] == "piggyback":
        source = matching_listing_source(fields, r"splits? and connects? 3 ways|connect(?:s|ion).{0,20}3 ways")
        add(
            "3-Way Tap Connections",
            "product_function_differentiator",
            source,
            "listing function compressed to standard US wiring terminology",
            [facts["confirmation_source"], "current_listing:three_way_connection"],
        )

    if facts["family"] == "non_insulated":
        source = matching_listing_source(fields, r"built[ -]?in separator")
        add(
            "Built-In Wire Separator",
            "product_structure_advantage",
            source,
            "minimal grammar and capitalization normalization",
            [facts["confirmation_source"], "current_listing:built_in_separator"],
        )

    marking_source = matching_listing_source(fields, r"printed with a size marking|size marking")
    add(
        "Size Markings on Each Sleeve",
        "child_specific_selection_advantage",
        marking_source,
        "listing wording normalized to a concise US product phrase",
        [facts["confirmation_source"], "current_listing:size_marking"],
    )

    styles = set(facts.get("styles") or [])
    if "Solder Seal" in styles:
        source = matching_listing_source(fields, r"solder seal wire connectors?")
        add(
            "Solder Seal Connectors Included",
            "configuration_differentiator",
            source,
            "exact product type plus package-content qualifier",
            [facts["confirmation_source"], "current_listing:solder_seal_included"],
        )
    elif "Bullet" in styles and len(styles) >= 5:
        source = matching_listing_source(fields, r"includes?.{0,80}bullet|ring.{0,80}bullet.{0,80}butt")
        add(
            "Bullet Connectors Included",
            "configuration_differentiator",
            source,
            "exact product type plus package-content qualifier",
            [facts["confirmation_source"], "current_listing:bullet_included"],
        )

    title_norm = normalized_keyword(title)
    return [
        item for item in candidates
        if normalized_keyword(item["phrase"]) not in title_norm
    ]


def build_key_feature_fallbacks(facts: dict, fields: dict, title: str) -> list[dict]:
    candidates = []

    def add(phrase: str, status: str, source_text: str, source: str, ref: str) -> None:
        if normalized_keyword(phrase) in normalized_keyword(title):
            return
        candidates.append({
            "phrase": phrase,
            "type": "key_product_feature",
            "phrase_class": "key_product_feature",
            "status": status,
            "phrase_source": source,
            "source_text": source_text,
            "normalization_type": "standard US technical noun phrase from confirmed facts",
            "us_expression_status": "source_anchored_us_product_phrase",
            "evidence_refs": [facts["confirmation_source"], ref],
            "differentiation_basis": "not_claimed_as_differentiator",
        })

    source = matching_listing_source(fields, r"3\s*:\s*1.{0,160}(?:adhesive|hot melt)|(?:adhesive|hot melt).{0,160}3\s*:\s*1")
    if source:
        add(
            "Adhesive-Lined 3:1 Tubing",
            "common_or_unverified_product_feature",
            source,
            "current US listing",
            "current_listing:adhesive_lined_3_to_1",
        )
    elif facts.get("confirmed_shrink_ratio"):
        add(
            "3:1 Shrink Ratio",
            "confirmed_common_product_feature",
            "3:1 heat shrink",
            "confirmed product specification",
            "product_confirmation:3_to_1",
        )
    if facts.get("confirmed_brazed_seam"):
        add(
            "Brazed-Seam Barrels",
            "confirmed_common_product_feature",
            "brazed-seam barrel",
            "confirmed product specification and US electrical terminology",
            "product_confirmation:brazed_seam",
        )
    if facts.get("confirmed_ip67"):
        add(
            "IP67 Rated",
            "confirmed_common_product_feature",
            "IP67 rated",
            "confirmed product rating",
            "product_confirmation:ip67",
        )
    if facts.get("confirmed_tinned_copper"):
        add(
            "Tinned Copper Contacts",
            "confirmed_common_product_feature",
            "tinned copper contacts",
            "confirmed product specification and US electrical terminology",
            "product_confirmation:tinned_copper",
        )
    return candidates


def build_key_feature_fallback(facts: dict, fields: dict, title: str) -> dict | None:
    candidates = build_key_feature_fallbacks(facts, fields, title)
    return candidates[0] if candidates else None


def build_highlights(
    facts: dict,
    fields: dict,
    strategy: dict,
    keyword_analysis: dict | None = None,
    title: str = "",
) -> tuple[list[str], list[dict]]:
    matrix = {item["feature_id"]: item for item in strategy["feature_matrix"]}
    confirmed_ids = []
    for feature_id in HIGHLIGHT_FEATURES:
        confirmed, _ = own_feature_confirmed(feature_id, facts, fields)
        if confirmed or matrix.get(feature_id, {}).get("own_confirmed_all_children"):
            confirmed_ids.append(feature_id)

    configured_leads = strategy.get("highlight_selected_features", strategy.get("selected_features", []))
    lead_ids = [feature_id for feature_id in configured_leads if feature_id in confirmed_ids]

    candidates = build_asin_differentiator_candidates(facts, fields, title)
    for feature_id in lead_ids:
        definition = HIGHLIGHT_FEATURES[feature_id]
        candidates.append({
            "phrase": definition["phrase"],
            "type": "differentiator",
            "phrase_class": "differentiated_selling_point",
            "feature_id": feature_id,
            "status": matrix[feature_id]["differentiation_status"],
            "differentiation_basis": matrix[feature_id]["differentiation_status"],
            "phrase_source": definition["phrase_source"],
            "source_text": definition["source_text"],
            "normalization_type": definition["normalization_type"],
            "us_expression_status": "attested_or_standard_us_market_expression",
            "evidence_refs": [
                facts["confirmation_source"],
                *matrix[feature_id]["competitor_examples"],
                *matrix[feature_id].get("visual_evidence_refs", []),
            ],
        })
    for scene in strategy["selected_scenes"]:
        candidates.append({
            "phrase": scene["phrase"],
            "type": "specific_scene",
            "phrase_class": "specific_scenario",
            "scene_id": scene["scene_id"],
            "status": scene["evidence_scope"],
            "phrase_source": scene["phrase_source"],
            "source_text": scene["source_text"],
            "normalization_type": scene["normalization_type"],
            "us_expression_status": scene["us_expression_status"],
            "evidence_refs": scene["review_ids"],
        })
    value_candidates = build_value_candidates(facts, fields, lead_ids)[:1]
    candidates.extend(value_candidates)
    if len({item["phrase"] for item in candidates}) < 2:
        for fallback_feature in build_key_feature_fallbacks(facts, fields, title):
            if fallback_feature["phrase"] in {item["phrase"] for item in candidates}:
                continue
            candidates.append(fallback_feature)
            if len({item["phrase"] for item in candidates}) >= 2:
                break

    selected = []
    for item in candidates:
        if item["phrase"] in {entry["phrase"] for entry in selected}:
            continue
        proposed = ", ".join([*(entry["phrase"] for entry in selected), item["phrase"]])
        if len(proposed) <= 125:
            selected.append(item)
    keyword_tail = keyword_tail_candidate(keyword_analysis or {}, title, [item["phrase"] for item in selected])
    if keyword_tail:
        proposed = ", ".join([*(entry["phrase"] for entry in selected), keyword_tail["phrase"]])
        if len(proposed) <= 125:
            selected.append(keyword_tail)
    if not selected:
        raise ValueError(f"Highlights need at least one evidence-backed decision unit for {facts['current_title']}")
    return [item["phrase"] for item in selected], selected


def validate_highlights_alignment(title: str, phrases: list[str], evidence: list[dict]) -> dict:
    errors = []
    warnings = []
    text = ", ".join(phrases)
    if len(text) > 125:
        errors.append("Highlights exceed 125 characters")
    classes = [item.get("phrase_class") for item in evidence]
    traffic_positions = [index for index, value in enumerate(classes) if value == "traffic_term"]
    if traffic_positions:
        last_non_traffic = max((index for index, value in enumerate(classes) if value != "traffic_term"), default=-1)
        if min(traffic_positions) < last_non_traffic:
            errors.append("Traffic terms must remain at the end of Highlights")
    first_75_items = []
    offset = 0
    for phrase, item in zip(phrases, evidence):
        start = text.casefold().find(phrase.casefold(), offset)
        if start < 0:
            start = offset
        offset = start + len(phrase)
        if start < 75:
            first_75_items.append(item)
    if first_75_items and all(item.get("phrase_class") == "traffic_term" for item in first_75_items):
        errors.append("The first 75 Highlight characters cannot be traffic-only")
    title_norm = normalized_keyword(title)
    forbidden_invented = {
        "quick-find size selection",
        "color-coded wire ranges",
        "visible connection check",
        "quick-disconnect servicing",
    }
    identity_phrases = [
        "heat shrink", "ring terminal", "fork terminal", "spade connector",
        "bullet connector", "butt connector", "wire connector", "piggyback spade",
    ]
    for phrase, item in zip(phrases, evidence):
        phrase_norm = normalized_keyword(phrase)
        phrase_class = item.get("phrase_class")
        if phrase.casefold() in forbidden_invented:
            errors.append(f"Invented or nonstandard phrase is forbidden: {phrase}")
        if phrase_norm and phrase_norm in title_norm:
            errors.append(f"Highlights repeat Title-owned information: {phrase}")
        title_tokens = set(title_norm.split())
        phrase_tokens = set(phrase_norm.split())
        if phrase_class != "traffic_term" and not (phrase_tokens - title_tokens):
            for identity in identity_phrases:
                if identity in title_norm and identity in phrase_norm:
                    errors.append(f"Highlights repeat Title product identity: {phrase}")
                    break
        if phrase_class in {"differentiated_selling_point", "specific_scenario", "key_product_feature", "value_benefit"}:
            for field in ("phrase_source", "source_text", "normalization_type", "us_expression_status"):
                if not clean(item.get(field)):
                    errors.append(f"Missing US-language provenance {field}: {phrase}")
        if phrase_class == "traffic_term":
            allowed_search_sources = {
                "target ASIN SellerSprite traffic keyword",
                "same-parent SellerSprite traffic keyword, attribute-matched",
                "parent-family SellerSprite core traffic keyword",
            }
            if item.get("phrase_source") not in allowed_search_sources:
                errors.append(f"Traffic term lacks an approved ASIN-level search source: {phrase}")
            if item.get("traffic_source_status") not in {None, "", "target_asin_exact", "parent_shared_revalidated"}:
                errors.append(f"Traffic term has an unqualified source status: {phrase}")
            if not isinstance(item.get("aba_rank"), (int, float)) or item.get("aba_rank") <= 0:
                errors.append(f"Traffic term lacks a valid ABA rank: {phrase}")
            source = clean(item.get("source_text")).casefold().replace("-", " ")
            rendered = phrase.casefold().replace("-", " ")
            if source != rendered:
                errors.append(f"Traffic term was semantically rewritten: {phrase}")
        word_count = len(re.findall(r"[A-Za-z0-9:]+(?:-[A-Za-z0-9]+)?", phrase))
        if word_count > 6:
            warnings.append(f"Phrase may be too long for a Highlight atom: {phrase}")
    return {"passed": not errors, "errors": errors, "warnings": warnings}


def exact_contents(facts: dict) -> str:
    qty = f"{facts['quantity']}" if facts["quantity"] else "the listed quantity of"
    awg = facts["awg"] or "the listed wire range"
    color = f" {facts['color'].lower()}" if facts["color"] and facts["color"] not in {"Mixed Colors", "Four Colors"} else ""
    package = facts["package"].lower()
    family = facts["family"]
    if family == "ring":
        selection = f" and {facts['stud']} studs" if facts["stud"] else ""
        return f"EXACT VARIATION: Includes {qty}{color} heat shrink ring terminals for {awg}{selection} in a {package}. Quantity, wire range, and stud size vary by ASIN, so confirm the selected variation before ordering."
    if family == "fork":
        selection = f" and {facts['stud']} studs" if facts["stud"] else ""
        return f"EXACT VARIATION: Includes {qty}{color} heat shrink fork terminals for {awg}{selection} in a {package}. Confirm the selected wire range and stud size before ordering."
    if family == "spade":
        gender = f" {facts['gender'].lower()}" if facts["gender"] else ""
        return f"EXACT VARIATION: Includes {qty}{color}{gender} heat shrink spade connectors for {awg} in a {package}. Quantity, gender, and wire range vary by ASIN; check the selected variation."
    if family == "bullet":
        gender = f" {facts['gender'].lower()}" if facts["gender"] else ""
        return f"EXACT VARIATION: Includes {qty}{color}{gender} heat shrink bullet connectors for {awg} in a {package}. Confirm the selected quantity, wire range, and mating format before ordering."
    if family == "butt":
        return f"EXACT VARIATION: Includes {qty}{color} heat shrink butt connectors for {awg} in a {package}. This is an inline splice format; confirm the selected wire range and quantity before ordering."
    if family == "piggyback":
        return f"EXACT VARIATION: Includes {qty}{color} heat shrink piggyback spade connectors for {awg} in a {package}. Confirm the selected wire range, quantity, and mating dimensions before ordering."
    if family == "non_insulated":
        return f"EXACT VARIATION: Includes {qty} non-insulated ring and fork terminals for {awg} in an organized storage case. Check the variation chart for the exact terminal sizes and counts."
    styles = ", ".join(facts["styles"])
    if facts["style_status"] == "consistent" and styles:
        style_text = f" with {styles} styles"
    else:
        style_text = " with assorted terminal styles"
    return f"EXACT VARIATION: Includes {qty} heat shrink wire connectors for {awg}{style_text} in an organized storage case. Connector styles and counts vary by ASIN; confirm the variation chart and package image."


def normalize_bullet(text: str) -> str:
    text = re.sub(r"\.\s+", "; ", clean(text))
    return re.sub(r"[.!?;:]+$", "", text).strip()


def compact_contents(facts: dict) -> str:
    qty = facts["quantity"] or "Listed quantity"
    color = facts["color"].casefold() if facts["color"] in {"Red", "Blue", "Yellow"} else "assorted"
    awg = facts["awg"] or "listed wire range"
    package = facts["package"].casefold()
    family = facts["family"]
    if family == "ring":
        return f"WHAT IS INCLUDED: {qty} {color} heat shrink ring terminals for {awg} wire and {facts['stud'] or 'the listed stud size'} in a {package}; confirm quantity, wire range, and stud size"
    if family == "fork":
        return f"WHAT IS INCLUDED: {qty} {color} heat shrink fork terminals for {awg} wire and {facts['stud'] or 'the listed stud size'} in a {package}; confirm quantity, wire range, and stud size"
    if family == "spade":
        gender = facts["gender"].casefold() if facts["gender"] else "listed"
        return f"WHAT IS INCLUDED: {qty} {color} {gender} heat shrink spade connectors for {awg} wire in a {package}; confirm quantity, gender, wire range, and mating size"
    if family == "bullet":
        gender = facts["gender"].casefold() if facts["gender"] else "listed"
        return f"WHAT IS INCLUDED: {qty} {color} {gender} heat shrink bullet connectors for {awg} wire in a {package}; confirm quantity, wire range, and mating format"
    if family == "butt":
        return f"WHAT IS INCLUDED: {qty} {color} heat shrink butt connectors for {awg} wire in a {package}; confirm quantity and wire range for both conductors"
    if family == "piggyback":
        return f"WHAT IS INCLUDED: {qty} {color} heat shrink piggyback spade connectors for {awg} wire in a {package}; confirm quantity, wire range, and mating dimensions"
    if family == "non_insulated":
        return f"WHAT IS INCLUDED: {qty} non-insulated ring and fork terminals for {awg} wire in a storage case; confirm the exact terminal sizes and counts in the variation chart"
    return f"WHAT IS INCLUDED: {qty} heat shrink wire connectors for {awg} wire in a storage case; connector styles and counts vary, so confirm the variation chart and package image"


def build_bullets(facts: dict, highlight_strategy: dict) -> list[str]:
    family = facts["family"]
    selected_features = highlight_strategy.get("selected_features", [])
    selected_scenes = [item["phrase"] for item in highlight_strategy.get("selected_scenes", [])[:2]]

    if "removable_bins" in selected_features:
        bullet1 = "REMOVABLE STORAGE BINS: Lift out the sizes needed for the job and return each bin to the case after use; the compartment layout supports bench work, toolbox restocking, and inventory checks"
    elif "visual_inspection" in selected_features:
        bullet1 = "CRIMP AREA VISIBILITY: Translucent tubing keeps the wire entry and barrel area visible during setup; inspect conductor position before heating and check the recovered tubing before service"
    elif "brazed_seam" in selected_features:
        bullet1 = "CRIMPING INTERFACE: Brazed-seam barrels and tinned copper contacts form the metal connection point; use a compatible crimping die and perform a light pull check after crimping"
    elif family == "non_insulated":
        bullet1 = "MATCH, CRIMP, AND INSULATE: Select the terminal by wire range and hardware size, crimp with a compatible die, then add the insulation and environmental protection required by the installation"
    else:
        bullet1 = "CRIMP AND SEAL WORKFLOW: Match the connector to the wire, crimp the metal barrel with a compatible die, then recover the 3:1 tubing evenly with a heat gun; inspect the finished seal before service"

    if family == "non_insulated":
        bullet2 = "MATERIAL AND STRUCTURE: Tinned copper contacts and brazed-seam barrels form the crimping interface; verify the finished barrel and add the insulation method required for the project"
    elif "brazed_seam" in selected_features:
        bullet2 = "HEAT-SHRINK SEAL: The 3:1 tubing recovers around the wire when heated evenly with a heat gun; the connector is IP67 rated when installed according to instructions"
    else:
        bullet2 = "CONNECTION STRUCTURE: Tinned copper contacts and brazed-seam barrels form the crimping interface; the 3:1 tubing is IP67 rated when installed according to instructions"
    certifications = ", ".join(facts["confirmed_compliance"])
    if certifications:
        bullet2 += f"; Certifications: {certifications}"

    if family in {"ring", "fork"}:
        bullet3 = "FIT AND COMPATIBILITY: Match the listed AWG range and stud size to the wire and fastening point; color helps identify the size family but does not replace checking the printed range and hardware dimensions"
    elif family in {"spade", "bullet", "piggyback"}:
        bullet3 = "FIT AND COMPATIBILITY: Confirm the wire range, connector format, and mating dimensions before purchase; a quick-disconnect shape does not guarantee fit with every tab, receptacle, or terminal block"
    elif family == "butt":
        bullet3 = "WIRE RANGE MATCH: Use the listed AWG range for both conductors and compare the stripped length with the metal barrel; insert each wire fully before crimping without loose strands outside the barrel"
    elif family == "non_insulated":
        bullet3 = "WIRE AND HARDWARE MATCH: Select by AWG range, stud or fork size, and connection point; confirm the crimper die and finished insulation plan before installation"
    else:
        bullet3 = "STYLE AND SIZE SELECTION: Choose the connector geometry first, then match the AWG range, stud or mating size, and quantity to the job; confirm the variation chart instead of selecting by color alone"

    if selected_scenes:
        scene_text = " and ".join(scene.casefold() for scene in selected_scenes)
        bullet4 = f"WIRING APPLICATIONS: Use the selected connector for {scene_text} when its wire range, hardware size, and connection format match the application"
    else:
        bullet4 = "WIRING APPLICATIONS: Use the selected connector for automotive, trailer, boat, equipment, or workbench wiring only when its wire range and connection dimensions match the application"

    bullet5 = compact_contents(facts)
    return [normalize_bullet(item) for item in [bullet1, bullet2, bullet3, bullet4, bullet5]]


def build_description(facts: dict, keyword_analysis: dict, highlight_strategy: dict) -> str:
    family_identity = {
        "ring": "heat shrink ring terminals",
        "fork": "heat shrink fork terminals",
        "spade": "heat shrink spade connectors",
        "bullet": "heat shrink bullet connectors",
        "butt": "heat shrink butt connectors",
        "piggyback": "heat shrink piggyback spade connectors",
        "mixed": "heat shrink wire connectors",
        "non_insulated": "non-insulated wire terminals",
    }[facts["family"]]
    qty = facts["quantity"] or "the listed quantity of"
    selections = [facts["awg"], facts["stud"], facts["gender"], facts["color"] if facts["color"] in {"Red", "Blue", "Yellow"} else ""]
    selection_text = ", ".join(value for value in selections if value)
    scenes = [item["phrase"].casefold() for item in highlight_strategy.get("selected_scenes", [])[:2]]
    scene_text = " and ".join(scenes) if scenes else "automotive, trailer, boat, equipment, and workbench wiring"
    package_text = "an organized storage case" if facts["package"] == "Storage Case" else "a compact retail pack"
    if facts["family"] == "non_insulated":
        return (
            f"<p>This variation includes {qty} {family_identity} for {selection_text} in {package_text}. It is intended for wiring tasks where the terminal shape, wire range, and fastening point can be checked before installation. Use the variation name and package chart to confirm the exact ring or fork sizes supplied.</p>"
            f"<p>Choose the terminal by conductor size and hardware dimensions rather than by appearance alone. The wire should fit the listed AWG range, while the ring opening or fork width must match the stud, screw, or terminal block used in the finished connection. A correct dimensional match helps the terminal sit flat without forcing the hardware.</p>"
            f"<p>Tinned copper contacts and brazed-seam barrels form the metal crimping interface. Strip the conductor to the barrel length, insert the wire fully, and use a compatible crimping die. Inspect the finished barrel and perform a light pull check before the connection is placed into service.</p>"
            f"<p>These non-insulated terminals require the insulation and environmental protection specified for the project. Plan the heat shrink tubing, sleeve, boot, enclosure, or other protection before installation, and verify the electrical limits and local requirements for the completed assembly.</p>"
            f"<p>Use this assortment for {scene_text} only when the selected terminal dimensions match the application. Keep unused terminals in their labeled compartments, and review the exact quantity and size breakdown before ordering because contents vary by ASIN.</p>"
        )
    return (
        f"<p>This variation includes {qty} {family_identity} for {selection_text} in {package_text}. It is designed for wiring work where the connector type, wire gauge, and hardware or mating dimensions can be confirmed before installation. Review the selected variation carefully because quantity, color, stud size, gender, and connector mix can differ by ASIN.</p>"
        f"<p>Start with the connection geometry required by the job, then match the listed AWG range to the conductor. Ring and fork terminals must also match the fastening stud; spade, bullet, and piggyback styles must match the mating tab or receptacle; butt connectors must match both wires. Color is a useful size cue, but the printed wire range and dimensions remain the final selection check.</p>"
        f"<p>Tinned copper contacts and brazed-seam barrels form the metal crimping interface. Strip the wire to the barrel length, insert the conductor fully, and crimp with a compatible die. Inspect the barrel and perform a light pull check before heating so a loose wire, exposed strand, or incomplete insertion can be corrected before the tubing recovers.</p>"
        f"<p>Apply heat evenly with a heat gun until the 3:1 tubing has recovered around the wire and connector body. These connectors are IP67 rated when installed according to instructions. Allow the connection to cool, inspect the recovered tubing, and confirm that the finished assembly fits the enclosure, terminal block, or equipment space without sharp bends at the wire entry.</p>"
        f"<p>Common wiring tasks reported for this connector family include {scene_text}. These are task examples rather than universal compatibility claims: the selected connector still needs to match the wire, stud, mating part, crimper die, and electrical limits of the actual installation. Keep the remaining pieces in their original compartments or package so the size and variation stay identifiable for the next repair.</p>"
    )


def validate_canonical_listing_rules(
    title: str,
    highlights: str,
    highlight_check: dict,
    bullets: list[str],
    description: str,
    search_terms: str,
) -> dict:
    errors = list(highlight_check["errors"])
    warnings = list(highlight_check["warnings"])
    if len(title) > 75:
        errors.append("Title exceeds 75 characters")
    if len(highlights) > 125:
        errors.append("Highlights exceed 125 characters")
    if len(bullets) != 5:
        errors.append("Listing must contain exactly five Bullets")
    for index, bullet in enumerate(bullets, 1):
        if not 10 <= len(bullet) <= 255:
            errors.append(f"Bullet {index} must contain 10-255 characters")
        if re.search(r"[.!?;:]$", bullet):
            errors.append(f"Bullet {index} ends with punctuation")
    if len(description) > 2000:
        errors.append("Product Description exceeds 2000 characters")
    elif len(description) < 1500:
        warnings.append("Product Description is shorter than the recommended 1500 characters")
    if len(search_terms.encode("utf-8")) > 250:
        errors.append("Search Terms exceed 250 bytes")
    return {"passed": not errors, "errors": errors, "warnings": warnings}


def search_terms_for(facts: dict, keyword_analysis: dict | None = None, visible_text: str = "") -> str:
    family_terms = {
        "ring": "eyelet lug electrical crimp terminal wire end",
        "fork": "u type open end electrical crimp terminal",
        "spade": "quick disconnect tab receptacle wire terminal",
        "bullet": "quick disconnect round plug electrical terminal",
        "butt": "inline splice crimp wire joint terminal",
        "piggyback": "piggy back quick disconnect tab receptacle",
        "mixed": "electrical terminal assortment wiring repair set",
        "non_insulated": "bare ring fork crimp terminal assortment",
    }
    candidates = family_terms[facts["family"]].split()
    visible_tokens = set(normalized_keyword(visible_text).split())
    for item in (keyword_analysis or {}).get("terms", []):
        if item["eligibility"] not in {"eligible_exact", "eligible_root_only"}:
            continue
        if item["assigned_module"] not in {"Description or Search Terms"}:
            continue
        candidates.extend(item["sanitized_term"].split())
    output = []
    seen = set()
    blocked = {"haisstronica", "wirefy", "teansic", "qibaok"}
    for token in candidates:
        token = token.casefold().strip("-./")
        if not token or token in seen or token in blocked or token in visible_tokens or token.isdigit() or re.fullmatch(r"b0[a-z0-9]{8}", token):
            continue
        seen.add(token)
        output.append(token)
    text = " ".join(output)
    while len(text.encode("utf-8")) > 249 and output:
        output.pop()
        text = " ".join(output)
    return text


def finalize_keyword_allocation(
    keyword_analysis: dict,
    title: str,
    highlights: str,
    bullets: list[str],
    description: str,
    search_terms: str,
) -> dict:
    modules = [
        ("Title", title),
        ("Item Highlights", highlights),
        ("Bullet Points", " ".join(bullets)),
        ("Product Description", re.sub(r"<[^>]+>", " ", description)),
        ("Search Terms", search_terms),
    ]
    for item in keyword_analysis.get("terms", []):
        if item["eligibility"] == "excluded":
            item["actual_module"] = "Excluded"
            item["coverage_status"] = "excluded"
            continue
        phrase = normalized_keyword(item["sanitized_term"])
        phrase_tokens = keyword_content_tokens(phrase)
        exact_module = ""
        root_module = ""
        for module, content in modules:
            normalized_content = normalized_keyword(content)
            if phrase and phrase in normalized_content:
                exact_module = module
                break
            if phrase_tokens and phrase_tokens <= set(normalized_content.split()) and not root_module:
                root_module = module
        if exact_module:
            item["actual_module"] = exact_module
            item["coverage_status"] = "backend_only" if exact_module == "Search Terms" else "exact_visible"
        elif root_module:
            item["actual_module"] = root_module
            item["coverage_status"] = "backend_root_only" if root_module == "Search Terms" else "root_visible"
        else:
            item["actual_module"] = "Not used"
            item["coverage_status"] = "not_used_no_increment_or_fit"
    return keyword_analysis


def unit_anchors(analysis: dict) -> list[str]:
    anchors = []
    for section in [analysis.get("tasks", []), analysis.get("issues", []), analysis.get("scenes", [])]:
        for item in section[:5]:
            for example in item.get("examples", [])[:2]:
                review_id = example.get("review_id")
                if review_id and review_id not in anchors:
                    anchors.append(review_id)
    parent_ref = analysis.get("parent_shared_reference", {})
    for item in parent_ref.get("issues", [])[:3]:
        for example in item.get("examples", [])[:1]:
            review_id = example.get("review_id")
            if review_id and review_id not in anchors:
                anchors.append(review_id)
    competitor_ref = analysis.get("competitor_reference", {})
    for item in competitor_ref.get("issues", [])[:3]:
        for example in item.get("examples", [])[:1]:
            review_id = example.get("review_id")
            if review_id and review_id not in anchors:
                anchors.append(f"competitor:{review_id}")
    return anchors[:12]


def make_claims(
    asin: str,
    title: str,
    highlights: list[str],
    highlight_evidence: list[dict],
    bullets: list[str],
    description: str,
    facts: dict,
    anchors: list[str],
) -> list[ClaimLedgerEntry]:
    fact_refs = [f"feishu:{asin}:品名", f"feishu:{asin}:标题", "product_owner_confirmation:2026-07-23"]
    claims = [ClaimLedgerEntry(
        claim_id="T1", module="title", claim_text=title, claim_type="product_fact",
        evidence_type="product_document", evidence_refs=fact_refs,
        fact_status="source_consistent",
        boundary="Quantity and selection facts are child-ASIN specific.", status="approved",
    )]
    for index, (phrase, evidence) in enumerate(zip(highlights, highlight_evidence), 1):
        phrase_class = evidence.get("phrase_class")
        is_scene = phrase_class == "specific_scenario"
        is_value = phrase_class == "value_benefit"
        is_traffic = phrase_class == "traffic_term"
        claims.append(ClaimLedgerEntry(
            claim_id=f"H{index}", module="item_highlights", claim_text=phrase,
            claim_type="scenario_value" if is_scene else "search_synonym" if is_traffic else "product_fact",
            highlight_class="benefit_led_feature" if is_value else "feature" if phrase_class == "differentiated_selling_point" else "comparison_relevant_detail",
            decision_role="differentiating" if phrase_class == "differentiated_selling_point" else "selection_relevant" if is_scene or is_value else "comparison_relevant",
            scene_task_result=phrase if is_scene else "",
            evidence_type=(
                "review_pattern" if is_scene and len(evidence.get("evidence_refs") or []) >= 2
                else "review_direct" if is_scene else "search_query" if is_traffic else "product_document"
            ),
            evidence_refs=(evidence.get("evidence_refs") or []) + ([] if is_scene else fact_refs),
            fact_status="not_applicable" if is_scene or is_traffic else "source_consistent",
            traffic_source_status=(
                evidence.get("traffic_source_status") or "target_asin_exact"
                if is_traffic else "not_applicable"
            ),
            aba_rank=int(evidence.get("aba_rank") or 0) if is_traffic else 0,
            boundary=(
                "Scene phrase compresses an observed task pattern and does not promise a performance outcome."
                if is_scene else
                "Product fact is verified separately from competitor coverage; no unsupported superiority is claimed."
            ),
            status="conditional" if is_scene or is_value or is_traffic else "approved",
        ))
    bullet_types = ["product_fact", "usage_boundary", "usage_boundary", "scenario_value", "usage_boundary"]
    for index, (bullet, claim_type) in enumerate(zip(bullets, bullet_types), 1):
        refs = fact_refs + anchors[:4]
        status = "conditional" if index in {2, 3, 4, 5} else "approved"
        boundary = {
            1: "Exact contents rely on the selected ASIN facts; unresolved component conflicts stay out of the copy.",
            2: "No universal compatibility is claimed.",
            3: "No pull-force, tool-universality, seal, or performance threshold is claimed.",
            4: "Use scenes describe tasks, not waterproof, electrical, or durability ratings.",
            5: "Buyer must verify tool, dimensions, electrical requirements, and environmental requirements.",
        }[index]
        claims.append(ClaimLedgerEntry(
            claim_id=f"B{index}", module=f"bullet_{index}", claim_text=bullet,
            claim_type=claim_type, evidence_type="product_document", evidence_refs=refs,
            boundary=boundary, status=status,
        ))
    claims.append(ClaimLedgerEntry(
        claim_id="D1", module="product_description", claim_text=description,
        claim_type="scenario_value", evidence_type="product_document",
        evidence_refs=fact_refs + anchors[:4],
        boundary="Search language is normalized to the child facts; borrowed attributes and incompatible terms are excluded.",
        status="conditional",
    ))
    return claims


def child_review_status(asin: str, ledger: list[dict]) -> dict:
    rows = [row for row in ledger if row["source"] == "own" and asin in row.get("mapped_asins", [])]
    exclusive = sum(len(row.get("mapped_asins", [])) == 1 for row in rows)
    shared = len(rows) - exclusive
    if exclusive:
        status = "子体直接评论支持"
    elif shared:
        status = "父体/变体共享评论支持"
    else:
        status = "无子体直接评论"
    return {"exclusive": exclusive, "shared": shared, "status": status}


def build_listing(
    task: dict,
    fields: dict,
    analysis: dict,
    ledger: list[dict],
    highlight_strategy: dict,
    keyword_record: dict | None = None,
    title_evidence: dict | None = None,
) -> dict:
    facts = parse_facts(task, fields)
    facts["category"] = task["品类"]
    keyword_analysis = analyze_core_keywords(keyword_record, facts)
    fallback_title = build_title(facts, keyword_analysis)
    title, title_evidence_status = apply_title_keyword_evidence(facts, fallback_title, title_evidence)
    highlight_phrases, highlight_evidence = build_highlights(
        facts,
        fields,
        highlight_strategy,
        keyword_analysis=keyword_analysis,
        title=title,
    )
    highlights = ", ".join(highlight_phrases)
    highlight_rule_check = validate_highlights_alignment(title, highlight_phrases, highlight_evidence)
    bullets = build_bullets(facts, highlight_strategy)
    description = build_description(facts, keyword_analysis, highlight_strategy)
    visible_text = " ".join([title, highlights, *bullets, re.sub(r"<[^>]+>", " ", description)])
    backend_terms = search_terms_for(facts, keyword_analysis, visible_text)
    canonical_rule_check = validate_canonical_listing_rules(
        title,
        highlights,
        highlight_rule_check,
        bullets,
        description,
        backend_terms,
    )
    keyword_analysis = finalize_keyword_allocation(
        keyword_analysis,
        title,
        highlights,
        bullets,
        description,
        backend_terms,
    )
    anchors = unit_anchors(analysis)
    claims = make_claims(task["ASIN"], title, highlight_phrases, highlight_evidence, bullets, description, facts, anchors)
    listing = ListingCopy(
        product_asin=task["ASIN"],
        generated_at=datetime.now().isoformat(timespec="seconds"),
        listing_language="en",
        target_marketplace="amazon.com",
        title=TitleSection(text=title, char_count=len(title)),
        item_highlights=HighlightsSection(text=highlights, char_count=len(highlights), phrases=highlight_phrases),
        bullet_points=BulletSection(bullets=bullets, char_counts=[len(item) for item in bullets]),
        product_description=DescriptionSection(text=description, char_count=len(description), paragraph_count=5),
        search_terms=SearchTermsSection(text=backend_terms, byte_count=len(backend_terms.encode("utf-8"))),
        claim_ledger=claims,
        voc_anchors={"parent_unit": anchors},
    )
    integrity = run_copy_integrity_check(listing)
    review_status = child_review_status(task["ASIN"], ledger)
    missing = []
    if not facts["quantity"]:
        missing.append("quantity")
    if not facts["awg"]:
        missing.append("AWG range")
    if facts["family"] in {"ring", "fork"} and not facts["stud"] and facts["package"] != "Storage Case":
        missing.append("stud size")
    if facts["family"] == "mixed" and facts["style_status"] != "consistent":
        missing.append("exact connector-style BOM conflict between current Title and current package details")
    publish_status = "ready_candidate" if integrity["passed"] and canonical_rule_check["passed"] and not missing else "needs_fact_confirmation"
    return {
        **task,
        "analysis_status": analysis["analysis_status"],
        "parent_direct_reviews": analysis["scope_counts"]["direct"],
        "parent_shared_reviews": analysis["scope_counts"]["parent_shared"],
        "same_form_competitor_reviews": analysis["scope_counts"]["family_competitor"],
        "child_exclusive_reviews": review_status["exclusive"],
        "child_shared_reviews": review_status["shared"],
        "child_evidence_status": review_status["status"],
        "facts": facts,
        "title": title,
        "title_chars": len(title),
        "title_before_seller_sprite_merge": fallback_title,
        "title_evidence": title_evidence_status,
        "item_highlights": highlights,
        "highlights_chars": len(highlights),
        "highlight_evidence": highlight_evidence,
        "highlight_strategy_status": {
            "selected_features": highlight_strategy.get("highlight_selected_features", []),
            "bullet_decision_features": highlight_strategy["selected_features"],
            "selected_scenes": [item["phrase"] for item in highlight_strategy["selected_scenes"]],
            "keyword_tail_status": next(
                (item["keyword"] for item in highlight_evidence if item["type"] == "keyword_tail"),
                "not_added_no_increment_or_space",
            ),
        },
        "bullets": bullets,
        "bullet_chars": [len(item) for item in bullets],
        "product_description": description,
        "description_chars": len(description),
        "search_terms": backend_terms,
        "keyword_analysis": keyword_analysis,
        "voc_anchors": anchors,
        "claim_ledger": [claim.__dict__ for claim in claims],
        "integrity": integrity,
        "highlight_rule_check": highlight_rule_check,
        "canonical_rule_check": canonical_rule_check,
        "missing_or_conflicting_facts": missing,
        "publish_status": publish_status,
        "change_summary": "Allocated qualified search roots across Title, Bullets, Description, and residual Search Terms; child-incompatible attributes, brands, ASINs, and duplicate roots are excluded.",
    }


def parent_template(unit: tuple[str, str], children: list[dict], analysis: dict, highlight_strategy: dict) -> dict:
    family = family_for(unit[1])
    top_tasks = [item["label"] for item in analysis.get("tasks", [])[:5]]
    top_issues = [item["label"] for item in analysis.get("issues", []) if item["issue_id"] not in {"no_failure", "insufficient"}][:6]
    return {
        "parent_asin": unit[0],
        "category": unit[1],
        "family": family,
        "analysis_status": analysis["analysis_status"],
        "child_count": len(children),
        "title_logic": "Brand + child quantity + exact connector identity + AWG + required stud/gender selection fact; Pack/Kit only when the assortment structure itself changes the buying decision.",
        "highlights_logic": "先逐ASIN识别结构或配置差异，再排具体场景、价值/利益词和流量词。IP67、Brazed-Seam、3:1及镀锡铜默认按共性技术事实处理，不能仅凭竞品Listing未写就认定为差异。没有真实差异时差异位留空，不为填满125字符造词。",
        "highlight_selected_features": [
            HIGHLIGHT_FEATURES[feature_id]["phrase"] for feature_id in highlight_strategy.get("highlight_selected_features", [])
        ],
        "highlight_selected_scenes": [item["phrase"] for item in highlight_strategy["selected_scenes"]],
        "highlight_scene_status": highlight_strategy["scene_evidence_status"],
        "highlight_competitor_scope": highlight_strategy["competitor_scope"],
        "highlight_common_exclusions": [
            item["highlight_phrase"] for item in highlight_strategy["feature_matrix"]
            if item["own_confirmed_all_children"] and not item.get("differentiator_eligible")
        ],
        "bullet_order": [
            "B1 Core differentiator or primary crimp-and-seal decision factor",
            "B2 Material, connection structure, IP67/3:1 condition, and inherited certification abbreviations",
            "B3 AWG plus stud, gender, mating, or connector-style compatibility",
            "B4 VOC-supported wiring applications using source-anchored US task language",
            "B5 Exact child contents, variation differences, and purchase-before-use boundary",
        ],
        "top_voc_tasks": top_tasks,
        "top_voc_issues": top_issues,
        "parent_shared_voc_evidence": unit_anchors(analysis),
        "child_variables": ["quantity", "AWG range", "color", "stud size", "gender/mating format", "package form", "connector-style BOM"],
        "forbidden_claims": FORBIDDEN_PUBLISH_CLAIMS,
    }


def write_parent_markdown(path: Path, template: dict, children: list[dict]) -> None:
    lines = [
        f"# {template['category']} · {template['parent_asin']} Listing模板",
        "",
        f"> 证据状态：{template['analysis_status']}。父体模板统一信息顺序，子ASIN只替换已确认事实。",
        "",
        "## Title逻辑", "", template["title_logic"], "",
        "## Item Highlights逻辑", "", template["highlights_logic"], "",
        "### 已选差异化事实", "",
        *(f"- {item}" for item in template["highlight_selected_features"]),
        "",
        "### VOC具体场景", "",
        *(f"- {item}" for item in template["highlight_selected_scenes"]),
        "",
        f"> 场景证据状态：{template['highlight_scene_status']}。核心流量词尾段已按每个子ASIN单独审查，未写入不代表缺少数据，而是没有新增决策信息或字符空间不足。",
        "",
        "### 判定为竞品共性的候选", "",
        *(f"- {item}" for item in template["highlight_common_exclusions"]),
        "",
        "## 五点顺序", "",
    ]
    lines.extend(f"- {item}" for item in template["bullet_order"])
    lines.extend(["", "## VOC任务与问题", "", f"- 任务：{'；'.join(template['top_voc_tasks']) or '信息不足'}", f"- 问题：{'；'.join(template['top_voc_issues']) or '信息不足'}"])
    lines.extend(["", "## 禁用声明", ""])
    lines.extend(f"- {item}" for item in template["forbidden_claims"])
    lines.extend(["", "## 子ASIN文案", ""])
    for child in children:
        allocation_text = "；".join(
            f"{term['term']}→{term.get('actual_module', '未使用')}({term.get('coverage_status', '未计算')})"
            for term in child["keyword_analysis"]["terms"]
        )
        lines.extend([
            f"### {child['ASIN']} · {child['SKU']}", "",
            f"**Title ({child['title_chars']}):** {child['title']}", "",
            f"**Highlights ({child['highlights_chars']}):** {child['item_highlights']}", "",
        ])
        lines.extend(f"- {bullet}" for bullet in child["bullets"])
        lines.extend([
            "",
            f"**Product Description ({child['description_chars']}):** {child['product_description']}",
            "",
            f"**Search Terms:** {child['search_terms']}",
            "",
            f"**核心词数据状态：** {child['keyword_analysis']['status']}；标题词根依据：{child['keyword_analysis']['title_keyword_basis'] or '无'}；借用来源：{child['keyword_analysis']['borrowed_from_asin'] or '无'}",
            f"**Highlights关键词尾段：** {child['highlight_strategy_status']['keyword_tail_status']}",
            f"**核心词实际分配：** {allocation_text}",
        ])
        if child["missing_or_conflicting_facts"]:
            lines.append(f"- 待确认：{'；'.join(child['missing_or_conflicting_facts'])}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def markdown_to_html(markdown: str, title: str) -> str:
    body = []
    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if (
            line.startswith("|")
            and index + 1 < len(lines)
            and lines[index + 1].startswith("|")
            and "---" in lines[index + 1]
        ):
            headers = [html.escape(cell.strip()) for cell in line.strip("|").split("|")]
            index += 2
            rows = []
            while index < len(lines) and lines[index].startswith("|"):
                rows.append([html.escape(cell.strip()) for cell in lines[index].strip("|").split("|")])
                index += 1
            body.append("<div class='table-wrap'><table><thead><tr>" + "".join(f"<th>{cell}</th>" for cell in headers) + "</tr></thead><tbody>")
            for row in rows:
                body.append("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>")
            body.append("</tbody></table></div>")
            continue
        escaped = html.escape(line)
        if line.startswith("# "):
            body.append(f"<h1>{escaped[2:]}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{escaped[3:]}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{escaped[4:]}</h3>")
        elif line.startswith("> "):
            body.append(f"<blockquote>{escaped[2:]}</blockquote>")
        elif line.startswith("- "):
            body.append(f"<p class='bullet'>• {escaped[2:]}</p>")
        elif line:
            body.append(f"<p>{escaped}</p>")
        index += 1
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><style>
body{{font-family:Arial,'Microsoft YaHei',sans-serif;max-width:1180px;margin:0 auto;padding:32px;background:#f6f7f9;color:#17212b;line-height:1.65}}main{{background:#fff;border:1px solid #dfe4ea;padding:42px}}h1{{font-size:30px}}h2{{font-size:22px;margin-top:40px;border-bottom:2px solid #167d8d;padding-bottom:8px}}h3{{font-size:17px;margin-top:28px}}blockquote{{background:#fff7e6;border-left:4px solid #d78b00;padding:14px 18px}}.bullet{{margin:6px 0}}strong{{color:#0c6673}}.table-wrap{{overflow:auto;margin:18px 0}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{border:1px solid #dfe4ea;padding:8px 10px;text-align:left;vertical-align:top}}th{{background:#155e75;color:#fff;position:sticky;top:0}}tbody tr:nth-child(even){{background:#f8fafc}}
</style></head><body><main>{''.join(body)}</main></body></html>"""


def write_workbook(
    path: Path,
    strategy: dict,
    templates: list[dict],
    listings: list[dict],
    search_terms: list[str],
    highlight_strategies: list[dict],
    title_keyword_basis: list[dict],
) -> None:
    workbook = Workbook()
    ws = workbook.active
    ws.title = "产品线优化逻辑"
    ws.append(["模块", "统一逻辑"])
    for key, value in strategy.items():
        ws.append([key, json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value])
    ws.append(["搜索词语义参考", "；".join(search_terms[:80])])

    parent_ws = workbook.create_sheet("22个父体模板")
    parent_headers = [
        "父ASIN", "品类", "分析状态", "子ASIN数", "Title逻辑", "Highlights逻辑",
        "已选差异化事实", "已选具体场景", "场景证据状态", "竞品共性排除",
        "五点顺序", "VOC任务", "VOC问题", "共享证据", "禁用声明",
    ]
    parent_ws.append(parent_headers)
    for item in templates:
        parent_ws.append([
            item["parent_asin"], item["category"], item["analysis_status"], item["child_count"],
            item["title_logic"], item["highlights_logic"], "；".join(item["highlight_selected_features"]),
            "；".join(item["highlight_selected_scenes"]), item["highlight_scene_status"],
            "；".join(item["highlight_common_exclusions"]), "；".join(item["bullet_order"]),
            "；".join(item["top_voc_tasks"]), "；".join(item["top_voc_issues"]),
            "；".join(item["parent_shared_voc_evidence"]), "；".join(item["forbidden_claims"]),
        ])

    child_ws = workbook.create_sheet("113个子ASIN最终文案")
    child_headers = [
        "父ASIN", "ASIN", "SKU", "店铺", "品名", "品类", "发布状态", "父体VOC状态",
        "父体直接评论", "父体共享评论", "同形态竞品评论", "子体专属证据状态", "子体独立评论", "子体共享评论",
        "Title", "Title字符", "规则统一版原Title", "卖家精灵候选Title", "标题证据状态", "卖家精灵标题主词", "ABA排名", "月搜索量", "月购买量", "购买率", "数据月", "标题合并修正",
        "Item Highlights", "Highlights字符", "ASIN首位差异卖点", "首位卖点类型", "首位卖点证据状态", "首位卖点差异依据",
        "Highlights短语类别", "Highlights语言来源", "Highlights来源原文", "Highlights规范化", "美国表达状态", "Highlights证据引用", "关键词尾段状态",
        "Bullet 1", "B1字符", "Bullet 2", "B2字符", "Bullet 3", "B3字符",
        "Bullet 4", "B4字符", "Bullet 5", "B5字符", "Product Description", "Description字符", "Backend Search Terms",
        "核心词数据状态", "核心词直接数据行数", "标题核心词根依据", "借用来源ASIN", "核心词1-10", "关键词实际覆盖", "排除或只借词根的搜索词",
        "已确认数量", "已确认AWG", "颜色", "孔径", "性别", "包装形态", "产品方确认事实", "当前Listing风险声明", "待确认项", "VOC锚点", "旧完整性校验", "规则库校验", "规则警告",
    ]
    child_ws.append(child_headers)
    for item in listings:
        facts = item["facts"]
        lead_selling_point = next(
            (
                entry for entry in item["highlight_evidence"]
                if entry.get("phrase_class") == "differentiated_selling_point"
            ),
            {},
        )
        child_ws.append([
            item["父ASIN"], item["ASIN"], item["SKU"], item["店铺"], item["品名"], item["品类"], item["publish_status"], item["analysis_status"],
            item["parent_direct_reviews"], item["parent_shared_reviews"], item["same_form_competitor_reviews"], item["child_evidence_status"], item["child_exclusive_reviews"], item["child_shared_reviews"],
            item["title"], item["title_chars"], item["title_before_seller_sprite_merge"], item["title_evidence"].get("candidate_title", ""), item["title_evidence"].get("status", ""),
            item["title_evidence"].get("main_term", ""), item["title_evidence"].get("aba_rank", 0), item["title_evidence"].get("monthly_searches", 0),
            item["title_evidence"].get("monthly_purchases", 0), item["title_evidence"].get("purchase_rate", 0), item["title_evidence"].get("data_month", ""),
            "；".join(item["title_evidence"].get("corrections", [])), item["item_highlights"], item["highlights_chars"],
            lead_selling_point.get("phrase", ""), lead_selling_point.get("type", ""), lead_selling_point.get("status", ""),
            lead_selling_point.get("differentiation_basis", lead_selling_point.get("status", "")),
            "；".join(entry.get("phrase_class", entry["type"]) for entry in item["highlight_evidence"]),
            "；".join(f"{entry['phrase']} <- {entry.get('phrase_source', '')}" for entry in item["highlight_evidence"]),
            "；".join(f"{entry['phrase']} <- {entry.get('source_text', '')}" for entry in item["highlight_evidence"]),
            "；".join(f"{entry['phrase']} <- {entry.get('normalization_type', '')}" for entry in item["highlight_evidence"]),
            "；".join(f"{entry['phrase']} <- {entry.get('us_expression_status', '')}" for entry in item["highlight_evidence"]),
            "；".join(f"{entry['phrase']} <- {','.join(entry.get('evidence_refs', []))}" for entry in item["highlight_evidence"]),
            item["highlight_strategy_status"]["keyword_tail_status"],
            item["bullets"][0], item["bullet_chars"][0], item["bullets"][1], item["bullet_chars"][1], item["bullets"][2], item["bullet_chars"][2],
            item["bullets"][3], item["bullet_chars"][3], item["bullets"][4], item["bullet_chars"][4], item["product_description"], item["description_chars"], item["search_terms"],
            item["keyword_analysis"]["status"], item["keyword_analysis"]["direct_rows"], item["keyword_analysis"]["title_keyword_basis"], item["keyword_analysis"]["borrowed_from_asin"],
            "；".join(term["term"] for term in item["keyword_analysis"]["terms"]),
            "；".join(f"{term['term']} -> {term.get('actual_module', '未计算')} / {term.get('coverage_status', '未计算')}" for term in item["keyword_analysis"]["terms"]),
            "；".join(f"{term['term']} -> {term['eligibility']}：{term['reason']}" for term in item["keyword_analysis"]["terms"] if term["eligibility"] != "eligible_exact"),
            facts["quantity"], facts["awg"], facts["color"], facts["stud"], facts["gender"], facts["package"],
            "；".join(value for value in [
                "IP67 Waterproof" if facts["confirmed_ip67"] else "",
                "Marine Grade" if facts["confirmed_marine_grade"] else "",
                "3:1 Heat Shrink" if facts["confirmed_shrink_ratio"] else "",
                "Tinned Copper Contacts" if facts["confirmed_tinned_copper"] else "",
                "Brazed-Seam Barrel" if facts["confirmed_brazed_seam"] else "",
                *facts["confirmed_compliance"],
            ] if value),
            "；".join(facts["risk_claims_in_current_listing"]), "；".join(item["missing_or_conflicting_facts"]), "；".join(item["voc_anchors"]),
            "PASS" if item["integrity"]["passed"] else "FAIL",
            "PASS" if item["canonical_rule_check"]["passed"] else "FAIL：" + "；".join(item["canonical_rule_check"]["errors"]),
            "；".join(item["canonical_rule_check"]["warnings"]),
        ])

    title_basis_ws = workbook.create_sheet("卖家精灵标题关键词依据")
    if title_keyword_basis:
        basis_headers = list(title_keyword_basis[0])
        title_basis_ws.append(basis_headers)
        for row in title_keyword_basis:
            title_basis_ws.append([row.get(header) for header in basis_headers])
    else:
        title_basis_ws.append(["状态", "未提供卖家精灵标题关键词依据"])

    title_changes_ws = workbook.create_sheet("标题合并记录")
    title_changes_ws.append([
        "ASIN", "SKU", "品名", "品类", "规则统一版Title", "卖家精灵候选Title", "最终Title", "最终字符", "标题主词", "合并修正",
    ])
    for item in listings:
        title_changes_ws.append([
            item["ASIN"], item["SKU"], item["品名"], item["品类"], item["title_before_seller_sprite_merge"],
            item["title_evidence"].get("candidate_title", ""), item["title"], item["title_chars"], item["title_evidence"].get("main_term", ""),
            "；".join(item["title_evidence"].get("corrections", [])),
        ])

    risk_ws = workbook.create_sheet("Claim审核与待确认")
    risk_ws.append(["ASIN", "SKU", "当前Listing风险声明", "本次处理", "待确认项", "发布状态"])
    for item in listings:
        risk_ws.append([
            item["ASIN"], item["SKU"], "；".join(item["facts"]["risk_claims_in_current_listing"]),
            "IP67、3:1、镀锡铜和Brazed-Seam已按产品方确认恢复；认证仅继承该子ASIN原Listing已有缩写，绝对承诺、99.9%纯度和笼统all standards仍排除。",
            "；".join(item["missing_or_conflicting_facts"]), item["publish_status"],
        ])

    highlight_ws = workbook.create_sheet("Highlights差异化矩阵")
    highlight_ws.append([
        "父ASIN", "品类", "特性ID", "候选特性", "英文短语", "本品全部子体确认", "已确认子体数", "子体总数",
        "事实来源", "视觉证据", "竞品Listing匹配数", "竞品池数", "竞品覆盖率", "竞品示例", "差异化状态", "是否入选",
        "美国表达来源", "来源原文", "规范化方式", "差异卖点准入", "具体场景候选", "场景Review ID", "场景来源原文", "关键词尾段状态", "判断边界",
    ])
    for parent in highlight_strategies:
        scene_text = "；".join(item["phrase"] for item in parent["selected_scenes"])
        scene_refs = "；".join(
            f"{item['phrase']}:{','.join(item['review_ids'])}" for item in parent["selected_scenes"]
        )
        for feature in parent["feature_matrix"]:
            highlight_ws.append([
                parent["parent_asin"], parent["category"], feature["feature_id"], feature["feature_label"],
                feature["highlight_phrase"], feature["own_confirmed_all_children"], feature["own_confirmed_children"],
                feature["own_child_count"], "；".join(feature["own_sources"]), "；".join(feature.get("visual_evidence_refs", [])), feature["competitor_listing_matches"],
                feature["competitor_listing_scope"], feature["competitor_coverage_pct"],
                "；".join(feature["competitor_examples"]), feature["differentiation_status"], feature["selected"],
                HIGHLIGHT_FEATURES[feature["feature_id"]].get("phrase_source", ""), HIGHLIGHT_FEATURES[feature["feature_id"]].get("source_text", ""),
                HIGHLIGHT_FEATURES[feature["feature_id"]].get("normalization_type", ""), feature.get("differentiator_eligible", False), scene_text, scene_refs,
                "；".join(f"{item['phrase']}:{item.get('source_text', '')}" for item in parent["selected_scenes"]), parent["keyword_tail_status"],
                "竞品未匹配到飞书Listing时不视为其没有该特性；评论样本数量不解释市场份额。",
            ])

    keyword_ws = workbook.create_sheet("关键词分配账本")
    keyword_ws.append([
        "父ASIN", "ASIN", "SKU", "品名", "排名", "原始核心用户搜索词", "直接/借用", "来源ASIN",
        "交叉分类", "建议动作", "卖家精灵排名", "流量占比", "点击", "订单", "销售额", "综合分", "资格状态",
        "可用词根/清洗后词", "词根簇", "建议分配模块", "实际覆盖模块", "覆盖状态", "判断原因",
    ])
    for item in listings:
        for term in item["keyword_analysis"]["terms"]:
            keyword_ws.append([
                item["父ASIN"], item["ASIN"], item["SKU"], item["品名"], term["rank"], term["term"],
                term.get("source_type", ""), term.get("source_asin", ""), term.get("classification", ""), term.get("recommended_action", ""),
                term.get("market_rank", 0), term.get("traffic_share", 0), term.get("clicks", 0), term.get("orders", 0),
                term.get("sales", 0), term.get("score", 0), term["eligibility"], term["sanitized_term"],
                term["root_cluster"], term["assigned_module"], term.get("actual_module", ""), term.get("coverage_status", ""), term["reason"],
            ])

    header_fill = PatternFill("solid", fgColor="155E75")
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for column in sheet.columns:
            letter = column[0].column_letter
            max_width = min(65, max(12, max(len(clean(cell.value)) for cell in column[:200]) + 2))
            sheet.column_dimensions[letter].width = max_width
    workbook.save(path)


def render_overview(strategy: dict, templates: list[dict], listings: list[dict]) -> str:
    ready = sum(item["publish_status"] == "ready_candidate" for item in listings)
    failed = sum(not item["integrity"]["passed"] or not item["canonical_rule_check"]["passed"] for item in listings)
    keyword_terms = [term for item in listings for term in item["keyword_analysis"]["terms"]]
    keyword_counts = Counter(term["eligibility"] for term in keyword_terms)
    coverage_counts = Counter(term.get("coverage_status", "not_calculated") for term in keyword_terms)
    highlight_keyword_tails = sum(
        item["highlight_strategy_status"]["keyword_tail_status"] != "not_added_no_increment_or_space"
        for item in listings
    )
    highlight_classes = Counter(
        evidence.get("phrase_class")
        for item in listings
        for evidence in item["highlight_evidence"]
    )
    lines = [
        "# 热缩接线端子 Listing 文案优化总览",
        "",
        "> 本次为老链接优化。产品事实来自飞书当前Listing与任务表，用户任务、场景和风险顺序来自逐评论VOC；竞品评论只用于市场问题参考，不证明本品性能。",
        "",
        "## 完成情况", "",
        f"- 产品线：1条；父ASIN+品类模板：{len(templates)}个；子ASIN：{len(listings)}个。",
        f"- 完整性校验通过：{len(listings) - failed}/{len(listings)}；可直接作为发布候选：{ready}；需事实确认：{len(listings) - ready}。",
        f"- 核心用户搜索词：{len(keyword_terms)}条；精确可用 {keyword_counts['eligible_exact']}；仅借词根 {keyword_counts['eligible_root_only']}；品牌已覆盖 {keyword_counts['brand_redundant']}；排除 {keyword_counts['excluded']}。",
        f"- 关键词实际分配：前台精确覆盖 {coverage_counts['exact_visible']}；前台词根覆盖 {coverage_counts['root_visible']}；后台补漏 {coverage_counts['backend_only'] + coverage_counts['backend_root_only']}；无新增信息未硬塞 {coverage_counts['not_used_no_increment_or_fit']}。",
        f"- Highlights核心词尾段实际写入 {highlight_keyword_tails}/{len(listings)} 个子ASIN；其余因Title/VOC场景已覆盖、信息增量不足或125字符空间不足而不重复。",
        f"- Highlights短语构成：差异卖点 {highlight_classes['differentiated_selling_point']}；具体场景 {highlight_classes['specific_scenario']}；价值/利益 {highlight_classes['value_benefit']}；流量词 {highlight_classes['traffic_term']}。前三类均附美国表达来源和原文。",
        "- 所有Title不超过75字符，Highlights不超过125字符，五点固定5条且单条不超过255字符。",
        "- 五点结尾无标点；Product Description控制在1500-2000字符；旧完整性校验和Listing规则库校验必须同时通过。",
        "- IP67、Marine Grade、3:1、Tinned Copper和Brazed-Seam按产品方确认恢复；认证只继承该子ASIN原Listing已有缩写，没有的不会新增。",
        "",
        "## 产品线统一逻辑", "",
    ]
    for key, value in strategy.items():
        lines.append(f"- **{key}**：{value if not isinstance(value, list) else '；'.join(value)}")
    lines.extend(["", "## 22个父体模板", "", "| 父ASIN | 品类 | 子ASIN | VOC状态 | 模板报告 |", "|---|---|---:|---|---|"])
    for item in templates:
        filename = item["report_html"]
        lines.append(f"| {item['parent_asin']} | {item['category']} | {item['child_count']} | {item['analysis_status']} | [打开]({filename}) |")
    lines.extend(["", "## 发布边界", ""])
    lines.extend(f"- {item}" for item in FORBIDDEN_PUBLISH_CLAIMS)
    return "\n".join(lines) + "\n"


def render_keyword_audit(listings: list[dict]) -> str:
    terms = [term for item in listings for term in item["keyword_analysis"]["terms"]]
    coverage = Counter(term.get("coverage_status", "not_calculated") for term in terms)
    lines = [
        "# 热缩接线端子 ASIN关键词融合审计",
        "",
        "> 本表把卖家精灵市场流量词与广告搜索词作为买家搜索语言证据。关键词必须先通过子体端子类型、数量、颜色、AWG、孔径及公母属性审查；广告表现不单独证明产品需求或卖点成立。",
        "",
        "## 总结",
        "",
        f"- 覆盖子ASIN：{len(listings)}；核心词：{len(terms)}。",
        f"- 前台精确覆盖：{coverage['exact_visible']}；前台词根覆盖：{coverage['root_visible']}；后台补漏：{coverage['backend_only'] + coverage['backend_root_only']}。",
        f"- 因重复、缺少信息增量或不适合自然写入而未使用：{coverage['not_used_no_increment_or_fit']}；排除：{coverage['excluded']}。",
        "",
        "## ASIN分配结果",
        "",
        "| ASIN | SKU | 品类 | 标题词根依据 | Highlights尾段 | 前台覆盖 | 后台补漏 | 未使用 | 借用来源 |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for item in listings:
        item_coverage = Counter(term.get("coverage_status") for term in item["keyword_analysis"]["terms"])
        front = item_coverage["exact_visible"] + item_coverage["root_visible"]
        backend = item_coverage["backend_only"] + item_coverage["backend_root_only"]
        lines.append(
            f"| {item['ASIN']} | {item['SKU']} | {item['品类']} | {item['keyword_analysis']['title_keyword_basis'] or '无'} | "
            f"{item['highlight_strategy_status']['keyword_tail_status']} | {front} | {backend} | "
            f"{item_coverage['not_used_no_increment_or_fit']} | {item['keyword_analysis']['borrowed_from_asin'] or '无'} |"
        )
    return "\n".join(lines) + "\n"


def render_highlights_language_audit(listings: list[dict]) -> str:
    evidence_rows = [
        (item, evidence)
        for item in listings
        for evidence in item["highlight_evidence"]
    ]
    classes = Counter(evidence.get("phrase_class") for _, evidence in evidence_rows)
    lines = [
        "# 热缩接线端子 Highlights 美国表达审计",
        "",
        "> Highlights 按买家决策价值排序，竞品差异只作加权，场景与选型随后补充，流量词仅在末尾补位。非流量短语必须有美国市场语言来源；流量词必须来自SellerSprite确认的目标ASIN，或同父体核心来源经子体属性复核后共享。",
        "",
        "## 总结",
        "",
        f"- 审计子ASIN：{len(listings)}；Highlights短语：{len(evidence_rows)}。",
        f"- 差异卖点词：{classes['differentiated_selling_point']}；具体场景词：{classes['specific_scenario']}；价值/利益词：{classes['value_benefit']}；流量词：{classes['traffic_term']}。",
        f"- 规则库校验通过：{sum(item['canonical_rule_check']['passed'] for item in listings)}/{len(listings)}。",
        "",
        "## 逐短语来源",
        "",
        "| ASIN | 短语 | 类别 | 美国表达来源 | 来源原文 | 规范化方式 | 美国表达状态 |",
        "|---|---|---|---|---|---|---|",
    ]
    for item, evidence in evidence_rows:
        values = [
            item["ASIN"],
            evidence["phrase"],
            evidence.get("phrase_class", ""),
            evidence.get("phrase_source", ""),
            evidence.get("source_text", ""),
            evidence.get("normalization_type", ""),
            evidence.get("us_expression_status", ""),
        ]
        values = [clean(value).replace("|", "/") for value in values]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines) + "\n"


def render_highlight_matrix(highlight_strategies: list[dict]) -> str:
    lines = [
        "# 热缩接线端子 Highlights 差异化矩阵",
        "",
        "> 产品事实来自原Listing、飞书和产品方确认；VOC用于提取买家任务与具体使用场景；竞品Listing覆盖用于判断相对优势。竞品资料缺失不等于竞品没有。",
        "",
    ]
    for parent in highlight_strategies:
        scope = parent["competitor_scope"]
        lines.extend([
            f"## {parent['category']} · {parent['parent_asin']}",
            "",
            f"- 竞品评论库ASIN：{scope['review_competitor_asins']}；匹配到飞书Listing：{scope['listing_matched_competitors']}。",
            f"- 已选差异卖点：{'；'.join(HIGHLIGHT_FEATURES[item]['phrase'] for item in parent.get('highlight_selected_features', [])) or '父体层暂无已验证相对优势，继续检查子ASIN结构与配置差异'}。",
            f"- 具体场景：{'；'.join(item['phrase'] for item in parent['selected_scenes']) or '评论证据不足，不强写场景'}。",
            f"- 核心流量词：{parent['keyword_tail_status']}。",
            "",
            "| 候选特性 | 本品事实 | 竞品覆盖 | 判定 | 入选 |",
            "|---|---|---:|---|---|",
        ])
        for feature in parent["feature_matrix"]:
            coverage = "资料不足" if feature["competitor_coverage_pct"] is None else f"{feature['competitor_coverage_pct']}%"
            own = f"{feature['own_confirmed_children']}/{feature['own_child_count']}子体"
            lines.append(
                f"| {feature['feature_label']} | {own} | {coverage} | {feature['differentiation_status']} | {'是' if feature['selected'] else '否'} |"
            )
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-workbook", required=True)
    parser.add_argument("--feishu", required=True)
    parser.add_argument("--voc-data", required=True)
    parser.add_argument("--voc-ledger", required=True)
    parser.add_argument("--search-query")
    parser.add_argument("--core-keywords")
    parser.add_argument("--title-keyword-evidence")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    tasks = load_tasks(Path(args.task_workbook))
    feishu = load_feishu(Path(args.feishu))
    voc = load_voc(Path(args.voc_data))
    ledger = load_ledger(Path(args.voc_ledger))
    search_terms = load_search_terms(Path(args.search_query)) if args.search_query else []
    core_keywords = load_core_keywords(Path(args.core_keywords)) if args.core_keywords else {}
    title_keyword_evidence, title_keyword_basis = load_title_keyword_evidence(
        Path(args.title_keyword_evidence) if args.title_keyword_evidence else None
    )
    task_asins = {task["ASIN"] for task in tasks}
    keyword_scope = {
        "file_asins": len(core_keywords),
        "matched_task_asins": len(task_asins & set(core_keywords)),
        "missing_task_asins": sorted(task_asins - set(core_keywords)),
        "out_of_scope_asins": sorted(set(core_keywords) - task_asins),
    }
    output_dir = Path(args.output_dir)
    report_dir = output_dir / "父体文案模板"
    report_dir.mkdir(parents=True, exist_ok=True)

    grouped_tasks: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for task in tasks:
        grouped_tasks[(task["父ASIN"], task["品类"])].append(task)

    highlight_strategy_map = {}
    for unit, unit_tasks in grouped_tasks.items():
        analysis = voc[f"{unit[0]}|{unit[1]}"]
        highlight_strategy_map[unit] = build_highlight_strategy(unit, unit_tasks, feishu, analysis, ledger)

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    listings = []
    for task in tasks:
        unit = (task["父ASIN"], task["品类"])
        unit_id = f"{unit[0]}|{unit[1]}"
        listing = build_listing(
            task,
            feishu[task["ASIN"]],
            voc[unit_id],
            ledger,
            highlight_strategy_map[unit],
            core_keywords.get(task["ASIN"]),
            title_keyword_evidence.get(task["ASIN"]),
        )
        listings.append(listing)
        grouped[unit].append(listing)

    templates = []
    for index, unit in enumerate(sorted(grouped, key=lambda item: (item[1], item[0])), 1):
        analysis = voc[f"{unit[0]}|{unit[1]}"]
        template = parent_template(unit, grouped[unit], analysis, highlight_strategy_map[unit])
        stem = re.sub(r"[\\/:*?\"<>|]", "_", f"{index:02d}_{unit[1]}_{unit[0]}_Listing模板")
        template["report_md"] = f"父体文案模板/{stem}.md"
        template["report_html"] = f"父体文案模板/{stem}.html"
        md_path = report_dir / f"{stem}.md"
        write_parent_markdown(md_path, template, grouped[unit])
        (report_dir / f"{stem}.html").write_text(markdown_to_html(md_path.read_text(encoding="utf-8"), stem), encoding="utf-8")
        templates.append(template)

    strategy = {
        "Title": "标题主词先由卖家精灵ABA、目标ASIN流量词及自身广告成交词交叉验证，再叠加子体真实数量、AWG和必要选型事实；不得按盒装、瓶装或袋装预设词形。肩背式统一使用Piggyback Spade Connectors；BOM冲突未解决时不写颜色数/尺寸数；裸端子保留Ring and Fork Terminals准确身份。",
        "Item Highlights": "按逐ASIN差异卖点词→具体场景词→价值/利益词→流量词生成。IP67、Brazed-Seam、3:1和镀锡铜默认属于共性技术事实，比较证据不足时不得占差异卖点位；优先识别三路分接、内置导线分隔、套管规格标识、Bullet/Solder Seal增量类型、可拆盒与可复用盒等结构或配置差异。没有真实差异时留空，不强行制造。",
        "Bullets": "统一顺序为核心差异/第一决策因子、材料与连接结构、尺寸兼容、VOC场景、准确装箱与购买前确认；固定5条、每条10-255字符且结尾无标点。",
        "ASIN十大核心词": "先拆词根并审查子体颜色、数量、AWG、孔径、性别和端子类型；直接数据决定Title优先词根，借用数据只提供方向，错误属性会被剥离或排除。",
        "核心词文件覆盖": f"当前113个热缩任务ASIN全部匹配；文件另有范围外ASIN：{'、'.join(keyword_scope['out_of_scope_asins']) or '无'}。",
        "VOC": "本品直接评论决定父体问题与任务顺序；父体共享证据只支持共性问题；场景短语必须由美国评论原文直接支持，标签与原文不一致时不写。",
        "搜索词": "卖家精灵词用于确认市场买家语言，广告搜索词用于确认目标ASIN或同父体的成交语言；表现字段只保留为来源证据，不单独据此生成主张或保证经营结果。",
    }
    overview = render_overview(strategy, templates, listings)
    (output_dir / "热缩接线端子_Listing优化总览.md").write_text(overview, encoding="utf-8")
    (output_dir / "热缩接线端子_Listing优化总览.html").write_text(markdown_to_html(overview, "热缩接线端子 Listing 优化总览"), encoding="utf-8")
    keyword_audit = render_keyword_audit(listings)
    (output_dir / "热缩接线端子_ASIN关键词融合审计.md").write_text(keyword_audit, encoding="utf-8")
    (output_dir / "热缩接线端子_ASIN关键词融合审计.html").write_text(markdown_to_html(keyword_audit, "热缩接线端子 ASIN关键词融合审计"), encoding="utf-8")
    highlights_language_audit = render_highlights_language_audit(listings)
    (output_dir / "热缩接线端子_Highlights美国表达审计.md").write_text(highlights_language_audit, encoding="utf-8")
    (output_dir / "热缩接线端子_Highlights美国表达审计.html").write_text(markdown_to_html(highlights_language_audit, "热缩接线端子 Highlights美国表达审计"), encoding="utf-8")
    highlight_strategies = [highlight_strategy_map[unit] for unit in sorted(highlight_strategy_map, key=lambda item: (item[1], item[0]))]
    matrix_md = render_highlight_matrix(highlight_strategies)
    (output_dir / "热缩接线端子_Highlights差异化矩阵.md").write_text(matrix_md, encoding="utf-8")
    (output_dir / "热缩接线端子_Highlights差异化矩阵.html").write_text(markdown_to_html(matrix_md, "热缩接线端子 Highlights 差异化矩阵"), encoding="utf-8")
    (output_dir / "热缩接线端子_Highlights差异化矩阵.json").write_text(json.dumps(highlight_strategies, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "热缩接线端子_Listing文案数据.json").write_text(json.dumps({"strategy": strategy, "keyword_scope": keyword_scope, "highlight_strategies": highlight_strategies, "templates": templates, "listings": listings}, ensure_ascii=False, indent=2), encoding="utf-8")
    write_workbook(output_dir / "热缩接线端子_Listing文案总表.xlsx", strategy, templates, listings, search_terms, highlight_strategies, title_keyword_basis)
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "product_line": "热缩接线端子",
        "parent_category_templates": len(templates),
        "child_asins": len(listings),
        "integrity_passed": sum(item["integrity"]["passed"] for item in listings),
        "canonical_rule_passed": sum(item["canonical_rule_check"]["passed"] for item in listings),
        "ready_candidates": sum(item["publish_status"] == "ready_candidate" for item in listings),
        "needs_fact_confirmation": sum(item["publish_status"] == "needs_fact_confirmation" for item in listings),
        "core_keyword_scope": keyword_scope,
        "title_keyword_evidence_scope": {
            "file_asins": len(title_keyword_evidence),
            "matched_task_asins": len(task_asins & set(title_keyword_evidence)),
            "missing_task_asins": sorted(task_asins - set(title_keyword_evidence)),
        },
        "main_report": "热缩接线端子_Listing优化总览.html",
        "keyword_audit": "热缩接线端子_ASIN关键词融合审计.html",
        "highlights_language_audit": "热缩接线端子_Highlights美国表达审计.html",
        "highlights_matrix": "热缩接线端子_Highlights差异化矩阵.html",
        "workbook": "热缩接线端子_Listing文案总表.xlsx",
        "data": "热缩接线端子_Listing文案数据.json",
    }
    (output_dir / "deliverable_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
review-analyzer-v3 → listing-generator 数据桥接

将 v3 的 analysis_findings.json 翻译为 listing-generator Review Delta Contract 格式。
供 generator Phase 2.5 消费，驱动 Phase 3 的 VOC 增强文案生成。

Usage:
  python src/bridge_review_to_contract.py \
    --input output/B0XXX-xxx/analysis_findings.json \
    --tagged-csv output/B0XXX-xxx/评论采集及打标数据_B0XXX.csv \
    --output /tmp/review_delta_contract.json
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


# ═══════════════════════════════════════════════════════════════
# Confidence scoring
# ═══════════════════════════════════════════════════════════════

def _compute_confidence(total: int, tagged: int, has_recent: bool = True) -> str:
    """Map v3 data reliability to Delta Contract confidence levels."""
    if total >= 100 and tagged / max(total, 1) > 0.7 and has_recent:
        return "high"
    elif total >= 30 and tagged / max(total, 1) > 0.4:
        return "medium"
    return "low"


# ═══════════════════════════════════════════════════════════════
# Signal summary builders
# ═══════════════════════════════════════════════════════════════

def _build_upgraded_factors(selling_points: list) -> list:
    """Convert v3 selling_points to upgraded_decision_factors."""
    result = []
    for sp in (selling_points or []):
        title = sp.get("title", "") if isinstance(sp, dict) else str(sp)
        desc = sp.get("desc", "") if isinstance(sp, dict) else ""
        result.append({
            "factor": title,
            "old_importance": "unknown",
            "new_importance": "high",
            "reason": desc[:200] if desc else "VOC-validated selling point"
        })
    return result


def _build_downgraded_factors(pain_themes: list) -> list:
    """Pain themes that should reduce importance of related selling points."""
    result = []
    for pt in (pain_themes or [])[:3]:
        title = pt.get("title", "") if isinstance(pt, dict) else str(pt)
        result.append({
            "factor": title,
            "old_importance": "unknown",
            "new_importance": "medium",
            "reason": "Buyer pain signal detected"
        })
    return result


def _build_purchase_triggers(jtbd: list, scenes: list) -> list:
    """Convert JTBD and scenes to purchase triggers."""
    triggers = []
    for j in (jtbd or [])[:5]:
        title = j.get("title", "") if isinstance(j, dict) else str(j)
        desc = j.get("desc", "") if isinstance(j, dict) else ""
        if title:
            triggers.append({
                "trigger": title,
                "evidence": desc[:150] if desc else "Jobs-to-be-done signal",
                "importance": "high"
            })
    for s in (scenes or [])[:3]:
        name = s.get("name", "") if isinstance(s, dict) else str(s)
        if name and not any(t["trigger"] == name for t in triggers):
            triggers.append({
                "trigger": f"Use scenario: {name}",
                "evidence": "Scene clustering from VOC",
                "importance": "medium"
            })
    return triggers


def _build_purchase_blockers(pain_themes: list, vulnerability: list) -> list:
    """Convert pain themes and vulnerabilities to purchase blockers."""
    blockers = []
    for pt in (pain_themes or []):
        title = pt.get("title", "") if isinstance(pt, dict) else str(pt)
        desc = pt.get("desc", "") if isinstance(pt, dict) else ""
        if title:
            blockers.append({
                "blocker": title,
                "evidence": desc[:150] if desc else "VOC pain signal",
                "response_module": "bullet_3"  # Default: address in bullet 3
            })
    # Mark first blocker's response to bullet_1 if it's the top pain
    if blockers:
        blockers[0]["response_module"] = "bullet_1"
    return blockers


def _build_risk_flags(uncertainties: list) -> list:
    """Convert uncertainty signals to risk flags."""
    flags = []
    signal_type_map = {
        "explicit_assumption": "Buyer assumption mismatch",
        "post_purchase_discovery": "Post-purchase surprise",
        "high_star_caveat": "Caveat in positive review",
        "expert_comparison": "Expert comparison gap",
        "listing_claim_gap": "Listing claim discrepancy",
    }
    by_type: Dict[str, int] = {}
    for u in (uncertainties or []):
        st = u.get("signal_type", "unknown")
        by_type[st] = by_type.get(st, 0) + 1

    for st, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
        label = signal_type_map.get(st, st)
        flags.append(f"{label} ({count} mentions)")
    return flags


def _build_buyer_language_terms(tagged_csv_path: Optional[str]) -> list:
    """Extract buyer language candidates from tagged CSV."""
    if not tagged_csv_path or not Path(tagged_csv_path).exists():
        return []
    try:
        import pandas as pd
        df = pd.read_csv(tagged_csv_path, encoding="utf-8-sig")
        terms = []
        # Extract from function_specific, scenario_usage, competitor_comparison tags
        for col in ["功能_具体功能", "场景_使用场景", "竞品_竞品对比"]:
            if col not in df.columns:
                continue
            for val in df[col].dropna().unique():
                val_str = str(val).strip()
                if val_str and val_str not in ("未提及", "无", "不明", "nan", ""):
                    terms.append(val_str)
        # Deduplicate and count
        from collections import Counter
        counter = Counter()
        for col in ["功能_具体功能", "场景_使用场景"]:
            if col in df.columns:
                for val in df[col].dropna():
                    val_str = str(val).strip()
                    if val_str and val_str not in ("未提及", "无", "不明", "nan", ""):
                        counter[val_str] += 1
        return [
            {"term": term, "source": "voc_tagged_reviews", "count": count}
            for term, count in counter.most_common(20)
        ]
    except Exception:
        return []


# ═══════════════════════════════════════════════════════════════
# Routing table updates builder
# ═══════════════════════════════════════════════════════════════

def _build_routing_updates(selling_points: list, pain_themes: list,
                           tagged_csv_path: Optional[str] = None) -> list:
    """Generate routing_table_updates from VOC findings."""
    updates = []
    uid = 1000  # Start ID range for VOC-generated info_units

    # Selling points → buyer_language type additions
    for sp in (selling_points or [])[:5]:
        title = sp.get("title", "") if isinstance(sp, dict) else str(sp)
        desc = sp.get("desc", "") if isinstance(sp, dict) else ""
        if not title:
            continue
        uid += 1
        updates.append({
            "op": "add",
            "info_unit_id": f"voc_sp_{uid}",
            "content": desc[:200] if desc else title,
            "safe_expression": title.lower().replace("  ", " ")[:80],
            "type": "buyer_language",
            "allowed_modules": ["bullet_1", "bullet_2", "bullet_3",
                                "item_highlights", "product_description"],
            "priority": 7,
            "source_summary": {
                "review_count": 1,
                "asin_coverage": "1/1",
                "rating_distribution": "4-5 star predominant",
                "recency": "recent_12m"
            },
            "confidence": "medium"
        })

    # Pain themes → purchase_blocker responses
    for pt in (pain_themes or [])[:3]:
        title = pt.get("title", "") if isinstance(pt, dict) else str(pt)
        desc = pt.get("desc", "") if isinstance(pt, dict) else ""
        if not title:
            continue
        uid += 1
        updates.append({
            "op": "add",
            "info_unit_id": f"voc_blocker_{uid}",
            "content": f"Addresses buyer concern: {title}",
            "type": "purchase_blocker",
            "allowed_modules": ["bullet_1", "bullet_3", "image_6", "product_description"],
            "priority": 9,
            "source_summary": {
                "review_count": 1,
                "asin_coverage": "1/1",
                "rating_distribution": "1-3 star predominant",
                "recency": "recent_12m"
            },
            "confidence": "medium"
        })

    return updates


# ═══════════════════════════════════════════════════════════════
# Main translation function
# ═══════════════════════════════════════════════════════════════

def translate(analysis_findings: dict,
              tagged_csv_path: Optional[str] = None,
              base_contract_id: str = "v3_voc_bridge") -> dict:
    """Translate v3 analysis_findings.json to Review Delta Contract.

    Args:
        analysis_findings: v3's analysis_findings.json content
        tagged_csv_path: optional path to v3's tagged reviews CSV
        base_contract_id: identifier for the target Stage 3 Contract

    Returns:
        Review Delta Contract dict (generator-compatible format)
    """
    af = analysis_findings
    coverage = af.get("coverage_ledger", {})
    stats = af.get("statistics", {})
    total = coverage.get("total", stats.get("total", 0))
    tagged = coverage.get("tagged", stats.get("tagged", 0))

    # Determine recency from meta
    has_recent = True  # Default; v3 doesn't track time buckets

    selling_points = af.get("selling_points", [])
    pain_themes = af.get("pain_themes", [])
    jtbd = af.get("jtbd", [])
    scenes = af.get("scenes", [])
    vulnerability = af.get("vulnerability", [])
    uncertainties = af.get("uncertainties", [])

    # Build the Delta Contract
    delta = {
        "meta": {
            "version": "v2",
            "base_contract_id": base_contract_id,
            "delta_source": "review-analyzer-v3",
            "generated_at": datetime.now().isoformat(),
            "review_scope": {
                "p0_asin_count": 1,
                "total_reviews": total,
                "english_reviews_used": tagged,
                "recent_12m_reviews": tagged  # Best estimate
            },
            "confidence": _compute_confidence(total, tagged, has_recent)
        },
        "signal_summary": {
            "upgraded_decision_factors": _build_upgraded_factors(selling_points),
            "downgraded_decision_factors": _build_downgraded_factors(pain_themes),
            "new_purchase_triggers": _build_purchase_triggers(jtbd, scenes),
            "new_purchase_blockers": _build_purchase_blockers(pain_themes, vulnerability),
            "new_misuse_risks": [],
            "buyer_language_terms": _build_buyer_language_terms(tagged_csv_path),
            "risk_flags": _build_risk_flags(uncertainties)
        },
        "routing_table_updates": _build_routing_updates(
            selling_points, pain_themes, tagged_csv_path),
        "module_contract_patches": [],
        "pending_pool_updates": [],
        "forbidden_pool_updates": [],
        "affected_modules": [
            {
                "module": "bullet_1",
                "priority": "high",
                "change_type": "buyer_language_update",
                "reason": "VOC top selling point → Bullet 1 purchase trigger"
            },
            {
                "module": "bullet_3",
                "priority": "medium",
                "change_type": "blocker_response_update",
                "reason": "VOC top pain → Bullet 3 blocker response"
            },
            {
                "module": "image_6",
                "priority": "medium",
                "change_type": "expression_enhancement",
                "reason": "Pre-purchase uncertainty → Image 6 boundary clarification"
            },
            {
                "module": "item_highlights",
                "priority": "low",
                "change_type": "expression_enhancement",
                "reason": "Buyer language terms → Highlights enrichment"
            }
        ],
        "validation_requirements": [
            "affected_module_self_check",
            "semantic_duplicate_check",
            "forbidden_pool_scan",
            "anti_positioning_scan",
            "claim_traceability_check",
            "required_info_coverage_check"
        ]
    }

    # If we have a core_thesis, use it to annotate the meta
    core_thesis = af.get("core_thesis", "")
    if core_thesis:
        delta["meta"]["_core_thesis"] = core_thesis[:300]

    return delta


# ═══════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="v3 analysis_findings.json → Review Delta Contract bridge")
    parser.add_argument("--input", required=True,
                        help="Path to v3 analysis_findings.json")
    parser.add_argument("--tagged-csv", default=None,
                        help="Optional path to v3 tagged reviews CSV for buyer language")
    parser.add_argument("--output", required=True,
                        help="Output path for review_delta_contract.json")
    parser.add_argument("--base-contract-id", default="v3_voc_bridge",
                        help="Target Stage 3 Contract identifier")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"[ERROR] Input file not found: {input_path}")
        sys.exit(1)

    with open(input_path, "r", encoding="utf-8") as f:
        analysis_findings = json.load(f)

    delta = translate(
        analysis_findings,
        tagged_csv_path=args.tagged_csv,
        base_contract_id=args.base_contract_id
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(delta, f, ensure_ascii=False, indent=2)

    print(f"[OK] Review Delta Contract written to: {output_path}")
    print(f"  Confidence: {delta['meta']['confidence']}")
    print(f"  Signals: {len(delta['signal_summary']['upgraded_decision_factors'])} upgraded, "
          f"{len(delta['signal_summary']['new_purchase_blockers'])} blockers, "
          f"{len(delta['signal_summary']['risk_flags'])} risks")
    print(f"  Routing updates: {len(delta['routing_table_updates'])}")


if __name__ == "__main__":
    main()

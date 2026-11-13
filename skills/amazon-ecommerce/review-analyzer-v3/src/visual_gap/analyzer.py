"""Competitor visual gap analyzer.

Driven by Claude via prompt — this module provides the data preparation
and output serialization layer.
"""

import json
import re
from pathlib import Path
from typing import Optional

from .schemas import VisualGapReport, CompetitorVisualProfile


def prepare_context(voc_findings: dict,
                    competitor_visual_data: Optional[dict] = None,
                    image_strategy_draft: Optional[dict] = None) -> dict:
    """Package data for visual gap analysis prompt."""
    return {
        "voc_findings": voc_findings,
        "competitor_visual_data": competitor_visual_data or {},
        "image_strategy_draft": image_strategy_draft or {},
    }


def load_prompt() -> str:
    """Load the visual gap analysis prompt."""
    prompt_path = Path(__file__).parent / "prompts" / "visual_gap_analysis.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return ""


def parse_visual_gap(raw_output: str, product_asin: str = "",
                     generated_at: str = "") -> VisualGapReport:
    """Parse Claude's JSON output into a VisualGapReport object."""
    try:
        data = json.loads(raw_output) if isinstance(raw_output, str) else raw_output
    except json.JSONDecodeError:
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', str(raw_output))
        if m:
            data = json.loads(m.group(1))
        else:
            raise ValueError("Could not parse visual gap output")

    report = VisualGapReport(
        product_asin=product_asin or data.get("product_asin", ""),
        generated_at=generated_at,
        competitors_analyzed=data.get("competitors_analyzed", 0),
        common_patterns=data.get("common_patterns", []),
        differentiation_opportunities=data.get("differentiation_opportunities", []),
        voc_demands_unmet_visually=data.get("voc_demands_unmet_visually", []),
        recommended_visual_differentiation=data.get(
            "recommended_visual_differentiation", ""),
        image_strategy_enhancements=data.get("image_strategy_enhancements", {}),
        aplus_strategy_enhancements=data.get("aplus_strategy_enhancements", {}),
    )

    for prof in data.get("competitor_profiles", []):
        report.competitor_profiles.append(CompetitorVisualProfile(
            competitor_name=prof.get("competitor_name", ""),
            main_image_style=prof.get("main_image_style", ""),
            image_count=prof.get("image_count", 0),
            visual_themes=prof.get("visual_themes", []),
            information_shown=prof.get("information_shown", []),
            information_missing=prof.get("information_missing", []),
            aplus_style=prof.get("aplus_style"),
            aplus_modules_count=prof.get("aplus_modules_count", 0),
            aplus_modules_types=prof.get("aplus_modules_types", []),
            visual_strengths=prof.get("visual_strengths", []),
            visual_weaknesses=prof.get("visual_weaknesses", []),
        ))

    return report


def save_visual_gap(report: VisualGapReport, output_path: Path):
    """Serialize VisualGapReport to JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {
            "version": "v3",
            "asin": report.product_asin,
            "generated_at": report.generated_at,
        },
        "competitors_analyzed": report.competitors_analyzed,
        "competitor_profiles": [],
        "common_patterns": report.common_patterns,
        "differentiation_opportunities": report.differentiation_opportunities,
        "voc_demands_unmet_visually": report.voc_demands_unmet_visually,
        "recommended_visual_differentiation": report.recommended_visual_differentiation,
        "image_strategy_enhancements": report.image_strategy_enhancements,
        "aplus_strategy_enhancements": report.aplus_strategy_enhancements,
    }
    for prof in report.competitor_profiles:
        data["competitor_profiles"].append({
            "competitor_name": prof.competitor_name,
            "main_image_style": prof.main_image_style,
            "image_count": prof.image_count,
            "visual_themes": prof.visual_themes,
            "information_shown": prof.information_shown,
            "information_missing": prof.information_missing,
            "aplus_style": prof.aplus_style,
            "aplus_modules_count": prof.aplus_modules_count,
            "aplus_modules_types": prof.aplus_modules_types,
            "visual_strengths": prof.visual_strengths,
            "visual_weaknesses": prof.visual_weaknesses,
        })
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print(f"  [OK] Visual gap report saved: {output_path}")

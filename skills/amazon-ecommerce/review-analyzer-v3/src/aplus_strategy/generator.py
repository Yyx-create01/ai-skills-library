"""VOC → A+ Content Module Plan generator.

Driven by Claude via prompt — this module provides the data preparation
and output serialization layer. The actual strategy logic is in
aplus_strategy_system.md prompt.
"""

import json
import re
from pathlib import Path
from typing import Optional

from .schemas import APlusPlan, APlusModule


def prepare_voc_context(tagged_stats: dict, pain_themes: list,
                        selling_points: list, personas: list,
                        jtbd: list, scenes: list,
                        uncertainties: list,
                        competitor_mentions: list,
                        search_term_references: Optional[list] = None,
                        scene_analysis: Optional[dict] = None) -> dict:
    """Package VOC analysis data for A+ strategy prompt."""
    return {
        "tagged_stats": tagged_stats,
        "pain_themes": pain_themes,
        "selling_points": selling_points,
        "personas": personas,
        "jtbd": jtbd,
        "scenes": scenes,
        "uncertainties": uncertainties,
        "competitor_mentions": competitor_mentions,
        "search_term_references": search_term_references or [],
        "scene_analysis": scene_analysis or {},
    }


def load_prompt() -> str:
    """Load the A+ strategy system prompt."""
    prompt_path = Path(__file__).parent / "prompts" / "aplus_strategy_system.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return ""


def parse_aplus_plan(raw_output: str, product_asin: str = "",
                     generated_at: str = "") -> APlusPlan:
    """Parse Claude's JSON output into an APlusPlan object."""
    try:
        data = json.loads(raw_output) if isinstance(raw_output, str) else raw_output
    except json.JSONDecodeError:
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', str(raw_output))
        if m:
            data = json.loads(m.group(1))
        else:
            raise ValueError("Could not parse A+ strategy output")

    plan = APlusPlan(
        product_asin=product_asin or data.get("product_asin", ""),
        generated_at=generated_at,
        primary_strategy=data.get("primary_strategy", ""),
        secondary_strategy=data.get("secondary_strategy"),
        strategy_rationale=data.get("strategy_rationale", ""),
        strategy_selection_scores=data.get("strategy_selection_scores", {}),
        differentiation_summary=data.get("differentiation_summary", ""),
        global_constraints=data.get("global_constraints", {}),
        buyer_pathway=data.get("buyer_pathway", ""),
    )

    for mod_data in data.get("modules", []):
        module = APlusModule(
            module_id=mod_data.get("module_id", ""),
            module_type=mod_data.get("module_type", ""),
            strategy_alignment=mod_data.get("strategy_alignment", ""),
            order=mod_data.get("order", 0),
            information_goal=mod_data.get("information_goal", ""),
            content_direction=mod_data.get("content_direction", ""),
            visual_language=mod_data.get("visual_language", ""),
            headline_candidate=mod_data.get("headline_candidate", ""),
            body_copy_guidelines=mod_data.get("body_copy_guidelines", ""),
            image_direction=mod_data.get("image_direction", ""),
            evidence_required=mod_data.get("evidence_required", "medium"),
            voc_anchor=mod_data.get("voc_anchor", []),
        )
        plan.modules.append(module)

    return plan


def save_aplus_plan(plan: APlusPlan, output_path: Path):
    """Serialize APlusPlan to JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {
            "version": "v3",
            "asin": plan.product_asin,
            "generated_at": plan.generated_at,
        },
        "primary_strategy": plan.primary_strategy,
        "secondary_strategy": plan.secondary_strategy,
        "strategy_rationale": plan.strategy_rationale,
        "strategy_selection_scores": plan.strategy_selection_scores,
        "differentiation_summary": plan.differentiation_summary,
        "modules": [],
        "global_constraints": plan.global_constraints,
        "buyer_pathway": plan.buyer_pathway,
    }
    for mod in plan.modules:
        data["modules"].append({
            "module_id": mod.module_id,
            "module_type": mod.module_type,
            "strategy_alignment": mod.strategy_alignment,
            "order": mod.order,
            "information_goal": mod.information_goal,
            "content_direction": mod.content_direction,
            "visual_language": mod.visual_language,
            "headline_candidate": mod.headline_candidate,
            "body_copy_guidelines": mod.body_copy_guidelines,
            "image_direction": mod.image_direction,
            "evidence_required": mod.evidence_required,
            "voc_anchor": mod.voc_anchor,
        })
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print(f"  [OK] A+ content plan saved: {output_path}")

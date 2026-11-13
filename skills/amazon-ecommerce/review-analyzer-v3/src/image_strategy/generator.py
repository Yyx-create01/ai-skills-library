"""VOC → Image Strategy Brief generator.

Driven by Claude via prompt — this module provides the data preparation
and output serialization layer. The actual translation logic is in
image_strategy_system.md prompt.
"""

import json
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime, timezone

from .schemas import (
    ImageStrategyBrief, ImageScript, StyleLock,
)


def prepare_voc_context(tagged_stats: dict, pain_themes: list,
                        selling_points: list, personas: list,
                        jtbd: list, scenes: list,
                        uncertainties: list,
                        competitor_mentions: list,
                        competitor_visual_data: Optional[dict] = None,
                        search_term_references: Optional[list] = None,
                        scene_analysis: Optional[dict] = None) -> dict:
    """Package VOC analysis data into the context object for prompt injection."""
    return {
        "tagged_stats": tagged_stats,
        "pain_themes": pain_themes,
        "selling_points": selling_points,
        "personas": personas,
        "jtbd": jtbd,
        "scenes": scenes,
        "uncertainties": uncertainties,
        "competitor_mentions": competitor_mentions,
        "competitor_visual_data": competitor_visual_data or {},
        "search_term_references": search_term_references or [],
        "scene_analysis": scene_analysis or {},
    }


def load_prompt() -> str:
    """Load the image strategy system prompt."""
    prompt_path = Path(__file__).parent / "prompts" / "image_strategy_system.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return ""


def parse_image_brief(raw_output: str, product_asin: str = "",
                      generated_at: str = "") -> ImageStrategyBrief:
    """Parse Claude's JSON output into an ImageStrategyBrief object."""
    try:
        data = json.loads(raw_output) if isinstance(raw_output, str) else raw_output
    except json.JSONDecodeError:
        # Try extracting JSON block from markdown
        import re
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', str(raw_output))
        if m:
            data = json.loads(m.group(1))
        else:
            raise ValueError("Could not parse image strategy output")

    brief = ImageStrategyBrief(
        product_asin=product_asin or data.get("product_asin", ""),
        generated_at=generated_at,
        overall_strategy=data.get("overall_strategy", ""),
        buyer_visual_needs=data.get("buyer_visual_needs", []),
        competitor_visual_context=data.get("competitor_visual_context"),
    )

    # Parse style_lock if present
    sl_data = data.get("style_lock")
    if sl_data:
        brief.style_lock = StyleLock(
            palette_primary=sl_data.get("palette_primary", ""),
            palette_secondary=sl_data.get("palette_secondary", ""),
            palette_accent=sl_data.get("palette_accent", ""),
            palette_neutrals=sl_data.get("palette_neutrals", "white, #333333"),
            color_temperature=sl_data.get("color_temperature", "neutral"),
            white_balance_k=sl_data.get("white_balance_k", 5500),
            font_headline=sl_data.get("font_headline", ""),
            font_body=sl_data.get("font_body", ""),
            font_icon_style=sl_data.get("font_icon_style", "line"),
            lighting_key=sl_data.get("lighting_key", "soft"),
            lighting_direction=sl_data.get("lighting_direction", ""),
            lighting_fill=sl_data.get("lighting_fill", ""),
            shadow_style=sl_data.get("shadow_style", "soft-ground"),
            composition_layout=sl_data.get("composition_layout", ""),
            composition_frame_margin=sl_data.get("composition_frame_margin", "5%"),
            background_style=sl_data.get("background_style", ""),
            background_description=sl_data.get("background_description", ""),
            logo_placement=sl_data.get("logo_placement", ""),
            forbidden_elements=sl_data.get("forbidden_elements", []),
        )

    for img_data in data.get("images", []):
        script = ImageScript(
            image_id=img_data.get("image_id", ""),
            image_role=img_data.get("image_role", ""),
            content_goal=img_data.get("content_goal", ""),
            visual_goal=img_data.get("visual_goal", ""),
            visual_composition=img_data.get("visual_composition", ""),
            copy_density=img_data.get("copy_density", "none"),
            copy_candidate=img_data.get("copy_candidate", ""),
            brand_style=img_data.get("brand_style", ""),
            avoid_pattern=img_data.get("avoid_pattern", ""),
            proof_needed=img_data.get("proof_needed", ""),
            designer_notes=img_data.get("designer_notes", ""),
            voc_anchor=img_data.get("voc_anchor", []),
            scene_context=img_data.get("scene_context"),
        )
        brief.images.append(script)

    brief.scene_image_map = data.get("scene_image_map", {})
    brief.testing_plan = data.get("testing_plan")
    return brief


def save_image_brief(brief: ImageStrategyBrief, output_path: Path):
    """Serialize ImageStrategyBrief to JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "meta": {
            "version": "v3",
            "asin": brief.product_asin,
            "generated_at": brief.generated_at,
        },
        "overall_strategy": brief.overall_strategy,
        "buyer_visual_needs": brief.buyer_visual_needs,
        "competitor_visual_context": brief.competitor_visual_context,
        "images": [],
        "scene_image_map": brief.scene_image_map,
    }

    # Serialize testing_plan if present
    if brief.testing_plan:
        data["testing_plan"] = brief.testing_plan

    # Serialize style_lock if present
    if brief.style_lock:
        data["style_lock"] = {
            "palette_primary": brief.style_lock.palette_primary,
            "palette_secondary": brief.style_lock.palette_secondary,
            "palette_accent": brief.style_lock.palette_accent,
            "palette_neutrals": brief.style_lock.palette_neutrals,
            "color_temperature": brief.style_lock.color_temperature,
            "white_balance_k": brief.style_lock.white_balance_k,
            "font_headline": brief.style_lock.font_headline,
            "font_body": brief.style_lock.font_body,
            "font_icon_style": brief.style_lock.font_icon_style,
            "lighting_key": brief.style_lock.lighting_key,
            "lighting_direction": brief.style_lock.lighting_direction,
            "lighting_fill": brief.style_lock.lighting_fill,
            "shadow_style": brief.style_lock.shadow_style,
            "composition_layout": brief.style_lock.composition_layout,
            "composition_frame_margin": brief.style_lock.composition_frame_margin,
            "background_style": brief.style_lock.background_style,
            "background_description": brief.style_lock.background_description,
            "logo_placement": brief.style_lock.logo_placement,
            "forbidden_elements": brief.style_lock.forbidden_elements,
        }
    for img in brief.images:
        data["images"].append({
            "image_id": img.image_id,
            "image_role": img.image_role,
            "content_goal": img.content_goal,
            "visual_goal": img.visual_goal,
            "visual_composition": img.visual_composition,
            "copy_density": img.copy_density,
            "copy_candidate": img.copy_candidate,
            "brand_style": img.brand_style,
            "avoid_pattern": img.avoid_pattern,
            "proof_needed": img.proof_needed,
            "designer_notes": img.designer_notes,
            "voc_anchor": img.voc_anchor,
            "scene_context": img.scene_context,
        })
    output_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print(f"  [OK] Image strategy brief saved: {output_path}")


# ═══════════════════════════════════════════════════════════════
# Brief Integrity Check — validates the brief itself, not the
# images it describes. v3 produces briefs (execution instructions),
# not rendered images, so we check internal completeness and
# VOC traceability, not visual compliance.
# ═══════════════════════════════════════════════════════════════

# Required fields every ImageScript must have non-empty
REQUIRED_FIELDS = [
    "image_id", "image_role", "content_goal", "visual_goal",
    "visual_composition", "copy_density", "proof_needed",
]

# Valid image roles — exactly these 7 must all be present
EXPECTED_ROLES = {
    "main", "trust", "compatibility", "scenario",
    "differentiation", "boundary", "social_proof",
}

# Minimum viable content length (chars) for key text fields
MIN_CONTENT_GOAL_LEN = 30
MIN_VISUAL_COMPOSITION_LEN = 30
SCENE_CONTEXT_KEYS = {
    "person": ("person", "人物"),
    "moment": ("moment", "时刻"),
    "environment": ("environment", "环境"),
    "constraint": ("constraint", "约束"),
    "action": ("action", "行为"),
    "task": ("task", "任务"),
    "result": ("result", "结果"),
}


def run_brief_integrity_check(brief: ImageStrategyBrief) -> dict:
    """Check the brief's internal completeness and consistency.

    Checks that matter for a brief (execution instruction):
    - Are all 10 fields filled per image?
    - Does each content_goal trace to VOC evidence?
    - Is the style_lock present and complete?
    - Are all 7 image roles present?
    - Is copy_density internally consistent with copy_candidate?

    Returns a dict report with pass/fail and per-image issues.
    """
    issues = []
    image_results = []

    # ── Brief-level checks ──
    if not brief.overall_strategy or len(brief.overall_strategy) < 20:
        issues.append({
            "level": "brief", "severity": "blocker",
            "rule": "overall_strategy_missing",
            "detail": "overall_strategy is missing or too short (<20 chars). "
                      "The designer needs a strategy summary to understand the brief's intent.",
        })

    if brief.style_lock is None:
        issues.append({
            "level": "brief", "severity": "blocker",
            "rule": "style_lock_missing",
            "detail": "style_lock is absent. Without it, 7 images + A+ modules "
                      "may have 12 different visual styles. See ecom-details-image "
                      "Campaign Style Lock for the methodology reference.",
        })
    elif not brief.style_lock.palette_primary:
        issues.append({
            "level": "brief", "severity": "warning",
            "rule": "style_lock_incomplete",
            "detail": "style_lock exists but palette_primary is empty. "
                      "At minimum, lock the primary color and font choices.",
        })

    if len(brief.images) != 7:
        issues.append({
            "level": "brief", "severity": "blocker",
            "rule": "image_count_wrong",
            "detail": f"Expected exactly 7 images, got {len(brief.images)}.",
        })

    # ── Role coverage check ──
    present_roles = {img.image_role for img in brief.images}
    missing_roles = EXPECTED_ROLES - present_roles
    extra_roles = present_roles - EXPECTED_ROLES
    if missing_roles:
        issues.append({
            "level": "brief", "severity": "blocker",
            "rule": "missing_image_roles",
            "detail": f"Missing roles: {missing_roles}. "
                      f"Every brief must cover all 7 buyer decision journey roles.",
        })
    if extra_roles:
        issues.append({
            "level": "brief", "severity": "warning",
            "rule": "unknown_image_roles",
            "detail": f"Unknown roles: {extra_roles}. "
                      f"Stick to the 7 standard roles for consistency.",
        })

    # ── Per-image checks ──
    for img in brief.images:
        img_issues = []

        # 10-field completeness
        for field in REQUIRED_FIELDS:
            value = getattr(img, field, None)
            if not value or (isinstance(value, str) and not value.strip()):
                img_issues.append({
                    "severity": "blocker",
                    "rule": f"field_empty:{field}",
                    "detail": f"Required field '{field}' is empty. "
                              f"A designer cannot execute without this instruction.",
                })

        # content_goal length
        if img.content_goal and len(img.content_goal) < MIN_CONTENT_GOAL_LEN:
            img_issues.append({
                "severity": "warning",
                "rule": "content_goal_too_short",
                "detail": f"content_goal is only {len(img.content_goal)} chars. "
                          f"Aim for ≥{MIN_CONTENT_GOAL_LEN} — the designer needs "
                          f"enough context to make decisions.",
            })

        # visual_composition length
        if img.visual_composition and len(img.visual_composition) < MIN_VISUAL_COMPOSITION_LEN:
            img_issues.append({
                "severity": "warning",
                "rule": "visual_composition_too_short",
                "detail": f"visual_composition is only {len(img.visual_composition)} chars. "
                          f"Aim for ≥{MIN_VISUAL_COMPOSITION_LEN} — be specific enough "
                          f"for a photographer to execute without asking follow-up questions.",
            })

        # VOC anchoring
        if not img.voc_anchor:
            img_issues.append({
                "severity": "warning",
                "rule": "voc_anchor_missing",
                "detail": "voc_anchor is empty. Every content_goal should trace to "
                          "at least one review_id. Without it, the brief is marketing "
                          "opinion, not VOC-driven.",
            })

        # copy_density vs copy_candidate consistency
        if img.copy_density == "none" and img.copy_candidate and img.copy_candidate.strip():
            img_issues.append({
                "severity": "blocker",
                "rule": "copy_consistency",
                "detail": f"copy_density=none but copy_candidate has text. "
                          f"Clear copy_candidate or set copy_density=minimal_label/infographic.",
            })
        if img.copy_density in ("minimal_label", "infographic") and \
           (not img.copy_candidate or not img.copy_candidate.strip()):
            img_issues.append({
                "severity": "warning",
                "rule": "copy_consistency",
                "detail": f"copy_density={img.copy_density} but copy_candidate is empty. "
                          f"The designer needs the actual text to include.",
            })

        # proof_needed validity
        valid_proofs = {"real_photography", "test_certification",
                        "structural_diagram", "comparison_shot"}
        if img.proof_needed and img.proof_needed not in valid_proofs:
            img_issues.append({
                "severity": "warning",
                "rule": "unknown_proof_type",
                "detail": f"proof_needed='{img.proof_needed}' is not a recognized type. "
                          f"Use one of: {valid_proofs}.",
            })

        # brand_style should reference style_lock if it exists
        if brief.style_lock and img.brand_style:
            # Heuristic: check if brand_style is just repeating the lock vs free-form
            if len(img.brand_style) < 15:
                img_issues.append({
                    "severity": "warning",
                    "rule": "brand_style_too_short",
                    "detail": "brand_style is very short. Should reference specific "
                              "values from style_lock (e.g. 'use palette_primary + "
                              "font_headline from style_lock').",
                })

        # The scenario image must be a real buyer-task scene, not generic lifestyle art.
        if img.image_role == "scenario":
            scene_context = (img.scene_context or "").lower()
            missing_scene_keys = [
                label for label, aliases in SCENE_CONTEXT_KEYS.items()
                if not any(alias in scene_context for alias in aliases)
            ]
            if missing_scene_keys:
                img_issues.append({
                    "severity": "blocker",
                    "rule": "scenario_context_incomplete",
                    "detail": "scenario image needs an evidence-backed scene_context with "
                              f"{', '.join(missing_scene_keys)}. Use explicit labels such as "
                              "person=... | moment=... | environment=... | constraint=... | "
                              "action=... | task=... | result=...",
                })

        result = {
            "image_id": img.image_id,
            "role": img.image_role,
            "passed": len([i for i in img_issues if i["severity"] == "blocker"]) == 0,
            "issues": img_issues,
        }
        image_results.append(result)
        issues.extend([{**i, "level": img.image_id} for i in img_issues])

    blockers = [i for i in issues if i["severity"] == "blocker"]
    warnings = [i for i in issues if i["severity"] == "warning"]

    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "overall_pass": len(blockers) == 0,
        "total_issues": len(issues),
        "blockers": len(blockers),
        "warnings": len(warnings),
        "image_results": image_results,
        "all_issues": issues,
    }


def print_brief_integrity_report(report: dict) -> None:
    """Print a human-readable brief integrity report."""
    print("\n" + "=" * 60)
    print("  BRIEF INTEGRITY CHECK")
    print("=" * 60)
    status = "✅ PASS" if report["overall_pass"] else "❌ FAIL"
    print(f"  Overall: {status}")
    print(f"  Issues: {report['blockers']} blockers, "
          f"{report['warnings']} warnings\n")

    for r in report["image_results"]:
        if not r["issues"]:
            print(f"  {r['image_id']} ({r['role']}): ✅")
        else:
            status = "❌" if not r["passed"] else "⚠️"
            print(f"  {r['image_id']} ({r['role']}): {status}")
            for issue in r["issues"]:
                icon = "🔴" if issue["severity"] == "blocker" else "🟡"
                print(f"    {icon} [{issue['rule']}] {issue['detail']}")

    print("=" * 60 + "\n")

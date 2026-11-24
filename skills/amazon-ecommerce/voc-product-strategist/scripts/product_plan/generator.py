"""Product-development branch for VOC analysis."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List


REQUIRED_TOP_LEVEL = [
    "opportunity_routing",
    "product_concepts",
    "bundle_architecture",
    "prototype_validation_plan",
    "current_listing_exclusions",
]


def load_prompt() -> str:
    prompt_path = Path(__file__).parent / "prompts" / "product_development_system.md"
    return prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""


def parse_product_development_plan(raw_output: str | Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(raw_output, dict):
        data = raw_output
    else:
        try:
            data = json.loads(raw_output)
        except json.JSONDecodeError:
            match = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw_output)
            if not match:
                raise ValueError("Could not parse product development output")
            data = json.loads(match.group(1))
    if not isinstance(data, dict):
        raise ValueError("Product development output must be a JSON object")
    data.setdefault("analysis_intent", "product_development")
    data.setdefault("recommended_target", {})
    for key in REQUIRED_TOP_LEVEL:
        data.setdefault(key, [])
    data.setdefault("evidence_boundary", {})
    return data


def run_plan_integrity_check(plan: Dict[str, Any]) -> Dict[str, Any]:
    checks: List[Dict[str, Any]] = []
    for key in REQUIRED_TOP_LEVEL:
        value = plan.get(key)
        passed = isinstance(value, list)
        checks.append({
            "check": f"required:{key}",
            "passed": passed,
            "detail": "present" if passed else "missing or wrong type",
        })

    routing = plan.get("opportunity_routing", [])
    checks.append({
        "check": "opportunity_routing:non_empty",
        "passed": bool(routing),
        "detail": "at least one finding must be routed, including insufficient_evidence",
    })

    recommended = plan.get("recommended_target", {})
    has_candidates = bool(plan.get("product_concepts") or plan.get("bundle_architecture"))
    recommendation_ok = not has_candidates or bool(
        recommended.get("concept_id") or recommended.get("sku_id")
    )
    checks.append({
        "check": "recommended_target:selected_when_candidates_exist",
        "passed": recommendation_ok,
        "detail": "select one future product/SKU before downstream creative generation",
    })

    concept_evidence_ok = True
    for concept in plan.get("product_concepts", []):
        if not concept.get("evidence") or not concept.get("proof_needed"):
            concept_evidence_ok = False
            break
    checks.append({
        "check": "product_concepts:evidence_and_proof",
        "passed": concept_evidence_ok,
        "detail": "each concept needs VOC evidence and a validation requirement",
    })

    bundle_evidence_ok = True
    for bundle in plan.get("bundle_architecture", []):
        if not bundle.get("voc_anchors") or not bundle.get("validation_needed"):
            bundle_evidence_ok = False
            break
    checks.append({
        "check": "bundle_architecture:evidence_and_validation",
        "passed": bundle_evidence_ok,
        "detail": "each bundle needs VOC anchors and validation boundaries",
    })

    listing_exclusions = plan.get("current_listing_exclusions", [])
    checks.append({
        "check": "current_listing:future_concepts_excluded",
        "passed": isinstance(listing_exclusions, list) and bool(listing_exclusions),
        "detail": "future concepts must be explicitly blocked from the current listing",
    })
    return {
        "passed": all(item["passed"] for item in checks),
        "checks": checks,
    }


def select_development_target(
    plan: Dict[str, Any], target_id: str = ""
) -> Dict[str, Any]:
    """Select one future concept/SKU so downstream outputs cannot mix products."""
    concepts = plan.get("product_concepts", [])
    bundles = plan.get("bundle_architecture", [])
    recommended = plan.get("recommended_target", {}) or {}

    requested = target_id.strip()
    concept_id = requested or recommended.get("concept_id", "")
    sku_id = requested or recommended.get("sku_id", "")

    selected_concept = next(
        (item for item in concepts if item.get("concept_id") == concept_id), None
    )
    selected_bundle = next(
        (item for item in bundles if item.get("sku_id") == sku_id), None
    )

    if requested and selected_bundle and not selected_concept:
        linked_ids = selected_bundle.get("based_on_concept_ids", [])
        selected_concept = next(
            (item for item in concepts if item.get("concept_id") in linked_ids), None
        )
    if requested and selected_concept and not selected_bundle:
        selected_bundle = next(
            (
                item for item in bundles
                if selected_concept.get("concept_id") in item.get("based_on_concept_ids", [])
            ),
            None,
        )

    if not selected_concept and concepts:
        selected_concept = next(
            (item for item in concepts if item.get("status") != "rejected"), concepts[0]
        )
    if not selected_bundle and bundles:
        selected_bundle = next(
            (item for item in bundles if item.get("status") != "rejected"), bundles[0]
        )

    resolved_id = (
        (selected_bundle or {}).get("sku_id")
        or (selected_concept or {}).get("concept_id")
        or ""
    )
    return {
        "target_id": resolved_id,
        "concept": selected_concept or {},
        "bundle": selected_bundle or {},
        "selection_rationale": recommended.get("rationale", ""),
    }


def _to_markdown(plan: Dict[str, Any]) -> str:
    lines = ["# VOC 驱动的新品与组套开发方案", ""]
    lines.append("> 本文件服务于未来产品开发，不是当前老链接的可发布文案。")
    lines.extend(["", "## 机会路由", ""])
    for item in plan.get("opportunity_routing", []):
        lines.append(
            f"- **{item.get('finding', '未命名发现')}** → `{item.get('route', '')}`："
            f"{item.get('reason', '')}"
        )
    lines.extend(["", "## 产品概念", ""])
    for index, item in enumerate(plan.get("product_concepts", []), 1):
        lines.extend([
            f"### P{index} {item.get('concept_name', '未命名产品概念')}",
            f"- 场景：{item.get('target_scene', '')}",
            f"- 任务：{item.get('job', '')}",
            f"- 当前失败：{item.get('failure_mode', '')}",
            f"- 产品回应：{item.get('product_response', '')}",
            f"- 待验证：{item.get('proof_needed', '')}",
            "",
        ])
    lines.extend(["## 组套架构", ""])
    for index, item in enumerate(plan.get("bundle_architecture", []), 1):
        lines.extend([
            f"### S{index} {item.get('sku_name', '未命名组套')}",
            f"- 目标场景：{item.get('target_scene', '')}",
            f"- 任务链：{item.get('task_chain', '')}",
            f"- 包含：{json.dumps(item.get('included_components', []), ensure_ascii=False)}",
            f"- 待验证：{item.get('validation_needed', '')}",
            "",
        ])
    lines.extend(["## 当前老链接禁入项", ""])
    for item in plan.get("current_listing_exclusions", []):
        lines.append(f"- {item}")
    return "\n".join(lines)


def save_product_development_outputs(plan: Dict[str, Any], output_dir: Path) -> Dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    full_path = output_dir / "product_development_brief.json"
    bundle_path = output_dir / "bundle_architecture.json"
    validation_path = output_dir / "prototype_validation_plan.json"
    markdown_path = output_dir / "product_development_brief.md"

    full_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    bundle_path.write_text(
        json.dumps({"bundle_architecture": plan.get("bundle_architecture", [])}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    validation_path.write_text(
        json.dumps({"prototype_validation_plan": plan.get("prototype_validation_plan", [])}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    markdown_path.write_text(_to_markdown(plan), encoding="utf-8")
    return {
        "product_development_brief": full_path,
        "bundle_architecture": bundle_path,
        "prototype_validation_plan": validation_path,
        "markdown": markdown_path,
    }

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Validate and export a product development plan")
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plan = parse_product_development_plan(args.plan.read_text(encoding="utf-8-sig"))
    result = run_plan_integrity_check(plan)
    if not result["passed"]:
        parser.exit(2, json.dumps(result, ensure_ascii=False) + "\n")
    save_product_development_outputs(plan, args.output)

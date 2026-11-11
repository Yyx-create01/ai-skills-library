"""Generate future-SKU creative assets after a development target is selected."""

import json
from pathlib import Path
from typing import Any, Callable, Dict

from .generator import select_development_target


def build_new_product_generation_contract(
    development_plan: Dict[str, Any],
    development_stage: str = "concept",
    target_id: str = "",
) -> Dict[str, Any]:
    target = select_development_target(development_plan, target_id)
    publication_status = (
        "publish_candidate" if development_stage == "validated"
        else "draft_unvalidated"
    )
    gates_passed = development_stage == "validated"
    publish_gates = [
        {"gate_id": "G1", "gate": "problem_proven", "status": "passed" if gates_passed else "pending"},
        {"gate_id": "G2", "gate": "response_route_selected", "status": "passed" if gates_passed else "blocked"},
        {"gate_id": "G3", "gate": "prototype_tested", "status": "passed" if gates_passed else "blocked"},
        {"gate_id": "G4", "gate": "task_test_passed", "status": "passed" if gates_passed else "blocked"},
        {"gate_id": "G5", "gate": "product_definition_approved", "status": "passed" if gates_passed else "blocked"},
    ]
    return {
        "generation_target": "future_product_or_bundle",
        "development_stage": development_stage,
        "publication_status": publication_status,
        "creative_output_level": (
            "publish_candidate" if gates_passed else "internal_wireframe_only"
        ),
        "publish_gates": publish_gates,
        "selected_target": target,
        "current_listing_separation": (
            "These outputs describe a future SKU. They must not overwrite or be merged "
            "into current-product image, A+, or Listing files."
        ),
        "claim_policy": (
            "At concept/prototype stage, future features may appear only in internal draft "
            "creative with conditional claim-ledger status and explicit proof_needed. At "
            "validated stage, publication still requires exact verified product facts and "
            "all normal integrity checks."
        ),
    }


def _target_prompt_section(contract: Dict[str, Any]) -> str:
    contract_json = json.dumps(contract, ensure_ascii=False, indent=2)
    return f"""

## Future Product Generation Contract

```json
{contract_json}
```

Generate for the single selected future target only. Do not describe the current
product. Do not combine unrelated concepts or SKUs. This is an internal development
draft unless publication_status is `publish_candidate`.

For concept/prototype stages:
- Future features and included components must carry conditional status and proof_needed.
- Do not present certifications, dimensions, materials, compatibility, or performance as verified facts.
- Image and A+ outputs may only define internal wireframes, evidence slots, and content allocation.
- Do not generate a publishable title, Item Highlights, Bullet Points, description, or search terms.
- Publishable image, A+, and Listing work starts only after all five publish_gates pass.
"""


def generate_new_product_outputs(
    generate_json: Callable[[str, str], Dict[str, Any]],
    voc_context: Dict[str, Any],
    development_plan: Dict[str, Any],
    output_dir: Path,
    development_stage: str = "concept",
    target_id: str = "",
) -> Dict[str, Any]:
    contract = build_new_product_generation_contract(
        development_plan, development_stage, target_id
    )
    if not contract["selected_target"].get("target_id"):
        raise ValueError("No product concept or bundle target is available for downstream generation")

    output_dir.mkdir(parents=True, exist_ok=True)
    context = {
        **voc_context,
        "development_plan": development_plan,
        "new_product_generation_contract": contract,
    }
    context_json = json.dumps(context, ensure_ascii=False, indent=2)
    target_section = _target_prompt_section(contract)
    target_product_id = contract["selected_target"]["target_id"]
    results: Dict[str, Any] = {"contract": contract, "paths": {}, "integrity": {}}

    from src.image_strategy.generator import (
        load_prompt as image_load_prompt,
        parse_image_brief,
        run_brief_integrity_check,
        save_image_brief,
    )

    image_prompt = (
        image_load_prompt() + target_section
        + f"\n## VOC and Development Data\n```json\n{context_json}\n```\n"
        + "Generate the future product image_strategy_brief JSON now."
    )
    image_result = generate_json(image_prompt, "new_product_image_strategy")
    if image_result:
        brief = parse_image_brief(json.dumps(image_result), product_asin=target_product_id)
        image_path = output_dir / "new_product_image_strategy_brief.json"
        save_image_brief(brief, image_path)
        results["paths"]["image_strategy"] = image_path
        results["integrity"]["image_strategy"] = run_brief_integrity_check(brief)

    from src.aplus_strategy.generator import (
        load_prompt as aplus_load_prompt,
        parse_aplus_plan,
        save_aplus_plan,
    )

    aplus_prompt = (
        aplus_load_prompt() + target_section
        + f"\n## VOC and Development Data\n```json\n{context_json}\n```\n"
        + "Generate the future product aplus_content_plan JSON now."
    )
    aplus_result = generate_json(aplus_prompt, "new_product_aplus_plan")
    if aplus_result:
        plan = parse_aplus_plan(json.dumps(aplus_result), product_asin=target_product_id)
        aplus_path = output_dir / "new_product_aplus_content_plan.json"
        save_aplus_plan(plan, aplus_path)
        results["paths"]["aplus_plan"] = aplus_path

    from src.listing_generator.generator import (
        load_prompt as listing_load_prompt,
        parse_listing_copy,
        run_copy_integrity_check,
        save_listing_copy,
        save_listing_copy_markdown,
    )

    if contract["publication_status"] == "publish_candidate":
        listing_prompt = (
            listing_load_prompt() + target_section
            + "\nFor claim_ledger entries sourced from the development contract, use evidence_type "
              "`development_contract`, evidence references such as concept_id/sku_id, exact "
              "usage boundaries, and proof_needed.\n"
            + f"\n## VOC and Development Data\n```json\n{context_json}\n```\n"
            + "Generate the future product listing_copy JSON now."
        )
        listing_result = generate_json(listing_prompt, "new_product_listing_copy")
        if listing_result:
            listing = parse_listing_copy(json.dumps(listing_result), product_asin=target_product_id)
            listing.generation_mode = f"new_product_{development_stage}"
            listing.compliance_report = {
                **(listing.compliance_report or {}),
                "publication_status": contract["publication_status"],
                "development_stage": development_stage,
                "selected_target_id": target_product_id,
            }
            listing_path = output_dir / "new_product_listing_copy.json"
            listing_md_path = output_dir / "new_product_listing_copy.md"
            save_listing_copy(listing, listing_path)
            save_listing_copy_markdown(listing, listing_md_path)
            results["paths"]["listing_copy"] = listing_path
            results["paths"]["listing_markdown"] = listing_md_path
            results["integrity"]["listing_copy"] = run_copy_integrity_check(listing)
    else:
        blocked_listing = {
            "generation_status": "blocked",
            "publication_status": contract["publication_status"],
            "creative_output_level": contract["creative_output_level"],
            "selected_target_id": target_product_id,
            "blocked_reason": (
                "Publishable Listing copy is blocked until problem proof, response-route "
                "selection, prototype testing, task testing, and product-definition approval pass."
            ),
            "publishable_copy": None,
            "content_allocator_wireframe": [
                "Title: exact approved product type, compatibility, and verified contents",
                "Item Highlights: approved task value without conditional claims",
                "Bullet 1: exact BOM and quantity",
                "Bullet 2: validated selection and compatibility window",
                "Bullet 3: validated workflow and result check",
                "Bullet 4: evidence-backed scenes and task progress",
                "Bullet 5: verified usage and environment boundaries",
            ],
        }
        listing_path = output_dir / "new_product_listing_copy.json"
        listing_path.write_text(
            json.dumps(blocked_listing, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        results["paths"]["listing_copy"] = listing_path
        results["integrity"]["listing_copy"] = {
            "passed": True,
            "status": "generation_intentionally_blocked",
        }

    manifest_path = output_dir / "new_product_generation_contract.json"
    manifest_path.write_text(
        json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    results["paths"]["generation_contract"] = manifest_path
    return results

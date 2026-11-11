import json
import tempfile
import unittest
from pathlib import Path

from src.product_development.generator import (
    load_prompt,
    parse_product_development_plan,
    run_plan_integrity_check,
    save_product_development_outputs,
    select_development_target,
)
from src.product_development.downstream import build_new_product_generation_contract
from src.prompts.manager import build_insights_prompt, get_active_chapters


class AnalysisIntentTests(unittest.TestCase):
    def test_default_chapter_route_remains_listing_optimization(self):
        chapters = get_active_chapters()

        self.assertIn(19, chapters)
        self.assertIn(20, chapters)
        self.assertIn(22, chapters)
        self.assertNotIn(23, chapters)
        self.assertNotIn(24, chapters)

    def test_listing_intent_only_loads_listing_output_chapters(self):
        chapters = get_active_chapters({
            "intent_listing": True,
            "intent_development": False,
        })

        self.assertIn(19, chapters)
        self.assertIn(20, chapters)
        self.assertIn(22, chapters)
        self.assertNotIn(23, chapters)
        self.assertNotIn(24, chapters)

    def test_development_intent_excludes_listing_output_chapters(self):
        chapters = get_active_chapters({
            "intent_listing": False,
            "intent_development": True,
        })

        self.assertNotIn(19, chapters)
        self.assertNotIn(20, chapters)
        self.assertNotIn(22, chapters)
        self.assertIn(23, chapters)
        self.assertIn(24, chapters)
        self.assertIn(21, chapters)

    def test_both_intent_loads_both_branches(self):
        chapters = get_active_chapters({
            "intent_listing": True,
            "intent_development": True,
        })

        for chapter in (19, 20, 22, 23, 24):
            self.assertIn(chapter, chapters)

    def test_prompt_declares_intent_as_output_contract(self):
        prompt = build_insights_prompt(
            stats={"total": 0, "tagged": 0, "dimensional_stats": {}, "scene_analysis": {}},
            personas=[],
            samples=[],
            asin="B000INTENT",
            chapters=[],
            context={
                "analysis_intent": "product_development",
                "intent_listing": False,
                "intent_development": True,
            },
        )

        self.assertIn("product_development", prompt)
        self.assertIn("不得生成或改写老链接", prompt)

    def test_product_development_outputs_remain_separate(self):
        plan = parse_product_development_plan({
            "recommended_target": {
                "concept_id": "P1",
                "sku_id": "S1",
                "rationale": "strongest task-chain evidence",
            },
            "opportunity_routing": [{
                "finding": "buyers separately purchase a matching tool",
                "route": "new_bundle",
                "evidence": ["R1"],
            }],
            "product_concepts": [{
                "concept_id": "P1",
                "concept_name": "task-specific connector kit",
                "target_scene": "trailer wiring repair",
                "job": "complete the repair without another purchase",
                "failure_mode": "missing matching tool",
                "product_response": "future kit concept",
                "evidence": ["R1"],
                "proof_needed": "prototype task test",
            }],
            "bundle_architecture": [{
                "sku_id": "S1",
                "based_on_concept_ids": ["P1"],
                "sku_name": "trailer repair starter kit",
                "target_scene": "trailer wiring repair",
                "task_chain": "strip, crimp, seal, inspect",
                "included_components": [],
                "voc_anchors": ["R1"],
                "validation_needed": "component and quantity validation",
            }],
            "prototype_validation_plan": [{
                "validation_id": "V1",
                "concept_or_sku_id": "S1",
                "method": "task completion test",
            }],
            "current_listing_exclusions": [
                "Do not claim the current product includes a crimping tool."
            ],
        })

        integrity = run_plan_integrity_check(plan)
        self.assertTrue(integrity["passed"])

        with tempfile.TemporaryDirectory() as tmpdir:
            paths = save_product_development_outputs(plan, Path(tmpdir))
            bundle = json.loads(paths["bundle_architecture"].read_text(encoding="utf-8"))

        self.assertIn("bundle_architecture", bundle)
        self.assertNotIn("listing_copy", plan)

        target = select_development_target(plan, "S1")
        self.assertEqual(target["target_id"], "S1")
        self.assertEqual(target["concept"]["concept_id"], "P1")

    def test_future_product_contract_gates_publication_by_stage(self):
        plan = {
            "recommended_target": {"concept_id": "P1", "sku_id": "S1"},
            "product_concepts": [{"concept_id": "P1", "status": "concept"}],
            "bundle_architecture": [{
                "sku_id": "S1",
                "based_on_concept_ids": ["P1"],
                "status": "concept",
            }],
        }

        concept_contract = build_new_product_generation_contract(plan, "concept")
        validated_contract = build_new_product_generation_contract(plan, "validated")

        self.assertEqual(concept_contract["selected_target"]["target_id"], "S1")
        self.assertEqual(concept_contract["publication_status"], "draft_unvalidated")
        self.assertEqual(validated_contract["publication_status"], "publish_candidate")
        self.assertEqual(concept_contract["creative_output_level"], "internal_wireframe_only")
        self.assertEqual(len(concept_contract["publish_gates"]), 5)
        self.assertTrue(all(
            gate["status"] == "passed" for gate in validated_contract["publish_gates"]
        ))
        self.assertIn("must not overwrite", concept_contract["current_listing_separation"])

    def test_development_prompt_blocks_current_listing_leakage(self):
        prompt = load_prompt()

        self.assertIn("current_listing_exclusions", prompt)
        self.assertIn("Do not generate image copy, A+ copy, Listing copy", prompt)
        self.assertIn("cannot establish demand", prompt)


if __name__ == "__main__":
    unittest.main()

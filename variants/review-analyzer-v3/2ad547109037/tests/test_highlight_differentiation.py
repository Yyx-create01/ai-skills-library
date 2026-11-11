import unittest

from build_heat_shrink_listing_copy import (
    build_asin_differentiator_candidates,
    build_highlights,
    build_key_feature_fallback,
    differentiation_status,
    specific_scene_phrase,
    validate_highlights_alignment,
)


class HighlightDifferentiationTests(unittest.TestCase):
    def test_competitor_common_feature_is_not_a_differentiator(self):
        self.assertEqual(differentiation_status(True, 4, 4), "category_common")
        self.assertEqual(differentiation_status(True, 4, 0), "verified_differentiator")

    def test_single_specific_story_does_not_outscore_repeatable_scene(self):
        scene = {
            "id": "automotive_wiring",
            "review_ids": ["R1", "R2", "R3"],
        }
        ledger = {
            "R1": {"body": "Used these for one box truck conversion"},
            "R2": {"body": "Used for general vehicle electrical repair"},
            "R3": {"body": "Used for another vehicle electrical repair"},
        }

        phrase, specificity, refs, score = specific_scene_phrase(scene, "mixed", ledger)

        self.assertEqual(phrase, "Truck Conversion Wiring")
        self.assertEqual(specificity, 2)
        self.assertEqual(refs, ["R1"])
        self.assertLess(score, 7)

    def test_removable_bins_lead_before_scene_and_common_facts(self):
        facts = {
            "family": "mixed",
            "package": "Storage Case",
            "confirmed_brazed_seam": True,
            "confirmed_ip67": True,
            "confirmed_shrink_ratio": "3:1",
            "confirmed_tinned_copper": True,
            "confirmation_source": "product_owner_confirmation_2026-07-23",
            "current_title": "Example Heat Shrink Wire Connector Kit",
            "category": "盒装混装热缩-蓝黄",
        }
        fields = {"标题": facts["current_title"]}
        feature_ids = ["removable_bins", "brazed_seam", "ip67", "three_to_one", "tinned_copper", "storage_case"]
        matrix = []
        for feature_id in feature_ids:
            matrix.append({
                "feature_id": feature_id,
                "own_confirmed_all_children": True,
                "differentiation_status": "verified_differentiator" if feature_id in {"removable_bins", "brazed_seam"} else "category_common",
                "weight": 100,
                "competitor_examples": [],
                "visual_evidence_refs": ["image:test"] if feature_id == "removable_bins" else [],
            })
        strategy = {
            "feature_matrix": matrix,
            "selected_features": ["removable_bins", "brazed_seam"],
            "selected_scenes": [{
                "phrase": "Custom Vehicle Harness Rewiring",
                "scene_id": "automotive_wiring",
                "evidence_scope": "direct_deep_voc",
                "review_ids": ["R1", "R2"],
                "phrase_source": "US review language",
                "source_text": "rewired a custom vehicle harness",
                "normalization_type": "review action compressed to a natural US task phrase",
                "us_expression_status": "source_anchored_us_task_phrase",
            }],
        }

        phrases, evidence = build_highlights(facts, fields, strategy)

        self.assertEqual(phrases[0], "Removable Storage Bins")
        self.assertEqual(phrases[1], "Brazed-Seam Barrels")
        self.assertEqual(phrases[2], "Custom Vehicle Harness Rewiring")
        self.assertLessEqual(len(", ".join(phrases)), 125)
        self.assertIn("image:test", evidence[0]["evidence_refs"])

    def test_exact_title_owned_product_identity_is_rejected(self):
        evidence = [{
            "phrase": "Ring Terminals",
            "phrase_class": "traffic_term",
            "phrase_source": "target ASIN SellerSprite traffic keyword",
            "source_text": "ring terminals",
            "aba_rank": 597784,
            "normalization_type": "capitalization only",
            "us_expression_status": "real_us_search_query_frontend_readable",
        }]

        result = validate_highlights_alignment(
            "haisstronica Heat Shrink Ring Terminals, 16-14 AWG",
            ["Ring Terminals"],
            evidence,
        )

        self.assertFalse(result["passed"])
        self.assertTrue(any("Title-owned information" in error for error in result["errors"]))

    def test_incremental_search_phrase_may_share_title_roots(self):
        evidence = [
            {
                "phrase": "Brazed-Seam Barrels",
                "phrase_class": "key_product_feature",
                "phrase_source": "US product listing",
                "source_text": "brazed-seam barrels",
                "normalization_type": "capitalization only",
                "us_expression_status": "attested_us_market_expression",
            },
            {
                "phrase": "Marine Ring Terminals",
                "phrase_class": "traffic_term",
                "phrase_source": "target ASIN SellerSprite traffic keyword",
                "source_text": "marine ring terminals",
                "aba_rank": 384125,
                "normalization_type": "capitalization only",
                "us_expression_status": "real_us_search_query_frontend_readable",
            },
        ]

        result = validate_highlights_alignment(
            "haisstronica Heat Shrink Ring Terminals, 16-14 AWG",
            ["Brazed-Seam Barrels", "Marine Ring Terminals"],
            evidence,
        )

        self.assertTrue(result["passed"])

    def test_search_phrase_without_aba_rank_is_not_a_traffic_term(self):
        evidence = [{
            "phrase": "Marine Ring Terminals",
            "phrase_class": "traffic_term",
            "phrase_source": "target ASIN SellerSprite traffic keyword",
            "source_text": "marine ring terminals",
            "normalization_type": "capitalization only",
            "us_expression_status": "real_us_search_query_frontend_readable",
        }]

        result = validate_highlights_alignment(
            "haisstronica Heat Shrink Ring Terminals, 16-14 AWG",
            ["Marine Ring Terminals"],
            evidence,
        )

        self.assertFalse(result["passed"])
        self.assertTrue(any("ABA rank" in error for error in result["errors"]))

    def test_us_expression_provenance_is_required_for_scenarios(self):
        result = validate_highlights_alignment(
            "haisstronica Heat Shrink Ring Terminals, 16-14 AWG",
            ["Trailer Light Repairs"],
            [{"phrase": "Trailer Light Repairs", "phrase_class": "specific_scenario"}],
        )

        self.assertFalse(result["passed"])
        self.assertTrue(any("Missing US-language provenance" in error for error in result["errors"]))

    def test_piggyback_function_becomes_an_asin_level_differentiator(self):
        facts = {
            "family": "piggyback",
            "styles": [],
            "confirmation_source": "current_listing",
        }
        fields = {"五点1": "The piggyback spade connectors easily splits and connects 3 ways"}

        candidates = build_asin_differentiator_candidates(
            facts,
            fields,
            "haisstronica 200PCS Heat Shrink Piggyback Spade Connectors",
        )

        self.assertEqual(candidates[0]["phrase"], "3-Way Tap Connections")
        self.assertEqual(candidates[0]["status"], "product_function_differentiator")

    def test_mixed_assortment_surfaces_incremental_connector_type(self):
        facts = {
            "family": "mixed",
            "styles": ["Ring", "Fork", "Spade", "Bullet", "Butt"],
            "confirmation_source": "current_listing",
        }
        fields = {"五点1": "The kit includes ring, fork, spade, bullet and heat shrink butt connectors"}

        candidates = build_asin_differentiator_candidates(
            facts,
            fields,
            "haisstronica 540PCS Heat Shrink Wire Connectors",
        )

        self.assertEqual(candidates[0]["phrase"], "Bullet Connectors Included")
        self.assertEqual(candidates[0]["status"], "configuration_differentiator")

    def test_common_technical_fallback_is_not_labeled_as_a_differentiator(self):
        facts = {
            "confirmed_shrink_ratio": "3:1",
            "confirmation_source": "product_owner_confirmation",
        }

        candidate = build_key_feature_fallback(facts, {}, "haisstronica Heat Shrink Bullet Connectors")

        self.assertEqual(candidate["phrase"], "3:1 Shrink Ratio")
        self.assertEqual(candidate["phrase_class"], "key_product_feature")
        self.assertEqual(candidate["differentiation_basis"], "not_claimed_as_differentiator")


if __name__ == "__main__":
    unittest.main()

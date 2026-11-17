"""Behavioral tests on synthetic data only; no account or network access."""
import copy
import json
import unittest
from pathlib import Path

import keyword_coverage as k


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1] / "assets/synthetic-example.json").read_text(encoding="utf-8"))

    def row(self, result, term="copper terminal kit"):
        return next(r for r in result["rows"] if r["text"] == term)

    def test_real_set_intersections_and_raw_count(self):
        s = k.audit(self.data)["summary"]
        self.assertEqual(s["raw_pool_records"]["competitor"], 7)
        self.assertEqual(s["unique_pool_terms"]["competitor"], 6)
        self.assertEqual(s["competitor_gap"], 4)
        self.assertEqual(s["candidate_in_gap"], 1)
        self.assertEqual(s["candidate_outside_gap"], 2)
        self.assertEqual(s["gap_outside_candidates"], 3)

    def test_paused_and_other_match_do_not_block_exact_add(self):
        result = k.audit(self.data)
        self.assertEqual(self.row(result, "marine terminal kit")["inactive_exact_ids"], ["40002"])
        self.assertEqual(self.row(result, "spade connector")["enabled_exact_ids"], [])
        self.assertEqual(self.row(result, "spade connector")["other_match_ids"], ["40003"])
        queue = k.queue(result)
        self.assertEqual(len(queue), 3)
        self.assertEqual(next(x for x in queue if x["text"] == "custom long tail")["source"], "constructed")

    def test_enabled_exact_collision_is_rejected(self):
        self.data["decisions"]["copper terminal kit"] = dict(self.data["decisions"]["marine terminal kit"])
        with self.assertRaisesRegex(ValueError, "overlaps enabled Exact"):
            k.audit(self.data)

    def test_weighted_cpc_and_mixed_group(self):
        result = k.audit(self.data)
        perf = self.row(result)["performance"][0]
        self.assertAlmostEqual(perf["ratios"]["cpc"], 50 / 30)
        self.assertAlmostEqual(perf["ratios"]["acos"], 50 / 120)
        self.assertEqual(perf["totals"]["clicks"], 30)
        self.assertIn("mixed_or_unknown_product_scope", perf["flags"])
        self.assertIn("budget_check", perf["flags"])
        self.assertEqual(result["overlapping_windows"], [["history", "recent"]])

    def test_missing_entry_is_unknown_not_zero(self):
        perf = self.row(k.audit(self.data))["performance"][1]
        self.assertIsNone(perf["totals"]["spend"])
        self.assertEqual(perf["known_subtotals"]["spend"], 2)
        self.assertEqual(perf["label"], "unknown")
        self.assertIn("attribution_pending", perf["flags"])

    def test_missing_page_total_or_duplicate_id_fails(self):
        for mutate in (
            lambda b: b["snapshot"]["pages"].pop(),
            lambda b: b["snapshot"]["pages"][1].update(page=3),
            lambda b: b["snapshot"]["pages"][1]["records"][0].update(keyword_id="40001"),
        ):
            data = copy.deepcopy(self.data)
            mutate(data)
            with self.assertRaises(ValueError):
                k.audit(data)

    def test_unreviewed_terms_block_queue(self):
        del self.data["decisions"]["oversized lug"]
        result = k.audit(self.data)
        self.assertFalse(result["ready"])
        self.assertEqual(result["unresolved"], ["oversized lug"])
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            k.queue(result)

    def test_account_group_and_product_evidence_validation(self):
        for mutate in (
            lambda b: b["snapshot"].update(profile_id="99999"),
            lambda b: b["snapshot"]["groups"][0].update(skus=["OTHER"]),
            lambda b: b["windows"][0]["pages"][0]["records"][0].pop("scope_evidence"),
        ):
            data = copy.deepcopy(self.data)
            mutate(data)
            with self.assertRaises(ValueError):
                k.audit(data)

    def test_zero_denominator_remains_null(self):
        for row in self.data["windows"][0]["pages"][0]["records"]:
            row.update(impressions=0, clicks=0, spend=0, orders=0, sales=0)
        perf = self.row(k.audit(self.data))["performance"][0]
        self.assertEqual(perf["label"], "zero_impressions")
        self.assertTrue(all(x is None for x in perf["ratios"].values()))

    def test_unknown_parent_never_counts_as_enabled(self):
        self.data["snapshot"]["pages"][0]["records"][0]["campaign_state"] = "unknown"
        result = k.audit(self.data)
        self.assertEqual(self.row(result)["enabled_exact_ids"], ["40004"])

    def test_bid_ceiling_and_first_subset_validation(self):
        self.data["decisions"]["marine terminal kit"]["bid_ceiling"] = 0.1
        with self.assertRaises(ValueError):
            k.audit(self.data)
        self.setUp()
        self.data["pools"]["first"].append("unexpected first word")
        with self.assertRaisesRegex(ValueError, "subset"):
            k.audit(self.data)

    def test_normalization_preserves_specs_and_singular_plural(self):
        self.assertEqual(k.norm("  WIRE   Connector  "), "wire connector")
        self.assertNotEqual(k.norm("3/8 ring"), k.norm("38 ring"))
        self.assertNotEqual(k.norm("12v connector"), k.norm("12v connectors"))


if __name__ == "__main__":
    unittest.main()

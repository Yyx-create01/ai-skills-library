import unittest

from build_parent_voc_package import _listing_payload, _variant_specs
from src.listing_generator.generator import parse_listing_copy, run_copy_integrity_check


class ListingRuleGateTests(unittest.TestCase):
    def test_boxed_spade_variants_pass_shared_listing_rule_gate(self):
        highlights = set()

        for asin, spec in _variant_specs().items():
            payload = _listing_payload(asin, spec["variant"], spec)
            listing = parse_listing_copy(payload, product_asin=asin)
            report = run_copy_integrity_check(listing)

            self.assertTrue(report["passed"], report["checks"])
            self.assertEqual(report["failed"], 0)
            self.assertEqual(report["warnings"], 1)
            self.assertTrue(any(
                item["check"] == "verified_facts:category_must_answer"
                and item["status"] == "WARN"
                for item in report["checks"]
            ))
            self.assertEqual(len(listing.bullet_points.bullets), 5)
            self.assertNotIn("3 AWG Ranges", listing.item_highlights.text)
            self.assertNotIn("AWG", listing.item_highlights.text)
            self.assertNotIn("Male", listing.item_highlights.text)
            self.assertNotIn("Female", listing.item_highlights.text)
            highlights.add(listing.item_highlights.text)

        self.assertEqual(len(highlights), 1)


if __name__ == "__main__":
    unittest.main()

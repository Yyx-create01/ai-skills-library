import unittest

from build_heat_shrink_listing_copy import (
    analyze_core_keywords,
    build_bullets,
    classify_keyword,
    finalize_keyword_allocation,
    keyword_tail_candidate,
)


def _facts(**overrides):
    facts = {
        "family": "spade",
        "quantity": 100,
        "color": "Blue",
        "awg": "16-14 AWG",
        "stud": "",
        "gender": "Female",
        "styles": [],
    }
    facts.update(overrides)
    return facts


def _item(term, rank=1, orders=10, sales=100, source_type="直接"):
    return {
        "term": term,
        "rank": rank,
        "orders": orders,
        "sales": sales,
        "score": 10,
        "source_type": source_type,
        "source_asin": "TESTASIN",
    }


class CoreKeywordAllocationTests(unittest.TestCase):
    def test_wrong_color_is_reduced_to_compatible_root(self):
        result = classify_keyword(_item("pink female connector"), _facts())

        self.assertEqual(result["eligibility"], "eligible_root_only")
        self.assertEqual(result["sanitized_term"], "female connector")

    def test_wrong_single_gauge_is_removed_from_borrowed_ring_term(self):
        facts = _facts(family="ring", color="Blue", awg="16-14 AWG", stud="5/16 in", gender="")
        result = classify_keyword(_item("10 gauge ring terminal", source_type="同父体借用"), facts)

        self.assertEqual(result["eligibility"], "eligible_root_only")
        self.assertEqual(result["sanitized_term"], "ring terminal")

    def test_tool_and_competitor_brand_terms_are_excluded(self):
        tool = classify_keyword(_item("heat shrink gun"), _facts())
        competitor = classify_keyword(_item("wirefy heat shrink connectors"), _facts())

        self.assertEqual(tool["eligibility"], "excluded")
        self.assertEqual(competitor["eligibility"], "excluded")

    def test_exact_relevance_beats_higher_order_mismatched_phrase_for_title(self):
        record = {
            "status": "全部直接数据",
            "direct_rows": 100,
            "borrowed_from_asin": "",
            "terms": [
                _item("pink female connector", rank=1, orders=1000, sales=10000),
                _item("female spade connector", rank=2, orders=100, sales=1000),
            ],
        }

        analysis = analyze_core_keywords(record, _facts())

        self.assertEqual(analysis["title_keyword_basis"], "female spade connector")
        self.assertEqual(analysis["terms"][1]["assigned_module"], "Title")

    def test_highlight_keyword_tail_requires_information_increment(self):
        analysis = analyze_core_keywords({
            "status": "全部直接数据",
            "direct_rows": 10,
            "borrowed_from_asin": "",
            "terms": [_item("quick disconnect")],
        }, _facts())
        analysis["terms"][0]["seller_sprite_verified"] = True
        analysis["terms"][0]["aba_rank"] = 12521

        candidate = keyword_tail_candidate(
            analysis,
            "haisstronica 100PCS Heat Shrink Female Spade Connectors, 16-14 AWG",
            ["Brazed-Seam Barrels", "Vehicle Electrical Repairs"],
        )

        self.assertEqual(candidate["phrase"], "Quick-Disconnect")

    def test_keyword_ledger_records_actual_visible_coverage(self):
        analysis = analyze_core_keywords({
            "status": "全部直接数据",
            "direct_rows": 10,
            "borrowed_from_asin": "",
            "terms": [_item("female spade connectors")],
        }, _facts())

        finalized = finalize_keyword_allocation(
            analysis,
            "haisstronica Heat Shrink Female Spade Connectors, 16-14 AWG",
            "Brazed-Seam Barrels, Vehicle Electrical Repairs",
            [],
            "",
            "",
        )

        self.assertEqual(finalized["terms"][0]["actual_module"], "Title")
        self.assertEqual(finalized["terms"][0]["coverage_status"], "exact_visible")

    def test_bullets_follow_five_item_no_terminal_punctuation_rule(self):
        facts = _facts(
            package="Refill Pack",
            confirmed_compliance=[],
        )
        strategy = {
            "selected_features": ["brazed_seam"],
            "selected_scenes": [{"phrase": "Trailer Light Repairs"}],
        }

        bullets = build_bullets(facts, strategy)

        self.assertEqual(len(bullets), 5)
        self.assertTrue(all(10 <= len(bullet) <= 255 for bullet in bullets))
        self.assertTrue(all(bullet[-1] not in ".!?;:" for bullet in bullets))


if __name__ == "__main__":
    unittest.main()

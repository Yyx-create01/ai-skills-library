import unittest

from build_heat_shrink_listing_copy import apply_title_keyword_evidence


def _facts(**overrides):
    facts = {
        "family": "spade",
        "quantity": 100,
        "awg": "16-14 AWG",
        "color": "Blue",
        "style_status": "consistent",
    }
    facts.update(overrides)
    return facts


def _evidence(title):
    return {
        "candidate_title": title,
        "main_term": "spade connectors",
    }


class TitleKeywordEvidenceTests(unittest.TestCase):
    def test_piggyback_uses_validated_spade_connector_word_form(self):
        title, status = apply_title_keyword_evidence(
            _facts(family="piggyback", quantity=100, awg="22-10 AWG", color="Red"),
            "fallback",
            _evidence("haisstronica 100PCS 22-10 AWG Heat Shrink Piggyback Spades, Red"),
        )

        self.assertIn("Piggyback Spade Connectors", title)
        self.assertNotIn("Piggyback Spades", title)
        self.assertTrue(status["corrections"])

    def test_bom_conflict_removes_unconfirmed_color_and_size_counts(self):
        title, status = apply_title_keyword_evidence(
            _facts(family="mixed", quantity=660, awg="22-10 AWG", color="Mixed Colors", style_status="inconsistent"),
            "fallback",
            _evidence("haisstronica 660PCS Heat Shrink Wire Connectors, 3 Colors 24 Sizes"),
        )

        self.assertEqual(title, "haisstronica 660PCS Heat Shrink Wire Connectors")
        self.assertNotRegex(title, r"\b(?:Colors?|Sizes?)\b")
        self.assertTrue(any("BOM" in correction for correction in status["corrections"]))

    def test_non_insulated_title_preserves_precise_product_identity(self):
        title, _ = apply_title_keyword_evidence(
            _facts(family="non_insulated", quantity=330, awg="22-10 AWG", color="Mixed Colors"),
            "fallback",
            _evidence("haisstronica 330PCS 22-10 AWG Non Insulated Wire Connectors"),
        )

        self.assertEqual(title, "haisstronica 330PCS 22-10 AWG Non-Insulated Ring and Fork Terminals")

    def test_final_title_never_exceeds_75_characters(self):
        title, _ = apply_title_keyword_evidence(
            _facts(family="piggyback", quantity=100, awg="22-10 AWG", color="Yellow"),
            "fallback",
            _evidence("haisstronica 100PCS 22-10 AWG Heat Shrink Piggyback Spade Connectors, Yellow"),
        )

        self.assertLessEqual(len(title), 75)


if __name__ == "__main__":
    unittest.main()

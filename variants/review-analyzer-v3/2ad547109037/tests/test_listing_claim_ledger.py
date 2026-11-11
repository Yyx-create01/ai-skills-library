import json
import unittest

from src.listing_generator.generator import parse_listing_copy, run_copy_integrity_check
from src.listing_generator.schemas import (
    BulletSection,
    ClaimLedgerEntry,
    DescriptionSection,
    HighlightsSection,
    ListingCopy,
    SearchTermsSection,
    TitleSection,
)


def _build_listing() -> ListingCopy:
    title_text = "Example Wire Connectors Kit, 22-10 AWG"
    highlight_text = "Color-Coded Sizes, Organized Storage Case"
    bullets = [
        "Secure Crimp: Reviewers report stable wire connections after installation.",
        "Compatibility Guide: Match each connector color to the listed wire range.",
        "Garage Repair: Supports routine trailer wiring tasks at a workbench.",
        "Serviceable Connection: Disconnect compatible components without cutting the wire.",
        "Before You Buy: This example connector is not waterproof and must stay within its documented use boundary.",
    ]
    description = "<p>Use the kit for evidence-backed garage wiring tasks within the listed wire range.</p>"

    listing = ListingCopy(
        product_asin="TESTASIN01",
        generated_at="2026-07-17",
        title=TitleSection(text=title_text, char_count=len(title_text)),
        item_highlights=HighlightsSection(text=highlight_text, char_count=len(highlight_text)),
        bullet_points=BulletSection(
            bullets=bullets,
            char_counts=[len(item) for item in bullets],
        ),
        product_description=DescriptionSection(text=description, char_count=len(description)),
        search_terms=SearchTermsSection(
            text="marine eyelet",
            byte_count=len("marine eyelet".encode("utf-8")),
            phrases=["marine eyelet"],
        ),
        voc_anchors={"title": ["SPEC1"], "bullet_points": ["R1", "R2"]},
    )

    module_claims = [
        ("C1", "title", title_text, "product_fact", "product_document", ["SPEC1"]),
        ("C2", "item_highlights", "Color-Coded Sizes", "product_fact", "product_document", ["SPEC2"]),
        ("C2B", "item_highlights", "Organized Storage Case", "product_fact", "product_document", ["SPEC2"]),
        ("C3", "bullet_1", "Reviewers report stable wire connections", "perceived_benefit", "review_pattern", ["R1", "R2"]),
        ("C4", "bullet_2", "Match each connector color to the listed wire range", "usage_boundary", "product_document", ["SPEC3"]),
        ("C5", "bullet_3", "routine trailer wiring tasks at a workbench", "scenario_value", "review_direct", ["R3"]),
        ("C6", "bullet_4", "Disconnect compatible components without cutting the wire", "scenario_value", "review_direct", ["R3"]),
        ("C7", "bullet_5", bullets[4], "usage_boundary", "product_document", ["SPEC4"]),
        ("C8", "product_description", "garage wiring tasks within the listed wire range", "scenario_value", "review_pattern", ["R3", "R4"]),
    ]
    listing.claim_ledger = [
        ClaimLedgerEntry(
            claim_id=claim_id,
            module=module,
            claim_text=claim_text,
            claim_type=claim_type,
            evidence_type=evidence_type,
            evidence_refs=refs,
            boundary="Use only within the listed wire range.",
            status="approved",
            highlight_class=("benefit_led_feature" if module == "item_highlights" else ""),
            decision_role=("comparison_relevant" if module == "item_highlights" else ""),
        )
        for claim_id, module, claim_text, claim_type, evidence_type, refs in module_claims
    ]
    return listing


class ListingClaimLedgerTests(unittest.TestCase):
    def test_number_10_stud_is_not_promotional_number_one_claim(self):
        listing = _build_listing()
        listing.title.text = "Example 100PCS Ring Terminal Kit, 16-14 AWG, #10"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text

        report = run_copy_integrity_check(listing)

        self.assertFalse(any(
            item["check"] == "title:cdq_red_lines" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_parser_recalculates_all_length_metadata(self):
        raw = json.dumps({
            "title": {"text": "Example Kit", "char_count": 1},
            "item_highlights": {"text": "One, Two", "char_count": 999, "phrases": ["wrong"]},
            "bullet_points": {"bullets": ["Label: Body text"], "char_counts": [999]},
            "product_description": {"text": "<p>Text</p>", "char_count": 1},
            "search_terms": {"text": "wire kit", "byte_count": 999},
        })

        listing = parse_listing_copy(raw)

        self.assertEqual(listing.title.char_count, len("Example Kit"))
        self.assertEqual(listing.item_highlights.char_count, len("One, Two"))
        self.assertEqual(listing.item_highlights.phrases, ["One", "Two"])
        self.assertEqual(listing.bullet_points.char_counts, [len("Label: Body text")])
        self.assertEqual(listing.search_terms.byte_count, len("wire kit".encode("utf-8")))

    def test_parser_keeps_claim_ledger_entries(self):
        raw = json.dumps({
            "product_asin": "TESTASIN01",
            "claim_ledger": [{
                "claim_id": "C1",
                "module": "bullet_1",
                "claim_text": "Stable wire connections",
                "claim_type": "perceived_benefit",
                "scene_task_result": "garage repair -> reconnect wire -> working circuit",
                "evidence_type": "review_pattern",
                "evidence_refs": ["R1", "R2"],
                "boundary": "Buyer-observed outcome; not a measured pull-force claim.",
                "proof_needed": "",
                "status": "approved",
            }],
        })

        listing = parse_listing_copy(raw)

        self.assertEqual(listing.claim_ledger[0].claim_id, "C1")
        self.assertEqual(listing.claim_ledger[0].evidence_refs, ["R1", "R2"])

    def test_valid_claim_ledger_covers_each_claim_module(self):
        report = run_copy_integrity_check(_build_listing())

        self.assertTrue(report["passed"], report["checks"])

    def test_pending_claim_cannot_appear_in_final_copy(self):
        listing = _build_listing()
        listing.claim_ledger[0].status = "pending_substantiation"
        listing.claim_ledger[0].evidence_type = "pending"
        listing.claim_ledger[0].evidence_refs = []

        report = run_copy_integrity_check(listing)
        failed_checks = [item for item in report["checks"] if item["status"] == "FAIL"]

        self.assertTrue(any("appears in final" in item["detail"] for item in failed_checks))

    def test_ambiguous_awg_count_phrase_fails(self):
        listing = _build_listing()
        listing.item_highlights.text = "3 AWG Ranges, Tinned Copper, Nylon Insulation"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[1].claim_text = listing.item_highlights.text
        listing.claim_ledger[2].status = "rejected"

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "highlights:unit_semantics" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_highlights_must_add_information_beyond_title(self):
        listing = _build_listing()
        listing.title.text = "Example Wire Connectors Kit, 22-10 AWG, Tinned Copper"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text
        listing.item_highlights.text = "22-10 AWG, Tinned Copper"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[1].claim_text = listing.item_highlights.text
        listing.claim_ledger[2].status = "rejected"

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] in {"dedup:title_highlights", "information_gain:title_highlights"}
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_exactly_five_bullets_are_required(self):
        listing = _build_listing()
        listing.bullet_points.bullets.pop()
        listing.bullet_points.char_counts.pop()

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "bullets:exact_count" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_verified_variant_facts_must_reconcile_across_modules(self):
        listing = _build_listing()
        listing.verified_facts = {
            "total_pieces": 120,
            "male_total": 60,
            "female_total": 60,
            "components": [
                {"label": "red 22-16 AWG", "male": 20, "female": 20},
                {"label": "blue 16-14 AWG", "male": 30, "female": 30},
                {"label": "yellow 12-10 AWG", "male": 10, "female": 10},
            ],
        }

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "variant_facts:cross_module_reconciliation" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_title_selection_facts_cannot_repeat_in_highlights(self):
        listing = _build_listing()
        listing.item_highlights.text = "22-10 AWG, Organized Storage Case"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[1].claim_text = "22-10 AWG"

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "dedup:title_highlights_information_units"
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_shrink_ratio_does_not_repeat_fractional_stud_size(self):
        listing = _build_listing()
        listing.title.text = "Example 100PCS Ring Terminals, 16-14 AWG, 1/4 in"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text
        listing.item_highlights.text = "3:1 Heat Shrink Ratio, Organized Storage Case"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[1].claim_text = "3:1 Heat Shrink Ratio"
        listing.claim_ledger[2].claim_text = "Organized Storage Case"

        report = run_copy_integrity_check(listing)

        self.assertFalse(any(
            item["check"] == "dedup:title_highlights_information_units"
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_each_highlight_phrase_needs_an_eligible_classification(self):
        listing = _build_listing()
        listing.claim_ledger[1].highlight_class = ""

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "highlights:eligible_information_types"
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_product_fact_can_publish_without_voc_repetition(self):
        listing = _build_listing()
        listing.voc_anchors = {}
        listing.claim_ledger[1].fact_status = "confirmed"
        listing.claim_ledger[1].evidence_type = "product_owner_confirmation"
        listing.claim_ledger[1].evidence_refs = ["owner_confirmation:2026-07-31"]

        report = run_copy_integrity_check(listing)

        self.assertTrue(report["passed"], report["checks"])

    def test_same_parent_traffic_term_passes_after_child_revalidation(self):
        listing = _build_listing()
        listing.item_highlights.text = "Color-Coded Sizes, Electrical Connectors"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[2].claim_text = "Electrical Connectors"
        listing.claim_ledger[2].claim_type = "search_synonym"
        listing.claim_ledger[2].evidence_type = "search_query"
        listing.claim_ledger[2].evidence_refs = ["sellersprite:parent:B0PARENT", "attribute_match:child:TESTASIN01"]
        listing.claim_ledger[2].traffic_source_status = "parent_shared_revalidated"
        listing.claim_ledger[2].aba_rank = 123456
        listing.claim_ledger[2].boundary = "Same-parent term revalidated for this child's connector type and function."

        report = run_copy_integrity_check(listing)

        self.assertTrue(report["passed"], report["checks"])

    def test_ad_language_alone_cannot_be_a_highlight_traffic_term(self):
        listing = _build_listing()
        listing.claim_ledger[2].claim_type = "search_synonym"
        listing.claim_ledger[2].evidence_type = "search_query"
        listing.claim_ledger[2].evidence_refs = ["advertising_search_term:organized storage case"]
        listing.claim_ledger[2].traffic_source_status = "ad_language_only"
        listing.claim_ledger[2].aba_rank = 0

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "highlights:traffic_term_qualification"
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_first_75_characters_cannot_be_traffic_only(self):
        listing = _build_listing()
        traffic_one = "Electrical Connector Assortment for Vehicle and Equipment Wiring"
        traffic_two = "Terminal Connector Selection"
        decision_phrase = "Color-Coded Sizes"
        listing.item_highlights.text = f"{traffic_one}, {traffic_two}, {decision_phrase}"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.claim_ledger[1].claim_text = traffic_one
        listing.claim_ledger[1].claim_type = "search_synonym"
        listing.claim_ledger[1].evidence_type = "search_query"
        listing.claim_ledger[1].traffic_source_status = "target_asin_exact"
        listing.claim_ledger[1].aba_rank = 1000
        listing.claim_ledger[2].claim_text = traffic_two
        listing.claim_ledger[2].claim_type = "search_synonym"
        listing.claim_ledger[2].evidence_type = "search_query"
        listing.claim_ledger[2].traffic_source_status = "target_asin_exact"
        listing.claim_ledger[2].aba_rank = 2000
        listing.claim_ledger.insert(3, ClaimLedgerEntry(
            claim_id="C2C",
            module="item_highlights",
            claim_text=decision_phrase,
            claim_type="product_fact",
            highlight_class="benefit_led_feature",
            decision_role="selection_relevant",
            evidence_type="product_document",
            evidence_refs=["SPEC2"],
            fact_status="source_consistent",
            boundary="Color coding applies to the documented sizes.",
            status="approved",
        ))

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "highlights:first_75_decision_value"
            and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_short_single_high_value_highlight_does_not_need_filler(self):
        listing = _build_listing()
        listing.item_highlights.text = "Battery and Ground Stud Connections"
        listing.item_highlights.char_count = len(listing.item_highlights.text)
        listing.item_highlights.single_phrase_exception_reason = (
            "One high-value selection phrase fully resolves the non-Title decision need."
        )
        listing.claim_ledger[1].claim_text = listing.item_highlights.text
        listing.claim_ledger[1].decision_role = "selection_relevant"
        listing.claim_ledger[2].status = "rejected"

        report = run_copy_integrity_check(listing)

        self.assertTrue(report["passed"], report["checks"])

    def test_search_terms_reject_complete_phrase_covered_by_frontend(self):
        listing = _build_listing()
        listing.title.text += ", Wire Connectors"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text
        listing.search_terms.text = "wire connectors"
        listing.search_terms.phrases = ["wire connectors"]
        listing.search_terms.byte_count = len(listing.search_terms.text.encode("utf-8"))

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "search_terms:frontend_complete_phrase_dedup" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_search_terms_allow_longer_phrase_with_partial_overlap(self):
        listing = _build_listing()
        listing.title.text += ", Wire Connectors"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text
        listing.search_terms.text = "marine wire connectors"
        listing.search_terms.phrases = ["marine wire connectors"]
        listing.search_terms.byte_count = len(listing.search_terms.text.encode("utf-8"))

        report = run_copy_integrity_check(listing)

        self.assertFalse(any(
            item["check"] == "search_terms:frontend_complete_phrase_dedup" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_search_terms_do_not_use_root_or_stem_equivalence(self):
        listing = _build_listing()
        listing.title.text += ", Wire Connectors"
        listing.title.char_count = len(listing.title.text)
        listing.claim_ledger[0].claim_text = listing.title.text
        listing.search_terms.text = "wiring connectors"
        listing.search_terms.phrases = ["wiring connectors"]
        listing.search_terms.byte_count = len(listing.search_terms.text.encode("utf-8"))

        report = run_copy_integrity_check(listing)

        self.assertFalse(any(
            item["check"] == "search_terms:frontend_complete_phrase_dedup" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_search_terms_reject_exact_duplicate_phrases(self):
        listing = _build_listing()
        listing.search_terms.text = "marine wire connectors marine wire connectors"
        listing.search_terms.phrases = ["marine wire connectors", "marine wire connectors"]
        listing.search_terms.byte_count = len(listing.search_terms.text.encode("utf-8"))

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "search_terms:exact_phrase_dedup" and item["status"] == "FAIL"
            for item in report["checks"]
        ))

    def test_search_terms_text_must_preserve_complete_phrase_list(self):
        listing = _build_listing()
        listing.search_terms.text = "marine"
        listing.search_terms.phrases = ["marine wire connectors"]
        listing.search_terms.byte_count = len(listing.search_terms.text.encode("utf-8"))

        report = run_copy_integrity_check(listing)

        self.assertTrue(any(
            item["check"] == "search_terms:whole_phrase_composition" and item["status"] == "FAIL"
            for item in report["checks"]
        ))


if __name__ == "__main__":
    unittest.main()

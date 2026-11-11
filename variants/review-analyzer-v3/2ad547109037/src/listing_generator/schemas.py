"""Listing Copy Generation data structures.

Complete Amazon listing copy generated from VOC insights — title, item highlights,
bullet points, product description, and backend search terms. All modules carry
CDQ compliance metadata and VOC evidence anchors.
"""

from dataclasses import dataclass, field
from typing import Any, List, Optional, Dict


@dataclass
class TitleSection:
    """Amazon product title — ≤75 chars, CDQ compliant."""
    text: str                        # Final title text
    char_count: int                  # Character count (must be ≤75)
    structure: str = ""              # "brand + category + critical_spec [+ variant_spec]"
    keywords_embedded: List[str] = field(default_factory=list)
    cdq_checks: Dict[str, bool] = field(default_factory=dict)
    # e.g., {"no_keyword_stuffing": True, "title_case": True, "no_promo_words": True}


@dataclass
class HighlightsSection:
    """Item Highlights — ≤125 chars, 2026 new module, short atomic phrases."""
    text: str                        # Final highlights text (comma-separated phrases)
    char_count: int                  # Must be ≤125
    phrases: List[str] = field(default_factory=list)
    coverage: str = ""               # e.g., "material, compatibility, certification, package"
    single_phrase_exception_reason: str = ""  # Allowed only for one high-value, fully evidenced phrase.


@dataclass
class BulletSection:
    """Five bullet points — each ≤255 chars, decision label + natural sentence."""
    bullets: List[str] = field(default_factory=list)  # Exactly 5 entries
    char_counts: List[int] = field(default_factory=list)
    structure_notes: str = ""        # e.g., "B1: core differentiator, B5: package contents"


@dataclass
class DescriptionSection:
    """Product Description — ≤2000 chars, scene-based experiential narrative."""
    text: str                        # Final description HTML
    char_count: int = 0              # Must be ≤2000
    paragraph_count: int = 1
    scenes_covered: List[str] = field(default_factory=list)


@dataclass
class SearchTermsSection:
    """Backend Search Terms — ≤250 bytes, all lowercase, space-separated."""
    text: str                        # Final search terms (space-separated, lowercase)
    byte_count: int = 0              # Must be ≤250 bytes
    coverage: str = ""               # e.g., "40% scenario, 25% spec, 15% alternative, ..."
    phrases: List[str] = field(default_factory=list)  # Qualified source phrases preserved whole


@dataclass
class KeywordLayers:
    """Keyword allocation across the 4-layer strategy (Title → Highlights → Bullets → Search Terms)."""
    layer1_title: List[str] = field(default_factory=list)       # 2-3 core intent words
    layer2_highlights: List[str] = field(default_factory=list)   # attribute long-tail words
    layer3_bullets: List[str] = field(default_factory=list)      # scenario/after-sales words
    layer4_search_terms: List[str] = field(default_factory=list)  # synonyms, variants


@dataclass
class ClaimLedgerEntry:
    """One externally verifiable Listing claim and its evidence boundary."""
    claim_id: str
    module: str                       # title | item_highlights | bullet_N | product_description
    claim_text: str                   # Exact phrase used or proposed in the Listing
    claim_type: str                   # product_fact | perceived_benefit | usage_boundary | scenario_value
    highlight_class: str = ""         # feature | benefit_led_feature | comparison_relevant_detail
    decision_role: str = ""           # selection_relevant | comparison_relevant | differentiating
    scene_task_result: str = ""       # Buyer scene -> task -> expected result
    evidence_type: str = "pending"    # product_document | review_direct | review_pattern | test_report | pending
    evidence_refs: List[str] = field(default_factory=list)
    fact_status: str = "not_applicable"  # confirmed | source_consistent | conditional_scope | conflicted | not_applicable
    traffic_source_status: str = "not_applicable"  # target_asin_exact | parent_shared_revalidated | ad_language_only | unqualified | not_applicable
    aba_rank: int = 0                  # Required when the claim is published as a traffic term.
    boundary: str = ""                # Conditions where the claim does and does not apply
    proof_needed: str = ""             # Photo/test/spec/certificate needed before publishing
    status: str = "pending_substantiation"  # approved | conditional | pending_substantiation | rejected


@dataclass
class ListingCopy:
    """Complete Amazon listing copy generated from VOC deep analysis.

    The five modules together form a CDQ-compliant listing ready for Seller Central.
    Every claim is traceable through the claim ledger. VOC anchors support buyer
    relevance and prioritization; objective product facts may use other sources.
    """
    product_asin: str
    generated_at: str

    # 5 listing modules
    title: Optional[TitleSection] = None
    item_highlights: Optional[HighlightsSection] = None
    bullet_points: Optional[BulletSection] = None
    product_description: Optional[DescriptionSection] = None
    search_terms: Optional[SearchTermsSection] = None

    # VOC traceability
    voc_anchors: Dict[str, List[str]] = field(default_factory=dict)
    # module_name → list of review_ids supporting the claims

    # Keyword strategy
    keyword_layers: Optional[KeywordLayers] = None

    # Claim-level traceability and publication gate
    claim_ledger: List[ClaimLedgerEntry] = field(default_factory=list)

    # Optional verified pack/variant facts used for cross-module reconciliation.
    verified_facts: Dict[str, Any] = field(default_factory=dict)

    # Compliance
    compliance_report: Dict[str, list] = field(default_factory=dict)
    # {"violations": [...], "warnings": [...], "recommendations": [...]}

    # Generation metadata
    generation_mode: str = "voc_driven"  # "voc_driven" | "voc_enhanced_optimization"
    listing_language: str = "en"         # Target marketplace language
    target_marketplace: str = "amazon.com"


# ── Integrity Check Constants ──

REQUIRED_MODULES = ["title", "item_highlights", "bullet_points", "search_terms"]
OPTIONAL_MODULES = ["product_description"]

CDQ_RED_LINE_TERMS = [
    "cheap", "best price", "discount", "sale", "limited time",
    "best", "#1", "top", "amazing", "incredible", "great", "must-have",
    "click here", "buy now", "limited stock", "hurry",
]

FORBIDDEN_CHARS = ["!", "$", "?", "_", "{", "}", "^", "¬", "¦"]

TITLE_MAX_CHARS = 75
HIGHLIGHTS_MAX_CHARS = 125
BULLET_MAX_CHARS = 255
DESCRIPTION_MAX_CHARS = 2000
SEARCH_TERMS_MAX_BYTES = 250

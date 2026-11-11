"""VOC → Amazon Listing Copy generator.

Driven by Claude via prompt — this module provides the data preparation,
output serialization, and integrity checking layer. The actual translation
logic is in listing_copy_system.md prompt.

Pattern follows image_strategy/generator.py and aplus_strategy/generator.py.
"""

import json
import re
import sys
from pathlib import Path
from typing import Optional

from .schemas import (
    ListingCopy, TitleSection, HighlightsSection, BulletSection,
    DescriptionSection, SearchTermsSection, KeywordLayers, ClaimLedgerEntry,
    REQUIRED_MODULES, OPTIONAL_MODULES,
    CDQ_RED_LINE_TERMS, FORBIDDEN_CHARS,
    TITLE_MAX_CHARS, HIGHLIGHTS_MAX_CHARS, BULLET_MAX_CHARS,
    DESCRIPTION_MAX_CHARS, SEARCH_TERMS_MAX_BYTES,
)


def prepare_voc_context(
    tagged_stats: dict,
    pain_themes: list,
    selling_points: list,
    personas: list,
    jtbd: list,
    scenes: list,
    uncertainties: list,
    competitor_mentions: list,
    strategic: Optional[dict] = None,
    search_term_references: Optional[list] = None,
    scene_analysis: Optional[dict] = None,
) -> dict:
    """Package VOC analysis data into the context object for prompt injection.

    This prepares all the structured VOC findings that the listing copywriting
    prompt needs to generate CDQ-compliant copy.
    """
    strategic = strategic or {}
    return {
        "tagged_stats": tagged_stats,
        "pain_themes": pain_themes,
        "selling_points": selling_points,
        "personas": personas,
        "jtbd": jtbd,
        "scenes": scenes,
        "uncertainties": uncertainties,
        "competitor_mentions": competitor_mentions,
        "search_term_references": search_term_references or [],
        "scene_analysis": scene_analysis or {},
        # Higher-order VOC insights
        "core_thesis": strategic.get("core_thesis", ""),
        "moat": strategic.get("moat", []),
        "vulnerability": strategic.get("vulnerability", []),
        "execution_matrix": strategic.get("execution_matrix", []),
        "quadrant_2x2": strategic.get("quadrant_2x2", {}),
    }


def load_prompt() -> str:
    """Load the listing copywriting system prompt."""
    prompt_path = Path(__file__).parent / "prompts" / "listing_copy_system.md"
    if prompt_path.exists():
        return prompt_path.read_text(encoding="utf-8")
    return ""


def parse_listing_copy(raw_output: str, product_asin: str = "",
                       generated_at: str = "") -> ListingCopy:
    """Parse Claude's JSON output into a ListingCopy object."""
    try:
        data = json.loads(raw_output) if isinstance(raw_output, str) else raw_output
    except json.JSONDecodeError:
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', str(raw_output))
        if m:
            data = json.loads(m.group(1))
        else:
            raise ValueError("Could not parse listing copy output")

    listing = ListingCopy(
        product_asin=product_asin or data.get("product_asin", ""),
        generated_at=generated_at,
        generation_mode=data.get("generation_mode", "voc_driven"),
        listing_language=data.get("listing_language", "en"),
        target_marketplace=data.get("target_marketplace", "amazon.com"),
        voc_anchors=data.get("voc_anchors", {}),
        compliance_report=data.get("compliance_report", {}),
        verified_facts=data.get("verified_facts", {}),
        claim_ledger=[
            ClaimLedgerEntry(
                claim_id=item.get("claim_id", ""),
                module=item.get("module", ""),
                claim_text=item.get("claim_text", ""),
                claim_type=item.get("claim_type", ""),
                highlight_class=item.get("highlight_class", ""),
                decision_role=item.get("decision_role", ""),
                scene_task_result=item.get("scene_task_result", ""),
                evidence_type=item.get("evidence_type", "pending"),
                evidence_refs=item.get("evidence_refs", []),
                fact_status=item.get("fact_status", "not_applicable"),
                traffic_source_status=item.get("traffic_source_status", "not_applicable"),
                aba_rank=int(item.get("aba_rank") or 0),
                boundary=item.get("boundary", ""),
                proof_needed=item.get("proof_needed", ""),
                status=item.get("status", "pending_substantiation"),
            )
            for item in data.get("claim_ledger", []) if isinstance(item, dict)
        ],
    )

    # Title
    title_data = data.get("title", {})
    if title_data:
        listing.title = TitleSection(
            text=title_data.get("text", ""),
            char_count=len(title_data.get("text", "")),
            structure=title_data.get("structure", ""),
            keywords_embedded=title_data.get("keywords_embedded", []),
            cdq_checks=title_data.get("cdq_checks", {}),
        )

    # Item Highlights
    highlights_data = data.get("item_highlights", {})
    if highlights_data:
        highlights_text = highlights_data.get("text", "")
        listing.item_highlights = HighlightsSection(
            text=highlights_text,
            char_count=len(highlights_text),
            phrases=[part.strip() for part in highlights_text.split(",") if part.strip()],
            coverage=highlights_data.get("coverage", ""),
            single_phrase_exception_reason=highlights_data.get("single_phrase_exception_reason", ""),
        )

    # Bullet Points
    bullets_data = data.get("bullet_points", {})
    if bullets_data:
        bullets = bullets_data.get("bullets", [])
        listing.bullet_points = BulletSection(
            bullets=bullets,
            char_counts=[len(item) for item in bullets],
            structure_notes=bullets_data.get("structure_notes", ""),
        )

    # Product Description
    desc_data = data.get("product_description", {})
    if desc_data:
        listing.product_description = DescriptionSection(
            text=desc_data.get("text", ""),
            char_count=len(desc_data.get("text", "")),
            paragraph_count=desc_data.get("paragraph_count", 1),
            scenes_covered=desc_data.get("scenes_covered", []),
        )

    # Search Terms
    st_data = data.get("search_terms", {})
    if st_data:
        listing.search_terms = SearchTermsSection(
            text=st_data.get("text", ""),
            byte_count=len(st_data.get("text", "").encode("utf-8")),
            coverage=st_data.get("coverage", ""),
            phrases=(
                st_data.get("phrases", [])
                if isinstance(st_data.get("phrases", []), list) and st_data.get("phrases", [])
                else ([st_data.get("text", "")] if st_data.get("text", "").strip() else [])
            ),
        )

    # Keyword Layers
    kl_data = data.get("keyword_layers", {})
    if kl_data:
        listing.keyword_layers = KeywordLayers(
            layer1_title=kl_data.get("layer1_title", []),
            layer2_highlights=kl_data.get("layer2_highlights", []),
            layer3_bullets=kl_data.get("layer3_bullets", []),
            layer4_search_terms=kl_data.get("layer4_search_terms", []),
        )

    return listing


def save_listing_copy(listing: ListingCopy, output_path: Path):
    """Serialize ListingCopy to JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    data = {
        "meta": {
            "version": "v3",
            "asin": listing.product_asin,
            "generated_at": listing.generated_at,
            "generation_mode": listing.generation_mode,
            "listing_language": listing.listing_language,
            "target_marketplace": listing.target_marketplace,
        },
        "title": _section_to_dict(listing.title),
        "item_highlights": _section_to_dict(listing.item_highlights),
        "bullet_points": _section_to_dict(listing.bullet_points),
        "product_description": _section_to_dict(listing.product_description),
        "search_terms": _section_to_dict(listing.search_terms),
        "keyword_layers": _section_to_dict(listing.keyword_layers),
        "claim_ledger": [_section_to_dict(item) for item in listing.claim_ledger],
        "verified_facts": listing.verified_facts,
        "voc_anchors": listing.voc_anchors,
        "compliance_report": listing.compliance_report,
    }

    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"  [OK] Listing copy saved: {output_path}")


def save_listing_copy_markdown(listing: ListingCopy, output_path: Path):
    """Generate a human-readable Markdown file ready to copy into Seller Central."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append(f"# Listing Copy — {listing.product_asin}")
    lines.append(f"")
    lines.append(f"> Generated: {listing.generated_at}")
    lines.append(f"> Mode: {listing.generation_mode}")
    lines.append(f"> Marketplace: {listing.target_marketplace}")
    lines.append(f"")

    # Title
    if listing.title:
        lines.append(f"## Title ({listing.title.char_count} chars)")
        lines.append(f"")
        lines.append(f"```")
        lines.append(listing.title.text)
        lines.append(f"```")
        lines.append(f"")

    # Item Highlights
    if listing.item_highlights:
        lines.append(f"## Item Highlights ({listing.item_highlights.char_count} chars)")
        lines.append(f"")
        lines.append(f"```")
        lines.append(listing.item_highlights.text)
        lines.append(f"```")
        lines.append(f"")

    # Bullet Points
    if listing.bullet_points:
        lines.append(f"## Bullet Points")
        for i, bullet in enumerate(listing.bullet_points.bullets):
            count = (listing.bullet_points.char_counts[i]
                     if i < len(listing.bullet_points.char_counts) else len(bullet))
            lines.append(f"")
            lines.append(f"### B{i+1} ({count} chars)")
            lines.append(f"```")
            lines.append(bullet)
            lines.append(f"```")
        lines.append(f"")

    # Product Description
    if listing.product_description:
        lines.append(f"## Product Description ({listing.product_description.char_count} chars)")
        lines.append(f"")
        lines.append(f"```html")
        lines.append(listing.product_description.text)
        lines.append(f"```")
        lines.append(f"")

    # Search Terms
    if listing.search_terms:
        lines.append(f"## Search Terms ({listing.search_terms.byte_count} bytes)")
        lines.append(f"")
        lines.append(f"```")
        lines.append(listing.search_terms.text)
        lines.append(f"```")
        lines.append(f"")

    # Keyword Layers
    if listing.keyword_layers:
        lines.append(f"## Keyword Allocation")
        lines.append(f"")
        lines.append(f"| Layer | Module | Keywords |")
        lines.append(f"|-------|--------|----------|")
        if listing.keyword_layers.layer1_title:
            lines.append(f"| 1 | Title | {', '.join(listing.keyword_layers.layer1_title)} |")
        if listing.keyword_layers.layer2_highlights:
            lines.append(f"| 2 | Highlights | {', '.join(listing.keyword_layers.layer2_highlights)} |")
        if listing.keyword_layers.layer3_bullets:
            lines.append(f"| 3 | Bullets | {', '.join(listing.keyword_layers.layer3_bullets)} |")
        if listing.keyword_layers.layer4_search_terms:
            lines.append(f"| 4 | Search Terms | {', '.join(listing.keyword_layers.layer4_search_terms)} |")
        lines.append(f"")

    # VOC Anchors
    if listing.voc_anchors:
        lines.append(f"## VOC Evidence Anchors")
        lines.append(f"")
        for module, review_ids in listing.voc_anchors.items():
            lines.append(f"- **{module}**: {', '.join(review_ids[:10])}"
                         f"{'…' if len(review_ids) > 10 else ''}")
        lines.append(f"")

    # Claim Ledger
    if listing.claim_ledger:
        lines.append("## Claim Ledger")
        lines.append("")
        lines.append("| ID | Module | Claim | Evidence | Status | Boundary |")
        lines.append("|----|--------|-------|----------|--------|----------|")
        for claim in listing.claim_ledger:
            refs = ", ".join(claim.evidence_refs) or "none"
            boundary = claim.boundary.replace("|", "/")
            claim_text = claim.claim_text.replace("|", "/")
            lines.append(
                f"| {claim.claim_id} | {claim.module} | {claim_text} | "
                f"{claim.evidence_type}: {refs} | {claim.status} | {boundary} |"
            )
        lines.append("")

    # Compliance
    if listing.compliance_report:
        lines.append(f"## Compliance Report")
        for key, items in listing.compliance_report.items():
            if items:
                lines.append(f"")
                lines.append(f"### {key}")
                for item in items:
                    lines.append(f"- {item}")
        lines.append(f"")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"  [OK] Listing copy markdown saved: {output_path}")


def _section_to_dict(section) -> dict:
    """Convert a dataclass section to a dict, skipping None values."""
    if section is None:
        return {}
    if hasattr(section, '__dataclass_fields__'):
        return {k: v for k, v in section.__dict__.items() if v is not None}
    return {}


def _claim_module_text(listing: ListingCopy, module: str) -> str:
    """Return rendered text for the module named by a claim ledger entry."""
    if module == "title" and listing.title:
        return listing.title.text
    if module == "item_highlights" and listing.item_highlights:
        return listing.item_highlights.text
    if module == "product_description" and listing.product_description:
        return listing.product_description.text
    if module.startswith("bullet_") and listing.bullet_points:
        try:
            index = int(module.split("_", 1)[1]) - 1
        except (ValueError, IndexError):
            return ""
        if 0 <= index < len(listing.bullet_points.bullets):
            return listing.bullet_points.bullets[index]
    return ""


def _normalized_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", (value or "").lower()))


def _normalized_tokens(value: str) -> set[str]:
    return set(_normalized_text(value).split())


def _numeric_tokens(value: str) -> set[str]:
    return {
        match.replace(" ", "").lower()
        for match in re.findall(
            r"\b\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?(?:\s*(?:awg|pcs|mm|cm|in|inch|v|a|w|lb|lbs))?\b",
            value or "",
            re.I,
        )
    }


def _normalized_search_phrase(value: str) -> str:
    """Normalize only case, punctuation, and spacing for phrase-level checks."""
    return " ".join(re.findall(r"[a-z0-9]+", (value or "").lower()))


def _frontend_contains_phrase(module_text: str, phrase: str) -> bool:
    normalized_module = _normalized_search_phrase(module_text)
    normalized_phrase = _normalized_search_phrase(phrase)
    if not normalized_module or not normalized_phrase:
        return False
    return f" {normalized_phrase} " in f" {normalized_module} "


def _selection_facts(value: str) -> set[str]:
    """Extract Title facts that must not be repeated in Item Highlights."""
    raw = (value or "").lower()
    facts = set()
    patterns = [
        r"\b\d+\s*pcs\b",
        r"\b(?:awg\s*)?\d+\s*-\s*\d+\s*(?:awg)?\b",
        r"(?<!\w)#\d+\b",
        r"\b\d+\s*/\s*\d+\s*(?:in|inch|inches)?\b",
        r"\b\d+\s*:\s*\d+\b",
        r"\b\d+(?:\.\d+)?\s*(?:mm|cm|in|inch|inches|oz|lb|lbs|v|a|w)\b",
        r"\bip\d{2}\b",
    ]
    for pattern in patterns:
        facts.update(re.sub(r"\s+", "", match.group(0)) for match in re.finditer(pattern, raw, re.I))
    for token in ("male", "female"):
        if re.search(rf"\b{token}\b", raw):
            facts.add(token)
    return facts


def _published_claim_text(listing: ListingCopy, module: str) -> str:
    return " ".join(
        claim.claim_text
        for claim in listing.claim_ledger
        if claim.module == module and claim.status in {"approved", "conditional"}
    )


# ═══════════════════════════════════════════════════════════════
# Integrity Check
# ═══════════════════════════════════════════════════════════════

def run_copy_integrity_check(listing: ListingCopy) -> dict:
    """Validate a ListingCopy for internal completeness and CDQ compliance.

    Returns a dict with:
        - passed: bool
        - checks: list of {check: str, status: "PASS"|"WARN"|"FAIL", detail: str}
    """
    checks = []

    # 1. Module presence
    for mod in REQUIRED_MODULES:
        section = getattr(listing, mod, None)
        if section is None:
            checks.append({
                "check": f"module_presence:{mod}",
                "status": "FAIL",
                "detail": f"Required module '{mod}' is missing.",
            })
        elif isinstance(section, BulletSection) and len(section.bullets) != 5:
            checks.append({
                "check": f"module_presence:{mod}",
                "status": "FAIL",
                "detail": f"Bullet points requires exactly 5 bullets, got {len(section.bullets)}.",
            })
        else:
            checks.append({
                "check": f"module_presence:{mod}",
                "status": "PASS",
                "detail": f"Module '{mod}' is present.",
            })

    for mod in OPTIONAL_MODULES:
        section = getattr(listing, mod, None)
        status = "PASS" if section else "WARN"
        checks.append({
            "check": f"module_presence:{mod}",
            "status": status,
            "detail": f"Optional module '{mod}' {'present' if section else 'missing'}.",
        })

    # 2. Title checks
    if listing.title:
        title = listing.title
        if title.char_count > TITLE_MAX_CHARS:
            checks.append({
                "check": "title:char_limit",
                "status": "FAIL",
                "detail": f"Title is {title.char_count} chars (max {TITLE_MAX_CHARS}).",
            })
        else:
            checks.append({
                "check": "title:char_limit",
                "status": "PASS",
                "detail": f"Title is {title.char_count}/{TITLE_MAX_CHARS} chars.",
            })

        # CDQ red lines in title
        title_lower = title.text.lower()
        red_line_hits = []
        for term in CDQ_RED_LINE_TERMS:
            if term == "#1":
                matched = re.search(r"(?<!\w)#1(?!\d)", title_lower)
            else:
                matched = re.search(rf"(?<!\w){re.escape(term)}(?!\w)", title_lower)
            if matched:
                red_line_hits.append(term)
        if red_line_hits:
            checks.append({
                "check": "title:cdq_red_lines",
                "status": "FAIL",
                "detail": f"Forbidden terms in title: {red_line_hits}",
            })
        else:
            checks.append({
                "check": "title:cdq_red_lines",
                "status": "PASS",
                "detail": "No CDQ red-line terms found in title.",
            })

        # Forbidden characters
        char_hits = [c for c in FORBIDDEN_CHARS if c in listing.title.text]
        if char_hits:
            checks.append({
                "check": "title:forbidden_chars",
                "status": "FAIL",
                "detail": f"Forbidden characters: {char_hits}",
            })
        else:
            checks.append({
                "check": "title:forbidden_chars",
                "status": "PASS",
                "detail": "No forbidden characters in title.",
            })

        if re.search(r"\b\d+\s*pcs\b", title.text, re.I) and \
                re.search(r"\b(?:connectors?|terminals?)\b", title.text, re.I):
            has_pack_form = bool(re.search(r"\b(?:kit|set|pack|assortment)\b", title.text, re.I))
            checks.append({
                "check": "title:pack_form",
                "status": "PASS" if has_pack_form else "WARN",
                "detail": (
                    "Quantity-based connector title names the pack form."
                    if has_pack_form else
                    "Quantity-based connector title should identify Kit, Set, Pack, or Assortment."
                ),
            })

    # 3. Highlights checks
    if listing.item_highlights:
        hl = listing.item_highlights
        if hl.char_count > HIGHLIGHTS_MAX_CHARS:
            checks.append({
                "check": "highlights:char_limit",
                "status": "FAIL",
                "detail": f"Highlights {hl.char_count}/{HIGHLIGHTS_MAX_CHARS} chars.",
            })
        else:
            checks.append({
                "check": "highlights:char_limit",
                "status": "PASS",
                "detail": f"Highlights {hl.char_count}/{HIGHLIGHTS_MAX_CHARS} chars.",
            })

        phrases = [part.strip() for part in hl.text.split(",") if part.strip()]
        single_phrase_allowed = bool(hl.single_phrase_exception_reason.strip())
        checks.append({
            "check": "highlights:phrase_structure",
            "status": "PASS" if len(phrases) >= 2 or (len(phrases) == 1 and single_phrase_allowed) else "FAIL",
            "detail": (
                f"Highlights contains {len(phrases)} comma-separated phrase(s)."
                if len(phrases) >= 2 else
                f"Single-phrase exception recorded: {hl.single_phrase_exception_reason}"
                if len(phrases) == 1 and single_phrase_allowed else
                "Highlights needs at least 2 decision phrases, or one high-value phrase with an exception reason."
            ),
        })
        long_phrases = [phrase for phrase in phrases if len(phrase) > 60]
        sentence_punctuation = bool(re.search(r"[.!?;]", hl.text))
        checks.append({
            "check": "highlights:atomic_phrases",
            "status": "FAIL" if long_phrases or sentence_punctuation else "PASS",
            "detail": (
                f"Invalid Highlights phrases: long={long_phrases[:3]}, sentence_punctuation={sentence_punctuation}."
                if long_phrases or sentence_punctuation else
                "Highlights uses short atomic phrases without sentence punctuation."
            ),
        })

        ambiguous_unit = re.findall(r"\b\d+\s*AWG\s+(?:Ranges?|Sizes?)\b", hl.text, re.I)
        checks.append({
            "check": "highlights:unit_semantics",
            "status": "FAIL" if ambiguous_unit else "PASS",
            "detail": (
                f"Ambiguous count-plus-unit phrase(s): {ambiguous_unit}. Use 'Wire Size Ranges' or explicit AWG ranges."
                if ambiguous_unit else
                "No ambiguous count-plus-AWG wording detected."
            ),
        })
        comparative_language = re.findall(
            r"\b(?:better|more|less|stronger|thicker|faster)\s+[^,]{0,30}\s+than\b|\bbest\b",
            hl.text,
            re.I,
        )
        checks.append({
            "check": "highlights:no_comparative_sentences",
            "status": "FAIL" if comparative_language else "PASS",
            "detail": (
                f"Comparative/subjective wording found: {comparative_language}. Rewrite as objective attributes."
                if comparative_language else
                "Highlights uses objective feature phrases instead of comparative sentences."
            ),
        })
    # 4. Bullet checks
    if listing.bullet_points:
        bp = listing.bullet_points
        if len(bp.bullets) != 5:
            checks.append({
                "check": "bullets:exact_count",
                "status": "FAIL",
                "detail": f"Expected exactly 5 bullets, got {len(bp.bullets)}.",
            })
        else:
            checks.append({
                "check": "bullets:exact_count",
                "status": "PASS",
                "detail": "Exactly 5 bullets are present.",
            })
        over_limit = [(i, c) for i, c in enumerate(bp.char_counts) if c > BULLET_MAX_CHARS]
        if over_limit:
            checks.append({
                "check": "bullets:char_limits",
                "status": "FAIL",
                "detail": f"Bullets over {BULLET_MAX_CHARS} chars: {over_limit}",
            })
        else:
            checks.append({
                "check": "bullets:char_limits",
                "status": "PASS",
                "detail": f"All {len(bp.bullets)} bullets within {BULLET_MAX_CHARS} chars.",
            })
        short_bullets = [i + 1 for i, bullet in enumerate(bp.bullets) if len(bullet.strip()) < 10]
        invalid_labels = [
            i + 1 for i, bullet in enumerate(bp.bullets)
            if not re.match(r"^[A-Za-z][A-Za-z0-9 /&+\-]{2,45}:", bullet.strip())
        ]
        labels = [bullet.split(":", 1)[0].strip().casefold() for bullet in bp.bullets if ":" in bullet]
        checks.append({
            "check": "bullets:decision_labels",
            "status": "FAIL" if short_bullets or invalid_labels or len(labels) != len(set(labels)) else "PASS",
            "detail": (
                f"Invalid bullet structure: short={short_bullets}, invalid_labels={invalid_labels}, duplicate_labels={len(labels) != len(set(labels))}."
                if short_bullets or invalid_labels or len(labels) != len(set(labels)) else
                "All bullets use unique decision labels and natural-sentence bodies."
            ),
        })

    # 5. Search terms checks
    if listing.search_terms:
        st = listing.search_terms
        if st.byte_count > SEARCH_TERMS_MAX_BYTES:
            checks.append({
                "check": "search_terms:byte_limit",
                "status": "FAIL",
                "detail": f"Search terms {st.byte_count}/{SEARCH_TERMS_MAX_BYTES} bytes.",
            })
        else:
            checks.append({
                "check": "search_terms:byte_limit",
                "status": "PASS",
                "detail": f"Search terms {st.byte_count}/{SEARCH_TERMS_MAX_BYTES} bytes.",
            })

        # Check no commas (must be space-separated)
        if "," in st.text:
            checks.append({
                "check": "search_terms:no_commas",
                "status": "FAIL",
                "detail": "Search terms contain commas — must be space-separated.",
            })
        else:
            checks.append({
                "check": "search_terms:no_commas",
                "status": "PASS",
                "detail": "Search terms use space separation.",
            })

        frontend_modules = list(filter(None, [
            listing.title.text if listing.title else "",
            listing.item_highlights.text if listing.item_highlights else "",
            *(listing.bullet_points.bullets if listing.bullet_points else []),
            listing.product_description.text if listing.product_description else "",
        ]))
        phrases = st.phrases or ([st.text] if st.text.strip() else [])
        normalized_phrases = [_normalized_search_phrase(phrase) for phrase in phrases]
        normalized_phrases = [phrase for phrase in normalized_phrases if phrase]
        duplicate_phrases = sorted({
            phrase for phrase in normalized_phrases if normalized_phrases.count(phrase) > 1
        })
        checks.append({
            "check": "search_terms:exact_phrase_dedup",
            "status": "FAIL" if duplicate_phrases else "PASS",
            "detail": (
                f"Search Terms repeat exact normalized phrases: {duplicate_phrases}."
                if duplicate_phrases else
                "Search Terms contain no exact duplicate phrases."
            ),
        })
        frontend_covered_phrases = sorted({
            phrase
            for phrase in normalized_phrases
            if any(_frontend_contains_phrase(module_text, phrase) for module_text in frontend_modules)
        })
        checks.append({
            "check": "search_terms:frontend_complete_phrase_dedup",
            "status": "FAIL" if frontend_covered_phrases else "PASS",
            "detail": (
                f"Search Terms repeat complete phrases already covered by a frontend module: {frontend_covered_phrases}."
                if frontend_covered_phrases else
                "No complete Search Terms phrase is already covered by a frontend module."
            ),
        })
        expected_text = " ".join(phrase.strip() for phrase in phrases if phrase.strip())
        checks.append({
            "check": "search_terms:whole_phrase_composition",
            "status": "FAIL" if st.text.strip() != expected_text else "PASS",
            "detail": (
                "Search Terms text does not equal the complete phrase list joined with spaces; a phrase may have been stripped or rewritten."
                if st.text.strip() != expected_text else
                "Search Terms text preserves every qualified phrase whole and in order."
            ),
        })

    # 6. VOC anchoring
    if listing.voc_anchors:
        total_anchors = sum(len(ids) for ids in listing.voc_anchors.values())
        checks.append({
            "check": "voc_anchors",
            "status": "PASS" if total_anchors >= 3 else "WARN",
            "detail": f"{total_anchors} total VOC anchors across {len(listing.voc_anchors)} modules.",
        })
    else:
        checks.append({
            "check": "voc_anchors",
            "status": "WARN",
            "detail": "No VOC anchors — claims may lack evidence traceability.",
        })

    # 7. Claim ledger: evidence must be checked claim by claim, not only by module.
    if not listing.claim_ledger:
        checks.append({
            "check": "claim_ledger:presence",
            "status": "FAIL",
            "detail": "Claim ledger is missing. Every verifiable Listing claim needs evidence, boundary, and publication status.",
        })
    else:
        valid_modules = {"title", "item_highlights", "product_description"} | {
            f"bullet_{i}" for i in range(1, 6)
        }
        valid_types = {"product_fact", "perceived_benefit", "usage_boundary", "scenario_value", "search_synonym"}
        valid_evidence = {
            "product_owner_confirmation", "product_document", "listing_source", "image_source",
            "certification", "test_report", "review_direct", "review_pattern", "qa_direct",
            "competitor_reference", "search_query", "development_contract", "pending",
        }
        valid_statuses = {"approved", "conditional", "pending_substantiation", "rejected"}
        valid_fact_statuses = {"confirmed", "source_consistent", "conditional_scope", "conflicted", "not_applicable"}
        valid_traffic_statuses = {
            "target_asin_exact", "parent_shared_revalidated", "ad_language_only",
            "unqualified", "not_applicable",
        }
        covered_modules = set()

        for claim in listing.claim_ledger:
            prefix = f"claim_ledger:{claim.claim_id or 'missing_id'}"
            missing = [
                field for field in ("claim_id", "module", "claim_text", "claim_type", "evidence_type", "status")
                if not getattr(claim, field, "")
            ]
            if missing:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": f"Missing required claim fields: {missing}.",
                })
                continue

            if claim.module not in valid_modules or claim.claim_type not in valid_types or \
                    claim.evidence_type not in valid_evidence or claim.status not in valid_statuses or \
                    claim.fact_status not in valid_fact_statuses or \
                    claim.traffic_source_status not in valid_traffic_statuses:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": "Claim uses an unsupported module, claim_type, evidence_type, or status.",
                })
                continue

            if claim.status in {"approved", "conditional"} and claim.fact_status == "conflicted":
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": "A conflicted product fact cannot appear in published copy.",
                })
                continue

            if claim.status in {"approved", "conditional"} and not claim.evidence_refs:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": "Approved/conditional claim has no evidence_refs.",
                })
                continue
            minimum_refs = 2 if claim.evidence_type == "review_pattern" else 1
            if claim.status in {"approved", "conditional"} and \
                    len(claim.evidence_refs) < minimum_refs:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": (
                        f"{claim.evidence_type} claim needs at least {minimum_refs} evidence reference(s); "
                        f"got {len(claim.evidence_refs)}."
                    ),
                })
                continue
            if claim.status == "conditional" and not claim.boundary:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": "Conditional claim needs an explicit usage boundary.",
                })
                continue

            module_text = _claim_module_text(listing, claim.module).lower()
            if claim.status in {"approved", "conditional"} and \
                    claim.claim_text.lower() not in module_text:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": f"Approved/conditional claim_text is not an exact phrase in {claim.module}.",
                })
                continue
            if claim.status in {"pending_substantiation", "rejected"} and \
                    claim.claim_text.lower() in module_text:
                checks.append({
                    "check": prefix,
                    "status": "FAIL",
                    "detail": f"{claim.status} claim appears in final {claim.module} copy.",
                })
                continue

            if claim.status in {"approved", "conditional"}:
                covered_modules.add(claim.module)

            checks.append({
                "check": prefix,
                "status": "PASS",
                "detail": f"{claim.status} claim is routed with {len(claim.evidence_refs)} evidence reference(s).",
            })

        required_claim_modules = set()
        if listing.title:
            required_claim_modules.add("title")
        if listing.item_highlights:
            required_claim_modules.add("item_highlights")
        if listing.product_description:
            required_claim_modules.add("product_description")
        if listing.bullet_points:
            required_claim_modules.update(
                f"bullet_{i}" for i in range(1, len(listing.bullet_points.bullets) + 1)
            )
        missing_module_coverage = sorted(required_claim_modules - covered_modules)
        checks.append({
            "check": "claim_ledger:module_coverage",
            "status": "FAIL" if missing_module_coverage else "PASS",
            "detail": (
                f"Modules without claim-level traceability: {missing_module_coverage}"
                if missing_module_coverage else "All claim-bearing modules have claim ledger coverage."
            ),
        })

        if listing.item_highlights:
            allowed_highlight_classes = {
                "feature", "benefit_led_feature", "comparison_relevant_detail",
            }
            highlight_phrases = [
                part.strip() for part in listing.item_highlights.text.split(",") if part.strip()
            ]
            published_highlight_claims = [
                claim for claim in listing.claim_ledger
                if claim.module == "item_highlights"
                and claim.status in {"approved", "conditional"}
            ]
            invalid_highlight_claims = [
                claim.claim_id for claim in published_highlight_claims
                if claim.highlight_class not in allowed_highlight_classes
            ]
            allowed_decision_roles = {
                "selection_relevant", "comparison_relevant", "differentiating",
            }
            invalid_decision_roles = [
                claim.claim_id for claim in published_highlight_claims
                if claim.decision_role not in allowed_decision_roles
            ]
            uncovered_highlight_phrases = [
                phrase for phrase in highlight_phrases
                if not any(
                    _normalized_text(claim.claim_text) == _normalized_text(phrase)
                    for claim in published_highlight_claims
                )
            ]
            checks.append({
                "check": "highlights:eligible_information_types",
                "status": "FAIL" if invalid_highlight_claims or invalid_decision_roles or uncovered_highlight_phrases else "PASS",
                "detail": (
                    "Highlights eligibility failed: "
                    f"invalid_classes={invalid_highlight_claims}, invalid_roles={invalid_decision_roles}, "
                    f"uncovered_phrases={uncovered_highlight_phrases}."
                    if invalid_highlight_claims or invalid_decision_roles or uncovered_highlight_phrases else
                    "Every Highlights phrase has an eligible factual class and buyer-decision role."
                ),
            })

            phrase_claims = []
            for phrase in highlight_phrases:
                phrase_claims.append(next((
                    claim for claim in published_highlight_claims
                    if _normalized_text(claim.claim_text) == _normalized_text(phrase)
                ), None))
            traffic_indexes = [
                index for index, claim in enumerate(phrase_claims)
                if claim and (
                    claim.claim_type == "search_synonym"
                    or claim.traffic_source_status != "not_applicable"
                )
            ]
            traffic_failures = []
            for index in traffic_indexes:
                claim = phrase_claims[index]
                if claim.traffic_source_status not in {"target_asin_exact", "parent_shared_revalidated"}:
                    traffic_failures.append(f"{claim.claim_id}:unqualified_source")
                if claim.aba_rank <= 0:
                    traffic_failures.append(f"{claim.claim_id}:missing_aba_rank")
                if claim.traffic_source_status == "parent_shared_revalidated" and not claim.boundary:
                    traffic_failures.append(f"{claim.claim_id}:missing_child_match_boundary")
            checks.append({
                "check": "highlights:traffic_term_qualification",
                "status": "FAIL" if traffic_failures else "PASS",
                "detail": (
                    f"Traffic-term qualification failed: {traffic_failures}."
                    if traffic_failures else
                    "All published traffic terms have qualified SellerSprite scope and a valid ABA rank."
                ),
            })

            last_non_traffic = max(
                (index for index in range(len(phrase_claims)) if index not in traffic_indexes),
                default=-1,
            )
            traffic_out_of_order = bool(traffic_indexes and min(traffic_indexes) < last_non_traffic)
            checks.append({
                "check": "highlights:traffic_term_position",
                "status": "FAIL" if traffic_out_of_order else "PASS",
                "detail": (
                    "Traffic terms must remain after higher-value decision phrases."
                    if traffic_out_of_order else
                    "Traffic terms, when present, remain in the final optional layer."
                ),
            })

            first_75_claims = []
            search_from = 0
            for phrase, claim in zip(highlight_phrases, phrase_claims):
                start = listing.item_highlights.text.casefold().find(phrase.casefold(), search_from)
                if start < 0:
                    start = search_from
                search_from = start + len(phrase)
                if start < 75 and claim:
                    first_75_claims.append(claim)
            first_75_decision_claims = [
                claim for claim in first_75_claims
                if claim.decision_role in allowed_decision_roles
                and claim.claim_type != "search_synonym"
                and claim.traffic_source_status == "not_applicable"
            ]
            checks.append({
                "check": "highlights:first_75_decision_value",
                "status": "PASS" if first_75_decision_claims else "FAIL",
                "detail": (
                    "The first 75 Highlight characters contain non-traffic buyer decision value."
                    if first_75_decision_claims else
                    "The first 75 Highlight characters cannot be empty or traffic-only."
                ),
            })

        fact_patterns = {
            "AWG": r"\bAWG\b",
            "PCS": r"\bPCS\b",
            "nylon": r"\bnylon\b",
            "copper": r"\bcopper\b",
            "insulated": r"\binsulated\b",
            "waterproof": r"\bwaterproof\b",
            "male": r"\bmale\b",
            "female": r"\bfemale\b",
        }
        atomic_modules = ["title", "item_highlights"] + [f"bullet_{i}" for i in range(1, 6)]
        atomic_failures = []
        for module in atomic_modules:
            module_text = _claim_module_text(listing, module)
            if not module_text:
                continue
            claim_text = _published_claim_text(listing, module)
            missing_numbers = sorted(_numeric_tokens(module_text) - _numeric_tokens(claim_text))
            missing_terms = [
                label for label, pattern in fact_patterns.items()
                if re.search(pattern, module_text, re.I) and not re.search(pattern, claim_text, re.I)
            ]
            if missing_numbers or missing_terms:
                atomic_failures.append({
                    "module": module,
                    "missing_numbers": missing_numbers,
                    "missing_terms": missing_terms,
                })
        checks.append({
            "check": "claim_ledger:atomic_fact_coverage",
            "status": "FAIL" if atomic_failures else "PASS",
            "detail": (
                f"Uncovered atomic facts: {atomic_failures}."
                if atomic_failures else
                "All numeric, unit, material, insulation, waterproof, and gender facts are covered by published claims."
            ),
        })

        bullet_5_boundary = any(
            claim.module == "bullet_5"
            and claim.status in {"approved", "conditional"}
            and claim.claim_type == "usage_boundary"
            and bool(claim.boundary)
            for claim in listing.claim_ledger
        )
        checks.append({
            "check": "bullets:b5_boundary",
            "status": "PASS" if bullet_5_boundary else "FAIL",
            "detail": (
                "Bullet 5 has an evidence-backed usage boundary."
                if bullet_5_boundary else
                "Bullet 5 must have an approved/conditional usage_boundary claim with an explicit boundary."
            ),
        })

    # 8. Verified variant/pack reconciliation
    if listing.verified_facts:
        facts = listing.verified_facts
        total_pieces = int(facts.get("total_pieces") or 0)
        male_total = int(facts.get("male_total") or 0)
        female_total = int(facts.get("female_total") or 0)
        components = facts.get("components") or []
        calculated_total = sum(
            int(item.get("male") or 0) + int(item.get("female") or 0)
            for item in components if isinstance(item, dict)
        )
        failures = []
        if calculated_total != total_pieces or male_total + female_total != total_pieces:
            failures.append(
                f"component/gender totals do not reconcile: components={calculated_total}, "
                f"male+female={male_total + female_total}, expected={total_pieces}"
            )
        if listing.title and not re.search(rf"\b{total_pieces}\s*PCS\b", listing.title.text, re.I):
            failures.append("Title does not contain the verified total piece count")
        if listing.bullet_points and listing.bullet_points.bullets:
            bullet_1_norm = _normalized_text(listing.bullet_points.bullets[0])
            for item in components:
                expected = _normalized_text(
                    f"{item.get('label', '')} {int(item.get('male') or 0)} male "
                    f"{int(item.get('female') or 0)} female"
                )
                if expected and expected not in bullet_1_norm:
                    failures.append(f"Bullet 1 missing verified component split: {expected}")
        checks.append({
            "check": "variant_facts:cross_module_reconciliation",
            "status": "FAIL" if failures else "PASS",
            "detail": "; ".join(failures) if failures else "Title, Bullet 1, and verified pack totals reconcile; Highlights is not used as a variant ledger.",
        })
        required_fields = set(facts.get("required_decision_fields") or [])
        verified_fields = {
            key for key, value in (facts.get("verified_decision_fields") or {}).items()
            if value is not None and value != "" and value != [] and value != {}
        }
        missing_fields = sorted(required_fields - verified_fields)
        if required_fields:
            checks.append({
                "check": "verified_facts:category_must_answer",
                "status": "WARN" if missing_fields else "PASS",
                "detail": (
                    f"Missing category decision facts: {missing_fields}. Do not make compatibility claims until verified."
                    if missing_fields else
                    "All category must-answer decision facts are verified."
                ),
            })

    # 9. Cross-module information gain check
    if listing.title and listing.item_highlights:
        title_norm = _normalized_text(listing.title.text)
        title_tokens = _normalized_tokens(listing.title.text)
        stop_words = {"and", "for", "the", "of", "in", "with", "to", "a", "an", "or", "awg", "pcs"}
        phrases = [part.strip() for part in listing.item_highlights.text.split(",") if part.strip()]
        duplicate_phrases = [
            phrase for phrase in phrases
            if _normalized_text(phrase) and _normalized_text(phrase) in title_norm
        ]
        novel_phrases = [
            phrase for phrase in phrases
            if (_normalized_tokens(phrase) - title_tokens - stop_words)
        ]
        identity_only_repeats = [
            phrase for phrase in phrases
            if _normalized_tokens(phrase)
            and not (_normalized_tokens(phrase) - title_tokens - stop_words)
        ]
        checks.append({
            "check": "dedup:title_highlights",
            "status": "FAIL" if duplicate_phrases or identity_only_repeats else "PASS",
            "detail": (
                f"Highlights repeats Title-owned information without decision gain: "
                f"complete={duplicate_phrases}, identity_only={identity_only_repeats}."
                if duplicate_phrases or identity_only_repeats else
                "Highlights does not restate Title-owned identity or specifications without decision gain."
            ),
        })
        single_phrase_allowed = bool(listing.item_highlights.single_phrase_exception_reason.strip())
        checks.append({
            "check": "information_gain:title_highlights",
            "status": "PASS" if len(novel_phrases) >= 2 or (len(novel_phrases) == 1 and single_phrase_allowed) else "FAIL",
            "detail": (
                f"Highlights adds {len(novel_phrases)} phrase(s) with new decision information."
                if len(novel_phrases) >= 2 else
                f"Single high-value decision phrase accepted: {listing.item_highlights.single_phrase_exception_reason}"
                if len(novel_phrases) == 1 and single_phrase_allowed else
                "Highlights must add at least 2 decision-relevant phrases beyond the Title, or record a justified single-phrase exception."
            ),
        })
        repeated_selection_facts = sorted(
            _selection_facts(listing.title.text) & _selection_facts(listing.item_highlights.text)
        )
        checks.append({
            "check": "dedup:title_highlights_information_units",
            "status": "FAIL" if repeated_selection_facts else "PASS",
            "detail": (
                f"Highlights repeats Title selection facts: {repeated_selection_facts}."
                if repeated_selection_facts else
                "Highlights does not repeat Title quantity, unit, range, or gender selection facts."
            ),
        })

    # Aggregate
    failed = [c for c in checks if c["status"] == "FAIL"]
    warnings = [c for c in checks if c["status"] == "WARN"]
    passed = len(checks) - len(failed) - len(warnings)

    return {
        "passed": len(failed) == 0,
        "total_checks": len(checks),
        "passed_count": passed,
        "warnings": len(warnings),
        "failed": len(failed),
        "checks": checks,
    }


def print_copy_integrity_report(report: dict):
    """Pretty-print integrity check results."""
    print()
    print("=" * 60)
    print("  Listing Copy Integrity Check")
    print("=" * 60)
    for c in report["checks"]:
        icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}.get(c["status"], "?")
        print(f"  {icon} [{c['status']}] {c['check']}")
        print(f"     {c['detail']}")
    print("-" * 60)
    print(f"  Total: {report['total_checks']} checks | "
          f"✅ {report['passed_count']} pass | "
          f"⚠️ {report['warnings']} warn | "
          f"❌ {report['failed']} fail")
    if report["passed"]:
        print("  VERDICT: PASS — Listing copy is CDQ-compliant and complete.")
    else:
        print("  VERDICT: FAIL — Fix the issues above before submitting to Seller Central.")
    print("=" * 60)
    print()

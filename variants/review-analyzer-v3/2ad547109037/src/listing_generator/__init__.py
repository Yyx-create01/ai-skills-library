"""VOC → Amazon Listing Copy generator.

Generates complete, CDQ-compliant Amazon listing copy (Title, Item Highlights,
Bullet Points, Product Description, Search Terms) driven by VOC deep analysis.
"""

from .schemas import (
    ListingCopy, TitleSection, HighlightsSection, BulletSection,
    DescriptionSection, SearchTermsSection, KeywordLayers,
)
from .generator import (
    prepare_voc_context, load_prompt, parse_listing_copy,
    save_listing_copy, save_listing_copy_markdown,
    run_copy_integrity_check, print_copy_integrity_report,
)

__all__ = [
    "ListingCopy", "TitleSection", "HighlightsSection", "BulletSection",
    "DescriptionSection", "SearchTermsSection", "KeywordLayers",
    "prepare_voc_context", "load_prompt", "parse_listing_copy",
    "save_listing_copy", "save_listing_copy_markdown",
    "run_copy_integrity_check", "print_copy_integrity_report",
]

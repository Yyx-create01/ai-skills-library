"""A+ Content Module Plan data structures."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class APlusModule:
    """Specification for one A+ content module."""
    module_id: str                   # "module_1" through "module_7"
    module_type: str                 # Amazon A+ module template type
    strategy_alignment: str          # Which strategy this module serves
    half: str = ""                   # "top" (emotional capture) | "bottom" (rational reassure)
    order: int = 1                   # Display order
    information_goal: str = ""       # Buyer question this module answers
    content_direction: str = ""      # Specific content (VOC-verified claims only)
    visual_language: str = ""        # Visual style, color, imagery direction
    headline_candidate: str = ""     # Suggested headline
    body_copy_guidelines: str = ""   # Must-include / must-avoid copy rules
    image_direction: str = ""        # Image suggestions for this module
    alt_text: str = ""               # REQUIRED: Image alt-text for Rufus indexing (P2-2)
    evidence_required: str = "medium"  # "high" | "medium" | "narrative_only"
    voc_anchor: List[str] = field(default_factory=list)  # review_ids supporting this module


@dataclass
class APlusPlan:
    """Complete A+ content module plan driven by VOC insights."""
    product_asin: str
    generated_at: str
    primary_strategy: str            # "frontal_surpass" | "dimension_shift" |
                                     # "scene_exclusivity" | "trust_clarity"
    secondary_strategy: Optional[str] = None
    strategy_rationale: str = ""     # Why this strategy, backed by VOC data
    strategy_selection_scores: Dict[str, float] = field(default_factory=dict)
    two_half_architecture: Dict[str, str] = field(default_factory=dict)
    # { "top_half_goal": "", "bottom_half_goal": "", "halfway_checkpoint": "" }
    differentiation_summary: str = ""  # Core differentiation from VOC
    modules: List[APlusModule] = field(default_factory=list)  # 3-5 modules
    global_constraints: Dict[str, str] = field(default_factory=dict)  # Brand voice, compliance
    buyer_pathway: str = ""          # How modules guide the buyer through decision

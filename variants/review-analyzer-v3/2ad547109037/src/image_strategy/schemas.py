"""Image Strategy data structures."""

from dataclasses import dataclass, field
from typing import List, Optional, Literal, Dict


@dataclass
class StyleLock:
    """Cross-image visual consistency lock.

    Locks the shared visual DNA across all 7 listing images + A+ modules.
    Every image references this lock instead of independently describing its
    visual style, ensuring the entire visual system reads as one brand.

    Inspired by ecom-details-image's Campaign Style Lock methodology.
    """
    # Color palette — the only colors used across all images
    palette_primary: str = ""           # Dominant brand color (hex or named)
    palette_secondary: str = ""         # Supporting color
    palette_accent: str = ""            # High-contrast callout color (use sparingly)
    palette_neutrals: str = "white, #333333"  # Background + body text neutrals

    # Tone
    color_temperature: Literal["warm", "cool", "neutral"] = "neutral"
    white_balance_k: int = 5500         # White balance reference

    # Typography — locked across all text-bearing images
    font_headline: str = "Montserrat Bold"  # 36pt+ headlines
    font_body: str = "Inter Regular"        # 24pt+ body/callouts
    font_icon_style: str = "line"           # "line" | "filled" | "dual-tone"

    # Lighting — same direction/quality for all photos
    lighting_key: str = "soft"              # "soft" | "hard" | "natural"
    lighting_direction: str = "top-left"    # Key light position
    lighting_fill: str = "bottom-bounce"    # Fill light approach
    shadow_style: str = "soft-ground"       # "none" | "soft-ground" | "hard-cast"

    # Composition — shared layout rules
    composition_layout: str = ""            # e.g. "left-text-right-product, callout arrows top-right"
    composition_frame_margin: str = "5%"    # Safe margin for Amazon zoom/crop

    # Background
    background_style: str = ""             # "pure-white" | "light-gray-texture" |
                                            # "scene-real" | "gradient-subtle"
    background_description: str = ""        # Human-readable guidance for photographers

    # Brand identity guardrails
    logo_placement: str = ""               # Where/how logo appears (if at all)
    forbidden_elements: List[str] = field(default_factory=list)
    # e.g. ["drop shadows on text", "lens flare", "saturated gradients"]


@dataclass
class ImageScript:
    """10-field executable brief for one listing image."""
    image_id: str                    # "image_1" through "image_7"
    image_role: str                  # "main" | "trust" | "compatibility" |
                                     # "scenario" | "differentiation" | "boundary" | "social_proof"
    content_goal: str                # Information this image must communicate
    visual_goal: str                 # Buyer uncertainty this image resolves
    visual_composition: str          # Framing, angle, comparison type, background
    copy_density: Literal["none", "minimal_label", "infographic"] = "none"
    copy_candidate: str = ""         # Allowed text (empty for main image per Amazon rules)
    brand_style: str = ""            # Color, typography, icon direction
    avoid_pattern: str = ""          # Competitor patterns to reject
    proof_needed: str = ""           # "real_photography" | "test_certification" |
                                     # "structural_diagram" | "comparison_shot"
    designer_notes: str = ""         # Additional execution guidance
    voc_anchor: List[str] = field(default_factory=list)  # review_ids supporting this goal
    scene_context: Optional[str] = None  # Behavioral scene: person, moment, environment, constraint, action, task, result


@dataclass
class ImageStrategyBrief:
    """Complete 7-image strategy brief driven by VOC insights."""
    product_asin: str
    generated_at: str
    overall_strategy: str            # 2-3 sentence strategy summary
    buyer_visual_needs: List[str]    # Top visual needs discovered from VOC
    competitor_visual_context: Optional[str] = None  # What competitors show vs VOC needs
    images: List[ImageScript] = field(default_factory=list)  # Exactly 7
    scene_image_map: dict = field(default_factory=dict)      # Scene → applicable image_ids
    style_lock: Optional["StyleLock"] = None  # Cross-image visual consistency lock
    testing_plan: Optional[dict] = None  # Legacy field; new VOC-only generation does not create metric plans

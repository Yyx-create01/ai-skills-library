"""Visual Gap Analysis data structures."""

from dataclasses import dataclass, field
from typing import List, Optional, Dict


@dataclass
class CompetitorVisualProfile:
    """What one competitor is doing visually."""
    competitor_name: str
    main_image_style: str = ""        # Described visual approach
    image_count: int = 0
    visual_themes: List[str] = field(default_factory=list)
    information_shown: List[str] = field(default_factory=list)
    information_missing: List[str] = field(default_factory=list)
    aplus_style: Optional[str] = None
    aplus_modules_count: int = 0
    aplus_modules_types: List[str] = field(default_factory=list)
    visual_strengths: List[str] = field(default_factory=list)
    visual_weaknesses: List[str] = field(default_factory=list)


@dataclass
class VisualGapReport:
    """Competitive visual landscape analysis."""
    product_asin: str
    generated_at: str
    competitors_analyzed: int = 0
    competitor_profiles: List[CompetitorVisualProfile] = field(default_factory=list)
    common_patterns: List[str] = field(default_factory=list)       # Visual homogeneity
    differentiation_opportunities: List[Dict[str, str]] = field(default_factory=list)
    voc_demands_unmet_visually: List[str] = field(default_factory=list)
    recommended_visual_differentiation: str = ""
    image_strategy_enhancements: Dict[str, str] = field(default_factory=dict)
    aplus_strategy_enhancements: Dict[str, str] = field(default_factory=dict)

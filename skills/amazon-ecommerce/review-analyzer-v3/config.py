"""review-analyzer-v3 configuration.

Extended from v2 Config with v3-specific settings.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    # ── Paths ──
    PROJECT_ROOT: Path = Path(__file__).parent
    OUTPUT_DIR: str = field(default_factory=lambda: os.getenv("OUTPUT_DIR", "./output"))
    REFERENCES_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "references")
    ASSETS_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "assets")
    DATA_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "data")
    PROMPTS_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "src" / "prompts")

    # ── Data Source ──
    DATA_SOURCE: str = field(default_factory=lambda: os.getenv("DATA_SOURCE", "csv"))
    FEISHU_APP_ID: str = field(default_factory=lambda: os.getenv("FEISHU_APP_ID", ""))
    FEISHU_APP_SECRET: str = field(default_factory=lambda: os.getenv("FEISHU_APP_SECRET", ""))
    FEISHU_BASE_ID: str = field(default_factory=lambda: os.getenv("FEISHU_BASE_ID", ""))
    FEISHU_TABLE_ID: str = field(default_factory=lambda: os.getenv("FEISHU_TABLE_ID", ""))
    FEISHU_VIEW_ID: str = field(default_factory=lambda: os.getenv("FEISHU_VIEW_ID", ""))

    # ── CLI Engine ──
    CLAUDE_CLI_CMD: str = "claude"
    CLI_TIMEOUT: int = 600

    # ── Analysis ──
    MAX_REVIEWS: int = 500
    BATCH_SIZE: int = 30              # Reviews per tagging batch
    MAX_CONCURRENT_AGENTS: int = 4    # Capped at 8

    # ── Persona ──
    PERSONA_MIN_COUNT: int = 3
    MAX_PERSONAS: int = 4
    SAMPLES_PER_PERSONA: int = 6

    # ── v3: Image Strategy ──
    IMAGE_COUNT: int = 7              # Always 7 images for Amazon
    IMAGE_FIELDS: int = 12            # 10 main + voc_anchor + scene_context
    VOC_TO_IMAGE_ENABLED: bool = True

    # ── v3: A+ Strategy ──
    APLUS_STRATEGIES: list = field(default_factory=lambda: [
        "frontal_surpass", "dimension_shift", "scene_exclusivity", "trust_clarity"
    ])
    APLUS_MIN_MODULES: int = 3
    APLUS_MAX_MODULES: int = 5
    VOC_TO_APLUS_ENABLED: bool = True

    # ── v3: Visual Gap ──
    VISUAL_GAP_ENABLED: bool = True   # Requires competitor data input

    # ── Output ──
    GENERATE_HTML: bool = True
    CSV_ENCODING: str = "utf-8-sig"
    PROJECT_NAME: str = "评论分析项目"
    HTML_CREATOR_NAME: str = field(default_factory=lambda: os.getenv("HTML_CREATOR_NAME", ""))

    def __post_init__(self):
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)

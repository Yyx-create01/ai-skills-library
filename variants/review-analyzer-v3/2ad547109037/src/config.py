"""review-analyzer-v3 src configuration.

Extended from v2's src/config.py with v3-specific analysis settings.
"""

import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class Config:
    # ── Paths ──
    PROJECT_ROOT: Path = field(default_factory=lambda: Path(__file__).parent.parent)
    OUTPUT_DIR: Path = field(default_factory=lambda: Path(
        os.getenv("OUTPUT_DIR", str(Path(__file__).parent.parent / "output"))))
    REFERENCES_DIR: Path = field(default_factory=lambda: Path(__file__).parent.parent / "references")
    ASSETS_DIR: Path = field(default_factory=lambda: Path(__file__).parent.parent / "assets")
    DATA_DIR: Path = field(default_factory=lambda: Path(__file__).parent.parent / "data")
    TEMPLATE_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "templates")
    PROMPTS_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "prompts")

    # ── CLI Engine ──
    CLI_ENGINE: str = ""  # 可选: claude / opencode / 留空自动探测
    CLAUDE_CLI_CMD: str = "claude"
    OPENCODE_CLI_CMD: str = "opencode"
    CLI_TIMEOUT: int = int(os.getenv("CLI_TIMEOUT", "600"))

    # ── Data Source ──
    DATA_SOURCE: str = "csv"

    # ── Sorftime Data Source ──
    SORFTIME_API_KEY: str = os.getenv("SORFTIME_API_KEY", "")
    SORFTIME_MODE: str = "mcp"  # 可选: mcp / api / cli
    SORFTIME_BASE_URL: str = "https://mcp.sorftime.com"
    SORFTIME_MAX_REVIEWS: int = 100  # Sorftime 单次最多返回 100 条

    # ── Feishu / Lark Sync ──
    FEISHU_SYNC: bool = False
    LARK_CLI_CMD: str = "lark-cli"

    # ── Quick Mode ──
    QUICK_MODE_MAX_REVIEWS: int = 30

    # ── Analysis ──
    MAX_REVIEWS: int = 500
    BATCH_SIZE: int = 30
    TAG_SYSTEM_PATH: str = "tag_system.yaml"

    # ── Persona ──
    PERSONA_MIN_COUNT: int = 3
    MAX_PERSONAS: int = 4
    SAMPLES_PER_PERSONA: int = 6

    # ── Output ──
    GENERATE_HTML: bool = True
    CSV_ENCODING: str = "utf-8-sig"
    PROJECT_NAME: str = "评论分析项目"
    HTML_CREATOR_NAME: str = os.getenv("HTML_CREATOR_NAME", "")
    DEFAULT_TEMPLATE: str = "deep-voc"
    CHART_ENGINE: str = "chartjs"
    CHART_COLOR_PALETTE: str = "premium-gold"

    # ── Concurrency ──
    MAX_CONCURRENT_AGENTS: int = min(int(os.getenv("MAX_CONCURRENT", "4")), 8)

    # ── Report Format ──
    INSIGHTS_FORMAT: str = "txt"
    INSIGHTS_CHAPTERS: str = "all"

    # ── v3: Extended Chapters ──
    V3_CHAPTERS_ENABLED: bool = True
    V3_CHAPTERS: list = field(default_factory=lambda: [
        "chapter_19_image_strategy",
        "chapter_20_aplus_planning",
        "chapter_21_visual_gap",
    ])

    # ── v3: Output ──
    EXPORT_IMAGE_BRIEF_JSON: bool = True
    EXPORT_APLUS_PLAN_JSON: bool = True
    EXPORT_VISUAL_GAP_JSON: bool = True

    def __post_init__(self):
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # 并发上限保护：超过 8 可能导致系统资源不足或 CLI rate limit
        MAX_CONCURRENT_CAP = 8
        if self.MAX_CONCURRENT_AGENTS > MAX_CONCURRENT_CAP:
            self.MAX_CONCURRENT_AGENTS = MAX_CONCURRENT_CAP

        # CLI 引擎探测：优先环境变量，其次自动探测，找不到也不报错
        import shutil
        env_engine = os.getenv("CLI_ENGINE", "").lower()
        if env_engine in ("claude", "opencode"):
            self.CLI_ENGINE = env_engine

        if not self.CLI_ENGINE:
            # 自动探测: 优先 claude，其次 opencode
            # 使用 shutil.which() 跨平台兼容 (Windows/Linux/macOS)
            if shutil.which(self.CLAUDE_CLI_CMD):
                self.CLI_ENGINE = "claude"
            elif shutil.which(self.OPENCODE_CLI_CMD):
                self.CLI_ENGINE = "opencode"
            else:
                self.CLI_ENGINE = "none"

    @property
    def cli_cmd(self) -> str:
        """获取当前 CLI 引擎的命令名"""
        return self.OPENCODE_CLI_CMD if self.CLI_ENGINE == "opencode" else self.CLAUDE_CLI_CMD

    def build_cli_cmd(self, prompt: str) -> list:
        """构建 CLI 调用命令（统一入口）

        自动解析绝对路径并根据当前引擎类型构建正确的命令参数。

        Args:
            prompt: 要传递给 CLI 的提示词

        Returns:
            命令列表，可直接传递给 subprocess.run()

        Raises:
            RuntimeError: 当 CLI 不可用时
        """
        import shutil

        if self.CLI_ENGINE == "none":
            raise RuntimeError(
                "❌ 当前无可用的 CLI 引擎。洞察报告和 HTML 看板生成需要 CLI。\n"
                "请安装 Claude Code 或 OpenCode 并加入 PATH"
            )

        cli_path = shutil.which(self.cli_cmd)
        if not cli_path:
            raise RuntimeError(
                f"❌ 找不到 CLI 引擎: {self.cli_cmd}\n"
                f"请确保已安装并加入 PATH"
            )

        if self.CLI_ENGINE == "opencode":
            return [cli_path, "run", prompt]
        else:
            # Use stdin for prompt to avoid Windows cmd line length limit
            return [cli_path, "--print", "--dangerously-skip-permissions"]


    @property
    def tag_system_path(self) -> Path:
        """获取标签体系配置文件路径"""
        return self.REFERENCES_DIR / self.TAG_SYSTEM_PATH

    def _get_project_dir(self, asin: str) -> Path:
        """获取项目输出目录: {ASIN}-{PROJECT_NAME}-{月.日}"""
        now = datetime.now()
        date_str = f"{now.month}.{now.day}"
        project_dir = self.OUTPUT_DIR / f"{asin}-{self.PROJECT_NAME}-{date_str}"
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def get_csv_path(self, asin: str) -> Path:
        """获取 CSV 输出路径: 评论采集及打标数据_{ASIN}.csv"""
        project_dir = self._get_project_dir(asin)
        return project_dir / f"评论采集及打标数据_{asin}.csv"

    def get_html_path(self, asin: str) -> Path:
        """获取 HTML 报告输出路径: 可视化洞察报告_{ASIN}.html"""
        project_dir = self._get_project_dir(asin)
        return project_dir / f"可视化洞察报告_{asin}.html"

    def get_md_path(self, asin: str) -> Path:
        """获取 Markdown 洞察输出路径: 分析洞察报告_{ASIN}.md"""
        project_dir = self._get_project_dir(asin)
        return project_dir / f"分析洞察报告_{asin}.md"

    def check_lark_cli(self) -> bool:
        """检查飞书 CLI 是否可用"""
        import shutil
        return shutil.which(self.LARK_CLI_CMD) is not None

    def check_sorftime_config(self) -> bool:
        """检查 Sorftime 配置是否可用"""
        return bool(self.SORFTIME_API_KEY)

    def list_templates(self) -> list:
        """列出可用的可视化模板"""
        if not self.TEMPLATE_DIR.exists():
            return []
        templates = []
        for d in sorted(self.TEMPLATE_DIR.iterdir()):
            if d.is_dir() and (d / "dashboard.html").exists():
                templates.append({
                    "name": d.name,
                    "path": str(d / "dashboard.html")
                })
        return templates


# 全局配置实例
config = Config()

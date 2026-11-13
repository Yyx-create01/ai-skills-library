"""
Prompt Manager Module V2.0

从独立的 .md 文件加载 prompt 模板，支持动态内容插入和条件章节控制。
将 Prompt 从 Python 代码中抽离为独立文件，便于迭代和维护。
"""

import ast
import copy
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ==================== 路径常量 ====================

PROMPTS_DIR = Path(__file__).parent
CHAPTERS_DIR = PROMPTS_DIR / "chapters"
CHAPTERS_V3_DIR = PROMPTS_DIR / "chapters_v3"

# 所有可用的 prompt 模板文件
PROMPT_FILES: Dict[str, Path] = {
    "tagging": PROMPTS_DIR / "tagging.md",
    "persona": PROMPTS_DIR / "persona.md",
    "insights_v2": PROMPTS_DIR / "insights_v2.md",
    "pre_purchase_uncertainty": PROMPTS_DIR / "pre_purchase_uncertainty.md",
}

# 章节配置：章节编号 -> 配置字典
CHAPTER_CONFIG: Dict[int, Dict[str, Any]] = {
    -1: {"file": "chapter_status_gate.md", "conditional": False, "key": "status_gate"},
    0: {"file": "chapter_00_synthesis.md", "conditional": False, "key": "synthesis"},
    1: {"file": "chapter_01_overview.md", "conditional": False, "key": "overview"},
    2: {"file": "chapter_02_stats.md", "conditional": False, "key": "stats"},
    3: {"file": "chapter_03_persona.md", "conditional": False, "key": "persona"},
    4: {"file": "chapter_04_value.md", "conditional": False, "key": "value"},
    5: {"file": "chapter_05_painpoints.md", "conditional": False, "key": "painpoints"},
    6: {"file": "chapter_06_recommendations.md", "conditional": False, "key": "recommendations"},
    7: {"file": "chapter_07_opportunities.md", "conditional": False, "key": "opportunities"},
    8: {"file": "chapter_08_user_stories.md", "conditional": False, "key": "user_stories"},
    9: {
        "file": "chapter_09_time_trend.md",
        "conditional": True,
        "condition_field": "has_review_date",
        "key": "time_trend",
    },
    10: {"file": "chapter_10_sentiment_gap.md", "conditional": False, "key": "sentiment_gap"},
    11: {"file": "chapter_11_keyword_clustering.md", "conditional": False, "key": "keyword_clustering"},
    12: {"file": "chapter_12_purchase_funnel.md", "conditional": False, "key": "purchase_funnel"},
    13: {"file": "chapter_13_action_dashboard.md", "conditional": False, "key": "action_dashboard"},
    14: {"file": "chapter_appendix_data.md", "conditional": False, "key": "data_appendix"},
    15: {"file": "chapter_14_scenario_deep.md", "conditional": False, "key": "scenario_deep"},
    16: {"file": "chapter_15_jtbd.md", "conditional": False, "key": "jtbd"},
    17: {
        "file": "chapter_experience_divergence.md",
        "conditional": True,
        "condition_field": "has_polarized_ratings",
        "key": "experience_divergence",
    },
    18: {"file": "chapter_false_positives.md", "conditional": False, "key": "false_positives"},
    # v3 extended chapters (always included when V3_CHAPTERS_ENABLED)
    19: {
        "file": "chapter_19_image_strategy.md", "conditional": True,
        "condition_field": "intent_listing", "key": "image_strategy", "v3": True,
    },
    20: {
        "file": "chapter_20_aplus_planning.md", "conditional": True,
        "condition_field": "intent_listing", "key": "aplus_planning", "v3": True,
    },
    21: {"file": "chapter_21_visual_gap.md", "conditional": False, "key": "visual_gap", "v3": True},
    22: {
        "file": "chapter_22_listing_copy.md", "conditional": True,
        "condition_field": "intent_listing", "key": "listing_copy", "v3": True,
    },
    23: {
        "file": "chapter_23_product_development.md", "conditional": True,
        "condition_field": "intent_development", "key": "product_development", "v3": True,
    },
    24: {
        "file": "chapter_24_bundle_architecture.md", "conditional": True,
        "condition_field": "intent_development", "key": "bundle_architecture", "v3": True,
    },
}


class PromptLoadError(Exception):
    """Prompt 加载异常"""
    pass


# ==================== 核心加载函数 ====================


def load_prompt(name: str) -> str:
    if name not in PROMPT_FILES:
        available = ", ".join(PROMPT_FILES.keys())
        raise ValueError(f"未知的模板名称 '{name}'，可用模板: {available}")
    file_path = PROMPT_FILES[name]
    if not file_path.exists():
        raise PromptLoadError(f"模板文件不存在: {file_path}")
    try:
        content = file_path.read_text(encoding="utf-8")
        logger.debug("成功加载模板: %s (%d 字符)", name, len(content))
        return content
    except OSError as e:
        raise PromptLoadError(f"读取模板文件失败 [{file_path}]: {e}") from e


def load_chapter(chapter_num: int) -> str:
    if chapter_num not in CHAPTER_CONFIG:
        valid = sorted(CHAPTER_CONFIG.keys())
        raise ValueError(f"无效章节编号 {chapter_num}，有效值: {valid}")
    config = CHAPTER_CONFIG[chapter_num]
    # v3 chapters are in chapters_v3/ subdirectory
    if config.get("v3"):
        file_path = CHAPTERS_V3_DIR / config["file"]
    else:
        file_path = CHAPTERS_DIR / config["file"]
    if not file_path.exists():
        raise PromptLoadError(f"章节文件不存在: {file_path}")
    try:
        content = file_path.read_text(encoding="utf-8")
        logger.debug("成功加载章节 %d: %s (%d 字符)", chapter_num, config["file"], len(content))
        return content
    except OSError as e:
        raise PromptLoadError(f"读取章节文件失败 [{file_path}]: {e}") from e


def list_chapters() -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    for num, config in CHAPTER_CONFIG.items():
        result.append({
            "chapter_num": num,
            "key": config["key"],
            "file": config["file"],
            "conditional": config["conditional"],
            "condition_field": config.get("condition_field"),
            "v3": config.get("v3", False),
        })
    return result


def get_active_chapters(context: Optional[Dict[str, Any]] = None) -> List[int]:
    return _resolve_conditionals(None, context)


def get_chapter_info(chapter_num: int) -> Optional[Dict[str, Any]]:
    config = CHAPTER_CONFIG.get(chapter_num)
    if config is None:
        return None
    return {
        "chapter_num": chapter_num,
        "key": config["key"],
        "file": config["file"],
        "conditional": config["conditional"],
        "condition_field": config.get("condition_field"),
        "v3": config.get("v3", False),
    }


# ==================== 内部工具函数 ====================

def _resolve_conditionals(
    chapters: Optional[List[int]],
    context: Optional[Dict[str, Any]],
) -> List[int]:
    if chapters is not None:
        target_chapters = chapters
    else:
        target_chapters = list(CHAPTER_CONFIG.keys())
    resolved: List[int] = []
    context = dict(context or {})
    analysis_intent = context.get("analysis_intent", "listing_optimization")
    context.setdefault(
        "intent_listing", analysis_intent in {"listing_optimization", "both"}
    )
    context.setdefault(
        "intent_development", analysis_intent in {"product_development", "both"}
    )
    for num in target_chapters:
        if num not in CHAPTER_CONFIG:
            logger.warning("跳过无效章节编号: %d", num)
            continue
        config = CHAPTER_CONFIG[num]
        if config["conditional"]:
            condition_field = config.get("condition_field", "")
            if not context.get(condition_field, False):
                logger.info(
                    "跳过条件章节 %d（%s）：条件 '%s' 未满足",
                    num, config["key"], condition_field,
                )
                continue
        # v3 chapters: check if v3 chapters are enabled
        if config.get("v3") and not context.get("v3_chapters_enabled", True):
            continue
        resolved.append(num)
    return resolved


def _render_template(template: str, variables: Dict[str, str]) -> str:
    """两遍扫描替换占位符。

    第一遍替换直接占位符。由于 CHAPTER_PROMPTS 等变量本身包含占位符
    （如章节 md 中引用了 {{TOTAL}}），需第二遍兜底替换。
    """
    result = template
    for _ in range(2):  # 两遍：兜底变量值中嵌套的占位符
        for key, value in variables.items():
            placeholder = "{{" + key.upper() + "}}"
            result = result.replace(placeholder, str(value))
    remaining = re.findall(r"\{\{[A-Z_]+\}\}", result)
    if remaining:
        logger.warning("存在未替换的占位符: %s", remaining)
    return result


def _normalize_tags(tags: Any) -> dict:
    if isinstance(tags, dict):
        return tags
    if isinstance(tags, str):
        try:
            return ast.literal_eval(tags)
        except (ValueError, SyntaxError):
            return {}
    return {}


# ==================== 数据预处理函数 ====================

_NOISE_VALUES = {"不明", "未提及", "无", "未知", "不明确", "其他"}


def _preprocess_dimensional_stats(
    dimensional_stats: Dict[str, Dict[str, int]],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    summary_parts: Dict[str, str] = {}
    appendix_parts: Dict[str, str] = {}
    for dim, count_dict in dimensional_stats.items():
        if not count_dict:
            continue
        total_dim = sum(count_dict.values())
        if total_dim == 0:
            continue
        noise_count = sum(count for val, count in count_dict.items() if val in _NOISE_VALUES)
        noise_ratio = noise_count / total_dim
        noise_pct = noise_ratio * 100
        valid_items = {
            val: count for val, count in count_dict.items()
            if val not in _NOISE_VALUES and count > 0
        }
        if len(valid_items) > 10:
            sorted_items = sorted(valid_items.items(), key=lambda x: x[1], reverse=True)
            top_items = dict(sorted_items[:10])
            other_count = sum(v for _, v in sorted_items[10:])
            if other_count > 0:
                top_items["(其他聚合)"] = other_count
            valid_items = top_items
        if noise_ratio > 0.6:
            reliability_label = f"[低信度: {noise_pct:.0f}% 数据缺失]"
        else:
            reliability_label = "[有效]"
        appendix_table = f"**{dim}** {reliability_label}\n\n"
        appendix_table += f"| {dim} 类别 | 人数 | 占比 |\n| :--- | :--- | :--- |\n"
        for val, count in count_dict.items():
            appendix_table += f"| {val} | {count} | {count / total_dim * 100:.1f}% |\n"
        appendix_parts[dim] = appendix_table
        if noise_ratio <= 0.6 and valid_items:
            valid_total = max(sum(valid_items.values()), 1)
            summary_table = f"**{dim}**\n\n"
            summary_table += f"| {dim} 类别 | 人数 | 占比 |\n| :--- | :--- | :--- |\n"
            for val, count in valid_items.items():
                summary_table += f"| {val} | {count} | {count / valid_total * 100:.1f}% |\n"
            summary_parts[dim] = summary_table
        elif noise_ratio > 0.6:
            summary_parts[dim] = f"**{dim}**: 数据缺失率 {noise_pct:.0f}%，详见附录。"
    return summary_parts, appendix_parts


def _build_core_stats(stats: Dict[str, Any]) -> str:
    lines: List[str] = []
    total_count = max(stats.get("total", 1), 1)
    sentiment_data = stats.get("sentiment", {})
    if sentiment_data:
        lines.append("**情感分布**:")
        for s, c in sentiment_data.items():
            lines.append(f"  - {s}: {c} 条 ({c / total_count * 100:.1f}%)")
    top_tags_data = stats.get("top_tags", {})
    if top_tags_data:
        lines.append("")
        lines.append("**高频标签 (Top 15)**:")
        for i, (t, c) in enumerate(list(top_tags_data.items())[:15]):
            lines.append(f"  {i + 1}. {t}: {c} 次")
    dimensional_stats = stats.get("dimensional_stats", {})
    repurchase_dims = [d for d in dimensional_stats if "复购" in d or "回购" in d or "再购" in d]
    for dim_key in repurchase_dims:
        dim_data = dimensional_stats[dim_key]
        total_dim = max(sum(dim_data.values()), 1)
        positive_count = sum(c for v, c in dim_data.items() if v not in _NOISE_VALUES and c > 0)
        lines.append("")
        lines.append(f"**{dim_key}**: 有意愿 {positive_count}/{total_dim} ({positive_count / total_dim * 100:.1f}%)")
    competitor_dims = [d for d in dimensional_stats if "竞品" in d or "品牌" in d or "对比" in d]
    for dim_key in competitor_dims:
        dim_data = dimensional_stats[dim_key]
        total_dim = max(sum(dim_data.values()), 1)
        valid_items = {v: c for v, c in dim_data.items() if v not in _NOISE_VALUES and c > 0}
        if valid_items:
            top_competitors = sorted(valid_items.items(), key=lambda x: x[1], reverse=True)[:5]
            competitor_str = ", ".join(f"{v}({c})" for v, c in top_competitors)
            lines.append("")
            lines.append(f"**{dim_key}**: {competitor_str}")
    return "\n".join(lines) if lines else "无核心统计数据"


def _render_personas_details(personas: List[Dict[str, Any]]) -> str:
    personas_details: List[str] = []
    for i, p in enumerate(personas):
        tags = _normalize_tags(p.get("tags", {}))
        meaningful_tags = {k: v for k, v in tags.items() if v and v not in _NOISE_VALUES}
        detail = f"### 画像 {i + 1}: {p['name']} ({p['count']} 条)\n"
        if meaningful_tags:
            detail += "标签特征: " + ", ".join(f"{k}:{v}" for k, v in meaningful_tags.items())
        else:
            detail += "标签特征: 无有效标签"
        personas_details.append(detail)
    return "\n\n".join(personas_details) if personas_details else "无画像数据"


def _compact_scene_analysis(scene_analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Keep deterministic scene totals while bounding prompt evidence size."""
    compact = {
        key: copy.deepcopy(value)
        for key, value in scene_analysis.items()
        if key not in {"scenes", "cross_scene_pain_matrix"}
    }
    all_scenes = list(scene_analysis.get("scenes", []))
    retained = [scene for scene in all_scenes if scene.get("review_count", 0) >= 3][:9]
    compact_scenes = []
    for scene in retained:
        item = {
            key: copy.deepcopy(scene.get(key))
            for key in (
                "scene", "review_count", "share_total_reviews_pct",
                "share_identified_scenes_pct", "sample_status", "average_rating",
                "positive_count", "positive_share_within_scene_pct", "neutral_count",
                "negative_count", "negative_share_within_scene_pct", "pain_review_count",
                "pain_coverage_within_scene_pct", "scene_source_counts", "task_completion",
            )
        }
        item["scene_aliases"] = scene.get("scene_aliases", [])[:6]
        item["top_tasks"] = [
            {
                **task,
                "task": str(task.get("task", ""))[:140],
            }
            for task in scene.get("top_tasks", [])[:3]
        ]
        item["quotes"] = [
            {**quote, "text": str(quote.get("text", ""))[:320]}
            for quote in scene.get("quotes", [])[:2]
        ]
        item["context_evidence"] = [
            {
                key: str(value)[:180]
                for key, value in chain.items()
                if key in {
                    "review_id", "person", "moment", "environment", "constraint",
                    "action", "task", "result", "why_chain", "evidence_quote", "confidence",
                }
            }
            for chain in scene.get("context_evidence", [])[:1]
        ]
        pains = []
        for pain in scene.get("pain_points", [])[:5]:
            compact_pain = {
                key: copy.deepcopy(pain.get(key))
                for key in (
                    "pain", "scope", "count", "share_within_scene_pct",
                    "share_all_reviews_pct", "dimensions",
                )
            }
            compact_pain["top_details"] = [
                {**detail, "detail": str(detail.get("detail", ""))[:140]}
                for detail in pain.get("top_details", [])[:3]
            ]
            compact_pain["review_ids"] = pain.get("review_ids", [])[:5]
            compact_pain["quotes"] = [
                {**quote, "text": str(quote.get("text", ""))[:280]}
                for quote in pain.get("quotes", [])[:1]
            ]
            pains.append(compact_pain)
        item["pain_points"] = pains
        compact_scenes.append(item)
    retained_names = {item.get("scene") for item in compact_scenes}
    omitted = [item for item in all_scenes if item.get("scene") not in retained_names]
    compact["scenes"] = compact_scenes
    compact["omitted_low_sample_scene_count"] = len(omitted)
    compact["omitted_low_sample_review_count"] = sum(
        item.get("review_count", 0) for item in omitted
    )
    compact["cross_scene_pain_matrix"] = copy.deepcopy(
        scene_analysis.get("cross_scene_pain_matrix", [])[:10]
    )
    for pain in compact["cross_scene_pain_matrix"]:
        pain["scenes"] = pain.get("scenes", [])[:10]
    return compact


def _compact_supplemental_evidence(evidence: Dict[str, Any]) -> Dict[str, Any]:
    compact = copy.deepcopy(evidence or {})
    basket = compact.get("basket_behavior", {})
    basket["pairs"] = [
        {
            "primary_asin": item.get("primary_asin", ""),
            "paired_asin": item.get("paired_asin", ""),
            "paired_title": str(item.get("paired_title", ""))[:180],
            "quarters": item.get("quarters", []),
        }
        for item in basket.get("pairs", [])[:30]
    ]
    demographics = compact.get("brand_demographics", {})
    demographics["segments"] = [
        {
            "dimension": item.get("dimension", ""),
            "segment": item.get("segment", ""),
            "brands": item.get("brands", []),
        }
        for item in demographics.get("segments", [])
    ]
    search = compact.get("search_query_semantics", {})
    terms = search.get("terms", [])
    if isinstance(terms, list):
        search["terms"] = [
            item.get("term", "") if isinstance(item, dict) else str(item)
            for item in terms[:120]
        ]
    if isinstance(terms, list) and len(terms) > 120:
        search["prompt_terms_truncated"] = True
        search["prompt_terms_total"] = len(terms)
    return compact


# ==================== 业务构建函数 ====================

def build_tagging_prompt(reviews: List[Dict[str, Any]]) -> str:
    if not reviews:
        raise ValueError("评论列表不能为空")
    template = load_prompt("tagging")
    simplified_reviews: List[Dict[str, Any]] = []
    for r in reviews:
        if not r.get("review_id"):
            logger.warning("跳过缺少 review_id 的评论: %s", r.get("title", "unknown"))
            continue
        simplified_reviews.append({
            "review_id": r.get("review_id", ""),
            "title": r.get("title", ""),
            "body": r.get("body", ""),
            "rating": r.get("rating", ""),
        })
    if not simplified_reviews:
        raise ValueError("没有有效的评论数据（所有评论缺少 review_id）")
    reviews_json = json.dumps(simplified_reviews, ensure_ascii=False, indent=2)
    variables: Dict[str, str] = {
        "BATCH_SIZE": str(len(simplified_reviews)),
        "REVIEWS_DATA": reviews_json,
    }
    prompt = _render_template(template, variables)
    logger.info("构建打标 prompt 完成: %d 条评论, %d 字符", len(simplified_reviews), len(prompt))
    return prompt


def build_persona_prompt(
    tagged_data: List[Dict[str, Any]],
    total_reviews: int,
    tagged_reviews: int,
) -> str:
    template = load_prompt("persona")
    tagged_json = json.dumps(tagged_data, ensure_ascii=False, indent=2)
    variables: Dict[str, str] = {
        "TOTAL_REVIEWS": str(total_reviews),
        "TAGGED_REVIEWS": str(tagged_reviews),
        "TAGGED_DATA": tagged_json,
    }
    prompt = _render_template(template, variables)
    logger.info("构建画像 prompt 完成: %d 条数据, %d 字符", len(tagged_data), len(prompt))
    return prompt


def build_insights_prompt(
    stats: Dict[str, Any],
    personas: List[Dict[str, Any]],
    samples: List[Dict[str, Any]],
    asin: str,
    product_name: Optional[str] = None,
    chapters: Optional[List[int]] = None,
    context: Optional[Dict[str, Any]] = None,
) -> str:
    template = load_prompt("insights_v2")
    context = context or {}
    resolved_chapters = _resolve_conditionals(chapters, context)
    chapter_prompts: List[str] = []
    for num in resolved_chapters:
        try:
            chapter_content = load_chapter(num)
            chapter_prompts.append(chapter_content)
        except PromptLoadError as e:
            logger.error("加载章节 %d 失败，跳过: %s", num, e)
    chapter_prompts_text = "\n\n---\n\n".join(chapter_prompts)
    dimensional_stats_raw = stats.get("dimensional_stats", {})
    dim_summary_parts, dim_appendix_parts = _preprocess_dimensional_stats(dimensional_stats_raw)
    if dim_summary_parts:
        dimensional_summary_text = "\n\n".join(dim_summary_parts.values())
    else:
        dimensional_summary_text = "无有效维度分布数据"
    if dim_appendix_parts:
        dimensional_appendix_text = "# 维度统计附录\n\n"
        dimensional_appendix_text += "以下为所有维度的完整统计数据，每项标注了信度等级。\n\n"
        dimensional_appendix_text += "\n\n".join(dim_appendix_parts.values())
    else:
        dimensional_appendix_text = "无维度统计数据"
    core_stats_text = _build_core_stats(stats)
    scene_analysis_text = json.dumps(
        _compact_scene_analysis(stats.get("scene_analysis", {})),
        ensure_ascii=False,
        indent=2,
    )
    supplemental_evidence_text = json.dumps(
        _compact_supplemental_evidence(context.get("supplemental_evidence", {})),
        ensure_ascii=False,
        indent=2,
    )
    competitor_reference_text = json.dumps(
        stats.get("competitor_reference", {}), ensure_ascii=False, indent=2
    )
    personas_details_text = _render_personas_details(personas)
    samples_details: List[str] = []
    for i, s in enumerate(samples):
        tags = _normalize_tags(s.get("tags", {}))
        sample = f"### 样本 {i + 1}\n"
        sample += f"**情感**: {s.get('sentiment', '不明')}\n"
        sample += f"**内容**: {s.get('body', '')[:300]}...\n"
        sample += f"**标签**: {', '.join(f'{k}:{v}' for k, v in tags.items() if v)}\n"
        behavior = s.get("behavior_evidence", {})
        meaningful_behavior = {
            k: v for k, v in behavior.items()
            if v and v not in _NOISE_VALUES and str(v).lower() != "none"
        }
        if meaningful_behavior:
            ordered_keys = [
                "scene_name", "person", "moment", "environment", "constraint", "action",
                "task", "result", "why_chain", "evidence_quote", "confidence",
            ]
            chain = " | ".join(
                f"{key}={meaningful_behavior[key]}"
                for key in ordered_keys if key in meaningful_behavior
            )
            sample += f"**行为证据链**: {chain}"
        else:
            sample += "**行为证据链**: 无直接证据"
        samples_details.append(sample)
    golden_samples = "\n\n".join(samples_details) if samples_details else "无样本数据"
    time_distribution = context.get("time_distribution_text", "无时间分布数据")
    uncertainties_list = context.get("pre_purchase_uncertainties", [])
    if uncertainties_list:
        from collections import Counter
        uncertainty_groups = Counter()
        uncertainty_examples = {}
        for u in uncertainties_list:
            key = u.get("uncertainty", u.get("signal_type", "unknown"))
            uncertainty_groups[key] += 1
            if key not in uncertainty_examples:
                uncertainty_examples[key] = {
                    "review_id": u.get("review_id", ""),
                    "excerpt": u.get("excerpt", "")[:120],
                    "signal_type": u.get("signal_type", ""),
                }
        lines = []
        for uc, count in uncertainty_groups.most_common():
            ex = uncertainty_examples.get(uc, {})
            lines.append(
                f"- **{uc}** ({count} 条提及) `[{ex.get('signal_type', '')}]`\n"
                f"  例: > \"{ex.get('excerpt', '')}\" — `{ex.get('review_id', '')}`"
            )
        uncertainties_text = "\n".join(lines) if lines else "无买前不确定性数据"
    else:
        uncertainties_text = "无买前不确定性数据（Phase 1.5 未运行或未提取到信号）"
    search_term_references = context.get("search_term_references", [])
    if search_term_references:
        search_terms_text = "\n".join(
            f"- {item.get('term', '')}"
            for item in search_term_references
            if item.get("term")
        ) or "未提供用户搜索词"
    else:
        search_terms_text = "未提供用户搜索词"
    analysis_intent = context.get("analysis_intent", "listing_optimization")
    intent_guidance = {
        "listing_optimization": (
            "老链接优化：产品事实和物理形态保持不变，只解决用户理解、场景表达、"
            "规格透明、使用边界和信任问题。不得把未来产品概念写进图片、A+ 或 Listing。"
        ),
        "product_development": (
            "新品组套开发：识别未满足任务、新品机会和组套架构。不得生成或改写老链接的"
            "图片、A+、Listing 文案；所有工程参数和组套数量均为待验证假设。"
        ),
        "both": (
            "双分支：共享 VOC 诊断，但老链接优化和新品组套开发必须分别输出、分别引用证据，"
            "不得让待验证新品功能进入现有产品的页面文案。"
        ),
    }.get(analysis_intent, "按老链接优化处理，产品事实保持不变。")
    variables: Dict[str, str] = {
        "TOTAL": str(stats.get("total", 0)),
        "TAGGED": str(stats.get("tagged", 0)),
        "ASIN": asin,
        "PRODUCT_NAME": product_name or asin,
        "PERSONAS_COUNT": str(len(personas)),
        "PERSONAS_DETAILS": personas_details_text,
        "CORE_STATS": core_stats_text,
        "SCENE_ANALYSIS": scene_analysis_text,
        "SUPPLEMENTAL_EVIDENCE": supplemental_evidence_text,
        "COMPETITOR_REFERENCE": competitor_reference_text,
        "DIMENSIONAL_SUMMARY": dimensional_summary_text,
        "DIMENSIONAL_APPENDIX": dimensional_appendix_text,
        "SAMPLES_COUNT": str(len(samples)),
        "GOLDEN_SAMPLES": golden_samples,
        "TIME_DISTRIBUTION": time_distribution,
        "PRE_PURCHASE_UNCERTAINTIES": uncertainties_text,
        "SEARCH_TERM_REFERENCES": search_terms_text,
        "ANALYSIS_INTENT": analysis_intent,
        "INTENT_GUIDANCE": intent_guidance,
        "CHAPTER_PROMPTS": chapter_prompts_text,
    }
    prompt = _render_template(template, variables)
    active_chapters = [str(n) for n in resolved_chapters]
    logger.info(
        "构建洞察 V2 prompt 完成: 章节 [%s], %d 字符",
        ", ".join(active_chapters), len(prompt),
    )
    return prompt

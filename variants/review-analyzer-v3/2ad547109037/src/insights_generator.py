"""
洞察报告生成模块 V1.0 - CLI 原生版

统一使用 subprocess 调用宿主 CLI 引擎生成洞察报告。
支持 claude / opencode 双引擎，由 config 自动适配。
"""

import json
import logging
import re
import subprocess
from typing import List, Dict, Optional
from collections import Counter
from datetime import datetime

# 模块级缓存：最近一次 strategic_json 数据（供 HTML 看板使用）
_last_strategic_data: Dict = {}

from src.config import config
from src.prompts.templates import get_insights_prompt_md, get_insights_prompt_txt

# 配置日志
logger = logging.getLogger(__name__)


# ==================== 核心函数 ====================

def calculate_stats_summary(tagged_reviews: List[Dict]) -> Dict:
    """计算统计摘要

    统计已打标评论的情感分布、高频标签等信息。

    Args:
        tagged_reviews: 已打标的评论列表，每条包含:
            - sentiment: 情感倾向 (强烈推荐/推荐/中立/不推荐/强烈不推荐)
            - tags: 22维度标签字典
            - rating: 评分 (1-5)

    Returns:
        统计摘要字典:
        {
            "total": 总评论数,
            "tagged": 已打标数,
            "sentiment": {"强烈推荐": 10, "推荐": 50, ...},
            "top_tags": {"人群_性别:男性": 45, ...}
        }
    """
    from src.scene_analyzer import analyze_scenes

    if not tagged_reviews:
        return {
            "total": 0,
            "tagged": 0,
            "sentiment": {},
            "top_tags": {},
            "scene_analysis": analyze_scenes([]),
        }

    total = len(tagged_reviews)
    tagged_count = sum(1 for r in tagged_reviews if r.get("tags"))

    # 1. 统计情感分布
    sentiment_counter = Counter()
    for review in tagged_reviews:
        sentiment = review.get("sentiment", "中立")
        if sentiment:
            sentiment_counter[sentiment] += 1

    sentiment_dist = dict(sentiment_counter)

    # 2. 统计高频标签和全维度分布
    tag_counter = Counter()
    dimensional_stats = {}

    for review in tagged_reviews:
        tags = review.get("tags", {})
        for tag_key, tag_value in tags.items():
            if tag_value:
                combined_key = f"{tag_key}:{tag_value}"
                tag_counter[combined_key] += 1

                if tag_key not in dimensional_stats:
                    dimensional_stats[tag_key] = Counter()
                dimensional_stats[tag_key][tag_value] += 1

    top_tags = dict(tag_counter.most_common(30))

    for dim in dimensional_stats:
        dimensional_stats[dim] = dict(dimensional_stats[dim].most_common(50))

    # 3. 计算平均评分
    ratings = [r.get("rating", 0) for r in tagged_reviews if r.get("rating")]
    avg_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0

    # 4. V2: 计算评分两极分化标记
    star_dist = Counter(r.get("rating", 0) for r in tagged_reviews if r.get("rating"))
    positive_pct = (star_dist.get(5, 0) + star_dist.get(4, 0)) / total * 100 if total > 0 else 0
    negative_pct = (star_dist.get(1, 0) + star_dist.get(2, 0)) / total * 100 if total > 0 else 0
    has_polarized_ratings = positive_pct > 15 and negative_pct > 15
    star_distribution = {f"★{s}": star_dist.get(s, 0) for s in range(1, 6)}

    scene_analysis = analyze_scenes(tagged_reviews)

    return {
        "total": total,
        "tagged": tagged_count,
        "sentiment": sentiment_dist,
        "top_tags": top_tags,
        "dimensional_stats": dimensional_stats,
        "avg_rating": avg_rating,
        "has_polarized_ratings": has_polarized_ratings,
        "star_distribution": star_distribution,
        "positive_pct": round(positive_pct, 1),
        "negative_pct": round(negative_pct, 1),
        "scene_analysis": scene_analysis,
    }


def generate_insights(
    stats: Dict,
    personas: List[Dict],
    golden_samples: List[Dict],
    asin: str,
    product_name: str = None,
    uncertainties: List[Dict] = None,
    search_term_references: List[Dict] = None,
    analysis_intent: str = "listing_optimization",
    supplemental_evidence: Dict = None,
) -> str:
    """生成洞察报告（分发器）

    根据 config 构建提示词，统一使用 CLI 引擎生成

    Args:
        stats: 统计摘要，来自 calculate_stats_summary()
        personas: 用户画像列表，来自 analyze_user_personas()
        golden_samples: 黄金样本列表，来自 analyze_user_personas()
        asin: 产品ASIN
        product_name: 产品名称（可选）
        uncertainties: Phase 1.5 买前不确定性列表（可选）
        search_term_references: 原始用户搜索词，仅作为语义参考（可选）
        analysis_intent: listing_optimization | product_development | both
        supplemental_evidence: 购物篮/人口统计/搜索查询/目录报告的隔离补充证据

    Returns:
        Markdown 格式的洞察报告字符串。
        失败时返回空字符串。
    """
    # V2.0 优先使用新的 Prompt 管理器（数据预处理 + 14 章结构）
    try:
        from src.prompts.manager import build_insights_prompt as _build_v2_prompt

        context = {
            "analysis_intent": analysis_intent,
            "intent_listing": analysis_intent in {"listing_optimization", "both"},
            "intent_development": analysis_intent in {"product_development", "both"},
        }

        has_date = any(
            r.get("date") and r.get("date") not in ("", "nan", "None")
            for r in golden_samples
        )
        if has_date:
            context["has_review_date"] = True
            context["time_distribution_text"] = "用户评论包含日期信息，可进行时间趋势分析"

        if stats.get("has_polarized_ratings"):
            context["has_polarized_ratings"] = True

        if uncertainties:
            context["pre_purchase_uncertainties"] = uncertainties

        if search_term_references:
            context["search_term_references"] = search_term_references

        if supplemental_evidence:
            context["supplemental_evidence"] = supplemental_evidence

        from src.prompts.manager import get_active_chapters

        active_chapters = get_active_chapters(context)
        chapter_groups = [
            [num for num in active_chapters if num <= 8],
            [num for num in active_chapters if 10 <= num <= 18],
            [num for num in active_chapters if num >= 19],
        ]
        chapter_groups = [group for group in chapter_groups if group]
        prompts = [
            _build_v2_prompt(
                stats=stats,
                personas=personas,
                samples=golden_samples,
                asin=asin,
                product_name=product_name,
                chapters=group,
                context=context,
            )
            for group in chapter_groups
        ]
        prompt = prompts[0] if len(prompts) == 1 else None
        logger.info(
            "使用 V2.1 Prompt 管理器（分段生成: %d 组）", len(prompts)
        )
    except Exception as exc:
        logger.warning("V2 Prompt 加载失败，降级到 V1: %s", exc)
        if config.INSIGHTS_FORMAT == "md":
            prompt = get_insights_prompt_md(
                stats=stats,
                personas=personas,
                samples=golden_samples,
                asin=asin,
                product_name=product_name
            )
        else:
            prompt = get_insights_prompt_txt(
                stats=stats,
                personas=personas,
                samples=golden_samples,
                asin=asin,
                product_name=product_name
            )
        prompt += (
            f"\n\n## Analysis Intent\n{analysis_intent}\n"
            "Treat this intent as an output contract. listing_optimization keeps the current "
            "product truth fixed; product_development creates future concepts without current "
            "Listing copy; both keeps the two branches separate.\n"
        )
        if search_term_references:
            terms_json = json.dumps(search_term_references, ensure_ascii=False, indent=2)
            prompt += (
                "\n\n## 用户搜索词语义参考（可选）\n"
                "以下仅用于识别买家用语、意图、场景、约束、任务、结果和关键词相关性。"
                "不得据此推断需求量、优先级、排名、点击、转化或商业效果。\n"
                f"```json\n{terms_json}\n```"
            )

    if 'prompts' in locals() and len(prompts) > 1:
        report_parts = []
        strategic_block = ""
        for index, chunk_prompt in enumerate(prompts, start=1):
            logger.info(
                "生成洞察分段 %d/%d，prompt=%d 字符",
                index, len(prompts), len(chunk_prompt),
            )
            chunk = _generate_via_cli(chunk_prompt, asin, timeout=1800)
            if not chunk:
                logger.error("洞察分段 %d/%d 生成失败", index, len(prompts))
                return ""
            matches = re.findall(
                r'<strategic_json>\s*\{.*?\}\s*</strategic_json>',
                chunk,
                re.DOTALL,
            )
            if matches and not strategic_block:
                strategic_block = matches[0]
            chunk = re.sub(
                r'<strategic_json>.*?</strategic_json>', '', chunk, flags=re.DOTALL
            ).strip()
            report_parts.append(chunk)
        report_text = "\n\n---\n\n".join(report_parts)
        if strategic_block:
            report_text += f"\n\n{strategic_block}"
    else:
        report_text = _generate_via_cli(prompt, asin, timeout=1800)

    # If CLI returned a short summary, try to find a previously-generated
    # full report for THIS product (matching ASIN) in the output directory.
    # Previously this loaded VOC报告*.md from project root which was always
    # the wrong product (热缩端子). Now we only match by ASIN.
    if report_text and len(report_text) < 3000:
        from pathlib import Path as _Path
        import glob as _glob

        # Search output dirs for a report matching this ASIN
        matched_report = None
        output_base = _Path(config.OUTPUT_DIR)
        if output_base.exists():
            # Look in all subdirectories for 分析洞察报告_{asin}.md
            for d in sorted(output_base.iterdir(), reverse=True):
                if d.is_dir():
                    candidate = d / f"分析洞察报告_{asin}.md"
                    if candidate.exists():
                        matched_report = candidate
                        break

        if matched_report:
            full_content = matched_report.read_text(encoding="utf-8")
            if len(full_content) > len(report_text) * 3:
                logger.info(
                    "CLI 返回摘要(%d字), 从输出目录加载本品已有报告: %s (%d字)",
                    len(report_text), matched_report.name, len(full_content),
                )
                report_text = full_content
            else:
                logger.warning(
                    "CLI 返回摘要(%d字), 本品已有报告太短(%d字), 不加载",
                    len(report_text), len(full_content),
                )
        else:
            logger.warning(
                "CLI 返回摘要(%d字), 且未找到本品(ASIN=%s)的已有报告. "
                "建议通过 Deep Mode (Claude Code) 直接生成洞察报告. "
                "已打标 %d 条评论可供分析.",
                len(report_text), asin, stats.get("tagged", 0),
            )

    if report_text:
        report_text = _ensure_mermaid_charts(report_text, stats, personas)

    global _last_strategic_data
    _last_strategic_data = {}
    if report_text and "<strategic_json>" in report_text:
        import re as _re
        _match = _re.search(
            r'<strategic_json>\s*(\{.*?\})\s*</strategic_json>',
            report_text, _re.DOTALL,
        )
        if _match:
            try:
                _last_strategic_data = json.loads(_match.group(1))
            except json.JSONDecodeError:
                pass
        report_text = _re.sub(r'<strategic_json>.*?</strategic_json>', '', report_text, flags=_re.DOTALL).strip()

    return report_text


def _generate_via_cli(prompt: str, asin: str, timeout: int = 0) -> str:
    """使用 CLI 引擎生成洞察报告（支持 claude / opencode）

    Args:
        prompt: 完整的 prompt 文本
        asin: 产品 ASIN
        timeout: 超时秒数，0 表示使用 config.CLI_TIMEOUT (600s)
    """
    cmd = config.build_cli_cmd(prompt)
    effective_timeout = timeout or config.CLI_TIMEOUT

    try:
        result = subprocess.run(
            cmd,
            input=prompt,
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=effective_timeout,
            check=True
        )
    except subprocess.TimeoutExpired:
        logger.error("洞察生成超时: %d 秒", effective_timeout)
        return ""
    except subprocess.CalledProcessError as exc:
        error_text = (exc.stderr or exc.stdout or str(exc)).strip()
        logger.error("CLI 洞察生成失败: %s", error_text[:1000])
        return ""

    if result.returncode != 0:
        error_msg = result.stderr or result.stdout or "未知错误"
        logger.error(f"CLI 返回非零状态码: {error_msg}")
        return ""

    report_text = result.stdout.strip()
    if not report_text:
        logger.error("CLI 返回空内容")
        return ""

    logger.info(f"成功生成洞察报告({config.CLI_ENGINE.upper()}): ASIN={asin}, 字数={len(report_text)}")
    return report_text


def generate_insights_with_metadata(
    tagged_reviews: List[Dict],
    personas: List[Dict],
    golden_samples: List[Dict],
    asin: str,
    product_name: str = None,
    search_term_references: List[Dict] = None,
    analysis_intent: str = "listing_optimization",
    supplemental_evidence: Dict = None,
) -> Dict:
    """生成洞察报告及元数据"""
    stats = calculate_stats_summary(tagged_reviews)
    report = generate_insights(
        stats=stats,
        personas=personas,
        golden_samples=golden_samples,
        asin=asin,
        product_name=product_name,
        search_term_references=search_term_references,
        analysis_intent=analysis_intent,
        supplemental_evidence=supplemental_evidence,
    )
    return {
        "report": report,
        "stats": stats,
        "generated_at": datetime.now().isoformat()
    }


# ==================== 辅助函数 ====================

def format_sentiment_distribution(sentiment_dist: Dict[str, int], total: int) -> str:
    lines = []
    for sentiment, count in sentiment_dist.items():
        percentage = (count / total * 100) if total > 0 else 0
        lines.append(f"- **{sentiment}**: {count} 条 ({percentage:.1f}%)")
    return "\n".join(lines)


def format_top_tags(top_tags: Dict[str, int], limit: int = 15) -> str:
    lines = []
    for i, (tag, count) in enumerate(list(top_tags.items())[:limit]):
        lines.append(f"{i+1}. **{tag}**: {count} 次")
    return "\n".join(lines)


def validate_stats(stats: Dict) -> bool:
    required_keys = {"total", "tagged", "sentiment", "top_tags"}
    return required_keys.issubset(stats.keys())


def get_sentiment_percentage(stats: Dict, sentiment: str) -> float:
    total = stats.get("total", 0)
    if total == 0:
        return 0.0
    sentiment_count = stats.get("sentiment", {}).get(sentiment, 0)
    return (sentiment_count / total) * 100


def get_top_persona(personas: List[Dict]) -> Dict:
    if not personas:
        return None
    return max(personas, key=lambda p: p.get("count", 0))


def summarize_stats(stats: Dict) -> str:
    total = stats.get("total", 0)
    tagged = stats.get("tagged", 0)
    parts = [f"共 {total} 条评论"]
    if total > 0:
        sentiment_dist = stats.get("sentiment", {})
        if sentiment_dist:
            top_sentiment = max(sentiment_dist, key=sentiment_dist.get)
            top_pct = get_sentiment_percentage(stats, top_sentiment)
            parts.append(f"{top_sentiment} {top_pct:.0f}%")
    return "，".join(parts) + "。"


def get_last_strategic_data() -> Dict:
    return _last_strategic_data


# ==================== Mermaid 兜底机制 ====================

def _ensure_mermaid_charts(report_text: str, stats: Dict, personas: List[Dict]) -> str:
    if not report_text:
        return report_text

    required_charts = [
        {
            "key": "pain_points_matrix",
            "heading_patterns": [
                r"#{2,3}\s*.*(?:主要痛点|痛点与负面|痛点.*归因|Pain\s*Point)",
            ],
            "mermaid_keywords": ["graph TD", "graph LR"],
            "generator": _generate_pain_points_matrix,
        },
        {
            "key": "competitor_mindmap",
            "heading_patterns": [
                r"#{2,3}\s*.*(?:潜在机会|差异化|竞品|Opportunit|Differentiat)",
            ],
            "mermaid_keywords": ["mindmap"],
            "generator": _generate_competitor_mindmap,
        },
        {
            "key": "topic_mindmap",
            "heading_patterns": [
                r"#{2,3}\s*.*(?:关键词|话题聚类|Topic\s*Cluster|Keyword)",
            ],
            "mermaid_keywords": ["mindmap"],
            "generator": _generate_topic_mindmap,
        },
        {
            "key": "action_matrix",
            "heading_patterns": [
                r"#{2,3}\s*.*(?:行动决策|行动.*仪表盘|Action\s*Dashboard|Decision)",
            ],
            "mermaid_keywords": ["graph TD", "graph LR"],
            "generator": _generate_action_matrix,
        },
    ]

    injected_count = 0
    for chart_config in required_charts:
        heading_match = _find_heading_match(report_text, chart_config["heading_patterns"])
        if not heading_match:
            continue

        heading_end = heading_match.end()
        next_heading_pos = _find_next_heading_pos(
            report_text, heading_match.start(), heading_match.group(0)
        )

        section_text = report_text[heading_end:next_heading_pos]

        has_mermaid = bool(re.search(r"```mermaid", section_text))
        if has_mermaid:
            has_expected_content = any(
                kw in section_text for kw in chart_config["mermaid_keywords"]
            )
            if has_expected_content:
                continue

        mermaid_block = chart_config["generator"](stats, personas)
        if mermaid_block:
            report_text = _inject_mermaid_after_heading(
                report_text, heading_match, mermaid_block
            )
            injected_count += 1
            logger.info("Mermaid 兜底注入: %s", chart_config["key"])

    if injected_count > 0:
        logger.info("Mermaid 兜底完成: 共注入 %d 个图表", injected_count)

    return report_text


def _find_heading_match(text: str, patterns: List[str]) -> Optional[re.Match]:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match
    return None


def _find_next_heading_pos(text: str, current_heading_start: int, current_heading: str) -> int:
    search_start = current_heading_start + len(current_heading)
    next_match = re.search(r"\n#{2,3}\s+", text[search_start:])
    if next_match:
        return search_start + next_match.start()
    return len(text)


def _inject_mermaid_after_heading(
    report_text: str, heading_match: re.Match, mermaid_block: str
) -> str:
    insert_pos = heading_match.end()
    injection = f"\n\n{mermaid_block}\n\n"
    return report_text[:insert_pos] + injection + report_text[insert_pos:]


def _generate_competitor_mindmap(stats: Dict, personas: List[Dict]) -> str:
    dimensional_stats = stats.get("dimensional_stats", {})
    noise_values = {"不明", "未提及", "无", "未知", "不明确", "其他"}

    competitor_dims = {
        k: v for k, v in dimensional_stats.items()
        if any(kw in k for kw in ["竞品", "品牌", "对比"])
    }

    competitors = []
    for dim_key, dim_data in competitor_dims.items():
        valid_items = {
            val: count for val, count in dim_data.items()
            if val not in noise_values and count > 0
        }
        sorted_items = sorted(valid_items.items(), key=lambda x: x[1], reverse=True)[:5]
        for val, count in sorted_items:
            if not any(c["name"] == val for c in competitors):
                competitors.append({"name": val, "count": count})

    competitors.sort(key=lambda x: x["count"], reverse=True)
    competitors = competitors[:5]

    lines = ["mindmap", "  root((竞品定位地图))"]

    if competitors:
        for comp in competitors:
            safe_name = _sanitize_mermaid_text(comp["name"])
            count_info = f"提及{comp['count']}次"
            lines.append(f"    [{safe_name}]")
            lines.append(f"      ({count_info})")
    else:
        lines.append("    [无竞品数据]")
        lines.append("      (数据不足)")

    mermaid_code = "\n".join(lines)
    return f"```mermaid\n{mermaid_code}\n```"


def _generate_topic_mindmap(stats: Dict, personas: List[Dict]) -> str:
    top_tags = stats.get("top_tags", {})
    dimensional_stats = stats.get("dimensional_stats", {})
    noise_values = {"不明", "未提及", "无", "未知", "不明确", "其他"}

    dimension_topics = {}
    for tag_key, count in top_tags.items():
        if ":" not in tag_key:
            continue
        dim_name, dim_value = tag_key.split(":", 1)
        if dim_value in noise_values:
            continue
        if dim_name not in dimension_topics:
            dimension_topics[dim_name] = []
        dimension_topics[dim_name].append({"value": dim_value, "count": count})

    for dim_name in dimension_topics:
        dimension_topics[dim_name].sort(key=lambda x: x["count"], reverse=True)
        dimension_topics[dim_name] = dimension_topics[dim_name][:3]

    sorted_dims = sorted(
        dimension_topics.items(),
        key=lambda x: sum(item["count"] for item in x[1]),
        reverse=True,
    )[:5]

    lines = ["mindmap", "  root((话题聚类))"]

    if sorted_dims:
        for dim_name, items in sorted_dims:
            display_dim = dim_name.split("_")[-1] if "_" in dim_name else dim_name
            safe_dim = _sanitize_mermaid_text(display_dim)
            lines.append(f"    [{safe_dim}]")
            for item in items:
                safe_val = _sanitize_mermaid_text(item["value"])
                lines.append(f"      ({safe_val} {item['count']}次)")
    else:
        lines.append("    [无话题数据]")
        lines.append("      (数据不足)")

    mermaid_code = "\n".join(lines)
    return f"```mermaid\n{mermaid_code}\n```"


def _generate_action_matrix(stats: Dict, personas: List[Dict]) -> str:
    dimensional_stats = stats.get("dimensional_stats", {})
    sentiment_data = stats.get("sentiment", {})
    top_tags = stats.get("top_tags", {})
    noise_values = {"不明", "未提及", "无", "未知", "不明确", "其他"}

    pain_points = []
    for tag_key, count in top_tags.items():
        if ":" not in tag_key:
            continue
        dim_name, dim_value = tag_key.split(":", 1)
        if dim_value in noise_values:
            continue
        if any(kw in dim_name for kw in ["痛点", "不满", "问题", "缺点", "负面"]):
            pain_points.append({"value": dim_value, "count": count})

    pain_points.sort(key=lambda x: x["count"], reverse=True)

    selling_points = []
    for tag_key, count in top_tags.items():
        if ":" not in tag_key:
            continue
        dim_name, dim_value = tag_key.split(":", 1)
        if dim_value in noise_values:
            continue
        if any(kw in dim_name for kw in ["卖点", "优势", "好评", "亮点", "正面"]):
            selling_points.append({"value": dim_value, "count": count})

    selling_points.sort(key=lambda x: x["count"], reverse=True)

    total = stats.get("total", 1)
    negative_count = sum(
        sentiment_data.get(s, 0)
        for s in ["不推荐", "强烈不推荐"]
    )
    negative_ratio = negative_count / total if total > 0 else 0

    quick_wins = []
    strategic = []
    low_priority = []

    for pp in pain_points[:2]:
        safe_name = _sanitize_mermaid_text(pp["value"])
        quick_wins.append(f"{safe_name} - 影响{pp['count']}位用户")

    if negative_ratio > 0.2 and not quick_wins:
        pct = f"{negative_ratio * 100:.0f}%"
        quick_wins.append(f"改善负面评价 - {pct}差评率")

    for pp in pain_points[2:4]:
        safe_name = _sanitize_mermaid_text(pp["value"])
        strategic.append(f"改进{safe_name} - 战略优化")

    for sp in selling_points[:2]:
        safe_name = _sanitize_mermaid_text(sp["value"])
        strategic.append(f"巩固{safe_name} - {sp['count']}次正面提及")

    if not low_priority:
        low_priority.append("监控长尾反馈趋势")

    if not quick_wins and not strategic:
        quick_wins.append("分析热门评论反馈进行改进")
        strategic.append("制定差异化竞争策略")

    lines = ["graph TD", "    A[行动仪表盘] --> B[快速见效]", "    A --> C[战略投入]", "    A --> D[低优先级]"]

    for i, qw in enumerate(quick_wins[:2], 1):
        lines.append(f"    B --> B{i}[{qw}]")

    for i, si in enumerate(strategic[:2], 1):
        lines.append(f"    C --> C{i}[{si}]")

    for i, lp in enumerate(low_priority[:1], 1):
        lines.append(f"    D --> D{i}[{lp}]")

    mermaid_code = "\n".join(lines)
    return f"```mermaid\n{mermaid_code}\n```"


def _generate_pain_points_matrix(stats: Dict, personas: List[Dict]) -> str:
    dimensional_stats = stats.get("dimensional_stats", {})
    sentiment_data = stats.get("sentiment", {})
    top_tags = stats.get("top_tags", {})
    noise_values = {"不明", "未提及", "无", "未知", "不明确", "其他"}

    pain_items = []
    for tag_key, count in top_tags.items():
        if ":" not in tag_key:
            continue
        dim_name, dim_value = tag_key.split(":", 1)
        if dim_value in noise_values:
            continue
        if any(kw in dim_name for kw in ["痛点", "不满", "问题", "缺点", "负面", "抱怨"]):
            pain_items.append({"value": dim_value, "count": count, "dim": dim_name})

    pain_items.sort(key=lambda x: x["count"], reverse=True)

    total = stats.get("total", 1)
    severe_count = sum(
        sentiment_data.get(s, 0) for s in ["不推荐", "强烈不推荐"]
    )

    critical = []
    severe = []
    moderate = []

    for item in pain_items:
        pct = item["count"] / total * 100 if total > 0 else 0
        entry = {
            "value": _sanitize_mermaid_text(item["value"]),
            "pct": f"{pct:.0f}%",
        }
        if pct >= 10:
            critical.append(entry)
        elif pct >= 5:
            severe.append(entry)
        else:
            moderate.append(entry)

    if not pain_items and severe_count > 0:
        negative_pct = severe_count / total * 100
        critical.append({
            "value": "高差评率",
            "pct": f"{negative_pct:.0f}%",
        })

    lines = [
        "graph TD",
        "    A[痛点分析] --> B[致命级]",
        "    A --> C[严重级]",
        "    A --> D[一般级]",
    ]

    for i, item in enumerate(critical[:2], 1):
        lines.append(f"    B --> B{i}[{item['value']} - {item['pct']}用户受影响]")

    for i, item in enumerate(severe[:2], 1):
        lines.append(f"    C --> C{i}[{item['value']} - {item['pct']}用户受影响]")

    for i, item in enumerate(moderate[:1], 1):
        lines.append(f"    D --> D{i}[{item['value']}]")

    if not critical:
        lines.append("    B --> B1[暂无致命级问题]")
    if not severe:
        lines.append("    C --> C1[暂无严重级问题]")
    if not moderate:
        lines.append("    D --> D1[持续监控用户反馈]")

    mermaid_code = "\n".join(lines)
    return f"```mermaid\n{mermaid_code}\n```"


def _sanitize_mermaid_text(text: str) -> str:
    if not text:
        return "N/A"
    cleaned = text.strip()
    for char in ['[', ']', '(', ')', '{', '}', '"', "'", '#', '&', '|', '%']:
        cleaned = cleaned.replace(char, '')
    while '  ' in cleaned:
        cleaned = cleaned.replace('  ', ' ')
    cleaned = cleaned.strip()
    if not cleaned:
        return "N/A"
    if len(cleaned) > 40:
        cleaned = cleaned[:37] + "..."
    return cleaned

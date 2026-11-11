#!/usr/bin/env python3
"""
Amazon 商品评论 AI 深度分析工具 V3.0 — VOC → Image Strategy + A+ Planning
=========================================================================
Extended from v2 with two new output modules:
  Phase 5: Image Strategy Brief (7-image, 10-field executable specs)
  Phase 6: A+ Content Module Plan (4-strategy framework, 3-5 modules)

v2 能力全量保留：交互式向导、分层抽样、Phase 1.5 买前不确定性、CSV 导出、
Phase 4 SSOT JSON、HTML 看板生成。

Usage:
  python main.py data/reviews.csv
  python main.py data/reviews.csv --max-reviews 200 --concurrent 4
  python main.py data/reviews.csv --search-terms data/search_terms.xlsx
  python main.py data/reviews.csv --competitor-images competitor_data.json
  python main.py data/reviews.csv --skip-tagging --tagged-csv output/tagged.csv
"""

import argparse
import json
import os
import re
import subprocess
import sys
import textwrap
from datetime import datetime
from pathlib import Path

# Fix Windows UTF-8 encoding
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import pandas as pd
from dotenv import load_dotenv
load_dotenv()

from src.data_loader import load_reviews_from_file
from src.config import config


# ═══════════════════════════════════════════════════════════════
# Helper Functions (ported from v2)
# ═══════════════════════════════════════════════════════════════

def print_intro():
    """打印工具说明横幅"""
    print(textwrap.dedent("""\
    ═══════════════════════════════════════════════════════
      review-analyzer-v3
      VOC Deep Analysis → Image Strategy + A+ Planning
      25维度智能标签 · 21章深度洞察报告 · 可视化看板
    ═══════════════════════════════════════════════════════"""))


def config_wizard(total_available: int, preset_max=None, preset_creator=None):
    """交互式配置向导：分析数量 + 报告署名

    Args:
        total_available: 可用评论总数
        preset_max: 命令行预设的分析数量
        preset_creator: 命令行预设的署名

    Returns:
        tuple: (max_reviews, creator)
    """
    print(f"🚀 欢迎使用电商评论AI深度洞察器 v3")
    print(f"📦 [向导 1/2] 文件共有 {total_available} 条有效评论，您计划打标分析多少条？")
    if preset_max is not None:
        print(f"   [当前预设: {preset_max} 条]")
        max_rev_input = input(f"   请输入数量 (直接回车使用预设值 {preset_max} 条) >>> ").strip()
        max_rev = int(max_rev_input) if max_rev_input else preset_max
    else:
        print("   [默认值: 100 条，建议 100-300]")
        max_rev_input = input("   请输入数量 (直接回车使用默认值 100 条) >>> ").strip()
        max_rev = int(max_rev_input) if max_rev_input else 100
    max_rev = min(max_rev, total_available)

    print("\n✍️ [向导 2/2] 报告需要个性化署名吗？")
    if preset_creator is not None:
        print(f"   [当前预设: {preset_creator}]")
        creator_input = input(f"   请输入署名 (直接回车使用预设值 '{preset_creator}') >>> ").strip()
        creator = creator_input if creator_input else preset_creator
    else:
        print("   [留空默认为: AI Assistant]")
        creator_input = input("   请输入署名 (直接回车使用默认值) >>> ").strip()
        creator = creator_input if creator_input else None

    print("\n" + "=" * 60)
    print("✅ 配置确认：")
    print(f"   📊 分析数量: {max_rev} 条")
    print(f"   🤖 运行模式: CLI 本地模式")
    print(f"   ✍️  报告署名: {creator or 'AI Assistant'}")
    print("=" * 60 + "\n")

    return (max_rev, creator)


def _reconstruct_tagged_reviews(df: pd.DataFrame) -> list:
    """从扁平 CSV 重建 Phase 1 的嵌套 tagged_reviews 结构。

    打标 CSV 的列包含：
      - 原始数据列（_original_data 的扁平展开）
      - 标签列（如 情感_总体评价、功能_满意度 等）
      - 元数据列（评论价值打分、打标时间）

    Phase 1 正常输出格式为：
      {review_id, body, rating, date, sentiment, info_score,
       tags: {维度: 值, ...}, _original_data: {...}}
    """
    behavior_prefix = "行为证据_"
    # 已知的标签维度前缀
    TAG_PREFIXES = [
        "情感_", "场景_", "竞品_", "人群_", "对象_", "功能_",
        "质量_", "服务_", "体验_", "复购_", "任务_", "购买触发_",
    ]
    # 元数据列（不是标签、不是原始数据）
    META_COLS = {"评论价值打分", "打标时间", "sentiment", "info_score"}

    rows = df.to_dict("records")
    reconstructed = []
    for row in rows:
        # 分离标签列和原始数据列
        tags = {}
        behavior_evidence = {}
        original_data = {}
        for col, val in row.items():
            if pd.isna(val) or str(val).lower() == "nan":
                val = ""
            if col.startswith(behavior_prefix):
                behavior_evidence[col[len(behavior_prefix):]] = str(val).strip() if val else ""
                continue
            # 判断是否为标签列
            is_tag = any(col.startswith(prefix) for prefix in TAG_PREFIXES)
            if is_tag:
                tags[col] = str(val).strip() if val else ""
            elif col in META_COLS:
                continue  # handled separately
            else:
                original_data[col] = val

        # 提取核心字段
        body = str(original_data.get("body", "") or original_data.get("评论正文", "") or "")
        # 从原始列中模糊找 body
        if not body:
            for col, val in original_data.items():
                col_lower = col.lower()
                if any(kw in col_lower for kw in ["body", "review", "content", "text", "评论", "正文", "评价"]):
                    body = str(val) if val else ""
                    break

        # 从原始列中模糊找 rating
        rating = 0
        for col, val in original_data.items():
            col_lower = col.lower()
            if any(kw in col_lower for kw in ["rating", "star", "score", "星级", "评分", "星級"]):
                try:
                    rating = float(val) if val else 0
                    break
                except (ValueError, TypeError):
                    pass
        # 从标签中的情感字段兜底
        if not rating and tags.get("情感_总体评价", ""):
            sentiment_map = {"强烈推荐": 5, "推荐": 4, "中立": 3, "不推荐": 2, "强烈不推荐": 1}
            rating = sentiment_map.get(tags["情感_总体评价"], 0)

        # 情感从标签中提取，或从星级推断
        sentiment = tags.get("情感_总体评价", "")
        if not sentiment and rating:
            star_map = {5: "强烈推荐", 4: "推荐", 3: "中立", 2: "不推荐", 1: "强烈不推荐"}
            sentiment = star_map.get(int(rating), "中立")

        info_score = int(original_data.get("评论价值打分", 0) or row.get("评论价值打分", 0) or 0)

        # 从原始列中模糊找 review_id 和 date
        rid = ""
        rev_date = ""
        for col, val in original_data.items():
            col_lower = col.lower()
            if not rid and any(kw in col_lower for kw in ["review_id", "reviewid", "评论id", "亚马逊评论id", "amazon"]):
                rid = str(val).strip() if val else ""
            if not rev_date and any(kw in col_lower for kw in ["date", "日期", "时间"]):
                rev_date = str(val).strip() if val else ""

        review_item = {
            "review_id": rid or str(original_data.get("review_id", "") or row.get("review_id", "")),
            "body": body,
            "rating": rating,
            "date": rev_date or str(original_data.get("date", "") or ""),
            "title": str(original_data.get("title", "") or original_data.get("评论标题", "") or ""),
            "sentiment": sentiment,
            "info_score": info_score,
            "tags": tags,
            "behavior_evidence": behavior_evidence,
            "_original_data": original_data,
        }
        reconstructed.append(review_item)

    return reconstructed


def save_tagged_reviews_to_csv(tagged_reviews: list, asin: str) -> Path:
    """将打标后的评论数据保存为 CSV 文件"""
    flattened_reviews = []
    for review in tagged_reviews:
        original_data = review.get("_original_data", {})
        flat_row = dict(original_data)
        tags = review.get("tags", {})
        for tag_key, tag_value in tags.items():
            if tag_key != "情感_总体评价":
                flat_row[tag_key] = tag_value
        flat_row["情感_总体评价"] = tags.get("情感_总体评价", "")
        for key, value in review.get("behavior_evidence", {}).items():
            flat_row[f"行为证据_{key}"] = value
        flat_row["评论价值打分"] = review.get("info_score", 0)
        flat_row["打标时间"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        flattened_reviews.append(flat_row)

    df = pd.DataFrame(flattened_reviews)
    csv_path = config.get_csv_path(asin)
    df.to_csv(csv_path, index=False, encoding=config.CSV_ENCODING)
    return csv_path


def extract_asin_from_file(file_path: str, fallback_asin: str = "") -> str:
    """从文件名提取 ASIN

    Args:
        file_path: 文件路径
        fallback_asin: 当文件名中找不到 ASIN 时使用的备选值（如飞书模式的手动指定 ASIN）

    Returns:
        提取到的 ASIN（10 位大写字母数字），或 fallback_asin / 文件名前 10 位
    """
    filename = Path(file_path).stem
    asin_pattern = r'[A-Z0-9]{10}'
    matches = re.findall(asin_pattern, filename.upper())
    if matches:
        return matches[0]
    if fallback_asin:
        return fallback_asin.upper()
    return filename.upper()[:10]


def is_interactive_environment():
    """检测是否在交互式终端环境中运行"""
    return sys.stdin.isatty()


# ═══════════════════════════════════════════════════════════════
# Phase 1.5: Pre-purchase Uncertainty Extraction (from v2)
# ═══════════════════════════════════════════════════════════════

def _extract_uncertainties_inprocess(tagged_reviews):
    """Phase 1.5: 从已打标评论中提取买前不确定性信号。

    使用五类信号源的关键词匹配 + 轻量语义规则，
    不依赖外部 CLI 调用。输出供 Phase 3 insights prompt 消费。

    Returns:
        list[dict]: 不确定性信号列表
    """
    import re as _re

    SIGNALS = [
        ("explicit_assumption", [
            r"\bthought\b", r"\bassumed\b", r"\bexpected\b",
            r"\bshould have\b", r"\bwish I (had|would have)\b",
            r"\bdidn'?t realize\b", r"\bfigured\b", r"\bturns out\b",
        ]),
        ("post_purchase_discovery", [
            r"\bafter us(ing|ed)\b", r"\btried to\b",
            r"\bwhen I (tried|used|went|crimped|installed|connected)\b",
            r"\bonce (I|you|they)\b", r"\bended up\b",
            r"\bfound (that|out)\b",
        ]),
        ("high_star_caveat", [
            r"\bbut\b", r"\bhowever\b", r"\bonly (issue|problem|downside|thing)\b",
            r"\bdownside\b", r"\bdrawback\b", r"\bwish\b",
            r"\bexcept\b",
        ]),
        ("expert_comparison", [
            r"\bcompared to\b", r"\bvs\b", r"\bdifference\b",
            r"\breal\b", r"\bgenuine\b", r"\bthicker\b", r"\bthinner\b",
            r"\b(3M|AMP|Tyco|Klein|Gardner|Molex|Thomas|Sta.Kon)\b",
        ]),
        ("listing_claim_gap", [
            r"\b(says|claims|advertised|described|stated|shows?)\b",
            r"\blisting\b", r"\bproduct page\b", r"\bphoto\b",
            r"\btitle says?\b", r"\bdescription\b",
        ]),
    ]

    results = []
    seen_ids = set()

    for r in tagged_reviews:
        rid = r.get("review_id", "")
        if rid in seen_ids:
            continue
        body = str(r.get("body", ""))
        title = str(r.get("title", ""))
        text = f"{title} {body}"
        rating = r.get("rating", 0)
        star = f"★{rating}" if rating else "?"

        for signal_type, patterns in SIGNALS:
            if signal_type == "high_star_caveat" and rating < 4:
                continue
            if signal_type in ("post_purchase_discovery", "listing_claim_gap") and rating > 3:
                continue

            matched = False
            for pat in patterns:
                if _re.search(pat, text, _re.IGNORECASE):
                    matched = True
                    break

            if matched:
                seen_ids.add(rid)
                excerpt = body[:200] if len(body) > 200 else body
                results.append({
                    "review_id": rid,
                    "star": star,
                    "rating": rating,
                    "excerpt": excerpt,
                    "title": title[:100],
                    "signal_type": signal_type,
                    "uncertainty": "",
                    "match_quality": "keyword",
                })
                break

    # Second pass: semantic pre-filter
    SEMANTIC_HINTS = [
        r"\b(thinner|thicker|smaller|larger|looser|tighter)\b",
        r"\b(should|shouldn't|supposed to|meant to)\b",
        r"\b(not what I|not as|different from|unlike)\b",
        r"\b(disappointed|waste|regret|return(ed|ing))\b",
    ]
    for r in tagged_reviews:
        rid = r.get("review_id", "")
        if rid in seen_ids:
            continue
        body = str(r.get("body", ""))
        text = f"{str(r.get('title', ''))} {body}"
        rating = r.get("rating", 0)

        if rating > 2 and len(body) < 150:
            continue

        matched_any = False
        for pat in SEMANTIC_HINTS:
            if _re.search(pat, text, _re.IGNORECASE):
                matched_any = True
                break

        if matched_any:
            seen_ids.add(rid)
            star = f"★{rating}" if rating else "?"
            excerpt = body[:200] if len(body) > 200 else body
            results.append({
                "review_id": rid,
                "star": star,
                "rating": rating,
                "excerpt": excerpt,
                "title": str(r.get("title", ""))[:100],
                "signal_type": "semantic_candidate",
                "uncertainty": "",
                "match_quality": "semantic_prefilter",
            })

    return results


# ═══════════════════════════════════════════════════════════════
# Phase 4: JSON SSOT Export (enhanced from v2 with v3 fields)
# ═══════════════════════════════════════════════════════════════

def _export_findings_json(
    csv_path, stats, asin="", strategic=None, search_term_references=None,
    scene_analysis=None, analysis_intent="listing_optimization",
    supplemental_evidence=None,
):
    """Phase 4: 导出 analysis_findings.json（下游 SSOT）

    从打标 CSV 和统计数据生成机器可读 JSON，供下游 Skill 消费。
    v3: 追加 image_strategy / aplus_plan / visual_gap 字段。
    """
    output_path = Path(csv_path).parent / "analysis_findings.json"
    strategic = strategic or {}
    scene_analysis = scene_analysis or stats.get("scene_analysis", {}) or {}

    findings = {
        "meta": {
            "version": "v3",
            "asin": asin,
            "analysis_intent": analysis_intent,
            "data_pulled": datetime.now().strftime("%Y-%m-%d"),
            "generated_at": datetime.now().isoformat(),
            "status": "PASS" if stats.get("total", 0) >= 100 else "DEGRADED",
            "readiness": {
                "total_reviews": stats.get("total", 0),
                "tagged_reviews": stats.get("tagged", 0),
                "tag_success_rate": f"{stats.get('tagged', 0) / max(stats.get('total', 1), 1) * 100:.0f}%",
                "verdict": "PASS" if stats.get("total", 0) >= 100 else "DEGRADED",
            },
            "tag_source": f"AI打标 {datetime.now().strftime('%Y-%m-%d')}",
            "method": "防幻觉: 频次=全量打标CSV聚合; 原话=带review_id采样",
        },
        "coverage_ledger": {
            "total": stats.get("total", 0),
            "tagged": stats.get("tagged", 0),
            "failed": stats.get("total", 0) - stats.get("tagged", 0),
            "by_star": stats.get("star_distribution", {}),
            "sentiment_split": stats.get("sentiment", {}),
        },
        # v2 sections (populated by strategic_json from Phase 3 Claude output)
        "core_thesis": strategic.get("core_thesis", ""),
        "pain_themes": strategic.get("pain_themes", []),
        "selling_points": strategic.get("selling_points", []),
        "personas": strategic.get("personas", []),
        "scenes": strategic.get("scenes") or scene_analysis.get("scenes", []),
        "scene_analysis": scene_analysis,
        "jtbd": strategic.get("jtbd", []),
        "moat": strategic.get("moat", []),
        "vulnerability": strategic.get("vulnerability", []),
        "execution_matrix": strategic.get("execution_matrix", []),
        "search_term_references": search_term_references or [],
        "search_term_reference_policy": (
            "Raw buyer wording for semantic reference only; it does not establish "
            "demand volume, priority, ranking, traffic, conversion, or commercial impact."
        ),
        "supplemental_evidence": supplemental_evidence or {},
        # v3 sections (populated by Phases 6-8 via SKILL.md Claude workflow)
        "image_strategy": strategic.get("image_strategy", {}),
        "aplus_plan": strategic.get("aplus_plan", {}),
        "visual_gap": strategic.get("visual_gap", {}),
        "listing_copy": strategic.get("listing_copy", {}),
        "product_development": strategic.get("product_development", {}),
        "bundle_architecture": strategic.get("bundle_architecture", {}),
        "new_product_generation_contract": {},
        "new_product_outputs": {},
        # Raw stats for downstream consumers
        "statistics": {
            "total": stats.get("total", 0),
            "tagged": stats.get("tagged", 0),
            "sentiment": stats.get("sentiment", {}),
            "dimensional_stats": stats.get("dimensional_stats", {}),
            "avg_rating": stats.get("avg_rating", 0),
        },
        "downstream_handoff": {
            "to_listing": "见洞察报告 Ch22 + listing_copy.json",
            "to_image": "见 image_strategy_brief.json + 洞察报告 Ch19",
            "to_aplus": "见 aplus_content_plan.json + 洞察报告 Ch20",
            "to_product": "见洞察报告 Ch13 附B 产品定义表",
        },
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(findings, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


# ═══════════════════════════════════════════════════════════════
# Main Entry Point
# ═══════════════════════════════════════════════════════════════

def _run_brief_check(json_path):
    """Standalone: check an image_strategy_brief.json for internal completeness."""
    from src.image_strategy.generator import (
        parse_image_brief, run_brief_integrity_check, print_brief_integrity_report,
    )

    brief_path = Path(json_path)
    if not brief_path.exists():
        print(f"[ERROR] File not found: {brief_path}")
        sys.exit(1)

    raw = brief_path.read_text(encoding="utf-8")
    brief = parse_image_brief(raw)
    report = run_brief_integrity_check(brief)
    print_brief_integrity_report(report)


def _run_plan_check(json_path):
    """Standalone: check an aplus_content_plan.json for internal completeness."""
    from src.aplus_strategy.plan_integrity import (
        run_plan_integrity_check, print_plan_integrity_report,
    )

    plan_path = Path(json_path)
    if not plan_path.exists():
        print(f"[ERROR] File not found: {plan_path}")
        sys.exit(1)

    raw = plan_path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
        if m:
            data = json.loads(m.group(1))
        else:
            print("[ERROR] Could not parse A+ plan JSON")
            sys.exit(1)

    report = run_plan_integrity_check(data)
    print_plan_integrity_report(report)


def _run_listing_check(json_path):
    """Standalone: check a listing_copy.json for internal completeness and CDQ compliance."""
    from src.listing_generator.generator import (
        parse_listing_copy, run_copy_integrity_check, print_copy_integrity_report,
    )

    listing_path = Path(json_path)
    if not listing_path.exists():
        print(f"[ERROR] File not found: {listing_path}")
        sys.exit(1)

    raw = listing_path.read_text(encoding="utf-8")
    listing = parse_listing_copy(raw)
    report = run_copy_integrity_check(listing)
    print_copy_integrity_report(report)


def _parse_feishu_field_value(v) -> str:
    """Parse a Feishu field value into plain text.

    Feishu multi-select fields return either:
      - A JSON string like '[{"text": "热缩接线端子", "type": "text"}]'
      - An already-parsed list [{"text": "...", "type": "text"}]
      - A plain string
    """
    import json as _json

    if isinstance(v, list):
        if len(v) > 0 and isinstance(v[0], dict):
            return str(v[0].get("text", "")).strip()
        return str(v[0]).strip() if v else ""
    if isinstance(v, str):
        v = v.strip()
        if v.startswith("[{") and v.endswith("}]"):
            try:
                parsed = _json.loads(v)
                if isinstance(parsed, list) and len(parsed) > 0:
                    return str(parsed[0].get("text", "")).strip()
            except (_json.JSONDecodeError, TypeError):
                pass
        if v.startswith("[") and v.endswith("]"):
            v = v[1:-1]
        return v.strip().strip('"').strip("'")
    return str(v).strip() if v else ""


def _write_feishu_listing_input(listing_data: list, alexa_data: list,
                                output_dir: Path, our_asins: set = None):
    """从飞书数据生成 Phase 8 voc_enhanced 模式可用的 listing input 文件。

    Args:
        listing_data: Feishu listing 表数据（含 asin, review_title, _original_fields）
        alexa_data: Feishu Alexa 表数据（含 asin, _original_fields）
        output_dir: 输出目录
        our_asins: 只输出这些 ASIN 的 listing（None 表示全部）
    """
    import json as _json

    our_set = {a.upper() for a in (our_asins or set())}

    # Extract category context from first matching row
    listing_tag = ""
    subcategory = ""
    for row in listing_data:
        asin = row.get("asin", "").upper()
        if our_set and asin not in our_set:
            continue
        orig = _json.loads(row.get("_original_fields", "{}")) if isinstance(
            row.get("_original_fields"), str) else row.get("_original_fields", {})
        for k, v in orig.items():
            if "listing标签" in str(k) and not listing_tag:
                listing_tag = _parse_feishu_field_value(v)
            if "品类" in str(k) and not subcategory:
                subcategory = _parse_feishu_field_value(v)
        if listing_tag and subcategory:
            break

    output_lines = []
    if listing_tag:
        output_lines.append(f"# Product Category: {listing_tag} > {subcategory}")
        output_lines.append("")

    for row in listing_data:
        asin = row.get("asin", "")
        if our_set and asin.upper() not in our_set:
            continue  # Skip competitor ASINs for listing copy optimization
        title = str(row.get("review_title", ""))
        orig = _json.loads(row.get("_original_fields", "{}")) if isinstance(
            row.get("_original_fields"), str) else row.get("_original_fields", {})

        # Extract 5 bullets
        bullets = []
        for i in range(1, 6):
            for k in orig:
                if f"五点{i}" in str(k):
                    bullets.append(str(orig[k]))
                    break

        output_lines.append(f"=== {asin} ===")
        output_lines.append(f"Title: {title}")
        for i, b in enumerate(bullets):
            output_lines.append(f"Bullet{i+1}: {b}")

        # Append Alexa questions if available
        if alexa_data:
            for arow in alexa_data:
                if arow.get("asin") == asin:
                    alexa_orig = _json.loads(arow.get("_original_fields", "{}")) if isinstance(
                        arow.get("_original_fields"), str) else arow.get("_original_fields", {})
                    questions = []
                    for k, v in alexa_orig.items():
                        if "问题" in str(k) or "question" in str(k).lower():
                            questions.append(str(v))
                    if questions:
                        output_lines.append("")
                        output_lines.append("=== Alexa Customer Questions ===")
                        for qi, q in enumerate(questions, 1):
                            output_lines.append(f"Q{qi}: {q}")
                    break

        output_lines.append("")

    output_path = output_dir / "feishu_listing_input.txt"
    output_path.write_text("\n".join(output_lines), encoding="utf-8")
    print(f"  [OK] Listing input for voc_enhanced: {output_path.name}")


def _claude_generate_json(prompt: str, label: str, timeout: int = 900) -> dict:
    """Call Claude CLI with a prompt and parse JSON response.

    Handles markdown code-block wrapping and JSON parsing with retries.
    900s timeout is appropriate for structured JSON generation (shorter
    than Phase 3's 1800s full-report timeout).

    Returns:
        Parsed dict, or empty dict on failure.
    """
    cmd = config.build_cli_cmd(prompt)

    try:
        result = subprocess.run(
            cmd,
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=timeout,
        )
        if result.returncode != 0:
            error_msg = (result.stderr or result.stdout or "unknown error")[:300]
            print(f"  [WARN] Claude CLI returned non-zero for {label}: {error_msg}")
            return {}

        raw = result.stdout.strip()
        if not raw:
            print(f"  [WARN] Claude CLI returned empty output for {label}")
            return {}

        # Try direct JSON parse
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code block
        m = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
        if m:
            try:
                return json.loads(m.group(1).strip())
            except json.JSONDecodeError:
                pass

        # Try finding the first { ... } block
        m = re.search(r'\{[\s\S]*\}', raw)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass

        print(f"  [WARN] Could not parse JSON for {label}: {raw[:200]}...")
        return {}

    except subprocess.TimeoutExpired:
        print(f"  [WARN] Claude CLI timed out ({timeout}s) for {label}")
        return {}
    except Exception as e:
        print(f"  [WARN] Claude CLI error for {label}: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(
        description="review-analyzer-v3: VOC → Listing Optimization or Product/Bundle Development")
    parser.add_argument("input", nargs="?", help="CSV/Excel file path with review data")
    parser.add_argument("--max-reviews", type=int, default=0,
                        help="Limit reviews (0 = all)")
    parser.add_argument("--batch-size", type=int, default=None,
                        help="Reviews per tagging batch (default: 30)")
    parser.add_argument("--concurrent", type=int, default=None,
                        help="Max concurrent agents (capped at 8)")
    parser.add_argument("--creator", type=str, default=None,
                        help="Report byline")
    parser.add_argument("--output-dir", type=str, default="",
                        help="Custom output directory")
    parser.add_argument("--competitor-images", type=str, default="",
                        help="JSON file with competitor image descriptions")
    parser.add_argument("--search-terms", type=str, default="",
                        help="Optional CSV/XLSX/TXT/JSON file of raw buyer search-term text. "
                             "Used for language and intent reference only; performance fields are ignored")
    parser.add_argument(
        "--analysis-intent",
        choices=["listing_optimization", "product_development", "both"],
        default="listing_optimization",
        help="Output route: optimize an existing listing, develop a new product/bundle, or both",
    )
    parser.add_argument(
        "--development-stage",
        choices=["concept", "prototype", "validated"],
        default="concept",
        help="Maturity of the selected future product; controls publication boundaries",
    )
    parser.add_argument(
        "--development-target",
        default="",
        help="Optional concept_id or sku_id for future-product image, A+, and Listing generation",
    )
    parser.add_argument(
        "--supplemental-dir",
        default="",
        help="Directory containing basket, demographics, search-query, and search-catalog CSV reports",
    )
    parser.add_argument("--basket-data", default="", help="Optional shopping-basket report CSV")
    parser.add_argument("--demographics-data", default="", help="Optional brand demographics report CSV")
    parser.add_argument("--search-query-data", default="", help="Optional search-query performance report CSV")
    parser.add_argument("--search-catalog-data", default="", help="Optional search-catalog performance report CSV")
    parser.add_argument(
        "--supplemental-mode",
        choices=["semantic_only", "contextual_validation"],
        default="semantic_only",
        help="semantic_only excludes performance metrics; contextual_validation keeps them isolated with boundaries",
    )
    parser.add_argument("--skip-tagging", action="store_true",
                        help="Skip Phase 1-2 (use if reviews already tagged)")
    parser.add_argument("--tagged-csv", type=str, default="",
                        help="Path to pre-tagged CSV (for --skip-tagging)")
    parser.add_argument("--template", default="deep-voc",
                        help="HTML dashboard template name (pass 'none' to skip)")
    parser.add_argument("--check-brief", type=str, default="",
                        help="Run integrity check on an image_strategy_brief.json")
    parser.add_argument("--check-plan", type=str, default="",
                        help="Run integrity check on an aplus_content_plan.json")
    parser.add_argument("--check-listing", type=str, default="",
                        help="Run integrity check on a listing_copy.json")
    parser.add_argument("--listing-mode", choices=["voc_driven", "voc_enhanced"], default="voc_driven",
                        help="Listing copy mode: voc_driven (generate from scratch) or "
                             "voc_enhanced (optimize existing listing with VOC data)")
    parser.add_argument("--listing-input", type=str, default="",
                        help="Path to existing listing content (JSON or text) for voc_enhanced mode")
    parser.add_argument("--our-asins", type=str, default="",
                        help="Comma-separated list of our ASINs. The rest in the dataset are treated "
                             "as competitors. Auto-detected from --our-brands if not specified.")
    parser.add_argument("--our-brands", type=str, default="HAISSTRONICA,Screwish,OURU",
                        help="Comma-separated list of our brand names. Used to auto-detect our ASINs "
                             "from Feishu listing data. Default: HAISSTRONICA,Screwish,OURU")
    parser.add_argument("--generate-all", action="store_true",
                        help="Generate all outputs allowed by --analysis-intent, including the optional product-development branch")
    parser.add_argument("--engine", choices=["claude", "opencode"], default=None,
                        help="CLI engine: claude or opencode (auto-detect if omitted)")

    # ── Data Source ──
    parser.add_argument("--source", choices=["csv", "feishu"], default=None,
                        help="Data source: csv (local file) or feishu (飞书多维表格). "
                             "Default: auto-detect from input or env DATA_SOURCE.")
    parser.add_argument("--feishu-base", type=str, default="",
                        help="飞书 Base ID (overrides env FEISHU_BASE_ID)")
    parser.add_argument("--feishu-table", type=str, default="",
                        help="飞书 Table ID (overrides env FEISHU_TABLE_ID)")
    parser.add_argument("--feishu-asin", type=str, default="",
                        help="飞书模式: 按 ASIN 筛选记录")
    args = parser.parse_args()

    print_intro()

    # ── Brief Integrity Check (standalone) ──
    if args.check_brief:
        _run_brief_check(args.check_brief)
        return

    # ── Plan Integrity Check (standalone) ──
    if args.check_plan:
        _run_plan_check(args.check_plan)
        return

    # ── Listing Copy Integrity Check (standalone) ──
    if args.check_listing:
        _run_listing_check(args.check_listing)
        return

    # ── Config ──
    if args.max_reviews > 0:
        config.MAX_REVIEWS = args.max_reviews
    if args.concurrent is not None:
        config.MAX_CONCURRENT_AGENTS = min(int(args.concurrent), 8)
    if args.batch_size is not None:
        config.BATCH_SIZE = args.batch_size
    if args.engine:
        config.CLI_ENGINE = args.engine

    creator = args.creator or os.getenv("HTML_CREATOR_NAME", "")
    if creator:
        config.HTML_CREATOR_NAME = creator

    engine_label = "OpenCode" if config.CLI_ENGINE == "opencode" else "Claude CLI"
    print(f"🔧 CLI 引擎: {config.CLI_ENGINE} ({engine_label})")

    # ── Determine data source ──
    data_source = args.source or os.getenv("DATA_SOURCE", "csv")

    # ── Interactive file selection if no input provided ──
    input_path = None
    if args.input:
        input_path = Path(args.input)
    elif data_source == "feishu":
        # 飞书模式: 无需本地文件，直接走 API
        pass
    else:
        data_dir = config.DATA_DIR
        candidates = sorted(data_dir.glob("*.csv")) + sorted(data_dir.glob("*.xlsx"))
        if not candidates:
            print(f"\n[ERROR] No CSV/Excel files found in {data_dir}/")
            print("  Please place review data in the data/ folder, or run:")
            print("    python main.py data/your_reviews.csv")
            sys.exit(1)
        print(f"\n📁 Available files in {data_dir}/:")
        for i, f in enumerate(candidates):
            print(f"  [{i+1}] {f.name}")
        choice = input(f"Select file (1-{len(candidates)}, or 'q' to quit): ").strip()
        if choice.lower() == 'q':
            sys.exit(0)
        try:
            input_path = candidates[int(choice) - 1]
        except (ValueError, IndexError):
            print("[ERROR] Invalid selection")
            sys.exit(1)

    if data_source != "feishu":
        if not input_path or not input_path.exists():
            print(f"[ERROR] Input file not found: {input_path}")
            sys.exit(1)

    # ── Output dir ──
    if args.output_dir:
        output_dir = Path(args.output_dir)
    elif data_source == "feishu":
        feishu_asin_label = (args.feishu_asin or "feishu_export").upper()[:10]
        output_dir = Path(config.OUTPUT_DIR) / f"{feishu_asin_label}-v3-{datetime.now().strftime('%m.%d')}"
    else:
        output_dir = Path(config.OUTPUT_DIR) / f"{input_path.stem}-v3-{datetime.now().strftime('%m.%d')}"
    output_dir.mkdir(parents=True, exist_ok=True)
    os.environ["TAGGING_CHECKPOINT_DIR"] = str(output_dir / "tagging_checkpoints")

    if data_source == "feishu":
        print(f"\n  Source:   飞书多维表格")
        print(f"  Output:   {output_dir}")
        print(f"  Reviews:  {args.max_reviews or 'all'}")
        print(f"  Batch:    {config.BATCH_SIZE}")
        print(f"  Parallel: {config.MAX_CONCURRENT_AGENTS}")
    else:
        print(f"\n  Input:    {input_path}")
        print(f"  Output:   {output_dir}")
        print(f"  Reviews:  {args.max_reviews or 'all'}")
        print(f"  Batch:    {config.BATCH_SIZE}")
        print(f"  Parallel: {config.MAX_CONCURRENT_AGENTS}")
    print()
    intent_labels = {
        "listing_optimization": "老链接优化",
        "product_development": "新品组套开发",
        "both": "老链接优化 + 新品组套开发",
    }
    print(f"  Analysis intent: {intent_labels[args.analysis_intent]}")

    # Optional raw search-term text: semantic reference only, never performance data.
    search_term_references = []
    if args.search_terms:
        try:
            from src.search_term_reference import load_search_term_references

            search_term_references = load_search_term_references(args.search_terms)
            print(
                f"  Search-term references: {len(search_term_references)} unique raw terms "
                "(semantic reference only; metrics ignored)"
            )
        except Exception as exc:
            print(f"  [WARN] Search-term references not loaded: {exc}")
    print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 0: Data Loading
    # ═══════════════════════════════════════════════════════════════
    print("[Phase 0] Loading reviews...")

    if data_source == "feishu":
        # ── 飞书多维表格数据源 ──
        feishu_base = args.feishu_base or config.FEISHU_BASE_ID
        feishu_table = args.feishu_table or config.FEISHU_TABLE_ID
        feishu_asin = args.feishu_asin or ""

        if not feishu_base or not feishu_table:
            print("[ERROR] 飞书模式需要指定 Base ID 和 Table ID。")
            print("  方式 1: 设置环境变量 FEISHU_BASE_ID / FEISHU_TABLE_ID")
            print("  方式 2: 命令行 --feishu-base <ID> --feishu-table <ID>")
            print("  方式 3: 在 ~/.feishu_config.json 中配置")
            sys.exit(1)

        print(f"  📡 数据源: 飞书多维表格")
        print(f"     Base:  {feishu_base}")
        print(f"     Table: {feishu_table}")
        if feishu_asin:
            print(f"     ASIN:  {feishu_asin}")

        try:
            from src.data_fetchers.feishu_fetcher import FeishuFetcher

            feishu_config = {
                "base_id": feishu_base,
                "table_id": feishu_table,
                "output_dir": str(output_dir),
            }
            if feishu_asin:
                feishu_config["asin"] = feishu_asin

            fetcher = FeishuFetcher(feishu_config)
            if not fetcher.validate_config():
                print("[ERROR] 飞书连接验证失败，请检查 FEISHU_APP_ID / FEISHU_APP_SECRET")
                sys.exit(1)

            csv_path = fetcher.fetch(asin=feishu_asin)
            # 将导出的 CSV 作为后续流程的输入
            input_path = Path(csv_path)
            reviews, _ = load_reviews_from_file(str(input_path))
            # 从飞书导出的 ASIN 提取
            if feishu_asin:
                asin_from_data = feishu_asin
            else:
                asin_from_data = "FEISHU_EXPORT"
        except Exception as e:
            print(f"[ERROR] 飞书数据加载失败: {e}")
            sys.exit(1)
    else:
        # ── 本地 CSV/Excel 数据源 ──
        try:
            reviews, _ = load_reviews_from_file(str(input_path))
        except Exception as e:
            print(f"[ERROR] Failed to load reviews: {e}")
            sys.exit(1)
    total_available = len(reviews)
    print(f"  Loaded {total_available} reviews\n")

    # ── Review quality weighting ──
    try:
        from src.review_weight import (
            detect_review_quality_columns, enrich_reviews_with_weights,
            print_weight_summary,
        )
        # Use the original DataFrame columns for detection
        if hasattr(locals().get('input_path'), '__str__'):
            import pandas as pd
            # Re-read header only to detect columns
            try:
                sample_df = pd.read_csv(str(input_path), nrows=0)
                quality_cols = detect_review_quality_columns(list(sample_df.columns))
            except Exception:
                quality_cols = detect_review_quality_columns(list(reviews[0].keys()) if reviews else [])
        else:
            quality_cols = detect_review_quality_columns(list(reviews[0].keys()) if reviews else [])
        reviews = enrich_reviews_with_weights(reviews, quality_cols)
        if quality_cols.get("helpful_votes"):
            print(f"  [Review Weights] Detected helpful_votes column, applying weighting")
            print_weight_summary(reviews)
    except Exception:
        pass  # Weighting is optional — skip silently if unavailable

    if total_available == 0:
        print("[ERROR] No reviews found in file")
        sys.exit(1)

    # ── Interactive config (v2 wizard) ──
    if args.max_reviews == 0:
        # Prompt user for review count
        default = min(total_available, 200)
        prompt = f"  How many reviews to analyze? [default: {default}]: "
        try:
            choice = input(prompt).strip()
            config.MAX_REVIEWS = int(choice) if choice else default
        except (EOFError, ValueError):
            config.MAX_REVIEWS = default
        config.MAX_REVIEWS = min(config.MAX_REVIEWS, total_available)
        print(f"  → Analyzing {config.MAX_REVIEWS} reviews\n")

    # ── Stratified sampling (from v2) ──
    if config.MAX_REVIEWS > 0 and len(reviews) > config.MAX_REVIEWS:
        import random as _random
        _random.seed(42)
        original_count = len(reviews)
        by_star = {}
        for r in reviews:
            s = r.get("rating", 0)
            if s not in by_star:
                by_star[s] = []
            by_star[s].append(r)
        sampled = []
        for star, items in sorted(by_star.items()):
            n = max(1, round(len(items) / original_count * config.MAX_REVIEWS))
            sampled.extend(_random.sample(items, min(n, len(items))))
        if len(sampled) < config.MAX_REVIEWS:
            remaining = [r for r in reviews if r not in sampled]
            _random.shuffle(remaining)
            sampled.extend(remaining[:config.MAX_REVIEWS - len(sampled)])
        reviews = sampled[:config.MAX_REVIEWS]
        actual_stars = {}
        for r in reviews:
            actual_stars[r.get("rating", 0)] = actual_stars.get(r.get("rating", 0), 0) + 1
        print(f"✂️  分层抽样至 {len(reviews)} 条 (星级分布: {dict(sorted(actual_stars.items()))})\n")

    # ═══════════════════════════════════════════════════════════════
    # Phase 1-2: Tagging + Personas (full v2 engine)
    # ═══════════════════════════════════════════════════════════════
    tagged_reviews = []
    personas = []
    golden_samples = []
    uncertainties = []

    if not args.skip_tagging:
        from src.review_analyzer import analyze_all

        # Shuffle reviews before tagging (prevents same-star batch anomalies)
        import random as _random2
        _random2.seed(42)
        _random2.shuffle(reviews)
        print("🔀 评论已打散（防止同批次星级集中导致 CLI 输出异常）")

        print("[Phase 1] AI Deep Tagging (25 dimensions)...")
        print(f"  Checkpoints: {os.environ['TAGGING_CHECKPOINT_DIR']}")
        tagged_reviews = analyze_all(
            reviews[:config.MAX_REVIEWS],
            batch_size=config.BATCH_SIZE)
        print(f"  Tagged {len(tagged_reviews)} reviews\n")

        # Save tagged CSV
        asin_id = extract_asin_from_file(
            str(input_path),
            fallback_asin=args.feishu_asin if data_source == "feishu" else "")
        csv_path = save_tagged_reviews_to_csv(tagged_reviews, asin_id)
        print(f"📄 打标数据已保存: {csv_path.name}\n")
    elif args.tagged_csv:
        print("[Phase 1-2 SKIP] Loading pre-tagged data...")
        df = pd.read_csv(args.tagged_csv, encoding="utf-8-sig")
        tagged_reviews = _reconstruct_tagged_reviews(df)
        print(f"  Loaded {len(tagged_reviews)} tagged reviews\n")
    else:
        print("[Phase 1-2 SKIP] No tagged data available. Exiting.")
        sys.exit(1)

    # Scope target diagnostics separately from competitor reference reviews.
    analysis_reviews = tagged_reviews
    competitor_reviews = []
    review_scope = {
        "target_unique_reviews": len(tagged_reviews),
        "competitor_unique_reviews": 0,
        "boundary": "No --our-asins scope supplied; all reviews are treated as one analysis set.",
    }
    if args.our_asins:
        from src.review_scope import partition_reviews

        target_asins = [
            asin.strip() for asin in args.our_asins.split(",") if asin.strip()
        ]
        scoped_reviews, competitor_reviews, review_scope = partition_reviews(
            tagged_reviews, target_asins
        )
        if scoped_reviews:
            analysis_reviews = scoped_reviews
            scope_path = output_dir / "review_scope.json"
            scope_path.write_text(
                json.dumps(review_scope, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(
                "  Review scope: "
                f"target {review_scope['target_unique_reviews']} unique / "
                f"{review_scope['target_raw_rows']} rows; "
                f"competitor {review_scope['competitor_unique_reviews']} unique"
            )
            print(
                f"  Parent duplicates removed: {review_scope['target_duplicate_rows_removed']}; "
                f"shared review IDs: {review_scope['shared_target_review_id_count']}\n"
            )
        else:
            print("  [WARN] --our-asins matched no reviews; falling back to the full dataset\n")

    from src.user_persona_analyzer import analyze_user_personas

    # Phase 1.5: Pre-purchase Uncertainty Extraction, target reviews only.
    print(f"🔍 [Phase 1.5] 买前不确定性提取中...")
    uncertainties = _extract_uncertainties_inprocess(analysis_reviews)
    print(f"✅ [Phase 1.5] 提取到 {len(uncertainties) if uncertainties else 0} 个买前不确定性信号\n")

    print("[Phase 2] User Persona Extraction...")
    personas, golden_samples = analyze_user_personas(analysis_reviews)
    print(f"  Found {len(personas)} personas\n")

    # Optional non-review evidence layer. It never changes review frequencies.
    supplemental_evidence = {}
    supplemental_requested = any([
        args.supplemental_dir,
        args.basket_data,
        args.demographics_data,
        args.search_query_data,
        args.search_catalog_data,
    ])
    if supplemental_requested:
        try:
            relevant_asins = set()
            relevant_brands = set()
            for review in tagged_reviews:
                original = review.get("_original_data", {}) or {}
                for key, value in {**original, **review}.items():
                    key_normalized = str(key).strip().casefold()
                    value_text = str(value).strip() if value is not None else ""
                    if not value_text or value_text.lower() in {"nan", "none"}:
                        continue
                    if key_normalized == "asin":
                        relevant_asins.add(value_text)
                    elif key_normalized in {"brand", "品牌", "品牌名称"}:
                        relevant_brands.add(value_text)

            from src.supplemental_evidence import (
                extract_search_term_references,
                load_supplemental_evidence,
            )

            supplemental_evidence = load_supplemental_evidence(
                directory=args.supplemental_dir or None,
                basket_path=args.basket_data or None,
                demographics_path=args.demographics_data or None,
                search_query_path=args.search_query_data or None,
                search_catalog_path=args.search_catalog_data or None,
                mode=args.supplemental_mode,
                relevant_asins=sorted(relevant_asins),
                relevant_brands=sorted(relevant_brands),
            )
            supplemental_path = output_dir / "supplemental_evidence.json"
            supplemental_path.write_text(
                json.dumps(supplemental_evidence, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

            combined_terms = search_term_references + extract_search_term_references(
                supplemental_evidence
            )
            seen_terms = set()
            search_term_references = []
            for item in combined_terms:
                term = str(item.get("term", "")).strip()
                key = term.casefold()
                if not term or key in seen_terms:
                    continue
                seen_terms.add(key)
                search_term_references.append(item)

            print(
                "  Supplemental evidence: "
                f"{len(supplemental_evidence.get('basket_behavior', {}).get('pairs', []))} basket pairs, "
                f"{len(supplemental_evidence.get('brand_demographics', {}).get('segments', []))} demographic segments, "
                f"{len(supplemental_evidence.get('search_query_semantics', {}).get('terms', []))} query terms, "
                f"{len(supplemental_evidence.get('search_catalog_context', {}).get('products', []))} catalog products "
                f"[{args.supplemental_mode}]"
            )
            print(f"  [OK] Supplemental evidence: {supplemental_path.name}")
        except Exception as exc:
            print(f"  [WARN] Supplemental evidence not loaded: {exc}")
        print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 3: Extended Insights (v2 engine + v3 chapters)
    # ═══════════════════════════════════════════════════════════════
    print("[Phase 3] Generating extended insights (Ch 0-21)...")

    from src.insights_generator import calculate_stats_summary, generate_insights
    from src.prompts.manager import list_chapters, get_active_chapters
    from src.review_scope import compact_competitor_reference
    from src.scene_analyzer import analyze_scenes

    asin_id = extract_asin_from_file(
        str(input_path),
        fallback_asin=args.feishu_asin if data_source == "feishu" else "")
    stats = calculate_stats_summary(analysis_reviews)
    if args.our_asins:
        stats["scene_analysis"] = analyze_scenes(
            analysis_reviews, group_scenes=True
        )
        stats["review_scope"] = review_scope
    if competitor_reviews:
        competitor_stats = calculate_stats_summary(competitor_reviews)
        stats["competitor_reference"] = compact_competitor_reference(
            competitor_stats
        )

    # List available chapters
    all_chapters = list_chapters()
    v2_count = sum(1 for c in all_chapters if not c.get("v3"))
    v3_count = sum(1 for c in all_chapters if c.get("v3"))
    print(f"  Chapters: {len(all_chapters)} total ({v2_count} v2 + {v3_count} v3)")

    # Generate full report
    report_text = generate_insights(
        stats=stats,
        personas=personas,
        golden_samples=golden_samples,
        asin=asin_id,
        uncertainties=uncertainties,
        search_term_references=search_term_references,
        analysis_intent=args.analysis_intent,
        supplemental_evidence=supplemental_evidence,
    )

    report_path = output_dir / f"分析洞察报告_{asin_id}.md"
    if report_text:
        report_path.write_text(report_text, encoding="utf-8")
        print(f"  [OK] Report: {report_path.name} ({len(report_text)} chars)")
    else:
        print("  [WARN] Report generation returned empty. Run SKILL.md with Claude.")
        report_path.write_text(
            f"# {asin_id} 洞察报告\n\n"
            f"> 请通过 Claude Code 加载 SKILL.md 生成完整报告\n\n"
            f"  ASIN: {asin_id}\n"
            f"  已打标评论: {len(tagged_reviews)} 条\n"
            f"  用户画像: {len(personas)} 个\n",
            encoding="utf-8")
    print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 4: Enhanced SSOT JSON (v2 structure + v3 fields)
    # ═══════════════════════════════════════════════════════════════
    print("[Phase 4] Exporting enhanced analysis_findings.json...")

    from src.insights_generator import get_last_strategic_data
    strategic = get_last_strategic_data()

    # Use the full _export_findings_json (v2 function + v3 fields)
    if tagged_reviews and args.skip_tagging:
        # When using pre-tagged data, save to output_dir directly
        findings_path = _export_findings_json(
            output_dir / f"评论采集及打标数据_{asin_id}.csv",
            stats,
            asin=asin_id,
            strategic=strategic,
            search_term_references=search_term_references,
            scene_analysis=stats.get("scene_analysis", {}),
            analysis_intent=args.analysis_intent,
            supplemental_evidence=supplemental_evidence,
        )
    else:
        csv_path = output_dir / f"评论采集及打标数据_{asin_id}.csv"
        # Save tagged reviews CSV to output_dir if not already done
        if not args.skip_tagging:
            save_tagged_reviews_to_csv_v3(tagged_reviews, asin_id, output_dir)
        findings_path = _export_findings_json(
            str(csv_path),
            stats,
            asin=asin_id,
            strategic=strategic,
            search_term_references=search_term_references,
            scene_analysis=stats.get("scene_analysis", {}),
            analysis_intent=args.analysis_intent,
            supplemental_evidence=supplemental_evidence,
        )

    print(f"  [OK] {findings_path.name}")
    print()

    # ═══════════════════════════════════════════════════════════════
    # Competitor visual data (optional)
    # ═══════════════════════════════════════════════════════════════
    competitor_data = None
    if args.competitor_images:
        comp_path = Path(args.competitor_images)
        if comp_path.exists():
            competitor_data = json.loads(comp_path.read_text(encoding="utf-8"))
            findings = json.loads(findings_path.read_text(encoding="utf-8"))
            findings["visual_gap_input"] = competitor_data
            findings_path.write_text(
                json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"[Phase 4a] Competitor visual data loaded: {comp_path.name}")
            print(f"  Competitors: {len(competitor_data.get('competitors', []))}")
            print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 4b: Feishu Auto-Fetch — Listing + Alexa data
    # ═══════════════════════════════════════════════════════════════
    feishu_listing_data = None
    feishu_alexa_data = None
    feishu_demographic_data = None
    feishu_available = False
    try:
        from src.data_fetchers.feishu_fetcher import FeishuFetcher
        test_fetcher = FeishuFetcher()
        # Only check for app credentials — base/table IDs are hardcoded below
        feishu_available = bool(test_fetcher._app_id and test_fetcher._app_secret)
    except Exception:
        pass

    if feishu_available:
        print("[Phase 4b] Auto-fetching Feishu listing + Alexa data...")
        try:
            # Extract unique ASINs from tagged reviews
            review_asins = set()
            for r in tagged_reviews:
                orig = r.get("_original_data", {})
                for col, val in orig.items():
                    col_upper = str(col).upper()
                    if col_upper == "ASIN" and val and str(val).strip():
                        review_asins.add(str(val).strip())

            if review_asins:
                print(f"  Detected {len(review_asins)} ASIN(s) from reviews: {sorted(review_asins)[:5]}..."
                      if len(review_asins) > 5 else f"  Detected ASINs: {sorted(review_asins)}")

                # ── Classify: ours vs competitors ──
                our_asins = set()
                if args.our_asins:
                    our_asins = {a.strip().upper() for a in args.our_asins.split(",") if a.strip()}
                    print(f"  Our ASINs (from --our-asins): {len(our_asins)}")
                else:
                    print("  --our-asins not specified, will try auto-detect from Feishu brand")

                # Fetch listing data
                from src.data_fetchers.feishu_fetcher import FeishuFetcher
                import json as _json

                # Listing table
                listing_fetcher = FeishuFetcher({
                    "app_id": test_fetcher._app_id,
                    "app_secret": test_fetcher._app_secret,
                    "base_id": test_fetcher._base_id or "P9L2bZrXbayewqs1QbEc0LaAnhh",
                    "table_id": "tblmMBLhbhQ5ExL2",
                    "output_dir": str(output_dir),
                })
                if listing_fetcher.validate_config():
                    listing_csv = listing_fetcher.fetch(output_name="listing")
                    listing_df = pd.read_csv(listing_csv, encoding="utf-8-sig")
                    listing_df = listing_df[listing_df["asin"].isin(review_asins | our_asins)]
                    if len(listing_df) > 0:
                        listing_records_path = output_dir / "feishu_listing_records.csv"
                        listing_df.to_csv(listing_records_path, index=False, encoding="utf-8-sig")
                        feishu_listing_data = listing_df.to_dict("records")
                        print(f"  [OK] Listing data: {len(feishu_listing_data)} ASINs matched")

                        # Auto-detect our ASINs from Feishu brand if not explicitly specified
                        if not our_asins and len(feishu_listing_data) > 0:
                            our_brands = {b.strip().upper() for b in args.our_brands.split(",") if b.strip()}
                            if our_brands:
                                for row in feishu_listing_data:
                                    asin = row.get("asin", "")
                                    orig = _json.loads(row.get("_original_fields", "{}")) if isinstance(
                                        row.get("_original_fields"), str) else row.get("_original_fields", {})
                                    for k, v in orig.items():
                                        if "品牌" in str(k) or "brand" in str(k).lower():
                                            brand_text = _parse_feishu_field_value(v).upper()
                                            if brand_text in our_brands:
                                                our_asins.add(asin)
                                comp_count = len(review_asins - our_asins)
                                print(f"  Our brands: {sorted(our_brands)} → {len(our_asins)} our ASINs, {comp_count} competitor ASINs")

                        # ── Extract listing标签 (大类) and 品类 (小类) from Feishu ──
                        asin_categories = {}  # asin → {tag, subcategory}
                        for row in feishu_listing_data:
                            asin = row.get("asin", "").upper()
                            orig = _json.loads(row.get("_original_fields", "{}")) if isinstance(
                                row.get("_original_fields"), str) else row.get("_original_fields", {})
                            listing_tag = ""
                            subcategory = ""
                            for k, v in orig.items():
                                # listing标签 = major category
                                if "listing标签" in str(k) or "listing_tag" in str(k).lower():
                                    listing_tag = _parse_feishu_field_value(v)
                                # 品类 = sub-category
                                if "品类" in str(k) or "category" in str(k).lower():
                                    subcategory = _parse_feishu_field_value(v)
                            asin_categories[asin] = {
                                "listing_tag": listing_tag,
                                "subcategory": subcategory,
                                "is_ours": asin in our_asins,
                            }

                        # Determine our subcategory from the ASINs IN THE REVIEW DATA (not all Feishu ASINs)
                        # The review data tells us which specific products we're analyzing.
                        our_subcategory = ""
                        our_listing_tag = ""
                        our_subcat_counts = {}
                        for asin in review_asins:
                            cat = asin_categories.get(asin.upper(), {})
                            if cat.get("is_ours") and cat.get("subcategory"):
                                our_subcat_counts[cat["subcategory"]] = our_subcat_counts.get(cat["subcategory"], 0) + 1
                            if cat.get("is_ours") and cat.get("listing_tag") and not our_listing_tag:
                                our_listing_tag = cat["listing_tag"]
                        if our_subcat_counts:
                            our_subcategory = max(our_subcat_counts, key=our_subcat_counts.get)

                        # Classify competitors: only same 品类 + different brand = direct competitor
                        # Different 品类 = different product type, NOT competitor
                        direct_competitors = []   # Same 品类, different brand
                        our_other_asins = []       # Our brand, different 品类
                        other_market = []          # Different brand + different 品类 or tag
                        for asin, cat in asin_categories.items():
                            if cat["is_ours"]:
                                if cat["subcategory"] != our_subcategory:
                                    our_other_asins.append(asin)
                                continue
                            # Not our brand
                            if cat["subcategory"] == our_subcategory and our_subcategory:
                                direct_competitors.append(asin)
                            else:
                                other_market.append(asin)

                        print(f"  listing标签: '{our_listing_tag}' | 品类: '{our_subcategory}'")
                        print(f"  本品(同品类): {len([a for a,c in asin_categories.items() if c['is_ours'] and c['subcategory'] == our_subcategory])} | "
                              f"直接竞品(同品类): {len(direct_competitors)} | "
                              f"本品(其他品类): {len(our_other_asins)} | "
                              f"市场其他: {len(other_market)}")

                # Alexa table
                alexa_fetcher = FeishuFetcher({
                    "app_id": test_fetcher._app_id,
                    "app_secret": test_fetcher._app_secret,
                    "base_id": test_fetcher._base_id or "P9L2bZrXbayewqs1QbEc0LaAnhh",
                    "table_id": "tblSlh97FgzK4wCc",
                    "output_dir": str(output_dir),
                })
                if alexa_fetcher.validate_config():
                    alexa_csv = alexa_fetcher.fetch(output_name="alexa")
                    alexa_df = pd.read_csv(alexa_csv, encoding="utf-8-sig")
                    alexa_df = alexa_df[alexa_df["asin"].isin(review_asins | our_asins)]
                    if len(alexa_df) > 0:
                        alexa_records_path = output_dir / "feishu_alexa_records.csv"
                        alexa_df.to_csv(alexa_records_path, index=False, encoding="utf-8-sig")
                        feishu_alexa_data = alexa_df.to_dict("records")
                        print(f"  [OK] Alexa data: {len(feishu_alexa_data)} ASINs matched")

                # Our-product demographics table
                demographics_fetcher = FeishuFetcher({
                    "app_id": test_fetcher._app_id,
                    "app_secret": test_fetcher._app_secret,
                    "base_id": test_fetcher._base_id or "P9L2bZrXbayewqs1QbEc0LaAnhh",
                    "table_id": "tblJd1eSI1Ev8h33",
                    "output_dir": str(output_dir),
                })
                if demographics_fetcher.validate_config() and our_asins:
                    demographics_csv = demographics_fetcher.fetch(output_name="product_demographics")
                    demographics_df = pd.read_csv(demographics_csv, encoding="utf-8-sig")
                    demographics_df = demographics_df[demographics_df["asin"].isin(our_asins)]
                    if len(demographics_df) > 0:
                        demographics_records_path = output_dir / "feishu_product_demographics.csv"
                        demographics_df.to_csv(demographics_records_path, index=False, encoding="utf-8-sig")
                        feishu_demographic_data = demographics_df.to_dict("records")
                        print(f"  [OK] Product demographics: {len(feishu_demographic_data)} rows matched")

                # Inject into SSOT JSON
                findings = _json.loads(findings_path.read_text(encoding="utf-8"))
                comp_asins = sorted(review_asins - our_asins)
                findings["feishu_listing"] = {
                    "source": "飞书多维表格",
                    "fetched_at": datetime.now().isoformat(),
                    "asin_count": len(feishu_listing_data) if feishu_listing_data else 0,
                    "our_asins": sorted(our_asins),
                    "competitor_asins": comp_asins,
                    "brand_auto_detected": not bool(args.our_asins),
                    "listing_tag": our_listing_tag,
                    "our_subcategory": our_subcategory,
                    "competitors": {
                        "direct": direct_competitors,
                        "note": "direct = same 品类 + different brand. Same listing标签 but different 品类 = different product type, not competitor.",
                    },
                    "our_other_categories": our_other_asins,
                    "other_market": other_market,
                    "asin_categories": asin_categories,
                    "records_file": "feishu_listing_records.csv",
                }
                findings["feishu_alexa"] = {
                    "source": "飞书多维表格",
                    "fetched_at": datetime.now().isoformat(),
                    "asin_count": len(feishu_alexa_data) if feishu_alexa_data else 0,
                    "records_file": "feishu_alexa_records.csv",
                }
                findings["feishu_product_demographics"] = {
                    "source": "飞书多维表格",
                    "fetched_at": datetime.now().isoformat(),
                    "row_count": len(feishu_demographic_data) if feishu_demographic_data else 0,
                    "our_asins": sorted(our_asins),
                    "records_file": "feishu_product_demographics.csv",
                    "boundary": "Descriptive buyer composition only; not a causal explanation or review-level persona assignment.",
                }
                findings_path.write_text(
                    _json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8")

                # Build voc_enhanced input file for Phase 8 (only our ASINs)
                if feishu_listing_data:
                    _write_feishu_listing_input(
                        feishu_listing_data, feishu_alexa_data, output_dir, our_asins)
            else:
                print("  [WARN] No ASINs found in review data to match against Feishu")
        except Exception as e:
            print(f"  [WARN] Feishu auto-fetch failed: {e}")
    else:
        if not args.skip_tagging:
            print("[Phase 4b] Feishu not configured — skip listing/Alexa auto-fetch")
            print("  Set FEISHU_APP_ID / FEISHU_APP_SECRET to enable")
        print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 5: HTML Dashboard Generation (v2 Phase 5)
    # ═══════════════════════════════════════════════════════════════
    template_name = args.template
    if template_name.lower() != "none":
        print(f"[Phase 5] Generating HTML dashboard ({template_name})...")
        try:
            from src.output_manager import generate_outputs, select_template
            from src.template_engine import list_templates as _lt

            available = [t["name"] for t in _lt()]
            if template_name not in available:
                print(f"   ⚠️ 模板 '{template_name}' 不可用，使用默认模板")
                template_name = available[0] if available else "deep-voc"

            summary = {
                "total": len(tagged_reviews),
                "tagged": stats["tagged"],
                "persona_count": len(personas),
                "avg_rating": stats.get("avg_rating", 0),
                "sentiment": stats.get("sentiment", {}),
                "top_tags": stats.get("top_tags", {})
            }

            analysis_data_for_output = {
                "asin": asin_id,
                "product_name": asin_id,
                "total_reviews": len(tagged_reviews),
                "avg_rating": stats.get("avg_rating", 0),
                "summary": summary,
                "sentiment": stats.get("sentiment", {}),
                "sentiment_distribution": stats.get("sentiment", {}),
                "tag_statistics": stats.get("top_tags", {}),
                "top_tags": stats.get("top_tags", {}),
                "dimensional_stats": stats.get("dimensional_stats", {}),
                "personas": [{"name": p.get("name", ""), "count": p.get("count", 0), "tags": p.get("tags", {})} for p in personas],
                "golden_samples": golden_samples,
                "search_term_references": search_term_references,
                "insights_md": report_text,
                "statistics": stats,
                "scene_analysis": stats.get("scene_analysis", {}),
                "analysis_intent": args.analysis_intent,
                "supplemental_evidence": supplemental_evidence,
            }

            output_config = {
                "template_name": template_name,
                "output_dir": str(output_dir),
                "asin": asin_id,
                "creator": config.HTML_CREATOR_NAME,
            }

            output_results = generate_outputs(analysis_data_for_output, output_config)
            html_out = output_results.get("html_path", "")
            if html_out:
                print(f"  [OK] HTML dashboard: {Path(html_out).name}")
            else:
                print(f"  [WARN] HTML dashboard generation returned empty")
        except Exception as e:
            print(f"  [WARN] HTML dashboard generation failed: {e}")
    else:
        print("[Phase 5] HTML dashboard: skipped (--template none)")

    # Generate deep-report HTML from the insight report MD
    if report_text and len(report_text) > 3000:
        try:
            from render_html import md_body_to_html
            from datetime import datetime as _dt
            html_body = md_body_to_html(report_text)
            html_title = "VOC 深度洞察报告"
            for line in report_text.split("\n")[:5]:
                if line.startswith("# ") and "报告" in line:
                    html_title = line[2:].strip()
                    break
            html_full = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html_title}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>{open(Path(__file__).parent/'render_html.py',encoding='utf-8').read().split('CSS = \"\"\"')[1].split('\"\"\"')[0]}</style>
</head>
<body>
<div class="container">
{html_body}
<div class="footer">Generated by review-analyzer-v3  |  {_dt.now().strftime('%Y-%m-%d')}</div>
</div>
<script>mermaid.initialize({{startOnLoad:true,theme:'default'}})</script>
</body>
</html>"""
            html_out = output_dir / f"可视化洞察报告_{asin_id}.html"
            html_out.write_text(html_full, encoding="utf-8")
            print(f"  [OK] Deep report HTML: {html_out.name} ({len(html_full)} chars)")
        except Exception as e:
            print(f"  [WARN] Deep report HTML generation failed: {e}")
    print()

    # ═══════════════════════════════════════════════════════════════
    # Phases 6-8: Image Strategy + A+ Plan + Listing Copy (v3)
    # ═══════════════════════════════════════════════════════════════
    if args.generate_all and args.analysis_intent in {"listing_optimization", "both"}:
        # Build VOC context from available data
        voc_context = {
            "tagged_stats": stats,
            "pain_themes": strategic.get("pain_themes", []),
            "selling_points": strategic.get("selling_points", []),
            "personas": personas,
            "jtbd": strategic.get("jtbd", []),
            "scenes": strategic.get("scenes") or stats.get("scene_analysis", {}).get("scenes", []),
            "scene_analysis": stats.get("scene_analysis", {}),
            "uncertainties": uncertainties,
            "competitor_mentions": strategic.get("competitor_mentions", []),
            "core_thesis": strategic.get("core_thesis", ""),
            "moat": strategic.get("moat", []),
            "vulnerability": strategic.get("vulnerability", []),
            "search_term_references": search_term_references,
            "search_term_reference_policy": (
                "Semantic clues for buyer wording, intent, scene, constraint, task, result, "
                "and keyword relevance only. Do not infer demand volume, priority, ranking, "
                "traffic, conversion, return rate, or commercial impact."
            ),
            "analysis_intent": args.analysis_intent,
            "supplemental_evidence": supplemental_evidence,
        }

        # ── Phase 6: Image Strategy Brief ──
        print("[Phase 6] Generating Image Strategy Brief...")
        try:
            from src.image_strategy.generator import load_prompt as img_load_prompt
            from src.image_strategy.generator import parse_image_brief
            prompt = img_load_prompt()
            if prompt:
                ctx_json = json.dumps(voc_context, ensure_ascii=False, indent=2)
                full_prompt = f"{prompt}\n\n## VOC Data\n```json\n{ctx_json}\n```\n\nGenerate the complete image_strategy_brief JSON now."
                img_result = _claude_generate_json(full_prompt, "image_strategy")
                if img_result:
                    brief = parse_image_brief(json.dumps(img_result), product_asin=asin_id)
                    from src.image_strategy.generator import save_image_brief, run_brief_integrity_check, print_brief_integrity_report
                    brief_path = output_dir / "image_strategy_brief.json"
                    save_image_brief(brief, brief_path)
                    brief_report = run_brief_integrity_check(brief)
                    print_brief_integrity_report(brief_report)
                    print(f"  [OK] Image strategy brief: {brief_path.name}")
            else:
                print("  [WARN] Image strategy prompt file not found")
        except Exception as e:
            print(f"  [WARN] Image strategy generation failed: {e}")
        print()

        # ── Phase 7: A+ Content Plan ──
        print("[Phase 7] Generating A+ Content Plan...")
        try:
            from src.aplus_strategy.generator import load_prompt as aplus_load_prompt
            from src.aplus_strategy.generator import parse_aplus_plan, save_aplus_plan
            prompt = aplus_load_prompt()
            if prompt:
                ctx_json = json.dumps(voc_context, ensure_ascii=False, indent=2)
                full_prompt = f"{prompt}\n\n## VOC Data\n```json\n{ctx_json}\n```\n\nGenerate the complete aplus_content_plan JSON now."
                aplus_result = _claude_generate_json(full_prompt, "aplus_plan")
                if aplus_result:
                    plan = parse_aplus_plan(json.dumps(aplus_result), product_asin=asin_id)
                    aplus_path = output_dir / "aplus_content_plan.json"
                    save_aplus_plan(plan, aplus_path)
                    print(f"  [OK] A+ content plan: {aplus_path.name}")
            else:
                print("  [WARN] A+ strategy prompt file not found")
        except Exception as e:
            print(f"  [WARN] A+ plan generation failed: {e}")
        print()

        # ── Phase 8: Listing Copy ──
        print("[Phase 8] Generating Listing Copy...")
        try:
            from src.listing_generator.generator import (
                load_prompt as listing_load_prompt,
                parse_listing_copy, save_listing_copy, save_listing_copy_markdown,
                run_copy_integrity_check, print_copy_integrity_report,
            )
            prompt = listing_load_prompt()
            if prompt:
                ctx_json = json.dumps(voc_context, ensure_ascii=False, indent=2)
                listing_mode_note = f"\nGeneration mode: {args.listing_mode}\n"

                # Load existing listing content for voc_enhanced mode
                existing_listing_section = ""
                if args.listing_mode == "voc_enhanced":
                    # Priority: explicit --listing-input > auto-generated feishu file
                    listing_input_path = None
                    if args.listing_input:
                        listing_input_path = Path(args.listing_input)
                    else:
                        auto_path = output_dir / "feishu_listing_input.txt"
                        if auto_path.exists():
                            listing_input_path = auto_path
                            print(f"  Auto-loaded Feishu listing data: {auto_path.name}")

                    if listing_input_path and listing_input_path.exists():
                        existing_content = listing_input_path.read_text(encoding="utf-8")
                        existing_listing_section = (
                            f"\n## Existing Listing Content (baseline for optimization)\n"
                            f"Below is the seller's current Amazon listing content. "
                            f"Optimize it using VOC insights while preserving accurate product facts.\n\n"
                            f"```\n{existing_content[:8000]}\n```\n"
                        )
                        print(f"  Listing baseline: {len(existing_content)} chars from {listing_input_path.name}")
                    elif args.listing_input:
                        print(f"  [WARN] Listing input file not found: {listing_input_path}")

                full_prompt = (
                    f"{prompt}\n{listing_mode_note}{existing_listing_section}"
                    f"\n## VOC Data\n```json\n{ctx_json}\n```\n\n"
                    f"Generate the complete listing_copy JSON now."
                )
                listing_result = _claude_generate_json(full_prompt, "listing_copy")
                if listing_result:
                    copy = parse_listing_copy(json.dumps(listing_result), product_asin=asin_id)
                    copy.generation_mode = args.listing_mode
                    json_path = output_dir / "listing_copy.json"
                    md_path = output_dir / "listing_copy.md"
                    save_listing_copy(copy, json_path)
                    save_listing_copy_markdown(copy, md_path)
                    listing_report = run_copy_integrity_check(copy)
                    print_copy_integrity_report(listing_report)
                    print(f"  [OK] Listing copy: {json_path.name}, {md_path.name}")
            else:
                print("  [WARN] Listing copy prompt file not found")
        except Exception as e:
            print(f"  [WARN] Listing copy generation failed: {e}")
        print()
    else:
        print("─" * 60)
        print("  Phases 6-8: Image Strategy + A+ Plan + Listing Copy (v3)")
        print("─" * 60)
        if args.generate_all:
            print("  Skipped by analysis intent: product_development")
        else:
            print("  Skipped. Use --generate-all to auto-generate via CLI,")
            print("  or open SKILL.md in Claude Code for manual generation.")
        print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 9: Product Development + Bundle Architecture (optional)
    # ═══════════════════════════════════════════════════════════════
    development_plan = None
    development_context = None
    if args.generate_all and args.analysis_intent in {"product_development", "both"}:
        print("[Phase 9] Generating Product Development + Bundle Architecture...")
        development_context = {
            "tagged_stats": stats,
            "pain_themes": strategic.get("pain_themes", []),
            "selling_points": strategic.get("selling_points", []),
            "personas": personas,
            "jtbd": strategic.get("jtbd", []),
            "scenes": strategic.get("scenes") or stats.get("scene_analysis", {}).get("scenes", []),
            "scene_analysis": stats.get("scene_analysis", {}),
            "uncertainties": uncertainties,
            "competitor_mentions": strategic.get("competitor_mentions", []),
            "core_thesis": strategic.get("core_thesis", ""),
            "moat": strategic.get("moat", []),
            "vulnerability": strategic.get("vulnerability", []),
            "search_term_references": search_term_references,
            "search_term_reference_policy": (
                "Semantic wording reference only. Search terms cannot establish demand, "
                "priority, component quantity, or commercial value."
            ),
            "analysis_intent": args.analysis_intent,
            "supplemental_evidence": supplemental_evidence,
        }
        try:
            from src.product_development.generator import (
                load_prompt as development_load_prompt,
                parse_product_development_plan,
                run_plan_integrity_check,
                save_product_development_outputs,
            )

            prompt = development_load_prompt()
            if prompt:
                ctx_json = json.dumps(development_context, ensure_ascii=False, indent=2)
                full_prompt = (
                    f"{prompt}\n\n## VOC Data\n```json\n{ctx_json}\n```\n\n"
                    "Generate the complete product development JSON now."
                )
                development_result = _claude_generate_json(
                    full_prompt, "product_development"
                )
                if development_result:
                    development_plan = parse_product_development_plan(development_result)
                    development_plan["analysis_intent"] = args.analysis_intent
                    paths = save_product_development_outputs(development_plan, output_dir)
                    integrity = run_plan_integrity_check(development_plan)
                    status = "PASS" if integrity["passed"] else "REVIEW"
                    print(f"  [{status}] Product development brief: {paths['product_development_brief'].name}")
                    print(f"  [OK] Bundle architecture: {paths['bundle_architecture'].name}")
                    print(f"  [OK] Prototype validation: {paths['prototype_validation_plan'].name}")

                    findings = json.loads(findings_path.read_text(encoding="utf-8"))
                    findings["product_development"] = development_plan
                    findings["bundle_architecture"] = development_plan.get("bundle_architecture", [])
                    findings["prototype_validation_plan"] = development_plan.get(
                        "prototype_validation_plan", []
                    )
                    findings_path.write_text(
                        json.dumps(findings, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
            else:
                print("  [WARN] Product development prompt file not found")
        except Exception as exc:
            print(f"  [WARN] Product development generation failed: {exc}")
        print()
    elif args.analysis_intent in {"product_development", "both"}:
        print("  Product development outputs skipped. Use --generate-all to generate them.")
        print()

    # ═══════════════════════════════════════════════════════════════
    # Phase 10: Future Product Image + A+ + Listing (optional)
    # ═══════════════════════════════════════════════════════════════
    if development_plan and development_context:
        print("[Phase 10] Generating Future Product Image + A+ + Listing...")
        try:
            from src.product_development.downstream import generate_new_product_outputs

            downstream_results = generate_new_product_outputs(
                generate_json=_claude_generate_json,
                voc_context=development_context,
                development_plan=development_plan,
                output_dir=output_dir,
                development_stage=args.development_stage,
                target_id=args.development_target,
            )
            for label, path in downstream_results.get("paths", {}).items():
                print(f"  [OK] {label}: {path.name}")

            findings = json.loads(findings_path.read_text(encoding="utf-8"))
            findings["new_product_generation_contract"] = downstream_results.get("contract", {})
            findings["new_product_outputs"] = {
                key: path.name for key, path in downstream_results.get("paths", {}).items()
            }
            findings_path.write_text(
                json.dumps(findings, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception as exc:
            print(f"  [WARN] Future product downstream generation failed: {exc}")
        print()

    # ═══════════════════════════════════════════════════════════════
    # Summary
    # ═══════════════════════════════════════════════════════════════
    print("═" * 60)
    print("  review-analyzer-v3 — Pipeline Complete")
    print("═" * 60)
    print(f"  Output directory: {output_dir}")
    print()

    output_files = list(output_dir.glob("*"))
    if output_files:
        print("  Generated files:")
        for f in sorted(output_files):
            size = f.stat().st_size
            if size > 1024 * 1024:
                size_str = f"{size / (1024 * 1024):.1f} MB"
            elif size > 1024:
                size_str = f"{size / 1024:.0f} KB"
            else:
                size_str = f"{size} B"
            print(f"    {f.name} ({size_str})")
    print()
    print("  Next steps:")
    if args.analysis_intent in {"listing_optimization", "both"}:
        print("    - Review image_strategy_brief.json, aplus_content_plan.json, and listing_copy.json")
    if args.analysis_intent in {"product_development", "both"}:
        print("    - Review product_development_brief.json and bundle_architecture.json")
        print("    - Review new_product_image_strategy_brief.json, new_product_aplus_content_plan.json, and new_product_listing_copy.json")
    print("═" * 60)


def save_tagged_reviews_to_csv_v3(tagged_reviews: list, asin: str, output_dir: Path):
    """v3 variant: saves tagged reviews CSV to a specified output directory."""
    flattened_reviews = []
    for review in tagged_reviews:
        original_data = review.get("_original_data", {})
        flat_row = dict(original_data)
        tags = review.get("tags", {})
        for tag_key, tag_value in tags.items():
            if tag_key != "情感_总体评价":
                flat_row[tag_key] = tag_value
        flat_row["情感_总体评价"] = tags.get("情感_总体评价", "")
        for key, value in review.get("behavior_evidence", {}).items():
            flat_row[f"行为证据_{key}"] = value
        flat_row["评论价值打分"] = review.get("info_score", 0)
        flat_row["打标时间"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        flattened_reviews.append(flat_row)

    df = pd.DataFrame(flattened_reviews)
    csv_path = output_dir / f"评论采集及打标数据_{asin}.csv"
    df.to_csv(csv_path, index=False, encoding=config.CSV_ENCODING)
    return csv_path


if __name__ == "__main__":
    main()

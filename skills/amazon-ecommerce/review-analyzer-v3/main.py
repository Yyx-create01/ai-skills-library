#!/usr/bin/env python3
"""Amazon review evidence, semantic tagging and scene diagnostics."""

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
      VOC review evidence and scene analysis
      评论打标 · 行为证据 · 场景与痛点统计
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

def main():
    parser = argparse.ArgumentParser(
        description="review-analyzer-v3: VOC review evidence and analysis")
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
    parser.add_argument("--search-terms", type=str, default="",
                        help="Optional CSV/XLSX/TXT/JSON file of raw buyer search-term text. "
                             "Used for language and intent reference only; performance fields are ignored")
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
    parser.add_argument("--our-asins", type=str, default="",
                        help="Comma-separated list of our ASINs. The rest in the dataset are treated "
                             "as competitors. Omit to analyze a mixed or unspecified set.")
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
    if args.skip_tagging and args.tagged_csv:
        input_path = Path(args.tagged_csv)
    elif args.input:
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
        config.MAX_REVIEWS = total_available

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
        csv_path = save_tagged_reviews_to_csv_v3(tagged_reviews, asin_id, output_dir)
        print(f"📄 打标数据已保存: {csv_path.name}\n")
    elif args.tagged_csv:
        print("[Phase 1-2 SKIP] Loading pre-tagged data...")
        df = pd.read_csv(args.tagged_csv, encoding="utf-8-sig")
        tagged_reviews = _reconstruct_tagged_reviews(df)
        print(f"  Loaded {len(tagged_reviews)} tagged reviews\n")
    else:
        print("[Phase 1-2 SKIP] No tagged data available. Exiting.")
        sys.exit(1)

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
    from src.voc_evidence import export
    if search_term_references:
        (output_dir / "search_term_references.json").write_text(
            json.dumps(search_term_references, ensure_ascii=False, indent=2), encoding="utf-8")
    own_asins = {value.strip().upper() for value in args.our_asins.split(",") if value.strip()}
    scope = export(tagged_reviews, str(input_path), output_dir, own_asins)
    print(f"已整理 {scope['unique_reviews']} 条独立评论。请按原文复核发现与反例。")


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

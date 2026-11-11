#!/usr/bin/env python3
"""
export_findings_json.py — 从打标 CSV 和统计数据导出 analysis_findings.json (SSOT)

用法:
    python tools/export_findings_json.py <打标CSV路径> [--output <输出路径>]

输出:
    analysis_findings.json — 机器可读的单源真值，供下游 Skill 消费

依赖:
    pandas (读取 CSV)
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path


def load_tagged_csv(csv_path: str) -> list[dict]:
    """加载打标 CSV，返回评论列表（每条含 tags dict）"""
    import pandas as pd

    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    reviews = []

    for _, row in df.iterrows():
        r = {
            "review_id": str(row.get("review_id", "")),
            "body": str(row.get("body", "")),
            "rating": int(row.get("rating", 0)) if pd.notna(row.get("rating")) else 0,
            "sentiment": str(row.get("sentiment", "")),
            "info_score": int(row.get("info_score", 0)) if pd.notna(row.get("info_score")) else 0,
        }

        # 提取所有标签列（以已知前缀开头的列）
        tag_prefixes = [
            "人群_", "场景_", "功能_", "质量_", "服务_",
            "体验_", "竞品_", "复购_", "情感_", "任务_",
        ]
        tags = {}
        for col in df.columns:
            for prefix in tag_prefixes:
                if col.startswith(prefix) and pd.notna(row[col]):
                    tags[col] = str(row[col])

        r["tags"] = tags
        reviews.append(r)

    return reviews


def compute_stats(reviews: list[dict]) -> dict:
    """从评论列表计算基础统计"""
    total = len(reviews)
    tagged = sum(1 for r in reviews if r.get("sentiment") not in ["分析失败", "解析失败", ""])
    failed = total - tagged

    # 星级分布
    star_counts = Counter(r.get("rating", 0) for r in reviews if r.get("rating", 0) > 0)
    by_star = {f"★{s}": star_counts.get(s, 0) for s in range(1, 6)}

    # 情感分布
    sentiment_counts = Counter(r.get("sentiment", "未知") for r in reviews)
    positive = sentiment_counts.get("强烈推荐", 0) + sentiment_counts.get("推荐", 0)
    neutral = sentiment_counts.get("中立", 0)
    negative = sentiment_counts.get("不推荐", 0) + sentiment_counts.get("强烈不推荐", 0)

    # 标签维度统计
    dim_stats = defaultdict(Counter)
    for r in reviews:
        for tag_key, tag_val in r.get("tags", {}).items():
            # 提取维度名（如 "人群_性别" → "人群"）
            dim = tag_key.split("_")[0] if "_" in tag_key else tag_key
            dim_stats[dim][tag_val] += 1

    return {
        "total": total,
        "tagged": tagged,
        "failed": failed,
        "tag_success_rate": f"{tagged / total * 100:.0f}%" if total > 0 else "0%",
        "by_star": by_star,
        "sentiment_split": {"正面": positive, "中性": neutral, "负面": negative},
        "dimensional_stats": {k: dict(v) for k, v in dim_stats.items()},
    }


def extract_sample_quotes(reviews: list[dict], sentiment_filter: list[str] = None, limit: int = 5) -> list[dict]:
    """提取带 review_id 的样本引文"""
    quotes = []
    for r in reviews:
        if sentiment_filter and r.get("sentiment") not in sentiment_filter:
            continue
        body = r.get("body", "")
        if len(body) > 20:
            quotes.append({
                "id": r.get("review_id", ""),
                "star": f"★{r.get('rating', 0)}",
                "text": body[:200],
                "boundary": "只证明该用户单次体验，不代表全部产品",
            })
        if len(quotes) >= limit:
            break
    return quotes


def build_findings(reviews: list[dict], stats: dict, asin: str = "", product_name: str = "") -> dict:
    """构建完整的 analysis_findings.json"""
    total = stats["total"]
    negative_sentiments = ["不推荐", "强烈不推荐"]
    positive_sentiments = ["强烈推荐", "推荐"]

    # 计算负面占比
    negative_count = sum(
        1 for r in reviews if r.get("sentiment") in negative_sentiments
    )

    return {
        "meta": {
            "version": "v2",
            "asin": asin,
            "product_name": product_name,
            "data_pulled": datetime.now().strftime("%Y-%m-%d"),
            "status": "PASS" if total >= 100 and negative_count >= 40 else "DEGRADED",
            "readiness": {
                "total_reviews": total,
                "tagged_reviews": stats["tagged"],
                "negative_reviews": negative_count,
                "tag_success_rate": stats["tag_success_rate"],
                "verdict": "PASS" if total >= 100 and negative_count >= 40 else "DEGRADED",
            },
            "tag_source": f"AI打标 {datetime.now().strftime('%Y-%m-%d')}",
            "next_action": "open report",
            "method": "防幻觉: 频次=全量打标CSV聚合; 原话=带review_id采样; AI不生产数字",
        },
        "degradation_note": "",
        "core_thesis": "[待AI填充]",
        "task_chain": [],
        "quadrant_2x2": {},
        "coverage_ledger": {
            "total": total,
            "tagged": stats["tagged"],
            "failed": stats["failed"],
            "by_star": stats["by_star"],
            "sentiment_split": stats["sentiment_split"],
            "gaps": [],
        },
        "pain_themes": [],
        "selling_points": [],
        "personas": [],
        "scenes": [],
        "jtbd": [],
        "operations_visual": [],
        "product_definition": [],
        "pending_substantiation": [],
        "downstream_handoff": {
            "to_listing": "[待AI填充]",
            "to_image": "[待AI填充]",
            "to_bundle": "[待AI填充]",
        },
    }


def main():
    parser = argparse.ArgumentParser(description="从打标 CSV 导出 analysis_findings.json")
    parser.add_argument("csv", help="打标 CSV 文件路径")
    parser.add_argument("--output", "-o", default="", help="输出 JSON 路径（默认与 CSV 同目录）")
    parser.add_argument("--asin", default="", help="产品 ASIN")
    parser.add_argument("--product-name", default="", help="产品名称")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"❌ 文件不存在: {csv_path}")
        sys.exit(1)

    output_path = Path(args.output) if args.output else csv_path.parent / "analysis_findings.json"

    print(f"📥 读取: {csv_path}")
    reviews = load_tagged_csv(str(csv_path))
    print(f"   已加载 {len(reviews)} 条评论")

    stats = compute_stats(reviews)
    print(f"   有效打标: {stats['tagged']}/{stats['total']} ({stats['tag_success_rate']})")

    findings = build_findings(reviews, stats, asin=args.asin, product_name=args.product_name)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(findings, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"✅ 已导出: {output_path}")
    print(f"   文件大小: {output_path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()

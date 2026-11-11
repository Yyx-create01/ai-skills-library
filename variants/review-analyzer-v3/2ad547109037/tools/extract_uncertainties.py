#!/usr/bin/env python3
"""
extract_uncertainties.py — 从评论 CSV 中按五类信号源提取"买前不可判断"的评论行

用法:
    python tools/extract_uncertainties.py <评论CSV路径> [--output-dir <输出目录>]

输出:
    pre_purchase_uncertainty_candidates.jsonl — 匹配到的评论行（供 AI 精读）
    pre_purchase_uncertainty_summary.json — 各类信号统计
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

# Windows console encoding workaround
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


# ==================== 五类信号源配置 ====================

SIGNAL_PATTERNS = {
    "explicit_assumption": {
        "label": "信号① 用户直接说'我以为'",
        "keywords": [
            r"\bthought\b", r"\bassumed\b", r"\bexpected\b",
            r"\bshould have\b", r"\bwish I (had|would have)\b",
            r"\bdidn'?t realize\b", r"\bfigured\b",
            r"\bturns out\b", r"\bnot what I\b",
        ],
        "star_range": None,  # 不限星级
    },
    "post_purchase_discovery": {
        "label": "信号② 买后才发现",
        "keywords": [
            r"\bafter us(ing|ed)\b", r"\btried to\b",
            r"\bwhen I (tried|used|went|crimped|installed|connected)\b",
            r"\bonce (I|you|they)\b", r"\bturns out\b",
            r"\bended up\b", r"\bfound (that|out)\b",
        ],
        "star_range": "1-3",  # 主要看中低星
    },
    "high_star_caveat": {
        "label": "信号③ 高星中的'但是'",
        "keywords": [
            r"\bbut\b", r"\bhowever\b", r"\bonly (issue|problem|downside|thing)\b",
            r"\bdownside\b", r"\bdrawback\b", r"\bwish\b",
            r"\bcould be better\b", r"\bwould be (nice|better|great) if\b",
            r"\bexcept\b", r"\bthough\b",
        ],
        "star_range": "4-5",  # 只看高星
    },
    "expert_comparison": {
        "label": "信号④ 专业对比",
        "keywords": [
            r"\bcompared to\b", r"\bvs\b", r"\bdifference\b",
            r"\breal\b", r"\bgenuine\b", r"\bauthentic\b",
            r"\bthicker\b", r"\bthinner\b", r"\bheavier\b", r"\blighter\b",
            r"\b(3M|AMP|Tyco|Klein|Gardner|Molex|Thomas|Sta.Kon)\b",
        ],
        "star_range": None,
    },
    "listing_claim_gap": {
        "label": "信号⑤ Listing宣称 vs 实际",
        "keywords": [
            r"\b(says|claims|advertised|described|stated|shows?)\b",
            r"\blisting\b", r"\bproduct page\b", r"\bphoto\b",
            r"\b(picture|image) shows?\b", r"\bthe description\b",
            r"\b(title|bullets?) says?\b", r"\bAmazon\b",
        ],
        "star_range": "1-3",
    },
}


def load_reviews(csv_path: str) -> list[dict]:
    """加载 CSV 评论"""
    import pandas as pd

    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    reviews = []
    for _, row in df.iterrows():
        r = {
            "review_id": str(row.get("review_id", row.get("customer_id", ""))),
            "title": str(row.get("title", "")),
            "body": str(row.get("body", "")),
            "rating": int(row.get("rating", 0)) if pd.notna(row.get("rating")) else 0,
            "star": f"★{int(row['rating'])}" if pd.notna(row.get("rating")) else "?",
        }
        reviews.append(r)
    return reviews


def match_signals(reviews: list[dict]) -> dict:
    """对每条评论匹配五类信号源，按 signal_type 分组"""
    hits: dict[str, list[dict]] = defaultdict(list)
    stats: dict[str, int] = defaultdict(int)

    for r in reviews:
        text = f"{r['title']} {r['body']}".lower()
        rating = r["rating"]

        for signal_type, config in SIGNAL_PATTERNS.items():
            # 检查星级范围
            star_range = config["star_range"]
            if star_range:
                parts = star_range.split("-")
                lo, hi = int(parts[0]), int(parts[1])
                if not (lo <= rating <= hi):
                    continue

            # 匹配关键词
            matched_words = []
            for kw in config["keywords"]:
                if re.search(kw, text, re.IGNORECASE):
                    matched_words.append(kw.replace(r"\b", ""))

            if matched_words:
                stats[signal_type] += 1
                hits[signal_type].append({
                    "review_id": r["review_id"],
                    "star": r["star"],
                    "rating": rating,
                    "title": r["title"],
                    "body": r["body"][:500],  # 截断长评论
                    "matched_keywords": list(set(matched_words)),
                    "signal_type": signal_type,
                })

    return dict(hits), dict(stats)


def main():
    parser = argparse.ArgumentParser(
        description="从评论 CSV 提取'买前不可判断'信号，供 AI 精读"
    )
    parser.add_argument("csv", help="评论 CSV 路径")
    parser.add_argument("--output-dir", "-o", default="", help="输出目录")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"❌ 文件不存在: {csv_path}")
        sys.exit(1)

    output_dir = Path(args.output_dir) if args.output_dir else csv_path.parent

    print(f"📥 读取: {csv_path}")
    reviews = load_reviews(str(csv_path))
    print(f"   已加载 {len(reviews)} 条评论")

    print(f"🔍 按五类信号源匹配...")
    hits, stats = match_signals(reviews)

    total_hit_rows = sum(len(v) for v in hits.values())
    print(f"   匹配到 {total_hit_rows} 条评论行 (去重前)")

    for signal_type, count in sorted(stats.items(), key=lambda x: -x[1]):
        label = SIGNAL_PATTERNS[signal_type]["label"]
        print(f"   {label}: {count} 条")

    # 输出候选评论（供 AI 精读）
    candidates_path = output_dir / "pre_purchase_uncertainty_candidates.jsonl"
    all_candidates = []
    seen_ids = set()
    for signal_type in SIGNAL_PATTERNS:
        for item in hits.get(signal_type, []):
            rid = item["review_id"]
            if rid not in seen_ids:
                seen_ids.add(rid)
                all_candidates.append(item)

    with open(candidates_path, "w", encoding="utf-8") as f:
        for c in all_candidates:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"✅ 候选文件: {candidates_path} ({len(all_candidates)} 条去重后)")

    # 输出统计摘要
    summary_path = output_dir / "pre_purchase_uncertainty_summary.json"
    summary = {
        "total_reviews": len(reviews),
        "total_candidates": len(all_candidates),
        "signals_by_type": {
            t: {"count": stats.get(t, 0), "label": SIGNAL_PATTERNS[t]["label"]}
            for t in SIGNAL_PATTERNS
        },
        "next_step": "将 pre_purchase_uncertainty_candidates.jsonl 喂给 AI，使用 pre_purchase_uncertainty.md 提示词进行精读提取",
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"✅ 统计摘要: {summary_path}")


if __name__ == "__main__":
    main()

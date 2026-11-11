"""Partition target and competitor reviews without double-counting parent reviews."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Sequence, Tuple


def review_asin(review: Dict[str, Any]) -> str:
    original = review.get("_original_data", {}) or {}
    return str(review.get("asin") or original.get("ASIN") or "").strip().upper()


def dedupe_reviews(reviews: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    output = []
    for review in reviews:
        review_id = str(review.get("review_id", "")).strip()
        body = " ".join(str(review.get("body", "")).split())
        key = (review_id, body)
        if key in seen:
            continue
        seen.add(key)
        output.append(review)
    return output


def partition_reviews(
    reviews: Sequence[Dict[str, Any]], our_asins: Iterable[str]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    target_asins = {str(asin).strip().upper() for asin in our_asins if str(asin).strip()}
    target_raw = [review for review in reviews if review_asin(review) in target_asins]
    competitor_raw = [review for review in reviews if review_asin(review) not in target_asins]

    target_unique = dedupe_reviews(target_raw)
    competitor_unique = dedupe_reviews(competitor_raw)

    review_id_asins = defaultdict(set)
    for review in target_raw:
        review_id_asins[str(review.get("review_id", "")).strip()].add(review_asin(review))

    child_raw_counts = Counter(review_asin(review) for review in target_raw)
    child_unique_ids = defaultdict(set)
    for review in target_raw:
        child_unique_ids[review_asin(review)].add(str(review.get("review_id", "")).strip())

    shared_ids = {
        review_id: sorted(asins)
        for review_id, asins in review_id_asins.items()
        if review_id and len(asins) > 1
    }
    scope = {
        "our_asins": sorted(target_asins),
        "all_raw_rows": len(reviews),
        "target_raw_rows": len(target_raw),
        "target_unique_reviews": len(target_unique),
        "target_duplicate_rows_removed": len(target_raw) - len(target_unique),
        "competitor_raw_rows": len(competitor_raw),
        "competitor_unique_reviews": len(competitor_unique),
        "child_raw_counts": dict(child_raw_counts),
        "child_unique_review_id_counts": {
            asin: len(child_unique_ids.get(asin, set())) for asin in sorted(target_asins)
        },
        "shared_target_review_id_count": len(shared_ids),
        "shared_target_review_ids": shared_ids,
        "boundary": (
            "Target diagnostics use deduplicated target reviews only. Competitor reviews "
            "remain a separate reference layer and do not change target frequencies."
        ),
    }
    return target_unique, competitor_unique, scope


def compact_competitor_reference(stats: Dict[str, Any]) -> Dict[str, Any]:
    dimensions = stats.get("dimensional_stats", {})
    keys = [
        "情感_总体评价", "功能_满意度", "质量_材质", "质量_做工",
        "质量_耐用性", "体验_易用性", "体验_价格感知", "任务_任务完成度",
    ]
    return {
        "review_count": stats.get("total", 0),
        "average_rating": stats.get("avg_rating", 0),
        "star_distribution": stats.get("star_distribution", {}),
        "selected_dimensions": {
            key: dimensions.get(key, {}) for key in keys if dimensions.get(key)
        },
        "boundary": (
            "Reference-only category evidence. Do not attribute these counts or failure "
            "rates to the target product."
        ),
    }

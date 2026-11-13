"""Deterministic usage-scene and scene-to-pain cross analysis."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Tuple


_NOISE_VALUES = {
    "", "其他", "其他场景", "不明", "未知", "未提及", "无", "none",
    "unknown", "not evidenced", "n/a", "nan",
}

_PLACEHOLDER_PATTERNS = (
    "未提及", "未说明", "未明确", "无具体", "不明确", "unknown",
    "not mentioned", "not specified", "no specific",
)

_SCENE_GROUP_RULES = (
    ("船舶与海事接线", ("船", "marine", "boat", "yacht")),
    ("汽车/拖车/摩托电气维修", (
        "汽车", "车辆", "车库", "拖车", "摩托", "房车", "卡车", "atv",
        "automotive", "vehicle", "car ", "truck", "trailer", "motorcycle", "rv ",
    )),
    ("家用电器与家庭电气", (
        "家用", "家庭", "家电", "烘干机", "洗碗机", "烤箱", "空调", "冰箱",
        "household", "home wiring", "appliance", "dryer", "dishwasher", "oven",
    )),
    ("音响与扬声器接线", (
        "音响", "扬声器", "喇叭", "功放", "speaker", "stereo", "audio", "amplifier",
    )),
    ("电池/太阳能/电源连接", (
        "电池", "蓄电池", "太阳能", "逆变器", "电源", "battery", "solar", "inverter",
        "power supply",
    )),
    ("工业设备与控制柜布线", (
        "工业", "控制柜", "配电柜", "机器", "设备布线", "industrial", "control panel",
        "machine wiring", "equipment wiring",
    )),
    ("DIY电子与原型项目", (
        "diy", "电子项目", "原型", "爱好", "手工", "prototype", "electronics project",
        "hobby",
    )),
    ("户外/潮湿环境接线", (
        "户外", "潮湿", "防水", "室外", "outdoor", "wet", "waterproof",
    )),
    ("备件补充与分类收纳", (
        "备件", "补充", "收纳", "分类", "整理盒", "assortment", "organizer", "restock",
        "spare parts",
    )),
    ("通用电气接线与端子压接", (
        "接线", "压接", "端子", "导线", "电线", "线缆", "wiring", "crimp", "terminal",
        "connector", "electrical connection",
    )),
)

_PAIN_RULES = {
    "功能_满意度": {
        "低于预期": ("功能未达预期", "product_use"),
    },
    "质量_材质": {
        "差": ("材质质量问题", "product_use"),
    },
    "质量_做工": {
        "粗糙": ("做工问题", "product_use"),
    },
    "质量_耐用性": {
        "易坏": ("耐用性问题", "product_use"),
    },
    "体验_舒适度": {
        "不适": ("使用不适", "product_use"),
    },
    "体验_易用性": {
        "困难": ("操作困难", "product_use"),
    },
    "体验_外观设计": {
        "不满意": ("外观设计不符合预期", "product_use"),
    },
    "体验_价格感知": {
        "偏贵": ("价格价值感不足", "value_perception"),
    },
    "任务_任务完成度": {
        "部分满足": ("核心任务仅部分完成", "task_failure"),
        "未满足": ("核心任务未完成", "task_failure"),
    },
}


def _text(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _is_meaningful(value: Any) -> bool:
    normalized = _text(value).casefold()
    return bool(normalized) and normalized not in _NOISE_VALUES and not any(
        pattern in normalized for pattern in _PLACEHOLDER_PATTERNS
    )


def _rating(review: Dict[str, Any]) -> int:
    try:
        return int(float(review.get("rating", 0) or 0))
    except (TypeError, ValueError):
        return 0


def _review_id(review: Dict[str, Any]) -> str:
    return _text(review.get("review_id") or review.get("id"))


def _review_body(review: Dict[str, Any]) -> str:
    for key in ("body", "review_body", "content", "text"):
        value = _text(review.get(key))
        if value:
            return value
    return ""


def _clean_scene_name(value: Any) -> str:
    scene = _text(value)
    scene = re.sub(r"^(scene|场景)\s*[=:：]\s*", "", scene, flags=re.IGNORECASE)
    return scene.strip(" ,，;；|/")


def _primary_scene(review: Dict[str, Any]) -> Tuple[str, str]:
    tags = review.get("tags", {}) or {}
    behavior = review.get("behavior_evidence", {}) or {}

    specific_scene = _clean_scene_name(behavior.get("scene_name"))
    if _is_meaningful(specific_scene):
        return specific_scene, "behavior_scene_name"

    raw_scene = tags.get("场景_使用场景")
    if isinstance(raw_scene, list):
        raw_scene = next((item for item in raw_scene if _is_meaningful(item)), "")
    scene = _clean_scene_name(raw_scene)
    if _is_meaningful(scene):
        return scene, "scene_tag"

    environment = _clean_scene_name(behavior.get("environment"))
    if _is_meaningful(environment):
        return environment, "behavior_environment"
    return "", "unidentified"


def _canonical_scene(review: Dict[str, Any], raw_scene: str) -> str:
    """Group near-duplicate scene wording into a stable large-corpus taxonomy."""
    tags = review.get("tags", {}) or {}
    behavior = review.get("behavior_evidence", {}) or {}
    structured_text = " ".join(filter(None, [
        raw_scene,
        _text(tags.get("场景_使用场景")),
        _text(tags.get("任务_核心任务")),
        _text(tags.get("对象_产品对象")),
        _text(behavior.get("scene_name")),
        _text(behavior.get("environment")),
        _text(behavior.get("task")),
        _text(behavior.get("action")),
    ])).casefold()
    for scene_group, keywords in _SCENE_GROUP_RULES:
        if any(keyword.casefold() in structured_text for keyword in keywords):
            return scene_group
    if _is_meaningful(raw_scene):
        return raw_scene

    # Only use raw review prose as a last-resort fallback. Product titles often
    # contain broad application terms such as "automotive marine" that should
    # not override a directly extracted scene or task.
    body_text = _review_body(review)[:800].casefold()
    for scene_group, keywords in _SCENE_GROUP_RULES:
        if any(keyword.casefold() in body_text for keyword in keywords):
            return scene_group
    return ""


def _quote(review: Dict[str, Any]) -> Dict[str, Any] | None:
    rid = _review_id(review)
    body = _review_body(review)
    if not rid or not body:
        return None
    rating = _rating(review)
    original = review.get("_original_data", {}) or {}
    asin = _text(review.get("asin") or original.get("ASIN") or original.get("asin"))
    brand = _text(review.get("brand") or original.get("品牌") or original.get("brand"))
    return {
        "id": rid,
        "star": f"★{rating}" if rating else "",
        "asin": asin,
        "brand": brand,
        "text": body[:500],
    }


def _behavior_chain(review: Dict[str, Any]) -> Dict[str, Any] | None:
    rid = _review_id(review)
    behavior = review.get("behavior_evidence", {}) or {}
    fields = {
        key: _text(behavior.get(key))
        for key in (
            "scene_name", "person", "moment", "environment", "constraint", "action",
            "task", "result", "why_chain", "evidence_quote", "confidence",
        )
        if _is_meaningful(behavior.get(key))
    }
    if not fields:
        return None
    return {"review_id": rid, **fields}


def _pain_signals(review: Dict[str, Any]) -> Iterable[Dict[str, str]]:
    tags = review.get("tags", {}) or {}
    for dimension, value_rules in _PAIN_RULES.items():
        value = _text(tags.get(dimension))
        if value not in value_rules:
            continue
        pain, scope = value_rules[value]
        detail = ""
        if dimension == "功能_满意度":
            detail = _text(tags.get("功能_具体功能"))
        elif dimension == "任务_任务完成度":
            detail = _text(tags.get("任务_核心任务"))
        yield {
            "pain": pain,
            "scope": scope,
            "dimension": dimension,
            "tag_value": value,
            "detail": detail if _is_meaningful(detail) else "",
        }

    product_object = _text(tags.get("对象_产品对象"))
    task_completion = _text(tags.get("任务_任务完成度"))
    function_satisfaction = _text(tags.get("功能_满意度"))
    if "兼容" in product_object and (
        _rating(review) <= 3
        or task_completion in {"部分满足", "未满足"}
        or function_satisfaction == "低于预期"
    ):
        yield {
            "pain": "兼容性或使用边界不匹配",
            "scope": "usage_boundary",
            "dimension": "对象_产品对象",
            "tag_value": product_object,
            "detail": _text(tags.get("任务_核心任务")),
        }


def _pct(numerator: int, denominator: int) -> float:
    return round(numerator / denominator * 100, 1) if denominator else 0.0


def analyze_scenes(
    tagged_reviews: List[Dict[str, Any]],
    min_scene_reviews: int = 3,
    group_scenes: bool | None = None,
) -> Dict[str, Any]:
    """Aggregate primary-scene shares and pain points within each scene.

    Each review contributes to at most one primary scene. Pain points are
    multi-label within that scene, so their percentages need not sum to 100%.
    """
    total_reviews = len(tagged_reviews)
    scene_rows: Dict[str, Dict[str, Any]] = {}
    canonical_scene_names: Dict[str, str] = {}
    unidentified_count = 0
    use_scene_groups = total_reviews >= 100 if group_scenes is None else bool(group_scenes)

    for index, review in enumerate(tagged_reviews):
        raw_scene, source = _primary_scene(review)
        scene = _canonical_scene(review, raw_scene) if use_scene_groups else raw_scene
        if scene and not raw_scene:
            source = "taxonomy_fallback"
        if not scene:
            unidentified_count += 1
            continue
        scene_key = scene.casefold()
        scene = canonical_scene_names.setdefault(scene_key, scene)

        if scene not in scene_rows:
            scene_rows[scene] = {
                "review_keys": set(),
                "ratings": [],
                "source_counts": Counter(),
                "scene_aliases": Counter(),
                "task_counts": Counter(),
                "task_completion": Counter(),
                "pain_review_keys": set(),
                "pains": defaultdict(lambda: {
                    "review_keys": set(),
                    "review_ids": [],
                    "quotes": [],
                    "details": Counter(),
                    "scope": "",
                    "dimensions": set(),
                    "tag_values": set(),
                    "behavior_chains": [],
                }),
                "quotes": [],
                "context_evidence": [],
            }

        row = scene_rows[scene]
        rid = _review_id(review)
        review_key = f"row_{index + 1}"
        row["review_keys"].add(review_key)
        row["source_counts"][source] += 1
        if raw_scene:
            row["scene_aliases"][raw_scene] += 1

        rating = _rating(review)
        if rating:
            row["ratings"].append(rating)

        tags = review.get("tags", {}) or {}
        behavior = review.get("behavior_evidence", {}) or {}
        task = _text(behavior.get("task")) or _text(tags.get("任务_核心任务"))
        if _is_meaningful(task):
            row["task_counts"][task] += 1
        completion = _text(tags.get("任务_任务完成度"))
        if _is_meaningful(completion):
            row["task_completion"][completion] += 1

        quote = _quote(review)
        if quote and len(row["quotes"]) < 5:
            row["quotes"].append(quote)
        chain = _behavior_chain(review)
        if chain and len(row["context_evidence"]) < 5:
            row["context_evidence"].append(chain)

        for signal in _pain_signals(review):
            row["pain_review_keys"].add(review_key)
            pain_row = row["pains"][signal["pain"]]
            pain_row["review_keys"].add(review_key)
            pain_row["scope"] = signal["scope"]
            pain_row["dimensions"].add(signal["dimension"])
            pain_row["tag_values"].add(signal["tag_value"])
            if signal["detail"]:
                pain_row["details"][signal["detail"]] += 1
            if rid and rid not in pain_row["review_ids"]:
                pain_row["review_ids"].append(rid)
            if quote and all(item["id"] != quote["id"] for item in pain_row["quotes"]):
                if len(pain_row["quotes"]) < 3:
                    pain_row["quotes"].append(quote)
            if chain and len(pain_row["behavior_chains"]) < 3:
                pain_row["behavior_chains"].append(chain)

    identified_reviews = sum(len(row["review_keys"]) for row in scene_rows.values())
    scenes: List[Dict[str, Any]] = []
    global_pain_rows: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for scene, row in scene_rows.items():
        scene_count = len(row["review_keys"])
        ratings = row["ratings"]
        positive_count = sum(1 for rating in ratings if rating >= 4)
        neutral_count = sum(1 for rating in ratings if rating == 3)
        negative_count = sum(1 for rating in ratings if rating <= 2)

        pain_points = []
        for pain, pain_row in row["pains"].items():
            pain_count = len(pain_row["review_keys"])
            item = {
                "pain": pain,
                "scope": pain_row["scope"],
                "count": pain_count,
                "share_within_scene_pct": _pct(pain_count, scene_count),
                "share_all_reviews_pct": _pct(pain_count, total_reviews),
                "dimensions": sorted(pain_row["dimensions"]),
                "tag_values": sorted(pain_row["tag_values"]),
                "top_details": [
                    {"detail": detail, "count": count}
                    for detail, count in pain_row["details"].most_common(5)
                ],
                "review_ids": pain_row["review_ids"][:10],
                "quotes": pain_row["quotes"],
                "behavior_chains": pain_row["behavior_chains"],
            }
            pain_points.append(item)
            global_pain_rows[pain].append({
                "scene": scene,
                "count": pain_count,
                "share_within_scene_pct": item["share_within_scene_pct"],
            })
        pain_points.sort(key=lambda item: (-item["count"], item["pain"]))

        top_tasks = [
            {
                "task": task,
                "count": count,
                "share_within_scene_pct": _pct(count, scene_count),
            }
            for task, count in row["task_counts"].most_common(5)
        ]

        scenes.append({
            "scene": scene,
            "review_count": scene_count,
            "share_total_reviews_pct": _pct(scene_count, total_reviews),
            "share_identified_scenes_pct": _pct(scene_count, identified_reviews),
            "sample_status": "sufficient" if scene_count >= min_scene_reviews else "low_sample",
            "average_rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
            "rated_review_count": len(ratings),
            "positive_count": positive_count,
            "positive_share_within_scene_pct": _pct(positive_count, len(ratings)),
            "neutral_count": neutral_count,
            "neutral_share_within_scene_pct": _pct(neutral_count, len(ratings)),
            "negative_count": negative_count,
            "negative_share_within_scene_pct": _pct(negative_count, len(ratings)),
            "pain_review_count": len(row["pain_review_keys"]),
            "pain_coverage_within_scene_pct": _pct(len(row["pain_review_keys"]), scene_count),
            "scene_source_counts": dict(row["source_counts"]),
            "scene_aliases": [
                {"alias": alias, "count": count}
                for alias, count in row["scene_aliases"].most_common(10)
            ],
            "task_completion": dict(row["task_completion"]),
            "top_tasks": top_tasks,
            "pain_points": pain_points,
            "quotes": row["quotes"],
            "context_evidence": row["context_evidence"],
        })

    scenes.sort(key=lambda item: (-item["review_count"], item["scene"]))
    cross_scene_pain_matrix = []
    for pain, scene_values in global_pain_rows.items():
        cross_scene_pain_matrix.append({
            "pain": pain,
            "total_scene_mentions": sum(item["count"] for item in scene_values),
            "scenes": sorted(
                scene_values,
                key=lambda item: (-item["share_within_scene_pct"], -item["count"], item["scene"]),
            ),
        })
    cross_scene_pain_matrix.sort(
        key=lambda item: (-item["total_scene_mentions"], item["pain"])
    )

    return {
        "methodology": {
            "scene_assignment": "one primary scene per review",
            "share_total_reviews_denominator": "all reviews",
            "share_identified_scenes_denominator": "reviews with an identified primary scene",
            "pain_share_denominator": "reviews assigned to that scene",
            "pain_counting": "multi-label; pain percentages within a scene may sum above 100%",
            "minimum_scene_reviews_for_deep_analysis": min_scene_reviews,
            "large_corpus_scene_grouping": use_scene_groups,
        },
        "total_reviews": total_reviews,
        "identified_scene_reviews": identified_reviews,
        "scene_coverage_pct": _pct(identified_reviews, total_reviews),
        "unidentified_scene_reviews": unidentified_count,
        "unidentified_scene_share_pct": _pct(unidentified_count, total_reviews),
        "scenes": scenes,
        "cross_scene_pain_matrix": cross_scene_pain_matrix,
    }

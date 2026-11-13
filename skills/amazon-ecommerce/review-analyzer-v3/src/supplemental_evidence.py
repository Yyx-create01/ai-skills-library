"""Load non-review Amazon reports as a separated supplemental evidence layer."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import pandas as pd


FILE_PATTERNS = {
    "basket": "购物篮分析",
    "demographics": "人口统计",
    "search_query": "搜索查询绩效",
    "search_catalog": "搜索目录绩效",
}


def _text(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return " ".join(str(value).strip().split())


def _number(value: Any) -> Optional[float]:
    if value is None or pd.isna(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _read_csv(path: Path) -> Tuple[pd.DataFrame, str]:
    last_error: Optional[Exception] = None
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            return pd.read_csv(path, encoding=encoding), encoding
        except Exception as exc:
            last_error = exc
    raise ValueError(f"Could not read supplemental CSV {path}: {last_error}")


def _discover(directory: Optional[Path], explicit: Optional[Path], token: str) -> Optional[Path]:
    if explicit:
        return explicit
    if not directory or not directory.exists():
        return None
    matches = sorted(directory.glob(f"*{token}*.csv"))
    return matches[0] if matches else None


def _filter_values(values: Optional[Iterable[str]]) -> set[str]:
    return {_text(value).casefold() for value in (values or []) if _text(value)}


def _load_basket(
    frame: pd.DataFrame,
    mode: str,
    relevant_asins: set[str],
    limit: int,
) -> Dict[str, Any]:
    if relevant_asins and "ASIN" in frame.columns:
        frame = frame[frame["ASIN"].astype(str).str.casefold().isin(relevant_asins)]

    pair_specs = [
        (1, "#1 购买组合：商品名称", "排名第1的捆绑搭配：ASIN", "排名第1的捆绑搭配：搭配占比%"),
        (2, "排名第2的捆绑搭配: 商品标题", "#2 购买组合：ASIN", "排名第2的捆绑搭配：搭配成交占比%"),
        (3, "排名第3的购买组合：商品名称", "排名第3的捆绑搭配：ASIN", "前3捆绑搭配：搭配占比%"),
    ]
    grouped: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for _, row in frame.iterrows():
        primary_asin = _text(row.get("ASIN"))
        primary_title = _text(row.get("商品名称"))
        quarter = _text(row.get("报告日期"))
        for rank, title_col, asin_col, share_col in pair_specs:
            paired_asin = _text(row.get(asin_col))
            paired_title = _text(row.get(title_col))
            if not paired_asin and not paired_title:
                continue
            key = (primary_asin.casefold(), paired_asin.casefold() or paired_title.casefold())
            item = grouped.setdefault(key, {
                "primary_asin": primary_asin,
                "primary_title": primary_title,
                "paired_asin": paired_asin,
                "paired_title": paired_title,
                "ranks": set(),
                "quarters": set(),
                "source": "basket_behavior",
                "contextual_metrics": [],
            })
            item["ranks"].add(rank)
            if quarter:
                item["quarters"].add(quarter)
            if mode == "contextual_validation":
                item["contextual_metrics"].append({
                    "quarter": quarter,
                    "primary_orders": _number(row.get("订单数")),
                    "pair_share_pct": _number(row.get(share_col)),
                    "rank": rank,
                })

    pairs = []
    for item in grouped.values():
        item["ranks"] = sorted(item["ranks"])
        item["quarters"] = sorted(item["quarters"])
        if mode != "contextual_validation":
            item.pop("contextual_metrics", None)
        pairs.append(item)
    pairs.sort(key=lambda item: (item["primary_asin"], item["paired_asin"], item["paired_title"]))
    return {
        "scope": "Observed product co-purchase relationships; not proof that items should be bundled.",
        "pairs": pairs[:limit],
        "total_pairs_before_limit": len(pairs),
        "truncated": len(pairs) > limit,
    }


def _load_demographics(
    frame: pd.DataFrame,
    mode: str,
    relevant_brands: set[str],
) -> Dict[str, Any]:
    if relevant_brands and "品牌名称" in frame.columns:
        filtered = frame[frame["品牌名称"].astype(str).str.casefold().isin(relevant_brands)]
        if not filtered.empty:
            frame = filtered

    grouped: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for _, row in frame.iterrows():
        dimension = _text(row.get("人口统计类型"))
        segment = _text(row.get("人口统计"))
        if not dimension or not segment:
            continue
        key = (dimension, segment)
        item = grouped.setdefault(key, {
            "dimension": dimension,
            "segment": segment,
            "brands": set(),
            "quarters": set(),
            "source": "brand_demographics",
            "contextual_metrics": [],
        })
        brand = _text(row.get("品牌名称"))
        quarter = _text(row.get("报告日期"))
        if brand:
            item["brands"].add(brand)
        if quarter:
            item["quarters"].add(quarter)
        if mode == "contextual_validation":
            item["contextual_metrics"].append({
                "quarter": quarter,
                "buyer_share_pct": _number(row.get("唯一身份买家：占此人口统计群体的总数的百分比")),
                "ordered_units_share_pct": _number(row.get("订购件数：该客群订单总占比%")),
            })

    segments = []
    for item in grouped.values():
        item["brands"] = sorted(item["brands"])
        item["quarters"] = sorted(item["quarters"])
        if mode != "contextual_validation":
            item.pop("contextual_metrics", None)
        segments.append(item)
    segments.sort(key=lambda item: (item["dimension"], item["segment"]))
    return {
        "scope": "Brand-level audience background only; cannot assign a demographic to a review or ASIN.",
        "segments": segments,
    }


def _load_search_queries(frame: pd.DataFrame, mode: str, limit: int) -> Dict[str, Any]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for _, row in frame.iterrows():
        term = _text(row.get("搜索查询"))
        if not term:
            continue
        key = term.casefold()
        item = grouped.setdefault(key, {
            "term": term,
            "quarters": set(),
            "source": "search_query_semantics",
            "contextual_metrics": [],
        })
        quarter = _text(row.get("报告日期"))
        if quarter:
            item["quarters"].add(quarter)
        if mode == "contextual_validation":
            item["contextual_metrics"].append({
                "quarter": quarter,
                "query_volume": _number(row.get("搜索查询量")),
                "brand_impression_share_pct": _number(row.get("曝光: 品牌曝光占比 %")),
                "brand_click_share_pct": _number(row.get("点击量：品牌点击占比 %")),
                "brand_cart_share_pct": _number(row.get("购物车添加：品牌份额 %")),
                "brand_purchase_share_pct": _number(row.get("购买次数：品牌份额 %")),
            })

    terms = []
    for item in grouped.values():
        item["quarters"] = sorted(item["quarters"])
        if mode != "contextual_validation":
            item.pop("contextual_metrics", None)
        terms.append(item)
    terms.sort(key=lambda item: item["term"].casefold())
    truncated = len(terms) > limit
    return {
        "scope": "Buyer wording and intent clues. Term presence does not establish demand or priority.",
        "terms": terms[:limit],
        "total_terms_before_limit": len(terms),
        "truncated": truncated,
        "selection_note": (
            "Terms are alphabetically capped; list order has no performance meaning."
            if truncated else
            "All unique terms are retained; alphabetical order has no performance meaning."
        ),
    }


def _load_catalog(
    frame: pd.DataFrame,
    mode: str,
    relevant_asins: set[str],
    limit: int,
) -> Dict[str, Any]:
    if relevant_asins and "ASIN" in frame.columns:
        frame = frame[frame["ASIN"].astype(str).str.casefold().isin(relevant_asins)]

    grouped: Dict[str, Dict[str, Any]] = {}
    for _, row in frame.iterrows():
        asin = _text(row.get("ASIN"))
        title = _text(row.get("ASIN 商品名称"))
        if not asin and not title:
            continue
        key = asin.casefold() or title.casefold()
        item = grouped.setdefault(key, {
            "asin": asin,
            "title": title,
            "categories": set(),
            "quarters": set(),
            "source": "search_catalog_context",
            "contextual_metrics": [],
        })
        category = _text(row.get("分类"))
        quarter = _text(row.get("报告日期"))
        if category:
            item["categories"].add(category)
        if quarter:
            item["quarters"].add(quarter)
        if mode == "contextual_validation":
            item["contextual_metrics"].append({
                "quarter": quarter,
                "impressions": _number(row.get("曝光: 曝光总量")),
                "clicks": _number(row.get("点击: 点击量")),
                "cart_adds": _number(row.get("加入购物车 : 加购数")),
                "orders": _number(row.get("下单成交：成交总量")),
                "search_sales": _number(row.get("下单成交：搜索来源销售额")),
            })

    products = []
    for item in grouped.values():
        item["categories"] = sorted(item["categories"])
        item["quarters"] = sorted(item["quarters"])
        if mode != "contextual_validation":
            item.pop("contextual_metrics", None)
        products.append(item)
    products.sort(key=lambda item: (item["asin"], item["title"]))
    return {
        "scope": "ASIN title/category context. Performance outcomes do not explain root cause.",
        "products": products[:limit],
        "total_products_before_limit": len(products),
        "truncated": len(products) > limit,
    }


def load_supplemental_evidence(
    directory: str | Path | None = None,
    basket_path: str | Path | None = None,
    demographics_path: str | Path | None = None,
    search_query_path: str | Path | None = None,
    search_catalog_path: str | Path | None = None,
    mode: str = "semantic_only",
    relevant_asins: Optional[Sequence[str]] = None,
    relevant_brands: Optional[Sequence[str]] = None,
    max_query_terms: int = 5000,
    max_basket_pairs: int = 500,
    max_catalog_products: int = 500,
) -> Dict[str, Any]:
    if mode not in {"semantic_only", "contextual_validation"}:
        raise ValueError("mode must be semantic_only or contextual_validation")

    directory_path = Path(directory) if directory else None
    explicit = {
        "basket": Path(basket_path) if basket_path else None,
        "demographics": Path(demographics_path) if demographics_path else None,
        "search_query": Path(search_query_path) if search_query_path else None,
        "search_catalog": Path(search_catalog_path) if search_catalog_path else None,
    }
    paths = {
        key: _discover(directory_path, explicit[key], token)
        for key, token in FILE_PATTERNS.items()
    }

    asins = _filter_values(relevant_asins)
    brands = _filter_values(relevant_brands)
    result: Dict[str, Any] = {
        "policy": {
            "mode": mode,
            "source_separation": "Supplemental data does not change VOC review frequencies.",
            "causal_boundary": "Outcome metrics cannot establish user root cause.",
            "priority_boundary": "No opportunity is prioritized from a metric alone.",
            "source_labels": [
                "VOC_direct_evidence", "search_query_semantics", "basket_behavior",
                "brand_demographics", "search_catalog_context", "cross_source_validation",
            ],
        },
        "sources": {},
        "basket_behavior": {"pairs": []},
        "brand_demographics": {"segments": []},
        "search_query_semantics": {"terms": []},
        "search_catalog_context": {"products": []},
    }

    for key, path in paths.items():
        if not path:
            continue
        if not path.exists():
            raise FileNotFoundError(f"Supplemental data file not found: {path}")
        frame, encoding = _read_csv(path)
        result["sources"][key] = {
            "path": str(path), "rows": len(frame), "encoding": encoding,
        }
        if key == "basket":
            result["basket_behavior"] = _load_basket(
                frame, mode, asins, max_basket_pairs
            )
        elif key == "demographics":
            result["brand_demographics"] = _load_demographics(frame, mode, brands)
        elif key == "search_query":
            result["search_query_semantics"] = _load_search_queries(
                frame, mode, max_query_terms
            )
        elif key == "search_catalog":
            result["search_catalog_context"] = _load_catalog(
                frame, mode, asins, max_catalog_products
            )
    return result


def extract_search_term_references(bundle: Dict[str, Any]) -> List[Dict[str, str]]:
    return [
        {"term": item["term"], "source": "search_query_report"}
        for item in bundle.get("search_query_semantics", {}).get("terms", [])
        if item.get("term")
    ]

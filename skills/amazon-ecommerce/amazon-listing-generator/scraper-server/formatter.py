"""
Output Formatter — ported from data-formatter.js.

Normalizes raw parser output into the frozen JSON schemas:
  - schema/search_results.schema.json  (Layer 1)
  - schema/product_detail.schema.json  (Layer 2 + 2.5 merged)

Schema Version: 1.0.0
Frozen: 2026-06-16

Reference: amazon-scraper-extension/utils/data-formatter.js (full file)
"""
import re
from datetime import datetime, timezone

SCHEMA_VERSION = "1.0.0"


# ─── Search Results ──────────────────────────────────────────────────

def build_search_results_json(keyword: str, marketplace: str, items: list[dict]) -> dict:
    """Build the search_results output object."""
    return {
        "keyword": keyword,
        "marketplace": marketplace or "amazon.com",
        "captured_at": _now_iso(),
        "items": [_normalize_search_item(item, marketplace) for item in items],
    }


def _normalize_search_item(raw: dict, marketplace: str = "amazon.com") -> dict:
    """Normalize a single search result to frozen schema."""
    return {
        "rank": raw.get("rank"),
        "asin": raw.get("asin", ""),
        "title": clean_text(raw.get("title", "")),
        "price": parse_price(raw.get("price", "")),
        "original_price": parse_price(raw.get("original_price", "")),
        "rating": raw.get("rating"),
        "review_count": raw.get("review_count", 0),
        "is_sponsored": bool(raw.get("sponsored")),
        "image_url": raw.get("image_url", ""),
        "product_url": raw.get("product_url") or build_product_url(raw.get("asin", ""), marketplace),
        "coupon": raw.get("coupon", ""),
        "is_prime": bool(raw.get("prime")),
        "is_best_seller": bool(raw.get("best_seller")),
        "is_amazon_choice": bool(raw.get("amazon_choice")),
        "category_hint": raw.get("category_hint", ""),
        "delivery_info": raw.get("delivery_info", ""),
    }


# ─── Product Detail ──────────────────────────────────────────────────

def build_product_detail_json(raw_detail: dict, raw_review: dict | None,
                               marketplace: str = "amazon.com") -> dict:
    """Build the product_detail output object (one per ASIN).
    Merges detail page + review lite data.
    """
    review = raw_review or {}

    return {
        "asin": raw_detail.get("asin", ""),
        "marketplace": marketplace or "amazon.com",
        "captured_at": _now_iso(),
        "title": clean_text(raw_detail.get("title", "")),
        "brand": raw_detail.get("brand", ""),
        "price": parse_price(raw_detail.get("price", "")),
        "original_price": parse_price(raw_detail.get("original_price", "")),
        "rating": raw_detail.get("rating"),
        "review_count": raw_detail.get("review_count", 0),
        "bullet_points": [clean_text(b) for b in raw_detail.get("bullets", []) if clean_text(b)],
        "product_details": raw_detail.get("product_details", {}),
        "technical_details": raw_detail.get("technical_details", {}),
        "images": [u for u in raw_detail.get("image_urls", []) if u],
        "a_plus": _normalize_aplus(raw_detail),
        "variations": [
            {
                "asin": v.get("asin", ""),
                "label": clean_text(v.get("label", "")),
                "is_available": v.get("available", True),
            }
            for v in raw_detail.get("variations", [])
        ],
        "bsr": raw_detail.get("bsr") or [],
        "category_path": raw_detail.get("category", []),
        "pack_quantity": raw_detail.get("pack_quantity", 1),
        "material": raw_detail.get("material", ""),
        "size": raw_detail.get("size", ""),
        "color": raw_detail.get("color", ""),
        "item_weight": raw_detail.get("item_weight", ""),
        "dimensions": raw_detail.get("dimensions", ""),
        "model_number": raw_detail.get("model_number", ""),
        "country_of_origin": raw_detail.get("country_of_origin", ""),
        "availability": raw_detail.get("availability", ""),
        "coupon": raw_detail.get("coupon", ""),
        "answered_questions": raw_detail.get("answered_questions", 0),
        "review_lite": _normalize_review_lite(review),
    }


def _normalize_aplus(raw: dict) -> dict:
    """Normalize A+ content to frozen schema."""
    text_blocks = []
    image_urls = []

    aplus_text = raw.get("aplus_text", "")
    if aplus_text:
        text_blocks = [
            b for b in re.split(r"\n{2,}|\n(?=[A-Z][a-z])", str(aplus_text))
            if clean_text(b) and len(clean_text(b)) > 5
        ]

    aplus_html = raw.get("aplus_html", "")
    if aplus_html:
        image_urls = list(set(re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', str(aplus_html), re.I)))

    return {
        "text_blocks": text_blocks,
        "html_blocks_clean": [
            b.strip() for b in re.sub(r"<(div|section|table)[^>]*>", r"\n<\1>", str(aplus_html), flags=re.I).split("\n")
            if b.strip() and len(b.strip()) > 10
        ],
        "html_blocks_raw": raw.get("aplus_html_raw", aplus_html),
        "image_urls": image_urls,
        "extraction_status": raw.get("aplus_extraction_status", "empty"),
        "extraction_notes": raw.get("aplus_extraction_notes", []),
        "noise_removed_count": raw.get("aplus_noise_removed", 0),
        "raw_block_count": raw.get("aplus_raw_block_count", 0),
        "clean_block_count": raw.get("aplus_clean_block_count", 0),
    }


def _normalize_review_lite(raw: dict) -> dict:
    """Normalize review lite to frozen schema. Handles both legacy and structured formats."""
    customers_say = raw.get("customers_say", {})
    review_keywords = raw.get("review_keywords", {})
    rating_dist = raw.get("rating_distribution", {})

    return {
        "customers_say": {
            "status": customers_say.get("status", "empty") if isinstance(customers_say, dict) else "legacy",
            "text": clean_text(customers_say.get("text", "")) if isinstance(customers_say, dict) else clean_text(str(customers_say)),
            "wait_ms": customers_say.get("wait_ms", 0) if isinstance(customers_say, dict) else 0,
        },
        "review_keywords": {
            "status": review_keywords.get("status", "empty") if isinstance(review_keywords, dict) else "legacy",
            "items": review_keywords.get("items", []) if isinstance(review_keywords, dict) else (review_keywords if isinstance(review_keywords, list) else []),
            "wait_ms": review_keywords.get("wait_ms", 0) if isinstance(review_keywords, dict) else 0,
        },
        "rating_distribution": {
            "5": int(rating_dist.get("5", 0)),
            "4": int(rating_dist.get("4", 0)),
            "3": int(rating_dist.get("3", 0)),
            "2": int(rating_dist.get("2", 0)),
            "1": int(rating_dist.get("1", 0)),
        },
        "top_reviews": [
            {
                "rating": r.get("rating"),
                "title": clean_text(r.get("title", "")),
                "body": clean_text(r.get("body", "")),
                "author": r.get("author", ""),
                "date": r.get("date", ""),
                "is_verified_purchase": bool(r.get("verified_purchase")),
                "helpful_count": r.get("helpful_count", 0),
            }
            for r in raw.get("top_reviews", [])
        ],
        "critical_reviews": [
            {
                "rating": r.get("rating"),
                "title": clean_text(r.get("title", "")),
                "body": clean_text(r.get("body", "")),
                "date": r.get("date", ""),
            }
            for r in raw.get("critical_reviews", [])
        ],
        "qa": [
            {
                "question": clean_text(q.get("question", "")),
                "answer": clean_text(q.get("answer", "")),
                "votes": q.get("votes", 0),
            }
            for q in raw.get("qa", [])
        ],
        "extraction_log": raw.get("extraction_log", []),
        "total_wait_ms": raw.get("total_wait_ms", 0),
    }


# ─── Legacy Bundle ───────────────────────────────────────────────────

def build_legacy_bundle(keyword: str, marketplace: str,
                          search_results: list[dict], detail_pages: list[dict],
                          review_lite: list[dict]) -> dict:
    """Build the legacy combined output format (backward compat)."""
    return {
        "_meta": {
            "schema_version": SCHEMA_VERSION,
            "generated_at": _now_iso(),
            "keyword": keyword,
            "marketplace": marketplace,
            "search_results_count": len(search_results),
            "detail_pages_count": len(detail_pages),
        },
        "keyword": keyword,
        "search_results": [_normalize_search_item(item, marketplace) for item in search_results],
        "detail_pages": [
            build_product_detail_json(
                d,
                next((r for r in review_lite if r.get("asin") == d.get("asin")), {}),
                marketplace,
            )
            for d in detail_pages
        ],
    }


# ─── Helpers ────────────────────────────────────────────────────────

def clean_text(text: str | None) -> str:
    """Normalize whitespace, remove zero-width spaces and NBSP."""
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\s+", " ", text)
    text = text.replace("​", "")
    text = text.replace(" ", " ")
    return text.strip()


def parse_price(price_str: str | None) -> str:
    """Strip everything except digits and decimal point from a price string."""
    if not price_str:
        return ""
    cleaned = re.sub(r"[^0-9.]", "", str(price_str))
    return cleaned if cleaned else str(price_str).strip()


def build_product_url(asin: str, marketplace: str = "amazon.com") -> str:
    """Build Amazon product detail page URL."""
    if not asin:
        return ""
    return f"https://www.{marketplace}/dp/{asin}"


def build_search_url(keyword: str, marketplace: str = "amazon.com") -> str:
    """Build Amazon search results page URL."""
    from urllib.parse import quote
    return f"https://www.{marketplace}/s?k={quote(keyword)}&ref=nb_sb_noss"


def _now_iso() -> str:
    """ISO 8601 timestamp in UTC."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

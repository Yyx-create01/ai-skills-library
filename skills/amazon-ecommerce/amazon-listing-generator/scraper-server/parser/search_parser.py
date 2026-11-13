"""
Amazon Search Results Parser — ported from dom-parser.js Layer 1.

All CSS selector chains mechanically translated 1:1.
Includes relevance scoring (scoreRelevance).

Reference: amazon-scraper-extension/utils/dom-parser.js lines 54-356, 1782-1927
"""
import re
from bs4 import BeautifulSoup, Tag

from parser.helpers import clean_text, parse_price


def extract_search_results(soup: BeautifulSoup) -> list[dict]:
    """Extract all product cards from an Amazon search results page.
    Ports extractSearchResults() exactly.
    """
    results = []

    card_selectors = [
        '[data-component-type="s-search-result"]',
        "div.s-result-item[data-asin]",
        ".s-result-item[data-asin]",
        'div[data-asin]:not([data-asin=""])',
    ]

    cards = []
    for sel in card_selectors:
        cards = soup.select(sel)
        if cards:
            break

    for index, card in enumerate(cards):
        asin_val = card.get("data-asin", "")
        if not asin_val or len(asin_val) < 10 or asin_val == "null":
            continue

        result = {
            "rank": index + 1,
            "asin": asin_val,
            "sponsored": _is_sponsored(card),
            "title": _extract_search_title(card),
            "image_url": _extract_search_image(card),
            "price": _extract_search_price(card),
            "original_price": _extract_search_original_price(card),
            "rating": _extract_search_rating(card),
            "review_count": _extract_search_review_count(card),
            "coupon": _extract_search_coupon(card),
            "prime": _has_prime(card),
            "category_hint": _extract_search_category_hint(card),
            "delivery_info": _extract_search_delivery(card),
            "badge": _extract_search_badge(card),
            "best_seller": _has_best_seller(card),
            "amazon_choice": _has_amazon_choice(card),
        }
        results.append(result)

    return results


# ─── Per-card extractors ─────────────────────────────────────────────

def _is_sponsored(card: Tag) -> bool:
    selectors = [
        ".s-label-popover-default .a-text-lowercase",
        ".puis-sponsored-label-text",
        ".s-sponsored-label-text",
        '[data-component-type="sp-sponsored-result"]',
        ".a-row .a-color-secondary",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el and re.search(r"sponsor", el.get_text(), re.I):
            return True

    parent = card.find_parent(attrs={"data-component-type": "sp-sponsored-result"})
    if parent:
        return True

    for span in card.select("span"):
        if span.get_text(strip=True).lower() == "sponsored":
            return True

    return False


def _extract_search_title(card: Tag) -> str:
    selectors = [
        "h2 a span",
        "h2 .a-link-normal span",
        ".a-size-medium.a-color-base.a-text-normal",
        ".a-size-base-plus.a-color-base.a-text-normal",
        "h2 .a-text-normal",
        ".s-title-instructions-style",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            if len(text) > 5:
                return text
    h2 = card.select_one("h2")
    return h2.get_text(strip=True) if h2 else ""


def _extract_search_image(card: Tag) -> str:
    selectors = [
        ".s-image",
        "img.s-image",
        ".a-dynamic-image",
        'img[data-image-latency="s-product-image"]',
    ]
    for sel in selectors:
        img = card.select_one(sel)
        if img:
            return img.get("src") or img.get("data-src") or ""
    return ""


def _extract_search_price(card: Tag) -> str:
    selectors = [
        ".a-price .a-offscreen",
        ".a-price[data-a-price] .a-offscreen",
        ".a-price-amount",
        ".a-color-base .a-price .a-offscreen",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            if re.match(r"^\$?\d", text):
                return parse_price(text)

    price_block = card.select_one(".a-price")
    if price_block:
        whole = price_block.select_one(".a-price-whole")
        fraction = price_block.select_one(".a-price-fraction")
        if whole:
            price = whole.get_text(strip=True)
            if fraction:
                price += "." + fraction.get_text(strip=True)
            return price
    return ""


def _extract_search_original_price(card: Tag) -> str:
    selectors = [
        '.a-price[data-a-strike="true"] .a-offscreen',
        ".a-text-price .a-offscreen",
        "span.a-text-price .a-offscreen",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            return parse_price(el.get_text(strip=True))
    return ""


def _extract_search_rating(card: Tag) -> float | None:
    selectors = [
        ".a-icon-star-small .a-icon-alt",
        ".a-icon-star .a-icon-alt",
        ".a-icon-alt",
        'i[data-cy="reviews-ratings-slot"] .a-icon-alt',
        ".a-icon-row .a-icon-alt",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            m = re.search(r"(\d+\.?\d*)", text)
            if m:
                return float(m.group(1))

    star_icon = card.select_one('[class*="a-icon-star"]')
    if star_icon:
        label = star_icon.get("aria-label", "")
        if label:
            m = re.search(r"(\d+\.?\d*)", label)
            if m:
                return float(m.group(1))
    return None


def _extract_search_review_count(card: Tag) -> int:
    selectors = [
        ".a-size-base.s-underline-text",
        ".a-link-normal .a-size-base",
        "span.a-size-base.a-link-normal",
        '[data-cy="reviews-block"] .a-size-base',
        ".a-spacing-top-micro .a-size-base",
        ".s-csa-instrumented-wrapper .a-size-base",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            text = el.get_text(strip=True).replace(",", "")
            m = re.search(r"(\d+)", text)
            if m and int(m.group(1)) > 0:
                return int(m.group(1))
    return 0


def _extract_search_coupon(card: Tag) -> str:
    selectors = [
        ".s-coupon-highlight-color",
        ".s-coupon-unclipped",
        ".s-highlighted-coupon",
        '[class*="coupon"] .a-color-base',
        ".a-badge-text",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            text = el.get_text(strip=True)
            if text and any(k in text for k in ("%", "$", "off")):
                return text
    return ""


def _has_prime(card: Tag) -> bool:
    selectors = [
        ".a-icon-prime",
        "i.a-icon-prime",
        ".s-prime",
        '[class*="prime-icon"]',
        ".s-align-children-center .a-icon-prime",
    ]
    for sel in selectors:
        if card.select_one(sel):
            return True
    return False


def _extract_search_category_hint(card: Tag) -> str:
    selectors = [
        ".a-color-secondary .a-size-base",
        ".s-product-category",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            return el.get_text(strip=True)
    return ""


def _extract_search_delivery(card: Tag) -> str:
    selectors = [
        '[data-cy="delivery-recipe"] .a-color-base',
        ".a-text-normal.a-color-base:not(:empty)",
    ]
    for sel in selectors:
        els = card.select(sel)
        for el in els:
            text = el.get_text(strip=True)
            if re.search(r"free|delivery|ship|prime", text, re.I):
                return text

    all_els = card.select("[aria-label]")
    for el in all_els:
        label = el.get("aria-label", "")
        if re.search(r"free.*delivery|prime.*delivery", label, re.I):
            return label
    return ""


def _extract_search_badge(card: Tag) -> str:
    selectors = [
        ".a-badge .a-badge-label",
        ".a-badge-text",
        ".s-badge",
    ]
    for sel in selectors:
        el = card.select_one(sel)
        if el:
            return el.get_text(strip=True)
    return ""


def _has_best_seller(card: Tag) -> bool:
    selectors = [".a-badge-supplementary", '.a-badge[data-badge-type="bestseller"]']
    for sel in selectors:
        el = card.select_one(sel)
        if el and re.search(r"best.?seller", el.get_text(), re.I):
            return True
    return False


def _has_amazon_choice(card: Tag) -> bool:
    selectors = [".ac-badge", ".a-badge-label", '[data-a-badge-type="ac"]']
    for sel in selectors:
        el = card.select_one(sel)
        if el and re.search(r"amazon.?choice|overall.?pick", el.get_text(), re.I):
            return True
    return False


# ─── Pagination ──────────────────────────────────────────────────────

def get_next_search_page_url(soup: BeautifulSoup, marketplace: str = "amazon.com") -> str | None:
    """Ports getNextSearchPageUrl()."""
    selectors = [
        ".s-pagination-next:not(.s-pagination-disabled)",
        ".a-last a:not(.a-disabled)",
        'a[aria-label="Next page"]',
        ".a-pagination .a-last a",
    ]
    for sel in selectors:
        el = soup.select_one(sel)
        if el:
            href = el.get("href", "")
            if href:
                if href.startswith("http"):
                    return href
                return f"https://www.{marketplace}{href}"
    return None


def get_search_result_count(soup: BeautifulSoup) -> int:
    """Ports getSearchResultCount(). Parses "1-48 of over 3,000 results"."""
    text = ""
    selectors = [
        ".a-section .a-spacing-top-small span.a-color-state",
        ".a-size-medium.a-text-normal",
        ".s-desktop-toolbar .a-size-base",
        ".sg-col-14-of-20 .a-size-base",
    ]
    for sel in selectors:
        try:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(strip=True)
                break
        except Exception:
            pass

    if text:
        m = re.search(r"of\s*(?:over\s*)?([\d,]+)\s*results", text, re.I)
        if m:
            return int(m.group(1).replace(",", ""))
    return 0


# ─── Relevance Scoring ───────────────────────────────────────────────

def score_relevance(keyword: str, title: str) -> dict:
    """Score a search result title against the target keyword.
    Ports dom-parser.js scoreRelevance() exactly.

    Returns {score, pass, must_have, should_have, supporting, excluded_by, reasons}
    """
    kw = keyword.lower()
    t = title.lower()
    reasons = []

    kw_tokens = [w for w in kw.split() if len(w) > 2]
    kw_pairs = []
    for i in range(len(kw_tokens) - 1):
        kw_pairs.append(f"{kw_tokens[i]} {kw_tokens[i+1]}")

    # Must-have: core identity term match (0-50 pts)
    must_have_max = 50
    must_have_score = 0
    for token in kw_tokens:
        if token in t:
            must_have_score += must_have_max // max(len(kw_tokens), 1)
            reasons.append(f'+ core token match: "{token}"')
    for pair in kw_pairs:
        if pair in t:
            must_have_score += 10
            reasons.append(f'+ core phrase match: "{pair}"')

    # Should-have: category-specific rules (0-30 pts)
    should_have_max = 30
    should_have_score = 0
    should_rules = []

    if "spade" in kw or "connector" in kw or "terminal" in kw:
        should_rules = [
            (["spade", "quick disconnect", "male", "female"], 10, "spade identity"),
            (["nylon", "insulated", "pvc"], 8, "insulation type"),
            (["awg", "gauge", "22-10", "22-18", "16-14", "12-10", "22-16"], 6, "wire gauge"),
            (["crimp", "crimping"], 6, "crimp connection"),
        ]

    for terms, weight, label in should_rules:
        for term in terms:
            if term in t:
                should_have_score += weight
                reasons.append(f'+ should-have: {label} ("{term}")')
                break
    should_have_score = min(should_have_score, should_have_max)

    # Supporting signals (0-20 pts)
    support_max = 20
    support_score = 0
    support_terms = [
        "kit", "assortment", "piece", "pack", "set", "box",
        "automotive", "marine", "electrical", "wire", "wiring", "connect",
        "terminal", "copper", "tin", "brass", "ul listed", "rohs",
    ]
    for term in support_terms:
        if term in t:
            support_score += 3
            if support_score >= support_max:
                break
    support_score = min(support_score, support_max)
    if support_score > 0:
        reasons.append(f"+ supporting terms: {support_score}/{support_max}")

    # Hard exclusions (instant fail)
    hard_exclusions = {
        "heat shrink": "different insulation type (heat shrink ≠ nylon)",
        "flag spade": "different form factor (flag/right-angle ≠ straight spade)",
        "fork terminal": "different terminal type (fork ≠ spade)",
        "ring terminal": "different terminal type (ring ≠ spade)",
        "butt connector": "different connector type (butt ≠ spade)",
        "crimping tool": "tool, not a connector kit",
        "wire stripper": "tool, not a connector kit",
    }

    soft_exclusions = {
        "ferrule": "different connector type (ferrule ≠ spade)",
        "solder": "solder connector ≠ crimp spade",
        "bullet connector": "different connector type (bullet ≠ spade)",
        "pin connector": "different connector type (pin ≠ spade)",
        "splice": "splice connector ≠ disconnect spade",
    }

    excluded = None
    for term, reason in hard_exclusions.items():
        if term in t:
            excluded = {"term": term, "reason": reason, "confidence": "high"}
            break

    if not excluded:
        for term, reason in soft_exclusions.items():
            if term in t:
                excluded = {"term": term, "reason": reason, "confidence": "medium"}
                break

    if excluded:
        reasons.append(f'✗ EXCLUDED: "{excluded["term"]}" — {excluded["reason"]} [{excluded["confidence"]}]')

    total_score = must_have_score + should_have_score + support_score
    if excluded:
        total_score = min(total_score, 40)

    if excluded:
        passed = excluded["confidence"] == "medium" and total_score >= 40
    else:
        passed = total_score >= 40

    return {
        "score": min(total_score, 100),
        "pass": passed,
        "must_have": must_have_score,
        "should_have": should_have_score,
        "supporting": support_score,
        "excluded_by": excluded,
        "reasons": reasons,
    }

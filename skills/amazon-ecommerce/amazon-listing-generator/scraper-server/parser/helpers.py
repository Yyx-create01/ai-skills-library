"""
CSS selector helpers — ported from dom-parser.js generic helper functions.

All functions use BeautifulSoup's select_one/select methods.
Selector chains are mechanically translated 1:1 from dom-parser.js.
"""
import re
from bs4 import BeautifulSoup, Tag


def safe_text(el: Tag | BeautifulSoup | None, selector: str) -> str:
    """Query one element's textContent. Returns '' if not found."""
    if el is None:
        return ""
    found = el.select_one(selector)
    return found.get_text(strip=True) if found else ""


def safe_attr(el: Tag | BeautifulSoup | None, selector: str, attr: str) -> str:
    """Query one element's attribute value. Returns '' if not found."""
    if el is None:
        return ""
    found = el.select_one(selector)
    return (found.get(attr, "") or "").strip() if found else ""


def safe_text_all(el: Tag | BeautifulSoup | None, selector: str) -> list[str]:
    """Query all matching elements' textContent, filter empty."""
    if el is None:
        return []
    found = el.select(selector)
    return [f.get_text(strip=True) for f in found if f.get_text(strip=True)]


def first_match(soup: BeautifulSoup, *selectors: str) -> Tag | None:
    """Return first matching element across multiple selector attempts.
    Skips selectors that cause BeautifulSoup parsing errors.
    """
    for sel in selectors:
        try:
            el = soup.select_one(sel)
            if el:
                return el
        except Exception:
            # Invalid selector — skip
            pass
    return None


def text_from_selectors(soup: BeautifulSoup, selectors: list[str]) -> str:
    """Return textContent of first matching selector in the list."""
    for sel in selectors:
        try:
            el = soup.select_one(sel)
            if el and el.get_text(strip=True):
                return el.get_text(strip=True)
        except Exception:
            pass
    return ""


def clean_text(text: str | None) -> str:
    """Normalize whitespace, remove zero-width spaces and NBSP."""
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\s+", " ", text)
    text = text.replace("​", "")   # zero-width space
    text = text.replace(" ", " ")  # non-breaking space
    return text.strip()


def parse_price(price_str: str | None) -> str:
    """Strip everything except digits and decimal point from a price string."""
    if not price_str:
        return ""
    cleaned = re.sub(r"[^0-9.]", "", str(price_str))
    return cleaned if cleaned else str(price_str).strip()


def parse_price_numeric(price_str: str | None) -> float | None:
    """Parse a price string to a float, or None."""
    if not price_str:
        return None
    cleaned = re.sub(r"[^0-9.]", "", str(price_str))
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def extract_field_from_details(details: dict, field_name: str) -> str:
    """Case-insensitive key lookup in product_details dict."""
    field_lower = field_name.lower()
    for key, value in details.items():
        if field_lower in key.lower():
            return str(value)
    return ""


def build_product_url(asin: str, marketplace: str = "amazon.com") -> str:
    """Build Amazon product detail page URL."""
    if not asin:
        return ""
    return f"https://www.{marketplace}/dp/{asin}"


def build_search_url(keyword: str, marketplace: str = "amazon.com") -> str:
    """Build Amazon search results page URL."""
    from urllib.parse import quote
    return f"https://www.{marketplace}/s?k={quote(keyword)}&ref=nb_sb_noss"

#!/usr/bin/env python3
"""Fetch Amazon listing content for a single ASIN using webclaw.
Replaces the old requests-based fetch_listing.py with webclaw's
browser-fingerprint anti-detection for much higher success rates.

Usage: python fetch_listing_v2.py B0GYDQFTFD [amazon.com]
Output: JSON with title, bullet_points, price, rating, review_count,
        breadcrumb, sold_by, add_to_cart, is_promo.
"""

import json
import os
import re
import subprocess
import sys
import time
import random
from pathlib import Path

from bs4 import BeautifulSoup

# ── webclaw config ────────────────────────────────────────────────────
# Path relative to the skill directory; override with WEBCLAW_DIR env var.
_BASE_DIR = Path(__file__).resolve().parent
_WEBCLAW_DIR = Path(os.environ.get(
    "WEBCLAW_DIR",
    str(_BASE_DIR.parent.parent.parent / "webclaw-v0.6.13-x86_64-pc-windows-msvc"),
))
WEBCLAW_BIN = str(_WEBCLAW_DIR / "webclaw.exe")
WEBCLAW_TIMEOUT = int(os.environ.get("WEBCLAW_TIMEOUT", "45"))
WEBCLAW_RETRIES = int(os.environ.get("WEBCLAW_RETRIES", "3"))

# Browser profiles to rotate — safari-ios has best success vs Amazon bot detection
WEBCLAW_BROWSERS = ["safari-ios", "chrome", "firefox"]
_WEBCLAW_PROXY = os.environ.get("WEBCLAW_PROXY", "")


def fetch_page(asin: str, marketplace: str = "amazon.com") -> BeautifulSoup | None:
    """Fetch Amazon product page HTML via webclaw. Returns parsed soup or None."""
    url = f"https://www.{marketplace}/dp/{asin}"

    for attempt in range(WEBCLAW_RETRIES):
        browser = WEBCLAW_BROWSERS[attempt % len(WEBCLAW_BROWSERS)]

        cmd = [
            WEBCLAW_BIN,
            url,
            "--raw-html",
            "--timeout", str(WEBCLAW_TIMEOUT),
            "--browser", browser,
        ]
        if _WEBCLAW_PROXY:
            cmd += ["--proxy", _WEBCLAW_PROXY]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=WEBCLAW_TIMEOUT + 15,
                encoding="utf-8",
                errors="replace",
            )

            if result.returncode == 0 and result.stdout.strip():
                html = result.stdout
                # Strip surrogate characters that break lxml
                html = html.encode("utf-8", errors="surrogateescape").decode(
                    "utf-8", errors="replace"
                )
                soup = BeautifulSoup(html, "lxml")

                # CAPTCHA detection — retry with different browser
                if soup.select_one("form[action='/errors/validateCaptcha']"):
                    sys.stderr.write(
                        f"  webclaw [{browser}] attempt {attempt+1}: CAPTCHA, retrying...\n"
                    )
                    time.sleep(10 * (attempt + 1))
                    continue

                return soup

            stderr_tail = result.stderr[-200:] if result.stderr else "(no stderr)"
            sys.stderr.write(
                f"  webclaw [{browser}] attempt {attempt+1} failed (rc={result.returncode}): {stderr_tail}\n"
            )
            time.sleep(5 * (attempt + 1))

        except subprocess.TimeoutExpired:
            sys.stderr.write(
                f"  webclaw [{browser}] attempt {attempt+1} timed out\n"
            )
            time.sleep(3 * (attempt + 1))
        except FileNotFoundError:
            sys.stderr.write(f"[FATAL] webclaw binary not found at: {WEBCLAW_BIN}\n")
            return None
        except Exception as e:
            sys.stderr.write(f"  webclaw [{browser}] attempt {attempt+1} error: {e}\n")
            time.sleep(3 * (attempt + 1))

    return None


def parse_product(soup: BeautifulSoup) -> dict:
    """Extract product data from Amazon listing page BeautifulSoup.

    Returns dict with: title, price_raw, is_promo, bullet_points, add_to_cart,
    sold_by, breadcrumb, rating, review_count.
    """
    result = {
        "title": "",
        "price_raw": "",
        "is_promo": 0,
        "bullet_points": [],
        "add_to_cart": "",
        "sold_by": "",
        "breadcrumb": "",
        "rating": "",
        "review_count": "",
    }

    # 1. Title
    title_el = soup.select_one("#productTitle") or soup.select_one("#title")
    if title_el:
        result["title"] = title_el.get_text(strip=True)

    # 2. Price
    price_el = soup.select_one(".a-price .a-offscreen")
    price_whole = soup.select_one(".a-price-whole")
    price_fraction = soup.select_one(".a-price-fraction")
    if price_el:
        result["price_raw"] = price_el.get_text(strip=True)
    elif price_whole:
        frac = price_fraction.get_text(strip=True) if price_fraction else "00"
        result["price_raw"] = f"${price_whole.get_text(strip=True)}.{frac}"

    # 3. Bullet points — multiple selector fallbacks for desktop and mobile
    bullets = soup.select("#feature-bullets .a-list-item")
    if not bullets:
        bullets = soup.select("#feature-bullets li")
    if not bullets:
        bullets = soup.select('[data-feature-name="featurebullets"] .a-list-item')
    if not bullets:
        bullets = soup.select("#featurebullets_feature_div .a-list-item")
    if bullets:
        result["bullet_points"] = [b.get_text(strip=True) for b in bullets]

    # 4. Add to Cart
    atc = (
        soup.select_one("#add-to-cart-button")
        or soup.select_one('[id="submit.add-to-cart"]')
        or soup.select_one("input[name='submit.add-to-cart']")
        or soup.select_one("#buybox .a-button-inner input[type='submit']")
    )
    if atc:
        result["add_to_cart"] = atc.get("value") or atc.get("aria-label") or atc.get_text(strip=True)
    else:
        unavailable = (
            soup.select_one("#outOfStock")
            or soup.select_one("#availability span.a-declarative")
        )
        if unavailable:
            result["add_to_cart"] = "Unavailable"

    # 5. Sold By
    sold_by_el = (
        soup.select_one("#merchant-info")
        or soup.select_one("#soldByThirdParty")
        or soup.select_one("#sellerProfileTriggerId")
        or soup.select_one(".offer-merchant-id")
    )
    if sold_by_el:
        result["sold_by"] = sold_by_el.get_text(strip=True)

    # 6. Breadcrumb
    breadcrumb = (
        soup.select_one("#wayfinding-breadcrumbs_feature_div")
        or soup.select_one("#breadcrumb-container")
    )
    if breadcrumb:
        crumbs = breadcrumb.select("a, .a-breadcrumb-crumb, .a-breadcrumb-piece")
        result["breadcrumb"] = " > ".join(c.get_text(strip=True) for c in crumbs)

    # 7. Rating
    rating_el = (
        soup.select_one(".a-icon-alt")
        or soup.select_one("#acrPopover")
        or soup.select_one('[data-hook="rating-out-of-text"]')
        or soup.select_one("i[data-hook='review-star-rating'] .a-icon-alt")
    )
    if rating_el:
        m = re.search(r"[\d.]+", rating_el.get_text(strip=True))
        result["rating"] = m.group() if m else ""

    # 8. Review count
    review_el = (
        soup.select_one("#acrCustomerReviewText")
        or soup.select_one('[data-hook="total-review-count"]')
    )
    if review_el:
        m = re.search(r"[\d,]+", review_el.get_text(strip=True))
        result["review_count"] = m.group().replace(",", "") if m else ""

    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps(
            {"error": "Usage: python fetch_listing_v2.py ASIN [marketplace]"},
            ensure_ascii=False,
        ))
        sys.exit(1)

    asin = sys.argv[1]
    marketplace = sys.argv[2] if len(sys.argv) > 2 else "amazon.com"

    soup = fetch_page(asin, marketplace)
    if soup is None:
        print(json.dumps({"error": "FETCH_FAILED", "asin": asin}, ensure_ascii=False))
        sys.exit(1)

    data = parse_product(soup)
    data["asin"] = asin
    data["marketplace"] = marketplace
    print(json.dumps(data, ensure_ascii=False, indent=2))

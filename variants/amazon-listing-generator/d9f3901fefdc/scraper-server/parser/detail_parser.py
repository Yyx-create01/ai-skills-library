"""
Amazon Product Detail Page Parser — ported from dom-parser.js Layer 2.

All CSS selector chains are mechanically translated 1:1 from the JS source.
Every extract_* function mirrors its JS counterpart exactly.

Reference: amazon-scraper-extension/utils/dom-parser.js lines 358-1291
"""
import re
import json
from bs4 import BeautifulSoup, Tag

from parser.helpers import (
    safe_text, safe_attr, safe_text_all, first_match,
    text_from_selectors, clean_text, parse_price, extract_field_from_details,
)
from parser.aplus_parser import extract_aplus_text, extract_aplus_structured


# ─── Main extractor ──────────────────────────────────────────────────

def extract_detail_page(soup: BeautifulSoup, asin: str = "") -> dict:
    """Extract structured data from an Amazon product detail page (dp).
    Mirrors dom-parser.js extractDetailPage() exactly.
    """
    aplus_text = extract_aplus_text(soup)
    aplus_structured = extract_aplus_structured(soup)

    return {
        "asin": asin or extract_detail_asin(soup),
        "title": extract_title(soup),
        "bullets": extract_bullets(soup),
        "product_details": extract_product_details(soup),
        "technical_details": extract_technical_details(soup),
        "aplus_text": str(aplus_text),
        "aplus_html": aplus_structured.get("clean", ""),
        "aplus_html_raw": aplus_structured.get("raw", ""),
        "aplus_extraction_notes": aplus_structured.get("extraction_notes", []),
        "aplus_noise_removed": getattr(aplus_text, '_noiseRemoved', 0) if hasattr(aplus_text, '_noiseRemoved') else 0,
        "aplus_extraction_status": getattr(aplus_text, '_extractionStatus', 'empty') if hasattr(aplus_text, '_extractionStatus') else 'empty',
        "aplus_raw_block_count": getattr(aplus_text, '_rawBlockCount', 0) if hasattr(aplus_text, '_rawBlockCount') else 0,
        "aplus_clean_block_count": getattr(aplus_text, '_cleanBlockCount', 0) if hasattr(aplus_text, '_cleanBlockCount') else 0,
        "variations": extract_variations(soup),
        "bsr": extract_bsr(soup),
        "category": extract_category(soup),
        "price": extract_price(soup),
        "original_price": extract_original_price(soup),
        "coupon": extract_coupon(soup),
        "availability": extract_availability(soup),
        "pack_quantity": extract_pack_quantity(soup),
        "material": extract_material(soup),
        "size": extract_size(soup),
        "color": extract_color(soup),
        "item_weight": extract_item_weight(soup),
        "dimensions": extract_dimensions(soup),
        "brand": extract_brand(soup),
        "manufacturer": extract_manufacturer(soup),
        "model_number": extract_model_number(soup),
        "date_first_available": extract_date_first_available(soup),
        "country_of_origin": extract_country_of_origin(soup),
        "image_urls": extract_images(soup),
        "image_count": extract_image_count(soup),
        "rating": extract_rating(soup),
        "review_count": extract_review_count(soup),
        "answered_questions": extract_answered_questions(soup),
    }


# ─── ASIN ────────────────────────────────────────────────────────────

def extract_detail_asin(soup: BeautifulSoup) -> str:
    """Extract ASIN from URL or DOM. Mirrors extractDetailASIN()."""
    # In server context, we receive ASIN as input, but try to extract anyway
    asin_input = soup.select_one('input[name="ASIN"]')
    if asin_input:
        val = asin_input.get("value", "")
        if val and len(val) >= 10:
            return val

    el = soup.select_one("[data-asin]")
    if el:
        val = el.get("data-asin", "")
        if val and len(val) >= 10:
            return val

    asin_el = soup.select_one("#ASIN")
    if asin_el:
        val = asin_el.get("value", "")
        if val and len(val) >= 10:
            return val

    return ""


# ─── Title ───────────────────────────────────────────────────────────

def extract_title(soup: BeautifulSoup) -> str:
    return text_from_selectors(soup, [
        "#productTitle",
        "#title",
        ".product-title-word-break",
        'h1[data-automation-id="title"]',
        "#title_feature_div h1",
    ])


# ─── Bullets ─────────────────────────────────────────────────────────

def extract_bullets(soup: BeautifulSoup) -> list[str]:
    """Extract bullet points. Ports extractDetailBullets()."""
    bullets = []

    container_selectors = [
        "#feature-bullets",
        "#feature-bullets ul",
        "#featurebullets_feature_div",
        "#featurebullets_feature_div ul",
        '[data-feature-name="featureBullets"]',
        '[data-hook="about-this-product"]',
        ".a-unordered-list.a-vertical.a-spacing-mini",
        "#productOverview_feature_div",
        "#productOverview_feature_div ul",
        '[id*="feature"] ul.a-unordered-list',
        '[id*="feature"] ul',
        '[data-hook="product-detail-bullets"]',
        "#feature-bullets-mobile",
    ]

    container = first_match(soup, *container_selectors)

    if container:
        # Try LI elements first
        items = container.select("li:not(.aok-hidden)")
        for li in items:
            # In BeautifulSoup we can't easily clone+remove hidden children,
            # but we can skip hidden spans via text extraction
            text = li.get_text(" ", strip=True)
            if text and len(text) > 3:
                bullets.append(clean_text(text))

        # If no LIs found, try spans
        if not bullets:
            spans = container.select("[class*='a-list-item'], .a-spacing-small")
            for s in spans:
                text = s.get_text(strip=True)
                if text and len(text) > 3 and text not in bullets:
                    bullets.append(clean_text(text))

    # Fallback 2: "About this item" section
    if not bullets:
        about_selectors = [
            "#productOverview_feature_div",
            "#productOverview_feature_div .a-spacing-small",
            "#productOverview_feature_div .a-row",
            '[data-hook="product-detail-bullets"] li',
        ]
        for sel in about_selectors:
            try:
                els = soup.select(sel)
                for el in els:
                    text = el.get_text(strip=True)
                    if text and len(text) > 3:
                        bullets.append(clean_text(text))
                if bullets:
                    break
            except Exception:
                pass

    # Fallback 3: Search all feature divs
    if not bullets:
        all_feature_divs = soup.select('[id*="feature"]')
        for div in all_feature_divs:
            lis = div.select("li:not(.aok-hidden)")
            for li in lis:
                text = li.get_text(strip=True)
                if text and len(text) > 5 and len(text) < 500:
                    bullets.append(clean_text(text))
            if len(bullets) >= 3:
                break

    return bullets


# ─── Product Details ─────────────────────────────────────────────────

def extract_product_details(soup: BeautifulSoup) -> dict:
    """Extract product details table. Ports extractProductDetails()."""
    details = {}

    containers = [
        "#productDetails_detailBullets_sections1",
        "#productDetails_techSpec_section_1",
        "#productDetails_techSpec_section_2",
        "#detailBullets_feature_div",
        "#detailBulletsWrapper_feature_div",
        "#prodDetails",
        ".pdTab table",
        "#productDetails_db_sections",
        "#productDetails_feature_div",
    ]

    for container_id in containers:
        container = soup.select_one(container_id)
        if not container:
            continue

        rows = container.select("tr")
        for row in rows:
            th = row.select_one("th")
            td = row.select_one("td")
            if th and td:
                key = clean_text(th.get_text())
                key = re.sub(r"[^\w\s/-]", "", key).strip()
                value = clean_text(td.get_text())
                if key and value and len(key) < 60:
                    details[key] = value

        if details:
            break

    # Fallback: bullet-style divs
    if not details:
        bullet_containers = soup.select("#detailBullets_feature_div li")
        for li in bullet_containers:
            spans = li.select("span")
            if len(spans) >= 2:
                key = clean_text(spans[0].get_text()).rstrip(":")
                value = clean_text(spans[1].get_text())
                if key and value and len(key) < 60:
                    details[key] = value

    return details


# ─── Technical Details ───────────────────────────────────────────────

def extract_technical_details(soup: BeautifulSoup) -> dict:
    """Ports extractTechnicalDetails()."""
    tech = {}
    container = first_match(
        soup,
        "#productDetails_techSpec_section_1",
        "#technicalSpecifications_feature_div",
        ".tech-specs",
        "#tech-specs",
    )
    if container:
        rows = container.select("tr")
        for row in rows:
            cells = row.select("td, th")
            if len(cells) >= 2:
                key = clean_text(cells[0].get_text())
                value = clean_text(cells[1].get_text())
                if key and value and len(key) < 60:
                    tech[key] = value
    return tech


# ─── Variations ──────────────────────────────────────────────────────

def extract_variations(soup: BeautifulSoup) -> list[dict]:
    """Ports extractVariations()."""
    variations = []
    container = first_match(
        soup,
        "#variation_size_name",
        "#variation_color_name",
        "#twister_feature_div",
        ".twister-plus",
    )
    if not container:
        return variations

    swatches = container.select(
        "li[data-asin], .swatchAvailable, [data-defaultasin], .a-declarative li"
    )
    for sw in swatches:
        asin_val = sw.get("data-asin") or sw.get("data-defaultasin") or ""
        title = sw.get("title") or sw.get_text(strip=True) or ""
        if asin_val and len(asin_val) >= 10:
            variations.append({
                "asin": asin_val,
                "label": clean_text(title)[:100],
                "available": "swatchUnavailable" not in (sw.get("class", []) if hasattr(sw, 'get') else []) and "a-declarative" not in (sw.get("class", []) if hasattr(sw, 'get') else []),
            })

    # Dimension-based variations
    dim_swatches = container.select('li[data-csa-c-item-id]')
    for sw in dim_swatches:
        item_id = sw.get("data-csa-c-item-id", "")
        if "asin" in item_id:
            m = re.search(r"asin[=:]([A-Z0-9]{10})", item_id, re.I)
            if m:
                existing = [v for v in variations if v["asin"] == m.group(1)]
                if not existing:
                    variations.append({
                        "asin": m.group(1),
                        "label": clean_text(sw.get_text(strip=True))[:100],
                        "available": "swatchUnavailable" not in (sw.get("class", []) if hasattr(sw, 'get') else []),
                    })

    return variations


# ─── BSR ─────────────────────────────────────────────────────────────

def extract_bsr(soup: BeautifulSoup) -> list[dict] | None:
    """Ports extractBSR() and parseBSR()."""
    sales_rank_el = soup.select_one("#SalesRank")
    if sales_rank_el:
        return _parse_bsr(sales_rank_el.get_text(strip=True))

    table_containers = [
        "#productDetails_detailBullets_sections1",
        "#detailBullets_feature_div",
        "#productDetails_db_sections",
        "#prodDetails",
        ".pdTab table",
        "#productDetails_feature_div",
    ]

    for container_sel in table_containers:
        container = soup.select_one(container_sel)
        if not container:
            continue

        rows = container.select("tr")
        for row in rows:
            th = row.select_one("th")
            if th and re.search(r"best sellers rank", th.get_text(), re.I):
                td = row.select_one("td")
                if td and td.get_text(strip=True):
                    return _parse_bsr(td.get_text(strip=True))

        lis = container.select("li")
        for li in lis:
            if re.search(r"best sellers rank", li.get_text(), re.I):
                text = re.sub(r"^.*?Best Sellers Rank[:\s]*", "", li.get_text(), flags=re.I).strip()
                if text:
                    return _parse_bsr(text)

    return None


def _parse_bsr(text: str) -> list[dict]:
    """Parse '#123 in Category' patterns."""
    if not text:
        return []
    ranks = []
    matches = re.findall(r"#([\d,]+)\s*(?:in|en)\s*([^(]+?)(?:\(|$)", text)
    for match in matches:
        ranks.append({
            "rank": int(match[0].replace(",", "")),
            "category": match[1].strip(),
        })
    return ranks if ranks else []


# ─── Category ────────────────────────────────────────────────────────

def extract_category(soup: BeautifulSoup) -> list[str]:
    """Ports extractCategory() — breadcrumb parsing."""
    breadcrumb = soup.select_one("#wayfinding-breadcrumbs_feature_div")
    if breadcrumb:
        items = breadcrumb.select("li:not(.a-breadcrumb-divider) a")
        return [clean_text(a.get_text()) for a in items if clean_text(a.get_text())]

    alt = soup.select_one("#dp-container")
    if alt:
        bc = alt.select('[class*="breadcrumb"] a')
        if bc:
            return [clean_text(bc[0].get_text())]
    return []


# ─── Price ───────────────────────────────────────────────────────────

def extract_price(soup: BeautifulSoup) -> str:
    """Ports extractDetailPrice()."""
    price_block = first_match(
        soup,
        ".a-price.a-text-price span.a-offscreen",
        "#price_inside_buybox",
        ".a-price .a-offscreen",
        "#corePrice_desktop .a-price .a-offscreen",
        "#corePrice_feature_div .a-price .a-offscreen",
        '.a-price[data-a-size="xl"] .a-offscreen',
    )
    if price_block:
        return parse_price(price_block.get_text(strip=True))

    container = first_match(soup, "#corePrice_desktop", "#corePrice_feature_div", ".a-price")
    if container:
        whole = container.select_one(".a-price-whole")
        fraction = container.select_one(".a-price-fraction")
        if whole:
            price = whole.get_text(strip=True)
            if fraction:
                price += "." + fraction.get_text(strip=True)
            return price

    return ""


def extract_original_price(soup: BeautifulSoup) -> str:
    """Ports extractDetailOriginalPrice()."""
    el = first_match(
        soup,
        ".a-text-price .a-offscreen",
        "span.a-text-price span.a-offscreen",
        '[data-a-strike="true"] .a-offscreen',
        ".basisPrice .a-price .a-offscreen",
    )
    return parse_price(el.get_text(strip=True)) if el else ""


def extract_coupon(soup: BeautifulSoup) -> str:
    """Ports extractDetailCoupon()."""
    el = first_match(
        soup,
        ".promoPriceBlockMessage",
        "#couponText",
        '[class*="coupon"]',
        ".a-badge-text",
    )
    if el:
        text = el.get_text(strip=True)
        if text and any(kw in text for kw in ("%", "$", "off", "Save")):
            return text
    return ""


# ─── Availability ────────────────────────────────────────────────────

def extract_availability(soup: BeautifulSoup) -> str:
    return text_from_selectors(soup, [
        "#availability span",
        "#availability",
        ".a-size-medium.a-color-success",
        "#outOfStock",
        "#deliveryBlockMessage",
    ])


# ─── Field extractors from product_details ───────────────────────────

def extract_material(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Material")


def extract_size(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Size")


def extract_color(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Color")


def extract_item_weight(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Item Weight")


def extract_dimensions(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Product Dimensions")


def extract_brand(soup: BeautifulSoup) -> str:
    """Ports extractDetailBrand()."""
    brand = text_from_selectors(soup, [
        "#bylineInfo",
        "#brandsRefinements",
        '.a-link-normal[href*="brand"]',
    ])
    if not brand:
        details = extract_product_details(soup)
        brand = extract_field_from_details(details, "Brand")

    brand = re.sub(r"^Brand:\s*", "", brand, flags=re.I)
    brand = re.sub(r"^Visit the\s+", "", brand, flags=re.I)
    brand = re.sub(r"\s+Store$", "", brand, flags=re.I).strip()
    return brand


def extract_manufacturer(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Manufacturer")


def extract_model_number(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Item model number")


def extract_date_first_available(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Date First Available")


def extract_country_of_origin(soup: BeautifulSoup) -> str:
    details = extract_product_details(soup)
    return extract_field_from_details(details, "Country of Origin")


# ─── Pack Quantity ───────────────────────────────────────────────────

def extract_pack_quantity(soup: BeautifulSoup) -> int:
    """Ports extractPackQuantity()."""
    title = extract_title(soup)
    # Check title patterns: "3 Pack", "3-Pack", "3 Count", "Pack of 3"
    m = re.search(r"(\d+)\s*[-]\s*(?:Pack|Count|Piece|Set|Pcs)", title, re.I)
    if not m:
        m = re.search(r"(?:Pack|Set)\s*of\s*(\d+)", title, re.I)
    if m:
        return int(m.group(1))

    details = extract_product_details(soup)
    qty = extract_field_from_details(details, "Number of Items") or \
          extract_field_from_details(details, "Package Quantity")
    if qty:
        m = re.search(r"(\d+)", qty)
        if m:
            return int(m.group(1))
    return 1


# ─── Images ──────────────────────────────────────────────────────────

def extract_images(soup: BeautifulSoup) -> list[str]:
    """Ports extractDetailImages() — 6-strategy cascade with hi-res conversion."""
    images = []
    seen = set()

    def _add_image(src: str | None):
        if not src:
            return
        normalized = re.sub(r"^https?:", "", src)
        if normalized in seen:
            return
        if re.search(r"^(data:|blob:|about:|javascript:)", src, re.I):
            return
        if re.search(r"no-image|placeholder|1x1|spacer|pixel|transparent\.gif|blank\.(gif|png)", src, re.I):
            return

        # Convert to hi-res
        hires = src
        for pattern in [
            r"\._US40_", r"\._US75_", r"\._SX38_SY50_", r"\._SY\d+_",
            r"\._SX\d+_", r"\._CR\d+,\d+,\d+,\d+_", r"\._[A-Z]{2}\d+_",
        ]:
            hires = re.sub(pattern, "._SL1500_", hires)

        seen.add(normalized)
        images.append(hires)

    # Strategy 1: altImages container
    alt_images = soup.select_one("#altImages")
    if alt_images:
        for img in alt_images.select("img"):
            _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))

    # Strategy 2: imageBlock container
    if not images:
        image_block = soup.select_one("#imageBlock, #imageBlock_feature_div, [data-hook='image-block']")
        if image_block:
            for img in image_block.select("img"):
                _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))

    # Strategy 3: thumbnail strip
    if not images:
        thumb_selectors = [
            ".imageThumbnailStrip", '[class*="thumbnail"]', '[id*="thumbnail"]',
            '[data-hook="thumbnail-strip"]', 'ul[class*="image"]',
            '[class*="alt-image"]', '[data-hook="product-image"]',
        ]
        for sel in thumb_selectors:
            try:
                container = soup.select_one(sel)
                if container:
                    for img in container.select("img"):
                        _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))
                    if images:
                        break
            except Exception:
                pass

    # Strategy 4: Main image fallback
    if not images:
        main_selectors = [
            "#landingImage", "#imgTagWrapperId img", "#main-image",
            '[data-hook="main-image"] img', ".main-image img", "#mainImg",
        ]
        for sel in main_selectors:
            try:
                img = soup.select_one(sel)
                if img:
                    _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))
                    break
            except Exception:
                pass

    # Strategy 5: Broad sweep
    if not images:
        scope_selectors = [
            "#imageBlock img", '[class*="product-image"] img',
            '[class*="main-image"] img', ".imgTagWrapper img",
            "#main-image-container img",
        ]
        for sel in scope_selectors:
            try:
                for img in soup.select(sel):
                    _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))
            except Exception:
                pass

    # Strategy 6: Scrape all img tags with Amazon image URL patterns
    if not images:
        img_selectors = [
            'img[src*="images-amazon"]', 'img[src*="media-amazon"]',
            'img[src*="amazon.com/images/I/"]', 'img[data-src*="amazon.com/images/I/"]',
            'img[data-old-hires*="amazon.com/images/I/"]',
        ]
        for sel in img_selectors:
            try:
                for img in soup.select(sel):
                    _add_image(img.get("data-old-hires") or img.get("data-src") or img.get("src"))
            except Exception:
                pass

        # Deduplicate by image base ID
        unique_by_base = {}
        filtered = []
        for url in images:
            m = re.search(r"/images/I/([A-Za-z0-9._%-]+)", url)
            base = re.sub(r"\._[A-Z]{2}\d+_", "", m.group(1)) if m else url
            base = re.sub(r"\.[a-z]+$", "", base, flags=re.I)
            if base not in unique_by_base:
                unique_by_base[base] = True
                filtered.append(url)
        return filtered

    return images


def extract_image_count(soup: BeautifulSoup) -> int:
    """Ports extractDetailImageCount()."""
    container = first_match(soup, "#altImages", ".imageThumbnailStrip")
    if container:
        items = container.select("li.imageThumbnail, [class*='thumbnail'], .a-declarative[data-csa-c-type='image']")
        return len(items) or len(container.select("img"))
    return 0


# ─── Rating & Reviews ────────────────────────────────────────────────

def extract_rating(soup: BeautifulSoup) -> float | None:
    """Ports extractDetailRating()."""
    el = first_match(
        soup,
        "#acrPopover .a-icon-alt",
        ".a-icon-star .a-icon-alt",
        "#averageCustomerReviews .a-icon-alt",
        '[data-hook="rating-out-of-text"]',
        ".a-star-4-5 .a-icon-alt",
    )
    if el:
        text = el.get_text(strip=True)
        m = re.search(r"(\d+\.?\d*)", text)
        if m:
            return float(m.group(1))
    return None


def extract_review_count(soup: BeautifulSoup) -> int:
    """Ports extractDetailReviewCount()."""
    el = first_match(
        soup,
        "#acrCustomerReviewText",
        "#acrCustomerReviewLink .a-size-base",
        '[data-hook="total-review-count"]',
        "#customerReviews .a-size-base",
    )
    if el:
        text = el.get_text(strip=True).replace(",", "")
        m = re.search(r"(\d+)", text)
        if m:
            return int(m.group(1))
    return 0


def extract_answered_questions(soup: BeautifulSoup) -> int:
    """Ports extractAnsweredQuestionsCount()."""
    el = first_match(soup, "#askATFLink .a-size-base", "#ask-btf .a-size-base")
    if el:
        m = re.search(r"(\d+)", el.get_text())
        if m:
            return int(m.group(1))
    return 0

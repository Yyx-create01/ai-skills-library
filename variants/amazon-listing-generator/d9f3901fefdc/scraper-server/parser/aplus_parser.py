"""
A+ Content Parser — ported from dom-parser.js extractAPlusText() and extractAPlusStructured().

5-layer extraction pipeline:
  1. Remove non-content elements (style, script, svg, canvas, etc.)
  2. Extract text from structured A+ modules (headings, paragraphs, list items)
  3. Fallback: full textContent split on sentence boundaries
  4. CSS noise filtering via regex patterns + heuristics
  5. Deduplicate near-identical blocks

Reference: amazon-scraper-extension/utils/dom-parser.js lines 607-871
"""
import re
from bs4 import BeautifulSoup, Tag

from parser.helpers import first_match


def extract_aplus_text(soup: BeautifulSoup) -> str:
    """Extract A+ content text with full noise-filtering pipeline.
    Returns a string with metadata attached as attributes.
    """
    container = first_match(
        soup,
        "#aplus_feature_div",
        "#aplus",
        "#aplusBrandStory_feature_div",
        ".aplus-v2",
        '[cel_widget_id="aplus"]',
        ".premium-aplus-module-2",
    )
    if not container:
        result = ""
        _attach_meta(result, 0, "empty", 0, 0)
        return result

    noise_removed = 0
    raw_blocks = []

    # ── Layer 1: collect text blocks from A+ modules ──
    aplus_modules = container.select(
        ".aplus-module, "
        '[class*="apm-brand-story-card"], '
        '[class*="aplus-content-wrapper"], '
        ".aplus-module-wrapper, "
        '[class*="premium-aplus-module"], '
        ".aplus-v2 .a-section, "
        '[data-cel-widget*="aplus"]'
    )

    if aplus_modules:
        for mod in aplus_modules:
            headings = mod.select("h1, h2, h3, h4, h5, h6, .aplus-h1, .aplus-h2, .aplus-h3")
            for h in headings:
                text = h.get_text(strip=True)
                if text and len(text) > 2:
                    raw_blocks.append(text)

            paragraphs = mod.select(
                'p, [class*="apm-brand-story-text"], '
                '[class*="aplus-module-2-description"], '
                '[class*="aplus-module-2-topic"], '
                ".aplus-p, .aplus-paragraph, "
                ".a-spacing-base, .premium-intro-background"
            )
            for p in paragraphs:
                text = p.get_text(strip=True)
                if text and len(text) > 4:
                    raw_blocks.append(text)

            list_items = mod.select("li:not(.aok-hidden), .aplus-list-item")
            for li in list_items:
                text = li.get_text(strip=True)
                if text and len(text) > 4:
                    raw_blocks.append(text)

    # ── Layer 2: Fallback — full textContent of container ──
    if not raw_blocks:
        full_text = re.sub(r"\s+", " ", container.get_text()).strip()
        if len(full_text) > 20:
            sentences = re.split(r"(?<=[.!?])\s+", full_text)
            for s in sentences:
                trimmed = s.strip()
                if len(trimmed) > 5:
                    raw_blocks.append(trimmed)

    # ── Layer 3: CSS noise filtering ──
    css_patterns = [
        re.compile(r"^\s*(display|font-size|font-weight|font-family|margin|padding|color|background|border|width|height|position|top|left|right|bottom|z-index|overflow|opacity|transform|transition|animation|box-shadow|text-align|line-height|letter-spacing|white-space|flex|grid|gap)\s*:\s*[^;]+;?\s*$", re.I),
        re.compile(r"^\s*@(media|import|keyframes|supports|font-face|charset)\b", re.I),
        re.compile(r"^\s*\.[a-zA-Z0-9_-]+\s*\{?"),
        re.compile(r"^\s*#?[a-zA-Z]+\s*\{"),
        re.compile(r"^\s*[0-9.]+(px|em|rem|%|vh|vw|pt|cm|mm)\s*!?(important)?\s*;?\s*$", re.I),
        re.compile(r"^\s*[{}();]\s*$"),
        re.compile(r"^\s*\{[^}]*\}\s*$"),
    ]

    blocks = []
    css_filtered = 0

    for raw in raw_blocks:
        is_noise = False

        for pattern in css_patterns:
            if pattern.search(raw):
                is_noise = True
                break

        if not is_noise:
            lower_raw = raw.lower()

            # CSS token count vs word count heuristic
            css_token_count = len(re.findall(r"[.:;{}#@]|px|em|rem|vh|vw|\d+%", lower_raw))
            words = re.findall(r"[a-zA-Z]{3,}", raw)
            word_count = len(words)
            if css_token_count > word_count + 2 and word_count < 4:
                is_noise = True

            # Pure CSS selector line
            if re.match(r"^[a-zA-Z0-9_.\-#\s>+~[\]]+$", raw) and not re.search(r"\s{2,}", raw) and word_count < 5:
                is_noise = True

            # Inline style fragment
            if re.search(r"\bstyle\s*=\s*[\"'][^\"']+[\"']", raw, re.I):
                is_noise = True

            # Pure number or measurement
            if re.match(r"^\s*\d+(\.\d+)?\s*(px|em|rem|%)?\s*$", raw):
                is_noise = True

        if is_noise:
            css_filtered += 1
        else:
            cleaned = re.sub(r"\s+", " ", raw).strip()
            cleaned = re.sub(r"&[a-z]+;", "", cleaned, flags=re.I)
            cleaned = re.sub(r"\b[a-z-]+:\s*[^;]+;", "", cleaned, flags=re.I)
            if len(cleaned) > 5:
                blocks.append(cleaned)

    noise_removed = css_filtered

    # ── Layer 4: Deduplicate near-identical blocks ──
    deduped = []
    seen = set()
    for block in blocks:
        normalized = re.sub(r"[^a-z0-9]", "", block.lower())
        if len(normalized) < 4:
            continue
        is_dup = False
        for key in seen:
            if key in normalized or normalized in key:
                is_dup = True
                noise_removed += 1
                break
        if not is_dup:
            seen.add(normalized)
            deduped.append(block)

    result = "\n\n".join(deduped)
    extraction_status = "success" if result else ("partial" if raw_blocks else "empty")
    _attach_meta(result, noise_removed, extraction_status, len(raw_blocks), len(deduped))
    return result


def _attach_meta(obj, noise_removed, status, raw_count, clean_count):
    """Attach extraction metadata as object attributes."""
    obj._noiseRemoved = noise_removed
    obj._extractionStatus = status
    obj._rawBlockCount = raw_count
    obj._cleanBlockCount = clean_count


def extract_aplus_structured(soup: BeautifulSoup) -> dict:
    """Extract A+ HTML in raw and clean forms. Ports extractAPlusStructured()."""
    container = first_match(
        soup,
        "#aplus_feature_div",
        "#aplus",
        "#aplusBrandStory_feature_div",
        ".aplus-v2",
        '[cel_widget_id="aplus"]',
    )
    if not container:
        return {"raw": "", "clean": "", "extraction_notes": ["A+ container not found"]}

    notes = []

    # Raw HTML
    raw_html = str(container)
    notes.append("raw: full container HTML for debug/regression")

    # Clean HTML — strip dangerous inline styles, keep only layout-safe ones
    def _strip_styles(match):
        style_str = match.group(0)
        kept = re.findall(r"(width|height|display|flex|grid|gap|text-align)\s*:[^;\"]+", style_str, re.I)
        if kept:
            return ' style="' + "; ".join(kept) + '"'
        return ""

    clean_html = re.sub(r'\s*style\s*=\s*["\'][^"\']*["\']', _strip_styles, raw_html, flags=re.I)
    clean_html = re.sub(r'\s*on\w+\s*=\s*["\'][^"\']*["\']', "", clean_html, flags=re.I)
    notes.append("clean: inline styles stripped; only width/height/display/flex/gap/text-align preserved")
    notes.append("clean: on* event handlers removed")

    return {"raw": raw_html.strip(), "clean": clean_html.strip(), "extraction_notes": notes}

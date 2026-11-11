"""
Review Lite Parser — ported from dom-parser.js Layer 2.5.

STATIC HTML LIMITATION: webclaw's --raw-html returns server-rendered HTML.
Amazon's "Customers say", "Review keywords", and embedded review cards are
JavaScript-rendered and WILL NOT be present in static HTML.

Fields reliably available:
  - rating_distribution (server-rendered in histogram table)
  - Some QA blocks (partially server-rendered)

Fields marked unavailable:
  - customers_say → status: "unavailable_from_static_html"
  - review_keywords → status: "unavailable_from_static_html"
  - top_reviews / critical_reviews → returned as empty arrays

Reference: amazon-scraper-extension/utils/dom-parser.js lines 1293-1687
"""
import re
from bs4 import BeautifulSoup

from parser.helpers import first_match, clean_text, text_from_selectors


def extract_review_lite(soup: BeautifulSoup) -> dict:
    """Extract review lite data from static HTML. Mirrors extractReviewLite()."""
    return {
        "asin": "",
        "customers_say": extract_customers_say(soup),
        "review_keywords": extract_review_keywords(soup),
        "rating_distribution": extract_rating_distribution(soup),
        "top_reviews": extract_top_reviews(soup),
        "critical_reviews": extract_critical_reviews(soup),
        "review_summary": extract_review_summary(soup),
        "qa": extract_qa(soup),
        "extraction_log": _build_extraction_log(soup),
    }


def _build_extraction_log(soup: BeautifulSoup) -> list[str]:
    """Build diagnostic log of what was and wasn't found."""
    log = ["static_html_extraction: review lite limited to server-rendered content"]
    cs_text = _try_extract_customers_say(soup)
    if not cs_text:
        log.append("customers_say: not available in static HTML (JS-rendered)")
    kw = _try_extract_keywords(soup)
    if not kw:
        log.append("review_keywords: not available in static HTML (JS-rendered)")
    reviews = _try_extract_top_reviews(soup)
    if not reviews:
        log.append("top_reviews: not available in static HTML (JS-rendered)")
    return log


# ─── Customers Say ───────────────────────────────────────────────────

def extract_customers_say(soup: BeautifulSoup) -> dict:
    """Try to extract Customers Say from static HTML.
    Returns structured {status, text, wait_ms}.
    """
    text = _try_extract_customers_say(soup)
    if text and len(text) > 15:
        return {"status": "success", "text": text, "wait_ms": 0}
    return {"status": "unavailable_from_static_html", "text": "", "wait_ms": 0}


def _try_extract_customers_say(soup: BeautifulSoup) -> str:
    """Internal: try all selectors for Customers Say text."""
    # 2026 Amazon: "Customers say" uses aui-primitive h3
    h3s = soup.select("#reviewsMedley h3, [data-hook='reviews-medley'] h3, h3.aui-primitive")
    for h3 in h3s:
        if "customers say" in h3.get_text(strip=True).lower():
            # Get parent container text
            parent = h3.find_parent("div")
            if parent:
                text = parent.get_text(" ", strip=True)
                if len(text) > 30:
                    return clean_text(text)
            # Try next sibling
            nxt = h3.find_next_sibling()
            if nxt:
                text = nxt.get_text(" ", strip=True)
                if len(text) > 15:
                    return clean_text(text)

    # Legacy fallbacks
    legacy = [
        '[data-hook="cr-summarization-widget"] .a-expander-content',
        "#cr-summary-ai-text",
        "#cr-summary-ai",
        ".cr-summarization-widget",
    ]
    for sel in legacy:
        try:
            el = soup.select_one(sel)
            if el:
                text = el.get_text(" ", strip=True)
                if text and len(text) > 15 and "loading" not in text.lower():
                    return clean_text(text)
        except Exception:
            pass
    return ""


# ─── Review Keywords ─────────────────────────────────────────────────

def extract_review_keywords(soup: BeautifulSoup) -> dict:
    """Try to extract review keywords from static HTML."""
    items = _try_extract_keywords(soup)
    if items:
        return {"status": "success", "items": items, "wait_ms": 0}
    return {"status": "unavailable_from_static_html", "items": [], "wait_ms": 0}


def _try_extract_keywords(soup: BeautifulSoup) -> list[str]:
    """Internal: try all selectors for review keywords."""
    keywords = []

    # 2026: #rh_controls_aspect_N divs
    aspects = soup.select('[id^="rh_controls_aspect_"]')
    for el in aspects:
        text = el.get_text(strip=True)
        if text and len(text) > 5:
            m = re.search(r"customers mention\s+(.+?),?\s*\d+\s*positive", text)
            if m:
                keywords.append(m.group(1).strip())

    # Legacy fallbacks
    if not keywords:
        legacy_containers = [
            '[data-hook="genome-widget"]',
            '[data-hook="cr-summarization-attributes"]',
            "#cr-summarization-attributes-list",
            ".cr-summarization-attributes",
            ".cr-lighthouse-termblock",
        ]
        for sel in legacy_containers:
            try:
                container = soup.select_one(sel)
                if container:
                    buttons = container.select("button, span[data-hook], .a-size-base")
                    for btn in buttons:
                        text = btn.get_text(strip=True)
                        if text and 2 < len(text) < 50:
                            keywords.append(text)
                    if keywords:
                        break
            except Exception:
                pass

    return list(dict.fromkeys(keywords))  # Deduplicate


# ─── Rating Distribution ─────────────────────────────────────────────

def extract_rating_distribution(soup: BeautifulSoup) -> dict:
    """Extract rating distribution. 4-strategy approach. Ports extractRatingDistribution()."""
    dist = {"5": 0, "4": 0, "3": 0, "2": 0, "1": 0}

    # Strategy 1: Rating histogram table
    table_selectors = [
        "#histogramTable",
        "#productDetails_rating-table",
        '#reviewsMedley [data-hook="cr-ratings-histogram"]',
        '#reviewsMedley [data-hook="ratings-histogram"]',
        '[data-hook="cr-ratings-explanation-expand"]',
        '[id*="histogram"]',
        '[id*="rating-table"]',
    ]

    for table_sel in table_selectors:
        try:
            table = soup.select_one(table_sel)
            if not table:
                continue

            rows = table.select("tr")
            for row in rows:
                stars_el = row.select_one(".aok-nowrap, .a-text-left, [class*='star'], a.a-link-normal")
                percent_el = row.select_one(".a-text-right, [class*='percentage']")
                if stars_el and percent_el:
                    star_match = re.search(r"(\d)\s*star", stars_el.get_text(), re.I)
                    pct_match = re.search(r"(\d+)%", percent_el.get_text())
                    if star_match and pct_match:
                        dist[str(star_match.group(1))] = int(pct_match.group(1))

            if any(v > 0 for v in dist.values()):
                break
        except Exception:
            pass

    # Strategy 2: Inline meter bars
    if all(v == 0 for v in dist.values()):
        try:
            rating_els = soup.select(
                '#reviewsMedley .a-meter, '
                '[data-hook="cr-ratings-histogram"] .a-meter, '
                ".cr-ratings-histogram .a-meter"
            )
            for i, el in enumerate(rating_els):
                style = el.get("style", "")
                m = re.search(r"width:\s*(\d+)%", style)
                if m and (5 - i) >= 1:
                    dist[str(5 - i)] = int(m.group(1))
        except Exception:
            pass

    # Strategy 3: aria-label on meter bars
    if all(v == 0 for v in dist.values()):
        try:
            bars = soup.select(
                '#histogramTable .a-meter, [data-hook="cr-ratings-histogram"] .a-meter'
            )
            for i, bar in enumerate(bars):
                aria_label = bar.get("aria-label", "")
                if aria_label:
                    m = re.search(r"(\d+)%", aria_label)
                    if m and (5 - i) >= 1:
                        dist[str(5 - i)] = int(m.group(1))
        except Exception:
            pass

    # Strategy 4: Regex on review section text
    if all(v == 0 for v in dist.values()):
        try:
            summary_el = soup.select_one('#reviewsMedley, [data-hook="reviews-medley"]')
            if summary_el:
                text = summary_el.get_text()
                for star in range(5, 0, -1):
                    m = re.search(rf"{star}\s*star[^0-9]*(\d+)%", text, re.I)
                    if m:
                        dist[str(star)] = int(m.group(1))
        except Exception:
            pass

    return dist


# ─── Top Reviews ─────────────────────────────────────────────────────

def extract_top_reviews(soup: BeautifulSoup, count: int = 8) -> list[dict]:
    """Try to extract top reviews from static HTML."""
    return _try_extract_top_reviews(soup, count)


def _try_extract_top_reviews(soup: BeautifulSoup, count: int = 8) -> list[dict]:
    """Internal: try to extract review cards."""
    reviews = []
    container_selectors = [
        '[data-hook="review"]',
        '[data-hook="reviewContainer"]',
        '[data-hook="cr-summarization-review-list"]',
        "#cm-cr-dp-review-list",
        "#cr-summarization-reviews",
        ".cr-embedded-reviews",
        '#reviewsMedley [data-hook="review"]',
        '#reviewsMedley [data-hook="reviewContainer"]',
        '[id*="customer-review"] [data-hook="review"]',
        '[data-hook*="review"]',
    ]

    cards = []
    for sel in container_selectors:
        try:
            found = soup.select(sel)
            if found:
                cards = found
                break
        except Exception:
            pass

    if not cards:
        medley = soup.select_one('#reviewsMedley, [data-hook="reviews-medley"], #customer-reviews_feature_div')
        if medley:
            cards = medley.select('[data-hook="review"], .a-section.review, div[data-hook]')

    for i, card in enumerate(cards):
        if i >= count:
            break

        rating = None
        rating_el = card.select_one(
            '[data-hook="review-star-rating"], '
            ".a-icon-star .a-icon-alt, "
            ".a-icon-alt, "
            'i[data-hook*="star"] .a-icon-alt'
        )
        if rating_el:
            text = rating_el.get_text(strip=True) or rating_el.get("aria-label", "")
            m = re.search(r"(\d+\.?\d*)", text)
            if m:
                rating = float(m.group(1))

        title_el = card.select_one(
            '[data-hook="review-title"], '
            '[data-hook="reviewTitle"], '
            ".review-title"
        )
        title = clean_text(title_el.get_text()) if title_el else ""

        body_el = card.select_one(
            '[data-hook="review-text"], '
            '[data-hook="reviewTextContainer"], '
            '[data-hook="reviewText"], '
            ".review-text"
        )
        body = clean_text(body_el.get_text())[:2000] if body_el else ""

        author_el = card.select_one(
            '[data-hook="review-by-line"], '
            ".a-profile-name"
        )
        author = clean_text(author_el.get_text()) if author_el else ""

        date_el = card.select_one(
            '[data-hook="review-date"], '
            ".review-date"
        )
        date = clean_text(date_el.get_text()) if date_el else ""
        date = re.sub(r"^Reviewed in (the )?", "", date, flags=re.I)

        verified = bool(card.select_one('[data-hook="avp-badge"], .a-verified-purchase'))

        helpful_count = 0
        help_el = card.select_one(
            '[data-hook="helpful-vote-button"], '
            '[data-hook="helpfulVoteButton"], '
            ".cr-helpful-button"
        )
        if help_el:
            m = re.search(r"(\d[\d,]*)", help_el.get_text())
            if m:
                helpful_count = int(m.group(1).replace(",", ""))

        reviews.append({
            "rating": rating,
            "title": title,
            "body": body,
            "author": author,
            "date": date,
            "verified_purchase": verified,
            "helpful_count": helpful_count,
        })

    return reviews


def extract_critical_reviews(soup: BeautifulSoup, count: int = 3) -> list[dict]:
    """Filter low-rating reviews (1-2 stars)."""
    all_reviews = extract_top_reviews(soup, count=20)
    critical = [r for r in all_reviews if r["rating"] is not None and r["rating"] <= 2]
    return [
        {"rating": r["rating"], "title": r["title"], "body": r["body"][:1500], "date": r["date"]}
        for r in critical[:count]
    ]


def extract_review_summary(soup: BeautifulSoup) -> dict:
    """Ports extractReviewSummary()."""
    from parser.detail_parser import extract_rating, extract_review_count
    return {
        "total_ratings": extract_review_count(soup),
        "global_rating": extract_rating(soup),
        "five_star_pct": 0,
        "four_star_pct": 0,
        "three_star_pct": 0,
        "two_star_pct": 0,
        "one_star_pct": 0,
    }


# ─── Q&A ─────────────────────────────────────────────────────────────

def extract_qa(soup: BeautifulSoup) -> list[dict]:
    """Ports extractQA(). May be partially available in static HTML."""
    qa_list = []

    containers = [
        "#qa_feature_div",
        "#ask-btf",
        "#askQuestion_feature_div",
        ".a-section.qa-block",
        '[data-csa-c-type="qa"]',
    ]

    container = first_match(soup, *containers)
    if not container:
        return qa_list

    qa_cards = container.select(
        ".a-section.qa-block, [data-hook='qa-block'], .aqg-qa-block, .a-spacing-base.qa-item"
    )

    for card in qa_cards:
        question_el = card.select_one(
            ".a-size-base.qa-question, [data-hook='qa-question'], .aqg-question-text, .a-text-bold"
        )
        answer_el = card.select_one(
            ".a-size-base.qa-answer, [data-hook='qa-answer'], .aqg-answer-text"
        )
        votes_el = card.select_one(
            ".a-size-small.qa-vote-count, [data-hook='qa-vote-count'], .count"
        )

        question = clean_text(question_el.get_text()) if question_el else ""
        question = re.sub(r"^Question:\s*", "", question, flags=re.I)
        answer = clean_text(answer_el.get_text()) if answer_el else ""
        answer = re.sub(r"^Answer:\s*", "", answer, flags=re.I)
        votes = 0
        if votes_el:
            m = re.search(r"(\d+)", votes_el.get_text())
            if m:
                votes = int(m.group(1))

        if question:
            qa_list.append({"question": question, "answer": answer, "votes": votes})

    # Fallback: simpler structure
    if not qa_list:
        all_qs = container.select(".a-size-base-plus, .askInlineWidget .a-size-base")
        for el in all_qs:
            text = el.get_text(strip=True)
            if text and len(text) > 5 and text.endswith("?"):
                parent = el.find_parent([".a-section", ".a-row"])
                answer_text = parent.select_one(".a-expander-content, .a-size-base") if parent else None
                qa_list.append({
                    "question": text,
                    "answer": clean_text(answer_text.get_text()) if answer_text else "",
                    "votes": 0,
                })

    return qa_list


# ─── Alexa / Rufus AI Questions ───────────────────────────────────

def extract_alexa_questions(soup) -> dict:
    """Extract Rufus/Alexa AI suggested questions from static HTML.
    
    NOTE: Rufus pills are JS-rendered and login-gated. Static HTML typically
    does NOT contain these questions. This parser will return empty results
    from webclaw. For full Alexa question data, use the Chrome Extension's
    content script extraction (dom-parser.js extractAlexaQuestions()).
    
    Returns { questions: [{question, answer?, type}], container_found, count }
    """
    questions = []

    # Strategy 1: Rufus pills in static HTML (may be present if server-rendered)
    rufus_pills = soup.select('button.rufus-pill span.rufus-font-size-base')
    for pill in rufus_pills:
        text = pill.get_text(strip=True)
        if text and len(text) > 3:
            questions.append({'question': text, 'type': 'rufus_suggested'})

    # Strategy 2: Broader Rufus pill selectors
    if not questions:
        alexa_pills = soup.select(
            'button.rufus-pill-color-alexa span.rufus-color-alexa-blue-900, '
            'button[class*="rufus-pill"] span'
        )
        for pill in alexa_pills:
            text = pill.get_text(strip=True)
            if text and len(text) > 3 and text not in ('Compare with similar', 'Show price history'):
                questions.append({'question': text, 'type': 'rufus_suggested'})

    # Strategy 3: Traditional Q&A from ask containers
    ask_container = soup.select_one('#ask-answer-container, #ask_feature_div')
    if ask_container:
        qa_items = ask_container.select(
            '[data-hook="qa-block"], .aqg-qa-block, .a-section.qa-block'
        )
        for item in qa_items:
            q_el = item.select_one('[data-hook="qa-question"], .aqg-question-text, .a-text-bold')
            a_el = item.select_one('[data-hook="qa-answer"], .aqg-answer-text')
            q = q_el.get_text(strip=True) if q_el else ''
            q = q.replace('Question:', '').strip()
            a = a_el.get_text(strip=True) if a_el else ''
            a = a.replace('Answer:', '').strip()
            if q and len(q) > 5:
                questions.append({'question': q, 'answer': a, 'type': 'qa_traditional'})

    # Strategy 4: dpx-anywhere-ask container
    if not questions:
        dpx = soup.select_one('#dpx-anywhere-ask-dp-searchSubContainerA')
        if dpx and len(dpx.get_text(strip=True)) > 10:
            for el in dpx.select('button, span, a, [class*="question"], [class*="ask"]'):
                text = el.get_text(strip=True)
                if text and len(text) > 5 and text.endswith('?'):
                    if not any(q['question'] == text for q in questions):
                        questions.append({'question': text, 'type': 'dpx_ask'})

    return {
        'questions': questions,
        'container_found': len(questions) > 0,
        'count': len(questions),
    }

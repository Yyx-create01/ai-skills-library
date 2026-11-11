#!/usr/bin/env python3
"""
scraper-server — local HTTP API wrapping webclaw for Amazon scraping.

Provides browser fingerprint rotation, proxy support, and conservative
rate limiting to avoid CAPTCHA detection.

Start: python server.py
Default: http://127.0.0.1:9401
"""
import sys
import os
import time

# Force UTF-8 on Windows
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from flask import Flask, request, jsonify

from config import SERVER_HOST, SERVER_PORT, API_KEY, validate
from webclaw_client import fetch_page, fetch_search_page
from delay_manager import delay_manager
from parser.detail_parser import extract_detail_page
from parser.review_parser import extract_review_lite, extract_alexa_questions
from parser.search_parser import extract_search_results, get_next_search_page_url, score_relevance
from formatter import build_product_detail_json, build_search_results_json

app = Flask(__name__)


# ─── Auth ────────────────────────────────────────────────────────────

def _check_auth():
    """If API_KEY is set, require Bearer token."""
    if not API_KEY:
        return True
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:] == API_KEY
    return False


# ─── Routes ──────────────────────────────────────────────────────────

@app.route("/health")
def health():
    """Server health check. Returns webclaw binary status and version."""
    try:
        import subprocess
        result = subprocess.run(
            ["webclaw.exe", "--version"],
            capture_output=True, text=True, timeout=5,
            encoding="utf-8", errors="replace",
        )
        version = result.stdout.strip() if result.returncode == 0 else "unknown"
    except Exception:
        version = "unknown"

    return jsonify({
        "status": "ok",
        "webclaw_version": version,
        "server": "scraper-server",
        "requests_this_session": delay_manager.request_count,
    })


@app.route("/status")
def status():
    """Return current server configuration."""
    from config import (
        WEBCLAW_BROWSERS, WEBCLAW_PROXY, WEBCLAW_TIMEOUT,
        REQUEST_DELAY_MIN, REQUEST_DELAY_MAX, BATCH_SIZE, BATCH_PAUSE,
    )
    return jsonify({
        "browsers": WEBCLAW_BROWSERS,
        "proxy": WEBCLAW_PROXY or "(none)",
        "timeout_s": WEBCLAW_TIMEOUT,
        "delay_range_s": f"{REQUEST_DELAY_MIN}-{REQUEST_DELAY_MAX}",
        "batch_size": BATCH_SIZE,
        "batch_pause_s": BATCH_PAUSE,
        "requests_this_session": delay_manager.request_count,
    })


@app.route("/scrape/detail", methods=["POST"])
def scrape_detail():
    """Scrape a single Amazon product detail page by ASIN.

    Request:  { "asin": "B0XXXXX", "marketplace": "amazon.com",
                "extract_review_lite": true, "extract_aplus": true }
    Response: product_detail.schema.json compatible object
    """
    if not _check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    asin = data.get("asin", "").strip()
    marketplace = data.get("marketplace", "amazon.com")
    extract_reviews = data.get("extract_review_lite", True)
    extract_aplus = data.get("extract_aplus", True)

    if not asin:
        return jsonify({"error": "asin is required"}), 400

    # Enforce delay before request
    delay_manager.pre_request()

    t0 = time.time()

    # 1. Fetch HTML via webclaw
    soup, meta = fetch_page(asin, marketplace)

    if soup is None:
        return jsonify({
            "error": "all_retries_exhausted",
            "captcha": meta.get("captcha", False),
            "retries": meta.get("retries", 0),
            "errors": meta.get("errors", []),
            "asin": asin,
        }), 503

    if meta.get("redirected"):
        return jsonify({
            "error": "redirected",
            "redirected_to": meta.get("redirected_to", ""),
            "asin": asin,
        }), 410

    parse_t0 = time.time()

    # 2. Parse detail page
    raw_detail = extract_detail_page(soup, asin)

    # 3. Parse review lite (static HTML — limited)
    raw_review = extract_review_lite(soup) if extract_reviews else {}
    
    # 3b. Parse Alexa/Rufus questions (static HTML — usually empty, JS-rendered)  
    alexa_questions = extract_alexa_questions(soup) if data.get('extract_alexa', True) else {'questions': []}

    # 4. Format to frozen schema
    result = build_product_detail_json(raw_detail, raw_review, marketplace)
    result['alexa_questions'] = alexa_questions.get('questions', [])

    parse_ms = int((time.time() - parse_t0) * 1000)

    # 5. Build warnings for review lite data
    warnings = []
    if extract_reviews:
        cs_text = raw_review.get("customers_say", {})
        if isinstance(cs_text, dict) and cs_text.get("status") == "unavailable_from_static_html":
            warnings.append("review_lite: customers_say not available in static HTML")
        kw = raw_review.get("review_keywords", {})
        if isinstance(kw, dict) and kw.get("status") == "unavailable_from_static_html":
            warnings.append("review_lite: review_keywords not available in static HTML")
        if not raw_review.get("top_reviews"):
            warnings.append("review_lite: top_reviews not available in static HTML")
    warnings.append("static_html_note: review lite limited to rating_distribution only (JS-rendered content unavailable)")

    # 6. Attach metadata
    result["_meta"] = {
        "source": "scraper-server-v1",
        "webclaw_browser": meta.get("browser", ""),
        "webclaw_duration_ms": meta.get("duration_ms", 0),
        "parse_duration_ms": parse_ms,
        "retry_count": meta.get("retries", 0),
        "captcha_detected": meta.get("captcha", False),
        "warnings": warnings,
    }

    return jsonify(result)


@app.route("/scrape/batch", methods=["POST"])
def scrape_batch():
    """Scrape multiple ASIN detail pages sequentially with enforced delays.

    Request:  { "asins": ["B0XXXXX", "B0YYYYY"], "marketplace": "amazon.com" }
    Response: array of detail page objects
    """
    if not _check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    asins = data.get("asins", [])
    marketplace = data.get("marketplace", "amazon.com")

    if not asins:
        return jsonify({"error": "asins list is required"}), 400

    results = []
    for asin in asins:
        # Enforce delay before each request
        delay_manager.pre_request()

        t0 = time.time()
        soup, meta = fetch_page(asin, marketplace)

        if soup is None:
            results.append({
                "asin": asin,
                "error": "all_retries_exhausted",
                "captcha": meta.get("captcha", False),
            })
            continue

        if meta.get("redirected"):
            results.append({
                "asin": asin,
                "error": "redirected",
                "redirected_to": meta.get("redirected_to", ""),
            })
            continue

        raw_detail = extract_detail_page(soup, asin)
        raw_review = extract_review_lite(soup)
        result = build_product_detail_json(raw_detail, raw_review, marketplace)
        result["_meta"] = {
            "source": "scraper-server-v1",
            "webclaw_browser": meta.get("browser", ""),
            "webclaw_duration_ms": meta.get("duration_ms", 0),
            "retry_count": meta.get("retries", 0),
            "captcha_detected": meta.get("captcha", False),
        }
        results.append(result)

    return jsonify(results)


@app.route("/scrape/search", methods=["POST"])
def scrape_search():
    """Scrape Amazon search results page(s) by keyword.

    Request:  { "keyword": "yoga mat", "marketplace": "amazon.com",
                "max_pages": 3, "target_count": 48 }
    Response: search_results.schema.json compatible object
    """
    if not _check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    keyword = data.get("keyword", "").strip()
    marketplace = data.get("marketplace", "amazon.com")
    max_pages = data.get("max_pages", 3)
    target_count = data.get("target_count", 48)

    if not keyword:
        return jsonify({"error": "keyword is required"}), 400

    all_results = []
    seen_asins = set()
    next_url = None

    for page in range(1, max_pages + 1):
        delay_manager.pre_request()

        soup, meta = fetch_search_page(keyword, marketplace, page)

        if soup is None:
            break

        page_results = extract_search_results(soup)

        for r in page_results:
            asin_val = r.get("asin", "")
            if asin_val and asin_val not in seen_asins:
                seen_asins.add(asin_val)
                # Score relevance
                r["_relevance"] = score_relevance(keyword, r.get("title", ""))
                all_results.append(r)

        if len(all_results) >= target_count:
            break

        # Check for next page
        next_url = get_next_search_page_url(soup, marketplace)
        if not next_url:
            break

    return jsonify(build_search_results_json(keyword, marketplace, all_results))


@app.route("/scrape/search/raw", methods=["POST"])
def scrape_search_raw():
    """Return raw search results without schema normalization (for debug)."""
    if not _check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    keyword = data.get("keyword", "").strip()
    marketplace = data.get("marketplace", "amazon.com")
    max_pages = data.get("max_pages", 3)
    target_count = data.get("target_count", 48)

    if not keyword:
        return jsonify({"error": "keyword is required"}), 400

    all_results = []
    seen_asins = set()

    for page in range(1, max_pages + 1):
        delay_manager.pre_request()

        soup, meta = fetch_search_page(keyword, marketplace, page)

        if soup is None:
            break

        page_results = extract_search_results(soup)

        for r in page_results:
            asin_val = r.get("asin", "")
            if asin_val and asin_val not in seen_asins:
                seen_asins.add(asin_val)
                r["_relevance"] = score_relevance(keyword, r.get("title", ""))
                all_results.append(r)

        if len(all_results) >= target_count:
            break

        next_url = get_next_search_page_url(soup, marketplace)
        if not next_url:
            break

    return jsonify({
        "keyword": keyword,
        "marketplace": marketplace,
        "results": all_results,
        "count": len(all_results),
    })


# ─── Reset ────────────────────────────────────────────────────────────

@app.route("/reset", methods=["POST"])
def reset_session():
    """Reset the delay manager counter (start a new scraping session)."""
    delay_manager.reset()
    return jsonify({"reset": True, "message": "Delay counter reset"})


# ─── Error Handlers ──────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "not_found"}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "internal_server_error"}), 500


# ─── Main ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  scraper-server for listing-generator")
    print("=" * 50)

    try:
        validate()
        print(f"  webclaw: OK")
    except FileNotFoundError as e:
        print(f"  [ERROR] {e}")
        sys.exit(1)

    print(f"  proxy: {'configured' if __import__('config').WEBCLAW_PROXY else '(none)'}")
    print(f"  browsers: {__import__('config').WEBCLAW_BROWSERS}")
    print(f"  delay: {__import__('config').REQUEST_DELAY_MIN}-{__import__('config').REQUEST_DELAY_MAX}s")
    print(f"  batch: {__import__('config').BATCH_SIZE} req / {__import__('config').BATCH_PAUSE}s pause")
    print(f"  listening: http://{SERVER_HOST}:{SERVER_PORT}")
    if API_KEY:
        print(f"  auth: Bearer token required")
    print("=" * 50)

    app.run(host=SERVER_HOST, port=SERVER_PORT, debug=False)

#!/usr/bin/env python3
"""Fetch Amazon listing content for a single ASIN.
Same technique as ASIN monitor — no database dependency.
Usage: python fetch_listing.py B0GYDQFTFD [amazon.com]"""

import sys, json, random, re, time
import requests
from bs4 import BeautifulSoup

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
]

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Cache-Control": "no-cache",
    "DNT": "1",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}

def fetch(asin, marketplace="amazon.com"):
    session = requests.Session()
    url = f"https://www.{marketplace}/dp/{asin}"
    headers = {**HEADERS, "User-Agent": random.choice(USER_AGENTS)}

    for attempt in range(3):
        try:
            resp = session.get(url, headers=headers, timeout=15, allow_redirects=True)
            if resp.status_code == 200 and len(resp.text) > 20000:
                soup = BeautifulSoup(resp.text, "lxml")
                return parse(soup, asin, marketplace)
            if resp.status_code in (429, 503):
                time.sleep(5 * (attempt + 1))
                continue
        except requests.RequestException:
            time.sleep(3 * (attempt + 1))
            continue
    return None

def parse(soup, asin, marketplace):
    result = {"asin": asin, "marketplace": marketplace}
    
    # Title
    title_el = soup.select_one("#productTitle")
    result["title"] = title_el.get_text(strip=True) if title_el else ""
    
    # Bullet points
    bullets = soup.select("#feature-bullets .a-list-item")
    if not bullets:
        bullets = soup.select("#feature-bullets li")
    result["bullet_points"] = [b.get_text(strip=True) for b in bullets] if bullets else []
    
    # Price
    price_el = soup.select_one(".a-price .a-offscreen")
    if price_el:
        result["price"] = price_el.get_text(strip=True)
    
    # Rating
    rating_el = soup.select_one(".a-icon-alt") or soup.select_one("#acrPopover")
    if rating_el:
        m = re.search(r"[\d.]+", rating_el.get_text(strip=True))
        result["rating"] = m.group() if m else ""
    
    # Review count
    review_el = soup.select_one("#acrCustomerReviewText")
    if review_el:
        m = re.search(r"[\d,]+", review_el.get_text(strip=True))
        result["review_count"] = m.group().replace(",", "") if m else ""
    
    # Breadcrumb
    breadcrumb = soup.select_one("#wayfinding-breadcrumbs_feature_div")
    if breadcrumb:
        crumbs = breadcrumb.select("a")
        result["breadcrumb"] = " > ".join(c.get_text(strip=True) for c in crumbs)
    
    # Sold by
    sold_by = soup.select_one("#merchant-info") or soup.select_one("#sellerProfileTriggerId")
    if sold_by:
        result["sold_by"] = sold_by.get_text(strip=True)
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: python fetch_listing.py ASIN [marketplace]"}, ensure_ascii=False))
        sys.exit(1)
    
    asin = sys.argv[1]
    marketplace = sys.argv[2] if len(sys.argv) > 2 else "amazon.com"
    
    data = fetch(asin, marketplace)
    if data:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"error": "FETCH_FAILED", "asin": asin}, ensure_ascii=False))
        sys.exit(1)

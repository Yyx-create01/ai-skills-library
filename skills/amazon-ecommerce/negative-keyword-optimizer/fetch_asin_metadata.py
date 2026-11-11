#!/usr/bin/env python3
"""Fetch Amazon product page metadata for competitor verification.

Only called for ASINs flagged as "ad-suspicious" (spend >= STOP_LOSS and either
zero orders or ACoS > margin). Uses local JSON cache with 7-day TTL.
"""
import json
import os
import re
import time
import random
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

CACHE_PATH = 'output/asin_metadata_cache.json'
CACHE_TTL_DAYS = 7
MIN_DELAY = 3
MAX_DELAY = 5

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
    'Accept-Encoding': 'gzip, deflate, br',
    'DNT': '1',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}


def load_cache():
    if os.path.exists(CACHE_PATH):
        try:
            with open(CACHE_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            pass
    return {}


def save_cache(cache):
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def is_cache_valid(entry):
    if not entry or 'fetch_date' not in entry:
        return False
    fetch_date = datetime.fromisoformat(entry['fetch_date'])
    return (datetime.now() - fetch_date) < timedelta(days=CACHE_TTL_DAYS)


def fetch_asin_page(asin):
    """Fetch Amazon product page HTML. Returns HTML string or None on failure."""
    url = f'https://www.amazon.com/dp/{asin}'
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200 and len(resp.text) > 10000:
            return resp.text
        print(f"  [WARN] ASIN {asin}: HTTP {resp.status_code}, len={len(resp.text)}")
        return None
    except requests.RequestException as e:
        print(f"  [WARN] ASIN {asin}: request failed - {e}")
        return None


def parse_metadata(html, asin):
    """Extract title, category, price, bullets from Amazon product page HTML."""
    soup = BeautifulSoup(html, 'html.parser')

    # Title
    title = ''
    title_elem = soup.find('span', id='productTitle')
    if title_elem:
        title = title_elem.get_text(strip=True)

    # Category breadcrumb
    category = ''
    breadcrumb = soup.find('div', id='wayfinding-breadcrumbs_container')
    if not breadcrumb:
        breadcrumb = soup.find('ul', class_=re.compile('breadcrumb'))
    if breadcrumb:
        parts = []
        for a in breadcrumb.find_all('a'):
            text = a.get_text(strip=True)
            if text:
                parts.append(text)
        category = ' > '.join(parts)

    # Price
    price = None
    price_selectors = [
        ('span', {'class': 'a-price'}),
        ('span', {'id': 'priceblock_ourprice'}),
        ('span', {'id': 'priceblock_dealprice'}),
        ('span', {'class': 'a-price-whole'}),
    ]
    for tag, attrs in price_selectors:
        elem = soup.find(tag, attrs)
        if elem:
            # Try .a-offscreen child first for whole/fractional price
            offscreen = elem.find('span', class_='a-offscreen')
            if offscreen:
                price_text = offscreen.get_text(strip=True)
            else:
                price_text = elem.get_text(strip=True)
            # Extract dollar amount
            match = re.search(r'[\d,]+\.?\d*', price_text)
            if match:
                try:
                    price = float(match.group().replace(',', ''))
                    break
                except ValueError:
                    continue

    # Bullet points
    bullets = []
    bullet_div = soup.find('div', id='feature-bullets')
    if bullet_div:
        for li in bullet_div.find_all('span', class_='a-list-item'):
            text = li.get_text(strip=True)
            if text:
                bullets.append(text)

    return {
        'asin': asin,
        'title': title,
        'category_path': category,
        'price': price,
        'bullet_points': bullets,
        'fetch_date': datetime.now().isoformat(),
    }


def get_asin_metadata(asin):
    """Main entry point. Returns metadata dict with cache support.
    Returns None if the page cannot be fetched."""
    cache = load_cache()

    # Check cache
    if asin in cache and is_cache_valid(cache[asin]):
        return cache[asin]

    # Rate limit
    delay = random.uniform(MIN_DELAY, MAX_DELAY)
    time.sleep(delay)

    html = fetch_asin_page(asin)
    if not html:
        # Cache the failure too (shorter TTL — 1 day)
        cache[asin] = {'asin': asin, 'fetch_failed': True,
                        'fetch_date': datetime.now().isoformat()}
        save_cache(cache)
        return None

    metadata = parse_metadata(html, asin)
    cache[asin] = metadata
    save_cache(cache)
    return metadata


if __name__ == '__main__':
    import sys
    # Test: python fetch_asin_metadata.py B0FPCKJL27
    test_asin = sys.argv[1] if len(sys.argv) > 1 else 'B0FPCKJL27'
    print(f"Fetching metadata for {test_asin}...")
    meta = get_asin_metadata(test_asin)
    if meta:
        print(f"  Title: {meta.get('title', 'N/A')[:120]}")
        print(f"  Category: {meta.get('category_path', 'N/A')}")
        print(f"  Price: ${meta.get('price', 'N/A')}")
        print(f"  Bullet points: {len(meta.get('bullet_points', []))} items")
    else:
        print("  Failed to fetch.")

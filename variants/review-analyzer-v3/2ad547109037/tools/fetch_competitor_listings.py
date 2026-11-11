#!/usr/bin/env python3
"""
抓取竞品 ASIN 的 Listing 信息，输出 JSON 供 V2 报告消费。
"""

import argparse
import io
import json
import re
import sys
import time
from pathlib import Path

# Windows console encoding
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "no-cache",
}


def fetch_asin(asin: str, marketplace: str = "com") -> dict:
    """抓取单个 ASIN 的 Listing 数据"""
    url = f"https://www.amazon.{marketplace}/dp/{asin}"
    req = Request(url, headers=HEADERS)
    result = {
        "asin": asin,
        "url": url,
        "title": "",
        "bullets": [],
        "price": "",
        "rating": "",
        "review_count": "",
        "image_url": "",
        "error": "",
    }

    try:
        resp = urlopen(req, timeout=15)
        html = resp.read().decode("utf-8", errors="replace")
    except (HTTPError, URLError) as e:
        result["error"] = str(e)
        return result

    # 提取标题
    title_m = re.search(r'<span[^>]*id="productTitle"[^>]*>(.*?)</span>', html, re.DOTALL)
    if title_m:
        result["title"] = re.sub(r"<[^>]+>", "", title_m.group(1)).strip()

    # 提取五点 — 从 feature-bullets div
    fb_match = re.search(
        r'<div[^>]*id="feature-?bullets[^"]*"[^>]*>(.*?)</div>\s*</div>',
        html, re.DOTALL,
    )
    if fb_match:
        fb_html = fb_match.group(1)
        # 提取每个 <span class="a-list-item"> 中的文本
        items = re.findall(
            r'<span[^>]*class="[^"]*a-list-item[^"]*"[^>]*>(.*?)</span>',
            fb_html, re.DOTALL,
        )
        for item in items:
            text = re.sub(r"<[^>]+>", "", item).strip()
            text = re.sub(r"\s+", " ", text)
            # 过滤掉面包屑和短噪音
            if text and len(text) > 20 and "›" not in text:
                result["bullets"].append(text)
        result["bullets"] = result["bullets"][:5]

    # 提取价格
    price_m = re.search(
        r'<span[^>]*class="[^"]*a-price[^"]*"[^>]*>.*?<span[^>]*class="[^"]*a-offscreen[^"]*"[^>]*>(.*?)</span>',
        html, re.DOTALL,
    )
    if not price_m:
        price_m = re.search(
            r'<span[^>]*class="[^"]*a-price[^"]*"[^>]*><span[^>]*>(.*?)</span>',
            html, re.DOTALL,
        )
    if price_m:
        result["price"] = re.sub(r"<[^>]+>", "", price_m.group(1)).strip()

    # 提取评分
    rating_m = re.search(
        r'<span[^>]*class="[^"]*a-icon-alt[^"]*"[^>]*>(.*?)</span>', html
    )
    if rating_m:
        rating_text = rating_m.group(1)
        rating_num = re.search(r"(\d+\.?\d*)", rating_text)
        if rating_num:
            result["rating"] = rating_num.group(1)

    # 提取评论数
    review_m = re.search(
        r'<span[^>]*id="acrCustomerReviewText"[^>]*>(.*?)</span>', html, re.DOTALL
    )
    if review_m:
        text = re.sub(r"<[^>]+>", "", review_m.group(1)).strip()
        result["review_count"] = text

    # 提取主图
    img_m = re.search(
        r'<img[^>]*id="landingImage"[^>]*src="([^"]*)"', html
    )
    if img_m:
        result["image_url"] = img_m.group(1)

    return result


def main():
    parser = argparse.ArgumentParser(description="抓取竞品 Listing")
    parser.add_argument("asins", nargs="+", help="竞品 ASIN 列表")
    parser.add_argument("--output", "-o", default="competitor_listings.json", help="输出文件")
    parser.add_argument("--marketplace", default="com", help="Amazon 站点")
    args = parser.parse_args()

    results = []
    for i, asin in enumerate(args.asins):
        print(f"[{i+1}/{len(args.asins)}] Fetch {asin}...", end=" ", flush=True)
        data = fetch_asin(asin, args.marketplace)
        if data["error"]:
            print(f"FAIL: {data['error'][:80]}")
        else:
            print(f"OK '{data['title'][:60]}...'")
        results.append(data)
        if i < len(args.asins) - 1:
            time.sleep(2)

    output_path = Path(args.output)
    output_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    ok = sum(1 for r in results if not r['error'])
    print(f"\nDone: {output_path} ({ok}/{len(results)} OK)")


if __name__ == "__main__":
    main()

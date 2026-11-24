#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取 Amazon 详情页的可见要素，供 Listing 审计使用。

只抓前台公开数据：标题、五点、图片、A+、变体、属性表、评分、BSR、类目。
不登录、不调任何第三方服务商 API。

依赖：httpx、beautifulsoup4、lxml（Browser 模式另需 playwright）
用法：python fetch_listing.py B0XXXXXXXX [--out listing.json] [--proxy http://host:port]
"""
import argparse
import html as htmllib
import json
import os
import re
import sys
import time

import httpx
from bs4 import BeautifulSoup

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36")
BASE_HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "identity",   # 关键：缺失会触发 DecodingError
    "i18n-prefs": "USD",
}


def clean(s):
    return re.sub(r"\s+", " ", htmllib.unescape(s or "")).strip()


def fetch(asin, proxy=None, retries=4):
    url = f"https://www.amazon.com/dp/{asin}"
    last = None
    with httpx.Client(headers=BASE_HEADERS, proxy=proxy, timeout=40,
                      follow_redirects=True) as c:
        try:
            c.get("https://www.amazon.com/", timeout=25)   # 预热，降低风控
        except Exception:
            pass
        for i in range(retries):
            try:
                r = c.get(url)
                if r.status_code == 200 and "productTitle" in r.text:
                    return r.text
                last = f"HTTP {r.status_code} / title missing"
            except httpx.HTTPError as e:
                last = repr(e)
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"fetch failed: {last}")


def fetch_browser(asin, proxy=None, headless=True, timeout_ms=45000):
    """Browser 模式：真浏览器渲染后取 DOM。

    用在 JS 渲染内容、或直取被风控拦下时（需另装 playwright 及其 chromium）。
    """
    from playwright.sync_api import sync_playwright

    url = f"https://www.amazon.com/dp/{asin}"
    with sync_playwright() as p:
        launch = {"headless": headless}
        if proxy:
            launch["proxy"] = {"server": proxy}
        b = p.chromium.launch(**launch)
        ctx = b.new_context(locale="en-US", user_agent=UA,
                            viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        try:
            pg.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            try:
                pg.wait_for_selector("#productTitle", timeout=12000)
            except Exception:
                pass
            for _ in range(3):
                pg.mouse.wheel(0, 2200)
                pg.wait_for_timeout(450)
            pg.wait_for_timeout(600)
            html = pg.content()
        finally:
            b.close()
    return html


def text_of(el):
    return clean(el.get_text(" ")) if el else None


def parse(html, asin):
    s = BeautifulSoup(html, "lxml")
    d = {"asin": asin}

    d["title"] = text_of(s.select_one("#productTitle"))
    d["brand"] = text_of(s.select_one("#bylineInfo"))
    d["rating"] = text_of(s.select_one("#acrPopover"))
    price = s.select_one("span.a-price span.a-offscreen") or s.select_one("#priceblock_ourprice")
    d["price"] = text_of(price)

    bullets = []
    for li in s.select("#feature-bullets li span.a-list-item"):
        t = clean(li.get_text(" "))
        if t and t not in bullets:
            bullets.append(t)
    d["bullets"] = bullets

    imgs = s.select("#altImages li.imageThumbnail, #altImages li.item")
    d["image_count"] = len(imgs)

    d["has_aplus"] = bool(
        s.select_one("#aplus") or
        s.select_one("#aplus_feature_div") or
        "aplus-module" in html
    )

    NOISE = {"see available options", "see options", "←", "→", "‹", "›", "1", "2", "3"}
    variants = []
    for box in s.select('div[id^="inline-twister-expander-content"]'):
        for li in box.select("li"):
            t = clean(li.get("title") or li.get_text(" "))
            t = re.sub(r"^Selected:\s*", "", t)
            if (t and t.lower() not in NOISE and t not in variants
                    and len(t) < 60 and re.search(r"[A-Za-z0-9]", t)):
                variants.append(t)
    d["variant_options"] = variants[:40]

    attrs = {}
    for tr in s.select("#prodDetails table.a-keyvalue tr, #productDetails_detailBullets_sections1 tr"):
        th = tr.select_one("th")
        td = tr.select_one("td")
        if th and td:
            k, v = clean(th.get_text(" ")), clean(td.get_text(" "))
            if k and v and k != v and len(k) < 70:
                attrs[k] = v
    for tr in s.select("#productOverview_feature_div tr"):
        cells = tr.select("td")
        if len(cells) >= 2:
            k, v = clean(cells[0].get_text(" ")), clean(cells[1].get_text(" "))
            if k and v and k != v and len(k) < 70 and k not in attrs:
                attrs[k] = v
    d["attributes"] = attrs

    crumbs = [clean(a.get_text(" ")) for a in s.select("#wayfinding-breadcrumbs_feature_div a")]
    d["category"] = " > ".join([c for c in crumbs if c])

    bsr = re.search(r"#([\d,]+)\s+in\s+([A-Za-z &,'\-]{2,40})", htmllib.unescape(html))
    d["bsr"] = f"#{bsr.group(1)} in {bsr.group(2).strip()}" if bsr else None

    d["description"] = text_of(s.select_one("#productDescription"))

    d["fetched_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    d["captcha"] = bool(s.select_one("form[action*='captcha']"))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("asin")
    ap.add_argument("--out", default=None)
    ap.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY"))
    ap.add_argument("--browser", action="store_true",
                    help="用真浏览器渲染（JS 页面/被风控时用），需 playwright")
    a = ap.parse_args()
    html = (fetch_browser(a.asin, a.proxy) if a.browser
            else fetch(a.asin, a.proxy))
    d = parse(html, a.asin)
    out = a.out or f"listing_{a.asin}.json"
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: (v[:110] if isinstance(v, str) else v) for k, v in d.items()
                      if k in ("asin", "title", "image_count", "has_aplus", "category", "bsr")},
                     ensure_ascii=False, indent=1))
    print(f"五点 {len(d['bullets'])} 条 / 变体 {len(d['variant_options'])} 个 / 属性 {len(d['attributes'])} 项")
    print(f"→ {out}")


if __name__ == "__main__":
    main()

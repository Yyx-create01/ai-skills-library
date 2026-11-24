#!/usr/bin/env python3
"""小样验证：详情页 / BSR 榜 / 搜索结果页 三个解析器是否都能抽出结构化数据。"""
import json, sys
from crawl_amazon import ThrottledSession, parse_search, parse_bsr, parse_detail, extract_bsr_node

ASIN = "B0BWHZJHPL"
KEYWORD = "countertop ice maker"

S = ThrottledSession(cache_dir="pages", min_delay=5, max_delay=8, max_requests=10)

# 1) 详情页
html = S.get(f"https://www.amazon.com/dp/{ASIN}", label=f"详情页 {ASIN}")
d = parse_detail(html)
node = extract_bsr_node(html)
print("\n--- 详情页 ---")
for k, v in d.items():
    print(f"  {k}: {str(v)[:110]}")
print(f"  BSR 节点: {node}")

# 2) BSR 榜
html2 = S.get(f"https://www.amazon.com/gp/bestsellers/appliances/{node}/", label=f"BSR 榜 node={node}")
b = parse_bsr(html2)
print(f"\n--- BSR 榜 --- 抽到 {len(b)} 条")
for x in b[:8]:
    print(f"  {x['rank_text']}  {x['asin']}  {str(x['title'])[:70]}")

# 3) 搜索页
html3 = S.get(f"https://www.amazon.com/s?k={KEYWORD.replace(' ', '+')}", label=f"搜索 '{KEYWORD}'")
s = parse_search(html3)
print(f"\n--- 搜索页 --- 抽到 {len(s)} 条")
for x in s[:8]:
    print(f"  #{x['pos']:2d} {x['asin']}  品牌={x['brand']}  价={x['price']}  ★{x['rating']}({x['reviews']})  "
          f"{'[广告]' if x['sponsored'] else ''} {str(x['title'])[:60]}")
print(f"\n实际请求数={S.n}  缓存命中={S.cache_hits}")
json.dump({"detail": d, "bsr_node": node, "bsr_n": len(b), "search_n": len(s)},
          open("pilot_result.json", "w"), ensure_ascii=False, indent=1)

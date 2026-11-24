#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成演示用的搜索词报告（脱敏假数据，固定随机种子，可复现）。

用途：跑通 pipeline、给客户看输出长什么样。数字都是编的，不代表任何真实账户。
真实使用时把 --input 换成自己从后台导出的搜索词报告即可。
"""
import csv
import os
import random

random.seed(20261111)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "demo_search_terms.csv")

CATEGORY = "ice maker"

# 三类词：买意图（规格/型号/配件明确）、逛意图（比较/评测/场景）、待定（纯品类或新词形）
BUY = [
    "nugget ice maker stainless steel", "ice maker 44 lb per day", "countertop ice maker 26 lb",
    "ice maker with water line", "nugget ice maker replacement filter", "ice maker 15 inch wide",
    "ice maker under 200", "ice maker black stainless", "icemaker 100 lb commercial",
    "ice machine 150 lb per day", "ice maker 2 inch cubes", "portable ice maker 9 cubes",
    "ice maker for rv 12v", "compatible with ge ice maker filter", "ice maker model opal 2.0",
    "ice maker 24 inch built in", "nugget ice maker 1 gallon", "ice maker 3 lb basket",
    "ice maker stainless steel 40 lb", "ice maker with scoop and basket",
    "ice maker 220v", "ice maker 18 inch wide", "ice maker replacement water filter",
    "ice maker cleaning tablets", "ice maker 50 lb per day", "ice maker 8 lb storage",
    "ice maker kit for refrigerator", "ice maker 15 in", "ice maker 34 lb",
    "ice maker stainless 26 lb countertop", "clear ice maker 2 inch", "ice maker 100 lb bin",
]
BROWSE = [
    "best ice maker", "best nugget ice maker", "ice maker reviews", "nugget ice maker vs cube ice maker",
    "countertop ice maker reviews", "ice maker ideas", "types of ice makers",
    "how to clean ice maker", "what is nugget ice", "ice maker comparison",
    "best countertop ice maker 2026", "ice maker alternative", "ice maker guide",
    "difference between crushed and nugget ice", "which ice maker is best",
    "ice maker design", "small kitchen appliances ideas", "ice maker for kitchen",
    "ice maker for office", "ice maker for camping", "ice maker for rv",
    "ice maker for small apartment", "portable appliance ideas", "kitchen gadget inspiration",
    "ice maker reviews 2026", "top rated ice maker", "cheap ice maker",
    "countertop appliance styles", "ice maker aesthetic",
]
PENDING = [
    "ice maker", "nugget ice", "sonic ice", "pellet ice", "ice machine",
    "crushed ice maker thing", "chewable ice", "ice maker gizmo",
]
BRAND = ["apollo ice maker", "apolloice nugget maker"]

CAMPAIGNS = [
    ("SP-Auto-探索", "AG-Auto", "close-match"),
    ("SP-广泛-品类", "AG-Broad", "broad"),
    ("SP-精准-成交", "AG-Exact", "exact"),
]
AD_GROUPS = ["AG-Auto", "AG-Broad", "AG-Exact"]


def profile(term):
    """按词性给一个花费/转化画像，保证三类清单都能出现。"""
    if term in BRAND:
        return dict(cost=1.6, cvr=0.22, imp=1200)
    if any(k in term for k in ("replacement", "filter", "cleaning", "compatible", "model", "kit")):
        return dict(cost=0.9, cvr=0.14, imp=1000)      # 配件/型号：买意图，转化好
    if any(k in term for k in ("best", "review", "vs", "comparison", "ideas", "how to",
                               "what is", "guide", "alternative", "difference", "which",
                               "types of", "inspiration", "aesthetic", "styles", "rated", "deals")):
        return dict(cost=0.7, cvr=0.005, imp=5200)     # 逛意图：曝光大、转化极低、白烧钱
    if any(k in term for k in ("inch", "lb", "oz", "gallon", "pcs", "count", "per day",
                               "cartridge", "tablet", "basket", "built in", "counter")):
        return dict(cost=1.1, cvr=0.15, imp=1600)      # 带规格：买意图
    if term in ("ice maker", "ice machine", "nugget ice", "crushed ice maker thing"):
        return dict(cost=2.2, cvr=0.015, imp=6000)     # 大词：花费最高、转化很低
    return dict(cost=0.5, cvr=0.06, imp=900)


def emit(term, rows):
    p = profile(term)
    n = random.choice([1, 1, 2, 3])
    picks = random.sample(CAMPAIGNS, n)
    for camp, ag, match in picks:
        imp = max(5, int(p["imp"] * random.uniform(0.25, 0.75)))
        ctr = random.uniform(0.006, 0.018)
        clicks = max(0, int(imp * ctr))
        cpc = random.uniform(0.35, 1.9) * (1.35 if match == "broad" else 1.0)
        spend = round(clicks * cpc, 2)
        orders = 0
        if clicks:
            orders = sum(1 for _ in range(clicks) if random.random() < p["cvr"])
        aov = 30
        sales = round(orders * aov * random.uniform(0.9, 1.15), 2)
        rows.append({
            "Campaign Name": camp,
            "Ad Group Name": ag,
            "Targeting": "keyword" if match != "close-match" else "auto",
            "Match Type": match,
            "Customer Search Term": term,
            "Impressions": imp,
            "Clicks": clicks,
            "Spend": spend,
            "7 Day Total Sales": sales,
            "7 Day Total Orders (#)": orders,
        })


def main():
    rows = []
    for t in BUY + BROWSE + PENDING + BRAND:
        emit(t, rows)
    # 补一些长尾，让总行数接近一份真实报告的量级
    tails = ["nugget ice maker for home", "ice maker 40 lb stainless steel countertop",
             "commercial ice machine 200 lb", "ice maker with uv light",
             "ice maker 12 inch under counter", "ice maker filter cartridge",
             "ice maker scoop stainless", "ice maker drain pump kit",
             "ice maker 30 lb daily", "ice maker for van life"]
    for t in tails:
        emit(t, rows)
    # 低曝光长尾：真实报告里占大头，洗数据时会被判「数据不足」而不是「无效」
    low_tails = [
        "nugget ice maker for rv", "ice maker 42 lb", "ice maker red", "ice maker 12 inch",
        "ice maker with handle", "ice maker noise level", "ice maker for party",
        "ice maker 5 lb", "nugget ice scoop", "ice maker stainless 15 inch",
        "ice maker 100 lb day", "ice maker small freezer", "ice maker 220 volt",
        "ice maker under sink", "ice maker 2 lb", "ice maker quiet",
        "ice maker with timer", "ice maker 40 lb basket", "pellet ice maker home",
        "ice maker 60 lb", "ice maker drawer", "ice maker 9 cubes",
    ]
    for t in low_tails:
        p = dict(cost=0.5, cvr=0.05, imp=random.randint(6, 40))
        for camp, ag, match in random.sample(CAMPAIGNS, random.choice([1, 2])):
            imp = max(3, int(p["imp"] * random.uniform(0.4, 1.0)))
            clicks = max(0, int(imp * random.uniform(0.004, 0.02)))
            spend = round(clicks * random.uniform(0.4, 1.4), 2)
            orders = 0
            rows.append({
                "Campaign Name": camp, "Ad Group Name": ag,
                "Targeting": "keyword" if match != "close-match" else "auto",
                "Match Type": match, "Customer Search Term": t,
                "Impressions": imp, "Clicks": clicks, "Spend": spend,
                "7 Day Total Sales": 0.0, "7 Day Total Orders (#)": orders,
            })
    random.shuffle(rows)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    terms = {r["Customer Search Term"] for r in rows}
    print(f"写出 {OUT}：{len(rows)} 行 / {len(terms)} 个去重搜索词")
    print("这些数字是编的，只用于演示流程，不代表任何真实账户。")


if __name__ == "__main__":
    main()

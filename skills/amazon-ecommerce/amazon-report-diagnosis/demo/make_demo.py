#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成演示数据 —— 完整复刻文章里那张「五行数据」算例。

主活动 SP-精准-厨房-14d（目标：花费 $200 / 销售额 $800 / ACoS 25% / 27 单 / 500 点击 / 50,000 曝光）
  A $62 / 0 单 / 28 点击 / 4,000 曝光   → 高花费零订单，占活动花费 31%
  B $40 / 1 单 / $68 / 19 点击 / 6,000  → ACoS 58.8%，超保本线
  C $22 / 2 单 / $120 / 16 点击 / 3,000 → CVR 12.5%、曝光占比 6%，被埋没的好词
  D $8  / 1 单 / $30 / 4 点击 / 1,200   → 样本不足，只记录
  E $12 / 0 单 / 9 点击 / 1,500         → 花费和点击都没到门槛
  其余长尾词 + 一个补齐词吸收差额，把活动合计拉回目标值

第二个活动 SP-广泛-厨房-14d：Top3 搜索词合计占花费 66% → 演示「广泛匹配探索失效」
"""
import csv
import os

TARGET = {"spend": 200.0, "sales": 800.0, "orders": 27.0, "clicks": 500.0,
          "impressions": 50000.0}

MAIN = ("SP-精准-厨房-14d", "AG-精准", "exact")
BROAD = ("SP-广泛-厨房-14d", "AG-探索", "broad")


def write(path):
    rows = []

    def add(c, term, imp, clicks, spend, orders, sales):
        rows.append({
            "Campaign Name": c[0],
            "Ad Group Name": c[1],
            "Targeting": term,
            "Match Type": c[2],
            "Customer Search Term": term,
            "Impressions": int(round(imp)),
            "Clicks": int(round(clicks)),
            "Spend": round(spend, 2),
            "7 Day Total Orders (#)": int(round(orders)),
            "7 Day Total Sales": round(sales, 2),
        })

    # ---- 算例里的五个词
    add(MAIN, "pan organizer under cabinet", 4000, 28, 62.00, 0, 0.00)
    add(MAIN, "pot and pan organizer", 6000, 19, 40.00, 1, 68.00)
    add(MAIN, "pan rack for cabinet", 3000, 16, 22.00, 2, 120.00)
    add(MAIN, "pots and pans organizer drawer", 1200, 4, 8.00, 1, 30.00)
    add(MAIN, "cabinet pan storage rack", 1500, 9, 12.00, 0, 0.00)

    # ---- 长尾词（真实报表里那些零碎的、金额小但占多数的行）
    longs = [
        ("pot lid organizer", 1800, 24, 2.40, 1, 27.00),
        ("pan organizer for deep drawer", 1500, 21, 2.10, 1, 29.00),
        ("skillet holder rack", 1400, 19, 1.95, 1, 26.00),
        ("under sink organizer rack", 1300, 18, 1.80, 1, 25.00),
        ("cast iron skillet storage", 1200, 17, 1.65, 1, 30.00),
        ("baking sheet organizer", 1150, 16, 1.55, 1, 24.00),
        ("cutting board organizer", 1100, 15, 1.50, 1, 22.00),
        ("plate rack for cabinet", 1050, 14, 1.45, 1, 23.00),
        ("drawer divider for pots", 1000, 14, 1.40, 1, 21.00),
        ("stackable pan lid holder", 980, 13, 1.30, 1, 20.00),
        ("kitchen cabinet organizer", 950, 13, 1.25, 1, 22.00),
        ("pan storage ideas", 930, 12, 1.20, 0, 0.00),
        ("pot rack wall mount", 900, 12, 1.15, 1, 24.00),
        ("cabinet shelf organizer", 880, 12, 1.10, 1, 19.00),
        ("pan organizer 8 tier", 860, 11, 1.05, 1, 25.00),
        ("pots and pans rack", 840, 11, 1.00, 1, 21.00),
        ("skillet organizer under cabinet", 820, 11, 0.95, 1, 23.00),
        ("pan holder for cabinet", 800, 10, 0.90, 1, 20.00),
        ("heavy duty pan organizer", 780, 10, 0.85, 1, 22.00),
        ("adjustable pan rack", 760, 10, 0.80, 1, 19.00),
        ("pan organizer for cupboard", 740, 10, 0.75, 1, 21.00),
        ("kitchen pan holder", 720, 9, 0.70, 0, 0.00),
        ("pan lid storage rack", 700, 9, 0.68, 1, 18.00),
        ("dish organizer rack", 680, 9, 0.66, 1, 20.00),
        ("pot and lid organizer", 660, 9, 0.64, 1, 17.00),
        ("cabinet pot rack", 640, 8, 0.62, 1, 19.00),
        ("pan organizer non slip", 620, 8, 0.60, 0, 0.00),
        ("stackable pot organizer", 600, 8, 0.58, 1, 18.00),
        ("pan rack inside cabinet", 580, 8, 0.56, 1, 16.00),
        ("cookware organizer rack", 560, 7, 0.54, 1, 17.00),
        ("pan organizer for small kitchen", 540, 7, 0.52, 0, 0.00),
        ("lid and pan organizer", 520, 7, 0.50, 1, 15.00),
        ("vertical pan storage", 500, 7, 0.48, 1, 16.00),
        ("pan organizer metal", 480, 6, 0.46, 1, 14.00),
        ("cabinet cookware organizer", 460, 6, 0.44, 1, 15.00),
    ]
    # 先按比例缩放长尾销售额，使活动销售额精确落在目标值（ACoS 才能复刻文章口径）
    fixed_sales = 0.0 + 68.00 + 120.00 + 30.00  # A~E 五词合计 218
    need_sales = TARGET["sales"] - fixed_sales
    l_total = sum(x[5] for x in longs) or 1.0
    scale = need_sales / l_total
    for term, imp, clicks, spend, orders, sales in longs:
        add(MAIN, term, imp, clicks, spend, orders, round(sales * scale, 2))

    # ---- 补齐词：吸收差额，让活动合计等于目标值
    used = [r for r in rows if r["Campaign Name"] == MAIN[0]]
    d_spend = TARGET["spend"] - sum(r["Spend"] for r in used)
    d_sales = TARGET["sales"] - sum(r["7 Day Total Sales"] for r in used)
    d_orders = TARGET["orders"] - sum(r["7 Day Total Orders (#)"] for r in used)
    d_clicks = TARGET["clicks"] - sum(r["Clicks"] for r in used)
    d_imp = TARGET["impressions"] - sum(r["Impressions"] for r in used)
    if d_spend > 0.01:
        add(MAIN, "（其余长尾词合并）", max(d_imp, 1), max(d_clicks, 1), d_spend,
            max(d_orders, 0), max(d_sales, 0.0))

    # ---- 第二个活动：广泛匹配探索失效（刻意用与主活动不重名的词，
    #      否则跨活动聚合会把「A 零订单」冲掉——这正是文章说的两套口径不能混）
    for term, imp, clicks, spend, orders, sales in [
        ("pans and pots organizer", 5200, 30, 26.00, 2, 62.00),
        ("cookware storage rack", 4800, 26, 21.00, 1, 34.00),
        ("kitchen pot organizer", 4400, 24, 19.00, 1, 31.00),
        ("pan rack under cabinet", 1800, 10, 7.00, 0, 0.00),
        ("utensil organizer drawer", 1600, 9, 6.00, 1, 18.00),
        ("spice rack organizer", 1500, 9, 5.50, 0, 0.00),
        ("dish drying rack", 1400, 8, 5.00, 1, 17.00),
        ("plate organizer", 1300, 8, 4.50, 0, 0.00),
        ("towel holder rack", 1200, 7, 4.00, 0, 0.00),
        ("knife block organizer", 1000, 6, 2.00, 0, 0.00),
    ]:
        add(BROAD, term, imp, clicks, spend, orders, sales)

    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    by = {}
    for r in rows:
        b = by.setdefault(r["Campaign Name"], [0.0, 0.0, 0.0, 0.0, 0.0])
        b[0] += r["Spend"]; b[1] += r["7 Day Total Sales"]
        b[2] += r["7 Day Total Orders (#)"]; b[3] += r["Clicks"]; b[4] += r["Impressions"]
    print("演示数据 %d 行" % len(rows))
    for name, (sp, sa, od, cl, im) in by.items():
        print("  %-22s 花费 $%.2f / 销售额 $%.2f / ACoS %.2f%% / 订单 %d / 点击 %d / 曝光 %d"
              % (name, sp, sa, (sp / sa * 100) if sa else 0, od, cl, im))


def write_large(path, n_rows=3800, seed=20261112):
    """生成 3800 行的大盘演示数据，用来演示「几千行 → 12 条待办」的效果。

    结构：15 个活动 × 200 个搜索词组合，大部分是零碎小词；
    另外埋 40 个高花费异常词（零订单 / 超保本 / 高集中度），确保命中数超过上限。
    """
    import random
    rnd = random.Random(seed)

    heads = ["pan", "pot", "kitchen", "cabinet", "drawer", "shelf", "cookware", "skillet",
             "lid", "utensil", "spice", "plate", "bowl", "cutting", "baking"]
    mids = ["organizer", "rack", "holder", "storage", "divider", "stand", "stacker", "hanger"]
    tails = ["under cabinet", "for drawer", "wall mount", "8 tier", "heavy duty",
             "adjustable", "non slip", "for small kitchen", "metal", "expandable", ""]
    camps = [
        ("SP-精准-锅具-14d", "exact"), ("SP-精准-收纳-14d", "exact"),
        ("SP-广泛-锅具-14d", "broad"), ("SP-广泛-厨房-14d", "broad"),
        ("SP-词组-厨具-14d", "phrase"), ("SP-自动-全部-14d", "auto"),
        ("SP-竞品ASIN-14d", "exact"), ("SP-类目-14d", "exact"),
        ("SP-精准-烘焙-14d", "exact"), ("SP-广泛-餐厨-14d", "broad"),
        ("SP-品牌防守-14d", "exact"), ("SP-长尾-14d", "phrase"),
        ("SP-精准-刀具-14d", "exact"), ("SP-广泛-清洁-14d", "broad"),
        ("SP-清库-14d", "exact"),
    ]
    rows = []
    words = set()
    while len(words) < 200:
        t = " ".join(x for x in (rnd.choice(heads), rnd.choice(mids), rnd.choice(tails)) if x)
        words.add(t)
    words = sorted(words)

    aov = 30.0
    # 埋 40 个异常词：前 14 个高花费零订单，接下来 14 个超保本，后面 12 个高花费正常
    planted = rnd.sample(words, 40)
    for i, w in enumerate(planted):
        camp, mt = camps[i % len(camps)]
        if i < 14:            # 高花费零订单
            spend = rnd.uniform(100, 400)
            rows.append((camp, mt, w, int(spend * 14), int(spend / 1.5), spend, 0, 0.0))
        elif i < 28:          # 超保本：ACoS 60%–85%
            orders = rnd.randint(2, 6)
            sales = aov * orders
            spend = sales * rnd.uniform(0.60, 0.85)
            rows.append((camp, mt, w, int(spend * 10), int(spend / 1.5), spend, orders, sales))
        else:                 # 正常但花费高：ACoS 15%–28%，不该触发 R2
            orders = rnd.randint(3, 6)
            sales = aov * orders
            spend = sales * rnd.uniform(0.15, 0.28)
            rows.append((camp, mt, w, int(spend * 11), int(spend / 1.3), spend, orders, sales))

    # 其余零碎长尾词，铺到 n_rows 行
    while len(rows) < n_rows:
        w = rnd.choice(words[40:])
        camp, mt = rnd.choice(camps)
        clicks = rnd.randint(1, 6)
        spend = round(clicks * rnd.uniform(0.25, 0.65), 2)
        if rnd.random() < 0.55 and clicks >= 3:
            orders = 1
            sales = aov
        else:
            orders = 0
            sales = 0.0
        rows.append((camp, mt, w, clicks * rnd.randint(8, 30), clicks, spend, orders, sales))

    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Campaign Name", "Targeting", "Match Type", "Customer Search Term",
                    "Impressions", "Clicks", "Spend", "7 Day Total Orders (#)", "7 Day Total Sales"])
        for camp, mt, term, imp, clicks, spend, orders, sales in rows:
            w.writerow([camp, term, mt, term, imp, clicks, round(spend, 2), orders, round(sales, 2)])

    sp = sum(r[5] for r in rows)
    sa = sum(r[7] for r in rows)
    print("大盘演示数据 %d 行 | %d 个活动 | 花费 $%.2f | 销售额 $%.2f | ACoS %.1f%%"
          % (len(rows), len(camps), sp, sa, (sp / sa * 100) if sa else 0))
    return path


if __name__ == "__main__":
    write(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_search_terms.csv"))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成示例数据（纯合成，非真实账户）。用来跑通流程 / 验证公式，别当业绩看。

    python3 scripts/make_sample_data.py --out data/sample_targeting_30d.csv

5 个投放 × 30 天，字段与后台 Targeting 日报一致：
    date,target,impressions,clicks,orders,spend,sales,price,current_bid
"""
import argparse
import csv
import random

TARGETS = [
    # 名称, 日均点击, 真实CVR, 客单价, 当前出价
    ("kw_exact_water_flosser", 42, 0.082, 29.99, 0.75),
    ("kw_exact_braun_head", 28, 0.115, 29.99, 0.90),
    ("kw_broad_water_flosser", 65, 0.034, 29.99, 0.55),
    ("asin_competitor_a", 18, 0.061, 29.99, 0.80),
    ("kw_exact_small_sample", 3, 0.000, 29.99, 0.70),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/sample_targeting_30d.csv")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--seed", type=int, default=20261019)
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    rows = []
    for name, clicks, cvr, price, bid in TARGETS:
        for d in range(a.days):
            date = "2026-09-%02d" % (19 + d) if 19 + d <= 30 else "2026-10-%02d" % (19 + d - 30)
            c = max(0, int(round(rnd.gauss(clicks, clicks * 0.25))))
            # 订单按真实 CVR 抽，天然带小样本抖动
            o = sum(1 for _ in range(c) if rnd.random() < cvr)
            rows.append({
                "date": date,
                "target": name,
                "impressions": int(c * rnd.uniform(18, 30)),
                "clicks": c,
                "orders": o,
                "spend": round(c * bid * rnd.uniform(0.9, 1.1), 2),
                "sales": round(o * price, 2),
                "price": price,
                "current_bid": bid,
            })

    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("已生成 %s（%d 行 / %d 个投放 / %d 天）—— 纯合成数据"
          % (a.out, len(rows), len(TARGETS), a.days))


if __name__ == "__main__":
    main()

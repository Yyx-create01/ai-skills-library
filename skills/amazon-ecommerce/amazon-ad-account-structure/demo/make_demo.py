#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成脱敏演示数据 demo_campaigns.csv（纯合成，不是真实客户账户）。

结构对齐文章口径：
  · 118 个广告活动、382 条独立投放
  · 三层花费占比 ≈ 探索 79.5% / 承接 13.4% / 防守 7.1%
  · 118 个活动里 32 个「名称标签」与「实际花费主导层」不一致

做法：先按目标占比分预算 → 跑一遍归类 → 量出实际占比 → 按偏差回补，
迭代几轮让三层占比收敛到目标值（因为次要投放行会把钱挪到别的层）。

用法：python3 demo/make_demo.py
"""
import csv
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "demo_campaigns.csv")

EXPLORE_WORDS = ["magnetic tiles", "stem toys", "building blocks", "toddler puzzle",
                 "sensory bin", "wooden blocks", "magnet blocks", "kids craft kit",
                 "fidget toy", "dinosaur toy set", "play dough", "busy board"]
CONVERT_WORDS = ["magnetic tiles 100 pcs", "stem building set for kids", "magnet tiles",
                 "wooden block set", "toddler busy board", "sensory bin filler"]
BRAND_WORDS = ["toyzone", "toy zone", "toyzone official"]
ASINS = ["B0C%05d" % i for i in range(1000, 1060)]

LAYERS = ("explore", "convert", "defend")
TARGET = {"explore": 0.795, "convert": 0.134, "defend": 0.071}
TOTAL_SPEND = 7199.0
N_CAMP, N_ROWS_TOTAL, N_MISMATCH = 118, 382, 32


def tag_layer(tag):
    return {"RES": "explore", "PER": "convert", "BRAND": "defend"}[tag]


# 各层 ACoS 区间（演示要复刻文章的结论：承接层反而最贵）
ACOS_RANGE = {
    "explore": (0.76, 0.90),   # ≈ 82.7%
    "convert": (1.20, 1.52),   # ≈ 134.8%
    "defend": (0.86, 1.00),    # ≈ 92.2%
}


def acos_for(rng, layer):
    lo, hi = ACOS_RANGE[layer]
    return rng.uniform(lo, hi)


def build_plans(rng):
    tags = ["RES"] * 52 + ["PER"] * 40 + ["BRAND"] * 26
    rng.shuffle(tags)
    plans = []
    for i, tag in enumerate(tags):
        intended = tag_layer(tag)
        if i < N_MISMATCH:
            actual = rng.choice([l for l in LAYERS if l != intended])
        else:
            actual = intended
        plans.append({"idx": i, "tag": tag, "actual": actual, "intended": intended})
    return plans


def row_plan(rng, plans):
    """每条活动的投放行数：全部 3 行 = 354，再给 28 条加第 4 行 = 382。"""
    extras = set(rng.sample(range(N_CAMP), N_ROWS_TOTAL - 3 * N_CAMP))
    out = {}
    for p in plans:
        out[p["idx"]] = 4 if p["idx"] in extras else 3
    return out


def make_rows(rng, plans, nrows_of, pool):
    """pool: 每层可用预算。返回行列表（已按层汇总过花费）。"""
    by_layer = {l: [p for p in plans if p["actual"] == l] for l in LAYERS}
    spend_of = {}
    for l, items in by_layer.items():
        if not items:
            continue
        w = [rng.uniform(0.4, 2.2) for _ in items]
        s = sum(w)
        for p, wi in zip(items, w):
            spend_of[p["idx"]] = pool[l] * wi / s

    rows = []
    for p in plans:
        total = spend_of[p["idx"]]
        n = nrows_of[p["idx"]]
        dom_w = rng.uniform(0.72, 0.93)
        weights = [dom_w] + [rng.uniform(0.02, 0.10) for _ in range(n - 1)]
        s = sum(weights)
        weights = [w / s for w in weights]

        for k, w in enumerate(weights):
            spend = round(total * w, 2)
            layer_k = p["actual"] if k == 0 else rng.choice([l for l in LAYERS if l != p["actual"]])
            if layer_k == "defend":
                if rng.random() < 0.75:
                    ttype, match, wt = "商品定向", "", rng.choice(ASINS)
                else:
                    ttype, match, wt = "关键词", "精准", rng.choice(BRAND_WORDS)
            elif layer_k == "convert":
                ttype, match, wt = "关键词", "精准", rng.choice(CONVERT_WORDS)
            else:
                r = rng.random()
                if r < 0.45:
                    ttype, match, wt = "自动投放", "", "close-match"
                elif r < 0.75:
                    ttype, match, wt = "关键词", "广泛", rng.choice(EXPLORE_WORDS)
                else:
                    ttype, match, wt = "关键词", "词组", rng.choice(EXPLORE_WORDS)
            sales = round(spend / acos_for(rng, layer_k), 2) if spend > 0 else 0.0
            orders = max(0, int(round(sales / rng.uniform(22, 45)))) if sales else 0
            rows.append({
                "广告活动": f"{p['tag']}-{['Toy','Kids','STEM','Magnet','Craft'][p['idx'] % 5]}-{p['idx'] + 1:03d}",
                "投放类型": ttype, "匹配方式": match, "投放对象": wt,
                "花费": spend, "销售额": sales, "订单量": orders,
                "_layer": layer_k,
            })
    return rows


def shares(rows):
    tot = sum(r["花费"] for r in rows) or 1.0
    s = {l: 0.0 for l in LAYERS}
    for r in rows:
        s[r["_layer"]] += r["花费"]
    return {l: s[l] / tot for l in LAYERS}


def snap_to_article(rows, passes=3):
    """把三层花费 / 销售额压到文章那张账户视角表上，好让客户拿演示数据对照文章时数字一致。

    文章原表（真实账号 14 天 / 合计 7,199）：
        探索层  $5,720  79.5%  ACoS 82.7%
        承接层    $968  13.4%  ACoS 134.8%
        防守层    $512   7.1%  ACoS  92.2%
    原表三个数相加是 7,200（文章四舍五入所致），所以这里按「占比 + ACoS 精确、金额差 ≤$1」对齐。
    """
    total = sum(r["花费"] for r in rows) or TOTAL_SPEND
    target_spend = {l: total * TARGET[l] for l in LAYERS}
    target_acos = {"explore": 0.827, "convert": 1.348, "defend": 0.922}

    for _ in range(passes):
        for l in LAYERS:
            cur = sum(r["花费"] for r in rows if r["_layer"] == l)
            if cur <= 0:
                continue
            k = target_spend[l] / cur
            for r in rows:
                if r["_layer"] == l:
                    r["花费"] = round(r["花费"] * k, 2)
        for l in LAYERS:
            cur_spend = sum(r["花费"] for r in rows if r["_layer"] == l)
            cur_sales = sum(r["销售额"] for r in rows if r["_layer"] == l)
            if cur_sales <= 0:
                continue
            k = (cur_spend / target_acos[l]) / cur_sales
            for r in rows:
                if r["_layer"] == l:
                    r["销售额"] = round(r["销售额"] * k, 2)
                    r["订单量"] = max(0, int(round(r["订单量"] * k)))
    return rows


def main():
    rng = random.Random(42)
    plans = build_plans(rng)
    nrows_of = row_plan(rng, plans)

    pool = {l: TOTAL_SPEND * TARGET[l] for l in LAYERS}
    rows = make_rows(rng, plans, nrows_of, pool)
    for _ in range(12):
        sh = shares(rows)
        err = max(abs(sh[l] - TARGET[l]) for l in LAYERS)
        if err < 0.004:
            break
        for l in LAYERS:
            if sh[l] > 0:
                pool[l] *= (TARGET[l] / sh[l]) ** 0.7
        rows = make_rows(rng, plans, nrows_of, pool)

    # 总花费拉回 7199
    cur = sum(r["花费"] for r in rows)
    k = TOTAL_SPEND / cur
    for r in rows:
        r["花费"] = round(r["花费"] * k, 2)
        r["销售额"] = round(r["销售额"] * k, 2)

    # 最后一步：把三层读数压到文章那张表上（占比 79.5/13.4/7.1、ACoS 82.7/134.8/92.2）
    rows = snap_to_article(rows)

    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["广告活动", "投放类型", "匹配方式", "投放对象", "花费", "销售额", "订单量"],
                           extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    sh = shares(rows)
    print(f"已生成 {OUT}")
    print(f"  活动 {len({r['广告活动'] for r in rows})} 个，投放行 {len(rows)} 行")
    print(f"  合计花费 {sum(r['花费'] for r in rows):,.2f}")
    for l in LAYERS:
        print(f"  {l:<8} {sh[l]:>6.1%}")


if __name__ == "__main__":
    main()

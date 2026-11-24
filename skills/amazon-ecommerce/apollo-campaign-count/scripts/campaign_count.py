#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""广告活动数量测算 · 三变量算法（目标 / 类目 / 预算 → 活动数）

对应文章《[方法论] 广告活动开多少个：目标预算类目三变量，一套算法定数量》。

核心：活动数量是算出来的结果，不是凭手感挑的档位。
    活动数 = ceil(词储备 / 每组词数) + ceil(ASIN 数 / 每波 ASIN) + 自动(非标品 1 个)

用法：
    python3 campaign_count.py --type 标品 --words 10 --asins 20 --budget 30
    python3 campaign_count.py --cat-words 800 --words 40 --asins 30 --budget 200
    python3 campaign_count.py --type 非标 --words 20 --asins 20 --budget 30 --json

参数：
    --type       标品 / 半标品 / 非标品（不给就用 --cat-words 自动判）
    --cat-words  类目搜索词总数（<150 标品，150–500 半标品，>500 偏非标品）
    --words      词储备（精准大词 / 属性词个数）
    --asins      ASIN 投放个数
    --budget     日预算（美金）
    --auto0      假设不单独开自动活动（默认非标品加 1 个自动）
    --json       输出 JSON
"""
import argparse
import itertools
import json
import math
import sys

# ── 四张准备表（来自文章第七节，原文读数，不要自己改） ─────────────────────
SPEC = {
    ("标品", "<50"): dict(words=(5, 10), asins=20, ratio="关键词 : ASIN = 7 : 3",
                        per_group=(3, 5), per_wave=(10, 15), note="精准大词为主，头部走 SKAG"),
    ("标品", ">50"): dict(words=(10, 15), asins=40, ratio="关键词 : ASIN = 7 : 3",
                        per_group=(3, 5), per_wave=(10, 15), note="TP 20 + LR 20，分两波"),
    ("非标", "<50"): dict(words=(10, 30), asins=20, ratio="关键词 : ASIN : 自动 = 4 : 3 : 3",
                        per_group=(3, 5), per_wave=(5, 10), note="属性词为主，词组/广泛铺开"),
    ("非标", ">50"): dict(words=(30, 50), asins=30, ratio="关键词 : ASIN : 自动 = 4 : 3 : 3",
                        per_group=(5, 10), per_wave=(10, 15), note="属性词 30–50，组数撑覆盖"),
}


def judge(cat_words=None, force=None):
    """判类目档位：150 / 500 两条线。"""
    if force:
        return force
    if cat_words is None:
        return "标品"
    if cat_words < 150:
        return "标品"
    if cat_words <= 500:
        return "半标品"
    return "非标"


def compute(cat, words, asins, budget, add_auto=True):
    band = "<50" if budget < 50 else ">50"
    key = ("非标", band) if cat in ("非标", "非标品") else ("标品", band)
    spec = SPEC[key]
    g_lo, g_hi = spec["per_group"]
    w_lo, w_hi = spec["per_wave"]

    # 标品：头部 2 个词各占 1 个活动（SKAG），其余按组拆
    head = 2 if key[0] == "标品" and words >= 4 else 0
    rest = max(0, words - head)
    grp_hi = head + math.ceil(rest / g_lo) if rest else head      # 每组词数少 → 活动多
    grp_lo = head + math.ceil(rest / g_hi) if rest else head

    asin_hi = math.ceil(asins / w_lo) if asins else 0
    asin_lo = math.ceil(asins / w_hi) if asins else 0

    auto = 0 if (not add_auto or key[0] == "标品") else 1
    total_lo = grp_lo + asin_lo + auto
    total_hi = grp_hi + asin_hi + auto

    return dict(
        档位=cat, 预算档=("日预算 < 50 美金" if band == "<50" else "日预算 > 50 美金"),
        建议词储备="%d–%d 个" % spec["words"],
        词储备是否在建议区间=(spec["words"][0] <= words <= spec["words"][1]),
        每组词数="%d–%d 个" % (g_lo, g_hi),
        每波ASIN="%d–%d 个" % (w_lo, w_hi),
        预算分配=spec["ratio"],
        活动数_关键词=(grp_lo, grp_hi),
        活动数_ASIN=(asin_lo, asin_hi),
        活动数_自动=auto,
        活动数合计=total_lo if total_lo == total_hi else "%d–%d" % (total_lo, total_hi),
        回看窗口="7 天看一次",
        备注=spec["note"],
    )


def advice(r, asins, words):
    out = []
    if not r["词储备是否在建议区间"]:
        lo, hi = [int(x) for x in r["建议词储备"].replace(" 个", "").split("–")]
        out.append("词储备 %d 个，参考区间是 %d–%d 个：%s"
                   % (words, lo, hi, "偏少，先补词再拆" if words < lo else "偏多，注意别摊薄预算"))
    if r["预算档"].startswith("日预算 < 50"):
        out.append("日预算 50 美金以下先别拆：把一个活动跑出稳定出单词，再来谈结构。")
    out.append("ASIN 投放 %d 个，按每波 %s 分。" % (asins, r["每波ASIN"]))
    out.append("预算涨了先加活动里的词，再加活动 —— 倒过来先堆活动数只会得到空壳。")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=["标品", "半标品", "非标品"])
    ap.add_argument("--cat-words", type=int)
    ap.add_argument("--words", type=int, required=True)
    ap.add_argument("--asins", type=int, default=0)
    ap.add_argument("--budget", type=float, required=True)
    ap.add_argument("--no-auto", action="store_true", help="非标品不单开自动活动")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    cat = judge(a.cat_words, a.type)
    r = compute(cat, a.words, a.asins, a.budget, add_auto=not a.no_auto)
    if a.cat_words is not None:
        r["类目搜索词总数"] = a.cat_words
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0

    print("=" * 52)
    print("广告活动数量测算（三变量：目标 / 类目 / 预算）")
    print("=" * 52)
    for k in ("档位", "预算档", "建议词储备", "每组词数", "每波ASIN", "预算分配"):
        print("  %-8s %s" % (k, r[k]))
    print("  %-8s 关键词 %s + ASIN %s + 自动 %d" % (
        "活动数", r["活动数_关键词"], r["活动数_ASIN"], r["活动数_自动"]))
    print("  %-8s %s  ← 第一波就按这个开" % ("合计", r["活动数合计"]))
    print("  %-8s %s" % ("回看", r["回看窗口"]))
    print("-" * 52)
    for x in advice(r, a.asins, a.words):
        print("  ·", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())

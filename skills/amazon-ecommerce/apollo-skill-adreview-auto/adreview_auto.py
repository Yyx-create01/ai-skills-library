#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""广告复盘自动生成 —— 上传两份后台报表，直接出五块复盘。

用法:
    python3 adreview_auto.py --demo
    python3 adreview_auto.py --st search_term.csv --campaign campaign.csv --out out/review.md

（两份都给最好；只给一份也能跑，缺的那块会明说。）
只依赖标准库。
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")

COLS = {
    "term": ["search term", "search_term", "customer search term", "搜索词", "客户搜索词"],
    "campaign": ["campaign", "campaign name", "广告活动", "广告活动名称"],
    "match": ["match type", "match_type", "匹配方式", "匹配类型"],
    "hour": ["hour", "时段", "小时"],
    "imp": ["impressions", "曝光", "曝光量"],
    "clk": ["clicks", "点击", "点击量"],
    "spend": ["spend", "cost", "花费", "花费金额"],
    "sales": ["sales", "7 day total sales", "销售额", "广告销售额"],
    "orders": ["orders", "7 day total orders", "订单", "订单数"],
}


def load_rules():
    with open(RULES_PATH, encoding="utf-8") as f:
        return json.load(f)


def num(v):
    if v is None:
        return 0.0
    s = str(v).strip().replace(",", "").replace("$", "").replace("%", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def pick(header, cands):
    low = {h.strip().lower(): h for h in header}
    for c in cands:
        if c.lower() in low:
            return low[c.lower()]
    return None


def load(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        header = rd.fieldnames or []
        cm = {k: pick(header, v) for k, v in COLS.items()}
        rows = []
        for r in rd:
            def g(k):
                return num(r.get(cm[k])) if cm.get(k) else 0.0
            def s(k):
                return (r.get(cm[k]) or "").strip() if cm.get(k) else ""
            rows.append({
                "term": s("term"), "campaign": s("campaign"), "match": s("match"),
                "hour": s("hour"),
                "imp": g("imp"), "clk": g("clk"), "spend": g("spend"),
                "sales": g("sales"), "orders": g("orders"),
            })
        return rows, cm


def agg(rows):
    t = {"imp": 0.0, "clk": 0.0, "spend": 0.0, "sales": 0.0, "orders": 0.0}
    for r in rows:
        for k in t:
            t[k] += r[k]
    t["acos"] = (t["spend"] / t["sales"]) if t["sales"] else None
    t["ctr"] = (t["clk"] / t["imp"]) if t["imp"] else None
    t["cvr"] = (t["orders"] / t["clk"]) if t["clk"] else None
    t["cpc"] = (t["spend"] / t["clk"]) if t["clk"] else None
    t["roas"] = (t["sales"] / t["spend"]) if t["spend"] else None
    return t


def f_money(v):
    return "%.2f" % v


def f_pct(v):
    return "—" if v is None else "%.2f%%" % (v * 100)


def f_num(v, d=2):
    return "—" if v is None else ("%." + str(d) + "f") % v


def analyse_st(rows, th):
    scale, waste, watch = [], [], []
    for r in rows:
        if not r["term"]:
            continue
        acos = (r["spend"] / r["sales"]) if r["sales"] > 0 else None
        if r["orders"] >= th["scale_min_orders"] and acos is not None and acos <= th["scale_max_acos"]:
            scale.append({"r": r, "acos": acos})
        elif r["orders"] == 0 and r["spend"] >= th["waste_spend_min"]:
            waste.append(r)
        elif r["clk"] >= th["min_clicks_to_judge"] and (r["orders"] == 0 or (acos or 9) > th["target_acos"]):
            watch.append({"r": r, "acos": acos})
    scale.sort(key=lambda x: -x["r"]["orders"])
    waste.sort(key=lambda x: -x["spend"])
    watch.sort(key=lambda x: -(x["acos"] or 99))
    return scale, waste, watch


def by_dim(rows, key):
    d = defaultdict(lambda: {"imp": 0.0, "clk": 0.0, "spend": 0.0, "sales": 0.0, "orders": 0.0})
    for r in rows:
        k = r.get(key) or ""
        if not k:
            continue
        for f in d[k]:
            d[k][f] += r[f]
    out = []
    for k, v in d.items():
        out.append({
            "k": k, **v,
            "acos": (v["spend"] / v["sales"]) if v["sales"] else None,
            "ctr": (v["clk"] / v["imp"]) if v["imp"] else None,
            "cvr": (v["orders"] / v["clk"]) if v["clk"] else None,
            "cpc": (v["spend"] / v["clk"]) if v["clk"] else None,
        })
    return out


def budget_plan(camps, th):
    plan = []
    for c in camps:
        if c["spend"] <= 0:
            continue
        if c["acos"] is None:
            action, ratio = "暂停／重做结构（花了钱没出单）", -1.0
        elif c["acos"] <= th["scale_max_acos"] and c["orders"] >= th["scale_min_orders"]:
            action, ratio = "加预算", th["budget_step"]
        elif c["acos"] <= th["target_acos"]:
            action, ratio = "维持", 0.0
        elif c["acos"] <= th["target_acos"] * 1.5:
            action, ratio = "小幅压缩", -th["budget_step"] / 2
        else:
            action, ratio = "压缩", -th["budget_step"]
        plan.append({"c": c, "action": action, "ratio": ratio})
    plan.sort(key=lambda x: (0 if x["ratio"] > 0 else (1 if x["ratio"] == 0 else 2), -x["c"]["sales"]))
    return plan


def render(title, t, camps, st_rows, th, rl):
    L = []
    L.append("# 广告数据复盘 · %s" % title)
    L.append("")

    L.append("## 一、广告战况复盘")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("|---|---|")
    L.append("| 花费 | %s |" % f_money(t["spend"]))
    L.append("| 销售额 | %s |" % f_money(t["sales"]))
    L.append("| ACoS | %s（目标 %s） |" % (f_pct(t["acos"]), f_pct(th["target_acos"])))
    L.append("| ROAS | %s |" % f_num(t["roas"]))
    L.append("| 曝光 / 点击 | %d / %d |" % (t["imp"], t["clk"]))
    L.append("| CTR / CVR | %s / %s |" % (f_pct(t["ctr"]), f_pct(t["cvr"])))
    L.append("| CPC | %s |" % f_num(t["cpc"]))
    L.append("| 订单 | %d |" % t["orders"])
    L.append("")
    if t["acos"] is not None:
        if t["acos"] <= th["target_acos"]:
            L.append("> 整体 ACoS 在目标以内。这一轮的重点不是压成本，是**找出还能放大的词**。")
        else:
            L.append("> 整体 ACoS 高于目标 %s。先看第二节的浪费词，再决定要不要动价。"
                     % f_pct(th["target_acos"]))
    L.append("")

    if camps:
        L.append("## 二、活动层：钱花在哪、哪里有效率")
        L.append("")
        L.append("| 广告活动 | 花费 | 销售额 | ACoS | CTR | CVR | 订单 |")
        L.append("|---|---|---|---|---|---|---|")
        for c in sorted(camps, key=lambda x: -x["spend"])[:12]:
            L.append("| %s | %s | %s | %s | %s | %s | %d |"
                     % (c["k"], f_money(c["spend"]), f_money(c["sales"]), f_pct(c["acos"]),
                        f_pct(c["ctr"]), f_pct(c["cvr"]), c["orders"]))
        L.append("")

    if st_rows:
        scale, waste, watch = analyse_st(st_rows, th)
        L.append("## 三、搜索词机会分析")
        L.append("")
        L.append("### 可以放大的词（有单 + ACoS 低）")
        L.append("")
        if scale:
            L.append("| 搜索词 | 订单 | 花费 | 销售额 | ACoS | 建议 |")
            L.append("|---|---|---|---|---|---|")
            for x in scale[:10]:
                r = x["r"]
                L.append("| %s | %d | %s | %s | %s | 提价 10–20%% 或单独建活动 |"
                         % (r["term"], r["orders"], f_money(r["spend"]), f_money(r["sales"]),
                            f_pct(x["acos"])))
        else:
            L.append("本期没有同时满足「有单且有利润」的词。")
        L.append("")
        L.append("### 该处理的浪费词（花钱无单）")
        L.append("")
        if waste:
            L.append("| 搜索词 | 花费 | 点击 | 建议 |")
            L.append("|---|---|---|---|")
            total_waste = sum(r["spend"] for r in waste)
            for r in waste[:12]:
                L.append("| %s | %s | %d | 否词 / 降价观察 |" % (r["term"], f_money(r["spend"]), r["clk"]))
            L.append("")
            L.append("浪费总额约 **%s**，占花费 %s。"
                     % (f_money(total_waste), f_pct(total_waste / t["spend"] if t["spend"] else None)))
        else:
            L.append("没有达到浪费门槛的词。")
        L.append("")
        L.append("### 观察名单（点击够多但转化差）")
        L.append("")
        if watch:
            L.append("| 搜索词 | 点击 | 订单 | ACoS | 建议 |")
            L.append("|---|---|---|---|---|")
            for x in watch[:10]:
                r = x["r"]
                L.append("| %s | %d | %d | %s | 先降 10%% 出价，再看 3 天 |"
                         % (r["term"], r["clk"], r["orders"], f_pct(x["acos"])))
        else:
            L.append("没有需要观察的词。")
        L.append("")

        matches = by_dim(st_rows, "match")
        if matches:
            L.append("## 四、匹配方式分析")
            L.append("")
            L.append("| 匹配方式 | 花费 | 销售额 | ACoS | CTR | CVR |")
            L.append("|---|---|---|---|---|---|")
            for m in sorted(matches, key=lambda x: -x["spend"]):
                L.append("| %s | %s | %s | %s | %s | %s |"
                         % (m["k"], f_money(m["spend"]), f_money(m["sales"]), f_pct(m["acos"]),
                            f_pct(m["ctr"]), f_pct(m["cvr"])))
            L.append("")
        else:
            L.append("## 四、匹配方式分析")
            L.append("")
            L.append("你的搜索词报表里没有 match type / 匹配方式 列，这一节跳过。")
            L.append("")

        hours = by_dim(st_rows, "hour")
        if hours:
            def hk(x):
                try:
                    return int(float(x["k"]))
                except ValueError:
                    return 99
            hours.sort(key=hk)
            best = max(hours, key=lambda x: (x["orders"], -(x["acos"] or 9)))
            L.append("## 五、时段表现")
            L.append("")
            L.append("| 时段 | 花费 | 销售额 | ACoS | 订单 |")
            L.append("|---|---|---|---|---|")
            for h in hours[:24]:
                L.append("| %s | %s | %s | %s | %d |"
                         % (h["k"], f_money(h["spend"]), f_money(h["sales"]), f_pct(h["acos"]), h["orders"]))
            L.append("")
            L.append("订单最多的时段：**%s**（%d 单）。可以先把分时预算往这一段倾斜，别一上来全天加价。"
                     % (best["k"], best["orders"]))
            L.append("")
        else:
            L.append("## 五、时段表现")
            L.append("")
            L.append("你的报表里没有 hour / 时段 列，这一节跳过。要看时段就按小时拆一份导出。")
            L.append("")

    if camps:
        plan = budget_plan(camps, th)
        L.append("## 六、下一轮预算配置建议")
        L.append("")
        L.append("| 广告活动 | 当前花费 | ACoS | 动作 | 调整幅度 |")
        L.append("|---|---|---|---|---|")
        for p in plan:
            c = p["c"]
            if p["action"].startswith("暂停"):
                adj = "转 0"
            elif p["ratio"] == 0:
                adj = "不变"
            else:
                adj = "%+.0f%%" % (p["ratio"] * 100)
            L.append("| %s | %s | %s | %s | %s |"
                     % (c["k"], f_money(c["spend"]), f_pct(c["acos"]), p["action"], adj))
        L.append("")
        L.append("> 一次只动一档（%s），动完等 3–7 天再判断。全线一起改，出事时说不清是哪个动作造成的。"
                 % f_pct(th["budget_step"]))
        L.append("")

    L.append("## 七、这份复盘的边界")
    L.append("")
    for x in rl["limits"]:
        L.append("- %s" % x)
    L.append("")
    L.append("---")
    L.append("")
    L.append("阿波罗宇宙办公室")
    L.append("")
    return "\n".join(L)


def run(st_path, camp_path, th, rl, out_path=None, title=""):
    st_rows, st_cm = ([], {})
    camps = []
    if st_path:
        st_rows, st_cm = load(st_path)
    if camp_path:
        crows, _ = load(camp_path)
        camps = by_dim(crows, "campaign")
    base = st_rows if st_rows else crows
    t = agg(base)
    rep = render(title or os.path.basename(st_path or camp_path), t, camps, st_rows, th, rl)
    if out_path:
        d = os.path.dirname(os.path.abspath(out_path))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(rep)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--st", help="Search Term 报表 CSV")
    ap.add_argument("--campaign", help="Campaign 报表 CSV")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--target-acos", type=float, default=None)
    ap.add_argument("--out", default="out/review.md")
    a = ap.parse_args()

    rl = load_rules()
    th = dict(rl["thresholds"])
    if a.target_acos:
        th["target_acos"] = a.target_acos

    if a.demo:
        st = os.path.join(HERE, "examples", "search_terms_demo.csv")
        cp = os.path.join(HERE, "examples", "campaigns_demo.csv")
    else:
        st, cp = a.st, a.campaign
        if not st and not cp:
            ap.error("要么 --demo，要么给 --st 和／或 --campaign")

    rep = run(st, cp, th, rl, a.out)
    print(rep)
    print("\n[已保存] %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQP 品牌搜索与自然流量分析 —— 把每周 SQP 导出压成「核心词 / 增量词 / 失守词 / 新入列」四张清单。

用法:
    python3 sqp_flow.py --demo
    python3 sqp_flow.py --input my_sqp.csv --out out/sqp_report.md

输入：Brand Analytics → Search Query Performance 的导出 CSV（可含多周，week 列区分）。
只依赖标准库。
"""
import argparse
import csv
import json
import os
import sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")


def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pick_col(header, cands):
    low = {h.strip().lower(): h for h in header}
    for c in cands:
        if c.lower() in low:
            return low[c.lower()]
    return None


def num(v):
    if v is None:
        return 0.0
    s = str(v).strip().replace(",", "").replace("%", "")
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def load_rows(path, rules):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        header = rd.fieldnames or []
        cmap = {}
        for key, cands in rules["columns"].items():
            col = pick_col(header, cands)
            if col:
                cmap[key] = col
        need = ["week", "query", "imp_total", "imp_brand", "clk_total", "clk_brand"]
        missing = [k for k in need if k not in cmap]
        if missing:
            raise SystemExit("CSV 缺列：%s（现有列：%s）" % (missing, header))
        rows = []
        for r in rd:
            q = (r.get(cmap["query"]) or "").strip()
            if not q:
                continue
            rows.append({
                "week": (r.get(cmap["week"]) or "").strip(),
                "query": q,
                "imp_total": num(r.get(cmap["imp_total"])),
                "imp_brand": num(r.get(cmap["imp_brand"])),
                "clk_total": num(r.get(cmap["clk_total"])),
                "clk_brand": num(r.get(cmap["clk_brand"])),
                "cart_total": num(r.get(cmap.get("cart_total"))) if cmap.get("cart_total") else 0.0,
                "cart_brand": num(r.get(cmap.get("cart_brand"))) if cmap.get("cart_brand") else 0.0,
                "pur_total": num(r.get(cmap.get("pur_total"))) if cmap.get("pur_total") else 0.0,
                "pur_brand": num(r.get(cmap.get("pur_brand"))) if cmap.get("pur_brand") else 0.0,
            })
    return rows


def safe_div(a, b):
    return (a / b) if b else None


def pct(a, b):
    v = safe_div(a, b)
    return None if v is None else v * 100


def wow(cur, prev):
    if prev in (None, 0):
        return None
    return (cur - prev) / float(prev)


def enrich(rows):
    """按周聚合总量，算 pct_brand_* 与逐词派生指标。"""
    by_week = defaultdict(list)
    for r in rows:
        by_week[r["week"]].append(r)

    tot = {}
    for w, rs in by_week.items():
        tot[w] = {
            "imp": sum(x["imp_brand"] for x in rs),
            "clk": sum(x["clk_brand"] for x in rs),
            "cart": sum(x["cart_brand"] for x in rs),
            "pur": sum(x["pur_brand"] for x in rs),
            "imp_all": sum(x["imp_total"] for x in rs),
            "clk_all": sum(x["clk_total"] for x in rs),
            "pur_all": sum(x["pur_total"] for x in rs),
        }

    for r in rows:
        t = tot[r["week"]]
        r["pct_brand_imp"] = pct(r["imp_brand"], t["imp"]) or 0.0
        r["pct_brand_clk"] = pct(r["clk_brand"], t["clk"]) or 0.0
        r["pct_brand_cart"] = pct(r["cart_brand"], t["cart"]) or 0.0
        r["pct_brand_pur"] = pct(r["pur_brand"], t["pur"]) or 0.0
        r["imp_share"] = pct(r["imp_brand"], r["imp_total"]) or 0.0
        r["clk_share"] = pct(r["clk_brand"], r["clk_total"]) or 0.0
        r["pur_rate"] = pct(r["pur_brand"], r["clk_brand"]) or 0.0
        r["pur_share"] = pct(r["pur_brand"], r["pur_total"]) or 0.0
        r["clk_rate_brand"] = pct(r["clk_brand"], r["imp_brand"]) or 0.0
        r["clk_rate_all"] = pct(r["clk_total"], r["imp_total"]) or 0.0
        # conv_ratio = 品牌购买份额 ÷ 品牌曝光份额
        # 两者都是「占大盘的比」，量级一致：≈1 说明买的人和看你的人成比例；
        # >1 说明这个词的成交比你露脸的比例更高——有人在买，你却没怎么出现。
        ratio = safe_div(r["pur_share"], r["imp_share"])
        r["conv_ratio"] = ratio if ratio is not None else 0.0
    return by_week, tot


def analyse(rows, rules):
    th = rules["thresholds"]
    by_week, tot = enrich(rows)
    weeks = sorted(by_week.keys())
    cur_w = weeks[-1]
    prev_w = weeks[-2] if len(weeks) > 1 else None

    cur = {r["query"]: r for r in by_week[cur_w]}
    prev = {r["query"]: r for r in by_week[prev_w]} if prev_w else {}

    # 一、总览
    overview = {}
    for k, label in (("imp", "品牌曝光"), ("clk", "品牌点击"), ("pur", "品牌购买")):
        c, p = tot[cur_w][k], (tot[prev_w][k] if prev_w else None)
        brand_w = wow(c, p)
        mall_key = {"imp": "imp_all", "clk": "clk_all", "pur": "pur_all"}[k]
        market_w = None
        if prev_w:
            market_w = wow(tot[cur_w][mall_key], tot[prev_w][mall_key])
        rel = safe_div(brand_w, market_w) if (brand_w is not None and market_w not in (None, 0)) else None
        if brand_w is None:
            verdict = "上周没有这一层数据"
        elif market_w is None:
            verdict = "大盘环比无法计算（上周大盘为 0）"
        elif brand_w >= 0 and market_w >= 0:
            if rel is None:
                verdict = "与大盘同步"
            elif rel > th["relative_lead"]:
                verdict = "比大盘涨得快"
            elif rel >= th["relative_sync_lo"]:
                verdict = "与大盘同步"
            else:
                verdict = "在涨，但比大盘慢（相对失血）"
        elif brand_w < 0 and market_w < 0:
            if rel is None:
                verdict = "与大盘同步下跌"
            elif rel > th["relative_lead"]:
                verdict = "比大盘跌得快"
            elif rel >= th["relative_sync_lo"]:
                verdict = "随市场正常下滑"
            else:
                verdict = "比大盘跌得慢（抗跌）"
        elif brand_w >= 0 > market_w:
            verdict = "逆势上涨，在抢份额"
        else:
            verdict = "逆势下跌，市场在涨你在失守"
        overview[label] = {"brand_wow": brand_w, "market_wow": market_w, "rel": rel, "verdict": verdict}

    # 二、核心词（品牌购买占比）
    core = sorted([r for r in cur.values() if r["pct_brand_pur"] >= th["core_pct_min"]],
                  key=lambda r: -r["pct_brand_pur"])

    # 三、增量机会词（排除已经在核心词里的，避免一张词同时在两张榜上）
    core_q = set(r["query"] for r in cur.values() if r["pct_brand_pur"] >= th["core_pct_min"])
    opp = sorted([r for r in cur.values()
                  if r["conv_ratio"] >= th["conv_ratio_min"]
                  and r["imp_total"] >= th["min_imp_total"]
                  and r["query"] not in core_q],
                 key=lambda r: -r["conv_ratio"])

    # 四、失守词：大盘涨、品牌跌
    lost = []
    for q, r in cur.items():
        p = prev.get(q)
        if not p:
            continue
        m = wow(r["clk_total"], p["clk_total"])
        b = wow(r["clk_brand"], p["clk_brand"])
        if m is None or b is None:
            continue
        if m > 0 and b < 0:
            lost.append({"q": q, "brand_wow": b, "market_wow": m,
                         "delta_clk": r["clk_brand"] - p["clk_brand"]})
    lost.sort(key=lambda x: x["delta_clk"])

    # 五、新入列 / 跌出列
    new_terms = [q for q in cur if q not in prev]
    dropped = [q for q in prev if q not in cur]

    # 六、Top5 稳定高价值词
    weeks_of = defaultdict(int)
    shares = defaultdict(list)
    for r in rows:
        weeks_of[r["query"]] += 1
        shares[r["query"]].append(r["imp_share"])
    if weeks_of:
        mx = max(weeks_of.values())
        cand = [q for q, n in weeks_of.items() if n == mx]
        cand.sort(key=lambda q: -(sum(shares[q]) / len(shares[q])))
        top5 = cand[: th["top5_n"]]
    else:
        top5 = []

    # 七、漏斗诊断（本周 vs 大盘）
    funnel = []
    if cur:
        timp = sum(r["imp_total"] for r in cur.values())
        tclk = sum(r["clk_total"] for r in cur.values())
        tcart = sum(r["cart_total"] for r in cur.values())
        tp = sum(r["pur_total"] for r in cur.values())
        bimp = sum(r["imp_brand"] for r in cur.values())
        bclk = sum(r["clk_brand"] for r in cur.values())
        bcart = sum(r["cart_brand"] for r in cur.values())
        bp = sum(r["pur_brand"] for r in cur.values())
        layers = [
            ("曝光→点击（CTR）", pct(bclk, bimp), pct(tclk, timp)),
            ("点击→加购", pct(bcart, bclk), pct(tcart, tclk)),
            ("加购→购买", pct(bp, bcart), pct(tp, tcart)),
            ("点击→购买（整体转化）", pct(bp, bclk), pct(tp, tclk)),
        ]
        for name, mine, market in layers:
            gap = None if (mine is None or market is None) else mine - market
            funnel.append({"layer": name, "brand": mine, "market": market, "gap": gap})
    return {
        "weeks": weeks, "cur": cur, "prev": prev, "tot": tot,
        "overview": overview, "core": core, "opp": opp, "lost": lost,
        "new": new_terms, "dropped": dropped, "top5": top5,
        "shares": shares, "funnel": funnel, "th": th,
    }


def fm(v, digits=1, suffix=""):
    if v is None:
        return "—"
    if isinstance(v, float):
        return ("%." + str(digits) + "f") % v + suffix
    return str(v)


def fp(v):
    if v is None:
        return "—"
    return ("%+.1f%%" % (v * 100))


def render(a, rules):
    L = []
    cur_w = a["weeks"][-1] if a["weeks"] else "?"
    prev_w = a["weeks"][-2] if len(a["weeks"]) > 1 else None
    L.append("# SQP 品牌搜索与自然流量分析")
    L.append("")
    L.append("- 本周：%s%s" % (cur_w, ("　对比上周：" + prev_w) if prev_w else "（只有一周数据，环比留空）"))
    L.append("- 分析词数：本周 %d 个" % len(a["cur"]))
    L.append("")

    L.append("## 一、先看结论：这周是强是弱")
    L.append("")
    L.append("| 指标 | 品牌环比 | 大盘环比 | 相对比 | 判定 |")
    L.append("|---|---|---|---|---|")
    for label, o in a["overview"].items():
        L.append("| %s | %s | %s | %s | %s |"
                 % (label, fp(o["brand_wow"]), fp(o["market_wow"]),
                    ("%.2fx" % o["rel"]) if o["rel"] is not None else "—", o["verdict"]))
    L.append("")
    L.append("> 只看自己涨跌容易误判：大盘涨 25% 而你跌 15%，比大盘跌 20% 你也跌 15% 更危险。")
    L.append("")

    L.append("## 二、核心词：现在的业绩压在哪（按品牌购买占比）")
    L.append("")
    if a["core"]:
        L.append("| 搜索词 | 品牌购买占比 | 品牌曝光占比 | 购买率 | 大盘曝光 | 该做什么 |")
        L.append("|---|---|---|---|---|---|")
        for r in a["core"][:10]:
            act = "守住" if r["imp_share"] >= 1 else "品牌曝光太薄，先补曝光"
            L.append("| %s | %s | %s | %s | %s | %s |"
                     % (r["query"], fm(r["pct_brand_pur"], 1, "%"), fm(r["imp_share"], 2, "%"),
                        fm(r["pur_rate"], 2, "%"), int(r["imp_total"]), act))
    else:
        L.append("本周没有品牌购买占比 ≥ %s%% 的词——说明成交非常分散，或品牌在这个类目还很轻。"
                 % fm(a["th"]["core_pct_min"], 0))
    L.append("")

    L.append("## 三、增量机会词：意图强、你却没露出来（conv_ratio ≥ %.1f）" % a["th"]["conv_ratio_min"])
    L.append("")
    if a["opp"]:
        L.append("| 搜索词 | conv_ratio | 品牌曝光占比 | 购买率 | 大盘曝光 | 怎么用 |")
        L.append("|---|---|---|---|---|---|")
        for r in a["opp"][:8]:
            L.append("| %s | %.2f | %s | %s | %s | 补布局：标题/后台词/长尾投放 |"
                     % (r["query"], r["conv_ratio"], fm(r["imp_share"], 2, "%"),
                        fm(r["pur_rate"], 2, "%"), int(r["imp_total"])))
        L.append("")
        L.append("> conv_ratio = 品牌购买份额 ÷ 品牌曝光份额。≈1 说明成交和你露脸的比例一致；"
                 "> 1 说明「这个词有人买，你却没怎么出现」。比值特别大的先看大盘量级——"
                 "分母（曝光份额）太小会把比值抬得很高，商业价值未必大。")
    else:
        L.append("本周没有符合条件的词（可能品牌在本周词表里曝光份额已经不低）。")
    L.append("")

    L.append("## 四、失守词：大盘在涨，你在掉")
    L.append("")
    if a["lost"]:
        L.append("| 搜索词 | 品牌点击环比 | 大盘点击环比 | 少了多少点击 |")
        L.append("|---|---|---|---|")
        for x in a["lost"][:10]:
            L.append("| %s | %s | %s | %d |" % (x["q"], fp(x["brand_wow"]), fp(x["market_wow"]), x["delta_clk"]))
        L.append("")
        L.append("> 这一组优先于所有涨跌榜单处理：市场在扩而你在掉，等于在丢份额。")
    else:
        L.append("本周没有「大盘涨、品牌跌」的词。")
    L.append("")

    L.append("## 五、新入列 / 跌出列（预警，不是热榜）")
    L.append("")
    L.append("- 新入列（%d）：%s" % (len(a["new"]), "、".join(a["new"][:12]) or "无"))
    L.append("- 跌出列（%d）：%s" % (len(a["dropped"]), "、".join(a["dropped"][:12]) or "无"))
    L.append("")
    L.append("> SQP 每周只给你重点词，不是全量词表。所以「新入列」不等于第一次出现，"
             "只说明它这周进了值得关注的范围——季节词、趋势词、竞品在推的方向，通常先在这里冒头。")
    L.append("")

    L.append("## 六、Top5 稳定高价值词（出现周数最多 + 品牌曝光份额最高）")
    L.append("")
    if a["top5"]:
        L.append("| 搜索词 | 出现周数 | 平均品牌曝光份额 |")
        L.append("|---|---|---|")
        for q in a["top5"]:
            sh = a["shares"][q]
            L.append("| %s | %d | %.2f%% |" % (q, len(sh), sum(sh) / len(sh)))
        L.append("")
        L.append("> 这五个词是基本盘。看的不是流量大小，而是**品牌曝光占比那条线有没有在往下走**——"
                 "大盘涨而占比跌，说明池子变大你没吃到。")
    else:
        L.append("周数不足，无法判定稳定词。")
    L.append("")

    L.append("## 七、漏斗诊断：断在哪一层")
    L.append("")
    if a["funnel"]:
        L.append("| 层 | 你 | 大盘 | 差 | 读法 |")
        L.append("|---|---|---|---|---|")
        for f in a["funnel"]:
            if f["gap"] is None:
                read = "数据不足"
            elif f["gap"] < -0.5:
                read = "这一层明显弱于市场，先修这里"
            elif f["gap"] > 0.5:
                read = "强于市场"
            else:
                read = "与市场持平"
            L.append("| %s | %s | %s | %s | %s |"
                     % (f["layer"], fm(f["brand"], 2, "%"), fm(f["market"], 2, "%"),
                        ("%+.2fpp" % f["gap"]) if f["gap"] is not None else "—", read))
        L.append("")
        L.append("> 顺序永远是：先看有没有曝光，再看被没被点，再看加购，最后看买。"
                 "曝光都进不来的词，谈转化率没有意义。")
    L.append("")

    L.append("## 八、动作清单")
    L.append("")
    n = 0
    for x in a["lost"][:3]:
        n += 1
        L.append("%d. **救 %s**：大盘在涨你在掉，先去前台看这个搜索词下你的位置与被谁挤掉，"
                 "再决定是加投放还是改页面承接。" % (n, x["q"]))
    for r in a["opp"][:3]:
        n += 1
        L.append("%d. **吃 %s**：购买率 %s、品牌曝光只占 %s，把词放进后台与长尾投放，"
                 "看两周后曝光份额有没有动。" % (n, r["query"], fm(r["pur_rate"], 2, "%"),
                                          fm(r["imp_share"], 2, "%")))
    for r in a["core"][:2]:
        n += 1
        L.append("%d. **守 %s**：品牌购买占比 %s，是现在的饭碗；这一词的页面、库存、价格先别乱动。"
                 % (n, r["query"], fm(r["pct_brand_pur"], 1, "%")))
    if a["new"]:
        n += 1
        L.append("%d. **看新词**：%s 这周刚进表，先观察两三周是季节还是趋势，别急着下预算。"
                 % (n, "、".join(a["new"][:3])))
    if n == 0:
        L.append("本周没有需要立刻动的项。")
    L.append("")

    L.append("## 九、这套数据的边界")
    L.append("")
    for x in rules["limits"]:
        L.append("- %s" % x)
    L.append("")
    L.append("---")
    L.append("")
    L.append("阿波罗宇宙办公室")
    L.append("")
    return "\n".join(L)


def run(path, rules, out_path=None):
    rows = load_rows(path, rules)
    a = analyse(rows, rules)
    rep = render(a, rules)
    if out_path:
        d = os.path.dirname(os.path.abspath(out_path))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(rep)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="SQP 导出 CSV")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out", default="out/sqp_report.md")
    a = ap.parse_args()
    if a.demo:
        path = os.path.join(HERE, "examples", "sqp_demo.csv")
    elif a.input:
        path = a.input
    else:
        ap.error("要么 --demo，要么 --input my_sqp.csv")
    rules = load_rules()
    rep = run(path, rules, a.out)
    print(rep)
    print("\n[已保存] %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())

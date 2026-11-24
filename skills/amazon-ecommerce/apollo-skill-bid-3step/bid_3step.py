#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调价三步法 —— 先分层再动价：不出单 → 高 ACoS 低影响 → 核心流量不碰。

用法:
    python3 bid_3step.py --demo
    python3 bid_3step.py --input my_campaigns.csv --target-acos 0.20 --out out/bid_report.md

输入：广告活动/投放层级的报表（至少含 spend、sales、orders；有 acos 更好）。
只依赖标准库。
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")

COLS = {
    "name": ["campaign", "campaign name", "targeting", "keyword", "广告活动", "投放", "关键词"],
    "spend": ["spend", "cost", "花费", "花费金额"],
    "sales": ["sales", "7 day total sales", "销售额", "广告销售额"],
    "orders": ["orders", "7 day total orders", "订单", "订单数"],
    "clicks": ["clicks", "点击"],
    "impressions": ["impressions", "曝光"],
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


def load_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        header = rd.fieldnames or []
        cm = {k: pick(header, v) for k, v in COLS.items()}
        if not cm["spend"] or not cm["sales"]:
            raise SystemExit("CSV 至少要有花费与销售额两列（现有：%s）" % header)
        rows = []
        for r in rd:
            name = (r.get(cm["name"]) or "").strip() if cm.get("name") else "row"
            if not name:
                continue
            spend = num(r.get(cm["spend"]))
            sales = num(r.get(cm["sales"]))
            orders = num(r.get(cm["orders"])) if cm.get("orders") else 0.0
            rows.append({
                "name": name, "spend": spend, "sales": sales, "orders": orders,
                "clicks": num(r.get(cm["clicks"])) if cm.get("clicks") else 0.0,
                "acos": (spend / sales) if sales > 0 else None,
            })
    return rows


def analyse(rows, th):
    total_spend = sum(r["spend"] for r in rows)
    total_sales = sum(r["sales"] for r in rows)
    total_orders = sum(r["orders"] for r in rows)
    overall_acos = (total_spend / total_sales) if total_sales else None

    by_sales = sorted(rows, key=lambda r: -r["sales"])
    core, cum = [], 0.0
    for r in by_sales:
        if r["sales"] <= 0:
            continue
        if cum / total_sales >= th["core_cum_sales"] and len(core) >= 1:
            break
        core.append(r)
        cum += r["sales"]
    core_names = set(r["name"] for r in core)

    l1 = [r for r in rows if r["orders"] <= 0 and r["spend"] > 0]
    l2 = [r for r in rows if r["orders"] > 0 and r["name"] not in core_names
          and (r["acos"] or 0) > th["target_acos"]]
    l4 = [r for r in rows if r["orders"] > 0 and r["name"] not in core_names
          and (r["acos"] or 0) <= th["target_acos"]]

    top5_share = (sum(r["sales"] for r in by_sales[:th["core_top_n"]]) / total_sales) if total_sales else 0
    l1_spend_share = (sum(r["spend"] for r in l1) / total_spend) if total_spend else 0
    l2_sales_share = (sum(r["sales"] for r in l2) / total_sales) if total_sales else 0

    stable = (total_orders >= th["stable_min_orders"]) and (top5_share >= th["stable_core_share"])

    # 第一步：不出单花费要压到上限以下
    cut_needed = max(0.0, sum(r["spend"] for r in l1) - th["no_order_spend_cap"] * total_spend)

    # 第二步：高 ACoS 层按销售额占比升序，逐条给幅度，累计订单影响不超上限
    l2_sorted = sorted(l2, key=lambda r: r["sales"] / total_sales if total_sales else 0)
    plan, impact = [], 0.0
    for r in l2_sorted:
        step = th["step_max"]
        this_impact = step * th["order_elasticity"] * (r["orders"] / total_orders if total_orders else 0)
        if impact + this_impact > th["max_volume_impact"]:
            step = th["step_min"]
            this_impact = step * th["order_elasticity"] * (r["orders"] / total_orders if total_orders else 0)
        if impact + this_impact > th["max_volume_impact"]:
            plan.append({"row": r, "step": None, "impact": 0.0, "hold": True})
            continue
        plan.append({"row": r, "step": step, "impact": this_impact, "hold": False})
        impact += this_impact

    return {
        "rows": rows, "total_spend": total_spend, "total_sales": total_sales,
        "total_orders": total_orders, "overall_acos": overall_acos,
        "core": core, "l1": l1, "l2": l2, "l4": l4,
        "top5_share": top5_share, "l1_spend_share": l1_spend_share,
        "l2_sales_share": l2_sales_share, "stable": stable,
        "cut_needed": cut_needed, "plan": plan, "impact": impact,
        "th": th,
    }


def money(v):
    return "%.2f" % v


def pctf(v):
    return "—" if v is None else "%.2f%%" % (v * 100)


def render(a, rules):
    th = a["th"]
    L = []
    L.append("# 调价三步法报告")
    L.append("")
    L.append("- 投放数：%d　总花费：%s　总销售额：%s　整体 ACoS：%s"
             % (len(a["rows"]), money(a["total_spend"]), money(a["total_sales"]),
                pctf(a["overall_acos"])))
    L.append("- 目标 ACoS：%s" % pctf(th["target_acos"]))
    L.append("")

    L.append("## 〇、先判断这一轮到底能不能调")
    L.append("")
    L.append("| 判据 | 数值 | 门槛 | 结论 |")
    L.append("|---|---|---|---|")
    L.append("| 总订单量 | %d | ≥ %d | %s |"
             % (a["total_orders"], th["stable_min_orders"], "达标" if a["total_orders"] >= th["stable_min_orders"] else "不足"))
    L.append("| 前 %d 投放销售额占比 | %s | ≥ %s | %s |"
             % (th["core_top_n"], pctf(a["top5_share"]), pctf(th["stable_core_share"]),
                "达标" if a["top5_share"] >= th["stable_core_share"] else "偏分散"))
    L.append("")
    if a["stable"]:
        L.append("**%s**" % rules["phases"]["stable"])
    else:
        L.append("**%s**" % rules["phases"]["test"])
    L.append("")

    L.append("## 一、分层：钱到底花在哪一层")
    L.append("")
    L.append("| 层 | 投放数 | 花费 | 花费占比 | 销售额 | 销售额占比 | 该怎么动 |")
    L.append("|---|---|---|---|---|---|---|")
    def share(x, y):
        return pctf(x / y) if y else "—"
    L.append("| ① 不出单 | %d | %s | %s | 0.00 | 0.00%% | 先砍这层，砍完不影响订单 |"
             % (len(a["l1"]), money(sum(r["spend"] for r in a["l1"])),
                share(sum(r["spend"] for r in a["l1"]), a["total_spend"])))
    L.append("| ② 高 ACoS 有效流量 | %d | %s | %s | %s | %s | 只动销售额占比小的部分 |"
             % (len(a["l2"]), money(sum(r["spend"] for r in a["l2"])),
                share(sum(r["spend"] for r in a["l2"]), a["total_spend"]),
                money(sum(r["sales"] for r in a["l2"])), pctf(a["l2_sales_share"])))
    L.append("| ③ 核心流量 | %d | %s | %s | %s | %s | 不动，或极小调整 |"
             % (len(a["core"]), money(sum(r["spend"] for r in a["core"])),
                share(sum(r["spend"] for r in a["core"]), a["total_spend"]),
                money(sum(r["sales"] for r in a["core"])), pctf(a["top5_share"])))
    L.append("| ④ 健康投放 | %d | %s | %s | %s | %s | 维持 |"
             % (len(a["l4"]), money(sum(r["spend"] for r in a["l4"])),
                share(sum(r["spend"] for r in a["l4"]), a["total_spend"]),
                money(sum(r["sales"] for r in a["l4"])),
                share(sum(r["sales"] for r in a["l4"]), a["total_sales"])))
    L.append("")
    L.append("> 顺序不能反。先动核心流量 = 主动切断订单来源，ACoS 会降，但单量会塌。")
    L.append("")

    L.append("## 二、第一步：把不出单花费压到 %s 以内" % pctf(th["no_order_spend_cap"]))
    L.append("")
    if a["l1"]:
        L.append("当前不出单花费占比 %s，需要削减约 **%s**。"
                 % (pctf(a["l1_spend_share"]), money(a["cut_needed"])))
        L.append("")
        if a["cut_needed"] < 0.01 * a["total_spend"]:
            L.append("已经在阈值内（%s ≤ %s），这一层本轮不用动，直接进第二步。"
                     % (pctf(a["l1_spend_share"]), pctf(th["no_order_spend_cap"])))
            L.append("")
        else:
            L.append("| 投放 | 花费 | 点击 | 动作 |")
            L.append("|---|---|---|---|")
            for r in sorted(a["l1"], key=lambda x: -x["spend"])[:10]:
                act = "暂停" if r["spend"] < a["cut_needed"] else "降价 20% + 观察 3 天"
                L.append("| %s | %s | %d | %s |" % (r["name"], money(r["spend"]), int(r["clicks"]), act))
            L.append("")
            L.append("> 这一层的特殊之处：砍它不产单，只改善结构。所以它永远是第一步，没有回撤风险。")
    else:
        L.append("没有不出单却花钱的投放，这一层不用动，直接进第二步。")
    L.append("")

    L.append("## 三、第二步：高 ACoS 层，只动影响小的")
    L.append("")
    if a["plan"]:
        L.append("| 顺序 | 投放 | 花费 | 销售额 | ACoS | 建议幅度 | 预估订单影响 |")
        L.append("|---|---|---|---|---|---|---|")
        for i, p in enumerate(a["plan"], 1):
            r = p["row"]
            step = "本轮不动" if p.get("hold") else "降价 %d%%" % round(p["step"] * 100)
            L.append("| %d | %s | %s | %s | %s | %s | %s |"
                     % (i, r["name"], money(r["spend"]), money(r["sales"]),
                        pctf(r["acos"]), step, pctf(p["impact"]) if p["impact"] else "0.00%"))
        L.append("")
        L.append("整轮预估销量影响：**%s**（上限 %s）。超过上限的条自动转「本轮不动」。"
                 % (pctf(a["impact"]), pctf(th["max_volume_impact"])))
        L.append("")
        L.append("> 弹性按「降 10% 价 ≈ 掉 5% 单」保守估（rules.json 的 order_elasticity）。"
                 "你要更保守就把它调到 0.8。")
    else:
        L.append("没有落在高 ACoS 层的投放（或它们都在核心层里），这一层不用动。")
    L.append("")

    L.append("## 四、第三步：核心流量不动，只做保护")
    L.append("")
    if a["core"]:
        L.append("| 核心投放 | 花费 | 销售额 | ACoS | 销售额占比 |")
        L.append("|---|---|---|---|---|")
        for r in a["core"]:
            share_s = (r["sales"] / a["total_sales"]) if a["total_sales"] else 0
            L.append("| %s | %s | %s | %s | %s |"
                     % (r["name"], money(r["spend"]), money(r["sales"]), pctf(r["acos"]), pctf(share_s)))
        L.append("")
        L.append("> 高 ACoS 不等于该优化。它承担订单时，首先是流量资产，其次才是成本问题。")
    L.append("")

    L.append("## 五、复盘跟踪：三个维度自查")
    L.append("")
    L.append("| 维度 | 问自己一句 | 不对时的信号 |")
    L.append("|---|---|---|")
    L.append("| 优化的项目 | 我动的这一层，是不是当前 ACoS 的主因？ | 动了半天，整体 ACoS 没动 |")
    L.append("| 优化的步长 | 这次力度是不是太大／太小？ | 花费降了但单量掉得更多 |")
    L.append("| 优化的频率 | 是不是调得太勤／太久没调？ | 每周都在改，或者一个月没动 |")
    L.append("")
    L.append("建议节奏：**每 3–7 天看一次，一次只动一层**，动完至少等 3 天再判断。")
    L.append("")

    L.append("## 六、这套方法的边界")
    L.append("")
    for x in rules["limits"]:
        L.append("- %s" % x)
    L.append("")
    L.append("---")
    L.append("")
    L.append("阿波罗宇宙办公室")
    L.append("")
    return "\n".join(L)


def run(path, rules, out_path=None, target=None):
    th = dict(rules["thresholds"])
    if target:
        th["target_acos"] = target
    rows = load_rows(path)
    a = analyse(rows, th)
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
    ap.add_argument("--input")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--target-acos", type=float, default=None, help="如 0.20")
    ap.add_argument("--out", default="out/bid_report.md")
    a = ap.parse_args()
    if a.demo:
        path = os.path.join(HERE, "examples", "campaigns_demo.csv")
    elif a.input:
        path = a.input
    else:
        ap.error("要么 --demo，要么 --input my_campaigns.csv")
    rules = load_rules()
    rep = run(path, rules, a.out, a.target_acos)
    print(rep)
    print("\n[已保存] %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())

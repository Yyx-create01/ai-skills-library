#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""广告账户结构透视 · 三层归类 + 双视角透视 + 名称/实际交叉校验

把亚马逊广告「投放报告」（或 Bulk 表）按「钱实际花在哪一层」重新归类：
探索层 / 承接层 / 防守层，输出活动视角 + 账户视角两张透视，
并把「活动名称暗示的角色」与「实际花费主导层」不一致的活动挑出来。

只做诊断，不改价、不改预算、不承诺效果。

用法
  python3 scripts/account_structure.py --input 投放报告.csv --outdir out
  python3 scripts/account_structure.py --input 报告.xlsx --outdir out --config rules/config.json
  python3 scripts/account_structure.py --demo          # 用 demo/ 里的脱敏数据跑一遍

输出（outdir）
  00_summary.md            人读的结论页
  01_campaign_view.csv           每个活动 × 每层的花费/占比/ACoS
  02_account_view.csv           三层汇总（花费占比、ACoS 一律重算）
  03_dominant_layer.csv         每个活动的主导层 + 名称标签层 + 是否一致
  04_name_mismatch.csv   只看对不上的那些活动
  05_structure_pivot.xlsx          上面几张表的合计版（装了 openpyxl 才会生成）

边界
  · ACoS = 汇总花费 / 汇总销售额 之后取倒数，绝不把各活动 ACoS 求平均
  · 三层比例是「拓词型账户」的内部观察参考，不是亚马逊官方健康线
  · 品类、阶段、目标不同，结构没有统一标准答案
"""

import argparse
import csv
import json
import os
import sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)

UNKNOWN = "未判定"


# ---------------------------------------------------------------- 基础工具

def load_config(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def norm(v):
    return ("" if v is None else str(v)).strip()


def norm_low(v):
    return norm(v).lower().replace("（", "(").replace("）", ")").replace(" ", "")


def to_num(v):
    """把 '$1,234.50' / '12.3%' / '' 都能吃进来。"""
    s = norm(v)
    if not s:
        return 0.0
    s = s.replace("$", "").replace(",", "").replace("¥", "").replace(" ", "")
    pct = s.endswith("%")
    if pct:
        s = s[:-1]
    try:
        x = float(s)
    except ValueError:
        return 0.0
    return x / 100.0 if pct else x


def read_table(path):
    """CSV / TSV / XLSX -> (表头 list, 行 list[dict])"""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            sys.exit("缺少 openpyxl：先 pip install openpyxl，或把报告另存为 CSV 再跑。")
        wb = load_workbook(path, data_only=True, read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            sys.exit("Excel 是空的。")
        head = [norm(h) for h in rows[0]]
        out = []
        for r in rows[1:]:
            if all(c is None or norm(c) == "" for c in r):
                continue
            out.append({head[i]: r[i] for i in range(min(len(head), len(r)))})
        return head, out

    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc, newline="") as fh:
                sample = fh.read(4096)
                fh.seek(0)
                delim = "\t" if sample.count("\t") > sample.count(",") else ","
                rd = csv.DictReader(fh, delimiter=delim)
                head = [norm(h) for h in (rd.fieldnames or [])]
                rows = [{norm(k): v for k, v in r.items() if k is not None} for r in rd]
            if head:
                return head, rows
        except UnicodeDecodeError:
            continue
    sys.exit(f"读不了这个文件（编码不认识）：{path}")


def pick(head, aliases, label=""):
    """按别名找列；找不到返回 None，不抛异常（有的报告没有层级列）。"""
    lut = {norm_low(h): h for h in head}
    for a in aliases:
        if norm_low(a) in lut:
            return lut[norm_low(a)]
    return None


def need(head, aliases, label):
    c = pick(head, aliases)
    if c is None:
        sys.exit(f"缺列：{label}（可接受的叫法：{' / '.join(aliases[:4])}…）")
    return c


# ---------------------------------------------------------------- 归类

def hit(v, vocab):
    s = norm_low(v)
    if not s:
        return False
    return any(norm_low(w) in s for w in vocab)


def classify(row, cfg, col):
    """返回 (层 key, 判定依据)。规则顺序 = 先看投放对象，再看匹配方式。

    col = 已解析好的「字段 -> 真实表头」映射；某字段没找到时值是 None。
    """
    def gv(field):
        c = col.get(field)
        return norm(row.get(c, "")) if c else ""

    vm = cfg["value_map"]
    ttype = norm_low(gv("targeting_type"))
    match = norm_low(gv("match_type"))
    target = gv("targeting")

    # ① 自动投放：匹配方式常为空，只能靠投放类型认
    if hit(ttype, vm["auto"]):
        return "explore", "投放类型=自动投放"
    # ② 商品定向（含竞品 ASIN）
    if hit(ttype, vm["product"]):
        return "defend", "投放类型=商品定向"
    # ③ 品牌词（关键词形态，但词本身是品牌）
    brands = [b for b in cfg.get("brand_words", []) if norm(b)]
    low = target.lower()
    for b in brands:
        if b.lower() in low:
            return "defend", f"命中品牌词「{b}」"
    # ④ 关键词：看匹配方式
    if hit(match, vm["exact"]):
        return "convert", "精准匹配"
    if hit(match, vm["broad"]) or hit(match, vm["phrase"]):
        return "explore", "广泛/词组匹配"
    if hit(ttype, vm["keyword"]):
        return "unknown", "关键词投放但匹配方式为空"
    return "unknown", "投放类型与匹配方式都认不出"


def name_layer(campaign, cfg):
    """从活动名称里的 RES / PER / BRAND 这类标签读出「原本想让它做什么」。"""
    s = norm(campaign).upper()
    for lk, tags in cfg.get("name_tags", {}).items():
        for t in tags:
            if norm(t).upper() and norm(t).upper() in s:
                return lk, norm(t).upper()
    return None, None


# ---------------------------------------------------------------- 主流程

def layer_filter(rows, head, cfg):
    """Bulk 表会把同一笔花费在活动/广告组/关键词多层各写一遍 -> 只留最细一层，防重复计。"""
    col = cfg["columns"]
    lc = pick(head, col["level"])
    if not lc:
        return rows, None
    vals = OrderedDict()
    for r in rows:
        vals[norm(r.get(lc, ""))] = vals.get(norm(r.get(lc, "")), 0) + 1
    if len(vals) <= 1:
        return rows, None
    deep = ("关键词", "投放", "商品定向", "targeting", "keyword", "asins", "asin")
    keep = [v for v in vals if hit(v, deep)]
    if not keep:
        return rows, f"层级列有 {len(vals)} 种值但认不出最细一层，已按原样计算（注意重复计费）"
    kept = [r for r in rows if hit(norm(r.get(lc, "")), deep)]
    return kept, f"层级列有 {len(vals)} 种值，已只保留最细层（{', '.join(keep)}），防同一笔花费重复计"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--config", default=None)
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()

    if a.config is None:
        a.config = (os.path.join(PKG, "demo", "demo_config.json") if a.demo
                    else os.path.join(PKG, "rules", "config.json"))
    cfg = load_config(a.config)
    src = a.input
    if a.demo and not src:
        src = os.path.join(PKG, "demo", "demo_campaigns.csv")
    if not src or not os.path.exists(src):
        sys.exit("要 --input <报告> 或 --demo")

    head, rows = read_table(src)
    col = cfg["columns"]
    C = {
        "campaign": need(head, col["campaign"], "广告活动"),
        "spend": need(head, col["spend"], "花费"),
        "sales": need(head, col["sales"], "销售额"),
        "orders": pick(head, col["orders"]),
        "targeting_type": pick(head, col["targeting_type"]),
        "match_type": pick(head, col["match_type"]),
        "targeting": pick(head, col["targeting"]),
    }
    c_camp, c_spend, c_sales, c_orders = C["campaign"], C["spend"], C["sales"], C["orders"]

    rows, level_note = layer_filter(rows, head, cfg)

    # ---- 逐行归类 + 活动×层 汇总
    cells = OrderedDict()   # (campaign, layer_key) -> dict
    reasons = {}
    unknown_rows = 0
    for r in rows:
        lk, why = classify(r, cfg, C)
        reasons[why] = reasons.get(why, 0) + 1
        if lk == "unknown":
            unknown_rows += 1
        camp = norm(r.get(c_camp)) or "(空活动名)"
        k = (camp, lk)
        d = cells.setdefault(k, {"spend": 0.0, "sales": 0.0, "orders": 0.0, "n": 0})
        d["spend"] += to_num(r.get(c_spend))
        d["sales"] += to_num(r.get(c_sales))
        if c_orders:
            d["orders"] += to_num(r.get(c_orders))
        d["n"] += 1

    L = cfg["layers"]

    # ---- 活动视角
    by_camp = OrderedDict()
    for (camp, lk), d in cells.items():
        by_camp.setdefault(camp, {})[lk] = d
    activity = []
    dominate = []
    for camp, layers in by_camp.items():
        tot_spend = sum(v["spend"] for v in layers.values()) or 0.0
        dom_lk = max(layers.items(), key=lambda kv: kv[1]["spend"])[0]
        nl, tag = name_layer(camp, cfg)
        if nl is None:
            verdict = "无标签"
        elif nl == dom_lk:
            verdict = "一致"
        else:
            verdict = "不一致"
        for lk, d in layers.items():
            activity.append({
                "广告活动": camp,
                "结构层": L.get(lk, lk),
                "花费": round(d["spend"], 2),
                "活动内占比": round(d["spend"] / tot_spend, 4) if tot_spend else 0,
                "销售额": round(d["sales"], 2),
                "订单量": round(d["orders"], 0),
                "ACoS": round(d["spend"] / d["sales"], 4) if d["sales"] else "",
                "投放行数": d["n"],
                "主导层": L.get(dom_lk, dom_lk),
                "名称标签层": L.get(nl, nl) if nl else "",
                "名称标签": tag or "",
                "名称与实际": verdict,
            })
        dominate.append({
            "广告活动": camp,
            "主导层": L.get(dom_lk, dom_lk),
            "主导层花费占比": round(layers[dom_lk]["spend"] / tot_spend, 4) if tot_spend else 0,
            "总花费": round(tot_spend, 2),
            "名称标签层": L.get(nl, nl) if nl else "",
            "名称标签": tag or "",
            "名称与实际": verdict,
        })

    # ---- 账户视角（ACoS 一律重算）
    acct = OrderedDict()
    for lk in ("explore", "convert", "defend", "unknown"):
        acct[lk] = {"spend": 0.0, "sales": 0.0, "orders": 0.0}
    for (camp, lk), d in cells.items():
        for f in ("spend", "sales", "orders"):
            acct[lk][f] += d[f]
    tot_spend = sum(v["spend"] for v in acct.values())
    tot_sales = sum(v["sales"] for v in acct.values())
    account = []
    for lk, d in acct.items():
        if d["spend"] == 0 and d["sales"] == 0:
            continue
        account.append({
            "结构层": L.get(lk, lk),
            "花费": round(d["spend"], 2),
            "花费占比": round(d["spend"] / tot_spend, 4) if tot_spend else 0,
            "销售额": round(d["sales"], 2),
            "订单量": round(d["orders"], 0),
            "ACoS": round(d["spend"] / d["sales"], 4) if d["sales"] else "",
        })

    # ---- 名称校验
    labeled = [x for x in dominate if x["名称与实际"] in ("一致", "不一致")]
    mismatch = [x for x in dominate if x["名称与实际"] == "不一致"]
    unlabeled = [x for x in dominate if x["名称与实际"] == "无标签"]

    # ---- 落盘
    os.makedirs(a.outdir, exist_ok=True)

    def dump(name, cols, data):
        p = os.path.join(a.outdir, name)
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in data:
                w.writerow(r)
        return p

    A_COLS = ["广告活动", "结构层", "花费", "活动内占比", "销售额", "订单量", "ACoS", "投放行数",
              "主导层", "名称标签层", "名称标签", "名称与实际"]
    B_COLS = ["结构层", "花费", "花费占比", "销售额", "订单量", "ACoS"]
    C_COLS = ["广告活动", "主导层", "主导层花费占比", "总花费", "名称标签层", "名称标签", "名称与实际"]
    dump("01_campaign_view.csv", A_COLS, activity)
    dump("02_account_view.csv", B_COLS, account)
    dump("03_dominant_layer.csv", C_COLS, dominate)
    dump("04_name_mismatch.csv", C_COLS, mismatch)

    # ---- 摘要
    share = {x["结构层"]: x["花费占比"] for x in account}
    acos = {x["结构层"]: x["ACoS"] for x in account}
    th = cfg["thresholds"]
    exp = share.get(L["explore"], 0)
    con = share.get(L["convert"], 0)
    dfn = share.get(L["defend"], 0)
    flags = []
    if exp and exp < th["explore_healthy_min"]:
        flags.append(f"探索层只占 {exp:.1%}，低于 {th['explore_healthy_min']:.0%}：新词入口可能不够，先看是不是没有在拓词。")
    if exp > th["explore_healthy_max"]:
        flags.append(f"探索层占 {exp:.1%}，高于 {th['explore_healthy_max']:.0%}：试错预算偏重 —— 要查的是它有没有持续产出可迁移的好词，不是先砍比例。")
    if con and con < th["convert_low"]:
        flags.append(f"承接层只占 {con:.1%}，低于 {th['convert_low']:.0%}：去查跑出来的好词有没有搬进独立承接。")
    if dfn > th["defend_high"]:
        flags.append(f"防守层占 {dfn:.1%}，高于 {th['defend_high']:.0%}：品牌词/商品定向吃掉较多预算，确认是不是阶段目标。")

    lines = []
    lines.append("# 广告账户结构透视 · 诊断摘要\n")
    lines.append(f"数据源：`{os.path.basename(src)}`　投放行数：{len(rows)}　活动数：{len(by_camp)}\n")
    if level_note:
        lines.append(f"> ⚠️ {level_note}\n")
    lines.append("## 一、账户视角（三层）\n")
    lines.append("| 结构层 | 花费 | 花费占比 | 销售额 | 订单量 | ACoS |")
    lines.append("|---|---|---|---|---|---|")
    for x in account:
        lines.append("| %s | %.2f | %.1f%% | %.2f | %d | %s |" % (
            x["结构层"], x["花费"], x["花费占比"] * 100, x["销售额"], x["订单量"],
            ("%.1f%%" % (x["ACoS"] * 100)) if x["ACoS"] != "" else "—"))
    lines.append(f"\n合计花费 {tot_spend:.2f}，合计销售额 {tot_sales:.2f}，"
                 f"整体 ACoS {(tot_spend / tot_sales * 100) if tot_sales else 0:.1f}%。")
    lines.append("ACoS 全部用「汇总花费 ÷ 汇总销售额」重算，不是各活动 ACoS 的平均值。\n")

    lines.append("## 二、名称与实际投放\n")
    lines.append(f"- 有名称标签的活动：{len(labeled)} 个，其中**不一致 {len(mismatch)} 个**"
                 f"（{len(mismatch) / len(labeled) * 100 if labeled else 0:.1f}%）")
    lines.append(f"- 活动名没有可识别标签：{len(unlabeled)} 个（不计入不一致率，但值得补命名规范）\n")
    if mismatch:
        lines.append("| 广告活动 | 名称标签 | 名称说它是 | 实际钱花在 | 主导层占比 |")
        lines.append("|---|---|---|---|---|")
        for x in sorted(mismatch, key=lambda z: -z["主导层花费占比"])[:15]:
            lines.append("| %s | %s | %s | %s | %.0f%% |" % (
                x["广告活动"], x["名称标签"], x["名称标签层"], x["主导层"],
                x["主导层花费占比"] * 100))
        if len(mismatch) > 15:
            lines.append(f"\n（只列前 15 个，完整清单见 `04_name_mismatch.csv`）")
        lines.append("")

    lines.append("## 三、需要先确认的三件事\n")
    if flags:
        for i, f in enumerate(flags, 1):
            lines.append(f"{i}. {f}")
    else:
        lines.append("三层占比都落在参考区间内，没有触发提醒。")
    lines.append("")
    lines.append("## 四、口径边界（别把这张表当健康分）\n")
    lines.append("- 三层归类依据是**钱实际花在哪一层**，不是活动名称；名称只用来做交叉校验。")
    lines.append("- 参考线（探索 60–85%、承接 <15%、防守 >20%）只适用于**拓词型账户**，"
                 "成熟利润型或品牌防守型账户结构可能完全不同。")
    lines.append("- 结构没有统一标准答案，只有**是否匹配当前阶段**。")
    lines.append("- 本表只做诊断：不改价、不改预算、不承诺效果。")
    if unknown_rows:
        lines.append(f"- ⚠️ 有 {unknown_rows} 行认不出层级（多半是匹配方式为空且投放类型不明），"
                     "已单列为「未判定」，请先补报告列再重跑。")
    lines.append("")
    root = os.path.join(a.outdir, "00_summary.md")
    with open(root, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    # ---- 可选 xlsx
    xlsx_ok = False
    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "账户视角"
        ws.append(B_COLS)
        for x in account:
            ws.append([x[c] for c in B_COLS])
        for title, cols, data in (("活动视角", A_COLS, activity),
                                  ("名称校验", C_COLS, dominate),
                                  ("不一致清单", C_COLS, mismatch)):
            s = wb.create_sheet(title)
            s.append(cols)
            for x in data:
                s.append([x[c] for c in cols])
        wb.save(os.path.join(a.outdir, "05_structure_pivot.xlsx"))
        xlsx_ok = True
    except ImportError:
        pass

    # ---- 控制台
    print("=" * 56)
    print("广告账户结构透视 · 三层归类")
    print("=" * 56)
    print(f"活动 {len(by_camp)} 个 / 投放行 {len(rows)} 行")
    for x in account:
        a_txt = ("%.1f%%" % (x["ACoS"] * 100)) if x["ACoS"] != "" else "—"
        print(f"  {x['结构层']:<6} 花费 {x['花费']:>10,.2f}  占比 {x['花费占比']:>6.1%}  ACoS {a_txt:>7}")
    print(f"  整体 ACoS {((tot_spend / tot_sales) if tot_sales else 0):.1%}")
    print(f"名称与实际不一致：{len(mismatch)}/{len(labeled)}（无标签 {len(unlabeled)} 个）")
    print(f"找不到层级：{unknown_rows} 行")
    print(f"\n输出目录：{os.path.abspath(a.outdir)}")
    print(f"  {'✓' if xlsx_ok else '—'} 05_structure_pivot.xlsx"
          f"{'' if xlsx_ok else '（未装 openpyxl，跳过）'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

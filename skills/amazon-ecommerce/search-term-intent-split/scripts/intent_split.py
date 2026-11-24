#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
搜索词意图拆分 Skills —— 从搜索词报告到三张可执行清单

三步：
  1) 取数与清洗   按「客户搜索词」聚合（不按投放关键词去重）、词形归一化、摘品牌词、数据不足单独放
  2) 词根打标     长词根优先，冲突时「买」大于「逛」，一个都不命中进待定池
  3) 语义词表     导出 投放词表 / 否定词表 / 观察表，每行带命中的词根和判据

脚本只做分类和建议，不改出价、不自动否词。所有阈值都在 rules/config.json。

用法：
  python3 scripts/intent_split.py --input 搜索词报告.csv --outdir out
  python3 scripts/intent_split.py --input report.xlsx --outdir out --config rules/config.json
  python3 scripts/intent_split.py --demo            # 生成演示数据并跑一遍

输入：亚马逊搜索词报告（CSV / XLSX），列名支持中英文常见写法，见
      references/input-columns.md
输出：out/01_target_words.csv  out/02_negative_words.csv  out/03_watchlist.csv  out/00_summary.md
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COLUMN_ALIASES = {
    "term": ["customer search term", "客户搜索词", "搜索词", "search term", "query"],
    "impressions": ["impressions", "曝光量", "展示量", "曝光"],
    "clicks": ["clicks", "点击量", "点击次数", "点击"],
    "spend": ["spend", "花费", "支出", "成本"],
    "sales": ["7 day total sales", "7天总销售额", "总销售额", "sales", "销售额", "广告销售额"],
    "orders": ["7 day total orders (#)", "7 day total orders", "7天总订单量", "总订单量",
               "orders", "订单量", "订单数"],
}


def norm_col(name):
    return re.sub(r"\s+", " ", str(name or "").strip().lower())


def map_columns(header):
    """模糊匹配列名 → 标准字段。返回 {std: 原始列名}。"""
    normed = {norm_col(h): h for h in header}
    out = {}
    for std, aliases in COLUMN_ALIASES.items():
        for a in aliases:
            if a in normed:
                out[std] = normed[a]
                break
        if std in out:
            continue
        for h_low, h in normed.items():
            if any(a in h_low for a in aliases):
                out[std] = h
                break
    return out


def to_num(v):
    if v is None:
        return 0.0
    s = str(v).strip().replace(",", "").replace("$", "").replace("%", "")
    if s in ("", "-", "—", "N/A", "n/a"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def read_rows(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            sys.exit("缺少 openpyxl：先在本地环境装好它，或把报告另存为 CSV 再跑")
        wb = load_workbook(path, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return [], []
        header = [str(c) if c is not None else "" for c in rows[0]]
        return header, [dict(zip(header, r)) for r in rows[1:]]
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        sample = fh.read(8192)
        fh.seek(0)
        delim = "\t" if sample.count("\t") > sample.count(",") else ","
        reader = csv.DictReader(fh, delimiter=delim)
        return reader.fieldnames or [], list(reader)


def normalize_term(t):
    """词形归一化：小写、统一空格、去首尾标点。
    刻意不删词 —— best / vs / review 这些本身就是意图信号。"""
    s = str(t or "").lower()
    s = s.replace("’", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[^a-z0-9'&\-\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def load_roots(path):
    roots = []
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            root = (r.get("root") or "").strip().lower()
            if not root:
                continue
            try:
                w = int(float(r.get("weight") or 0))
            except ValueError:
                w = 0
            roots.append({"root": root, "weight": w, "note": (r.get("note") or "").strip()})
    roots.sort(key=lambda x: (-len(x["root"].split()), -len(x["root"])))
    return roots


def tag_intent(term, buy_roots, browse_roots, min_weight):
    """返回 (意图, 命中词根, 判据说明)。冲突时买 > 逛。"""
    def first_hit(roots):
        for r in roots:
            if r["weight"] < min_weight:
                continue
            if re.search(r"(?<![a-z0-9])" + re.escape(r["root"]) + r"(?![a-z0-9])", term):
                return r
        return None

    b = first_hit(buy_roots)
    r = first_hit(browse_roots)

    if b and r:
        return "买", b["root"], f"命中买根「{b['root']}」与逛根「{r['root']}」，冲突时买优先"
    if b:
        return "买", b["root"], f"命中买根「{b['root']}」"
    if r:
        return "逛", r["root"], f"命中逛根「{r['root']}」"
    return "待定", "", "没有命中任何词根 → 待定池（不是失败，每周回捞补词根）"


def aggregate(rows, cols, brand_words):
    """按客户搜索词聚合。同一个词可能通过多个活动/匹配方式触发，先合并再判断。"""
    agg = defaultdict(lambda: {"impressions": 0.0, "clicks": 0.0, "spend": 0.0,
                               "sales": 0.0, "orders": 0.0, "raw": 0})
    for row in rows:
        term = normalize_term(row.get(cols.get("term", ""), ""))
        if not term:
            continue
        a = agg[term]
        a["impressions"] += to_num(row.get(cols.get("impressions", "")))
        a["clicks"] += to_num(row.get(cols.get("clicks", "")))
        a["spend"] += to_num(row.get(cols.get("spend", "")))
        a["sales"] += to_num(row.get(cols.get("sales", "")))
        a["orders"] += to_num(row.get(cols.get("orders", "")))
        a["raw"] += 1
    for term in agg:
        agg[term]["brand"] = any(b and b in term for b in brand_words)
    return agg


def pct(x):
    return f"{x * 100:.1f}%"


def build(agg, cfg, buy_roots, browse_roots):
    min_weight = int(cfg.get("min_weight", 2))
    min_imp = float(cfg.get("min_impressions", 50))
    aov = float(cfg.get("aov", 30))
    mult = float(cfg.get("stop_loss_spend_multiple", 1.0))
    min_clicks = float(cfg.get("stop_loss_min_clicks", 15))
    target_acos = float(cfg.get("target_acos", 0.3))
    up_mult = float(cfg.get("scale_up_cvr_multiple", 1.3))
    up_min_clicks = float(cfg.get("scale_up_min_clicks", 15))

    total_imp = sum(v["impressions"] for v in agg.values()) or 1.0
    total_spend = sum(v["spend"] for v in agg.values())
    total_clicks = sum(v["clicks"] for v in agg.values())
    total_orders = sum(v["orders"] for v in agg.values())
    avg_cvr = (total_orders / total_clicks) if total_clicks else 0.0

    rows = []
    for term, v in agg.items():
        imp, clicks, spend = v["impressions"], v["clicks"], v["spend"]
        orders, sales = v["orders"], v["sales"]
        cvr = (orders / clicks) if clicks else 0.0
        acos = (spend / sales) if sales else None
        if v.get("brand"):
            intent, root, why = "品牌", "", "自有品牌词，单独观察，不参与其他词判断"
        elif imp < min_imp:
            intent, root, why = "数据不足", "", f"曝光 {int(imp)} < 门槛 {int(min_imp)}"
        else:
            intent, root, why = tag_intent(term, buy_roots, browse_roots, min_weight)

        rows.append({
            "搜索词": term, "意图": intent, "命中词根": root, "判据": why,
            "曝光": int(imp), "点击": int(clicks), "花费": round(spend, 2),
            "订单": int(orders), "销售额": round(sales, 2),
            "CTR": pct(clicks / imp) if imp else "-",
            "CVR": pct(cvr) if clicks else "-",
            "ACoS": pct(acos) if acos is not None else "-",
            "曝光占比": pct(imp / total_imp),
            "_cvr": cvr, "_acos": acos,
        })

    put, deny, watch = [], [], []
    for r in rows:
        intent, clicks, orders = r["意图"], r["点击"], r["订单"]
        spend, acos = r["花费"], r["_acos"]
        imp_share = r["曝光"] / total_imp

        if intent in ("数据不足", "品牌"):
            r["建议动作"] = "先观察：数据不足或品牌词，不做效率判断，累计样本后再定"
            watch.append(r)
            continue

        if clicks >= up_min_clicks and avg_cvr and r["_cvr"] >= avg_cvr * up_mult and imp_share < 0.10:
            r["建议动作"] = (f"放量候选：CVR {pct(r['_cvr'])} 约为均值 {pct(avg_cvr)} 的 "
                          f"{r['_cvr']/avg_cvr:.1f} 倍，曝光只占 {pct(imp_share)}"
                          " → 提价或加预算拿曝光，先小幅验证")
            put.append(r)
            continue

        hit_stop = spend >= aov * mult and orders == 0
        if intent == "逛" and hit_stop and clicks >= min_clicks:
            r["建议动作"] = (f"可否定：逛意图 + {int(clicks)} 次点击仍 0 单 + 花费 ${spend:.0f}"
                          f"（≥ 客单价 {mult:g} 倍）→ 先词组否定，别一次性精准否定")
            deny.append(r)
            continue
        if intent == "待定" and hit_stop and clicks >= min_clicks:
            r["建议动作"] = ("否定候选：无词根命中 + 花费已过止损线 + 0 单"
                          " → 先人工核相关性，确认不是新需求再否")
            deny.append(r)
            continue

        if intent == "买":
            if orders >= 1:
                if acos is None or acos <= target_acos:
                    r["建议动作"] = f"沉淀到精准/词组（成交层）：已出单且 ACoS {r['ACoS']} ≤ 目标"
                else:
                    r["建议动作"] = (f"先控成本再沉淀：已出单但 ACoS {r['ACoS']} 高于目标"
                                  " → 降价或收匹配，别急着搬进精准活动")
                put.append(r)
            elif clicks < min_clicks:
                r["建议动作"] = f"观察：买意图但只有 {int(clicks)} 次点击，样本不足，不因 0 单否定"
                watch.append(r)
            else:
                over = spend >= aov * mult
                tail = ("（花费已过止损线，但意图为买 → 先给一个观察周期，别直接否）" if over
                        else " 未过止损线 → 再给一个观察周期")
                r["建议动作"] = f"观察：买意图、{int(clicks)} 次点击仍 0 单，花费 ${spend:.0f}" + tail
                watch.append(r)
            continue

        if intent == "逛":
            if orders >= 1:
                r["建议动作"] = (f"留在受控探索：逛词已出 {int(orders)} 单（花费 ${spend:.0f}，"
                              f"ACoS {r['ACoS']}）→ 不因一次出单就改意图标签，继续低出价观察 2—3 周")
            else:
                r["建议动作"] = (f"留在受控探索：逛意图、{int(clicks)} 次点击 0 单，花费 ${spend:.0f}"
                              " 未达止损线 → 低出价 + 预算上限继续验证")
            watch.append(r)
            continue

        if intent == "待定":
            if orders >= 1:
                r["建议动作"] = (f"待定池回捞：没有词根命中但已出 {int(orders)} 单（花费 ${spend:.0f}）"
                              " → 把它的词形补进词根表，再看能不能迁进成交层")
            else:
                r["建议动作"] = (f"待定池回捞：没有词根命中、花费 ${spend:.0f}、{int(clicks)} 次点击 0 单"
                              " → 每周从高曝光待定词里补词根，先别急着贴“无效”")
            watch.append(r)
            continue

        r["建议动作"] = "观察：信息不足以分类"
        watch.append(r)

    def sort_key(r):
        return (-r["花费"], -r["点击"])

    for lst in (put, deny, watch):
        lst.sort(key=sort_key)

    stats = {
        "raw_rows": sum(v["raw"] for v in agg.values()),
        "terms": len(agg),
        "pool_terms": sum(1 for r in rows if r["意图"] in ("买", "逛", "待定")),
        "total_imp": total_imp, "total_spend": total_spend,
        "total_clicks": total_clicks, "total_orders": total_orders,
        "avg_cvr": avg_cvr,
        "buy": sum(1 for r in rows if r["意图"] == "买"),
        "browse": sum(1 for r in rows if r["意图"] == "逛"),
        "pending": sum(1 for r in rows if r["意图"] == "待定"),
        "insufficient": sum(1 for r in rows if r["意图"] == "数据不足"),
        "brand": sum(1 for r in rows if r["意图"] == "品牌"),
        "put": len(put), "deny": len(deny), "watch": len(watch),
        "put_spend": sum(r["花费"] for r in put),
        "deny_spend": sum(r["花费"] for r in deny),
        "watch_spend": sum(r["花费"] for r in watch),
        "buy_spend": sum(r["花费"] for r in rows if r["意图"] == "买"),
        "browse_spend": sum(r["花费"] for r in rows if r["意图"] == "逛"),
    }
    return put, deny, watch, stats


OUT_COLS = ["搜索词", "意图", "命中词根", "判据", "曝光", "点击", "花费", "订单",
            "销售额", "CTR", "CVR", "ACoS", "曝光占比", "建议动作"]


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=OUT_COLS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in OUT_COLS})


def write_xlsx(path, sheets):
    try:
        from openpyxl import Workbook
    except ImportError:
        return False
    wb = Workbook()
    wb.remove(wb.active)
    for name, rows in sheets:
        ws = wb.create_sheet(name[:31])
        ws.append(OUT_COLS)
        for r in rows:
            ws.append([r.get(k, "") for k in OUT_COLS])
        for col, width in zip("ABCDEFGHIJKLMN", [30, 8, 16, 34, 9, 8, 9, 7, 10, 8, 8, 9, 10, 60]):
            ws.column_dimensions[col].width = width
        ws.freeze_panes = "A2"
    wb.save(path)
    return True


def write_summary(path, stats, cfg):
    keep_rate = (stats["pool_terms"] / stats["terms"] * 100) if stats["terms"] else 0
    spend = stats["total_spend"] or 1
    lo, hi = cfg.get("budget_buy_ratio", [0.7, 0.8])
    lines = [
        "# 搜索词意图拆分 · 诊断摘要",
        "",
        f"- 原始报告行数：**{stats['raw_rows']}**（同一搜索词跨活动/匹配方式会出现多行）",
        f"- 按客户搜索词聚合后：**{stats['terms']}** 个词",
        f"- 进入打标池：**{stats['pool_terms']}** 个（保留率 {keep_rate:.1f}%，"
        "参考区间 60%—85%；低于区间说明清洗过狠或曝光门槛太高）",
        f"- 意图分布：买 {stats['buy']} / 逛 {stats['browse']} / 待定 {stats['pending']} / "
        f"数据不足 {stats['insufficient']} / 品牌 {stats['brand']}",
        f"- 整体：花费 ${stats['total_spend']:.2f}，点击 {int(stats['total_clicks'])}，"
        f"订单 {int(stats['total_orders'])}，均值 CVR {pct(stats['avg_cvr'])}",
        "",
        "## 三张清单",
        "",
        "| 清单 | 条数 | 涉及花费 | 占总花费 |",
        "|---|---|---|---|",
        f"| 投放词表 | {stats['put']} | ${stats['put_spend']:.2f} | {pct(stats['put_spend']/spend)} |",
        f"| 否定词表 | {stats['deny']} | ${stats['deny_spend']:.2f} | {pct(stats['deny_spend']/spend)} |",
        f"| 观察表 | {stats['watch']} | ${stats['watch_spend']:.2f} | {pct(stats['watch_spend']/spend)} |",
        "",
        "## 预算结构（脚本只算建议，不改账户）",
        "",
        f"- 买意图当前花费 ${stats['buy_spend']:.2f}（占 {pct(stats['buy_spend']/spend)}）",
        f"- 逛意图当前花费 ${stats['browse_spend']:.2f}（占 {pct(stats['browse_spend']/spend)}）",
        f"- 参考结构：买意图 {lo:.0%}—{hi:.0%}，逛意图保留其余部分做探索",
        "",
        "## 口径",
        "",
        f"- 观察窗口：{cfg.get('observation_days', 14)} 天（建议 2 周起、最好 4 周，归因口径必须一致）",
        f"- 止损门槛：花费 ≥ 客单价 ${cfg.get('aov', 30):g} × "
        f"{cfg.get('stop_loss_spend_multiple', 1.0):g} 且 0 单；"
        f"点击 < {cfg.get('stop_loss_min_clicks', 15)} 不做转化率比较",
        f"- 放量判定：CVR ≥ 均值 × {cfg.get('scale_up_cvr_multiple', 1.3):g} 且 曝光占比 < 10%"
        f" 且 点击 ≥ {cfg.get('scale_up_min_clicks', 15)}",
        f"- 目标 ACoS：{cfg.get('target_acos', 0.3):.0%}",
        "",
        "> 本表只做分类与建议，不改出价、不自动否词。一次出单不等于意图迁移，"
        "逛词偶尔出单也不要直接改标签——先看连续 2—3 周。",
        "",
    ]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def run(input_path, outdir, config_path, rules_dir):
    cfg = json.load(open(config_path, encoding="utf-8"))
    buy_roots = load_roots(os.path.join(rules_dir, "buy_roots.csv"))
    browse_roots = load_roots(os.path.join(rules_dir, "browse_roots.csv"))
    header, rows = read_rows(input_path)
    if not rows:
        sys.exit("输入文件没有数据行")
    cols = map_columns(header)
    missing = [k for k in ("term", "clicks", "spend") if k not in cols]
    if missing:
        sys.exit(f"缺少必要列 {missing}；实际表头：{header}\n对照 references/input-columns.md 改列名")

    brand_words = [str(b).strip().lower() for b in cfg.get("brand_words", []) if str(b).strip()]
    agg = aggregate(rows, cols, brand_words)
    put, deny, watch, stats = build(agg, cfg, buy_roots, browse_roots)

    os.makedirs(outdir, exist_ok=True)
    write_csv(os.path.join(outdir, "01_target_words.csv"), put)
    write_csv(os.path.join(outdir, "02_negative_words.csv"), deny)
    write_csv(os.path.join(outdir, "03_watchlist.csv"), watch)
    write_summary(os.path.join(outdir, "00_summary.md"), stats, cfg)
    xlsx_ok = write_xlsx(os.path.join(outdir, "intent_split_three_lists.xlsx"),
                         [("投放词表", put), ("否定词表", deny), ("观察表", watch)])

    print(f"原始 {stats['raw_rows']} 行 → 聚合 {stats['terms']} 词 → 打标池 {stats['pool_terms']}"
          f"（保留率 {stats['pool_terms']/max(stats['terms'],1)*100:.1f}%）")
    print(f"意图：买 {stats['buy']} / 逛 {stats['browse']} / 待定 {stats['pending']} / "
          f"数据不足 {stats['insufficient']} / 品牌 {stats['brand']}")
    print(f"投放词表 {stats['put']} 条（${stats['put_spend']:.2f}） | "
          f"否定词表 {stats['deny']} 条（${stats['deny_spend']:.2f}） | "
          f"观察表 {stats['watch']} 条（${stats['watch_spend']:.2f}）")
    print(f"输出目录：{outdir}" + ("（含 xlsx）" if xlsx_ok else "（未装 openpyxl，只出 CSV）"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--config", default=os.path.join(HERE, "rules", "config.json"))
    ap.add_argument("--rules", default=os.path.join(HERE, "rules"))
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()

    if args.demo:
        demo = os.path.join(HERE, "demo", "demo_search_terms.csv")
        demo_cfg = os.path.join(HERE, "demo", "demo_config.json")
        if not os.path.exists(demo):
            sys.exit("演示数据不存在，先跑 python3 demo/make_demo.py")
        run(demo, os.path.join(HERE, "out_demo"),
            demo_cfg if os.path.exists(demo_cfg) else args.config, args.rules)
        return

    if not args.input:
        ap.error("需要 --input 搜索词报告文件")
    run(args.input, args.outdir, args.config, args.rules)


if __name__ == "__main__":
    main()

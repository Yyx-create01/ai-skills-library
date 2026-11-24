#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报表诊断 Skills —— 把几千行搜索词报告压成一张能照着做的待办清单

三步：
  1) 取数与聚合   同一搜索词跨活动/匹配方式先聚合；算活动级基准（ACoS / CVR / 曝光）
  2) 九条判据匹配 三组：预算浪费 / 放量机会 / 结构问题；缺数据源的规则明确跳过，不猜
  3) 排序出清单   优先级 = 涉及花费 × 严重度权重；上限 12 条，超出的排队保留

脚本只做「发现异常 + 整理依据 + 建议动作」，不改出价、不自动否词。
所有阈值在 rules/config.json。

用法：
  python3 scripts/report_diag.py --input 搜索词报告.csv --outdir out
  python3 scripts/report_diag.py --input report.xlsx --outdir out --config rules/config.json
  python3 scripts/report_diag.py --demo --outdir out_demo

输入：亚马逊搜索词报告（CSV / XLSX），列名支持中英文常见写法，见 references/input-columns.md
输出：out/00_summary.md  out/01_todo_list.csv  out/02_all_hits.csv  out/03_watchlist.csv
      out/04_todo_list.xlsx（装了 openpyxl 才有）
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
    "campaign": ["campaign name", "campaigns", "广告活动名称", "广告活动", "活动名称", "活动"],
    "ad_group": ["ad group name", "ad group", "广告组名称", "广告组"],
    "keyword": ["targeting", "keyword text", "keyword", "投放", "关键词", "投放词"],
    "match_type": ["match type", "匹配方式", "匹配类型"],
    "asin": ["advertised asin", "asin", "推广的商品", "商品", "子体asin", "asin(skucode)"],
    "placement": ["placement", "广告位", "展示位置", "投放位置"],
    "term": ["customer search term", "客户搜索词", "搜索词", "search term", "query"],
    "impressions": ["impressions", "曝光量", "展示量", "曝光"],
    "clicks": ["clicks", "点击量", "点击次数", "点击"],
    "spend": ["spend", "花费", "支出", "成本"],
    "sales": ["7 day total sales", "7天总销售额", "总销售额", "sales", "销售额", "广告销售额"],
    "orders": ["7 day total orders (#)", "7 day total orders", "7天总订单量", "总订单量",
               "orders", "订单量", "订单数"],
}

OUT_COLS = ["优先级", "规则编号", "规则名称", "等级", "对象类型", "对象", "所在活动",
            "花费", "活动花费占比", "点击", "订单", "销售额", "ACoS", "CVR",
            "判据", "建议动作", "验证时点"]

RULES = {
    "R1": ("高花费零订单", "预算浪费"),
    "R2": ("ACoS 超保本线", "预算浪费"),
    "R3": ("预算集中度", "预算浪费"),
    "R4": ("被埋没的好词", "放量机会"),
    "R5": ("位置靠后但出单", "放量机会"),
    "R6": ("样本不足先观察", "放量机会"),
    "R7": ("广泛匹配探索失效", "结构问题"),
    "R8": ("单 ASIN 集中度过高", "结构问题"),
    "R9": ("广告位溢价待评估", "结构问题"),
}


# ---------------------------------------------------------------- 读取与工具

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
    if s in ("", "-", "—", "N/A", "n/a", "nan"):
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
            sys.exit("缺少 openpyxl：先装上它，或把报告另存为 CSV 再跑")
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


def norm_term(t):
    s = str(t or "").lower()
    s = re.sub(r"\s+", " ", s).strip()
    return s


def pct(x, nd=1):
    return "%.*f%%" % (nd, x * 100)


def money(x):
    return "$%.2f" % x


def safe_div(a, b):
    return (a / b) if b else 0.0


# ---------------------------------------------------------------- 聚合

def build_frames(rows, cols, cfg):
    """返回 (词级聚合跨活动, 活动内词级, 活动级基准)。

    ⚠️ 两套口径不能混：判断「这个词整体好不好」要跨活动聚合，
      判断「它占了多少预算」必须留在活动维度。
    """
    term_all = defaultdict(lambda: {"impressions": 0.0, "clicks": 0.0, "spend": 0.0,
                                    "orders": 0.0, "sales": 0.0, "campaigns": set()})
    term_in_campaign = defaultdict(lambda: {"impressions": 0.0, "clicks": 0.0, "spend": 0.0,
                                            "orders": 0.0, "sales": 0.0})
    camp = defaultdict(lambda: {"impressions": 0.0, "clicks": 0.0, "spend": 0.0,
                                "orders": 0.0, "sales": 0.0})
    asin_in_group = defaultdict(float)
    placement = defaultdict(lambda: {"spend": 0.0, "clicks": 0.0, "orders": 0.0, "sales": 0.0})
    match_by_campaign = defaultdict(set)

    for r in rows:
        term = norm_term(r.get(cols["term"]))
        if not term:
            continue
        cname = str(r.get(cols.get("campaign", ""), "") or "（未命名活动）").strip()
        vals = {k: to_num(r.get(cols[k])) for k in ("impressions", "clicks", "spend", "orders", "sales")
                if k in cols}

        a = term_all[term]
        for k, v in vals.items():
            a[k] += v
        a["campaigns"].add(cname)

        b = term_in_campaign[(cname, term)]
        for k, v in vals.items():
            b[k] += v

        c = camp[cname]
        for k, v in vals.items():
            c[k] += v

        if "asin" in cols:
            asin = str(r.get(cols["asin"], "") or "").strip().upper()
            grp = str(r.get(cols.get("ad_group", ""), "") or "").strip() or cname
            if asin:
                asin_in_group[(grp, asin)] += vals.get("spend", 0.0)

        if "placement" in cols:
            pl = str(r.get(cols["placement"], "") or "").strip() or "（未标注）"
            p = placement[(cname, pl)]
            for k in ("spend", "clicks", "orders", "sales"):
                p[k] += vals.get(k, 0.0)

        if "match_type" in cols:
            mt = str(r.get(cols["match_type"], "") or "").strip().lower()
            if mt:
                match_by_campaign[cname].add(mt)

    for c in camp.values():
        c["acos"] = safe_div(c["spend"], c["sales"])
        c["cvr"] = safe_div(c["orders"], c["clicks"])
        c["ctr"] = safe_div(c["clicks"], c["impressions"])

    return term_all, term_in_campaign, camp, asin_in_group, placement, match_by_campaign


# ---------------------------------------------------------------- 规则

def is_brand(term, brand_words):
    return any(b and b in term for b in brand_words)


def ev(**kw):
    """把判据拼成人能读的一句。"""
    parts = []
    for k, v in kw.items():
        if v is None or v == "":
            continue
        parts.append("%s=%s" % (k, v))
    return "；".join(parts)


def run_rules(term_all, term_in_campaign, camp, asin_in_group, placement,
              match_by_campaign, cols, cfg, skipped):
    hits = []
    brand_words = [str(b).lower() for b in cfg.get("brand_words") or []]
    aov = float(cfg.get("aov", 30))
    gm = float(cfg.get("gross_margin", 0.35))
    min_clicks = float(cfg.get("min_clicks", 15))
    max_actions = int(cfg.get("max_actions", 12))
    vshort = int(cfg.get("verify_short_days", 7))
    vlong = int(cfg.get("verify_long_days", 14))
    verify = "%d 天看趋势，%d 天结合样本量再定" % (vshort, vlong)

    # ---- R1 高花费零订单（花费类异常不受点击门槛限制）
    for term, a in term_all.items():
        if is_brand(term, brand_words):
            continue
        if a["orders"] == 0 and a["spend"] >= aov * float(cfg.get("waste_spend_multiple", 1.0)) and a["spend"] > 0:
            hits.append(dict(
                rule="R1", level="高风险", scope="搜索词", obj=term,
                campaign=", ".join(sorted(a["campaigns"])),
                spend=a["spend"], orders=a["orders"], sales=a["sales"],
                clicks=a["clicks"], impressions=a["impressions"],
                acos=None, cvr=None,
                evidence=ev(花费=money(a["spend"]), 订单=0, 点击=("%.0f" % a["clicks"]),
                            门槛=("%s（客单价 %g × %g）" % (money(aov * float(cfg.get("waste_spend_multiple", 1.0))),
                                                        aov, float(cfg.get("waste_spend_multiple", 1.0))))) +
                         "；花费已越过止损门槛且零订单",
                action="回到活动里看同组其他词是否吃掉了预算；确认不是新词/长尾词观察期不足，再决定降 bid 还是否定",
                verify=verify))

    # ---- R2 ACoS 超保本线（要求点击达样本门槛）
    breakeven = gm
    warn_hi = breakeven * float(cfg.get("acos_high_multiple", 1.5))
    for term, a in term_all.items():
        if is_brand(term, brand_words):
            continue
        if a["orders"] <= 0 or a["clicks"] < min_clicks:
            continue
        acos = safe_div(a["spend"], a["sales"])
        if acos < breakeven * float(cfg.get("acos_warn_multiple", 1.0)):
            continue
        level = "高风险" if acos >= warn_hi else "预警"
        hits.append(dict(
            rule="R2", level=level, scope="搜索词", obj=term,
            campaign=", ".join(sorted(a["campaigns"])),
            spend=a["spend"], orders=a["orders"], sales=a["sales"],
            clicks=a["clicks"], impressions=a["impressions"],
            acos=acos, cvr=safe_div(a["orders"], a["clicks"]),
            evidence=ev(ACoS=pct(acos), 保本=("%s（毛利率 %g）" % (pct(breakeven), gm)),
                        倍数=("%.2f×" % (acos / breakeven if breakeven else 0)),
                        点击=("%.0f" % a["clicks"]), 订单=("%.0f" % a["orders"])),
            action=("先确认毛利率填得准不准；毛利率没算全（退货、仓储、优惠券）时，这条会误报" +
                    "。确认后评估是否收紧出价或降低预算占比"),
            verify=verify))

    # ---- R3 预算集中度（必须留在活动维度）
    for (cname, term), b in term_in_campaign.items():
        c = camp[cname]
        if not c["spend"] or b["orders"] <= 0:
            continue
        share = safe_div(b["spend"], c["spend"])
        acos = safe_div(b["spend"], b["sales"])
        if share >= float(cfg.get("concentration_share", 0.20)) and \
                c["acos"] > 0 and acos >= c["acos"] * float(cfg.get("concentration_acos_multiple", 1.8)):
            hits.append(dict(
                rule="R3", level="高风险", scope="搜索词", obj=term, campaign=cname,
                spend=b["spend"], orders=b["orders"], sales=b["sales"],
                clicks=b["clicks"], impressions=b["impressions"],
                acos=acos, cvr=safe_div(b["orders"], b["clicks"]),
                share=share,
                evidence=ev(占活动花费=pct(share), 该词ACoS=pct(acos),
                            活动ACoS=pct(c["acos"]),
                            倍数=("%.2f×" % (acos / c["acos"] if c["acos"] else 0))),
                action="单靠降价常常解决不了：考虑把这个高消耗词单独建活动管理，让其他词拿到正常测试机会",
                verify=verify))

    # ---- R4 被埋没的好词
    for (cname, term), b in term_in_campaign.items():
        c = camp[cname]
        if b["orders"] <= 0 or b["clicks"] < min_clicks:
            continue
        cvr = safe_div(b["orders"], b["clicks"])
        if not c["cvr"]:
            continue
        imp_share = safe_div(b["impressions"], c["impressions"])
        if cvr >= c["cvr"] * float(cfg.get("scale_up_cvr_multiple", 1.3)) and \
                imp_share < float(cfg.get("scale_up_impression_share", 0.10)):
            hits.append(dict(
                rule="R4", level="机会", scope="搜索词", obj=term, campaign=cname,
                spend=b["spend"], orders=b["orders"], sales=b["sales"],
                clicks=b["clicks"], impressions=b["impressions"],
                acos=safe_div(b["spend"], b["sales"]), cvr=cvr,
                evidence=ev(CVR=pct(cvr), 活动CVR=pct(c["cvr"]),
                            倍数=("%.2f×" % (cvr / c["cvr"] if c["cvr"] else 0)),
                            曝光占比=pct(imp_share), 点击=("%.0f" % b["clicks"])),
                action="先验证是不是没拿到展示机会，而不是表现差：可小幅提出价或单独建精准，别一次加太多",
                verify=verify))

    # ---- R5 位置靠后但出单（需要广告位/位次数据）
    if "placement" not in cols:
        skipped.append(("R5", "搜索词报告没有搜索词级展示位次 → 需要广告位报告或位次数据"))

    # ---- R6 样本不足先观察（出单但点击不足门槛 / 花了钱但样本和金额都不够）
    for term, a in term_all.items():
        if a["clicks"] >= min_clicks or a["spend"] <= 0:
            continue
        if a["orders"] > 0:
            hits.append(dict(
                rule="R6", level="观察", scope="搜索词", obj=term,
                campaign=", ".join(sorted(a["campaigns"])),
                spend=a["spend"], orders=a["orders"], sales=a["sales"],
                clicks=a["clicks"], impressions=a["impressions"],
                acos=safe_div(a["spend"], a["sales"]), cvr=safe_div(a["orders"], a["clicks"]),
                evidence=ev(点击=("%.0f" % a["clicks"]), 订单=("%.0f" % a["orders"]),
                            CVR=pct(safe_div(a["orders"], a["clicks"])),
                            门槛=("%.0f 次点击" % min_clicks)) + "；样本太小，比率波动极大",
                action="记录下来，不因一次出单就大幅加价；等点击积累到门槛再比较",
                verify="等点击到 %d 次再看" % int(min_clicks),
                queue_only=True))
        elif a["spend"] < aov * float(cfg.get("waste_spend_multiple", 1.0)):
            hits.append(dict(
                rule="R6", level="观察", scope="搜索词", obj=term,
                campaign=", ".join(sorted(a["campaigns"])),
                spend=a["spend"], orders=0, sales=0.0,
                clicks=a["clicks"], impressions=a["impressions"],
                acos=None, cvr=None,
                evidence=ev(花费=money(a["spend"]), 点击=("%.0f" % a["clicks"]), 订单=0,
                            止损门槛=money(aov * float(cfg.get("waste_spend_multiple", 1.0)))) +
                         "；花费和点击都没到判断门槛，暂不判断",
                action="继续观察，不因为暂时没出单就否定",
                verify="观察窗口结束后回看一次",
                queue_only=True))

    # ---- R7 广泛匹配探索失效（结构级）
    broad_words = [w.lower() for w in cfg.get("broad_match_words", ["broad", "广泛"])]
    for cname, c in camp.items():
        is_broad = any(w in cname.lower() for w in broad_words) or \
                   any(w in " ".join(match_by_campaign.get(cname, set())) for w in broad_words)
        if not is_broad or not c["spend"]:
            continue
        tops = sorted(((t, b) for (cn, t), b in term_in_campaign.items() if cn == cname),
                      key=lambda x: -x[1]["spend"])[:3]
        if len(tops) < 3:
            continue
        share = safe_div(sum(b["spend"] for _, b in tops), c["spend"])
        if share >= float(cfg.get("broad_top3_share", 0.60)):
            hits.append(dict(
                rule="R7", level="预警", scope="活动", obj=cname, campaign=cname,
                spend=sum(b["spend"] for _, b in tops), orders=sum(b["orders"] for _, b in tops),
                sales=sum(b["sales"] for _, b in tops),
                clicks=sum(b["clicks"] for _, b in tops),
                impressions=sum(b["impressions"] for _, b in tops),
                acos=safe_div(sum(b["spend"] for _, b in tops), sum(b["sales"] for _, b in tops)),
                cvr=None,
                evidence=ev(Top3占比=pct(share), Top3花费=money(sum(b["spend"] for _, b in tops)),
                            活动花费=money(c["spend"]),
                            Top3=" / ".join(t for t, _ in tops)) +
                         "；探索型活动的预算集中在已知词上",
                action="这个活动正在反复消耗已知长尾词，探索职能失效：把跑出来的词搬去精准，本活动恢复拓词；或新建活动承担探索",
                verify=verify))

    # ---- R8 单 ASIN 集中度
    if not asin_in_group:
        skipped.append(("R8", "报表没有 ASIN / 广告组维度 → 需要商品维度或投放对象报表"))
    else:
        group_spend = defaultdict(float)
        for (grp, asin), s in asin_in_group.items():
            group_spend[grp] += s
        for (grp, asin), s in asin_in_group.items():
            share = safe_div(s, group_spend[grp])
            if share >= float(cfg.get("asin_share", 0.70)) and group_spend[grp] > 0:
                hits.append(dict(
                    rule="R8", level="预警", scope="ASIN", obj="%s @ %s" % (asin, grp), campaign=grp,
                    spend=s, orders=0, sales=0, clicks=0, impressions=0, acos=None, cvr=None,
                    evidence=ev(占广告组花费=pct(share), 广告组花费=money(group_spend[grp])) +
                             "；其他变体几乎拿不到流量",
                    action="检查广告组是否需要拆：单一 ASIN 吃掉大部分预算时，问题在结构不在单个 ASIN 的表现",
                    verify=verify))

    # ---- R9 广告位溢价
    if not placement:
        skipped.append(("R9", "报表没有广告位字段 → 需要广告位报告（按 placement 拆分的花费/点击/订单）"))
    else:
        by_camp = defaultdict(list)
        for (cname, pl), p in placement.items():
            if p["clicks"] >= min_clicks:
                by_camp[cname].append((pl, p))
        for cname, items in by_camp.items():
            if len(items) < 2:
                continue
            cpc = {pl: safe_div(p["spend"], p["clicks"]) for pl, p in items}
            cvr = {pl: safe_div(p["orders"], p["clicks"]) for pl, p in items}
            best_cpc = max(cpc.values())
            others = [c for pl, c in cpc.items() if c < best_cpc] or []
            if not others:
                continue
            base = sum(others) / len(others)
            for pl, c in cpc.items():
                if base and c >= base * float(cfg.get("placement_cpc_multiple", 1.5)):
                    if cvr[pl] <= max(cvr.values()) * 0.95:
                        p = dict(items)[pl]
                        hits.append(dict(
                            rule="R9", level="预警", scope="广告位", obj="%s @ %s" % (pl, cname),
                            campaign=cname, spend=p["spend"], orders=p["orders"], sales=p["sales"],
                            clicks=p["clicks"], impressions=0,
                            acos=safe_div(p["spend"], p["sales"]), cvr=cvr[pl],
                            evidence=ev(该位CPC=money(c), 其他位均值=money(base),
                                        倍数=("%.2f×" % (c / base if base else 0)),
                                        该位CVR=pct(cvr[pl])),
                            action="重新评估这个位置的溢价：CPC 明显更贵但转化没有优势，溢价未必值得付",
                            verify=verify))

    return hits


# ---------------------------------------------------------------- 输出

def score_hits(hits, cfg):
    wmap = cfg.get("level_weight", {"高风险": 3.0, "预警": 2.0, "机会": 1.5, "观察": 1.0})
    for h in hits:
        h["score"] = h["spend"] * float(wmap.get(h["level"], 1.0))
    hits.sort(key=lambda h: -h["score"])
    return hits


def merge_same_object(hits):
    """同一对象命中多条规则时并成一行，保留最高等级，判据拼接。

    key 只取 (对象类型, 对象)：同一个词无论按聚合口径还是活动口径命中，都该是同一行，
    否则清单里会出现「同一个词出现两次」，看着像重复数据。
    """
    order = {"高风险": 3, "预警": 2, "机会": 1.5, "观察": 1.0}
    merged = {}
    for h in hits:
        key = (h["scope"], h["obj"])
        if key not in merged:
            merged[key] = dict(h)
            merged[key]["rules"] = [h["rule"]]
        else:
            m = merged[key]
            m["rules"].append(h["rule"])
            if order.get(h["level"], 0) > order.get(m["level"], 0):
                m["level"] = h["level"]
            m["spend"] = max(m["spend"], h["spend"])
            if h.get("share") and not m.get("share"):
                m["share"] = h["share"]
            camps = set(str(m.get("campaign", "")).split(", ")) | set(str(h.get("campaign", "")).split(", "))
            m["campaign"] = ", ".join(sorted(c for c in camps if c))
            m["evidence"] = m["evidence"] + " ｜ " + h["evidence"]
            m["action"] = m["action"] + " ｜ " + h["action"]
            m["score"] = max(m.get("score", 0), h["score"])
    for m in merged.values():
        m["rules"] = sorted(set(m["rules"]))
    return list(merged.values())


def row_of(h, rank="", share=None):
    return {
        "优先级": rank,
        "规则编号": " + ".join(h.get("rules") or [h["rule"]]),
        "规则名称": RULES.get(h["rule"], ("", ""))[0],
        "等级": h["level"],
        "对象类型": h["scope"],
        "对象": h["obj"],
        "所在活动": h.get("campaign", ""),
        "花费": "%.2f" % h.get("spend", 0),
        "活动花费占比": pct(share) if share is not None else "",
        "点击": "%.0f" % (h.get("clicks") or 0),
        "订单": "%.0f" % (h.get("orders") or 0),
        "销售额": "%.2f" % (h.get("sales") or 0),
        "ACoS": pct(h["acos"]) if h.get("acos") else "",
        "CVR": pct(h["cvr"]) if h.get("cvr") else "",
        "判据": h.get("evidence", ""),
        "建议动作": h.get("action", ""),
        "验证时点": h.get("verify", ""),
    }


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=OUT_COLS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_xlsx(path, sheets):
    try:
        from openpyxl import Workbook
    except ImportError:
        return False
    wb = Workbook()
    wb.remove(wb.active)
    widths = [7, 10, 20, 7, 9, 34, 24, 9, 10, 7, 7, 10, 7, 7, 70, 60, 18]
    for name, rows in sheets:
        ws = wb.create_sheet(name[:31])
        ws.append(OUT_COLS)
        for r in rows:
            ws.append([r.get(k, "") for k in OUT_COLS])
        for i, wd in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i) if i <= 26 else "A" + str(i)].width = wd
        ws.freeze_panes = "A2"
    wb.save(path)
    return True


def write_summary(path, stats, cfg, skipped, unrun):
    total = stats["total_spend"] or 1
    lines = [
        "# 报表诊断 · 摘要",
        "",
        f"- 原始行数：**{stats['raw_rows']}**",
        f"- 涉及活动：**{stats['campaigns']}** 个，搜索词：**{stats['terms']}** 个",
        f"- 总花费 {money(stats['total_spend'])}，订单 {int(stats['total_orders'])}，"
        f"销售额 {money(stats['total_sales'])}，整体 ACoS {pct(stats['acos'])}，整体 CVR {pct(stats['cvr'])}",
        f"- 命中条目：**{stats['hit_count']}** 条（合并同对象后 {stats['merged']} 条），"
        f"进入待办清单 **{stats['top_n']}** 条（上限 {cfg.get('max_actions', 12)}）",
        "",
        "## 待办清单覆盖了多少花费",
        "",
        f"- 清单内 {stats['top_n']} 条涉及花费 {money(stats['top_spend'])}，"
        f"占总花费 **{pct(stats['top_spend'] / total)}**",
    ]
    if stats["raw_rows"] >= 200:
        lines.append(f"- 这批数据 {stats['raw_rows']} 行，按每行 2 秒计逐行读需 "
                     f"{stats['raw_rows'] * 2 // 60} 分钟；现在只需看这 {stats['top_n']} 条")
    lines += [
        f"- 观察池另有 {stats['watch_total']} 条（本次列出花费最高的 {stats['watch_n']} 条）："
        f"样本或金额没到门槛，现在不该动",
        "",
        "## 九条判据执行情况",
        "",
        "| 规则 | 名称 | 分组 | 状态 |",
        "|---|---|---|---|",
    ]
    seen = {h["rule"] for h in stats["hits"]}
    for rid, (name, group) in RULES.items():
        if any(rid == s[0] for s in skipped):
            state = "跳过（缺数据源）"
        elif rid in seen:
            state = "命中 %d 条" % sum(1 for h in stats["hits"] if h["rule"] == rid)
        else:
            state = "已执行，无命中"
        lines.append(f"| {rid} | {name} | {group} | {state} |")

    if skipped:
        lines += ["", "## 未执行的规则需要补什么", ""]
        for rid, why in skipped:
            lines.append(f"- **{rid} {RULES[rid][0]}**：{why}")

    lines += [
        "",
        "## 参数与口径",
        "",
        f"- 观察窗口：{cfg.get('observation_days', 14)} 天（归因窗口、统计日期、广告类型必须一致）",
        f"- 客单价 {money(float(cfg.get('aov', 30)))}，毛利率 {pct(float(cfg.get('gross_margin', 0.35)), 0)}"
        f"（用作保本 ACoS 近似值）",
        f"- R1 止损门槛：花费 ≥ 客单价 × {cfg.get('waste_spend_multiple', 1.0)} 且 0 订单",
        f"- R2 预警线：保本 × {cfg.get('acos_warn_multiple', 1.0)}，高风险线：保本 × {cfg.get('acos_high_multiple', 1.5)}",
        f"- 样本门槛：点击 < {cfg.get('min_clicks', 15)} 不参与转化率比较，只进观察表",
        f"- 排序：优先级 = 涉及花费 × 严重度权重（先看影响多少钱，再看偏离多少）",
        "",
        "> 本清单只做异常识别与建议动作，**不改出价、不自动否词**。"
        "命中不等于应该调整——新词、长尾词、品牌防守词都需要人回头看上下文。",
        "",
    ]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


# ---------------------------------------------------------------- 主流程

def run(input_path, outdir, config_path):
    with open(config_path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    header, rows = read_rows(input_path)
    cols = map_columns(header)
    if "term" not in cols:
        sys.exit("找不到搜索词列，检查表头。支持的写法见 references/input-columns.md")

    term_all, term_in_campaign, camp, asin_in_group, placement, match_by_campaign = \
        build_frames(rows, cols, cfg)

    skipped, hits = [], []
    hits = run_rules(term_all, term_in_campaign, camp, asin_in_group, placement,
                     match_by_campaign, cols, cfg, skipped)
    hits = score_hits(hits, cfg)

    queue_only = [h for h in hits if h.get("queue_only")]
    main_hits = [h for h in hits if not h.get("queue_only")]
    merged = merge_same_object(main_hits)
    merged.sort(key=lambda h: -h.get("score", 0))

    max_actions = int(cfg.get("max_actions", 12))
    top = merged[:max_actions]
    rest = merged[max_actions:]

    # 观察表按花费降序，只留前 N 条——它本来就是「先别动」的池子，不必全量铺开
    queue_only.sort(key=lambda h: -h["spend"])
    watch_cap = int(cfg.get("watch_cap", 20))
    watch_total = len(queue_only)
    queue_only = queue_only[:watch_cap]

    os.makedirs(outdir, exist_ok=True)
    rows_top = []
    for i, h in enumerate(top, 1):
        c = camp.get(h.get("campaign"))
        share = h.get("share") or (safe_div(h["spend"], c["spend"]) if c else None)
        rows_top.append(row_of(h, i, share))
    rows_rest = []
    for i, h in enumerate(rest, max_actions + 1):
        c = camp.get(h.get("campaign"))
        share = h.get("share") or (safe_div(h["spend"], c["spend"]) if c else None)
        rows_rest.append(row_of(h, i, share))
    rows_watch = [row_of(h) for h in queue_only]

    write_csv(os.path.join(outdir, "01_todo_list.csv"), rows_top)
    write_csv(os.path.join(outdir, "02_all_hits.csv"), rows_top + rows_rest)
    write_csv(os.path.join(outdir, "03_watchlist.csv"), rows_watch)
    write_xlsx(os.path.join(outdir, "04_todo_list.xlsx"),
               [("待办清单", rows_top), ("全部命中", rows_top + rows_rest), ("待观察", rows_watch)])

    stats = {
        "raw_rows": len(rows),
        "campaigns": len(camp),
        "terms": len(term_all),
        "total_spend": sum(c["spend"] for c in camp.values()),
        "total_orders": sum(c["orders"] for c in camp.values()),
        "total_sales": sum(c["sales"] for c in camp.values()),
        "acos": safe_div(sum(c["spend"] for c in camp.values()), sum(c["sales"] for c in camp.values())),
        "cvr": safe_div(sum(c["orders"] for c in camp.values()), sum(c["clicks"] for c in camp.values())),
        "hit_count": len(hits),
        "merged": len(merged),
        "top_n": len(top),
        "top_spend": sum(h["spend"] for h in top),
        "watch_total": watch_total,
        "watch_n": len(queue_only),
        "hits": hits,
    }
    write_summary(os.path.join(outdir, "00_summary.md"), stats, cfg, skipped, [])

    print("规则命中 %d 条 → 合并后 %d 条 → 待办 %d 条（上限 %d）"
          % (len(hits), len(merged), len(top), max_actions))
    print("清单涉及花费 %s，占总花费 %s"
          % (money(stats["top_spend"]), pct(safe_div(stats["top_spend"], stats["total_spend"] or 1))))
    if skipped:
        print("跳过 %d 条规则（缺数据源）：%s" % (len(skipped), ", ".join(s[0] for s in skipped)))
    print("输出目录：%s" % outdir)
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--config", default=None, help="不给就用 rules/config.json；--demo 下用 demo/demo_config.json")
    ap.add_argument("--demo", action="store_true", help="生成演示数据并跑一遍")
    ap.add_argument("--demo-large", action="store_true",
                    help="生成 3800 行大盘演示数据，演示「几千行 → 12 条待办」")
    a = ap.parse_args()

    if a.demo or a.demo_large:
        sys.path.insert(0, os.path.join(HERE, "demo"))
        import make_demo
        if a.demo_large:
            path = os.path.join(HERE, "demo", "demo_large_3800.csv")
            make_demo.write_large(path)
            a.input = path
        else:
            path = os.path.join(HERE, "demo", "demo_search_terms.csv")
            make_demo.write(path)
            a.input = path
        if not a.config:  # 显式给了 --config 就尊重它（demo 也要能测参数覆盖）
            a.config = os.path.join(HERE, "demo", "demo_config.json")
    if not a.input:
        ap.error("要么给 --input，要么用 --demo")
    if not a.config:
        a.config = os.path.join(HERE, "rules", "config.json")

    run(a.input, a.outdir, a.config)


if __name__ == "__main__":
    main()

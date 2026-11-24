#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A9 转化能力评估 —— 按六种搜索意图，检查 Listing 能不能接住用户每一步的搜索。

用法:
    python3 a9_audit.py --demo
    python3 a9_audit.py --input my_listing.json --out out/

只依赖标准库。输出 markdown 报告。
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")

GRADE = [(0.80, "A"), (0.60, "B"), (0.40, "C"), (0.0, "D")]
LOCS = [("title", "标题"), ("bullets", "五点"), ("backend", "后台词")]


def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def has_any(text, words):
    return [w for w in words if w and w in text]


def norm_list(x):
    if not x:
        return []
    if isinstance(x, str):
        return [s.strip() for s in x.split(",") if s.strip()]
    return [str(s).strip() for s in x if str(s).strip()]


def texts(p):
    title = (p.get("title") or "").lower()
    bullets = " ".join(norm_list(p.get("bullets"))).lower()
    backend = " ".join(norm_list(p.get("backend_keywords"))).lower()
    return {"title": title, "bullets": bullets, "backend": backend}


def spec_hits(text, rules):
    hits = []
    for group, words in rules["spec_lexicon"].items():
        got = has_any(text, [w.lower() for w in words])
        if got:
            hits.append((group, got))
    return hits


def intent_coverage(p, rules):
    t = texts(p)
    cat = (p.get("category_keyword") or "").lower()
    brand = (p.get("brand") or "").lower()
    model = (p.get("model") or "").lower()
    comp_brand = (p.get("competitor_brand") or "").lower()
    main_tail = cat.split()[-1] if cat else ""

    sub_words = [w.lower() for w in rules["substitution_phrases"]]
    comp_words = [w.lower() for w in rules["complement_phrases"]] + \
                 [w.lower() for w in rules["complement_products"]]

    out = {}
    for key in ("generalization", "specification", "substitution", "equivalence", "complement"):
        out[key] = {}
        for loc, _ in LOCS:
            text = t[loc]
            if key == "generalization":
                ok = bool(cat) and cat in text
            elif key == "specification":
                ok = bool(spec_hits(text, rules))
            elif key == "equivalence":
                ok = bool(brand) and brand in text and (not model or model in text)
            elif key == "substitution":
                ok = bool(comp_brand and comp_brand in text) or bool(has_any(text, sub_words))
            else:
                ok = bool(has_any(text, comp_words)) or ("for " + main_tail in text if main_tail else False)
            out[key][loc] = ok

    risk = has_any(t["title"] + " " + t["bullets"],
                   [w.lower() for w in rules["irrelevant_risk_phrases"]])
    return out, risk


def classify_backend(kw, p, rules):
    kw = kw.lower()
    sub_words = [w.lower() for w in rules["substitution_phrases"]]
    comp_words = [w.lower() for w in rules["complement_phrases"]] + \
                 [w.lower() for w in rules["complement_products"]]
    brand = (p.get("brand") or "").lower()
    model = (p.get("model") or "").lower()
    cat = (p.get("category_keyword") or "").lower()

    if has_any(kw, sub_words) or ((p.get("competitor_brand") or "").lower() and
                                  (p["competitor_brand"]).lower() in kw):
        return "precise"
    if (brand and brand in kw) or (model and model in kw):
        return "precise"
    if has_any(kw, comp_words):
        return "complement"
    tokens = kw.split()
    if cat and set(tokens).issubset(set(cat.split())) and len(tokens) <= len(cat.split()):
        return "generalization"
    if len(tokens) <= 1:
        return "generalization"
    return "specification"


def backend_mix(p, rules):
    kws = norm_list(p.get("backend_keywords"))
    target = rules["backend_mix"]
    groups = {"specification": [], "generalization": [], "precise": [], "complement": []}
    for kw in kws:
        groups[classify_backend(kw, p, rules)].append(kw)
    total = len(kws)
    rows = []
    for k in ("specification", "generalization", "precise", "complement"):
        n = len(groups[k])
        actual = (n / float(total) * 100) if total else 0.0
        tgt = float(target[k])
        rows.append({
            "key": k, "n": n, "actual": actual, "target": tgt,
            "gap": actual - tgt, "words": groups[k],
        })
    return rows, total


def bullet_order(p, rules):
    bl = norm_list(p.get("bullets"))
    order = rules["bullet_order"]
    assigned = []
    for i, b in enumerate(bl):
        low = b.lower()
        best, best_hits = None, 0
        for idx, o in enumerate(order):
            hits = len(has_any(low, [c.lower() for c in o["cues"]]))
            if hits > best_hits:
                best, best_hits = idx, hits
        assigned.append({"idx": i + 1, "text": b, "role": best, "hits": best_hits})
    seq = [a["role"] for a in assigned if a["role"] is not None]
    in_order = all(seq[i] <= seq[i + 1] for i in range(len(seq) - 1)) if len(seq) > 1 else True
    covered = sorted({a["role"] for a in assigned if a["role"] is not None})
    return assigned, in_order, covered, order


def title_check(p, rules):
    title = p.get("title") or ""
    tr = rules["title_rules"]
    cat = (p.get("category_keyword") or "").lower()
    first = title[: tr["first_block"]].lower()
    spec = spec_hits(title.lower(), rules)
    res = {
        "chars": len(title),
        "over": len(title) > tr["max_chars"],
        "cat_in_title": bool(cat) and cat in title.lower(),
        "cat_in_first_block": bool(cat) and cat in first,
        "spec_groups": [g for g, _ in spec],
        "spec_count": sum(len(h) for _, h in spec),
        "audience": [g for g in spec if g[0] == "人群"],
    }
    return res


def aplus_check(p, rules):
    mods = " ".join(norm_list(p.get("a_plus_modules"))).lower()
    rows = []
    for m in rules["aplus_four"]:
        rows.append({
            "cn": m["cn"], "ok": bool(has_any(mods, [c.lower() for c in m["cues"]])),
        })
    return rows


def path_maps(p, rules):
    cat = p.get("category_keyword") or "（类目词）"
    spec = []
    for _, hits in spec_hits((p.get("title") or "").lower(), rules):
        spec.extend(hits[:1])
    brand = p.get("brand") or ""
    model = p.get("model") or ""
    comp = p.get("competitor_brand") or "（竞品品牌）"
    compl = norm_list(p.get("complements"))

    bm = ("%s %s" % (brand, model)).strip() or "（你的品牌+型号）"
    p1 = [cat] + spec[:2] + [bm]
    p2 = ["%s %s" % (comp, cat), "best %s alternative" % cat, bm]
    p3 = (compl[:3] + ["%s bundle" % cat]) if compl else ["（在这填你的互补品/配件）", "bundle"]
    return {"normal": p1, "substitute": p2, "complement": p3}


def pct(a, b):
    return 0 if not b else a / float(b)


def grade(rate):
    for th, g in GRADE:
        if rate >= th:
            return g
    return "D"


def render(p, rules, cov, risk, mix_rows, mix_total, bullets, in_order, covered,
           tcheck, aplus, paths):
    L = []
    name = p.get("product_name") or p.get("category_keyword") or "(未填产品)"
    L.append("# A9 转化能力评估 · %s" % name)
    L.append("")
    for k, label in (("brand", "品牌"), ("model", "型号"), ("category_keyword", "类目核心词")):
        if p.get(k):
            L.append("- %s：%s" % (label, p[k]))
    L.append("")

    total_cells = 5 * len(LOCS)
    hit_cells = sum(1 for k in cov for loc, _ in LOCS if cov[k][loc])
    L.append("## 一、结论")
    L.append("")
    L.append("| 维度 | 通过情况 | 通过率 | 分级 |")
    L.append("|---|---|---|---|")
    L.append("| 五种意图 × 三个位置 | %d / %d | %.0f%% | %s |"
             % (hit_cells, total_cells, pct(hit_cells, total_cells) * 100,
                grade(pct(hit_cells, total_cells))))
    mix_ok = sum(1 for r in mix_rows if abs(r["gap"]) <= 15)
    L.append("| 后台词意图配比 | %d / 4 组在 ±15pp 内 | %.0f%% | %s |"
             % (mix_ok, mix_ok / 4.0 * 100, grade(mix_ok / 4.0)))
    L.append("| 五点决策顺序 | %s | — | %s |"
             % ("顺序正确" if in_order else "顺序有跳位", "A" if in_order else "C"))
    L.append("| 无关流量风险 | %s | — | %s |"
             % ("标题里有泛化词" if risk else "未发现泛化词",
                "C" if risk else "A"))
    L.append("")
    L.append("> 这张表的每一格都能自己核：分母是 5 种意图 × 3 个位置 = 15 格，"
             "「通过」= 那个位置里能找到对应意图的词。")
    L.append("")
    L.append("> 赶时间就看**第八节动作清单**，前面的都是这套结论的依据。")
    L.append("")

    L.append("## 二、六种意图：哪一步接不住")
    L.append("")
    L.append("| 意图 | 它在说什么 | 标题 | 五点 | 后台词 |")
    L.append("|---|---|---|---|---|")
    what = {m["key"]: m["what"] for m in rules["intent_types"]}
    cn = {m["key"]: m["cn"] for m in rules["intent_types"]}
    for key in ("generalization", "specification", "substitution", "equivalence", "complement"):
        cells = ["✅" if cov[key][loc] else "—" for loc, _ in LOCS]
        L.append("| %s | %s | %s | %s | %s |"
                 % (cn[key], what[key], cells[0], cells[1], cells[2]))
    L.append("| %s | %s | %s |" % (cn["irrelevant"], what["irrelevant"],
                                    "标题有泛化词 ❌" if risk else "未发现泛化词 ✅"))
    L.append("")
    gaps = [cn[k] for k in cov if not any(cov[k][loc] for loc, _ in LOCS)]
    if gaps:
        L.append("- **整条意图都没接住**：%s" % "、".join(gaps))
    partial = [cn[k] for k in cov if cov[k]["title"] is False and any(cov[k][l] for l, _ in LOCS)]
    if partial:
        L.append("- **标题里没有**（用户第一眼看不到）：%s" % "、".join(partial))
    L.append("")

    L.append("## 三、后台搜索词：意图配比对不对")
    L.append("")
    L.append("建议配比来自文章给的实操比例（细化 60 / 大词 15 / 精准与替代 15 / 配件 10），"
             "不同类目可以调，但**先看你现在偏成什么样**。")
    L.append("")
    L.append("| 组 | 现在几个词 | 现在占比 | 建议占比 | 偏差 |")
    L.append("|---|---|---|---|---|")
    label = {"specification": "细化词（场景/材质/尺寸/功能/人群）",
             "generalization": "大词 / 类目词",
             "precise": "精准词 + 竞品替代词",
             "complement": "配件 / 搭配词"}
    for r in mix_rows:
        L.append("| %s | %d | %.0f%% | %.0f%% | %+.0fpp |"
                 % (label[r["key"]], r["n"], r["actual"], r["target"], r["gap"]))
    L.append("")
    for r in mix_rows:
        if abs(r["gap"]) > 15 and mix_total:
            delta = int(round(abs(r["gap"]) / 100.0 * mix_total))
            act = "加" if r["gap"] < 0 else "减"
            L.append("- **%s** 需要%s %d 个词（现在 %d 个，占 %.0f%%）。"
                     % (label[r["key"]], act, max(delta, 1), r["n"], r["actual"]))
    L.append("")

    L.append("## 四、五点：顺序对不对")
    L.append("")
    L.append("| 位置 | 现在这条讲什么 | 判定为 |")
    L.append("|---|---|---|")
    for a in bullets:
        role = rules["bullet_order"][a["role"]]["cn"] if a["role"] is not None else "无法归类"
        txt = a["text"] if len(a["text"]) <= 40 else a["text"][:40] + "…"
        L.append("| 第 %d 点 | %s | %s |" % (a["idx"], txt, role))
    L.append("")
    L.append("建议顺序：%s" % " → ".join(o["cn"].split("：")[0] for o in rules["bullet_order"]))
    L.append("")
    if not in_order:
        L.append("- 现在的顺序有跳位：先讲定位，再讲利益，参数放第三，场景第四，兼容售后放最后。")
        L.append("")
    missing_roles = [o["cn"] for i, o in enumerate(rules["bullet_order"]) if i not in covered]
    if missing_roles:
        L.append("- 有位置没覆盖到：%s" % "、".join(missing_roles))
        L.append("")

    L.append("## 五、标题：入口够不够宽")
    L.append("")
    L.append("| 项 | 结果 |")
    L.append("|---|---|")
    L.append("| 字符数 | %d（上限 %d）%s |"
             % (tcheck["chars"], rules["title_rules"]["max_chars"],
                "，**超长**" if tcheck["over"] else ""))
    L.append("| 含类目核心词 | %s |" % ("是" if tcheck["cat_in_title"] else "**否**"))
    L.append("| 前 %d 字符含核心词 | %s |"
             % (rules["title_rules"]["first_block"],
                "是" if tcheck["cat_in_first_block"] else "**否**"))
    L.append("| 命中属性组 | %s |" % ("、".join(tcheck["spec_groups"]) or "无"))
    L.append("| 命中人群词 | %s |"
             % ("有" if tcheck["audience"] else "**无**（人群词缺失，系统判断不了给谁）"))
    L.append("")

    L.append("## 六、A+：有没有承担「解释」和「对比」")
    L.append("")
    L.append("| 该有的信息 | 有没有 |")
    L.append("|---|---|")
    for r in aplus:
        L.append("| %s | %s |" % (r["cn"], "有" if r["ok"] else "**缺**"))
    L.append("")

    L.append("## 七、三条路径图（拿去做布局，不是拿去看）")
    L.append("")
    L.append("**1. 正常购买路径**（用户怎么从大词走到买你）")
    L.append("")
    L.append("　" + "\n　↓\n　".join(paths["normal"]))
    L.append("")
    L.append("**2. 竞品替代路径**（不买竞品的人，凭什么转向你）")
    L.append("")
    L.append("　" + "\n　↓\n　".join(paths["substitute"]))
    L.append("")
    L.append("**3. 配件补充路径**（主品买完，配件流量从哪来）")
    L.append("")
    L.append("　" + "\n　↓\n　".join(paths["complement"]))
    L.append("")

    L.append("## 八、动作清单")
    L.append("")
    acts = []
    agg = [r["key"] for r in mix_rows if abs(r["gap"]) > 15]
    if "specification" in agg:
        acts.append(("高", "后台词补细化词",
                     "把场景、材质、尺寸、功能、人群五类词各补一批进 Search Terms；"
                     "别再把同义词重复堆两遍"))
    if "precise" in agg:
        acts.append(("中", "后台词补精准词与替代词",
                     "品牌 + 型号 + alternative / replacement / similar to 这类替代表达，"
                     "对着竞品品牌写"))
    if "generalization" in agg:
        acts.append(("中", "后台词补大词",
                     "核心类目词与它的同义说法，保证用户从大词进来能找到你"))
    if "complement" in agg:
        acts.append(("中", "后台词补配件词",
                     "for + 主品、compatible with、以及你自己的配件名"))
    if not tcheck["cat_in_title"]:
        acts.append(("高", "标题补类目核心词", "标题里必须有这个产品到底是什么，"
                     "这是泛化意图唯一的入口"))
    if not tcheck["cat_in_first_block"]:
        acts.append(("高", "核心词前移", "把类目词挪进前 %d 字符——手机端只显示到这里"
                     % rules["title_rules"]["first_block"]))
    if not tcheck["audience"]:
        acts.append(("中", "标题或五点补人群词", "给谁用的写清楚，别写 for everyone"))
    if not cov["equivalence"]["title"]:
        acts.append(("高", "标题补品牌 + 型号", "精准查找意图的成交全靠这一项，"
                     "品牌型号写不准，老客户搜不到你"))
    miss_aplus = [r["cn"] for r in aplus if not r["ok"]]
    if not cov["substitution"]["bullets"] and "替代：为什么不是竞品" not in miss_aplus:
        acts.append(("中", "A+ 加对比模块（写差异，不点名攻击竞品）",
                     "为什么选你而不是那个方案：材质、结构、售后三选二讲透"))
    if not cov["complement"]["bullets"]:
        acts.append(("中", "五点补「适配谁、还能配什么」",
                     "配件/耗材类尤其重要：写清适配哪些主品型号"))
    if risk:
        acts.append(("高", "删掉标题与五点里的泛化词",
                     "for all / universal / one size fits all 这类词会把错误流量"
                     "引进来，拉低相关性判断"))
    if not in_order:
        acts.append(("高", "按决策顺序重排五点",
                     "定位 → 利益 → 规格 → 场景 → 兼容售后"))
    miss_aplus = [r["cn"] for r in aplus if not r["ok"]]
    if miss_aplus:
        short = "」「".join(x.split("：")[0] for x in miss_aplus)
        acts.append(("中", "A+ 补齐「%s」" % short,
                     "A+ 不是好看用的，它负责解释与对比；缺哪块补哪块"))
    if tcheck["over"]:
        acts.append(("高", "标题砍到 %d 字符以内" % rules["title_rules"]["max_chars"],
                     "优先砍重复属性，保留类目词 + 核心差异 + 型号"))

    if not acts:
        L.append("没看到明显缺口。下一步是把 SQP 里的真实搜索路径导出来，逐条对照。")
        L.append("")
    for i, (pr, what, how) in enumerate(acts, 1):
        L.append("### %d. [%s] %s" % (i, pr, what))
        L.append("")
        L.append("- 怎么做：%s" % how)
        L.append("")

    L.append("## 九、广告结构对照（自查用）")
    L.append("")
    L.append("| 广告 | 对应意图 | 检查点 |")
    L.append("|---|---|---|")
    L.append("| 大词探索 | 泛化 | 大词单独一个活动，出价只求进页面，不求 ACOS |")
    L.append("| 长尾转化 | 细化 | 场景/材质/人群词单独放，按转化出价 |")
    L.append("| 竞品替代 | 替代 | ASIN 定投 + alternative 词，素材用场景图 |")
    L.append("| 配件关联 | 补充 | 投主品 ASIN，五点写清适配 |")
    L.append("| 品牌防守 | 精准 | 自己品牌词低价守住，别让竞品买走 |")
    L.append("")

    L.append("## 十、这个工具不做什么")
    L.append("")
    for x in rules["limits"]:
        L.append("- %s" % x)
    L.append("")
    L.append("---")
    L.append("")
    L.append("阿波罗宇宙办公室")
    L.append("")
    return "\n".join(L)


def run(p, rules, out_path=None):
    cov, risk = intent_coverage(p, rules)
    mix_rows, mix_total = backend_mix(p, rules)
    bullets, in_order, covered, _ = bullet_order(p, rules)
    tcheck = title_check(p, rules)
    aplus = aplus_check(p, rules)
    paths = path_maps(p, rules)
    rep = render(p, rules, cov, risk, mix_rows, mix_total, bullets, in_order, covered,
                 tcheck, aplus, paths)
    if out_path:
        d = os.path.dirname(os.path.abspath(out_path))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(rep)
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="Listing JSON 路径")
    ap.add_argument("--demo", action="store_true", help="用内置案例跑一遍")
    ap.add_argument("--out", default="out/a9_audit_report.md")
    a = ap.parse_args()

    if a.demo:
        path = os.path.join(HERE, "examples", "listing_example.json")
    elif a.input:
        path = a.input
    else:
        ap.error("要么 --demo，要么 --input my_listing.json")

    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    rules = load_rules()
    rep = run(p, rules, a.out)
    print(rep)
    print("\n[已保存] %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())

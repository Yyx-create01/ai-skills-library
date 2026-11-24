#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关联流量体检 —— 亚马逊详情页 AI 推荐位的占据情况与三层打法缺口。

用法:
    python3 related_traffic.py --demo
    python3 related_traffic.py --input my_product.json --out out/

只依赖标准库。输出 markdown 报告。
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_PATH = os.path.join(HERE, "rules.json")

GRADE = [(0.80, "A"), (0.60, "B"), (0.40, "C"), (0.0, "D")]


def load_rules(path=RULES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def corpus(p):
    parts = [p.get("title", ""), p.get("main_product", ""), p.get("category", "")]
    parts += p.get("bullets", []) or []
    parts += p.get("semantic_tags", []) or []
    parts += p.get("complements", []) or []
    return " ".join(x for x in parts if x).lower()


def detect_features(p, rules):
    text = corpus(p)
    lex = rules["feature_lexicon"]
    out = {}
    out["scenario"] = [w for w in lex["scenario"] if w in text]
    out["audience"] = [w for w in lex["audience"] if w in text]
    out["problem"] = [w for w in lex["problem"] if w in text]
    out["semantic"] = [w for w in lex["semantic"] if w in text]
    # 附加：用户显式填的字段也算
    if p.get("scenario") and p["scenario"].lower() not in " ".join(out["scenario"]):
        out["scenario"].insert(0, p["scenario"].lower())
    if p.get("audience") and p["audience"].lower() not in " ".join(out["audience"]):
        out["audience"].insert(0, p["audience"].lower())
    return out


def analyse_positions(p, rules):
    pos_input = p.get("positions", {}) or {}
    rows = []
    for name in rules["positions"]:
        raw = str(pos_input.get(name, "unknown")).strip().lower()
        if raw in ("yes", "y", "是", "占了", "有", "true"):
            state = "已占"
        elif raw in ("no", "n", "否", "没", "false"):
            state = "未占"
        else:
            state = "未知"
        rows.append({"name": name, "state": state})
    occupied = sum(1 for r in rows if r["state"] == "已占")
    return rows, occupied, len(rows)


def analyse_layers(p, rules):
    ads = p.get("campaigns", {}) or {}
    loop = p.get("backend_closed_loop", {}) or {}
    layers = []

    ads_done = [k for k in rules["ads_layers"] if ads.get(k)]
    ads_actions = []
    if "SP_ASIN_targeting" not in ads_done:
        ads_actions.append("sp_asin")
    if "SD_competitor" not in ads_done:
        ads_actions.append("sd_competitor")
    layers.append({
        "key": "ads",
        "title": "第一层：广告抢入口",
        "done": len(ads_done),
        "total": len(rules["ads_layers"]),
        "missing": [rules["ads_layers"][k] for k in rules["ads_layers"] if k not in ads_done],
        "actions": ads_actions,
        "note": "入口是抢来的：不投 ASIN，就只能等系统想起你。",
    })

    behave_done = []
    behave_missing = []
    bl = [b.lower() for b in (p.get("bullets") or [])]
    if any(("for " in b) or ("compat" in b) or ("fit " in b) for b in bl):
        behave_done.append("五点里写了「适配/搭配对象」")
    else:
        behave_missing.append("五点没写清适配哪些主品/配件（系统读不出你和谁配套）")
    apl = [str(x).lower() for x in (p.get("a_plus_modules") or [])]
    if any(k in " ".join(apl) for k in ("ecosystem", "lifestyle", "compare", "搭配")):
        behave_done.append("A+ 里有搭配/场景/对比模块")
    else:
        behave_missing.append("A+ 没有搭配场景模块（用户看不到「还能一起买什么」）")
    layers.append({
        "key": "behave",
        "title": "第二层：行为养关联",
        "done": len(behave_done),
        "total": 2,
        "missing": behave_missing,
        "actions": ["behave_attach"] if behave_missing else [],
        "note": "系统只认行为：一起被点、一起被买，才会被算成关联。",
    })

    loop_done = [k for k in rules["backend_loop"] if loop.get(k)]
    layers.append({
        "key": "loop",
        "title": "第三层：后台做闭环",
        "done": len(loop_done),
        "total": len(rules["backend_loop"]),
        "missing": [rules["backend_loop"][k] for k in rules["backend_loop"] if k not in loop_done],
        "actions": ["backend_loop"] if len(loop_done) < 2 else [],
        "note": "闭环的意思是：自己的详情页里，流量只在自己的 ASIN 之间流动。",
    })
    return layers


def build_actions(p, rules, features, layers, occupied, total_pos):
    acts = []
    ads = p.get("campaigns", {}) or {}
    loop = p.get("backend_closed_loop", {}) or {}

    if not ads.get("SP_ASIN_targeting"):
        acts.append(("高", "sp_asin"))
    if not ads.get("SD_competitor") and (p.get("competitors") or []):
        acts.append(("高", "sd_competitor"))
    if not (ads.get("SB_collection") or ads.get("SBV_video")):
        acts.append(("中", "sb_header"))
    if not loop.get("bundle") and not loop.get("add_accessory"):
        acts.append(("高", "backend_loop"))
    if not loop.get("bundle"):
        acts.append(("中", "behave_attach"))
    if len(features["semantic"]) < 4:
        acts.append(("中", "semantic_fill"))
    comps = p.get("complements") or []
    if comps:
        acts.append(("中", "complement_chain"))

    seen, out = set(), []
    for pr, k in acts:
        if k in seen:
            continue
        seen.add(k)
        out.append({"priority": pr, "key": k, **rules["actions"][k]})
    order = {"高": 0, "中": 1, "低": 2}
    out.sort(key=lambda a: order.get(a["priority"], 9))
    return out


def pct(a, b):
    return 0 if not b else a / float(b)


def grade(rate):
    for th, g in GRADE:
        if rate >= th:
            return g
    return "D"


def render(p, rules, features, pos_rows, occupied, total_pos, layers, actions):
    L = []
    name = p.get("main_product") or p.get("category") or "(未填产品)"
    L.append("# 关联流量体检 · %s" % name)
    L.append("")
    if p.get("asin"):
        L.append("- ASIN：%s" % p["asin"])
    if p.get("category"):
        L.append("- 类目：%s" % p["category"])
    L.append("")

    pos_rate = pct(occupied, total_pos)
    feat_hit = sum(1 for k in ("scenario", "audience", "problem", "semantic") if features[k])
    layer_done = sum(l["done"] for l in layers)
    layer_total = sum(l["total"] for l in layers)
    layer_rate = pct(layer_done, layer_total)

    L.append("## 一、结论")
    L.append("")
    L.append("| 维度 | 通过情况 | 通过率 | 分级 |")
    L.append("|---|---|---|---|")
    L.append("| 关联位占据 | %d / %d | %.0f%% | %s |"
             % (occupied, total_pos, pos_rate * 100, grade(pos_rate)))
    L.append("| 三层打法完成度 | %d / %d | %.0f%% | %s |"
             % (layer_done, layer_total, layer_rate * 100, grade(layer_rate)))
    L.append("| 四特征自检 | %d / 4 | %.0f%% | %s |"
             % (feat_hit, feat_hit / 4.0 * 100, grade(feat_hit / 4.0)))
    L.append("")
    L.append("> 三个数字里，最该先看的是**关联位占据**。它决定了系统现在知不知道"
             "「你和谁是一类」——三层打法都是在为这个数字服务。")
    L.append("")

    L.append("## 二、7 个关联位：占了几个")
    L.append("")
    L.append("| 关联位 | 现状 | 说明 |")
    L.append("|---|---|---|")
    notes = {
        "Frequently Bought Together": "系统认定的「一起买」，靠真实联合购买数据长出来",
        "Compare with Similar Items": "同类对比位，你的参数要能被系统读出来",
        "Customers Also Bought": "你的详情页给别人导流最狠的一个位",
        "Customers Also Viewed": "同上，浏览层面",
        "Sponsored Products related to this item": "唯一能花钱买的位（SP 商品投放）",
        "Related Videos": "视频位，SBV 与站内视频都能进",
        "Brand Recommendation": "品牌位，自己的 ASIN 之间互相推荐",
    }
    for r in pos_rows:
        L.append("| %s | %s | %s |" % (r["name"], r["state"], notes.get(r["name"], "")))
    L.append("")
    unknown = [r["name"] for r in pos_rows if r["state"] == "未知"]
    if unknown:
        L.append("> 「未知」按**未占**算——你没确认过的位，系统大概率也没给你。"
                 "先把这 %d 个位去后台或前台实机看一遍。" % len(unknown))
        L.append("")

    L.append("## 三、三层打法：缺在哪一层")
    L.append("")
    for l in layers:
        L.append("### %s（%d / %d）" % (l["title"], l["done"], l["total"]))
        L.append("")
        if l["missing"]:
            for m in l["missing"]:
                L.append("- 缺：%s" % m)
        else:
            L.append("- 这一层目前没看到缺口。")
        L.append("")
        L.append("> %s" % l["note"])
        L.append("")

    L.append("## 四、四特征自检：系统凭什么推荐你")
    L.append("")
    labels = [
        ("scenario", "强场景", "对「什么情况下用」要写得比类目词更具体"),
        ("audience", "强人群", "对「给谁用」要指名道姓，别写 for everyone"),
        ("problem", "强问题解决", "对「解决什么问题」要写用户原话里出现的词，不是卖点"),
        ("semantic", "强语义标签", "ergonomic / portable 这类词本身就是推荐入口"),
    ]
    L.append("| 特征 | 判定 | 命中的词 |")
    L.append("|---|---|---|")
    for k, label, _ in labels:
        hit = features[k]
        L.append("| %s | %s | %s |" % (label, "有" if hit else "缺",
                                       "、".join(hit[:6]) if hit else "—"))
    L.append("")
    for k, label, hint in labels:
        if not features[k]:
            L.append("- **补 %s**：%s" % (label, hint))
    if all(features[k] for k, _, _ in labels):
        L.append("- 四个特征都有，接下来是把它们落到具体位置（见第五节动作清单最后一条）。")
    L.append("")

    L.append("## 五、动作清单（按优先级）")
    L.append("")
    for i, a in enumerate(actions, 1):
        L.append("### %d. [%s] %s" % (i, a["priority"], a["what"]))
        L.append("")
        L.append("- 在哪做：%s" % a["where"])
        L.append("- 怎么做：%s" % a["how"])
        L.append("- 怎么验：%s" % a["verify"])
        L.append("")
    if not actions:
        L.append("当前输入没看到明显缺口。")
        L.append("")

    comps = p.get("competitors") or []
    if comps:
        L.append("## 六、竞品拦截名单")
        L.append("")
        L.append("| 竞品 ASIN | 建议动作 |")
        L.append("|---|---|")
        for c in comps:
            L.append("| %s | SP 商品投放定投 + SD 商品投放拦截 |" % c)
        L.append("")

    L.append("## 七、这个工具不做什么")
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
    features = detect_features(p, rules)
    pos_rows, occupied, total_pos = analyse_positions(p, rules)
    layers = analyse_layers(p, rules)
    actions = build_actions(p, rules, features, layers, occupied, total_pos)
    report = render(p, rules, features, pos_rows, occupied, total_pos, layers, actions)
    if out_path:
        d = os.path.dirname(os.path.abspath(out_path))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report)
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="产品 JSON 路径")
    ap.add_argument("--demo", action="store_true", help="用内置案例跑一遍")
    ap.add_argument("--out", default="out/related_traffic_report.md")
    a = ap.parse_args()

    if a.demo:
        path = os.path.join(HERE, "examples", "product_example.json")
    elif a.input:
        path = a.input
    else:
        ap.error("要么 --demo，要么 --input my_product.json")

    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    rules = load_rules()
    rep = run(p, rules, a.out)
    print(rep)
    print("\n[已保存] %s" % a.out)


if __name__ == "__main__":
    sys.exit(main())

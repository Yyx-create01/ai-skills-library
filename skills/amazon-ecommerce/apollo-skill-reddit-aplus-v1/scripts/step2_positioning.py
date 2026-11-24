#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 2 步：问题面 → 卖点清单 + 人群定位。

三条硬规则：
1. 每条卖点必须同时有「数据依据」和「产品事实字段」，缺一列不许进图片；
2. 机会方向必须回原文找反证，没做反证的一律标「未验证」；
3. 合规红线（OTC 医疗表述、价格战、兽医背书）直接 ⛔，不给灰色地带。

用法：python3 scripts/step2_positioning.py --demo [--jev]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

# 问题面 → 卖点方向 + 必需的产品事实字段 + 表达边界
MAP = {
    "urinary": {
        "direction": "泌尿相关的日常营养支持",
        "facts": ["urinary_support", "mineral_disclosure"],
        "boundary": "只有当 urinary_support.claim_allowed 为 true 才能写「支持」；"
                    "否则只写「日常营养与水分摄入」，且必须附「涉及泌尿疾病请遵兽医诊疗」",
    },
    "moisture": {
        "direction": "高含水量 / 湿粮形态",
        "facts": ["moisture_pct"],
        "boundary": "含水率必须是产品实测或配方值，不能写「超补水」这类无依据表述",
    },
    "phosphorus": {
        "direction": "公开矿物质数据",
        "facts": ["mineral_disclosure"],
        "boundary": "只能陈述检测值 + 检测来源，不能引申为「护肾」「预防结晶」",
    },
    "chicken_avoid": {
        "direction": "不含鸡肉 / 明确蛋白来源",
        "facts": ["protein_sources", "chicken_free"],
        "boundary": "「0 鸡肉」需覆盖全部原料（含添加剂载体），"
                    "「单一蛋白」需确认所有动物性蛋白来源，不能只看主要肉类",
    },
    "storage": {
        "direction": "开封后保存友好",
        "facts": ["storage_note"],
        "boundary": "只能写实际保存方式与建议食用时限，不能承诺「不氧化」",
    },
    "picky": {
        "direction": "适口性",
        "facts": ["palatability_evidence"],
        "boundary": "必须有真实喂养反馈或试吃数据；没有就只能放在 FAQ 里谈「怎么过渡」，不能当卖点",
    },
    "transition": {
        "direction": "换粮过渡指引",
        "facts": ["transition_guide"],
        "boundary": "属于使用说明，不是功效卖点",
    },
    "trust_info": {
        "direction": "配料与检测数据透明",
        "facts": ["mineral_disclosure"],
        "boundary": "公开数据的前提是数据真实可追溯，写清批次与检测方",
    },
    "prescription": {
        "direction": "处方粮",
        "redline": "OTC 粮不得表达为处方粮替代品，也不得暗示治疗效果；"
                   "只能在 FAQ 中解释「本产品是日常营养，不替代兽医处方」",
    },
    "vet": {
        "direction": "兽医 / 求助终点",
        "redline": "买家提到兽医是求助行为，不是产品功效证据；不得写「兽医推荐」除非有真实授权",
    },
    "price_high": {"direction": "价格", "redline": "价格不作卖点，也不打价格战；价格只在对比表里客观陈述"},
    "price_low": {"direction": "价格", "redline": "价格不作卖点，也不打价格战；价格只在对比表里客观陈述"},
}

# 排序档位：可表达与「受限但能说」同档（都进图片），需补证据排后，红线最后。
# 注意：不能因为某条卖点「受限」就把它排到后面——问题面第一的卖点即使只能换措辞，
# 也仍然应该是第一张图的主标题（第一版五张图全否，就是因为这里被悄悄换成了第二名）。
STATUS_ORDER = {"✅可表达": 0, "⚠️受限表达": 0, "⚠️需补证据": 1, "⛔不出现在图片": 3}


def fact_present(facts, key):
    v = facts.get(key)
    if v is None:
        return False, "字段缺失"
    if isinstance(v, str) and not v.strip():
        return False, "字段为空"
    if isinstance(v, dict):
        inner = {k: x for k, x in v.items() if k != "rationale"}
        if not any(x not in (None, "", [], {}) for x in inner.values()):
            return False, "字段为空（只有说明没有数据）"
    return True, "有"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--jev", action="store_true", help="用 JEV 复核每条卖点的表达边界（无凭据会降级）")
    a = ap.parse_args()

    inp, out = C.resolve_input(a), C.resolve_out(a)
    q = C.load_json(os.path.join(out, "01_questions.json")) or \
        C.load_json(os.path.join(inp, "01_questions.json"))
    facts = C.load_json(os.path.join(inp, "product_facts.json"), {})
    ce = C.load_json(os.path.join(inp, "counter_evidence.json"), None)
    if not q:
        print("[FATAL] 找不到 01_questions.json，请先跑 step1")
        sys.exit(2)
    if not facts:
        print("[FATAL] 找不到 product_facts.json —— 没有产品事实就无法判断「能说什么」")
        sys.exit(2)

    C.banner("2/5", "定卖点与人群")

    issues = {r["id"]: r for r in q["issues"]}
    ranked = [issues[i] for i in q["ranking_by_docs"] if i in issues]

    # ---- 卖点候选 ----
    cands, seen_dir = [], set()
    for r in ranked:
        m = MAP.get(r["id"])
        if not m:
            continue
        if m["direction"] in seen_dir:
            continue
        seen_dir.add(m["direction"])
        if m.get("redline"):
            cands.append({"issue_id": r["id"], "issue": r["name"], "direction": m["direction"], "docs": r["docs"],
                          "status": "⛔不出现在图片", "reason": m["redline"],
                          "facts_ok": "-", "facts_missing": [], "boundary": m["redline"]})
            continue
        missing, details = [], []
        for k in m["facts"]:
            ok, why = fact_present(facts, k)
            (details if ok else missing).append(f"{k}（{why}）")
        if missing:
            status, reason = "⚠️需补证据", "缺产品事实：" + "、".join(missing)
        elif r["id"] == "urinary" and isinstance(facts.get("urinary_support"), dict) \
                and not facts["urinary_support"].get("claim_allowed"):
            status, reason = "⚠️受限表达", "产品事实未允许功效宣称，只能写日常营养支持"
        else:
            status, reason = "✅可表达", "数据依据 + 产品事实齐备"
        cands.append({"issue_id": r["id"], "issue": r["name"], "direction": m["direction"], "docs": r["docs"],
                      "status": status, "reason": reason,
                      "facts_ok": "、".join(details) or "-",
                      "facts_missing": missing, "boundary": m.get("boundary", "")})

    cands.sort(key=lambda c: (STATUS_ORDER.get(c["status"], 9), -c["docs"]))
    usable = [c for c in cands if c["status"] in ("✅可表达", "⚠️受限表达")]
    blocked = [c for c in cands if c["status"] == "⛔不出现在图片"]

    # ---- 人群 ----
    ingredients = q.get("ingredient_shares") or []
    overlaps = q.get("problem_overlaps") or []
    primary = usable[0] if usable else (cands[0] if cands else None)
    # 红线类问题面（兽医求助、处方粮、价格）不是「人群轴」——买家提兽医是求助行为，
    # 不能拿它当定位方向，否则会算出「兽医∩泌尿 87%」这种看着很大、其实无意义的人群。
    redline_ids = {k for k, v in MAP.items() if v.get("redline")}
    ingredient_ids = {x["id"] for x in q.get("issues", []) if x.get("kind") == "ingredient_neutral"}
    ingredient_ids |= {x.get("pairs_with") for x in q.get("issues", []) if x.get("pairs_with")}
    name2id = {r["name"]: r["id"] for r in q.get("issues", [])}
    rank_map = {iid: i + 1 for i, iid in enumerate(q.get("ranking_by_docs", []))}

    people = []
    if primary:
        people.append({"role": "主研究方向（主问题人群）", "who": f"关注「{primary['issue']}」的买家",
                       "basis": f"{primary['docs']} 条相关文档，"
                                f"问题面排名第 {rank_map.get(primary.get('issue_id'), '-')}",
                       "note": "决定详情页第一屏讲什么"})
    for s in ingredients:
        if s["problem_share_pct"] >= 60:
            short = issues.get(s["problem_id"], {}).get("name", s["problem_id"]).split("（")[0].split(" / ")[0]
            people.append({"role": "重要筛选条件（不是主问题）",
                           "who": f"需要避开「{short}」的买家",
                           "basis": f"问题性提及占比 {s['problem_share_pct']}%，"
                                    f"但覆盖 {s['problem_docs']} 条文档",
                           "note": f"帮助这部分买家判断是否合规，但不能抢"
                                   f"「{primary['issue'] if primary else '主问题'}」的位置"})

    usable_overlaps = [o for o in overlaps
                       if name2id.get(o["a"]) not in redline_ids
                       and name2id.get(o["b"]) not in redline_ids]
    # 优先挑「含成分筛选条件」的交集（这才是文章里那种小而明确的机会）
    usable_overlaps.sort(key=lambda o: (0 if (name2id.get(o["a"]) in ingredient_ids
                                             or name2id.get(o["b"]) in ingredient_ids) else 1,
                                        o["docs"]))
    for o in usable_overlaps[:2]:
        small = min(o["share_of_a_pct"], o["share_of_b_pct"]) < 20
        people.append({"role": "小规模待验证机会" if small else "可考虑的细分人群",
                       "who": f"同时关注「{o['a']}」与「{o['b']}」的买家",
                       "basis": f"交集 {o['docs']} 条文档（占 A {o['share_of_a_pct']}% / "
                                f"占 B {o['share_of_b_pct']}%）",
                       "note": "交集规模小，不能据此宣称市场空白，也不能当核心人群"
                               if small else "可作为第二个内容方向验证"})

    # ---- 反证 ----
    if ce:
        counter = {"status": "已检查", "items": ce if isinstance(ce, list) else ce.get("items", [])}
    else:
        counter = {"status": "未验证", "items": [],
                   "note": "本次未提供 counter_evidence.json。机会方向在标记为「已验证」之前，"
                           "不得对外表述为「市场空白 / 无人供给」。"}

    # ---- JEV 复核（可选）----
    jev = {"status": "未启用"}
    if a.jev:
        items = [{"id": c["direction"], "text": c["direction"] + "。" + c.get("boundary", "")}
                 for c in cands]
        ok, res, why = C.jev_classify(items, "判断这条卖点方向是否可以在亚马逊 OTC 宠物食品详情页直接表达，"
                                             "若涉及疾病治疗、处方替代、绝对化用语则不可直接表达")
        jev = {"status": "ok" if ok else "no_conclusion", "reason": why,
               "results": res if ok else None}

    result = {"candidates": cands, "usable": [c["direction"] for c in usable],
              "blocked": [c["direction"] for c in blocked], "people": people,
              "counter_evidence": counter, "jev": jev,
              "product_facts_keys": sorted(facts.keys())}
    C.dump_json(os.path.join(out, "02_positioning.json"), result)

    # ---- Markdown ----
    L = ["# 第 2 步 · 卖点与人群\n",
         "> 从问题面收敛到一句话，中间要换三把尺子：词频 → 问题面 → 张力 → 反证。"
         "本步的出口不是「卖点清单」，而是「哪些卖点现在就能进图片」。\n"]

    L.append("## 一、卖点清单（按可用性排序）\n")
    L.append("| 排序 | 卖点方向 | 数据依据 | 产品事实 | 状态 | 说明 |")
    L.append("|---|---|---|---|---|---|")
    for i, c in enumerate(cands, 1):
        L.append(f"| {i} | {c['direction']} | {c['issue']}（{c['docs']} 条文档） | "
                 f"{c['facts_ok']} | {c['status']} | {c['reason']} |")
    L.append("")
    L.append("**状态含义**：✅可表达＝数据与产品事实齐备；⚠️受限表达＝能说但必须换措辞；"
             "⚠️需补证据＝先补产品事实，补不齐不许进图；⛔不出现在图片＝合规或逻辑上不成立。\n")

    if usable:
        L.append("## 二、可以进图片的卖点\n")
        for c in usable:
            L.append(f"- **{c['direction']}** — {c['reason']}")
            if c.get("boundary"):
                L.append(f"  - 表达边界：{c['boundary']}")
        L.append("")
    if blocked:
        L.append("## 三、被闸门挡掉的\n")
        for c in blocked:
            L.append(f"- ⛔ **{c['direction']}** — {c['reason']}")
        L.append("")
        L.append("挡掉不是浪费：这几条如果进了图片，是合规风险或信任反噬。"
                 "它们可以在 FAQ 里以「解释」的形式出现，但不能作为卖点主张。\n")

    L.append("## 四、人群定位\n")
    L.append("| 角色 | 是谁 | 数据依据 | 在页面上的作用 |")
    L.append("|---|---|---|---|")
    for p in people:
        L.append(f"| {p['role']} | {p['who']} | {p['basis']} | {p['note']} |")
    L.append("")
    L.append("排序原则：**主问题决定第一屏，筛选条件决定成分模块，交集只作为待验证方向**。"
             "把交集人群直接当核心人群，是这类调研最常见的定位错误。\n")

    L.append("## 五、反证检查\n")
    if counter["status"] == "已检查":
        L.append("已回原文核对以下反证：\n")
        for it in counter["items"]:
            if isinstance(it, dict):
                L.append(f"- {it.get('claim', '')} → {it.get('finding', '')}"
                         f"（来源：{it.get('source', '原文')}）")
            else:
                L.append(f"- {it}")
    else:
        L.append("**未验证。** " + counter["note"])
    L.append("")

    if jev["status"] != "未启用":
        L.append("## 附 · JEV 复核\n")
        if jev["status"] == "ok":
            L.append("JEV 已返回判定结果，见 `02_positioning.json` 的 `jev.results`。")
        else:
            L.append(f"**{jev['reason']}** 以上卖点仅由规则判定，不包含语义层复核；"
                     "补齐凭据后重跑 `--jev` 可获得。")
        L.append("")

    L.append("## 六、交给第 3 步\n")
    L.append("第 3 步只拿「可进图片的卖点」去推视觉："
             "配色要服务定位情绪，而不是单独追好看。")

    C.write_text(os.path.join(out, "02_positioning.md"), "\n".join(L) + "\n")
    print(f"  可用卖点 {len(usable)} 条 / 需补证据 {len([c for c in cands if c['status']=='⚠️需补证据'])} 条 "
          f"/ 挡掉 {len(blocked)} 条")
    if usable:
        print(f"  排序第一：{usable[0]['direction']}（{usable[0]['status']}）")
    print(f"  反证检查：{counter['status']}")
    if a.jev and jev["status"] != "ok":
        print(f"  [JEV] {jev['reason']}")
    print(f"  → {out}/02_positioning.md")


if __name__ == "__main__":
    main()

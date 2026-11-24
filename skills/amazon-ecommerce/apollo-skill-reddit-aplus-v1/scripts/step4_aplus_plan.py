#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 4 步：卖点 → 5 张图片的任务分工。

铁规则：
- 主图无文字；主标题只能放排第一的可用卖点；
- 每张图只回答一个买家问题，最多 2 个佐证；
- ⛔卖点禁止出现在任何图，只能在 FAQ 里以「解释」形式出现；
- A+ 模块从 config/aplus_modules.json 里按卖点类型挑，不凭手感。
用法：python3 scripts/step4_aplus_plan.py --demo
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

# 卖点方向 → 标题候选（按优先级，第一个通过校验的胜出）
TITLES = {
    "urinary": ["日常营养，水分一起吃", "先把每天的水补够", "长期吃的那一罐"],
    "moisture": ["{moisture}% 含水，湿粮本色", "每一口都是水分", "湿粮该有的含水"],
    "phosphorus": ["矿物质数据，公开可查", "磷含量写明白", "检测值看得见"],
    "chicken_avoid": ["0 鸡肉，蛋白来源写清楚", "只有一种动物蛋白", "不含鸡肉，写给你看"],
    "storage": ["开罐后冷藏 3 天", "吃不完怎么存", "开封后的保存方式"],
    "picky": ["挑食猫先试这一口", "不吃怎么办", "从一勺开始换"],
    "transition": ["七天换粮不闹肚子", "换粮按这个节奏", "慢慢换，别一次换完"],
    "trust_info": ["配料和检测一起给你看", "数据不藏着", "每一项都查得到"],
}

BANNED_WORDS = ["治疗", "疗效", "根治", "处方", "替代药", "最好", "第一", "绝对", "永久", "无副作用"]

MODULE_BY_ISSUE = {
    "urinary": ["core_claim", "lifestyle_trust", "data_proof"],
    "moisture": ["core_claim", "badge_numbers", "data_proof"],
    "phosphorus": ["data_proof", "comparison_table"],
    "chicken_avoid": ["ingredient_source", "badge_numbers"],
    "storage": ["storage_guide", "usage_scene"],
    "picky": ["faq_block", "usage_scene"],
    "transition": ["usage_scene", "faq_block"],
    "trust_info": ["ingredient_source", "data_proof", "brand_story"],
}


def safe_title(cands, facts):
    """挑第一个 ≤14 字且不含违规词的标题。"""
    moisture = facts.get("moisture_pct")
    for t in cands:
        t = t.replace("{moisture}", str(int(moisture)) if isinstance(moisture, (int, float)) else "")
        t = t.replace("% 含水", "% 含水")
        if any(w in t for w in BANNED_WORDS):
            continue
        if C.cjk_len(t) <= 14:
            return t, True
    return cands[0] if cands else "待定", False


def pick_modules(issue_id, modules, want_platform):
    ids = MODULE_BY_ISSUE.get(issue_id, ["core_claim", "faq_block"])
    by_id = {m["id"]: m for m in modules}
    out = []
    for i in ids:
        m = by_id.get(i)
        if not m:
            continue
        if want_platform and m.get("platform") != want_platform:
            continue
        out.append(m)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()

    inp, out = C.resolve_input(a), C.resolve_out(a)
    pos = C.load_json(os.path.join(out, "02_positioning.json"))
    tokens = C.load_json(os.path.join(out, "design_tokens.json"))
    facts = C.load_json(os.path.join(inp, "product_facts.json"), {})
    modules = (C.load_json(os.path.join(C.CONFIG, "aplus_modules.json")) or {}).get("modules", [])
    q = C.load_json(os.path.join(out, "01_questions.json")) or {}
    if not pos or not tokens:
        print("[FATAL] 缺 02_positioning.json 或 design_tokens.json，请先跑 step2/step3")
        sys.exit(2)

    C.banner("4/5", "规划 A+ 图片内容")

    cands = pos["candidates"]
    usable = [c for c in cands if c["status"] in ("✅可表达", "⚠️受限表达")]
    blocked = [c for c in cands if c["status"] == "⛔不出现在图片"]
    people = pos.get("people") or []
    top_docs = {}
    for r in q.get("issues", []):
        top_docs[r["name"]] = r["docs"]

    if not usable:
        print("[FATAL] 没有可用卖点，无法规划图片。请先补 product_facts 里的产品事实。")
        sys.exit(3)

    slots = []

    # 图 1 · 主图
    slots.append({
        "no": 1, "position": "主图", "platform": "main_image",
        "module": "产品本位展示",
        "question": "这是什么东西、长什么样",
        "claim": "", "claim_status": "",
        "title": "", "title_ok": True,
        "evidence": ["产品实物拍摄/3D 渲染源文件"],
        "layout": "纯白底单主体，产品占画面约 85%，正面或 3/4 视角",
        "forbidden": ["文字", "角标", "促销贴纸", "道具/宠物", "水印", "边框"],
        "qa": ["白底占比 ≥85%", "无任何文字与图形叠加", "产品无变形、无阴影溢出"],
    })

    # 图 2 · 副图首图：主卖点
    p = usable[0]
    t, ok = safe_title(TITLES.get(p["issue_id"], [p["direction"]]), facts)
    slots.append({
        "no": 2, "position": "副图 1", "platform": "gallery",
        "module": "核心卖点主张图",
        "question": f"关于「{p['issue']}」，买家第一眼该知道什么",
        "claim": p["direction"], "claim_status": p["status"],
        "title": t, "title_ok": ok,
        "evidence": [p["facts_ok"]],
        "layout": "产品主体 + 一句主标题 + 一个视觉锚点；标题区不超过画面 1/3",
        "forbidden": ["第二个卖点", "多段文字", "无依据数字"],
        "qa": [f"主标题 ≤14 字（当前 {C.cjk_len(t)}）", "只有 1 个主张",
               "图中每个数字都能在 product_facts 找到依据"],
        "why_here": "主标题只能放排第一的卖点：这一张决定买家是否继续往下看",
    })

    # 图 3 · 证据图：第二个带数据的卖点
    second = usable[1] if len(usable) > 1 else None
    if second:
        t3, ok3 = safe_title(TITLES.get(second["issue_id"], [second["direction"]]), facts)
        slots.append({
            "no": 3, "position": "副图 2", "platform": "gallery",
            "module": "证据 / 参数说明",
            "question": f"凭什么说「{second['direction']}」",
            "claim": second["direction"], "claim_status": second["status"],
            "title": t3, "title_ok": ok3,
            "evidence": [second["facts_ok"]],
            "layout": "数据卡条 2–3 条 + 产品小图；数字用强调色",
            "forbidden": ["自造对比基准", "把检测值引申成功效", "饼图/3D 图表"],
            "qa": ["每个数字标注来源（批次/检测方）", "标题 ≤14 字", "不出现疗效箭头"],
        })
    else:
        slots.append({
            "no": 3, "position": "副图 2", "platform": "gallery",
            "module": "待定", "question": "（缺第二个可用卖点，待补产品事实）",
            "claim": "", "claim_status": "", "title": "", "title_ok": False,
            "evidence": [], "layout": "", "forbidden": [], "qa": [],
        })

    # 图 4 · 筛选条件 / 使用类
    filter_claim = next((c for c in usable if c["issue_id"] in
                         ("chicken_avoid", "storage", "transition", "picky")), None)
    if filter_claim:
        t4, ok4 = safe_title(TITLES.get(filter_claim["issue_id"], [filter_claim["direction"]]), facts)
        slots.append({
            "no": 4, "position": "副图 3", "platform": "gallery",
            "module": "成分/使用说明",
            "question": "它符合我的成分要求吗 / 我该怎么用",
            "claim": filter_claim["direction"], "claim_status": filter_claim["status"],
            "title": t4, "title_ok": ok4,
            "evidence": [filter_claim["facts_ok"]],
            "layout": "成分表/保存说明 + 极简白底；可用圆形数字徽章",
            "forbidden": ["暗示治疗", "把筛选条件升级成主卖点"],
            "qa": ["「0 X」需覆盖全部原料", "与图 2 主张不重复", "标题 ≤14 字"],
        })
    else:
        slots.append({
            "no": 4, "position": "副图 3", "platform": "gallery",
            "module": "待定", "question": "（无成分/使用类可用卖点）",
            "claim": "", "claim_status": "", "title": "", "title_ok": False,
            "evidence": [], "layout": "", "forbidden": [], "qa": [],
        })

    # 图 5 · A+ 模块：FAQ（把 ⛔ 卖点转成解释）
    aplus_mods = []
    for c in usable:
        aplus_mods += pick_modules(c["issue_id"], modules, "aplus")
    seen, uniq = set(), []
    for m in aplus_mods:
        if m["id"] not in seen:
            seen.add(m["id"])
            uniq.append(m)
    if not uniq:
        uniq = [m for m in modules if m["id"] in ("faq_block", "data_proof")]
    slots.append({
        "no": 5, "position": "A+ 模块组", "platform": "aplus",
        "module": " + ".join(m["name"] for m in uniq[:3]),
        "question": "买家进详情页之后，还有什么没被回答",
        "claim": " / ".join(m["answers"] for m in uniq[:3]),
        "claim_status": "",
        "title": "", "title_ok": True,
        "evidence": [f"{m['name']}：需 {', '.join(m.get('requires_facts', [])) or '无额外事实'}"
                     for m in uniq[:3]],
        "layout": "1464×600 标准模块，2–3 个模块纵向排列；每个模块一个问答",
        "forbidden": ["把 ⛔ 卖点写成主张", "编造评价", "医疗场景图"],
        "qa": ["每个模块只回答一个问题", "⛔卖点只以「解释」出现", "锚点至少出现 2 次"],
        "faq_explain_only": [b["direction"] for b in blocked],
    })

    # ---- 一致性校验 ----
    issues_found = []
    if not slots[0]["title"]:
        pass
    if slots[1]["claim"] and slots[1]["claim_status"] == "⛔不出现在图片":
        issues_found.append("主标题放了被挡掉的卖点")
    if any(s["claim"] and s["claim"] == slots[1]["claim"] for s in slots[2:4]):
        issues_found.append("多张图重复同一个主张")
    for s in slots:
        if not s["title_ok"] and s["title"]:
            issues_found.append(f"图 {s['no']} 标题超 14 字或含违规词：{s['title']}")

    plan = {"brand": tokens.get("brand", ""), "tokens_tone": tokens.get("tone"),
            "slots": slots, "blocked_claims": [b["direction"] for b in blocked],
            "people": people, "consistency_issues": issues_found}
    C.dump_json(os.path.join(out, "04_aplus_plan.json"), plan)

    # ---- Markdown ----
    L = ["# 第 4 步 · A+ 图片任务分工\n",
         "> 五张图不是「五个卖点各放一张」，而是「五个买家问题各答一次」。"
         "顺序由两件事决定：问题面优先级 + 产品事实能不能支撑。\n"]
    if issues_found:
        L.append("> ⚠️ 一致性校验发现：" + "；".join(issues_found) + "\n")

    L.append("## 图片总览\n")
    L.append("| 图 | 位置 | 模块 | 要回答的买家问题 | 对应卖点 | 主标题 |")
    L.append("|---|---|---|---|---|---|")
    for s in slots:
        L.append(f"| {s['no']} | {s['position']} | {s['module']} | {s['question']} | "
                 f"{s['claim'] or '—'} | {s['title'] or '—（无文字）'} |")
    L.append("")

    for s in slots:
        L.append(f"## 图 {s['no']} · {s['position']}\n")
        L.append(f"- **模块**：{s['module']}")
        L.append(f"- **要回答的问题**：{s['question']}")
        if s["claim"]:
            suffix = f"（{s['claim_status']}）" if s["claim_status"] else ""
            L.append(f"- **对应卖点**：{s['claim']}{suffix}")
        if s["title"]:
            L.append(f"- **主标题**：{s['title']}（{C.cjk_len(s['title'])} 字"
                     f"{'' if s['title_ok'] else '，**超长或有违规词**'}）")
        if s.get("evidence"):
            L.append("- **需要的素材/证据**：" + "；".join(s["evidence"]))
        if s.get("layout"):
            L.append(f"- **版式**：{s['layout']}")
        if s.get("forbidden"):
            L.append("- **禁止**：" + "、".join(s["forbidden"]))
        if s.get("qa"):
            L.append("- **验收**：" + "；".join(s["qa"]))
        if s.get("why_here"):
            L.append(f"- **为什么放这里**：{s['why_here']}")
        if s.get("faq_explain_only"):
            L.append("- **只能作为解释出现的主张**：" + "、".join(s["faq_explain_only"]))
        L.append("")

    L.append("## 挡掉的主张去哪了\n")
    if blocked:
        L.append("下面这些**不进任何图片标题**，只在 A+ FAQ 里以「解释」形式出现：\n")
        for b in blocked:
            L.append(f"- {b['direction']}：{b['reason']}")
        L.append("")
        L.append("「解释」和「主张」的区别：解释是「本产品是日常营养，不替代兽医处方」；"
                 "主张是「护肾 / 预防结晶」——后者不进图片。\n")
    else:
        L.append("本次没有挡掉的主张。\n")

    L.append("## 交给第 5 步\n")
    L.append("把上面每张图的「问题 + 主张 + 标题 + 版式 + 禁止项」"
             "填进提示词模板，出图后按验收清单逐张核对。")

    C.write_text(os.path.join(out, "04_aplus_plan.md"), "\n".join(L) + "\n")
    print(f"  共 {len(slots)} 个位置；可用卖点 {len(usable)} 条；挡掉 {len(blocked)} 条")
    print(f"  主标题（图 2）：{slots[1]['title']}")
    if issues_found:
        print(f"  ⚠️ 一致性校验：{'；'.join(issues_found)}")
    print(f"  → {out}/04_aplus_plan.md")


if __name__ == "__main__":
    main()

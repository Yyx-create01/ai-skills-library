#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 5 步：生成出图提示词 + 逐张质检清单（可选：对已有成品图抽样验色）。

不做「一键出图」的承诺：提示词给你，图由你选定的绘图工具出，
本步负责把「该画什么、不许画什么、画完怎么判合格」写成可执行的清单。
用法：
  python3 scripts/step5_image_qa.py --demo
  python3 scripts/step5_image_qa.py --demo --images ./my_images   # 有成品图时加验色
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

# 负面提示：这几条来自真实翻车
NEGATIVE_BASE = [
    "no text, no watermark, no logo distortion",
    "no human hands, no medical devices, no white coat, no stethoscope, no pills, no hospital",
    "no raw meat with visible limbs, paws or claws",   # 真实翻车：AI 把生肉画成带爪肢体
    "no extra ingredients not present in product facts",
    "no floating badges, no discount stickers, no arrows",
    "no HDR glow, no neon, no gradient rainbow background",
]

POSITIONS = {
    "main_image": "纯白底、单主体、无任何叠加元素",
    "gallery": "浅色或品牌底色 + 留出标题文字区",
    "aplus": "品牌色底 + 模块化信息区，可压字",
}


def build_prompt(slot, tokens, facts):
    c = tokens["color"]
    brand = tokens.get("brand") or "the product"
    cat = tokens.get("category") or "product packaging"
    anchors = "、".join(tokens.get("anchor", [])[:2])
    lines = []
    lines.append(f"主体：{brand} 的{cat}包装（用真实包装文件，不重绘 logo）。")
    lines.append(f"构图：{slot['layout'] or POSITIONS.get(slot['platform'], '')}。")
    bg = "#FFFFFF" if slot["platform"] == "main_image" else c["secondary"]
    lines.append(f"底色：主背景 {bg}，主色块 {c['primary']}，"
                 f"强调色 {c['accent']}（只用于数字与徽章，不超过画面 10%）。")
    if slot["platform"] != "main_image":
        lines.append(f"视觉锚点：{anchors} —— 至少出现 1 个，但不得抢主体。")
        lines.append("文字区：画面顶部预留约 30% 干净背景，供后期叠加中文标题"
                     "（不要交给 AI 画中文，字形必崩）。")
    else:
        lines.append("不加任何锚点、徽章、文字。")
    lines.append("光线：柔和均匀，无强反差；产品边缘锐利，包装文字可辨。")
    lines.append("输出：长边 ≥2000px，sRGB。")
    neg = list(NEGATIVE_BASE)
    if slot["platform"] == "main_image":
        neg.append("no props, no animals, no background texture")
    if slot["claim"] and "不含" in slot["claim"]:
        neg.append("no chicken imagery of any kind")
    return "\n".join(lines), "；".join(neg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--images", help="已有成品图目录，抽样验色")
    a = ap.parse_args()

    inp, out = C.resolve_input(a), C.resolve_out(a)
    plan = C.load_json(os.path.join(out, "04_aplus_plan.json"))
    tokens = C.load_json(os.path.join(out, "design_tokens.json"))
    facts = C.load_json(os.path.join(inp, "product_facts.json"), {})
    if not plan or not tokens:
        print("[FATAL] 缺 04_aplus_plan.json 或 design_tokens.json")
        sys.exit(2)

    C.banner("5/5", "出图提示词 + 逐张质检")

    # ---------- 提示词包 ----------
    L = ["# 出图提示词包\n",
         f"> 风格：{tokens['tone_label']}（{tokens['tone']}）｜"
         f"主色 `{tokens['color']['primary']}` / 背景 `{tokens['color']['secondary']}` / "
         f"强调 `{tokens['color']['accent']}`\n",
         "中文标题**不要**交给绘图模型生成——字形会崩。用同一套字体在后期叠加，"
         f"标题 ≥{tokens['layout']['title_min_px_at_2000']}px（2000px 宽画布）。\n"]

    for s in plan["slots"]:
        body, neg = build_prompt(s, tokens, facts)
        L.append(f"## 图 {s['no']} · {s['position']}（{s['module']}）\n")
        if s["title"]:
            L.append(f"**中文标题（后期叠加）**：{s['title']}\n")
        L.append("**正向提示词**\n")
        L.append("```")
        L.append(body)
        L.append("```\n")
        L.append("**负面提示词**\n")
        L.append("```")
        L.append(neg)
        L.append("```\n")
        L.append("")

    C.write_text(os.path.join(out, "05_image_prompts.md"), "\n".join(L) + "\n")

    # ---------- 质检清单 ----------
    Q = ["# 逐张质检清单\n",
         "> 不靠「看起来差不多」。每张图按下面 8 项打勾，任何一项不过就重出。\n"]

    for s in plan["slots"]:
        Q.append(f"## 图 {s['no']} · {s['position']}\n")
        Q.append(f"要回答的问题：{s['question']}\n")
        Q.append("| # | 检查项 | 判据 | 结果 |")
        Q.append("|---|---|---|---|")
        rows = [
            ("尺寸/比例", "长边 ≥2000px，比例符合该位置要求", ""),
            ("底色干净", f"背景接近 `{tokens['color']['secondary']}`，无杂色渐变", ""),
            ("主色正确", f"主色块落在 `{tokens['color']['primary']}` 附近", ""),
            ("文字可读", "若已叠字：标题 ≥96px、与底对比度 ≥4.5:1", ""),
            ("事实核对", "图里出现的每样东西都能在 product_facts 找到对应项", ""),
            ("锚点出现", "视觉锚点按令牌出现，且不抢主体" if s["platform"] != "main_image"
             else "主图不得出现任何锚点", ""),
            ("平台规范", "主图无文字无角标" if s["platform"] == "main_image"
             else "无促销贴纸、无虚假对比、无医疗元素", ""),
            ("主张唯一", f"只表达「{s['claim'] or '无主张'}」这一件事", ""),
        ]
        for i, (n, crit, r) in enumerate(rows, 1):
            Q.append(f"| {i} | {n} | {crit} | {r} |")
        Q.append("")
        if s.get("forbidden"):
            Q.append("**直接判废的红线**：" + "、".join(s["forbidden"]) + "\n")

    Q.append("## 这套清单挡掉的三个真实翻车\n")
    Q.append("1. **五张图全部被否** —— 不是因为不好看，而是主标题放在了词频最高、"
             "但不是问题面第一的卖点上。整套图的逻辑从第一张就错了，只能重排。\n")
    Q.append("2. **AI 把生肉画成带爪的肢体** —— 提示词没写负面约束，模型按「肉」的语料补了肢体。"
             "凡涉及原料/生鲜，负面提示必须写 `no visible limbs, paws or claws`。\n")
    Q.append("3. **风格各走各路** —— 每张图单独喂提示词，色值偏移、锚点消失。"
             "必须从同一份设计令牌生成全部提示词，出图后逐张验色。\n")

    Q.append("## 一致性终检（五张放一起看）\n")
    Q.append("1. 把五张图缩到手机屏宽并排看：是否像同一个品牌；")
    Q.append("2. 五个主标题连起来读：是否在依次回答五个不同的问题，没有重复；")
    Q.append("3. 抽样验色：从每张图各取主色，与令牌比对，不允许出现令牌外的第三种主色。")
    Q.append("")

    C.write_text(os.path.join(out, "05_qa_checklist.md"), "\n".join(Q) + "\n")
    print(f"  提示词 {len(plan['slots'])} 组，质检项 {len(plan['slots']) * 8} 条")

    # ---------- 可选：成品图验色 ----------
    if a.images:
        try:
            from PIL import Image
        except ImportError:
            print("  [SKIP] 当前环境没有 Pillow，跳过验色（该功能可选）")
        else:
            d = os.path.abspath(os.path.expanduser(a.images))
            files = sorted(f for f in os.listdir(d)
                           if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
            R = ["# 成品图验色报告\n", f"目录：`{d}`　共 {len(files)} 张\n",
                 "| 文件 | 尺寸 | 主色（占比最高） | 与令牌主色距离 | 判定 |", "|---|---|---|---|---|"]
            targets = {k: C.hex_to_rgb(v) for k, v in tokens["color"].items()}
            for f in files:
                im = Image.open(os.path.join(d, f)).convert("RGB")
                small = im.resize((120, 120))
                qz = small.quantize(colors=6)
                pal = qz.getpalette()[:18]
                counts = sorted(qz.getcolors(), reverse=True)
                idx = counts[0][1]
                rgb = tuple(pal[idx * 3:idx * 3 + 3])
                best = min(targets.items(),
                           key=lambda kv: sum((x - y) ** 2 for x, y in zip(kv[1], rgb)))
                dist = int(sum((x - y) ** 2 for x, y in zip(best[1], rgb)) ** 0.5)
                verdict = "接近 " + best[0] if dist <= 40 else "**偏离令牌主色**"
                R.append(f"| {f} | {im.size[0]}×{im.size[1]} | "
                         f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X} | {dist} | {verdict} |")
            R.append("")
            R.append("距离 ≤40 视为接近；>40 说明底色或主色被改过，需回到第 3 步统一令牌后重出。")
            C.write_text(os.path.join(out, "05_qa_report.md"), "\n".join(R) + "\n")
            print(f"  验色报告 → {out}/05_qa_report.md（{len(files)} 张）")

    print(f"  → {out}/05_image_prompts.md")
    print(f"  → {out}/05_qa_checklist.md")


if __name__ == "__main__":
    main()

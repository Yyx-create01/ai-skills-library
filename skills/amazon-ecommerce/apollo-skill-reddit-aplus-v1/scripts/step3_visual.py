#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 3 步：视觉系统 → 设计令牌（Design Tokens）。

目的不是「选好看的色」，是让卖点定位变成一组可被检查的参数：
同一个色值、同一套字体层级、同一批视觉锚点，后面每张图都从这里读。
用法：python3 scripts/step3_visual.py --demo [--tone natural_calm]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

PALETTES = {
    "natural_calm": {
        "label": "自然克制型",
        "why": "产品卖点是「日常营养支持」而非治疗，需要自然、克制、可核对的气质；"
               "用医疗蓝会把普通粮推向药品联想。",
        "color": {
            "primary": "#1B4332", "secondary": "#F4F1EA", "accent": "#C9662A",
            "ink": "#12211B", "muted": "#6B7A72", "line": "#D9D3C7",
        },
        "text_bg": "secondary",
        "font": {"heading_en": "Georgia", "heading_cn": "PingFang SC",
                 "body_cn": "PingFang SC", "body_en": "Georgia"},
        "anchor": ["蛋白来源曲线", "圆形数字徽章", "极简白底留白"],
        "mood": ["自然", "克制", "可信"],
    },
    "clinical_trust": {
        "label": "临床可信型",
        "why": "卖点以检测数据、参数对比为主，需要用冷色建立「有据可查」的权威感；"
               "前提是产品确有可公开的第三方数据。",
        "color": {
            "primary": "#123A5A", "secondary": "#F5F8FA", "accent": "#0E8A7E",
            "ink": "#0B1220", "muted": "#6B7280", "line": "#DDE5EC",
        },
        "text_bg": "secondary",
        "font": {"heading_en": "Inter", "heading_cn": "PingFang SC",
                 "body_cn": "PingFang SC", "body_en": "Inter"},
        "anchor": ["数据卡条", "六边形标识", "浅灰网格底"],
        "mood": ["专业", "精确", "冷静"],
    },
    "premium_dark": {
        "label": "高端深色型",
        "why": "客单价高、卖点偏「原料与工艺」时，深色底 + 金属强调色能拉开档次感；"
               "不适合需要「透明、平实」表达的品类。",
        "color": {
            "primary": "#14161A", "secondary": "#F2EFE9", "accent": "#C8A55A",
            "ink": "#F2EFE9", "muted": "#9AA0A6", "line": "#2C3036",
        },
        "text_bg": "primary",
        "font": {"heading_en": "Playfair Display", "heading_cn": "Songti SC",
                 "body_cn": "PingFang SC", "body_en": "Inter"},
        "anchor": ["金色细线分隔", "产品特写剪影", "暗角光晕"],
        "mood": ["高端", "克制", "质感"],
    },
    "warm_friendly": {
        "label": "温暖亲和型",
        "why": "买点偏「适口性、陪伴、喂养场景」时，暖色能降低距离感；"
               "但要注意不能靠暖色掩盖证据不足。",
        "color": {
            "primary": "#7A3B2E", "secondary": "#FFF7EE", "accent": "#BE6D14",
            "ink": "#2A1913", "muted": "#8B776C", "line": "#E8DCCD",
        },
        "text_bg": "secondary",
        "font": {"heading_en": "Nunito", "heading_cn": "PingFang SC",
                 "body_cn": "PingFang SC", "body_en": "Nunito"},
        "anchor": ["手写短下划线", "圆形照片裁切", "奶油色底块"],
        "mood": ["亲和", "日常", "轻松"],
    },
}


def pick_tone(pos, brief):
    avoid = " ".join(brief.get("avoid_impression") or [])
    boundaries = " ".join(c.get("boundary", "") for c in pos.get("candidates", []))
    blob = avoid + boundaries
    if any(k in blob for k in ("医疗", "治疗", "处方", "药品", "兽医")):
        return "natural_calm", "卖点边界里出现医疗/处方相关词，必须避开临床视觉"
    if any(k in blob for k in ("价格", "平价")):
        return "warm_friendly", "定位涉及价格敏感，需要降低距离感"
    if brief.get("positioning_keywords") and "高端" in " ".join(brief["positioning_keywords"]):
        return "premium_dark", "定位关键词含高端"
    return "clinical_trust", "卖点以数据与参数为主"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--tone", choices=list(PALETTES.keys()))
    a = ap.parse_args()

    inp, out = C.resolve_input(a), C.resolve_out(a)
    pos = C.load_json(os.path.join(out, "02_positioning.json"))
    if not pos:
        print("[FATAL] 找不到 02_positioning.json，请先跑 step2")
        sys.exit(2)
    brief = C.load_json(os.path.join(inp, "brand_brief.json"), {}) or {}

    C.banner("3/5", "建立视觉系统 / 设计令牌")

    tone, reason = (a.tone, "命令行指定") if a.tone else pick_tone(pos, brief)
    P = PALETTES[tone]
    color = dict(P["color"])

    # ---- 对比度校验（正文必须可读）----
    tbg = color.get(P.get("text_bg", "secondary"))
    checks = []
    for name, fg_hex, bg_hex, floor in (
            ("正文 / 文字底", color["ink"], tbg, 4.5),
            ("白字 / 主色块", "#FFFFFF", color["primary"], 4.5),
            ("强调色 / 文字底", color["accent"], tbg, 3.0),
    ):
        cr = C.contrast_ratio(fg_hex, bg_hex)
        checks.append({"pair": name, "fg": fg_hex, "bg": bg_hex, "ratio": cr,
                       "floor": floor, "pass": cr >= floor})

    tokens = {
        "tone": tone, "tone_label": P["label"], "tone_reason": reason,
        "brand": brief.get("brand", ""),
        "category": brief.get("category", ""),
        "color": color,
        "font": P["font"],
        "anchor": P["anchor"],
        "mood": P["mood"],
        "layout": {
            "canvas_ratio": "1:1 主图 / 1:1 或 4:5 副图 / 1464×600 A+ 标准模块",
            "margin_pct": 8,
            "title_min_px_at_2000": 96,
            "body_min_px_at_2000": 46,
            "title_max_chars_cn": 14,
            "body_max_lines": 3,
        },
        "rules": {
            "main_image": "纯白底、无文字、无角标、无 props、产品占画面 85%",
            "text_on_image": "只有副图与 A+ 允许压字，且每张 ≤14 字主标题",
            "no_medical": "不得出现白大褂、听诊器、药片、医院场景、疗效箭头",
            "no_fake_numbers": "图上每个数字都必须能在 product_facts 里找到对应字段",
            "logo": "只用品牌方提供的 logo 文件，不得重绘、改色、拉伸",
        },
        "contrast_checks": checks,
    }
    C.dump_json(os.path.join(out, "design_tokens.json"), tokens)

    # ---- Markdown ----
    L = ["# 第 3 步 · 视觉系统与设计令牌\n",
         f"选定风格：**{P['label']}**（{tone}）\n",
         f"选择原因：{reason}。{P['why']}\n"]

    L.append("## 一、配色（颜色是卖点推理的延续）\n")
    L.append("| 角色 | 色值 | 用途 |")
    L.append("|---|---|---|")
    roles = {"primary": "主色 / 标题块 / 图标", "secondary": "主背景",
             "accent": "强调色 / 数字 / 徽章", "ink": "正文文字",
             "muted": "辅助说明文字", "line": "分隔线 / 描边"}
    for k, v in color.items():
        L.append(f"| {roles.get(k, k)} | `{v}` | {k} |")
    L.append("")
    L.append("强调色不是审美选择。本次刻意避开了医疗蓝/正红，"
             "因为这两类颜色会把「日常营养」读成「治疗」。\n")

    L.append("## 二、字体与层级\n")
    L.append(f"- 英文标题：{P['font']['heading_en']}　中文标题：{P['font']['heading_cn']}")
    L.append(f"- 正文：{P['font']['body_cn']} / {P['font']['body_en']}")
    L.append(f"- 2000px 宽画布下：标题 ≥{tokens['layout']['title_min_px_at_2000']}px，"
             f"正文 ≥{tokens['layout']['body_min_px_at_2000']}px，主标题 ≤"
             f"{tokens['layout']['title_max_chars_cn']} 字")
    L.append("")

    L.append("## 三、视觉锚点（贯穿所有素材）\n")
    for i, an in enumerate(P["anchor"], 1):
        L.append(f"{i}. {an}")
    L.append("")
    L.append("锚点是指「每张图都能看到、但不会抢主体」的元素。"
             "它们的作用是让包装、副图、A+ 缩到手机尺寸时仍然像同一个品牌。\n")

    L.append("## 四、对比度校验\n")
    L.append("| 组合 | 前景 | 背景 | 对比度 | 门槛 | 结果 |")
    L.append("|---|---|---|---|---|---|")
    for c in checks:
        L.append(f"| {c['pair']} | `{c['fg']}` | `{c['bg']}` | {c['ratio']}:1 | ≥{c['floor']} | "
                 f"{'通过' if c['pass'] else '**不通过，换色**'} |")
    L.append("")
    if not all(c["pass"] for c in checks):
        L.append("> 有不通过的组合，必须调色后重跑本步，不允许带着低对比度出图。\n")

    L.append("## 五、怎么验收（三项检查）\n")
    L.append("1. **缩小检查**：把包装与 A+ 图片放进同一张画布，缩到手机屏宽，"
             "看是否仍有明确品牌关联；")
    L.append("2. **锚点检查**：逐张核对上面 " + str(len(P["anchor"])) + " 个锚点是否按规则出现；")
    L.append("3. **色值检查**：从成品图抽样取色，与令牌比对，主色允许小幅偏差，"
             "但不能出现令牌里没有的第三种主色。")
    L.append("")
    L.append("这三项在 `step5_image_qa.py` 里会生成逐张核对清单；"
             "有成品图时用 `--images <目录>` 可以直接抽样比对色值。")
    L.append("")
    L.append("## 六、写进令牌的意义\n")
    L.append("色值、字体、锚点全部落进 `design_tokens.json`，"
             "后面每张图的提示词直接从这份文件读参数。改主色只改一处，"
             "不用回头改五张图的 prompt。")
    L.append("")

    C.write_text(os.path.join(out, "03_visual_system.md"), "\n".join(L) + "\n")
    bad = [c for c in checks if not c["pass"]]
    print(f"  风格：{P['label']}（{tone}）")
    print(f"  主色 {color['primary']} / 背景 {color['secondary']} / 强调 {color['accent']}")
    print(f"  对比度检查 {'全部通过' if not bad else str(len(bad)) + ' 项不通过，需调色'}")
    print(f"  → {out}/03_visual_system.md + design_tokens.json")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Listing 标题优化 · 75 字符新规落地工具

把「产品信息 + 关键词 + 卖点」变成三件东西：
  1. 三个方向的标题候选（全部按 75 字符硬校验）
  2. 关键词分配表（Title / Highlights / Bullet / Search Terms 各放什么）
  3. 合规检查（超长、堆砌、促销语、高风险宣称词）

用法：
  python3 listing_opt.py --demo
  python3 listing_opt.py --input my_product.json
  python3 listing_opt.py --input my_product.json --out out/
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

MAX_TITLE = 75          # 亚马逊现行标题字符上限
MAX_HIGHLIGHT = 1000    # Product Highlights 总字符
MAX_ST_BYTES = 250      # Search Terms 字节上限（不是字符）
MAX_BULLET = 500

DEFAULT_RULES = {
    "promo": ["free shipping", "best seller", "bestseller", "sale", "hot sale",
              "discount", "cheap", "100% guaranteed", "new arrival", "top rated"],
    "medical": ["cure", "treat", "prevent", "heal", "therapy", "medical grade",
                "fda", "antibacterial", "sterilize", "anti-virus"],
    "banned_chars": ["!", "?", "$", "~", "#", "*", "{"],
}


def load_rules(path=None):
    rules = dict(DEFAULT_RULES)
    if path and os.path.exists(path):
        try:
            rules.update(json.load(open(path, encoding="utf-8")))
        except Exception:
            pass
    return rules


def words(s):
    return [w for w in re.split(r"[^A-Za-z0-9'\-]+", s or "") if w]


def norm(s):
    return (s or "").strip().strip(",")


def _uniq_push(parts, seen, text):
    t = norm(text)
    if not t:
        return
    key = t.lower()
    if key in seen:
        return
    seen.add(key)
    parts.append(t)


def build_title(brand, core, pieces, limit=MAX_TITLE, sep=" "):
    """按词预算拼标题：先品牌+核心词，再逐条加补充项，超限就停（不截断单词）"""
    parts, seen = [], set()
    _uniq_push(parts, seen, brand)
    _uniq_push(parts, seen, core)
    for p in pieces:
        cand = sep.join(parts + [norm(p)])
        if len(cand) <= limit:
            _uniq_push(parts, seen, p)
    title = sep.join(parts)
    if len(title) > limit:
        title = title[:limit].rsplit(" ", 1)[0]
    return title, len(title)


def dedupe_tokens(text):
    """找出重复出现的词根（简单词干化：去尾部 s/es）"""
    seen, dup = {}, []
    for w in words(text.lower()):
        stem = w[:-2] if w.endswith("es") and len(w) > 4 else (w[:-1] if w.endswith("s") and len(w) > 3 else w)
        seen[stem] = seen.get(stem, 0) + 1
        if seen[stem] == 3 and stem not in dup:
            dup.append(stem)
    return dup


def check_title(title, rules):
    issues = []
    n = len(title)
    if n > MAX_TITLE:
        issues.append(f"超长：{n} 字符，超过 {MAX_TITLE}（新规上限）")
    if n < 40:
        issues.append(f"偏短：{n} 字符，核心搜索入口可能没吃到")
    caps = re.findall(r"\b[A-Z]{4,}\b", title)
    if caps:
        issues.append(f"有全大写词：{caps}")
    low = title.lower()
    for w in rules["promo"]:
        if w in low:
            issues.append(f"促销语：{w}（平台禁止，扣分/下架风险）")
    for w in rules["medical"]:
        if re.search(r"\b" + re.escape(w) + r"\b", low):
            issues.append(f"高风险宣称：{w}（健康/功能类目慎用）")
    for ch in rules["banned_chars"]:
        if ch in title:
            issues.append(f"特殊字符：{ch}")
    dup = dedupe_tokens(title)
    if dup:
        issues.append(f"词根堆砌：{dup} 重复 3 次以上")
    if title.count(",") > 2:
        issues.append(f"逗号过多：{title.count(',')} 个，读起来碎")
    return issues


def split_keywords(kw):
    """把关键词分四层：核心实体 / 属性 / 场景 / 长尾"""
    core, attr, scene, tail = [], [], [], []
    for k in kw:
        low = k.lower()
        if re.search(r"\bfor\b|\bwith\b|\bideal\b", low) or "for " in low:
            scene.append(k)
        elif re.search(r"\b\d+(\.\d+)?\s*(oz|ml|l|inch|in|cm|lb|kg|pack|pcs)\b", low):
            attr.append(k)
        elif len(words(low)) <= 2:
            attr.append(k)
        elif len(words(low)) >= 4:
            tail.append(k)
        else:
            core.append(k)
    return core, attr, scene, tail


def build_versions(p):
    brand = norm(p.get("brand"))
    core = norm(p.get("product_type"))
    attrs = [norm(x) for x in (p.get("attributes") or []) if norm(x)]
    scenes = [norm(x) for x in (p.get("use_cases") or []) if norm(x)]
    pains = [norm(x) for x in (p.get("pain_points") or []) if norm(x)]

    versions = []
    # A 搜索覆盖：核心词 + 尽可能多的属性/场景
    a, la = build_title(brand, core, attrs + scenes)
    versions.append({"name": "A · 搜索覆盖版", "title": a, "len": la,
                     "fit": "新品期、需要更多搜索入口"})
    # B 转化表达：核心词 + 最强 2 个属性 + 最强场景
    b, lb = build_title(brand, core, attrs[:2] + scenes[:1] + pains[:1])
    versions.append({"name": "B · 转化表达版", "title": b, "len": lb,
                     "fit": "成熟链接、要提点击率和转化率"})
    # C 差异化：核心词 + 痛点解法 + 一个属性
    c, lc = build_title(brand, core, pains[:2] + attrs[:1])
    versions.append({"name": "C · 差异化版", "title": c, "len": lc,
                     "fit": "同质化严重、要靠卖点区分"})
    return versions


def build_highlights(p):
    out = []
    for k, v in (("材质", p.get("material")), ("容量/尺寸", p.get("size")), ("功能", p.get("features"))):
        vals = v if isinstance(v, list) else [v] if v else []
        for x in vals:
            if norm(x):
                out.append(f"{k}：{norm(x)}")
    for x in (p.get("pain_points") or []):
        if norm(x):
            out.append(f"解决：{norm(x)}")
    return out


def build_report(p, rules):
    versions = build_versions(p)
    core, attr, scene, tail = split_keywords(p.get("keywords") or [])
    hl = build_highlights(p)

    lines = []
    lines.append(f'# Listing 优化报告 · {norm(p.get("product_type")) or "未命名产品"}')
    lines.append("")
    lines.append(f'- 品牌：{norm(p.get("brand")) or "（未填）"}')
    lines.append(f"- 关键词：{len(p.get('keywords') or [])} 个｜Title 上限 {MAX_TITLE} 字符")
    lines.append("")

    lines.append("## 一、三个方向的标题候选")
    lines.append("")
    lines.append("| 版本 | 字符数 | 标题 | 适用 |")
    lines.append("|---|---|---|---|")
    for v in versions:
        lines.append(f'| {v["name"]} | {v["len"]}/{MAX_TITLE} | {v["title"]} | {v["fit"]} |')
    lines.append("")

    lines.append("## 二、合规检查")
    lines.append("")
    any_issue = False
    for v in versions:
        issues = check_title(v["title"], rules)
        if issues:
            any_issue = True
            lines.append(f'**{v["name"]}**')
            for i in issues:
                lines.append(f"- {i}")
            lines.append("")
    if not any_issue:
        lines.append("三个版本全部通过：长度合规、无促销语、无高风险宣称、无明显词根堆砌。")
        lines.append("")

    lines.append("## 三、关键词分配（核心词进 Title，其余别硬塞）")
    lines.append("")
    lines.append("| 层级 | 放哪 | 词 |")
    lines.append("|---|---|---|")
    lines.append(f"| 核心实体 | Title | {', '.join(core) or '—'} |")
    lines.append(f"| 属性/材质/尺寸 | Product Highlights | {', '.join(attr) or '—'} |")
    lines.append(f"| 场景/人群 | Bullet、Highlights | {', '.join(scene) or '—'} |")
    lines.append(f"| 长尾/同义 | Search Terms（≤{MAX_ST_BYTES} 字节） | {', '.join(tail) or '—'} |")
    lines.append("")

    lines.append("## 四、Product Highlights 建议")
    lines.append("")
    if hl:
        for x in hl:
            lines.append(f"- {x}")
    else:
        lines.append("- （没填材质/尺寸/功能/痛点，Highlights 无从生成）")
    lines.append("")

    lines.append("## 五、下一步")
    lines.append("")
    lines.append("1. 三版标题各投 3–7 天，看 CTR 与 CVR，别一次全换。")
    lines.append("2. Highlight 里出现的属性，标题里就不要再重复。")
    lines.append("3. 改完 48 小时后再看广告数据，标题变更会影响点击率，别当天就下结论。")
    lines.append("")
    lines.append("> 本报告由本地规则生成，不含客户数据；结论以你自己的报表为准。")
    return "\n".join(lines)


def demo_product():
    return {
        "brand": "",
        "product_type": "Collapsible Dog Water Bowl",
        "attributes": ["Silicone", "Non Slip", "Portable", "750ml"],
        "use_cases": ["for Travel", "for Dogs", "Outdoor"],
        "pain_points": ["Easy to Clean", "Leak Proof"],
        "material": ["Food-grade silicone"],
        "size": ["750ml / 25oz"],
        "features": ["Collapses flat for storage"],
        "keywords": ["dog water bowl", "pet water bowl", "portable dog bowl",
                     "travel dog bowl", "collapsible bowl", "non slip dog bowl",
                     "silicone dog bowl", "dog bowl for hiking", "leak proof dog bowl",
                     "easy clean pet bowl"],
    }


def main():
    ap = argparse.ArgumentParser(description="Listing 标题优化（75 字符新规）")
    ap.add_argument("--input", help="产品信息 JSON")
    ap.add_argument("--demo", action="store_true", help="用内置案例跑")
    ap.add_argument("--out", default="out", help="输出目录")
    ap.add_argument("--rules", default=None, help="自定义规则 JSON")
    args = ap.parse_args()

    if args.demo:
        p = demo_product()
    elif args.input:
        p = json.load(open(args.input, encoding="utf-8"))
    else:
        ap.print_help()
        sys.exit(2)

    rules = load_rules(args.rules)
    report = build_report(p, rules)
    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, "listing_report.md")
    open(path, "w", encoding="utf-8").write(report)
    print(report)
    print(f"\n[已保存] {path}")


if __name__ == "__main__":
    main()

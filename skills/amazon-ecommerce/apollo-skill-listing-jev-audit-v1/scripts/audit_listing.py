#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Listing 审计：硬规则层（代码判定）+ 语义判定层（可选 JEV）+ 行动清单输出。

设计原则：
  1. 能写成规则的，一律交给代码，斩钉截铁给出结论；
  2. 写不成规则的，交给 JEV，每项必须输出置信度；
  3. 不合成加权总分（权重无官方出处），用「通过率 + 分级 + 行动清单」。

两种跑法：
  A. 不需要任何 key（只跑硬规则 12 项 + 行动清单）
     python audit_listing.py --demo --no-jev
     python audit_listing.py --json listing_B0XXXX.json --no-jev
  B. 接 JEV（加跑冗余度 / 属性堆砌 / 宣称风险三项）
     把 TYPESAFE_API_KEY 放进环境变量或同目录 .env，然后去掉 --no-jev

用法：
  python audit_listing.py --json lx_B0XXXXXXXX.json [--json ...] [--no-jev]
  python audit_listing.py --asin B0XXXXXXXX [--proxy http://host:port] [--no-jev]
"""
import argparse
import json
import os
import re
import sys

JEV_URL = "https://api.typesafe.ai/v1/systemone"
TEN = [str(i) for i in range(1, 11)]

# 亚马逊标题高频违禁 / 高风险词（硬黑名单，不做语义判断）
BANNED = [
    "fda approved", "fda cleared", "cure", "treat ", "treatment", "prevent disease",
    "best seller", "#1 best", "guaranteed", "100% safe", "no.1", "number one",
    "antibacterial", "anti-bacterial", "medical grade", "clinically proven",
]

TITLE_LIMIT = 75   # 2026-07-27 起多数类目标题字符上限


# ---------------------------------------------------------------- 硬规则层
def hard_rules(d):
    t = d.get("title") or ""
    bl = d.get("bullets") or []
    attrs = d.get("attributes") or {}
    checks = []

    def add(key, label, ok, detail, level="fail"):
        checks.append({"key": key, "label": label,
                       "status": "pass" if ok else level,
                       "detail": detail})

    n = len(t)
    add("title_len", "标题字符数", n <= TITLE_LIMIT,
        f"{n} 字符 / 上限 {TITLE_LIMIT}" + ("" if n <= TITLE_LIMIT else f"，超 {n-TITLE_LIMIT}"))

    emo = re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", t)
    add("title_emoji", "标题无 emoji/特殊符号", not emo, f"发现 {len(emo)} 个" if emo else "无")

    ABBR = {"RGBW", "RGB", "LED", "LEDS", "USB", "UL", "PVC", "PE", "PET", "3D", "DIY",
            "ABS", "EVA", "BPA", "SPF", "USA", "XMAS", "CCT", "APP", "DC", "AC", "IP"}
    brand_words = {w.upper() for w in re.findall(r"[A-Za-z]+", (d.get("brand") or ""))}
    caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", t)
            if w not in ABBR and w not in brand_words]
    add("title_caps", "标题无全大写喊话词", len(caps) <= 1,
        f"发现 {caps}" if caps else "无")

    words = [w.lower() for w in re.findall(r"[A-Za-z]{4,}", t)]
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    dup = {w: c for w, c in freq.items() if c >= 2}
    add("title_word_dup", "标题无同词重复", not dup,
        f"重复词 {dup}" if dup else "无", level="warn")

    add("bullets_count", "五点条数", len(bl) >= 4,
        f"{len(bl)} 条（建议 5 条）", level="warn" if len(bl) >= 4 else "fail")

    long_b = [i + 1 for i, b in enumerate(bl) if len(b) > 500]
    add("bullet_len", "单条五点不超 500 字符", not long_b,
        f"第 {long_b} 条超长" if long_b else "全部合规")

    ic = d.get("image_count") or 0
    add("image_count", "主图廊图片数", ic >= 7, f"{ic} 张（建议 ≥7）",
        level="warn" if ic >= 5 else "fail")

    add("aplus", "A+ 内容", bool(d.get("has_aplus")),
        "已配置" if d.get("has_aplus") else "未配置", level="warn")

    ac = len(attrs)
    add("attr_count", "前台可见属性项", ac >= 8, f"{ac} 项（建议 ≥8）",
        level="warn" if ac >= 5 else "fail")

    low = (" " + t + " " + " ".join(bl)).lower()
    hits = [w for w in BANNED if w in low]
    add("banned", "违禁/高风险词", not hits, f"命中 {hits}" if hits else "未命中")

    dup_pairs = []
    for i in range(len(bl)):
        for j in range(i + 1, len(bl)):
            a, b = set(re.findall(r"[a-z]{4,}", bl[i].lower())), set(re.findall(r"[a-z]{4,}", bl[j].lower()))
            if a and b:
                jac = len(a & b) / len(a | b)
                if jac > 0.6:
                    dup_pairs.append((i + 1, j + 1, round(jac, 2)))
    add("bullet_dup", "五点之间无高度重复", not dup_pairs,
        f"重复对 {dup_pairs}" if dup_pairs else "无", level="warn")

    vc = len(d.get("variant_options") or [])
    add("variants", "变体覆盖", vc >= 2, f"{vc} 个选项", level="warn")

    passed = sum(1 for c in checks if c["status"] == "pass")
    fails = [c for c in checks if c["status"] == "fail"]
    warns = [c for c in checks if c["status"] == "warn"]
    return {"checks": checks, "passed": passed, "total": len(checks),
            "rate": round(passed / len(checks), 4),
            "fails": fails, "warns": warns}


# ---------------------------------------------------------------- 语义层（可选）
SEMANTIC_QS = {
    "q_redundant": {
        "type": "noul",
        "instructions": ("这个标题里是否出现两处以上重复表达同一个产品实体"
                         "（例如 Christmas Tree / Artificial Tree / Xmas Tree 指向同一个东西）？"),
    },
    "q_attr_stuff": {
        "type": "score", "criteria": TEN,
        "instructions": ("用 1-10 分评估标题的属性堆砌程度：高度、灯数、材质、场景等规格功能信息"
                         "被塞进标题的密度（10=堆得极满，1=几乎没有）。"),
    },
    "q_claim_risk": {
        "type": "score", "criteria": TEN,
        "instructions": ("用 1-10 分评估标题与五点的合规宣称风险：绝对化用语、难证实的性能承诺、"
                         "医疗类功效词等（10=风险极高，1=无风险）。"),
    },
    "q_cross_field_where": {
        "type": "choice",
        "criteria": {
            "一致": "标题与属性表、变体指向同一个产品事实，没有冲突",
            "属性缺字段": "属性表里缺少标题声明的关键规格，无法核对",
            "数值冲突": "标题的规格数值与属性表不同（如尺寸、灯数、容量）",
            "变体冲突": "标题描述的属性与当前变体选项不匹配",
            "品类错配": "标题描述的产品类型与类目/属性指向的不是同一类产品",
        },
        "instructions": "标题与属性表、变体的一致性属于哪一种（单选）？",
    },
}


def jev(env, d):
    import httpx

    state = {
        "title": d.get("title"),
        "bullets": (d.get("bullets") or [])[:5],
        "attributes": d.get("attributes") or {},
        "variant_options": d.get("variant_options") or [],
        "category": d.get("category"),
    }
    body = {"model": env.get("TYPESAFE_MODEL", "jev-latest"),
            "state": state, "questions": SEMANTIC_QS}
    r = httpx.post(JEV_URL, json=body,
                   headers={"Authorization": f"Bearer {env['TYPESAFE_API_KEY']}"},
                   timeout=120)
    r.raise_for_status()
    return r.json()


def pack_semantic(ans):
    out = {}
    a = ans["answers"]
    out["q_redundant"] = {"value": a["q_redundant"]["noul"], "type": "noul"}
    for k in ("q_attr_stuff", "q_claim_risk"):
        v = a[k]
        top = max(v["probabilities"].items(), key=lambda x: x[1])
        out[k] = {"value": v["score"], "confidence": v["confidence"],
                  "mode": v["legend"][top[0]], "mode_prob": top[1], "type": "score"}
    if "q_cross_field_where" in a:
        w = a["q_cross_field_where"]
        best = max(w["probabilities"].items(), key=lambda x: x[1])
        out["q_cross_field_where"] = {"label": w["choice"], "prob": best[1],
                                      "confidence": w.get("confidence")}
    return out


# ---------------------------------------------------------------- 行动清单
def score_pack(d, hard, sem):
    red = []
    if d.get("title") and len(d["title"]) > TITLE_LIMIT:
        red.append(f"标题 {len(d['title'])} 字符，超上限 {TITLE_LIMIT}")
    for c in hard["fails"]:
        if c["key"] != "title_len":
            red.append(f"{c['label']}：{c['detail']}")
    if sem and sem["q_claim_risk"]["value"] >= 7:
        red.append(f"宣称风险 {sem['q_claim_risk']['value']:.2f} 分（≥7 视为高风险）")

    lever = []
    if sem and sem["q_redundant"]["value"] >= 0.6:
        lever.append(f"标题存在重复表达（{sem['q_redundant']['value']:.2f}），删掉重复段可直接降字符数")
    if sem and sem["q_attr_stuff"]["value"] >= 6.5:
        lever.append(f"属性堆砌 {sem['q_attr_stuff']['value']:.2f} 分，把规格迁到 Highlights/五点")
    for c in hard["warns"]:
        if c["key"] == "title_word_dup":
            lever.append(f"标题有重复词（{c['detail']}），删掉重复段可直接降字符数")
        elif c["key"] == "image_count":
            lever.append(f"主图廊偏少（{c['detail']}），补到 7 张以上")
        elif c["key"] == "aplus":
            lever.append("未配 A+，这是转化承接的免费位置")
        elif c["key"] == "attr_count":
            lever.append(f"前台可见属性偏少（{c['detail']}），后台补齐会直接改善筛选项覆盖")
        elif c["key"] == "bullets_count":
            lever.append(f"五点只有 {c['detail']}，补到 5 条")
        elif c["key"] == "variants":
            lever.append(f"变体覆盖少（{c['detail']}），同款不同规格可合并成父子体")

    ignored = ["身份表达力（实测在该品类无区分度，已停用打分）"]
    level = "A" if not red else ("C" if len(red) == 1 else "D")
    return {"level": level, "red_lines": red, "levers": lever, "ignored": ignored}


def run_one(env, d, use_jev=True):
    hard = hard_rules(d)
    sem = pack_semantic(jev(env, d)) if use_jev else None
    return {"asin": d.get("asin"), "title": d.get("title"),
            "title_chars": len(d.get("title") or ""),
            "hard": hard, "semantic": sem,
            "pack": score_pack(d, hard, sem)}


def report(r):
    h, s, p = r["hard"], r["semantic"], r["pack"]
    print(f"\n{'='*78}")
    print(f"ASIN {r['asin']}   标题 {r['title_chars']} 字符   分级 {p['level']}")
    print(f"硬规则 {h['passed']}/{h['total']} 通过（{h['rate']:.0%}）")
    for c in h["checks"]:
        mark = {"pass": "✓", "warn": "!", "fail": "✗"}[c["status"]]
        print(f"   {mark} {c['label']:<22} {c['detail']}")
    if s:
        print("语义层（JEV）：")
        print(f"   冗余度            {s['q_redundant']['value']:.2f}")
        print(f"   属性堆砌          {s['q_attr_stuff']['value']:.2f}"
              f"（置信 {s['q_attr_stuff']['confidence']:.2f}）")
        print(f"   宣称风险          {s['q_claim_risk']['value']:.2f}"
              f"（置信 {s['q_claim_risk']['confidence']:.2f}）")
        cw = s.get("q_cross_field_where", {})
        print(f"   跨字段一致性     {cw.get('label','—')}（{cw.get('prob',0):.0%}）⚠实验项，仅供参考")
    else:
        print("语义层（JEV）：未运行 → 冗余度/堆砌/宣称风险三项本次没有结论，只有硬规则 12 项是实测的")
    if p["red_lines"]:
        print("🔴 红线：")
        for x in p["red_lines"]:
            print(f"   · {x}")
    else:
        print("🔴 红线：无")
    if p["levers"]:
        print("🎯 该改的（按杠杆排序）：")
        for x in p["levers"]:
            print(f"   · {x}")
    print(f"💤 不用管：{', '.join(p['ignored'])}")


def load_env():
    env = {}
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for p in (os.environ.get("JEV_ENV_FILE") or "", os.path.join(here, ".env")):
        if not p or not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="append", default=[])
    ap.add_argument("--asin", action="append", default=[])
    ap.add_argument("--demo", action="store_true", help="用包内 demo 数据跑一遍")
    ap.add_argument("--no-jev", action="store_true",
                    help="不跑语义层（不需要任何 key，只出硬规则 12 项 + 行动清单）")
    ap.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY"))
    ap.add_argument("--out", default="audit_results.json")
    a = ap.parse_args()

    docs = []
    if a.demo:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        docs.append(json.load(open(os.path.join(here, "demo", "demo_listing.json"), encoding="utf-8")))
    docs += [json.load(open(p, encoding="utf-8")) for p in a.json]
    if a.asin:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from fetch_listing import fetch, parse
        for x in a.asin:
            docs.append(parse(fetch(x, a.proxy), x))

    if not docs:
        sys.exit("需要 --json / --asin / --demo 之一")

    use_jev = not a.no_jev
    env = {}
    if use_jev:
        env = load_env()
        if not env.get("TYPESAFE_API_KEY"):
            print("⚠️ 没有 TYPESAFE_API_KEY → 本次自动降级为只跑硬规则层\n")
            use_jev = False

    results = []
    for d in docs:
        try:
            r = run_one(env, d, use_jev)
            results.append(r)
            report(r)
        except Exception as e:
            print(f"ERR {d.get('asin')}: {type(e).__name__} {e}")

    json.dump(results, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n→ {a.out}（{len(results)} 条）")

    from collections import Counter
    print("分级分布:", dict(Counter(r["pack"]["level"] for r in results)))

    print("\n=== 该改哪条（按可行动信号排序）===")
    for r in sorted(results, key=lambda r: (-len(r["pack"]["red_lines"]),
                                            -len(r["pack"]["levers"]))):
        print(f"  {r['asin']}  {r['title_chars']:>3}字符  分级{r['pack']['level']}  "
              f"红线{len(r['pack']['red_lines'])} 该改{len(r['pack']['levers'])}")


if __name__ == "__main__":
    main()

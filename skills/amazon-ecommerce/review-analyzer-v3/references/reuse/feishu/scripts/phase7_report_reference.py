#!/usr/bin/env python3
"""Phase 7 pain-point deep-dive — runnable reference implementation (de-cased template).

This is the GENERIC engine abstracted from real product runs. It turns ONE pain's
pre-pulled reviews into: a mechanism sub-class distribution, brand/ASIN cross-tables,
an attribution + downstream routing table, id-traced quotes, and a self-contained
md + html report — all recomputed from a classified JSON so nothing is fabricated.

HOW TO USE (3 steps):
  1) Pre-pull the pain's reviews to a local JSON (via voc_query.py / your own pull),
     a list of objects: {id, asin, brand, star, title, body, theme, helpful}.
  2) Classify every row into your mechanism sub-taxonomy. TWO modes:
       A) Recommended — let Claude read the JSON and add a `primary` (+ optional
          `secondary`, `evidence`) field to each row, then run this script. It just
          renders; the AI did the judging (matches the skill's anti-hallucination rule).
       B) Rule mode — implement classify_row() with keyword rules for a first pass,
          then have Claude spot-fix. Off by default.
  3) Edit the CONFIG block (CODES + CODE_ATTRIBUTION) for YOUR product, then run:
       python3 phase7_report_reference.py --src work/P1-full.json --seg my-seg --pain P1

Every number in the report is recomputed from the classified rows. Σ(sub-classes)
MUST equal the pain total — validate() enforces it. Replace only the CONFIG; the
engine (stats / cross-tables / render) is product-agnostic.
"""
import argparse, collections, html, json
from pathlib import Path

# ============================== CONFIG — EDIT THIS ==============================
# Your mechanism sub-taxonomy: ~6 codes, MECE, named by failure mechanism (not sentiment).
# These are PLACEHOLDERS — replace with your product's real sub-classes.
CODES = {
    "C1": "子类1（改成你的机理名，如 塑料件断裂）",
    "C2": "子类2（如 金属件失效）",
    "C3": "子类3（如 墙内拉出/锚固失败）",
    "C4": "子类4（如 展开/机构失效）",
    "C5": "子类5（如 时效衰减）",
    "C6": "子类6（如 批次/QC）",
}

# Map each code to ONE attribution bucket (decides the downstream action below).
CODE_ATTRIBUTION = {
    "C1": "产品结构/材料",
    "C2": "产品结构/材料",
    "C3": "锚固机理/承重",
    "C4": "安装预期/使用体验",
    "C5": "产品结构/材料",
    "C6": "制造一致性/QC",
}

# Generic attribution -> downstream routing (from SKILL.md Phase 7 — keep as-is).
ATTRIBUTION_DOWNSTREAM = {
    "产品结构/材料": "产品要修；做图正面回应；文案不可掩盖、不绝对承诺",
    "锚固机理/承重": "产品验证；承重 claim 须绑定墙体/孔径/数量条件（需测试报告）",
    "规格表达/Listing": "文案+主图直接可解决：写清孔径/钻头/件数/尺寸/材质",
    "安装预期/使用体验": "步骤图+视频+Rufus QA 降低误用",
    "制造一致性/QC": "QC 边界化：quality-tested 表达，不承诺零缺陷",
    "夸大/虚假宣传": "撤掉过度 claim，用条件化真实 claim 替代以防差评",
}

LOW_STARS = {"★1", "★2", "★3"}   # adjust if your star format differs
# ===============================================================================


def norm(t):
    return " ".join((t or "").replace("\n", " ").split())


def text(row):
    return norm(f"{row.get('title','')}. {row.get('body','')}")


def low_star(star):
    return star in LOW_STARS


def pct(n, d):
    return f"{(n / d * 100):.1f}%" if d else "0%"


def classify_row(row):
    """Rule-mode fallback (mode B). Off by default — see module docstring.

    Return (primary, secondary). Implement keyword rules for your product if you
    want a first automated pass; otherwise pre-classify with Claude (mode A) and
    this is never called.
    """
    raise NotImplementedError(
        "No `primary` field on this row and classify_row() is not implemented. "
        "Either pre-classify the rows with Claude (add a `primary` field), or "
        "implement classify_row() with your product's keyword rules."
    )


def build_classified(source):
    """Mode A: use the `primary` already on each row (Claude pre-classified).
    Mode B: call classify_row() to derive it. Either way, output one record per row."""
    out = []
    for row in source:
        if "primary" in row and row["primary"]:
            primary = row["primary"]
            secondary = row.get("secondary", "")
        else:
            primary, secondary = classify_row(row)
        if primary not in CODES:
            raise SystemExit(f"row {row.get('id')} has primary={primary!r} not in CODES {list(CODES)}")
        out.append({
            "id": row["id"], "asin": row.get("asin", ""), "brand": row.get("brand", ""),
            "star": row.get("star", ""), "primary": primary, "secondary": secondary,
            "evidence": row.get("evidence") or text(row)[:320],
        })
    return out


def matrix(rows, key):
    out = {}
    for r in rows:
        out.setdefault(r[key], collections.Counter())[r["primary"]] += 1
    return out


def build_stats(source, rows):
    by_id = {r["id"]: r for r in source}
    theme_rows = [{**r, "theme": by_id[r["id"]].get("theme", "")} for r in rows]
    top = {}
    for code in CODES:
        sub = [r for r in rows if r["primary"] == code]
        top[code] = {
            "asin": collections.Counter(r["asin"] for r in sub).most_common(6),
            "brand": collections.Counter(r["brand"] for r in sub).most_common(6),
        }
    return {
        "counts": collections.Counter(r["primary"] for r in rows),
        "low_counts": collections.Counter(r["primary"] for r in rows if low_star(r["star"])),
        "brand_counts": collections.Counter(r["brand"] for r in rows),
        "asin_counts": collections.Counter(r["asin"] for r in rows),
        "brand_matrix": matrix(rows, "brand"),
        "asin_matrix": matrix(rows, "asin"),
        "theme_matrix": matrix(theme_rows, "theme"),
        "by_id": by_id, "by_id_class": {r["id"]: r for r in rows},
        "top_by_primary": top,
    }


def validate(rows, stats, baseline=None):
    """Hard QC gates. Σ(sub-classes) == total is always checked; pass --baseline
    JSON {"total":N,"low":M,"brand":{...},"asin":{...}} to also assert against the
    Phase-0 baseline you recorded when you pre-pulled the pain."""
    assert sum(stats["counts"].values()) == len(rows), "Σ(sub-classes) != total"
    for r in rows:
        assert r["primary"] in CODES
        assert r["secondary"] == "" or r["secondary"] in CODES
        assert r["primary"] != r["secondary"], f"{r['id']} primary==secondary"
        assert r["evidence"], f"{r['id']} missing evidence"
    if baseline:
        assert len(rows) == baseline["total"], (len(rows), baseline["total"])
        if "low" in baseline:
            assert sum(low_star(r["star"]) for r in rows) == baseline["low"]
        for b, n in baseline.get("brand", {}).items():
            assert stats["brand_counts"][b] == n, (b, stats["brand_counts"][b], n)
        for a, n in baseline.get("asin", {}).items():
            assert stats["asin_counts"][a] == n, (a, stats["asin_counts"][a], n)


def md_table(headers, rows):
    out = ["| " + " | ".join(map(str, headers)) + " |",
           "| " + " | ".join("---" for _ in headers) + " |"]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def attribution_rows():
    seen, rows = set(), []
    for code in CODES:
        attr = CODE_ATTRIBUTION.get(code, "")
        key = (attr,)
        if key in seen:
            continue
        seen.add(key)
        rows.append([attr, ATTRIBUTION_DOWNSTREAM.get(attr, "（在 ATTRIBUTION_DOWNSTREAM 补充）")])
    return rows


def build_md(seg, pain, rows, stats):
    total = len(rows)
    c, lc = stats["counts"], stats["low_counts"]
    dist = [[code, CODES[code], c[code], pct(c[code], total), lc[code],
             CODE_ATTRIBUTION.get(code, "")] for code in CODES]
    brand_rows = [[b, t] + [stats["brand_matrix"][b][k] for k in CODES]
                  for b, t in stats["brand_counts"].most_common()]
    asin_rows = []
    for a, t in stats["asin_counts"].most_common(15):
        cc = stats["asin_matrix"][a]
        main = max(CODES, key=lambda k: cc[k])
        asin_rows.append([a, t] + [cc[k] for k in CODES] + [main])
    quote_blocks = []
    for code in CODES:
        quote_blocks.append(f"### {code} {CODES[code]}")
        sub = [r for r in rows if r["primary"] == code][:3]
        for r in sub:
            quote_blocks.append(
                f"> \"{norm(r['evidence'])[:300]}\" — `{r['id']}` · {r['star']} · {r['brand']} · {r['asin']}"
                f"。边界：只证明该条 review 失败，不证明全部批次/全部场景。")
        quote_blocks.append("")
    return "\n".join([
        f"# {seg} VOC {pain} 机理细分",
        "",
        f"> 💬 **白话**：把 {pain} 这个粗痛点拆成 {len(CODES)} 个失败机理，看到底是哪里的问题、打哪个 ASIN。"
        f" 数据口径：{pain} 共 **{total}** 条；每条恰好一个 primary，所有矩阵从分类 JSON 反算。",
        "",
        "## 痛点榜（子类分布）",
        "> 💬 **白话**：每个子机理各占多少、低星多少；这是细分主表。",
        "",
        md_table(["子类", "含义", "条数", f"占{pain}", "低星", "归属"], dist),
        "",
        "## 子类 × 品牌",
        md_table(["品牌", f"{pain}总数"] + list(CODES), brand_rows),
        "",
        "## 子类 × ASIN（Top 15，打哪条链接）",
        md_table(["ASIN", f"{pain}总数"] + list(CODES) + ["重灾子类"], asin_rows),
        "",
        "## 到底是哪里的问题（归因 → 下游动作）",
        "> 💬 **白话**：把子类归到产品/锚固/规格/安装/QC/夸大，决定每条交给产品修还是文案做图。",
        "",
        md_table(["归因（哪里的问题）", "下游动作 downstream"], attribution_rows()),
        "",
        "## id-traced 引文（每条带 ID，可回 JSON 查）",
        "\n".join(quote_blocks).strip(),
        "",
        "## 数据审计",
        md_table(["检查项", "结果"], [
            [f"{pain} 总数", f"{total}/{total}"],
            ["子类合计", f"{sum(c.values())}（必须==总数）"],
            ["低星(★1-3)", sum(low_star(r['star']) for r in rows)],
        ]),
        "",
    ]) + "\n"


def esc(v):
    return html.escape(str(v))


def html_table(headers, rows):
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


CSS = (":root{--ink:#14181f;--ink2:#3d4554;--mut:#6b7280;--bg:#eef0f4;--card:#fff;--line:#e5e8ee;"
       "--blue:#2563eb;--blue-bg:#eff4ff;--blue-bd:#c7d7fe;--green:#16803c;--green-bg:#edfaf1;--green-bd:#b8e6c6;"
       "--red:#b42318;--amber:#b54708;--navy:#101828;--navy2:#1d2939;--r:14px;"
       "--shadow:0 1px 2px rgba(16,24,40,.05),0 4px 16px rgba(16,24,40,.06)}"
       "html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--ink);"
       "font:13.5px/1.62 -apple-system,'PingFang SC','Microsoft YaHei',sans-serif}.wrap{max-width:1120px;margin:0 auto;padding:24px}"
       ".hero{background:linear-gradient(135deg,var(--navy),var(--navy2));color:#fff;border-radius:var(--r);padding:30px}"
       "h1{font-size:26px;margin:0 0 8px}.status{margin:16px 0;background:var(--green-bg);border:1px solid var(--green-bd);"
       "border-radius:var(--r);padding:16px}.badge{background:var(--green);color:#fff;font-weight:700;border-radius:999px;padding:4px 10px}"
       ".stickybar{position:sticky;top:0;z-index:50;margin:14px 0;padding:10px;border:1px solid var(--line);border-radius:12px;"
       "background:rgba(255,255,255,.92);backdrop-filter:blur(8px);display:flex;gap:8px;flex-wrap:wrap}.toc a{color:var(--ink2);"
       "text-decoration:none;border:1px solid var(--line);border-radius:999px;padding:3px 8px}.sec{scroll-margin-top:92px;"
       "background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:20px;margin:14px 0;box-shadow:var(--shadow)}"
       "h2{margin:0 0 8px;font-size:19px}.plain{margin:8px 0 12px;padding:10px;border-left:4px solid var(--blue);"
       "background:var(--blue-bg);border-radius:8px;color:var(--ink2)}table{width:100%;border-collapse:separate;border-spacing:0;"
       "border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:8px 0}th{background:#f4f6f9;text-align:left}"
       "th,td{padding:8px 9px;border-bottom:1px solid var(--line);vertical-align:top}tr:nth-child(even) td{background:#fafbfd}"
       ".id{font-family:ui-monospace,Menlo,monospace;background:var(--blue-bg);color:var(--blue);border-radius:999px;padding:2px 6px}"
       ".qt{border:1px solid var(--line);border-radius:10px;padding:11px;margin:8px 0}.bd{color:var(--mut);font-style:italic;margin-top:6px}"
       ".asin{font-family:ui-monospace,Menlo,monospace;color:var(--blue)}@media print{.stickybar{display:none}}")


def asin_link(a):
    return f'<a class="asin" href="https://www.amazon.com/dp/{esc(a)}" target="_blank" rel="noopener">{esc(a)}</a>'


def build_html(seg, pain, rows, stats):
    total = len(rows)
    c, lc = stats["counts"], stats["low_counts"]
    dist = [[code, esc(CODES[code]), c[code], pct(c[code], total), lc[code], esc(CODE_ATTRIBUTION.get(code, ""))] for code in CODES]
    brand_rows = [[esc(b), t] + [stats["brand_matrix"][b][k] for k in CODES] for b, t in stats["brand_counts"].most_common()]
    asin_rows = []
    for a, t in stats["asin_counts"].most_common(15):
        cc = stats["asin_matrix"][a]
        main = max(CODES, key=lambda k: cc[k])
        asin_rows.append([asin_link(a), t] + [cc[k] for k in CODES] + [main])
    quotes = []
    for code in CODES:
        for r in [x for x in rows if x["primary"] == code][:3]:
            quotes.append(f'<div class="qt"><div><b>{code}</b> <span class="id">{esc(r["id"])}</span> '
                          f'{esc(r["star"])} · {esc(r["brand"])} · {asin_link(r["asin"])}</div>'
                          f'<p>“{esc(norm(r["evidence"])[:300])}”</p>'
                          f'<div class="bd">边界：只证明该条 review 失败，不证明全部批次/全部场景。</div></div>')
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(seg)} {esc(pain)} 机理细分</title>
<style>{CSS}</style></head><body><div class="wrap">
<div class="hero"><h1>{esc(seg)} VOC {esc(pain)} 机理细分</h1>
<p>{esc(pain)} 共 {total} 条逐条重判 → {len(CODES)} 子类分布、品牌/ASIN 矩阵、归因与下游动作。</p></div>
<div class="status"><span class="badge">状态：PASS ✓</span>
<p>💬 白话：所有矩阵从分类 JSON 反算，子类合计=={total}；每条引文带 ID 可回查。</p></div>
<div class="stickybar"><div class="toc">
<a href="#s1">痛点榜</a><a href="#s2">子类×品牌</a><a href="#s3">子类×ASIN</a>
<a href="#s4">归因·下游</a><a href="#s5">引文</a><a href="#s6">数据审计</a></div></div>
<section id="s1" class="sec"><h2>痛点榜（子类分布）</h2>
<div class="plain">💬 每个子机理各占多少、低星多少。</div>{html_table(["子类","含义","条数",f"占{pain}","低星","归属"], dist)}</section>
<section id="s2" class="sec"><h2>子类 × 品牌</h2>{html_table(["品牌",f"{pain}总数"]+list(CODES), brand_rows)}</section>
<section id="s3" class="sec"><h2>子类 × ASIN（打哪条链接）</h2>{html_table(["ASIN",f"{pain}总数"]+list(CODES)+["重灾子类"], asin_rows)}</section>
<section id="s4" class="sec"><h2>到底是哪里的问题（归因 → 下游）</h2>
<div class="plain">💬 决定每条交给产品修还是文案做图。</div>{html_table(["归因","下游动作"], attribution_rows())}</section>
<section id="s5" class="sec"><h2>id-traced 引文</h2>{''.join(quotes)}</section>
<section id="s6" class="sec"><h2>数据审计</h2>{html_table(["检查项","结果"], [[f"{pain}总数",f"{total}/{total}"],["子类合计",sum(c.values())],["低星",sum(low_star(r['star']) for r in rows)]])}</section>
</div></body></html>"""


def main():
    ap = argparse.ArgumentParser(description="Phase 7 pain deep-dive reference renderer")
    ap.add_argument("--src", required=True, help="pre-pulled {pain}-full.json (list of review rows)")
    ap.add_argument("--seg", required=True, help="segment/product slug, e.g. my-anchors")
    ap.add_argument("--pain", required=True, help="pain id, e.g. P1")
    ap.add_argument("--out-root", default="outputs", help="output root (default: outputs)")
    ap.add_argument("--baseline", help="optional baseline json for QC asserts")
    a = ap.parse_args()

    source = json.load(open(a.src, encoding="utf-8"))
    rows = build_classified(source)
    stats = build_stats(source, rows)
    baseline = json.load(open(a.baseline)) if a.baseline else None
    validate(rows, stats, baseline)

    out_dir = Path(a.out_root) / a.seg
    work = out_dir / "_work"
    work.mkdir(parents=True, exist_ok=True)
    (work / f"{a.pain}-classified.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / f"{a.pain}-analysis.md").write_text(build_md(a.seg, a.pain, rows, stats), encoding="utf-8")
    (out_dir / f"{a.pain}-analysis.html").write_text(build_html(a.seg, a.pain, rows, stats), encoding="utf-8")
    print(f"wrote {a.pain}: classified={len(rows)} | dist={dict(stats['counts'])}")
    print(f"  -> {out_dir}/{a.pain}-analysis.md / .html  +  _work/{a.pain}-classified.json")


if __name__ == "__main__":
    main()

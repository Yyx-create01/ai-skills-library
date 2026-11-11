#!/usr/bin/env python3
"""Build a clean standalone HTML report for 盒装混装热缩 — no template contamination."""
import json, os
from datetime import datetime

OUTPUT_DIR = "output/盒装混装热缩-v3-07.08"

with open(f"{OUTPUT_DIR}/deep_voc_data.json", "r", encoding="utf-8") as f:
    d = json.load(f)

m = d["meta"]
kpi = d["kpi"]
dh = d["data_health"]
th = d["thesis"]
es = d["executive_summary"]
do = d["data_overview"]
pp = d["pain_points"]
imp = d["improvements"]
ad = d["action_dashboard"]
comp = d["competitor_analysis"]

def esc(text):
    return str(text).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

# ── Build KPI cards ──
kpi_html = ""
for card in kpi["cards"]:
    style = "good" if "低" in card.get("trend","") or "领先" in card.get("trend","") else ("warn" if "紧急" in card.get("trend","") else "")
    kpi_html += f'''<div class="kpi-card {style}">
<div class="kpi-label">{card["label"]}</div>
<div class="kpi-value">{card["value"]}<span class="kpi-unit">{card.get("unit","")}</span></div>
<div class="kpi-trend">{card.get("trend","")}</div>
<div class="kpi-detail">{card.get("detail","")}</div>
</div>'''

# ── Build data health table ──
dh_html = ""
for row in dh:
    dh_html += f'<tr><td>{row["metric"]}</td><td>{row["value"]}</td><td>{row["verdict"]}</td><td>{row.get("detail","")}</td></tr>'

# ── Build task chain table ──
tc_html = ""
for t in th["task_chain"]:
    tc_html += f'<tr><td><strong>{t["stage"]}</strong></td><td>{t["question"]}</td><td style="color:#94a3b8">{t["invisible"]}</td><td style="color:#dc2626">{t["failure"]}</td></tr>'

# ── Build dimension stats ──
dim_html = ""
for dim in do["dimensions"]:
    icon = {"高":"✅","中":"⚠️","低":"❌"}.get(dim.get("confidence","")[-1] if dim.get("confidence","") else "", "⚠️")
    dim_html += f'<tr><td>{dim["name"]}</td><td>{dim["value"]}</td><td>{dim["confidence"]}</td><td>{dim.get("note","")}</td></tr>'

# ── Build signals ──
signals = do.get("signals", [])
sig_html = ""
for s in signals:
    if isinstance(s, dict):
        stype = s.get("type","")
        color = {"强信号":"#dc2626","中信号":"#d97706","弱信号":"#64748b"}.get(stype,"#64748b")
        sig_html += f'<li class="ul-item"><strong style="color:{color}">[{stype}]</strong> {s["signal"]}<br><small>证据: {s["evidence"]} → {s["action"]}</small></li>'
    else:
        sig_html += f'<li class="ul-item">{s}</li>'

# ── Build failure modes table ──
fm_html = ""
for fm in pp["failure_modes"]:
    sev = fm["severity"]
    sev_class = {"critical":"sev-fatal","high":"sev-severe","medium":"sev-moderate","low":"sev-mild"}.get(sev,"sev-moderate")
    quotes_html = "<br>".join(f'<span class="review-quote">"{q}"</span>' for q in (fm["quotes"] if isinstance(fm["quotes"],list) else [fm["quotes"]]))
    fm_html += f'<tr><td><span class="{sev_class}">{fm["mode"]}</span></td><td><strong>{fm["count"]}</strong></td><td>{fm["pct"]}</td><td>{quotes_html}</td></tr>'

# ── Build weighted ranking ──
wr_html = ""
for w in pp["weighted_ranking"]:
    badge = {"P1":"badge-p0","P2":"badge-p0","P3":"badge-p1","P4":"badge-p2"}.get(w["id"],"badge-p2")
    wr_html += f'<tr><td><span class="{badge}">{w["id"]}</span></td><td>{w["problem"]}</td><td>{w["total"]}</td><td>{w["pct"]}</td><td>{w["severity"]}</td><td>{w["priority"]}</td><td>{w.get("quadrant","")}</td><td>{w.get("routing","")}</td></tr>'

# ── Build pain point details ──
pd_html = ""
for pd_ in pp["details"]:
    chain = pd_.get("chain",{})
    if isinstance(chain, dict):
        chain_text = f'任务: {chain.get("task","")}<br>失败: {chain.get("failure","")}<br>后果: {chain.get("consequence","")}'
    else:
        chain_text = str(chain)
    boundary = pd_.get("boundary",{})
    if isinstance(boundary, dict):
        bound_text = "<br>".join(f"<strong>{k}</strong>: {v}" for k,v in boundary.items())
    else:
        bound_text = str(boundary)
    quotes = pd_.get("quotes",[])
    q_html = ""
    for q in quotes:
        if isinstance(q, dict):
            q_html += f'<blockquote>"{q.get("text","")}" — helpful:{q.get("helpful",0)}</blockquote>\n'
        else:
            q_html += f'<blockquote>{q}</blockquote>\n'

    sev_cls = {"critical":"sev-fatal","high":"sev-severe","medium":"sev-moderate","low":"sev-mild"}.get(pd_.get("severity",""),"sev-moderate")
    pd_html += f'''
<h3 id="sec-6-{pd_["id"]}">痛点{pd_["id"]}：{pd_["title"]}</h3>
<div class="insight-box">
<p><strong>象限定位</strong>：{pd_.get("quadrant","")} | <strong>严重度</strong>：<span class="{sev_cls}">{pd_.get("severity","")}</span> | <strong>优先级</strong>：{pd_.get("priority","")}</p>
<p><strong>任务→失败→后果</strong>：<br>{chain_text}</p>
<p><strong>根源</strong>：{pd_.get("root_cause","")}</p>
<p><strong>分歧边界判断</strong>：<br>{bound_text}</p>
<p><strong>用户原话</strong>：</p>{q_html}
<p><strong>如果改产品</strong>：<br>{pd_.get("fix_product","").replace(chr(10),"<br>")}</p>
<p><strong>如果改表达</strong>：<br>{pd_.get("fix_expression","").replace(chr(10),"<br>")}</p>
</div>'''

# ── Build improvements ──
def build_impr_html(items):
    if isinstance(items, str):
        return items
    html = ""
    for item in items:
        if isinstance(item, dict):
            html += f'''<div class="impr-card">
<h4>{item.get("title","")}</h4>
<p><strong>Why</strong>: {item.get("why","")}</p>
<p><strong>How</strong>: {item.get("how","")}</p>
<p><strong>Impact</strong>: {item.get("impact","")} | <strong>Effort</strong>: {item.get("effort","")}</p>
<p class="voc-anchor"><strong>VOC锚点</strong>: {item.get("voc_anchor","")}</p>
</div>'''
    return html

prod_html = build_impr_html(imp.get("product",[]))
expr_html = build_impr_html(imp.get("expression",[]))
defs_html = build_impr_html(imp.get("defense",[]))

# ── Build action dashboard ──
actions = ad.get("actions",[])
act_html = ""
if isinstance(actions, list) and actions:
    act_html = '<div class="table-wrap"><table><tr><th>ID</th><th>类别</th><th>行动</th><th>优先级</th><th>影响</th><th>投入</th><th>时间线</th></tr>'
    for a in actions:
        badge = {"P1":"badge-p0","P2":"badge-p1","P3":"badge-p2"}.get(a.get("priority",""),"badge-p2")
        act_html += f'<tr><td>{a.get("id","")}</td><td>{a.get("category","")}</td><td>{a.get("action","")}</td><td><span class="{badge}">{a.get("priority","")}</span></td><td>{a.get("impact","")}</td><td>{a.get("effort","")}</td><td>{a.get("timeline","")}</td></tr>'
    act_html += '</table></div>'

qws = ad.get("quick_wins",[])
qw_html = ""
if isinstance(qws, list):
    for qw in qws:
        if isinstance(qw, dict):
            qw_html += f'<div class="quick-win-card"><div class="quick-win-title">✅ {qw.get("action","")}</div><div class="quick-win-desc">Why: {qw.get("why","")}<br>VOC: {qw.get("voc","")}</div></div>'

# ── Build competitor sections ──
comp_listing = comp.get("listing","")
comp_reviews = comp.get("reviews","")
comp_qa = comp.get("qa","")
comp_pos = comp.get("positioning","")
comp_vis = comp.get("visual","")

# ═══════════════════════════════════════════════════════════
# ASSEMBLE HTML
# ═══════════════════════════════════════════════════════════
html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>深度洞察分析报告：盒装混装热缩</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>
:root{{
  --font-body: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans SC", sans-serif;
  --font-mono: "SF Mono", "Cascadia Code", Consolas, monospace;
  --font-display: "Noto Sans SC", -apple-system, sans-serif;
  --bg: #fafbfc; --surface: #fff; --text: #1e293b; --text-dim: #64748b; --text-muted: #94a3b8;
  --border: #e2e8f0; --border-bright: #cbd5e1;
  --gold: #b8860b; --blue: #2563eb; --red: #dc2626; --red-light: #fef2f2;
  --green: #16a34a; --green-light: #f0fdf4; --amber: #d97706; --amber-light: #fffbeb;
  --accent-light: #eff6ff;
  --sp-xs: 4px; --sp-sm: 8px; --sp-md: 16px; --sp-lg: 24px; --sp-xl: 32px; --sp-2xl: 48px; --sp-3xl: 64px;
  --radius: 8px; --sidebar-w: 260px;
}}
*{{margin:0;padding:0;box-sizing:border-box}}
html{{font-size:16px;scroll-behavior:smooth}}
body{{font-family:var(--font-body);background:var(--bg);color:var(--text);line-height:1.65;-webkit-font-smoothing:antialiased}}
.layout{{display:flex;min-height:100vh}}
.sidebar{{position:fixed;top:0;left:0;width:var(--sidebar-w);height:100vh;background:var(--surface);border-right:1px solid var(--border);overflow-y:auto;padding:24px 20px;z-index:10;font-size:13px}}
.sidebar h4{{font-size:11px;text-transform:uppercase;letter-spacing:0.5px;color:var(--text-muted);margin-bottom:12px}}
.sidebar a{{display:block;padding:4px 8px;color:var(--text-dim);text-decoration:none;border-radius:4px;margin:1px 0}}
.sidebar a:hover,.sidebar a.active{{color:var(--blue);background:var(--accent-light)}}
.sidebar a.l2{{padding-left:8px;font-weight:500}}
.main{{margin-left:var(--sidebar-w);flex:1;max-width:960px;padding:48px 56px 80px}}
.header-meta{{display:flex;flex-wrap:wrap;gap:var(--sp-lg);margin-bottom:var(--sp-lg);font-family:var(--font-mono);font-size:0.7rem;text-transform:uppercase;letter-spacing:0.14em;color:var(--text-muted)}}
.report-title{{font-family:var(--font-display);font-size:clamp(2rem,4.5vw,3rem);font-weight:700;letter-spacing:-0.02em;line-height:1.1;margin-bottom:var(--sp-sm);color:var(--text)}}
.section{{margin-bottom:var(--sp-3xl)}}
.section-title{{font-family:var(--font-display);font-size:1.5rem;font-weight:600;color:var(--text);margin-bottom:var(--sp-lg);padding-bottom:var(--sp-md);border-bottom:1px solid var(--border)}}
.kpi-strip{{display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--border);border-radius:var(--radius);overflow:hidden;margin-bottom:var(--sp-2xl)}}
.kpi-strip .kpi-card{{background:var(--surface);padding:var(--sp-lg) var(--sp-xl)}}
.kpi-strip .kpi-label{{font-family:var(--font-mono);font-size:0.65rem;text-transform:uppercase;letter-spacing:0.12em;color:var(--text-muted);margin-bottom:var(--sp-sm)}}
.kpi-strip .kpi-value{{font-family:var(--font-mono);font-size:2rem;font-weight:600;color:var(--text);line-height:1}}
.kpi-strip .kpi-unit{{font-size:0.85rem;font-weight:400;color:var(--text-dim);margin-left:2px}}
.kpi-strip .kpi-trend{{font-size:0.75rem;color:var(--blue);margin-top:4px}}
.kpi-strip .kpi-detail{{font-size:0.7rem;color:var(--text-muted);margin-top:4px;line-height:1.4}}
.kpi-strip .kpi-card.warn .kpi-value{{color:var(--red)}}
.kpi-strip .kpi-card.good .kpi-value{{color:var(--green)}}
.judgement-panel{{border-radius:10px;padding:var(--sp-2xl);background:var(--surface);border:1px solid var(--border);margin-bottom:var(--sp-2xl)}}
.judgement-panel .kicker{{font-family:var(--font-mono);font-size:0.65rem;letter-spacing:0.18em;text-transform:uppercase;color:var(--gold);margin-bottom:var(--sp-md)}}
.judgement-panel .judgement-title{{font-family:var(--font-display);font-size:1.8rem;line-height:1.15;font-weight:700;color:var(--text);margin-bottom:var(--sp-lg)}}
.judgement-panel .judgement-detail{{color:var(--text-dim);font-size:0.95rem;line-height:1.8}}
.table-wrap{{overflow-x:auto;margin:16px 0;border-radius:var(--radius);border:1px solid var(--border)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{background:#f1f5f9;color:#334155;font-weight:600;padding:10px 12px;text-align:left;font-size:12px;border-bottom:2px solid var(--border)}}
td{{padding:10px 12px;border-bottom:1px solid var(--border);vertical-align:top;font-size:12px;line-height:1.6}}
tr:last-child td{{border-bottom:none}}
tr:hover td{{background:#f8fafc}}
.sev-fatal{{display:inline-block;background:var(--red-light);color:var(--red);padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}}
.sev-severe{{display:inline-block;background:var(--amber-light);color:var(--amber);padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}}
.sev-moderate{{display:inline-block;background:#f0f9ff;color:#0284c7;padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}}
.sev-mild{{display:inline-block;background:#f5f5f5;color:#78716c;padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}}
.badge-p0{{display:inline-block;background:var(--red);color:#fff;padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}}
.badge-p1{{display:inline-block;background:var(--amber);color:#fff;padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}}
.badge-p2{{display:inline-block;background:#64748b;color:#fff;padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}}
blockquote{{padding:14px 20px;margin:16px 0;background:var(--accent-light);border-left:4px solid var(--blue);border-radius:0 var(--radius) var(--radius) 0;font-size:14px;color:#475569}}
blockquote.白话{{background:var(--amber-light);border-left-color:var(--amber)}}
.mermaid-wrap{{background:var(--surface);padding:20px;margin:16px 0;border-radius:var(--radius);border:1px solid var(--border);overflow-x:auto}}
code{{background:#f1f5f9;padding:1px 5px;border-radius:3px;font-size:13px}}
pre{{background:#1e293b;color:#e2e8f0;padding:16px 20px;border-radius:var(--radius);overflow-x:auto;font-size:13px;line-height:1.6;margin:12px 0}}
pre code{{background:transparent;padding:0;color:inherit}}
hr.section-divider{{border:none;border-top:1px solid var(--border);margin:32px 0}}
p{{margin:8px 0}}
strong{{font-weight:600;color:#0f172a}}
ul,ol{{padding-left:24px;margin:8px 0}}
li{{padding:3px 0;line-height:1.7}}
.ul-item{{list-style:disc;color:#334155}}
.ol-item{{list-style:decimal;color:#334155}}
.insight-box{{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:16px 20px;margin:12px 0}}
.insight-box h4{{margin-top:0;color:var(--gold)}}
.review-quote{{font-style:italic;color:var(--text-dim);display:block;padding:4px 12px;border-left:2px solid var(--gold);margin:4px 0;font-size:13px}}
h3{{font-size:17px;font-weight:600;margin:32px 0 10px;color:#334155}}
h4{{font-size:15px;font-weight:600;margin:20px 0 8px;color:#475569}}
.persona-card{{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:var(--sp-lg);margin-bottom:var(--sp-md)}}
.persona-card h3{{margin-top:0;font-size:16px}}
.impr-card{{background:var(--surface);border:1px solid var(--border);border-left:3px solid var(--blue);border-radius:var(--radius);padding:var(--sp-md) var(--sp-lg);margin-bottom:var(--sp-md)}}
.impr-card h4{{margin-top:0;color:var(--blue)}}
.quick-win-card{{background:var(--green-light);border:1px solid var(--border);border-radius:var(--radius);padding:var(--sp-md) var(--sp-lg);margin-bottom:var(--sp-sm)}}
.quick-win-title{{font-weight:600;color:var(--green);margin-bottom:4px}}
.quick-win-desc{{font-size:0.85rem;color:var(--text-dim)}}
.voc-anchor{{font-size:0.8rem;color:var(--text-muted);font-style:italic;margin-top:8px}}
.aplus-module{{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:var(--sp-lg);margin-bottom:var(--sp-md)}}
.aplus-module h4{{margin-top:0;color:var(--blue)}}
.footer{{text-align:center;padding:48px 0 24px;color:var(--text-muted);font-size:12px;border-top:1px solid var(--border);margin-top:48px}}
@media(max-width:860px){{.sidebar{{display:none}}.main{{margin-left:0;padding:24px 16px}}}}
</style>
</head>
<body>
<div class="layout">
<nav class="sidebar">
  <h4 style="font-size:15px;color:#0f172a;font-weight:700;margin-bottom:16px">盒装混装热缩</h4>
  <h4>目录</h4>
  <a href="#sec-0" class="l2">〇、第一屏判断</a>
  <a href="#sec-1" class="l2">一、洞察总览</a>
  <a href="#sec-2" class="l2">二、数据概览</a>
  <a href="#sec-3" class="l2">三、用户画像</a>
  <a href="#sec-4" class="l2">四、典型用户解析</a>
  <a href="#sec-5" class="l2">五、卖点验证</a>
  <a href="#sec-6" class="l2">六、痛点归因</a>
  <a href="#sec-7" class="l2">七、情感背离分析</a>
  <a href="#sec-8" class="l2">八、假好评识别</a>
  <a href="#sec-9" class="l2">九、场景×痛点</a>
  <a href="#sec-10" class="l2">十、JTBD地图</a>
  <a href="#sec-11" class="l2">十一、关键词聚类</a>
  <a href="#sec-12" class="l2">十二、购买动机</a>
  <a href="#sec-13" class="l2">十三、竞品分析</a>
  <a href="#sec-14" class="l2">十四、机会与差异化</a>
  <a href="#sec-15" class="l2">十五、改进建议</a>
  <a href="#sec-16" class="l2">十六、行动看板</a>
  <a href="#sec-17" class="l2">十七、7图策略</a>
  <a href="#sec-18" class="l2">十八、A+方案</a>
  <a href="#sec-19" class="l2">十九、Listing文案</a>
</nav>
<main class="main">

<div class="header-meta">
  <span>ASIN: {m["our_asin"]}</span><span>品牌: {m["our_brand"]}</span><span>市场: {m["market"]}</span><span>{m["date"]}</span>
</div>
<h1 class="report-title">深度洞察分析报告：盒装混装热缩</h1>

<!-- ═══════════ 〇、第一屏判断 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-0">〇、第一屏判断</h2>
<blockquote class="白话">💬 <strong>白话</strong>：在挖数据之前，先回答三个问题——用户到底在买什么？从买到用的完整链路哪步容易翻车？每个问题谁负责——产品修、运营改、还是做图补？</blockquote>

<div class="judgement-panel">
<div class="kicker">CORE THESIS</div>
<div class="judgement-title">用户买的不是520个端子，是"一盒搞定所有接线，压得紧、不漏水、做完就忘了"的确定性。</div>
<div class="judgement-detail">
{th["core_thesis"]}
</div>
</div>

<h3>任务链：从买到用的完整链路</h3>
<div class="table-wrap"><table>
<tr><th>阶段</th><th>用户要判断什么</th><th>买前看不见什么</th><th>失败后怎样</th></tr>
{tc_html}
</table></div>
</div>

<!-- ═══════════ 一、洞察总览 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-1">一、洞察总览</h2>
<blockquote class="白话">💬 <strong>白话</strong>：60秒看完这一页就够了。后面的章节都是这一页的展开。</blockquote>

<div class="kpi-strip">{kpi_html}</div>

<h3>核心判断</h3>
{chr(10).join(f'<p><strong>{i+1}. {j}</strong></p>' for i,j in enumerate(es.get("judgments",[])))}

<h3>三直觉</h3>
<ol class="md-list">
{chr(10).join(f'<li class="ol-item" value="{i+1}"><strong>{it.get("title","")}</strong>：{it.get("detail","")}</li>' for i,it in enumerate(es.get("intuitions",[])))}
</ol>

<div class="insight-box">
<h4>战略方向</h4>
<p>{es.get("strategy","")}</p>
</div>
</div>

<!-- ═══════════ 二、数据概览 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-2">二、关键数据概览</h2>
<blockquote class="白话">💬 <strong>白话</strong>：标注信度等级，区分"从数据来的"和"推断的"。</blockquote>

<h3>数据体检</h3>
<div class="table-wrap"><table>
<tr><th>指标</th><th>数值</th><th>判断</th><th>说明</th></tr>
{dh_html}
</table></div>

<h3>维度统计</h3>
<div class="table-wrap"><table>
<tr><th>维度</th><th>数值</th><th>信度</th><th>备注</th></tr>
{dim_html}
</table></div>

<h3>数据信号</h3>
<ul class="md-list">{sig_html}</ul>
</div>

<!-- ═══════════ 三、用户画像 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-3">三、核心用户画像</h2>
<blockquote class="白话">💬 <strong>白话</strong>：买这盒端子的主要是谁？他们在什么场景下用？最怕什么？</blockquote>
{d["personas"]}
</div>

<!-- ═══════════ 四、典型用户解析 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-4">四、典型用户深度解析</h2>
<blockquote class="白话">💬 <strong>白话</strong>：三个真实用户故事，每句话都有review_id锚定。</blockquote>
{d["user_stories"]}
</div>

<!-- ═══════════ 五、卖点验证 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-5">五、核心卖点与价值验证</h2>
<blockquote class="白话">💬 <strong>白话</strong>：Listing上说的那些卖点，用户买账吗？每个卖点五层分析——发现、数据、落差、原话、用户怎么描述好处。</blockquote>
{d["selling_points"]}
</div>

<!-- ═══════════ 六、痛点归因 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-6">六、主要痛点与负面归因</h2>
<blockquote class="白话">💬 <strong>白话</strong>：逐条读了全部37条差评，归成5类失败模式。每个痛点给完整链路——任务→失败→后果+分歧边界+产品方案/表达方案双路径。</blockquote>

<h3>失败模式分布</h3>
<div class="table-wrap"><table>
<tr><th>失败模式</th><th>差评数</th><th>占差评%</th><th>典型原话</th></tr>
{fm_html}
</table></div>

<h3>痛点四象限定位</h3>
<div class="mermaid-wrap"><pre class="mermaid">
{pp["mermaid_diagram"]}
</pre></div>

<h3>加权痛点榜</h3>
<div class="table-wrap"><table>
<tr><th>ID</th><th>问题</th><th>总量</th><th>频次%</th><th>严重度</th><th>优先级</th><th>象限</th><th>路由</th></tr>
{wr_html}
</table></div>

{pd_html}
</div>

<!-- ═══════════ 七、情感背离 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-7">七、评分与文本情感背离</h2>
<blockquote class="白话">💬 <strong>白话</strong>：有些评论正文骂得很凶却给了4星，有些标题写"good quality"却是2星。这些矛盾点藏着什么信号？</blockquote>
{d["sentiment_divergence"]}
</div>

<!-- ═══════════ 八、假好评 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-8">八、假好评识别</h2>
<blockquote class="白话">💬 <strong>白话</strong>：有没有刷的好评？有没有Vine评论？评分健康吗？</blockquote>
{d["fake_positives"]}
</div>

<!-- ═══════════ 九、场景×痛点 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-9">九、使用场景 × 痛点交叉分析</h2>
<blockquote class="白话">💬 <strong>白话</strong>：同一个产品在汽车上和在家里用，翻车方式完全不一样。</blockquote>
{d["scene_analysis"]}
</div>

<!-- ═══════════ 十、JTBD ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-10">十、用户核心任务 JTBD 地图</h2>
<blockquote class="白话">💬 <strong>白话</strong>：用户"雇佣"这盒端子到底要完成什么任务？每个任务的完成度是多少？</blockquote>
{d["jtbd"]}
</div>

<!-- ═══════════ 十一、关键词聚类 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-11">十一、关键词与话题聚类</h2>
<blockquote class="白话">💬 <strong>白话</strong>：用户在评论里反复提哪些词？好评差评说的是同一套词但情绪相反？</blockquote>
{d["keyword_clustering"]}
</div>

<!-- ═══════════ 十二、购买动机 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-12">十二、购买动机归因链</h2>
<blockquote class="白话">💬 <strong>白话</strong>：用户为什么点进这个Listing？为什么下单？为什么下次不买了？</blockquote>
{d["purchase_motivation"]}
</div>

<!-- ═══════════ 十三、竞品分析 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-13">十三、竞品深度分析</h2>
<blockquote class="白话">💬 <strong>白话</strong>：把自己分析透了再看别人。本品是品类差评率最低的（18.1%），但Kuject评论量是我们的两倍。竞品的差评模式和我们一样吗？有什么我们可以学的？</blockquote>

<h3>Part 1: Listing 学习</h3>
{comp_listing}

<h3>Part 2: 评论分析</h3>
{comp_reviews}

<h3>Part 3: Q&A 犹豫点</h3>
{comp_qa}

<h3>Part 4: 定位总图</h3>
{comp_pos}

<h3>Part 5: 视觉对比</h3>
{comp_vis}
</div>

<!-- ═══════════ 十四、机会与差异化 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-14">十四、潜在机会与差异化</h2>
<blockquote class="白话">💬 <strong>白话</strong>：基于本品优势和竞品弱点，有哪些可以抓住的机会？</blockquote>
{d["differentiation"]}
</div>

<!-- ═══════════ 十五、改进建议 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-15">十五、改进建议与优先级</h2>
<blockquote class="白话">💬 <strong>白话</strong>：三栏分类——改产品的、改表达的、加防御的。每栏按优先级排。</blockquote>

<h3>产品改进</h3>
{prod_html}

<h3>表达优化</h3>
{expr_html}

<h3>防御声明</h3>
{defs_html}
</div>

<!-- ═══════════ 十六、行动看板 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-16">十六、行动决策仪表盘</h2>
<blockquote class="白话">💬 <strong>白话</strong>：前面分析了一大堆，现在揉成一张决策看板——做什么、先做什么、预期效果怎样。</blockquote>

<h3>行动项</h3>
{act_html}

<h3>快速胜利</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin:16px 0">
{qw_html}
</div>

<div class="insight-box">
<h4>决策总结</h4>
{ad.get("conclusion","")}
</div>
</div>

<!-- ═══════════ 十七、7图策略 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-17">十七、7张图策略 Brief</h2>
<blockquote class="白话">💬 <strong>白话</strong>：每张图回答一个差评暴露的信任缺口。不说"应该做什么"，说"因为用户说了XX，所以做YY"。</blockquote>
{d["image_strategy"]}
</div>

<!-- ═══════════ 十八、A+方案 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-18">十八、A+ 5模块方案</h2>
<blockquote class="白话">💬 <strong>白话</strong>：trust_clarity 策略，带买家浏览路径设计。</blockquote>
{d["aplus_plan"]}
</div>

<!-- ═══════════ 十九、Listing文案 ═══════════ -->
<div class="section">
<h2 class="section-title" id="sec-19">十九、CDQ 合规 Listing 文案</h2>
<blockquote class="白话">💬 <strong>白话</strong>：每条改写锚定到用户原话，与原版逐项对比差异。</blockquote>
{d["listing_copy"]}
</div>

<div class="footer">
<p>报告生成：2026-07-08 | 方法论：Deep Mode 逐条阅读 | 本品 ASIN: B08JGFGQXL (haisstronica) | 204条评论全量分析</p>
<p>数据来源：[全量打标] + [Deep Mode逐条] + [飞书 Listing/Alexa Q&A] | 所有原话引用标注 review_id</p>
</div>

</main>
</div>
<script>mermaid.initialize({{startOnLoad:true,theme:"neutral"}});</script>
</body>
</html>'''

output_path = f"{OUTPUT_DIR}/深度洞察报告_盒装混装热缩.html"
os.makedirs(OUTPUT_DIR, exist_ok=True)
with open(output_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Standalone report written: {output_path}")
print(f"Size: {len(html):,} chars")

# Verify no 铲型 contamination
if "铲型" in html:
    print("WARNING: 铲型 found in output!")
else:
    print("CLEAN: Zero 铲型 references")

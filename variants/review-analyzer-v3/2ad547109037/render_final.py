#!/usr/bin/env python3
"""Convert deep_voc_data.json to renderer-compatible format and render HTML."""
import json, sys, os
from pathlib import Path

OUTPUT_DIR = "output/盒装混装热缩-v3-07.08"

# Load our rich data
with open(f"{OUTPUT_DIR}/deep_voc_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# ── Convert improvements to HTML strings ──
for section in ["product", "expression", "defense"]:
    items = data["improvements"].get(section, [])
    if isinstance(items, list) and items and isinstance(items[0], dict):
        html = ""
        for item in items:
            html += f"""<div class="impr-card">
<h4>{item.get('title', '')}</h4>
<p><strong>Why</strong>: {item.get('why', '')}</p>
<p><strong>How</strong>: {item.get('how', '')}</p>
<p><strong>Impact</strong>: {item.get('impact', '')} | <strong>Effort</strong>: {item.get('effort', '')}</p>
<p class="voc-anchor"><strong>VOC</strong>: {item.get('voc_anchor', '')}</p>
</div>\n"""
        data["improvements"][section] = html

# ── Convert action_dashboard to strings ──
ad = data["action_dashboard"]

# Actions table
actions = ad.get("actions", [])
if isinstance(actions, list) and actions and isinstance(actions[0], dict):
    html = '<div class="table-wrap"><table><tr><th>ID</th><th>类别</th><th>行动</th><th>优先级</th><th>影响</th><th>投入</th><th>时间</th><th>负责人</th></tr>\n'
    for a in actions:
        html += f'<tr><td>{a.get("id","")}</td><td>{a.get("category","")}</td><td>{a.get("action","")}</td><td><span class="badge-p0">{a.get("priority","")}</span></td><td>{a.get("impact","")}</td><td>{a.get("effort","")}</td><td>{a.get("timeline","")}</td><td>{a.get("owner","")}</td></tr>\n'
    html += '</table></div>'
    ad["actions"] = html

# Quick wins
qws = ad.get("quick_wins", [])
if isinstance(qws, list) and qws and isinstance(qws[0], dict):
    html = ""
    for qw in qws:
        html += f'<div class="quick-win"><strong>✅ {qw.get("action","")}</strong><br><small>Why: {qw.get("why","")} | VOC: {qw.get("voc","")}</small></div>\n'
    ad["quick_wins"] = html

# ── Convert executive_summary judgments and intuitions to expected format ──
es = data["executive_summary"]
judgments = es.get("judgments", [])
if isinstance(judgments, list) and judgments and isinstance(judgments[0], dict):
    es["judgments"] = [f'{j.get("area","")}: {j.get("judgment","")} — {j.get("detail","")} [信度: {j.get("confidence","")}]' for j in judgments]

intuitions = es.get("intuitions", [])
if isinstance(intuitions, list) and intuitions and isinstance(intuitions[0], dict):
    es["intuitions"] = [f'{i.get("title","")}: {i.get("detail","")}' for i in intuitions]

# Coverage
cov = es.get("coverage", {})
if isinstance(cov, dict):
    lines = []
    for k, v in cov.items():
        lines.append(f"<strong>{k}</strong>: {v}")
    es["coverage"] = "<br>".join(lines)

# Positioning
pos = es.get("positioning", {})
if isinstance(pos, dict):
    es["positioning"] = f"<p><strong>当前位置</strong>: {pos.get('current','')}</p><p><strong>目标位置</strong>: {pos.get('target','')}</p><p><strong>差距</strong>: {pos.get('gap','')}</p>"

# ── Convert pain_points quotes format ──
pp = data["pain_points"]
for fm in pp.get("failure_modes", []):
    if isinstance(fm.get("quotes"), list):
        fm["quotes"] = "<br>".join(f'<span class="review-quote">"{q}"</span>' for q in fm["quotes"])

for detail in pp.get("details", []):
    if isinstance(detail.get("quotes"), list):
        qs = []
        for q in detail["quotes"]:
            if isinstance(q, dict):
                qs.append(f'"{q["text"]}" — helpful:{q["helpful"]}')
            else:
                qs.append(str(q))
        detail["quotes"] = qs
    # Chain
    chain = detail.get("chain", {})
    if isinstance(chain, dict):
        detail["chain"] = f'<strong>任务</strong>: {chain.get("task","")}<br><strong>失败</strong>: {chain.get("failure","")}<br><strong>后果</strong>: {chain.get("consequence","")}'
    # Boundary
    boundary = detail.get("boundary", {})
    if isinstance(boundary, dict):
        parts = []
        for k, v in boundary.items():
            parts.append(f'<strong>{k}</strong>: {v}')
        detail["boundary"] = "<br>".join(parts)
    # Fix product/expression
    for fix_key in ["fix_product", "fix_expression"]:
        if isinstance(detail.get(fix_key), str):
            detail[fix_key] = detail[fix_key].replace("\n", "<br>")

# ── Add KPI style ──
for card in data["kpi"].get("cards", []):
    if "style" not in card:
        card["style"] = ""

# ── Add data_overview dimension mapping ──
for dim in data["data_overview"].get("dimensions", []):
    if "dim" not in dim:
        dim["dim"] = dim.get("name", "")
    if "category" not in dim:
        dim["category"] = dim.get("value", "")
    if "pct" not in dim:
        dim["pct"] = ""
    if "n" not in dim:
        dim["n"] = ""
    if "source" not in dim:
        dim["source"] = "[Deep Mode逐条]"
    if "reliability" not in dim:
        conf = dim.get("confidence", "中")
        dim["reliability"] = "high" if "高" in str(conf) else ("mid" if "中" in str(conf) else "low")

# Convert signals to strings
signals = data["data_overview"].get("signals", [])
if isinstance(signals, list) and signals and isinstance(signals[0], dict):
    data["data_overview"]["signals"] = [
        f'[{s.get("type","")}] {s.get("signal","")} — 证据: {s.get("evidence","")} → {s.get("action","")}'
        for s in signals
    ]

# ── Save compatible version ──
compat_path = f"{OUTPUT_DIR}/deep_voc_data_compat.json"
with open(compat_path, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Compatible data saved: {compat_path}")

# ── Render HTML ──
sys.path.insert(0, str(Path("src/templates/deep-voc").absolute()))
from render import render

html = render(data)
output_html = f"{OUTPUT_DIR}/深度洞察报告_盒装混装热缩.html"
os.makedirs(OUTPUT_DIR, exist_ok=True)
Path(output_html).write_text(html, encoding="utf-8")
print(f"✅ Report rendered: {output_html}")
print(f"   {len(html)} chars, {html.count('<h2')} h2 sections")

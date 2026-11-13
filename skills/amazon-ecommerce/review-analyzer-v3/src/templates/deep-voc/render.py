#!/usr/bin/env python3
"""
Deep VOC Report Renderer — generic template engine.
Usage: python render.py <data.json> [output.html]

Template placeholders are plain {{key}} markers.
The render() function substitutes them from the data dict.
All product-specific content comes from data — zero hardcoded analysis.
"""
import json, sys
from pathlib import Path
from datetime import datetime

TEMPLATE_DIR = Path(__file__).parent
TEMPLATE_FILE = TEMPLATE_DIR / "report_template.html"


def load_template() -> str:
    return TEMPLATE_FILE.read_text(encoding="utf-8")


def render(data: dict, template: str = None) -> str:
    """Substitute {{placeholders}} in template with data values.

    data keys used (all optional — missing keys render as empty string):
      meta: product_name, short_name, category, date, our_asin, our_brand, market
      kpi.cards: list of {label, value, unit, trend, detail, style}
      data_health: list of {metric, value, verdict, detail}
      thesis: core_thesis (HTML str), judgement_title (str), task_chain (list of {stage, question, invisible, failure})
      executive_summary: coverage (str), judgments (HTML str or list→rendered), intuitions (HTML str or list→rendered),
                         positioning (str), strategy (str)
      data_overview: dimensions (list of {name, value, confidence, note}),
                     signals (list of str or dict)
      pain_points: failure_modes, mermaid_diagram, weighted_ranking, details
      improvements: product (HTML str), expression (HTML str), defense (HTML str)
      action_dashboard: actions (HTML str), quick_wins (HTML str), conclusion (HTML str)
      competitor_analysis: listing, reviews, qa, visual, positioning (all HTML str)
      HTML-string chapters: personas, user_stories, selling_points, sentiment_divergence,
          fake_positives, scene_analysis, jtbd, keyword_clustering, purchase_motivation,
          differentiation, image_strategy, aplus_plan, listing_copy
    """
    if template is None:
        template = load_template()

    m = data.get("meta", {})
    kpi = data.get("kpi", {})
    dh = data.get("data_health", [])
    th = data.get("thesis", {})
    es = data.get("executive_summary", {})
    do = data.get("data_overview", {})
    pp = data.get("pain_points", {})
    comp = data.get("competitor_analysis", {})
    impr = data.get("improvements", {})
    ad = data.get("action_dashboard", {})

    html = template

    # ── Meta ──
    html = html.replace("{{品类简称}}", m.get("short_name", m.get("product_name", "")))
    header_meta = f'<span>ASIN: {m.get("our_asin","")}</span><span>品牌: {m.get("our_brand","")}</span><span>市场: {m.get("market","")}</span><span>{m.get("date","")}</span>'
    html = html.replace("{{报头元信息}}", header_meta)
    html = html.replace("{{报告脚注}}",
        f'报告生成：{m.get("date",datetime.now().strftime("%Y-%m-%d"))} | 本品 ASIN: {m.get("our_asin","")} ({m.get("our_brand","")}) | 样本数：{m.get("sample_count","未提供")} | 数据来源：{m.get("data_source","未提供，请核实")}')

    # ── KPI strip ──
    kpi_html = ""
    for card in kpi.get("cards", []):
        style = card.get("style", "")
        unit_span = f'<span class="kpi-unit">{card.get("unit","")}</span>' if card.get("unit") else ""
        trend_html = f'<div style="font-size:0.75rem;color:var(--blue);margin-top:4px">{card.get("trend","")}</div>' if card.get("trend") else ""
        detail_html = f'<div style="font-size:0.7rem;color:var(--text-muted);margin-top:4px;line-height:1.4">{card.get("detail","")}</div>' if card.get("detail") else ""
        kpi_html += f'<div class="kpi-card {style}"><div class="kpi-label">{card["label"]}</div><div class="kpi-value">{card["value"]}{unit_span}</div>{trend_html}{detail_html}</div>\n'
    html = html.replace("{{KPI卡片行}}", kpi_html)

    # ── Data health table ──
    dh_html = ""
    for row in dh:
        dh_html += f'<tr><td>{row.get("metric","")}</td><td>{row.get("value","")}</td><td>{row.get("verdict","")}</td><td>{row.get("detail","")}</td></tr>\n'
    html = html.replace("{{数据体检表}}", dh_html)

    # ── Thesis ──
    html = html.replace("{{核心Thesis}}", th.get("core_thesis", ""))
    html = html.replace("{{判断标题}}", th.get("judgement_title", ""))

    tc_html = ""
    for t in th.get("task_chain", []):
        tc_html += f'<tr><td><strong>{t.get("stage","")}</strong></td><td>{t.get("question","")}</td><td style="color:#94a3b8">{t.get("invisible","")}</td><td style="color:#dc2626">{t.get("failure","")}</td></tr>\n'
    html = html.replace("{{任务链表}}", tc_html)

    # ── Executive summary ──
    # coverage: dict → 内联标签行；str → 原样
    cov = es.get("coverage", "")
    if isinstance(cov, dict):
        cov_labels = {
            "total_ours": "本品评论", "negatives_read": "差评精读", "mid_read": "中评精读",
            "positives_read": "好评精读", "competitor_sample": "竞品样本",
        }
        parts = [f'<strong>{cov_labels.get(k, k)}</strong>: {v}' for k, v in cov.items()]
        cov = '📊 ' + ' ｜ '.join(parts)
    html = html.replace("{{覆盖率账本}}", str(cov))

    # judgments: list of dict{area,judgment,detail,confidence} → 表格；list of str → 段落
    judgments = es.get("judgments", [])
    if isinstance(judgments, list) and judgments and isinstance(judgments[0], dict):
        conf_badge = {"HIGH": "badge-p0", "MEDIUM": "badge-p1", "LOW": "badge-p2"}
        rows = ""
        for j in judgments:
            cb = conf_badge.get(j.get("confidence", ""), "badge-p2")
            rows += f'<tr><td><strong>{j.get("area","")}</strong></td><td>{j.get("judgment","")}</td><td>{j.get("detail","")}</td><td><span class="{cb}">{j.get("confidence","")}</span></td></tr>\n'
        judgments = f'<div class="table-wrap"><table><tr><th>维度</th><th>判断</th><th>依据</th><th>信度</th></tr>\n{rows}</table></div>'
    elif isinstance(judgments, list):
        judgments = "".join(f"<p><strong>{i+1}. {j}</strong></p>\n" for i, j in enumerate(judgments))
    html = html.replace("{{核心判断}}", str(judgments))

    # intuitions: list of dict{title,detail} → 有序列表；list of str → 有序列表
    intuitions = es.get("intuitions", [])
    if isinstance(intuitions, list):
        items = ""
        for i, it in enumerate(intuitions):
            if isinstance(it, dict):
                items += f'<li class="ol-item" value="{i+1}"><strong>{it.get("title","")}</strong>：{it.get("detail","")}</li>\n'
            else:
                items += f'<li class="ol-item" value="{i+1}">{it}</li>\n'
        intuitions = items
    html = html.replace("{{三直觉}}", str(intuitions))

    # positioning: dict{current,target,gap} → 结构化；str → 原样
    pos = es.get("positioning", "")
    if isinstance(pos, dict):
        pos = (f'<p><strong>当前定位</strong>：{pos.get("current","")}</p>'
               f'<p><strong>目标定位</strong>：{pos.get("target","")}</p>'
               f'<p><strong>差距</strong>：{pos.get("gap","")}</p>')
    html = html.replace("{{产品定位}}", str(pos))
    html = html.replace("{{战略方向}}", str(es.get("strategy", "")))

    # ── Data overview ──
    dim_html = ""
    for d in do.get("dimensions", []):
        icon = {"高":"✅","中":"⚠️","低":"❌"}.get(d.get("confidence","")[-1] if d.get("confidence","") else "", "⚠️")
        dim_html += f'<tr><td>{d.get("name",d.get("dim",""))}</td><td>{d.get("value",d.get("category",""))}</td><td>{d.get("confidence","")} {icon}</td><td>{d.get("note","")}</td></tr>\n'
    html = html.replace("{{维度统计表}}", dim_html)
    signals = do.get("signals", [])
    sig_html = ""
    for s in signals:
        if isinstance(s, dict):
            stype = s.get("type","")
            color = {"强信号":"#dc2626","中信号":"#d97706","弱信号":"#64748b"}.get(stype,"#64748b")
            sig_html += f'<li class="ul-item"><strong style="color:{color}">[{stype}]</strong> {s.get("signal",str(s))}<br><small>证据: {s.get("evidence","")} → {s.get("action","")}</small></li>\n'
        else:
            sig_html += f'<li class="ul-item">{s}</li>\n'
    html = html.replace("{{数据信号}}", sig_html)

    # ── Pain points ──
    fm_html = ""
    for fm in pp.get("failure_modes", []):
        sev_class = {"critical":"sev-fatal","high":"sev-severe","medium":"sev-moderate","low":"sev-mild"}.get(fm.get("severity",""),"sev-moderate")
        quotes_html = "<br>".join(f'<span class="review-quote">"{q}"</span>' for q in (fm["quotes"] if isinstance(fm.get("quotes"),list) else [str(fm.get("quotes",""))]))
        fm_html += f'<tr><td><span class="{sev_class}">{fm.get("mode","")}</span></td><td><strong>{fm.get("count","")}</strong></td><td>{fm.get("pct","")}</td><td>{quotes_html}</td></tr>\n'
    html = html.replace("{{失败模式表}}", fm_html)
    html = html.replace("{{Mermaid痛点图}}", pp.get("mermaid_diagram", ""))

    wr_html = ""
    for w in pp.get("weighted_ranking", []):
        badge = {"P1":"badge-p0","P2":"badge-p0","P3":"badge-p1","P4":"badge-p2"}.get(w.get("id",""),"badge-p2")
        wr_html += f'<tr><td><span class="{badge}">{w.get("id","")}</span></td><td>{w.get("problem","")}</td><td>{w.get("total","")}</td><td>{w.get("pct","")}</td><td>{w.get("severity","")}</td><td>{w.get("priority","")}</td><td>{w.get("quadrant","")}</td><td>{w.get("routing","")}</td></tr>\n'
    html = html.replace("{{加权痛点榜}}", wr_html)

    pd_html = ""
    for pd_ in pp.get("details", []):
        chain = pd_.get("chain",{})
        if isinstance(chain, dict):
            chain_text = f'<strong>任务</strong>: {chain.get("task","")}<br><strong>失败</strong>: {chain.get("failure","")}<br><strong>后果</strong>: {chain.get("consequence","")}'
        else:
            chain_text = str(chain)
        boundary = pd_.get("boundary",{})
        if isinstance(boundary, dict):
            bound_text = "<br>".join(f"<strong>{k}</strong>: {v}" for k,v in boundary.items())
        else:
            bound_text = str(boundary)
        q_html = ""
        for q in pd_.get("quotes",[]):
            if isinstance(q, dict):
                q_html += f'<blockquote>"{q.get("text","")}" — helpful:{q.get("helpful",0)}</blockquote>\n'
            else:
                q_html += f'<blockquote>{q}</blockquote>\n'
        sev_cls = {"critical":"sev-fatal","high":"sev-severe","medium":"sev-moderate","low":"sev-mild"}.get(pd_.get("severity",""),"sev-moderate")
        fix_product = pd_.get("fix_product","").replace("\n","<br>")
        fix_expr = pd_.get("fix_expression","").replace("\n","<br>")
        pd_html += f'''<h3 id="sec-6-{pd_.get("id","")}">痛点{pd_.get("id","")}：{pd_.get("title","")}</h3>
<div class="insight-box">
<p><strong>象限定位</strong>：{pd_.get("quadrant","")} | <strong>严重度</strong>：<span class="{sev_cls}">{pd_.get("severity","")}</span> | <strong>优先级</strong>：{pd_.get("priority","")}</p>
<p><strong>任务→失败→后果</strong>：<br>{chain_text}</p>
<p><strong>根源</strong>：{pd_.get("root_cause","")}</p>
<p><strong>分歧边界判断</strong>：<br>{bound_text}</p>
<p><strong>用户原话</strong>：</p>{q_html}
<p><strong>如果改产品</strong>：<br>{fix_product}</p>
<p><strong>如果改表达</strong>：<br>{fix_expr}</p>
</div>\n'''
    html = html.replace("{{痛点P1-P5}}", pd_html)

    # ── HTML-string chapters (already HTML from data) ──
    for key in ["personas", "user_stories", "selling_points", "sentiment_divergence",
                "fake_positives", "scene_analysis", "jtbd", "keyword_clustering",
                "purchase_motivation", "differentiation", "image_strategy", "aplus_plan", "listing_copy"]:
        val = data.get(key, "")
        if isinstance(val, str):
            html = html.replace("{{" + key + "}}", val)

    # ── Improvements (handles both list-of-dicts and HTML strings) ──
    def _render_impr_list(items):
        """Convert list of dicts to HTML cards."""
        if not items or not isinstance(items, list):
            return ""
        html_out = ""
        for item in items:
            if isinstance(item, dict):
                html_out += f'''<div style="background:var(--surface);border:1px solid var(--border);border-left:3px solid var(--blue);border-radius:var(--radius);padding:12px 16px;margin-bottom:12px">
<h4 style="margin-top:0;color:var(--blue)">{item.get("title","")}</h4>
<p><strong>Why</strong>: {item.get("why","")}</p>
<p><strong>How</strong>: {item.get("how","")}</p>
<p><strong>Impact</strong>: {item.get("impact","")} | <strong>Effort</strong>: {item.get("effort","")}</p>
<p style="font-size:0.8rem;color:var(--text-muted);font-style:italic">{item.get("voc_anchor","")}</p>
</div>'''
        return html_out

    for section in ["product", "expression", "defense"]:
        key_map = {"product": "产品改进", "expression": "表达优化", "defense": "防御声明"}
        val = impr.get(section, "")
        if isinstance(val, str):
            html = html.replace("{{" + key_map[section] + "}}", val)
        elif isinstance(val, list):
            html = html.replace("{{" + key_map[section] + "}}", _render_impr_list(val))

    # ── Action dashboard (handles both list-of-dicts and HTML strings) ──
    def _render_action_table(items):
        if not items or not isinstance(items, list):
            return ""
        html_out = '<div class="table-wrap"><table><tr><th>ID</th><th>类别</th><th>行动</th><th>优先级</th><th>影响</th><th>投入</th><th>时间线</th><th>负责人</th></tr>'
        for a in items:
            if isinstance(a, dict):
                badge = {"P1":"badge-p0","P2":"badge-p1","P3":"badge-p2"}.get(a.get("priority",""),"badge-p2")
                html_out += f'<tr><td>{a.get("id","")}</td><td>{a.get("category","")}</td><td>{a.get("action","")}</td><td><span class="{badge}">{a.get("priority","")}</span></td><td>{a.get("impact","")}</td><td>{a.get("effort","")}</td><td>{a.get("timeline","")}</td><td>{a.get("owner","")}</td></tr>'
        html_out += '</table></div>'
        return html_out

    def _render_quick_wins(items):
        if not items or not isinstance(items, list):
            return ""
        html_out = '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px;margin:16px 0">'
        for qw in items:
            if isinstance(qw, dict):
                html_out += f'<div style="background:var(--green-light);border:1px solid var(--border);border-radius:var(--radius);padding:12px 16px"><strong style="color:var(--green)">{qw.get("action","")}</strong><br><small style="color:var(--text-dim)">{qw.get("why","")} | VOC: {qw.get("voc","")}</small></div>'
        html_out += '</div>'
        return html_out

    for key, placeholder in [("actions","行动项表格"), ("quick_wins","快速胜利"), ("conclusion","决策总结")]:
        val = ad.get(key, "")
        if isinstance(val, str):
            html = html.replace("{{" + placeholder + "}}", val)
        elif key == "actions" and isinstance(val, list):
            html = html.replace("{{" + placeholder + "}}", _render_action_table(val))
        elif key == "quick_wins" and isinstance(val, list):
            html = html.replace("{{" + placeholder + "}}", _render_quick_wins(val))

    # ── Competitor analysis (HTML strings) ──
    for key in ["listing", "reviews", "qa", "visual", "positioning"]:
        placeholder = "{{竞品" + key + "}}"
        val = comp.get(key, "")
        if isinstance(val, str):
            html = html.replace(placeholder, val)

    return html


def main():
    if len(sys.argv) < 2:
        print("Usage: python render.py <data.json> [output.html]")
        sys.exit(1)

    data_path = Path(sys.argv[1])
    if not data_path.exists():
        print(f"ERROR: {data_path} not found")
        sys.exit(1)

    data = json.loads(data_path.read_text(encoding="utf-8"))

    output_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path("output") / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"

    html = render(data)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    print(f"Report rendered: {output_path}")
    print(f"  {len(html)} chars, {html.count('<h2')} chapters")
    # Warn if any placeholder remains unrendered
    import re
    remaining = re.findall(r'\{\{[^}]+\}\}', html)
    if remaining:
        print(f"  WARNING: {len(remaining)} unrendered placeholder(s): {remaining[:5]}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Convert the deep VOC analysis Markdown report into a styled HTML page.

Usage: python render_html.py [report.md] [output.html]
If no args, auto-detects from output/ directory.
"""
import re, sys
from pathlib import Path
from datetime import datetime


def md_body_to_html(text: str) -> tuple:
    """Convert MD body to HTML. Returns (body_html, toc_items, kpi_data)."""
    lines = text.split("\n")
    html = []
    toc = []
    kpis = {}
    in_code = False
    in_table = False
    in_mermaid = False
    table_header = True

    for line in lines:
        stripped = line.strip()

        # Mermaid
        if stripped.startswith("```mermaid"):
            in_mermaid = True
            html.append('<div class="mermaid-wrap"><pre class="mermaid">')
            continue
        if in_mermaid:
            if stripped == "```":
                in_mermaid = False
                html.append("</pre></div>")
                continue
            html.append(line)
            continue

        # Code
        if stripped.startswith("```"):
            if in_code:
                html.append("</code></pre>")
                in_code = False
            else:
                lang = stripped[3:].strip() or ""
                cls = f' class="language-{lang}"' if lang else ""
                html.append(f"<pre><code{cls}>")
                in_code = True
            continue
        if in_code:
            html.append(line)
            continue

        # Headings → register in TOC
        if line.startswith("#### "):
            anchor = _slug(line[5:])
            toc.append({"level": 4, "text": line[5:], "anchor": anchor})
            # Detect special section types for visual treatment
            h4_text = line[5:]
            card_class = ""
            if re.match(r"机会\s*\d", h4_text):
                card_class = " card-opportunity"
            elif re.match(r"痛点|卖点|画像|建议", h4_text):
                card_class = " card-highlight"
            html.append(f'<h4 class="subsection-title{card_class}" id="{anchor}">{h4_text}</h4>')
            continue
        if line.startswith("### "):
            anchor = _slug(line[4:])
            toc.append({"level": 3, "text": line[4:], "anchor": anchor})
            html.append(f'<h3 id="{anchor}">{line[4:]}</h3>')
            continue
        if line.startswith("## "):
            anchor = _slug(line[3:])
            toc.append({"level": 2, "text": line[3:], "anchor": anchor})
            html.append(f'<h2 class="section-title" id="{anchor}">{line[3:]}</h2>')
            continue
        if line.startswith("# "):
            toc.append({"level": 1, "text": line[2:], "anchor": "top"})
            html.append(f'<h1 class="report-title">{line[2:]}</h1>')
            continue

        # Blockquotes
        if line.startswith("> "):
            cls = ""
            content = line[2:]
            if content.startswith("💬"):
                cls = ' class="白话"'
            html.append(f"<blockquote{cls}>{content}</blockquote>")
            continue

        # Tables
        if "|" in line and stripped.startswith("|"):
            if not in_table:
                html.append('<div class="table-wrap"><table>')
                in_table = True
                table_header = True
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells):
                table_header = False
                continue
            tag = "th" if table_header else "td"
            table_header = False
            html.append(
                "<tr>"
                + "".join(f"<{tag}>{_colorize_cell(c)}</{tag}>" for c in cells)
                + "</tr>"
            )
            continue
        elif in_table:
            html.append("</table></div>")
            in_table = False

        # Horizontal rules
        if stripped == "---":
            html.append('<hr class="section-divider">')
            continue

        # Empty line
        if not stripped:
            html.append("")
            continue

        # ── Lists ──
        # Ordered list: 1. text
        ol_match = re.match(r"^(\d+)\.\s+(.+)", stripped)
        # Unordered list: - text or * text
        ul_match = re.match(r"^[-*]\s+(?!\*\*)(.+)", stripped)
        # Nested list:   - text
        nest_match = re.match(r"^\s{2,4}[-*]\s+(.+)", stripped)

        if ol_match:
            html.append(f'<li class="ol-item" value="{ol_match.group(1)}">{_inline_fmt(ol_match.group(2))}</li>')
            continue
        if nest_match:
            html.append(f'<li class="ul-nested">{_inline_fmt(nest_match.group(1))}</li>')
            continue
        if ul_match:
            html.append(f'<li class="ul-item">{_inline_fmt(ul_match.group(1))}</li>')
            continue

        # ── Definition-list: - **key**：value ──
        dl_match = re.match(r"^- \*\*(.+?)\*\*[：:]\s*(.+)", stripped)
        if dl_match:
            key, val = dl_match.group(1), dl_match.group(2)
            html.append(f'<div class="dl-item"><span class="dl-key">{key}</span><span>{val}</span></div>')
            continue

        # Inline formatting
        processed = _inline_fmt(line)

        html.append(f"<p>{processed}</p>")

    if in_table:
        html.append("</table></div>")
    if in_code:
        html.append("</code></pre>")

    # ── Post-process: wrap consecutive <li> elements ──
    wrapped = []
    i = 0
    while i < len(html):
        line = html[i]
        if line.startswith("<li "):
            # Determine list type
            is_ordered = 'class="ol-item"' in line
            tag = "ol" if is_ordered else "ul"
            wrapped.append(f"<{tag} class=\"md-list\">")
            while i < len(html) and html[i].startswith("<li "):
                wrapped.append(html[i])
                i += 1
            wrapped.append(f"</{tag}>")
        else:
            wrapped.append(line)
            i += 1

    return "\n".join(wrapped), toc


def _slug(text: str) -> str:
    """Generate a simple anchor ID."""
    # Keep Chinese + alphanumeric
    s = re.sub(r"[^\w一-鿿]+", "-", text.strip())
    return s.strip("-") or "section"


def _inline_fmt(text: str) -> str:
    """Apply inline formatting: bold, code, badges."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\[(P[012])\]", r'<span class="badge badge-\1">\1</span>', text)
    return text


def _colorize_cell(cell: str) -> str:
    """Add color spans to table cells with known patterns."""
    # Severity tags
    for sev, cls in [("致命", "sev-fatal"), ("严重", "sev-severe"),
                      ("一般", "sev-moderate"), ("轻微", "sev-mild")]:
        cell = cell.replace(sev, f'<span class="{cls}">{sev}</span>')
    # Priority scores
    for tag, cls in [("P0", "badge-p0"), ("P1", "badge-p1"), ("P2", "badge-p2")]:
        cell = cell.replace(tag, f'<span class="{cls}">{tag}</span>')
    # ✅ ⚠️ ❌
    for emoji, cls in [("✅", "icon-ok"), ("⚠️", "icon-warn"), ("❌", "icon-err"),
                        ("🟡", "icon-yellow"), ("🔴", "icon-red"), ("⚪", "icon-gray")]:
        cell = cell.replace(emoji, f'<span class="{cls}">{emoji}</span>')
    return cell


CSS = r"""
*{margin:0;padding:0;box-sizing:border-box}
:root{
  --c-bg:#fafbfc;
  --c-surface:#fff;
  --c-text:#1e293b;
  --c-muted:#64748b;
  --c-border:#e2e8f0;
  --c-accent:#2563eb;
  --c-accent-light:#eff6ff;
  --c-red:#dc2626;
  --c-red-light:#fef2f2;
  --c-green:#16a34a;
  --c-green-light:#f0fdf4;
  --c-amber:#d97706;
  --c-amber-light:#fffbeb;
  --sidebar-w:260px;
  --radius:8px;
}
body{
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans SC",sans-serif;
  background:var(--c-bg);
  color:var(--c-text);
  line-height:1.75;
  font-size:15px;
}

/* ── Layout ── */
.layout{display:flex;min-height:100vh}
.sidebar{
  position:fixed;top:0;left:0;width:var(--sidebar-w);height:100vh;
  background:var(--c-surface);border-right:1px solid var(--c-border);
  overflow-y:auto;padding:24px 20px;z-index:10;font-size:13px;
}
.sidebar h4{font-size:11px;text-transform:uppercase;letter-spacing:0.5px;
  color:var(--c-muted);margin-bottom:12px}
.sidebar a{display:block;padding:4px 8px;color:var(--c-muted);
  text-decoration:none;border-radius:4px;margin:1px 0}
.sidebar a:hover,.sidebar a.active{color:var(--c-accent);background:var(--c-accent-light)}
.sidebar a.l2{padding-left:8px;font-weight:500}
.sidebar a.l3{padding-left:22px;font-size:12px}
.sidebar a.l4{padding-left:36px;font-size:11px;color:#94a3b8}
.main{margin-left:var(--sidebar-w);flex:1;max-width:900px;padding:48px 56px 80px}

/* ── Header ── */
.report-title{font-size:30px;font-weight:800;letter-spacing:-0.5px;
  line-height:1.3;margin-bottom:8px;color:#0f172a}
.section-title{font-size:20px;font-weight:700;margin:48px 0 16px;
  padding-bottom:10px;border-bottom:2px solid var(--c-accent);color:#0f172a}
h3{font-size:17px;font-weight:600;margin:32px 0 10px;color:#334155}
.subsection-title{font-size:15px;font-weight:600;margin:20px 0 8px;padding:6px 0;color:#475569}
h4.card-opportunity{font-size:16px;font-weight:700;color:#0f172a;
  padding:12px 16px;margin:24px 0 12px;background:linear-gradient(135deg,#eff6ff,#f0fdf4);
  border-left:4px solid #2563eb;border-radius:0 var(--radius) var(--radius) 0}
h4.card-highlight{font-size:16px;font-weight:700;color:#0f172a;
  padding:12px 16px;margin:24px 0 12px;background:#fffbeb;
  border-left:4px solid #d97706;border-radius:0 var(--radius) var(--radius) 0}
/* Definition-list style for - **key**: value */
.dl-item{display:flex;gap:8px;margin:4px 0;font-size:14px}
.dl-item .dl-key{font-weight:600;color:#334155;white-space:nowrap}
.dl-item .dl-key::after{content:':'}

/* ── KPI Grid ── */
.kpi-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));
  gap:12px;margin:24px 0}
.kpi-card{background:var(--c-surface);padding:16px 20px;border-radius:var(--radius);
  border:1px solid var(--c-border);text-align:center}
.kpi-card .kpi-val{font-size:28px;font-weight:800;color:#0f172a}
.kpi-card .kpi-label{font-size:11px;color:var(--c-muted);margin-top:2px;
  text-transform:uppercase;letter-spacing:0.3px}
.kpi-card.warn .kpi-val{color:var(--c-red)}
.kpi-card.good .kpi-val{color:var(--c-green)}

/* ── Tables ── */
.table-wrap{overflow-x:auto;margin:16px 0;border-radius:var(--radius);
  border:1px solid var(--c-border)}
table{width:100%;border-collapse:collapse;font-size:12px;table-layout:fixed}
th{background:#f1f5f9;color:#334155;font-weight:600;padding:8px 10px;
  text-align:left;font-size:12px;border-bottom:2px solid var(--c-border)}
td{padding:8px 10px;border-bottom:1px solid var(--c-border);
  vertical-align:top;font-size:12px;line-height:1.5}
tr:last-child td{border-bottom:none}
tr:hover td{background:#f8fafc}

/* ── Severity badges ── */
.sev-fatal{display:inline-block;background:var(--c-red-light);color:var(--c-red);
  padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}
.sev-severe{display:inline-block;background:var(--c-amber-light);color:var(--c-amber);
  padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}
.sev-moderate{display:inline-block;background:#f0f9ff;color:#0284c7;
  padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}
.sev-mild{display:inline-block;background:#f5f5f5;color:#78716c;
  padding:1px 8px;border-radius:4px;font-weight:600;font-size:11px}
.badge-p0{display:inline-block;background:var(--c-red);color:#fff;
  padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}
.badge-p1{display:inline-block;background:var(--c-amber);color:#fff;
  padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}
.badge-p2{display:inline-block;background:#64748b;color:#fff;
  padding:1px 8px;border-radius:4px;font-weight:700;font-size:11px}

/* ── Blockquotes ── */
blockquote{padding:14px 20px;margin:16px 0;
  background:var(--c-accent-light);border-left:4px solid var(--c-accent);
  border-radius:0 var(--radius) var(--radius) 0;font-size:14px;color:#475569}
blockquote.白话{background:var(--c-amber-light);border-left-color:var(--c-amber)}

/* ── Mermaid ── */
.mermaid-wrap{background:var(--c-surface);padding:20px;margin:16px 0;
  border-radius:var(--radius);border:1px solid var(--c-border);
  overflow-x:auto}
.mermaid-wrap pre{background:transparent;font-size:12px;line-height:1.6}

/* ── Code ── */
code{background:#f1f5f9;padding:1px 5px;border-radius:3px;font-size:13px}
pre{background:#1e293b;color:#e2e8f0;padding:16px 20px;border-radius:var(--radius);
  overflow-x:auto;font-size:13px;line-height:1.6;margin:12px 0}
pre code{background:transparent;padding:0;color:inherit}

/* ── Misc ── */
hr.section-divider{border:none;border-top:1px solid var(--c-border);margin:32px 0}
p{margin:6px 0}
strong{font-weight:600;color:#0f172a}
/* ── Lists ── */
.md-list{padding-left:24px;margin:8px 0}
.md-list li{padding:3px 0;line-height:1.7}
li.ul-item{list-style:disc;color:#334155}
li.ul-item::marker{color:#94a3b8}
li.ul-nested{list-style:circle;color:#64748b;font-size:14px;margin-left:16px}
li.ol-item{list-style:decimal;color:#334155}
li.ol-item::marker{font-weight:600;color:#64748b}
.footer{text-align:center;padding:48px 0 24px;color:var(--c-muted);
  font-size:12px;border-top:1px solid var(--c-border);margin-top:48px}
.icon-ok{color:var(--c-green)}.icon-warn{color:var(--c-amber)}
.icon-err{color:var(--c-red)}.icon-yellow{color:var(--c-amber)}
.icon-red{color:var(--c-red)}.icon-gray{color:#94a3b8}

/* ── Mobile ── */
@media(max-width:860px){
  .sidebar{display:none}
  .main{margin-left:0;padding:24px 16px}
  .report-title{font-size:22px}
  .section-title{font-size:17px}
}
@media print{
  .sidebar{display:none}
  .main{margin-left:0;padding:0}
  body{font-size:12px}
}
"""


def extract_kpis(text: str) -> str:
    """Extract KPI cards from the data report section."""
    total = re.search(r"评论总量[：:]\s*(\d+)", text)
    tagged = re.search(r"打标成功率[：:]\s*(\d+)", text)
    pos = re.search(r"正面推荐[^0-9]*(\d+)[^0-9]*(\d+\.?\d*)%", text)
    neg = re.search(r"负面[^0-9]*(\d+)[^0-9]*(\d+\.?\d*)%", text)
    avg = re.search(r"平均评分[：:]\s*(\d+\.?\d*)", text)

    return ""


def main():
    if len(sys.argv) >= 3:
        md_path = Path(sys.argv[1])
        html_path = Path(sys.argv[2])
    else:
        out = Path("output")
        dirs = sorted(
            [d for d in out.iterdir() if d.is_dir()],
            key=lambda d: d.stat().st_mtime, reverse=True,
        )
        if not dirs:
            print("No output dir found")
            sys.exit(1)
        base = dirs[0]
        reports = list(base.glob("分析洞察报告*.md"))
        if not reports:
            reports = list(base.glob("VOC*.md"))
        if not reports:
            print(f"No report MD found in {base.name}")
            sys.exit(1)
        md_path = reports[0]
        html_path = base / f"可视化洞察报告_{base.name}.html"

    if not md_path.exists():
        print(f"Not found: {md_path}")
        sys.exit(1)

    md = md_path.read_text(encoding="utf-8")
    body, toc = md_body_to_html(md)
    kpis = extract_kpis(md)

    # Title
    title = "VOC 深度洞察报告"
    for line in md.split("\n")[:5]:
        if line.startswith("# ") and "报告" in line:
            title = line[2:].strip()
            break

    # Build sidebar TOC
    toc_html = '<h4>目录</h4>'
    for item in toc:
        cls = f'l{item["level"]}'
        toc_html += f'<a href="#{item["anchor"]}" class="{cls}">{item["text"]}</a>'

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<nav class="sidebar">
  <h4 style="font-size:15px;color:#0f172a;font-weight:700;margin-bottom:16px">{title[:20]}</h4>
  {toc_html}
</nav>
<main class="main">
{kpis}
{body}
<div class="footer">Generated by review-analyzer-v3  |  {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
</main>
</div>
<script>mermaid.initialize({{startOnLoad:true,theme:'default',securityLevel:'loose'}})</script>
</body>
</html>"""

    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html, encoding="utf-8")
    print(f"HTML: {html_path.stat().st_size}B  ({len(html)} chars)")
    print(f"Path: {html_path.resolve()}")


if __name__ == "__main__":
    main()

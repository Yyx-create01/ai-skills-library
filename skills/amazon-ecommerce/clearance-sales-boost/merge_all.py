#!/usr/bin/env python3
"""Clean 3-store report — JP stop-loss + 2 US Q3 velocity, all in one HTML"""
import os, sys, io, subprocess, re, json
from datetime import datetime
from pathlib import Path
if __name__ != '__main__':
    raise ImportError('merge_all.py 是报告命令，请通过 main.py 运行')
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from runtime import PROJECT_ROOT, open_report, report_dir, target_label

# Step 1: Run JP and US sub-reports
print('Generating sub-reports...')
def run_subreport(script_name):
    result = subprocess.run(
        [sys.executable, script_name], cwd=PROJECT_ROOT, env=os.environ.copy(),
        capture_output=True, text=True, encoding='utf-8', errors='replace',
    )
    if result.stdout.strip(): print(result.stdout.strip())
    if result.returncode != 0:
        if result.stderr.strip(): print(result.stderr.strip(), file=sys.stderr)
        raise RuntimeError(f'{script_name} 生成失败，退出码 {result.returncode}')
    matches = re.findall(r'^Report:\s*(.+\.html)\s*$', result.stdout, re.MULTILINE)
    if not matches:
        raise RuntimeError(f'{script_name} 未返回报告路径')
    path = Path(matches[-1].strip())
    return path if path.is_absolute() else PROJECT_ROOT / path

jp_file = run_subreport('final_report.py')
us_file = run_subreport('us_report.py')

# Step 2: Extract just the useful parts from each
def get_body_inner(filepath):
    """Get everything inside <body>...</body>, minus header and footer"""
    with open(filepath, 'r', encoding='utf-8') as f:
        html = f.read()
    # Get <body> content
    body_match = re.search(r'<body>(.*?)</body>', html, re.DOTALL)
    if not body_match: return html
    body = body_match.group(1)
    # Remove header div
    body = re.sub(r'<div class="header">.*?</div>', '', body, flags=re.DOTALL)
    # Remove footer div
    body = re.sub(r'<div class="footer">.*?</div>', '', body, flags=re.DOTALL)
    # Remove tab-nav from US (merged report has its own)
    body = re.sub(r'<div class="tab-nav">.*?</div>', '', body, flags=re.DOTALL)
    # Remove script tags
    body = re.sub(r'<script>.*?</script>', '', body, flags=re.DOTALL)
    # Remove style tags
    body = re.sub(r'<style>.*?</style>', '', body, flags=re.DOTALL)
    # Remove <h3> store stats lines (we'll add our own)
    body = re.sub(r'<h3 style="margin:12px 0;">.*?</h3>', '', body)
    return body.strip()

jp_body = get_body_inner(jp_file)
us_body = get_body_inner(us_file)

# Split US body into two store tabs
# US HTML has tab-content divs for store 0 and store 1
us_tabs = re.findall(r'<div class="tab-content[^"]*"\s+id="tab-\d+">(.*?)</div>\s*(?=<div class="tab-content|$)', us_body, re.DOTALL)
if len(us_tabs) >= 2:
    us_1_content = us_tabs[0]  # haisstronica-US (first tab in US report)
    us_2_content = us_tabs[1]  # Screwish-US (second tab)
else:
    # Fallback: split manually
    parts = us_body.split('id="tab-')
    us_1_content = parts[1][parts[1].find('>')+1:] if len(parts) > 1 else us_body
    us_2_content = parts[2][parts[2].find('>')+1:] if len(parts) > 2 else ''

# Step 3: Build clean merged HTML
now = datetime.now()
date_str = now.strftime('%Y-%m-%d %H:%M')
clearance_target = target_label()

HTML = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>店铺清货+动销方案 - {date_str}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-size:13px;color:#1a1a2e;background:#f0f2f5;line-height:1.5}}
.container{{max-width:1550px;margin:0 auto;padding:20px}}
.header{{background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);color:white;padding:36px 40px;border-radius:12px;margin-bottom:24px}}
.header h1{{font-size:26px}}.header .sub{{font-size:14px;opacity:.8;margin-top:8px}}
.header .meta{{display:flex;gap:24px;margin-top:16px;font-size:12px;opacity:.6}}
.tab-nav{{display:flex;gap:0;margin-bottom:24px;background:white;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.tab-nav input{{display:none}}
.tab-nav label{{flex:1;padding:14px 0;text-align:center;cursor:pointer;font-weight:600;font-size:15px;color:#6c757d;border-bottom:3px solid transparent;transition:all .15s}}
.tab-nav label:hover{{background:#f8f9fa}}
.tab-nav input:checked+label{{color:#0f3460;border-bottom-color:#0f3460;background:#f0f7ff}}
.tab-panel{{display:none}}
.tab-panel.active{{display:block}}
.footer{{text-align:center;padding:20px;color:#6c757d;font-size:12px}}
/* Imported styles */
.kpi-grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-bottom:24px}}
.kpi-card{{background:white;border-radius:8px;padding:20px;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.kpi-val{{font-size:26px;font-weight:700;color:#0f3460}}.kpi-lab{{font-size:11px;color:#6c757d;margin-top:4px}}.kpi-sub{{font-size:10px;color:#adb5bd;margin-top:2px}}
.section{{background:white;border-radius:10px;margin-bottom:24px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}}
.section-h{{padding:16px 24px;border-bottom:1px solid #e9ecef;display:flex;align-items:center;gap:12px;font-size:17px;font-weight:700}}
.section-b{{padding:20px 24px}}
.grade-A{{border-left:4px solid #22c55e}}.grade-B{{border-left:4px solid #3b82f6}}
.grade-C{{border-left:4px solid #f59e0b}}.grade-D{{border-left:4px solid #ef4444}}
table{{width:100%;border-collapse:collapse;font-size:11px}}
thead th{{background:#f8f9fa;font-weight:600;padding:7px 5px;text-align:left;border-bottom:2px solid #dee2e6;white-space:nowrap;position:sticky;top:0;z-index:1}}
thead th.num{{text-align:right}}tbody td{{padding:5px;border-bottom:1px solid #f0f0f0}}tbody tr:hover{{background:#f0f7ff}}
td.num{{text-align:right;font-variant-numeric:tabular-nums}}td.na{{text-align:center;color:#ccc}}td.best{{font-weight:700}}
td.positive{{color:#22c55e}}td.negative{{color:#ef4444}}
.badge{{display:inline-block;padding:2px 7px;border-radius:10px;font-size:10px;font-weight:600;margin:1px}}
.badge-red{{background:#fee2e2;color:#dc2626}}.badge-yellow{{background:#fef3c7;color:#d97706}}
.badge-green{{background:#dcfce7;color:#16a34a}}.badge-blue{{background:#dbeafe;color:#2563eb}}
.decision{{padding:16px 20px;border-radius:8px;margin-bottom:20px;font-size:13px;line-height:1.8}}
.dc-A{{background:#f0fdf4;border:2px solid #22c55e}}.dc-B{{background:#eff6ff;border:2px solid #3b82f6}}
.dc-C{{background:#fffbeb;border:2px solid #f59e0b}}.dc-D{{background:#fef2f2;border:2px solid #ef4444}}
.note{{background:#fff8e1;border-left:3px solid #ffc107;padding:12px 16px;border-radius:4px;margin-bottom:20px;font-size:13px;color:#664d03;line-height:1.8}}
@media print{{body{{background:white}}.section{{break-inside:avoid;box-shadow:none;border:1px solid #dee2e6}}}}
</style>
<script>
function switchTab(i){{
    document.querySelectorAll('.tab-panel').forEach(function(el,idx){{el.classList.toggle('active',idx===i);}});
    document.querySelectorAll('.tab-nav input').forEach(function(el,idx){{el.checked=(idx===i);}});
}}
</script>
</head>
<body>
<div class="container">

<div class="header">
    <h1>店铺清货+动销方案</h1>
    <div class="sub">日本站：止损清货（Outlet→Deal→试降价→FBA清货→弃置） | 美国站：截止 {clearance_target} 促销动销</div>
    <div class="meta"><span>{date_str}</span><span>haisstronica-JP · haisstronica-US · Screwish-US</span></div>
</div>

<div class="tab-nav">
    <input type="radio" name="tabs" id="tb-0" checked onchange="switchTab(0)">
    <label for="tb-0">&#x1F1EF;&#x1F1F5; haisstronica 日本站</label>
    <input type="radio" name="tabs" id="tb-1" onchange="switchTab(1)">
    <label for="tb-1">&#x1F1FA;&#x1F1F8; haisstronica 美国站</label>
    <input type="radio" name="tabs" id="tb-2" onchange="switchTab(2)">
    <label for="tb-2">&#x1F1FA;&#x1F1F8; Screwish 美国站</label>
</div>

<div class="tab-panel active" id="panel-0">
    <div class="note">日本站策略：能站内促销不批量清算，能清算不弃置。A=Outlet/Deal B=正常卖 C=试降价30天 D=直接FBA清货 E=个位数挂低价清掉。</div>
    {jp_body}
</div>

<div class="tab-panel" id="panel-1">
    <div class="note">美国站 haisstronica：目标在 {clearance_target} 内尽量清完，不降价，用Coupon+间断20%off促销脉冲。</div>
    {us_1_content}
</div>

<div class="tab-panel" id="panel-2">
    <div class="note">美国站 Screwish：目标在 {clearance_target} 内尽量清完，Coupon+间断20%off促销脉冲。</div>
    {us_2_content}
</div>

<div class="footer"><p>沉没成本已经发生。唯一值得思考的问题是：<strong>下一步选哪个，亏最少。</strong></p></div>

</div>
</body>
</html>'''

fn = report_dir() / f'全店铺方案-{datetime.now().strftime("%Y%m%d-%H%M%S")}.html'
with open(fn, 'w', encoding='utf-8') as f: f.write(HTML)
print(f'Report: {fn}')
open_report(fn)

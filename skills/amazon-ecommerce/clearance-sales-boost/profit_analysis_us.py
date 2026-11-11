#!/usr/bin/env python3
"""US profit deep-dive: extract actual cost structure from May+June, project Q3"""
import openpyxl, csv as csv_m, os, sys, io, re, json
from datetime import datetime
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from marketplace import MARKETPLACES

def _sf(v):
    try: return float(v) if v and str(v).strip() else 0.0
    except: return 0.0

def analyze_store(store_name):
    cfg = MARKETPLACES[store_name]
    data_dir = os.path.join('data', cfg['data_folder'])
    RMB_USD = cfg['cny_to_currency']

    # Load product info
    prod_wb = openpyxl.load_workbook(os.path.join(data_dir, cfg['product_excel']), data_only=True)
    prod_ws = prod_wb[prod_wb.sheetnames[0]]
    products = {}
    for r in range(2, prod_ws.max_row+1):
        sku = str(prod_ws.cell(r,1).value or '').strip()
        if not sku: continue
        store_col = str(prod_ws.cell(r,3).value or '').strip()
        if 'store_filter' in cfg and cfg['store_filter'].lower() not in store_col.lower(): continue
        products[sku] = {
            'name': str(prod_ws.cell(r,2).value or ''),
            'price': float(prod_ws.cell(r,4).value or 0),
            'L': float(prod_ws.cell(r,6).value or 20),
            'W': float(prod_ws.cell(r,7).value or 10),
            'H': float(prod_ws.cell(r,8).value or 3),
            'weight_kg': float(prod_ws.cell(r,9).value or 0.2),
        }

    # Load inventory
    inventory = {}
    inv_path = os.path.join(data_dir, cfg['inv_csv'])
    if os.path.exists(inv_path):
        with open(inv_path, 'r', encoding='utf-8-sig') as f:
            for row in csv_m.DictReader(f):
                sku = row.get('sku','').strip()
                if not sku: continue
                inventory[sku] = {
                    'stock': int(_sf(row.get('available',0))),
                    'sold_30d': _sf(row.get('units-shipped-t30',0)),
                    'sold_60d': _sf(row.get('units-shipped-t60',0)),
                }

    # Load May Profit (fixed columns)
    may_data = {}
    may_path = os.path.join(data_dir, '订单利润-ASIN-2026-05-01~2026-05-31-931514852740530176.xlsx')
    if os.path.exists(may_path):
        pwb = openpyxl.load_workbook(may_path, data_only=True)
        pws = pwb[pwb.sheetnames[0]]
        for r in range(2, pws.max_row+1):
            sku = str(pws.cell(r, 5).value or '').strip()
            if not sku: continue
            store = str(pws.cell(r, 3).value or '')
            if 'store_filter' in cfg and cfg['store_filter'].lower() not in store.lower(): continue
            units = _sf(pws.cell(r, 11).value)
            may_data[sku] = {
                'units': int(units),
                'revenue': _sf(pws.cell(r, 14).value),
                'commission': _sf(pws.cell(r, 19).value),
                'fba': _sf(pws.cell(r, 20).value),
                'ad': _sf(pws.cell(r, 21).value),
                'storage_total': _sf(pws.cell(r, 22).value),
                'storage_monthly': _sf(pws.cell(r, 23).value),
                'promo': _sf(pws.cell(r, 24).value),
                'procurement': _sf(pws.cell(r, 27).value),
                'freight': _sf(pws.cell(r, 28).value),
                'profit': _sf(pws.cell(r, 9).value),
                'margin': _sf(pws.cell(r, 10).value),
                'promo_discount': _sf(pws.cell(r, 16).value),
                'refund': _sf(pws.cell(r, 17).value),
                'returns_qty': _sf(pws.cell(r, 18).value),
                'shipping_income': _sf(pws.cell(r, 15).value),
                'lt_storage': _sf(pws.cell(r, 26).value),
            }

    def fuzzy_match(sku, data_dict):
        if sku in data_dict: return data_dict[sku]
        base = sku.replace('-US','').replace('-JP','')
        if base in data_dict: return data_dict[base]
        norm = re.sub(r'[^A-Z0-9]','',sku.upper()).replace('US','').replace('JP','')
        for k,v in data_dict.items():
            if re.sub(r'[^A-Z0-9]','',k.upper()).replace('US','').replace('JP','') == norm: return v
        return None

    # Now build per-product analysis
    rows = []
    for sku, prod in products.items():
        inv = inventory.get(sku, {})
        stock = inv.get('stock', 0)
        if stock <= 0: continue

        md = fuzzy_match(sku, may_data)
        if not md or md['units'] <= 0: continue  # only analyze products with May data

        units = md['units']
        # Per-unit actual costs from May
        pu = lambda v: abs(v)/units if units > 0 else 0  # per unit (absolute)
        rev_per = md['revenue']/units if units > 0 else 0

        # From May: per-unit variable costs (stable per sale)
        var_costs = {
            '佣金': pu(md['commission']),
            'FBA配送': pu(md['fba']),
            '广告推广': pu(md['ad']) + pu(md['promo']),
            '采购成本': pu(md['procurement']),
            '头程': pu(md['freight']),
            '退款损耗': pu(md['refund']) + pu(md['promo_discount']),
        }
        var_cost_per = sum(var_costs.values())

        # Current velocity
        monthly_vel = max(inv.get('sold_30d',0), inv.get('sold_60d',0)/2)
        target_monthly = stock / 3

        # Storage: US formula (per-unit per-month)
        from marketplace import storage_rate_us, classify_size_us
        pi = products.get(sku, {})
        L = pi.get('L',20) or 20; W = pi.get('W',10) or 10; H = pi.get('H',3) or 3
        vol = L * W * H
        wt_kg = pi.get('weight_kg',0.2) or 0.2
        wt_lb = wt_kg * 2.20462
        l_in = L/2.54; w_in = W/2.54; h_in = H/2.54
        tier = classify_size_us(wt_lb, l_in, w_in, h_in)
        is_oversize = tier not in ('small_standard','large_standard')
        vol_cuft = vol / 28316.8
        rate_per_cuft = storage_rate_us(52, is_oversize)  # worst case LTSF
        storage_per_unit_month = vol_cuft * rate_per_cuft

        # Q3 projection: variable costs from May + formula storage
        q3_units = monthly_vel * 3
        q3_var_costs = var_cost_per * q3_units
        q3_storage = storage_per_unit_month * stock * 3  # all inventory × 3 months
        q3_revenue = rev_per * q3_units
        q3_total_cost = q3_var_costs + q3_storage
        q3_profit = q3_revenue - q3_total_cost

        profit_per = rev_per - var_cost_per
        # May actual storage for reference
        may_storage_actual = pu(md['storage_total']) + pu(md['lt_storage'])

        rows.append({
            'sku':sku, 'name':prod['name'][:35], 'stock':stock,
            'price':prod['price'],
            'may_units':units, 'may_revenue':md['revenue'], 'may_profit':md['profit'],
            'may_margin':md['margin'], 'may_storage':may_storage_actual,
            'rev_per':rev_per, 'cost_per':var_cost_per, 'profit_per':profit_per,
            'storage_formula':storage_per_unit_month,
            'actual_costs':var_costs,
            'monthly_vel':monthly_vel, 'target':target_monthly,
            'q3_units':q3_units, 'q3_revenue':q3_revenue, 'q3_cost':q3_total_cost,
            'q3_profit':q3_profit,
        })

    if not rows: return f'<p>No May data for {store_name}</p>', {}

    rows.sort(key=lambda r: r['stock']*r['price'], reverse=True)
    total_stock = sum(r['stock'] for r in rows)
    total_may_profit = sum(r['may_profit'] for r in rows)
    total_q3_est = sum(r['q3_profit'] for r in rows)

    # HTML table
    html = f'''
    <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-val">{len(rows)}</div><div class="kpi-lab">有5月数据的产品</div></div>
        <div class="kpi-card"><div class="kpi-val">{total_stock}</div><div class="kpi-lab">当前库存</div></div>
        <div class="kpi-card"><div class="kpi-val" style="color:{'#22c55e' if total_may_profit>0 else '#ef4444'}">${total_may_profit:,.0f}</div><div class="kpi-lab">5月实际利润</div></div>
        <div class="kpi-card"><div class="kpi-val" style="color:{'#22c55e' if total_q3_est>0 else '#ef4444'}">${total_q3_est:,.0f}</div><div class="kpi-lab">Q3预测利润</div></div>
    </div>
    <div class="note">
        <strong>分析逻辑：</strong>佣金/FBA/广告/采购/头程 → 从5月利润表取每件实际值。仓储 → 用美国站费率公式算。<br>
        Q3预测 = 每件收入×Q3预估销量 − 每件变动成本×Q3销量 − 仓储(公式)×3个月。不是拍脑袋估的。
    </div>
    <table>
        <thead><tr>
            <th>SKU</th><th>品名</th><th class="num">库存</th><th class="num">售价</th>
            <th class="num">5月销量</th><th class="num">5月利润</th>
            <th class="num">每件收入</th><th class="num">每件变动成本</th><th class="num">仓储/件/月</th>
            <th class="num">当前月销</th><th class="num">Q3预测销量</th><th class="num">Q3预测利润</th>
        </tr></thead>
        <tbody>'''
    for r in rows:
        cls = '#22c55e' if r['may_profit'] > 0 else '#ef4444'
        q3_cls = '#22c55e' if r['q3_profit'] > 0 else '#ef4444'
        html += f'''<tr>
            <td>{r['sku']}</td><td style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{r['name']}</td>
            <td class="num">{r['stock']}</td><td class="num">${r['price']:.2f}</td>
            <td class="num">{r['may_units']}</td><td class="num" style="color:{cls}">${r['may_profit']:,.0f}</td>
            <td class="num">${r['rev_per']:.2f}</td><td class="num">${r['cost_per']:.2f}</td><td class="num">${r['storage_formula']:.4f}</td>
            <td class="num">{r['monthly_vel']:.0f}</td><td class="num">{r['q3_units']:.0f}</td><td class="num" style="color:{q3_cls}">${r['q3_profit']:,.0f}</td>
        </tr>'''
    html += '</tbody></table>'

    # Cost breakdown summary
    total_var = sum(r['cost_per'] * r['q3_units'] for r in rows)
    total_stg = sum(r['storage_formula'] * r['stock'] * 3 for r in rows)
    cost_html = f'''<br><div class="section"><div class="section-h"><h2>Q3 成本构成预估</h2></div><div class="section-b">
        <table style="max-width:500px;">
            <tr><td>变动成本（佣金+FBA+广告+采购+头程+退款）× Q3预估销量</td><td class="num">${total_var:,.0f}</td></tr>
            <tr><td>仓储费（体积×费率×3个月×全部库存）</td><td class="num">${total_stg:,.0f}</td></tr>
            <tr style="font-weight:700;"><td>合计</td><td class="num">${total_var+total_stg:,.0f}</td></tr>
        </table>
        <p style="margin-top:8px;font-size:11px;color:#6c757d;">* 变动成本每件金额来自5月利润表。仓储按美国站公式：体积(ft³)×$0.78~$2.66/ft³/月。</p>
    </div></div>'''
    html += cost_html

    return html, {'products': len(rows), 'may_profit': total_may_profit, 'q3_profit': total_q3_est}

# Generate
CSS = '''
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-size:13px;color:#1a1a2e;background:#f0f2f5;line-height:1.5}
.container{max-width:1500px;margin:0 auto;padding:20px}
.header{background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);color:white;padding:36px 40px;border-radius:12px;margin-bottom:24px}
.header h1{font-size:26px}
.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:24px}
.kpi-card{background:white;border-radius:8px;padding:20px;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi-val{font-size:26px;font-weight:700;color:#0f3460}.kpi-lab{font-size:11px;color:#6c757d;margin-top:4px}
.note{background:#fff8e1;border-left:3px solid #ffc107;padding:12px 16px;border-radius:4px;margin-bottom:20px;font-size:13px;color:#664d03;line-height:1.8}
.section{background:white;border-radius:10px;margin:24px 0;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}
.section-h{padding:16px 24px;border-bottom:1px solid #e9ecef;font-size:17px;font-weight:700}
.section-b{padding:20px 24px}
table{width:100%;border-collapse:collapse;font-size:11px}
thead th{background:#f8f9fa;font-weight:600;padding:7px 5px;text-align:left;border-bottom:2px solid #dee2e6;white-space:nowrap}
thead th.num{text-align:right}tbody td{padding:5px;border-bottom:1px solid #f0f0f0}tbody tr:hover{background:#f0f7ff}
td.num{text-align:right;font-variant-numeric:tabular-nums}
'''

store_names = {'haisstronica-US':'haisstronica 美国站', 'Screwish-US':'Screwish 美国站'}
tabs = ''; contents = ''
for i, store in enumerate(['haisstronica-US', 'Screwish-US']):
    print(f'Analyzing {store}...')
    html, stats = analyze_store(store)
    active = 'active' if i==0 else ''; checked = 'checked' if i==0 else ''
    contents += f'<div class="tab-panel {active}" id="panel-{i}">{html}</div>'
    tabs += f'<input type="radio" name="tabs" id="tb-{i}" {checked} onchange="switchTab({i})"><label for="tb-{i}">{store_names[store]}</label>'

now = datetime.now()
date_str = now.strftime('%Y-%m-%d %H:%M')
HTML = f'''<!DOCTYPE html><html lang="zh-CN">
<head><meta charset="UTF-8"><title>美国站 利润分析 - {date_str}</title><style>{CSS}</style>
<script>function switchTab(i){{document.querySelectorAll(".tab-panel").forEach((e,idx)=>e.classList.toggle("active",idx===i));}}</script>
</head><body><div class="container">
<div class="header"><h1>美国站 订单利润深度分析</h1><div class="sub" style="font-size:14px;opacity:.8;margin-top:8px;">基于5月利润表提取真实成本结构，预测Q3</div></div>
<div class="tab-nav" style="display:flex;gap:0;margin-bottom:24px;background:white;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)">{tabs}</div>
{contents}
</div></body></html>'''

os.makedirs('reports', exist_ok=True)
fn = f'reports/利润分析-{datetime.now().strftime("%Y%m%d-%H%M")}.html'
with open(fn,'w',encoding='utf-8') as f: f.write(HTML)
print(f'Done: {fn}')
import subprocess; subprocess.run(['start','',os.path.abspath(fn)], shell=True)

#!/usr/bin/env python3
"""清货执行方案 — 整合5月实际利润数据"""
import json, openpyxl, os, sys, io, csv as csv_m, re
from datetime import datetime
if __name__ != '__main__':
    raise ImportError('final_report.py 是报告命令，请通过 main.py 或直接执行该脚本运行')
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from runtime import data_folder, find_data_file, open_report, report_dir
from product_config import (
    channel_outlet_recovery, channel_deal_recovery,
    channel_fba_liquidation_recovery, channel_removal_cost,
    channel_normal_sales_recovery, calc_storage_cost, calc_jp_removal_fee,
    SELL_THROUGH_CAPS,
)

CNY_JPY, FREIGHT_RMB = 20.5, 20

# ============ 1. Load Data ============
JP_DATA_DIR = data_folder('日本')
replenish_path = find_data_file(JP_DATA_DIR, '日本补货建议-Asin-20260630.xlsx', ('*补货建议*.xlsx',))
product_path = find_data_file(JP_DATA_DIR, '日本产品信息.xlsx', ('*产品信息*.xlsx',))
inventory_path = find_data_file(JP_DATA_DIR, '日本库龄.csv', ('*库龄*.csv',))
may_profit_path = find_data_file(JP_DATA_DIR, '日本5月利润统计-MSKU-930861286685556736.xlsx', ('*利润*MSKU*.xlsx',))
june_profit_path = find_data_file(JP_DATA_DIR, '订单利润-ASIN-2026-06-01~2026-06-30-930884301065564160.xlsx', ('订单利润-ASIN-*.xlsx',))

wb = openpyxl.load_workbook(replenish_path, data_only=True)
ws = wb[wb.sheetnames[0]]
col_i = {}
for r in range(2, ws.max_row + 1):
    sku = str(ws.cell(r,10).value or '').strip()
    val = str(ws.cell(r,9).value or '').strip()
    if sku: col_i[sku] = val

try:
    outlet_path = find_data_file(JP_DATA_DIR, 'outlet_prices.json', ('*outlet*.json',), required=False)
    if outlet_path:
        with open(outlet_path, encoding='utf-8') as f: outlet_prices = json.load(f)
    else:
        outlet_prices = {}
except: outlet_prices = {}

prod_wb = openpyxl.load_workbook(product_path, data_only=True)
prod_ws = prod_wb[prod_wb.sheetnames[0]]
products = {}
for r in range(2, prod_ws.max_row + 1):
    sku = str(prod_ws.cell(r,1).value or '').strip()
    if not sku: continue
    products[sku] = {
        'name': str(prod_ws.cell(r,2).value or ''), 'price': float(prod_ws.cell(r,4).value or 0),
        'procurement': float(prod_ws.cell(r,5).value or 0), 'L': float(prod_ws.cell(r,6).value or 20),
        'W': float(prod_ws.cell(r,7).value or 10), 'H': float(prod_ws.cell(r,8).value or 3),
        'weight_kg': float(prod_ws.cell(r,9).value or 0.2), 'fba_fee': float(prod_ws.cell(r,10).value or 0),
    }

inventory = {}
with open(inventory_path, 'r', encoding='utf-8-sig') as f:
    for row in csv_m.DictReader(f):
        sku = row.get('sku','').strip()
        if not sku: continue
        inventory[sku] = {
            'stock': int(float(row.get('available',0) or 0)),
            'daily': float(row.get('配送商品数量（过去 30 天）',0) or 0) / 30.0,
            'asin': row.get('asin','').strip(), 'price_jpy': float(row.get('您的价格',0) or 0),
            'age_0_90': int(float(row.get('库龄 0-90 天',0) or 0)),
            'age_91_180': int(float(row.get('库龄 91-180 天',0) or 0)),
            'age_181_270': int(float(row.get('库龄 181-270 天',0) or 0)),
            'age_271_365': int(float(row.get('库龄 271-365 天',0) or 0)),
            'age_365_plus': int(float(row.get('库龄 365 天以上',0) or 0)),
        }

# ============ 1b. Load May Actual Profit Data ============
may = {}
try:
    may_wb = openpyxl.load_workbook(may_profit_path, data_only=True)
    may_ws = may_wb[may_wb.sheetnames[0]]
    may_headers = [str(may_ws.cell(2,c).value or '') for c in range(1, may_ws.max_column+1)]
    may_col = {h: i+1 for i, h in enumerate(may_headers)}
    def may_val(r, key):
        v = may_ws.cell(r, may_col[key]).value
        if v is None: return 0
        try: return float(str(v).replace('%','').replace(',',''))
        except: return 0
    for r in range(3, may_ws.max_row+1):
        msku = str(may_ws.cell(r, may_col['MSKU']).value or '').strip()
        if not msku or msku == 'None': continue
        may[msku] = {
            'units': int(may_val(r, '销量')), 'revenue': may_val(r, '销售额'),
            'storage': may_val(r, 'FBA仓储费'), 'ad': may_val(r, '广告费') + may_val(r, '推广费'),
            'commission': may_val(r, '平台费'), 'procurement': may_val(r, '采购成本'),
            'freight': may_val(r, '头程成本'), 'profit': may_val(r, '毛利润'),
            'margin': may_val(r, '毛利率'),
        }
    may_loaded = True
except Exception as e:
    may_loaded = False; may = {}
    print(f'Note: May data not loaded ({e})')

# ============ 1c. Load June Actual Profit Data ============
june = {}
try:
    june_wb = openpyxl.load_workbook(june_profit_path, data_only=True)
    june_ws = june_wb[june_wb.sheetnames[0]]
    for r in range(3, june_ws.max_row+1):
        asin = str(june_ws.cell(r,1).value or '').strip()
        jsku = str(june_ws.cell(r,6).value or '').strip()
        if not jsku and not asin: continue
        def jf(c):
            v = june_ws.cell(r,c).value
            if v is None: return 0
            try: return float(str(v).replace('%','').replace('$','').replace(',',''))
            except: return 0
        june[jsku] = {
            'units': int(jf(17)), 'revenue': jf(23), 'profit': jf(13),
            'storage': jf(41), 'commission': jf(36), 'fba': jf(39),
            'ad': jf(43)+jf(44), 'procurement': jf(49), 'freight': jf(51),
        }
    june_loaded = True
except Exception as e:
    june_loaded = False; june = {}
    print(f'Note: June data not loaded ({e})')

JPY_USD = 145  # approximate USD→JPY rate for June data

def get_tag(sku):
    if sku in col_i: return col_i[sku]
    clean = sku.upper().replace('-JP1','').replace('-JP','')
    if clean in col_i: return col_i[clean]
    base, base_no = re.sub(r'[^A-Z0-9]', '', sku.upper()), re.sub(r'[^A-Z0-9]', '', sku.upper()).replace('JP','')
    for k, v in col_i.items():
        if re.sub(r'[^A-Z0-9]', '', k.upper()) in (base, base_no): return v
    return '无'

def get_outlet_price(sku):
    if sku in outlet_prices: return outlet_prices[sku]
    clean = sku.upper().replace('-JP1','').replace('-JP','')
    if clean in outlet_prices: return outlet_prices[clean]
    for k, v in outlet_prices.items():
        if k.upper().replace('-JP1','').replace('-JP','') == clean: return v
    return 0

def fuzzy_match(sku, data_dict):
    """Match SKU to data dict by fuzzy MSKU name"""
    if sku in data_dict: return data_dict[sku]
    base = sku.replace('-JP1','').replace('-JP','')
    if base in data_dict: return data_dict[base]
    norm = re.sub(r'[^A-Z0-9]', '', sku.upper()).replace('JP','')
    for k, v in data_dict.items():
        if re.sub(r'[^A-Z0-9]', '', k.upper()).replace('JP','') == norm:
            return v
    return None

def match_may(sku): return fuzzy_match(sku, may)
def match_june(sku): return fuzzy_match(sku, june)

# ============ 2. Grade Each Product ============
rows, grades = [], {'A': [], 'B': [], 'C': [], 'D': [], 'E': []}
totals = {'stock': 0, 'procurement': 0, 'freight': 0, 'landed_cost': 0, 'may_sales': 0, 'may_storage': 0, 'may_profit': 0}

for sku, prod in products.items():
    inv = inventory.get(sku, {})
    stock = inv.get('stock', 0)
    if stock <= 0: continue

    pj = inv.get('price_jpy', 0) or prod['price']
    procurement, fj = prod['procurement'], prod['fba_fee']
    vel = inv.get('daily', 0)
    asin = inv.get('asin', '?')
    name, wt_kg = prod['name'], prod['weight_kg']
    wt_g, vol = wt_kg * 1000, prod['L'] * prod['W'] * prod['H']
    freight = wt_kg * FREIGHT_RMB * CNY_JPY
    landed = procurement + freight

    totals['stock'] += stock
    totals['procurement'] += procurement * stock
    totals['freight'] += freight * stock
    totals['landed_cost'] += landed * stock

    dims = sorted([prod['L'], prod['W'], prod['H']], reverse=True)
    if wt_g <= 250 and dims[0] <= 25 and dims[1] <= 18 and dims[2] <= 2 and sum(dims) <= 45: tier = 'small'
    elif wt_g <= 9000 and dims[0] <= 45 and dims[1] <= 35 and dims[2] <= 20 and sum(dims) <= 100: tier = 'standard'
    else: tier = 'oversize'
    is_oversize = tier in ('oversize', 'large_oversize')

    tag = get_tag(sku)
    can_outlet, can_deal = (tag == '奥特莱斯'), (tag == 'BD')

    # LTSF surcharge
    if is_oversize: sr = {0:0, 91:0.316, 181:1.023, 271:1.023, 365:3.842}
    else: sr = {0:0, 91:1.462, 181:3.997, 271:3.997, 365:16.762}
    ages = [inv.get('age_0_90',0), inv.get('age_91_180',0), inv.get('age_181_270',0), inv.get('age_271_365',0), inv.get('age_365_plus',0)]
    age_mps = [0, 91, 181, 271, 365]
    total_aged = sum(ages)
    w_surcharge = sum(q*sr[mp] for q,mp in zip(ages,age_mps))/total_aged if total_aged>0 else sr[365]
    base_s = 5.676 if not is_oversize else 3.278
    monthly_storage_est = (vol/1000)*(base_s+w_surcharge)*stock
    weighted_age = sum(q*mp for q,mp in zip(ages,age_mps))/total_aged if total_aged>0 else 365

    # May + June actual data
    may_data = match_may(sku)
    june_data = match_june(sku)
    may_units = may_data['units'] if may_data else 0
    may_storage = abs(may_data['storage']) if may_data else 0
    may_profit = may_data['profit'] if may_data else 0
    june_units = june_data['units'] if june_data else 0
    june_storage = abs(june_data['storage']) if june_data else 0
    june_profit = june_data['profit'] if june_data else 0
    # June data is in USD, convert to JPY for totals
    june_storage_jpy = june_storage * JPY_USD
    june_profit_jpy = june_profit * JPY_USD
    totals['may_sales'] += may_units + june_units
    totals['may_storage'] += may_storage + june_storage_jpy
    totals['may_profit'] += may_profit + june_profit_jpy

    # GRADE — integrated logic
    has_recent_sales = (may_units > 0 or june_units > 0)

    # Discount viability helpers
    def cash_at(d): return pj*(1-d)*0.85 - fj
    def need_pct(d):
        cp = cash_at(d)
        liq_net = channel_fba_liquidation_recovery(pj, stock, is_oversize=is_oversize)['net_recovery_jpy']
        if cp <= 0: return 999
        need = (liq_net + monthly_storage_est*2) / cp
        return need/stock*100 if stock>0 else 999
    d35 = need_pct(0.35); d50 = need_pct(0.50)

    if can_outlet or can_deal:
        grade = 'A'
    elif has_recent_sales:
        grade = 'B'
    elif stock <= 5:
        grade = 'E'    # 个位数库存，挂低价清掉不折腾清货流程
    elif cash_at(0.35) > 0 and d35 < 25 and stock <= 80:
        grade = 'C'    # 值得试35%off
    elif cash_at(0.50) > 0 and d50 < 20 and stock <= 200:
        grade = 'C'    # 深度降价需售<20%，库存大也可试
    elif cash_at(0.50) > 0 and d50 < 40 and stock <= 30:
        grade = 'C'    # 深度降价可赌
    elif monthly_storage_est > abs(channel_fba_liquidation_recovery(pj, stock, is_oversize=is_oversize)['net_recovery_jpy']):
        grade = 'D'    # 仓储费超清货回收
    else:
        grade = 'D'    # 直接清货

    # Channels
    channels = {}
    if can_outlet:
        op = get_outlet_price(sku)
        channels['Outlet'] = channel_outlet_recovery(pj, fj, stock, outlet_price_jpy=op if op>0 else None)
    if can_deal:
        channels['Deal秒杀'] = channel_deal_recovery(pj, fj, stock)
    # 正常卖 (use May sales for velocity if available)
    actual_vel = max(vel, may_units / 30.0) if may_units > 0 else vel
    nat = channel_normal_sales_recovery(pj, fj, stock, actual_vel, days=180)
    storage_6m = calc_storage_cost(vol, base_s+w_surcharge, 6, stock, nat['units_unsold'])
    disposal_6m = calc_jp_removal_fee(wt_g, tier, nat['units_unsold'])
    channels['正常卖6月'] = {**nat, 'net_recovery_jpy': nat['net_recovery_jpy']-storage_6m-disposal_6m}
    channels['FBA清货'] = channel_fba_liquidation_recovery(pj, stock, is_oversize=is_oversize)
    channels['移除销毁'] = channel_removal_cost(stock, wt_g, tier)

    if grade == 'A':
        best_candidates = [k for k in ['Outlet','Deal秒杀'] if k in channels]
        best = max(best_candidates, key=lambda k: channels[k]['net_recovery_jpy']) if best_candidates else '正常卖6月'
    elif grade == 'B': best = '正常卖6月'
    elif grade == 'C': best = '正常卖6月'  # 试降价优先，FBA清货备用
    elif grade == 'E': best = '正常卖6月'  # 个位数库存 → 卖掉
    else: best = '移除销毁' if grade == 'D' else 'FBA清货'

    best_net = channels[best]['net_recovery_jpy']
    grades[grade].append(sku)

    ltsf_badge = '<span class="badge badge-red">长期仓储</span>' if inv.get('age_365_plus',0)>0 else ('<span class="badge badge-yellow">超270天</span>' if weighted_age>270 else '')
    # Combined May+June badge
    badges = []
    if may_profit > 0: badges.append(f'<span class="badge badge-green">5月+{int(may_profit):,}</span>')
    elif may_profit < 0: badges.append(f'<span class="badge badge-red">5月{int(may_profit):,}</span>')
    jp_june = int(june_profit * JPY_USD)
    if jp_june > 0: badges.append(f'<span class="badge badge-green">6月+{jp_june:,}</span>')
    elif jp_june < 0: badges.append(f'<span class="badge badge-red">6月{jp_june:,}</span>')
    if may_units == 0 and june_units == 0: badges.append('<span class="badge badge-yellow">连月零销</span>')

    rows.append({
        'sku':sku,'asin':asin,'name':name[:60],'stock':stock,
        'procurement':procurement,'freight':freight,'landed':landed,
        'price':pj,'vel':actual_vel,'monthly_storage':monthly_storage_est,
        'weighted_age':weighted_age,
        'may_units':may_units,'may_storage':may_storage,'may_profit':may_profit,
        'june_units':june_units,'june_storage':june_storage,'june_profit':june_profit,
        'tag':tag,'grade':grade,'channels':channels,'best':best,'best_net':best_net,
        'ltsf_badge':ltsf_badge,'badges':''.join(badges),'is_oversize':is_oversize,
    })

for g in grades: grades[g] = sorted(grades[g], key=lambda s: next(r['landed']*r['stock'] for r in rows if r['sku']==s), reverse=True)

# ============ 3. Build HTML ============
now = datetime.now()
date_str = now.strftime('%Y-%m-%d %H:%M')

def ch_td(ch, key, best_key):
    if key not in ch: return '<td class="na">-</td>'
    v = ch[key]['net_recovery_jpy']; cls = 'positive' if v>0 else 'negative'
    return f'<td class="num{" best" if key==best_key else ""} {cls}">JPY {int(v):,}</td>'

def build_rows(sku_list, show_cols):
    h = ''
    for sku in sku_list:
        r = next(r for r in rows if r['sku']==sku)
        ch = r['channels']
        cells = ''.join(ch_td(ch, col, r['best']) for col in show_cols)
        h += f'''<tr>
            <td>{r['sku']}</td><td style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{r['name']}</td>
            <td class="num">{r['stock']}</td><td class="num">JPY {int(r['landed']):,}</td><td class="num">JPY {int(r['price']):,}</td>
            <td class="num">{r['may_units']}</td><td class="num">{r['june_units']}</td>
            <td class="num" style="color:{'#ef4444' if r['may_storage']>5000 else '#1a1a2e'}">JPY {int(r['may_storage']):,}</td>
            <td class="num" style="color:{'#ef4444' if r['june_storage']*JPY_USD>5000 else '#1a1a2e'}">JPY {int(r['june_storage']*JPY_USD):,}</td>
            <td class="num">{r['vel']:.1f}</td>
            {cells}<td>{r['ltsf_badge']}{r['badges']}</td></tr>'''
    return h

TH = '<th>SKU</th><th>品名</th><th class="num">库存</th><th class="num">落地成本</th><th class="num">售价</th><th class="num">5月销</th><th class="num">6月销</th><th class="num">5月仓储</th><th class="num">6月仓储</th><th class="num">日销</th>'

def grade_data(grade):
    rl = [r for r in rows if r['grade']==grade]
    return rl, int(sum(r['landed']*r['stock'] for r in rl)), int(sum(r['best_net'] for r in rl))

A_list, A_sunk, A_rec = grade_data('A'); B_list, B_sunk, B_rec = grade_data('B')
C_list, C_sunk, C_rec = grade_data('C'); D_list, D_sunk, D_rec = grade_data('D')
E_list, E_sunk, E_rec = grade_data('E')
total_rec = A_rec+B_rec+C_rec+D_rec+E_rec

# Add discount viability columns to C and D row data
for r in rows:
    if r['grade'] not in ('C','D'): continue
    pj=r['price']; stock=r['stock']
    fj=0
    for ps, pd in products.items():
        if ps == r['sku']: fj=pd['fba_fee']; break
    def cd_cash(d): return pj*(1-d)*0.85 - fj
    def cd_need(d):
        cp=cd_cash(d)
        if cp<=0: return float('inf'),0
        need=(r['channels']['FBA清货']['net_recovery_jpy']+r['monthly_storage']*2)/cp
        return need, cp
    r['cd_d35_u'], r['cd_d35_c'] = cd_need(0.35)
    r['cd_d50_u'], r['cd_d50_c'] = cd_need(0.50)
    r['cd_d35_p'] = r['cd_d35_u']/stock*100 if stock>0 else 999
    r['cd_d50_p'] = r['cd_d50_u']/stock*100 if stock>0 else 999

# P&L
pl = {'gross':0,'commission':0,'fba':0,'channel_fees':0,'removal':0,'future_storage':0}
for r in rows:
    ch = r['channels'][r['best']]
    pl['gross']+=ch.get('gross_revenue_jpy',ch.get('gross_recovery_jpy',0))
    pl['commission']+=ch.get('referral_fee_jpy',ch.get('commission_jpy',0))
    pl['fba']+=ch.get('fba_fees_jpy',0)
    pl['channel_fees']+=ch.get('deal_fee_jpy',0)+ch.get('coupon_fee_jpy',0)+ch.get('processing_fee_jpy',0)
    pl['removal']+=ch.get('removal_fee_jpy',0)
    sold=ch.get('units_sold',r['stock']); unsold=r['stock']-sold
    pu=r['monthly_storage']/r['stock'] if r['stock']>0 else 0
    pl['future_storage']+=r['monthly_storage']*0.5+pu*unsold*1

pl_cost=int(totals['procurement'])+int(totals['freight'])+int(pl['future_storage'])+int(pl['commission'])+int(pl['fba'])+int(pl['channel_fees'])+int(pl['removal'])
pl_net=int(pl['gross'])-pl_cost

CSS = '''*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-size:13px;color:#1a1a2e;background:#f0f2f5;line-height:1.5}
.container{max-width:1550px;margin:0 auto;padding:20px}
.header{background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);color:white;padding:36px 40px;border-radius:12px;margin-bottom:24px}
.header h1{font-size:26px}.header .sub{font-size:14px;opacity:.8;margin-top:8px}
.header .meta{display:flex;gap:24px;margin-top:16px;font-size:12px;opacity:.6}
.kpi-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-bottom:24px}
.kpi-card{background:white;border-radius:8px;padding:20px;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi-val{font-size:26px;font-weight:700;color:#0f3460}.kpi-lab{font-size:11px;color:#6c757d;margin-top:4px}.kpi-sub{font-size:10px;color:#adb5bd;margin-top:2px}
.section{background:white;border-radius:10px;margin-bottom:24px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}
.section-h{padding:16px 24px;border-bottom:1px solid #e9ecef;display:flex;align-items:center;gap:12px}.section-h h2{font-size:17px}
.section-b{padding:20px 24px}.note{background:#fff8e1;border-left:3px solid #ffc107;padding:12px 16px;border-radius:4px;margin-bottom:20px;font-size:13px;color:#664d03;line-height:1.8}
.grade-A{border-left:4px solid #22c55e}.grade-B{border-left:4px solid #3b82f6}.grade-C{border-left:4px solid #f59e0b}.grade-D{border-left:4px solid #ef4444}
table{width:100%;border-collapse:collapse;font-size:11px}
thead th{background:#f8f9fa;font-weight:600;padding:7px 5px;text-align:left;border-bottom:2px solid #dee2e6;white-space:nowrap;position:sticky;top:0;z-index:1}
thead th.num{text-align:right}tbody td{padding:5px;border-bottom:1px solid #f0f0f0}tbody tr:hover{background:#f0f7ff}
td.num{text-align:right;font-variant-numeric:tabular-nums}td.na{text-align:center;color:#ccc}td.best{font-weight:700}
td.positive{color:#22c55e}td.negative{color:#ef4444}
.badge{display:inline-block;padding:2px 7px;border-radius:10px;font-size:10px;font-weight:600;margin:1px}
.badge-red{background:#fee2e2;color:#dc2626}.badge-yellow{background:#fef3c7;color:#d97706}
.badge-green{background:#dcfce7;color:#16a34a}.badge-blue{background:#dbeafe;color:#2563eb}
.badge-purple{background:#ede9fe;color:#7c3aed}
.decision{padding:16px 20px;border-radius:8px;margin-bottom:20px;font-size:13px;line-height:1.8}
.dc-A{background:#f0fdf4;border:2px solid #22c55e}.dc-B{background:#eff6ff;border:2px solid #3b82f6}
.dc-C{background:#fffbeb;border:2px solid #f59e0b}.dc-D{background:#fef2f2;border:2px solid #ef4444}
.footer{text-align:center;padding:20px;color:#6c757d;font-size:12px}
@media print{body{background:white}.section{break-inside:avoid;box-shadow:none;border:1px solid #dee2e6}}'''

def gs(grade, label, icon, dc_class, cls, plan_name, badge_html, action_html, why_html, show_cols):
    rl, sunk, rec = grade_data(grade)
    if not rl: return ''
    total_storage_2m = int(sum(r['may_storage'] + abs(r['june_storage'])*JPY_USD for r in rl))
    total_profit_2m = int(sum(r['may_profit'] + r['june_profit']*JPY_USD for r in rl))
    return f'''
<div class="section grade-{cls}">
    <div class="section-h">{icon}<h2>{label}：{plan_name}（{len(rl)} 个）</h2>{badge_html}</div>
    <div class="section-b">
        <div class="decision dc-{cls}">
            {action_html}
            <strong>已投入：</strong>JPY {sunk:,} | <strong>预计回收：</strong>JPY {rec:,} | <strong>预估亏损：</strong>JPY {sunk-rec:,}<br>
            <strong>5-6月实付仓储：</strong>JPY {total_storage_2m:,} | <strong>5-6月实际利润：</strong><span style="color:{'#22c55e' if total_profit_2m>0 else '#ef4444'}">JPY {total_profit_2m:,}</span><br>
            {why_html}
        </div>
        <div style="overflow-x:auto;"><table><thead><tr>{TH}{"".join(f'<th class="num">{c}</th>' for c in show_cols)}<th>状态</th></tr></thead>
        <tbody>{build_rows(grades[grade], show_cols)}</tbody></table></div>
    </div></div>'''

may_note = ''
if may_loaded:
    may_note = f'<br><strong>5-6月实际：</strong>总销量 {int(totals["may_sales"])} 件 | 实付仓储 JPY {int(totals["may_storage"]):,} | 实亏 <span style="color:#ef4444">JPY {int(totals["may_profit"]):,}</span>'

HTML = f'''<!DOCTYPE html><html lang="zh-CN">
<head><meta charset="UTF-8"><title>haisstronica JP 清货执行方案 - {date_str}</title><style>{CSS}</style></head>
<body><div class="container">

<div class="header">
    <h1>haisstronica JP 清货执行方案</h1>
    <div class="sub">能站内卖掉绝不批量清算，能清算绝不弃置 | 数据：产品信息 + 库龄 + 补货建议 + 5月实际利润</div>
    <div class="meta"><span>生成：{date_str}</span><span>{len(rows)}产品 | {totals["stock"]}件库存</span>{may_note}</div>
</div>

<div class="kpi-grid">
    <div class="kpi-card"><div class="kpi-val">{len(rows)}</div><div class="kpi-lab">产品数</div></div>
    <div class="kpi-card"><div class="kpi-val">JPY {int(totals["landed_cost"]):,}</div><div class="kpi-lab">已投入总成本</div><div class="kpi-sub">采购{int(totals["procurement"]):,}+头程{int(totals["freight"]):,}</div></div>
    <div class="kpi-card"><div class="kpi-val">JPY {int(total_rec):,}</div><div class="kpi-lab">预计总回收</div><div class="kpi-sub">净亏 JPY {int(totals["landed_cost"]-total_rec):,}</div></div>
    <div class="kpi-card"><div class="kpi-val">{len(A_list)}/{len(B_list)}/{len(C_list)}/{len(D_list)}/{len(E_list)}</div><div class="kpi-lab">A/B/C/D/E 级</div></div>
    <div class="kpi-card"><div class="kpi-val" style="color:#ef4444;">JPY {int(totals["may_storage"]):,}</div><div class="kpi-lab">5-6月实付仓储费</div><div class="kpi-sub">5-6月实亏 JPY {int(totals["may_profit"]):,}</div></div>
</div>

<div class="section"><div class="section-h"><h2>分级标准</h2></div><div class="section-b"><div class="note">
    <strong>A级</strong> = 有 Outlet/Deal 促销资格 → 站内促销优先<br>
    <strong>B级</strong> = 5月或6月有真实出单 → 继续正常卖 + Coupon + 小额广告<br>
    <strong>C级</strong> = 5-6月连月零销量 → FBA 批量清算止损<br>
    <strong>D级</strong> = 月仓储费 > 清货回收 → 直接弃置<br>
    保本价 = (落地成本 + FBA配送费) ÷ 0.85
</div></div></div>

{gs('A', 'A级', '<span style="font-size:24px;">&#x1F7E2;</span>', 'dc-A', 'A', '站内组合促销（亏损最小）',
    '<span class="badge badge-green">Outlet + Deal秒杀</span>',
    '<strong>行动：</strong>Outlet → Seller Central 库存规划查看邀请提交；Deal秒杀 → 广告→秒杀报名 7-Day Deal。优先执行，回款最高。<br>',
    '有 Amazon 促销资格，Outlet 零费用专属流量，Deal秒杀付费但曝光巨大。5月实际数据验证了这些产品有动销能力。',
    ['Outlet','Deal秒杀','正常卖6月','FBA清货'])}

{gs('B', 'B级', '<span style="font-size:24px;">&#x1F535;</span>', 'dc-B', 'B', '继续正常卖 + Coupon 捡流量（5-6月有出单）',
    '<span class="badge badge-blue">正常卖 + Coupon</span>',
    '<strong>行动：</strong>挂 20% Coupon 标签 + 日 JP500 紧密匹配广告捡清仓流量。6个月后再评估是否需要清货。<br>',
    '5-6月有真实销量，不需要清货渠道的流量。Coupon 只需要提高转化，不需要降价。',
    ['正常卖6月','FBA清货','移除销毁'])}

{gs('C', 'C级', '<span style="font-size:24px;">&#x1F7E1;</span>', 'dc-C', 'C', '先试降价 30 天，卖不动再清货（降价可超清货回收）',
    '<span class="badge badge-yellow">试35%off→再评估</span>',
    '<strong>行动：</strong>设置 Coupon 35-50% off + 日 JP500 广告，跑 30 天。卖出足够件数就继续卖；卖不动立刻走 FBA 清货。<br>',
    '降价后每件回款 > 0 且售出少量即可超过清货回收。给 30 天窗口试，不行再止损。',
    ['正常卖6月','FBA清货','移除销毁'])}

{gs('D', 'D级', '<span style="font-size:24px;">&#x1F534;</span>', 'dc-D', 'D', '移除/弃置（5月仓储费已超清货回款）',
    '<span class="badge badge-red">直接弃置</span>',
    '<strong>行动：</strong>库存→创建移除订单→弃置销毁。只付移除费，无回款。<br>',
    '5月实付仓储费已超过清货能回收的金额，继续持有亏损加速。直接弃置最省钱。',
    ['移除销毁','FBA清货'])}

{gs('E', 'E级', '<span style="font-size:24px;">&#x26AA;</span>', 'dc-B', 'B', '挂低价清掉（库存≤5件，不折腾清货流程）',
    '<span class="badge badge-blue">50% off 卖掉</span>',
    '<strong>行动：</strong>设置 50% off Coupon，卖完即止。库存太少不值得走 FBA 清货流程。<br>',
    '个位数库存，仓储费几乎为零。降价比清货回款多、比移除省钱、比走清货流程省事。',
    ['正常卖6月','FBA清货','移除销毁'])}

<div class="section"><div class="section-h"><h2>整批最终盈亏</h2></div><div class="section-b">
    <table style="max-width:650px;">
        <tr><td colspan="2" style="font-weight:700;color:#6c757d;">已发生成本（沉没，已花出去）</td></tr>
        <tr><td>&nbsp;&nbsp;− 总采购货款</td><td class="num">JPY {int(totals["procurement"]):,}</td></tr>
        <tr><td>&nbsp;&nbsp;− 总头程运费</td><td class="num">JPY {int(totals["freight"]):,}</td></tr>
        <tr style="border-bottom:1px solid #dee2e6;"><td>&nbsp;&nbsp;= 已投入合计</td><td class="num" style="font-weight:700;">JPY {int(totals["procurement"]+totals["freight"]):,}</td></tr>
        <tr><td colspan="2" style="font-weight:700;color:#6c757d;padding-top:12px;">未来清货收支</td></tr>
        <tr><td style="color:#22c55e;">&nbsp;&nbsp;+ 预计回款</td><td class="num" style="color:#22c55e;">JPY {int(pl["gross"]):,}</td></tr>
        <tr><td>&nbsp;&nbsp;− 佣金</td><td class="num">JPY {int(pl["commission"]):,}</td></tr>
        <tr><td>&nbsp;&nbsp;− FBA 配送费</td><td class="num">JPY {int(pl["fba"]):,}</td></tr>
        <tr><td>&nbsp;&nbsp;− 清货手续费/移除费</td><td class="num">JPY {int(pl["channel_fees"]+pl["removal"]):,}</td></tr>
        <tr><td>&nbsp;&nbsp;− 清货期间仓储费</td><td class="num">JPY {int(pl["future_storage"]):,}</td></tr>
        <tr style="border-bottom:1px solid #dee2e6;"><td>&nbsp;&nbsp;= 未来净回收</td><td class="num" style="font-weight:700;color:{'#22c55e' if pl['gross']-int(pl['commission'])-int(pl['fba'])-int(pl['channel_fees']+pl['removal'])-int(pl['future_storage'])>0 else '#ef4444'};">JPY {int(pl["gross"]) - int(pl["commission"]) - int(pl["fba"]) - int(pl["channel_fees"]+pl["removal"]) - int(pl["future_storage"]):,}</td></tr>
        <tr style="font-size:16px;font-weight:700;border-top:2px solid #1a1a2e;"><td>= 整批总亏损（已投入 + 未来）</td><td class="num" style="color:#ef4444;">JPY {abs(pl_net):,}</td></tr>
    </table>
    <p style="margin-top:8px;font-size:11px;color:#6c757d;">* 参考：5-6月实际仓储 JPY {int(totals["may_storage"]):,}，实际利润 JPY {int(totals["may_profit"]):,}。6月数据为USD换算(≈145 JPY/USD)</p>
</div>

<div class="footer"><p>沉没成本已经发生。唯一值得思考的问题是：<strong>下一步选哪个，亏最少。</strong></p></div>
</div></body></html>'''

fn = report_dir() / f'清货执行方案-{datetime.now().strftime("%Y%m%d-%H%M%S")}.html'
with open(fn, 'w', encoding='utf-8') as f: f.write(HTML)
print(f'Report: {fn}')
print(f'A:{len(A_list)} B:{len(B_list)} C:{len(C_list)} D:{len(D_list)}')
print(f'5月实销:{int(totals["may_sales"])}件 仓储:JP{int(totals["may_storage"]):,} 利润:JP{int(totals["may_profit"]):,}')
open_report(fn)

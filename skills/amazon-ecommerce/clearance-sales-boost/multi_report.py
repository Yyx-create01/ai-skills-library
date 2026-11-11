#!/usr/bin/env python3
"""Multi-store clearance report — haisstronica-JP, haisstronica-US, Screwish-US"""
import json, openpyxl, os, sys, io, csv as csv_m, re, math
from datetime import datetime
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from marketplace import (
    MARKETPLACES, storage_rate_jp, storage_rate_us,
    removal_fee_jp, removal_fee_us,
    liquidation_recovery_jp, liquidation_fee_us,
    classify_size_jp, classify_size_us,
)
from product_config import (
    channel_outlet_recovery, channel_deal_recovery,
    channel_normal_sales_recovery, channel_removal_cost,
    calc_storage_cost, SELL_THROUGH_CAPS,
)

def _sf(v):
    """Safe float conversion."""
    try: return float(v) if v and str(v).strip() else 0.0
    except: return 0.0

def run_store(store_name):
    """Run full analysis for one store. Returns HTML section string."""
    cfg = MARKETPLACES[store_name]
    data_dir = os.path.join('data', cfg['data_folder'])
    is_jp = cfg['is_japan']
    curr = cfg['currency_symbol']

    # ============ Load Product Info ============
    prod_wb = openpyxl.load_workbook(os.path.join(data_dir, cfg['product_excel']), data_only=True)
    prod_ws = prod_wb[prod_wb.sheetnames[0]]
    products = {}
    for r in range(2, prod_ws.max_row + 1):
        sku = str(prod_ws.cell(r,1).value or '').strip()
        if not sku: continue
        store_col = str(prod_ws.cell(r,3).value or '').strip() if not is_jp else store_name
        if 'store_filter' in cfg and cfg['store_filter'] not in store_col: continue
        products[sku] = {
            'name': str(prod_ws.cell(r,2).value or ''),
            'price': float(prod_ws.cell(r,4).value or 0),
            'procurement': float(prod_ws.cell(r,5).value or 0),
            'L': float(prod_ws.cell(r,6).value or 20),
            'W': float(prod_ws.cell(r,7).value or 10),
            'H': float(prod_ws.cell(r,8).value or 3),
            'weight_kg': float(prod_ws.cell(r,9).value or 0.2),
            'fba_fee': float(prod_ws.cell(r,10).value or 0),
        }

    # ============ Load Inventory ============
    inventory = {}
    inv_path = os.path.join(data_dir, cfg['inv_csv'])
    if os.path.exists(inv_path):
        with open(inv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv_m.DictReader(f)
            for row in reader:
                sku = row.get('sku','').strip()
                if not sku: continue
                # Handle both JP (Chinese headers) and US (English headers)
                avail = int(_sf(row.get('available',0)))
                sold_30d = _sf(row.get('units-shipped-t30',0)) + _sf(row.get('配送商品数量（过去 30 天）',0))
                inventory[sku] = {
                    'stock': avail,
                    'daily': sold_30d / 30.0,
                    'asin': row.get('asin','').strip(),
                    'price_jpy': _sf(row.get('your-price',0)) + _sf(row.get('您的价格',0)),
                    'age_0_90': int(_sf(row.get('inv-age-0-to-90-days',0)) + _sf(row.get('库龄 0-90 天',0))),
                    'age_91_180': int(_sf(row.get('inv-age-91-to-180-days',0)) + _sf(row.get('库龄 91-180 天',0))),
                    'age_181_270': int(_sf(row.get('inv-age-181-to-270-days',0)) + _sf(row.get('库龄 181-270 天',0))),
                    'age_271_365': int(_sf(row.get('inv-age-271-to-365-days',0)) + _sf(row.get('库龄 271-365 天',0))),
                    'age_365_plus': int(_sf(row.get('inv-age-366-to-455-days',0)) + _sf(row.get('inv-age-456-plus-days',0)) + _sf(row.get('库龄 365 天以上',0))),
                }
                # US has 366-455 and 456+ as separate buckets
                if not is_jp:
                    inventory[sku]['age_365_455'] = int(_sf(row.get('inv-age-366-to-455-days',0)))
                    inventory[sku]['age_456_plus'] = int(_sf(row.get('inv-age-456-plus-days',0)))
                    inventory[sku]['age_365_plus'] = inventory[sku]['age_365_455'] + inventory[sku]['age_456_plus']

    # ============ Load Eligibility (补货建议 I列) ============
    col_i = {}
    repl_path = os.path.join(data_dir, cfg['replenish_excel'])
    if os.path.exists(repl_path):
        try:
            rwb = openpyxl.load_workbook(repl_path, data_only=True)
            rws = rwb[rwb.sheetnames[0]]
            # Find SKU and I columns
            sku_col = i_col = None
            for c in range(1, rws.max_column+1):
                h = str(rws.cell(1,c).value or '')
                if 'SKU' in h.upper() or 'MSKU' in h.upper(): sku_col = c
                if c == 9: i_col = c  # JP format: col I
            if not sku_col:
                for c in range(1, min(rws.max_column+1, 5)):
                    if 'SKU' in str(rws.cell(2,c).value or '').upper(): sku_col = c
                if not sku_col: sku_col = 4  # default MSKU
            if not i_col: i_col = 9
            for r in range(2, rws.max_row+1):
                sku = str(rws.cell(r, sku_col).value or '').strip()
                val = str(rws.cell(r, i_col).value or '').strip()
                if sku: col_i[sku] = val
        except: pass

    def get_tag(sku):
        if sku in col_i: return col_i[sku]
        clean = sku.upper().replace('-JP1','').replace('-JP','').replace('-US','')
        if clean in col_i: return col_i[clean]
        base = re.sub(r'[^A-Z0-9]', '', sku.upper()).replace('JP','').replace('US','')
        for k, v in col_i.items():
            if re.sub(r'[^A-Z0-9]', '', k.upper()).replace('JP','').replace('US','') == base: return v
        return '无'

    # ============ Load Profit Data ============
    def load_profit(excel_name, is_jp_format):
        profit = {}
        path = os.path.join(data_dir, excel_name)
        if not os.path.exists(path): return profit
        try:
            pwb = openpyxl.load_workbook(path, data_only=True)
            pws = pwb[pwb.sheetnames[0]]
            headers = [str(pws.cell(2,c).value or '') for c in range(1, pws.max_column+1)]
            col_map = {h: i+1 for i, h in enumerate(headers)}
            def pv(r, key):
                v = pws.cell(r, col_map.get(key, 0)).value
                if v is None: return 0
                try: return float(str(v).replace('%','').replace('$','').replace(',',''))
                except: return 0
            for r in range(3, pws.max_row+1):
                msku = str(pws.cell(r, col_map.get('MSKU', col_map.get('SKU', 1))).value or '').strip()
                if not msku or msku == 'None': continue
                # Filter by store if needed
                store_col = None
                for k in ['店铺', 'store']:
                    if k in col_map: store_col = col_map[k]; break
                if store_col and 'store_filter' in cfg:
                    sv = str(pws.cell(r, store_col).value or '')
                    if cfg['store_filter'] not in sv: continue
                profit[msku] = {
                    'units': int(pv(r, '销量')), 'revenue': pv(r, '销售额'),
                    'storage': pv(r, 'FBA仓储费') if is_jp else pv(r, '总仓储费'),
                    'profit': pv(r, '毛利润') if is_jp else pv(r, '毛利润'),
                }
        except: pass
        return profit

    may = load_profit(cfg.get('profit_may_excel',''), is_jp)
    june = load_profit(cfg.get('profit_june_excel',''), is_jp)

    def fuzzy_match(sku, data_dict):
        if sku in data_dict: return data_dict[sku]
        base = sku.replace('-JP1','').replace('-JP','').replace('-US','')
        if base in data_dict: return data_dict[base]
        norm = re.sub(r'[^A-Z0-9]', '', sku.upper()).replace('JP','').replace('US','')
        for k, v in data_dict.items():
            if re.sub(r'[^A-Z0-9]', '', k.upper()).replace('JP','').replace('US','') == norm: return v
        return None

    # ============ Main Analysis Loop ============
    rows, grades = [], {'A': [], 'B': [], 'C': [], 'D': [], 'E': []}
    totals = {'stock': 0, 'procurement': 0, 'freight': 0, 'landed_cost': 0}

    for sku, prod in products.items():
        inv = inventory.get(sku, {})
        stock = inv.get('stock', 0)
        if stock <= 0: continue
        pj = inv.get('price_jpy', 0) or prod['price']
        procurement = prod['procurement']
        fj = prod['fba_fee']; vel = inv.get('daily', 0)
        wt_kg = prod['weight_kg']; vol = prod['L'] * prod['W'] * prod['H']

        # Freight calculation
        freight_rmb = wt_kg * cfg['freight_rmb_per_kg']  # RMB
        freight_local = freight_rmb * cfg['cny_to_currency']  # Local currency
        if is_jp:
            landed = procurement + freight_local  # both JPY
        else:
            # US: procurement is RMB, need to convert to USD
            procurement_usd = procurement / cfg['cny_to_currency']
            landed = procurement_usd + freight_local  # both USD

        totals['stock'] += stock
        totals['procurement'] += (procurement if is_jp else procurement_usd) * stock
        totals['freight'] += freight_local * stock
        totals['landed_cost'] += landed * stock

        # Size tier + rates
        if is_jp:
            wt_g = wt_kg * 1000
            tier = classify_size_jp(wt_g, prod['L'], prod['W'], prod['H'])
            is_oversize = tier in ('oversize', 'large_oversize')
            monthly_stg = (vol/1000) * storage_rate_jp(365, is_oversize) * stock
            removal_fee = removal_fee_jp(wt_g, tier)
        else:
            wt_lb = wt_kg * 2.20462
            l_in = prod['L'] / 2.54; w_in = prod['W'] / 2.54; h_in = prod['H'] / 2.54
            tier = classify_size_us(wt_lb, l_in, w_in, h_in)
            is_oversize = tier not in ('small_standard', 'large_standard')
            vol_cuft = vol / 28316.8  # cm³ to cubic feet
            monthly_stg = vol_cuft * storage_rate_us(52, is_oversize) * stock
            removal_fee = removal_fee_us(wt_lb, tier)

        tag = get_tag(sku)
        can_outlet = (tag == '奥特莱斯' or tag == 'Outlet')
        can_deal = (tag == 'BD' or tag == 'Deal')

        # Monthly data
        may_data = fuzzy_match(sku, may)
        june_data = fuzzy_match(sku, june)
        may_units = may_data['units'] if may_data else 0
        may_storage = abs(may_data['storage']) if may_data else 0
        may_profit = may_data['profit'] if may_data else 0
        june_units = june_data['units'] if june_data else 0

        # Grade
        has_recent = (may_units > 0 or june_units > 0)
        def cash_at(d): return pj*(1-d)*0.85 - fj
        def need_pct(d):
            cp = cash_at(d)
            if cp <= 0: return 999
            liq_net = 0
            if is_jp:
                liq_net = liquidation_recovery_jp(pj, stock, is_oversize)
            else:
                fee_per = liquidation_fee_us(wt_lb, is_oversize)
                gross = pj * 0.075 * stock
                liq_net = gross * 0.85 - fee_per * stock
            need = (liq_net + monthly_stg*2) / cp
            return need/stock*100 if stock>0 else 999
        d35 = need_pct(0.35); d50 = need_pct(0.50)

        if can_outlet or can_deal: grade = 'A'
        elif has_recent: grade = 'B'
        elif stock <= 5: grade = 'E'
        elif cash_at(0.35) > 0 and d35 < 25 and stock <= 80: grade = 'C'
        elif cash_at(0.50) > 0 and d50 < 20 and stock <= 200: grade = 'C'
        elif cash_at(0.50) > 0 and d50 < 40 and stock <= 30: grade = 'C'
        elif monthly_stg > 0: grade = 'D'
        else: grade = 'D'

        # Channels
        channels = {}
        if can_outlet:
            channels['Outlet'] = channel_outlet_recovery(pj, fj, stock, referral_pct=cfg['referral_pct'])
        if can_deal:
            channels['Deal'] = channel_deal_recovery(pj, fj, stock, referral_pct=cfg['referral_pct'])
        nat = channel_normal_sales_recovery(pj, fj, stock, vel, referral_pct=cfg['referral_pct'])
        channels['正常卖6月'] = nat
        if is_jp:
            channels['FBA清货'] = {'net_recovery_jpy': liquidation_recovery_jp(pj, stock, is_oversize), 'gross_recovery_jpy': pj*0.075*stock}
        else:
            fee_per = liquidation_fee_us(wt_lb, is_oversize)
            gross = pj * 0.075 * stock
            channels['FBA清货'] = {'net_recovery_jpy': gross*0.85 - fee_per*stock, 'gross_recovery_jpy': gross}
        channels['移除销毁'] = {'net_recovery_jpy': -removal_fee*stock, 'removal_fee_jpy': removal_fee*stock}

        if grade == 'A':
            candidates = [k for k in ['Outlet','Deal'] if k in channels]
            best = max(candidates, key=lambda k: channels[k]['net_recovery_jpy']) if candidates else '正常卖6月'
        elif grade in ('B','C','E'): best = '正常卖6月'
        else: best = 'FBA清货'

        best_net = channels[best]['net_recovery_jpy']
        grades[grade].append(sku)
        row_badge = '<span class="badge badge-red">长期仓储</span>' if inv.get('age_365_plus',0)>0 else ''
        rows.append({
            'sku':sku,'name':prod['name'][:40],'stock':stock,'landed':landed,'price':pj,'vel':vel,
            'may_units':may_units,'june_units':june_units,'may_storage':may_storage,
            'monthly_stg':monthly_stg,'tag':tag,'grade':grade,'channels':channels,'best':best,
            'best_net':best_net,'badge':row_badge,
        })

    if not rows: return f'<p>No data for {store_name}</p>'

    for g in grades: grades[g] = sorted(grades[g], key=lambda s: next(r['landed']*r['stock'] for r in rows if r['sku']==s), reverse=True)

    def gdata(g): return [r for r in rows if r['grade']==g]
    def gsunk(rl): return int(sum(r['landed']*r['stock'] for r in rl))
    def grec(rl): return int(sum(r['best_net'] for r in rl))

    def build_rows(sku_list, show_cols):
        h = ''
        for sku in sku_list:
            r = next(r for r in rows if r['sku']==sku)
            ch = r['channels']
            cells = ''
            for col in show_cols:
                if col not in ch: cells += '<td class="na">-</td>'
                else:
                    v = ch[col]['net_recovery_jpy']; cls = 'positive' if v>0 else 'negative'
                    b = ' best' if col==r['best'] and r['grade'] not in ('C',) else ''
                    cells += f'<td class="num{b} {cls}">{curr} {int(v):,}</td>'
            h += f'''<tr>
                <td>{r['sku']}</td><td style="max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{r['name']}</td>
                <td class="num">{r['stock']}</td><td class="num">{curr} {int(r['landed']):,}</td>
                <td class="num">{curr} {int(r['price']):,}</td>
                <td class="num">{r['may_units']}</td><td class="num">{r['june_units']}</td>
                <td class="num">{r['vel']:.1f}</td>{cells}<td>{r['badge']}</td></tr>'''
        return h

    TH = '<th>SKU</th><th>品名</th><th class="num">库存</th><th class="num">落地成本</th><th class="num">售价</th><th class="num">5月</th><th class="num">6月</th><th class="num">日销</th>'

    def tier_html(grade, label, icon, cls, plan, badge_html, action, why, cols):
        rl = gdata(grade)
        if not rl: return ''
        sunk = gsunk(rl); rec = grec(rl)
        return f'''<div class="section grade-{cls}">
            <div class="section-h">{icon} {label}：{plan}（{len(rl)}个）{badge_html}</div>
            <div class="section-b">
                <div class="decision dc-{cls}">
                    {action}<br><strong>已投入：</strong>{curr} {sunk:,} | <strong>预计回收：</strong>{curr} {rec:,} | <strong>亏损：</strong>{curr} {sunk-rec:,}<br>{why}
                </div>
                <table><thead><tr>{TH}{"".join(f'<th class="num">{c}</th>' for c in cols)}<th>状态</th></tr></thead>
                <tbody>{build_rows(grades[grade], cols)}</tbody></table>
            </div></div>'''

    A_list = gdata('A'); B_list = gdata('B'); C_list = gdata('C')
    D_list = gdata('D'); E_list = gdata('E')
    total_rec = grec(A_list)+grec(B_list)+grec(C_list)+grec(D_list)+grec(E_list)
    total_sunk = int(totals['landed_cost'])

    # P&L
    pl = {'gross':0,'commission':0,'fba':0,'fees':0,'future_stg':0}
    for r in rows:
        ch = r['channels'][r['best']]
        pl['gross'] += ch.get('gross_revenue_jpy', ch.get('gross_recovery_jpy',0))
        pl['commission'] += ch.get('referral_fee_jpy', ch.get('commission_jpy',0))
        pl['fba'] += ch.get('fba_fees_jpy',0)
        pl['fees'] += ch.get('deal_fee_jpy',0)+ch.get('coupon_fee_jpy',0)+ch.get('processing_fee_jpy',0)+ch.get('removal_fee_jpy',0)
        pl['future_stg'] += r['monthly_stg'] * 0.5

    future_net = int(pl['gross']) - int(pl['commission']) - int(pl['fba']) - int(pl['fees']) - int(pl['future_stg'])

    store_html = f'''
    <h3 style="margin-top:12px;">{len(rows)} 产品 | {totals["stock"]}件库存 | 已投入 {curr} {total_sunk:,}</h3>
    <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-val">{len(rows)}</div><div class="kpi-lab">产品</div></div>
        <div class="kpi-card"><div class="kpi-val">{curr} {total_sunk:,}</div><div class="kpi-lab">已投入成本</div></div>
        <div class="kpi-card"><div class="kpi-val">{curr} {int(total_rec):,}</div><div class="kpi-lab">预计回收</div></div>
        <div class="kpi-card"><div class="kpi-val">{len(A_list)}/{len(B_list)}/{len(C_list)}/{len(D_list)}/{len(E_list)}</div><div class="kpi-lab">A/B/C/D/E</div></div>
        <div class="kpi-card"><div class="kpi-val" style="color:#ef4444;">{curr} {total_sunk - int(total_rec):,}</div><div class="kpi-lab">预估净亏损</div></div>
    </div>

    {tier_html('A', 'A级', '🟢', 'A', '站内促销', '<span class="badge badge-green">Outlet/Deal</span>',
        '<strong>行动：</strong>Outlet免费用+流量，Deal秒杀付费曝光。优先执行。',
        '有Amazon促销资格，回款最高。', ['Outlet','Deal','正常卖6月','FBA清货'])}

    {tier_html('B', 'B级', '🔵', 'B', '正常卖+Coupon', '<span class="badge badge-blue">有日销</span>',
        '<strong>行动：</strong>挂Coupon标签+小额广告捡流量，6个月后再评估。',
        '5-6月有真实出单，不需要清货渠道。', ['正常卖6月','FBA清货','移除销毁'])}

    {tier_html('C', 'C级', '🟡', 'C', '先试降价再评估', '<span class="badge badge-yellow">试35-50%off</span>',
        '<strong>行动：</strong>Coupon 35-50%off+日广告，跑30天。卖出足够件数继续卖；卖不动走FBA清货。',
        '降价后每件回款>0，售出少量即可超清货回收。给30天窗口试。', ['正常卖6月','FBA清货','移除销毁'])}

    {tier_html('D', 'D级', '🔴', 'D', 'FBA清货', '<span class="badge badge-red">直接清货</span>',
        '<strong>行动：</strong>库存→创建移除订单→批量清货。30天找买家，到账60-90天。',
        '零日销+库存大+降价不现实。⚠️Amazon不保证找到买家。', ['FBA清货','移除销毁'])}

    {tier_html('E', 'E级', '⚪', 'B', '挂低价卖掉', '<span class="badge badge-blue">50%off</span>',
        '<strong>行动：</strong>Coupon 50%off卖完即止。库存太少不值得走清货流程。',
        '个位数库存，仓储费≈0。降价卖比清货回收多、比移除省钱。', ['正常卖6月','FBA清货','移除销毁'])}

    <div class="section"><div class="section-h"><h2>整批盈亏</h2></div><div class="section-b">
        <table style="max-width:550px;">
            <tr><td colspan="2" style="color:#6c757d;font-weight:700;">已发生成本（沉没）</td></tr>
            <tr><td>&nbsp;&nbsp;− 采购+头程</td><td class="num">{curr} {total_sunk:,}</td></tr>
            <tr><td colspan="2" style="color:#6c757d;font-weight:700;padding-top:10px;">未来清货收支</td></tr>
            <tr><td style="color:#22c55e;">&nbsp;&nbsp;+ 预计回款</td><td class="num" style="color:#22c55e;">{curr} {int(pl["gross"]):,}</td></tr>
            <tr><td>&nbsp;&nbsp;− 佣金+FBA+手续费</td><td class="num">{curr} {int(pl["commission"])+int(pl["fba"])+int(pl["fees"]):,}</td></tr>
            <tr><td>&nbsp;&nbsp;− 清货期间仓储</td><td class="num">{curr} {int(pl["future_stg"]):,}</td></tr>
            <tr style="border-bottom:1px solid #dee2e6;"><td>&nbsp;&nbsp;= 未来净回收</td><td class="num" style="color:{'#22c55e' if future_net>0 else '#ef4444'};">{curr} {future_net:,}</td></tr>
            <tr style="font-size:16px;font-weight:700;border-top:2px solid #1a1a2e;"><td>= 总亏损</td><td class="num" style="color:#ef4444;">{curr} {total_sunk - future_net:,}</td></tr>
        </table>
    </div></div>'''

    return store_html

# ============ Generate HTML ============
now = datetime.now()
date_str = now.strftime('%Y-%m-%d %H:%M')

stores = ['haisstronica-JP', 'haisstronica-US', 'Screwish-US']
store_names = {'haisstronica-JP': 'haisstronica 日本站', 'haisstronica-US': 'haisstronica 美国站', 'Screwish-US': 'Screwish 美国站'}

all_html = ''
store_tabs = ''
for i, store in enumerate(stores):
    print(f'Analyzing {store}...')
    try:
        html = run_store(store)
        active = 'active' if i == 0 else ''
        checked = 'checked' if i == 0 else ''
        all_html += f'<div class="tab-content {active}" id="tab-{i}">{html}</div>'
        store_tabs += f'<input type="radio" name="tabs" id="tab-btn-{i}" {checked}><label for="tab-btn-{i}" onclick="switchTab({i})">{store_names[store]}</label>'
    except Exception as e:
        print(f'  ERROR: {e}')
        import traceback; traceback.print_exc()

CSS = '''
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;font-size:13px;color:#1a1a2e;background:#f0f2f5;line-height:1.5}
.container{max-width:1500px;margin:0 auto;padding:20px}
.header{background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);color:white;padding:36px 40px;border-radius:12px;margin-bottom:24px}
.header h1{font-size:26px}.header .sub{font-size:14px;opacity:.8;margin-top:8px}
.tab-nav{display:flex;gap:0;margin-bottom:24px;background:white;border-radius:8px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.tab-nav input{display:none}
.tab-nav label{flex:1;padding:14px 0;text-align:center;cursor:pointer;font-weight:600;font-size:14px;color:#6c757d;border-bottom:3px solid transparent;transition:all .15s}
.tab-nav label:hover{background:#f8f9fa}
.tab-nav input:checked+label{color:#0f3460;border-bottom-color:#0f3460;background:#f0f7ff}
.tab-content{display:none}
.tab-content.active{display:block}
.kpi-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-bottom:24px}
.kpi-card{background:white;border-radius:8px;padding:20px;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi-val{font-size:26px;font-weight:700;color:#0f3460}.kpi-lab{font-size:11px;color:#6c757d;margin-top:4px}
.section{background:white;border-radius:10px;margin-bottom:24px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}
.section-h{padding:16px 24px;border-bottom:1px solid #e9ecef;display:flex;align-items:center;gap:12px;font-size:17px;font-weight:700}
.section-b{padding:20px 24px}
.grade-A{border-left:4px solid #22c55e}.grade-B{border-left:4px solid #3b82f6}
.grade-C{border-left:4px solid #f59e0b}.grade-D{border-left:4px solid #ef4444}
table{width:100%;border-collapse:collapse;font-size:11px}
thead th{background:#f8f9fa;font-weight:600;padding:7px 5px;text-align:left;border-bottom:2px solid #dee2e6;white-space:nowrap;position:sticky;top:0;z-index:1}
thead th.num{text-align:right}tbody td{padding:5px;border-bottom:1px solid #f0f0f0}tbody tr:hover{background:#f0f7ff}
td.num{text-align:right;font-variant-numeric:tabular-nums}td.na{text-align:center;color:#ccc}td.best{font-weight:700}
td.positive{color:#22c55e}td.negative{color:#ef4444}
.badge{display:inline-block;padding:2px 7px;border-radius:10px;font-size:10px;font-weight:600;margin:1px}
.badge-red{background:#fee2e2;color:#dc2626}.badge-yellow{background:#fef3c7;color:#d97706}
.badge-green{background:#dcfce7;color:#16a34a}.badge-blue{background:#dbeafe;color:#2563eb}
.decision{padding:16px 20px;border-radius:8px;margin-bottom:20px;font-size:13px;line-height:1.8}
.dc-A{background:#f0fdf4;border:2px solid #22c55e}.dc-B{background:#eff6ff;border:2px solid #3b82f6}
.dc-C{background:#fffbeb;border:2px solid #f59e0b}.dc-D{background:#fef2f2;border:2px solid #ef4444}
.footer{text-align:center;padding:20px;color:#6c757d;font-size:12px}
@media print{body{background:white}.section{break-inside:avoid;box-shadow:none;border:1px solid #dee2e6}}
'''

HTML = f'''<!DOCTYPE html><html lang="zh-CN">
<head><meta charset="UTF-8"><title>haisstronica 清货执行方案 - {date_str}</title><style>{CSS}</style>
<script>
function switchTab(i){{
    document.querySelectorAll('.tab-content').forEach((el,idx)=>el.classList.toggle('active',idx===i));
    document.querySelectorAll('.tab-nav input').forEach((el,idx)=>{{if(idx===i)el.checked=true;}});
}}
</script></head>
<body><div class="container">
<div class="header"><h1>haisstronica 多店铺清货执行方案</h1>
    <div class="sub">能站内卖掉绝不批量清算，能清算绝不弃置 | haisstronica-JP · haisstronica-US · Screwish-US</div>
    <div class="meta" style="display:flex;gap:24px;margin-top:16px;font-size:12px;opacity:.6"><span>生成：{date_str}</span></div></div>
<div class="tab-nav">{store_tabs}</div>
{all_html}
<div class="footer"><p>沉没成本已经发生。唯一值得思考的问题是：<strong>下一步选哪个，亏最少。</strong></p></div>
</div></body></html>'''

os.makedirs('reports', exist_ok=True)
fn = f'reports/多店铺清货方案-{datetime.now().strftime("%Y%m%d-%H%M")}.html'
with open(fn, 'w', encoding='utf-8') as f: f.write(HTML)
print(f'Report: {fn}')
import subprocess; subprocess.run(['start','',os.path.abspath(fn)], shell=True)

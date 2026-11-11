#!/usr/bin/env python3
"""US store velocity analysis — clear inventory by Q3 while trying to stay profitable"""
import json, openpyxl, os, sys, io, csv as csv_m, re, math
from datetime import datetime
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from runtime import (
    data_folder, find_data_file, open_report, period_label, recent_data_files,
    remaining_months, report_dir, target_label,
)
from marketplace import (
    MARKETPLACES, storage_rate_us, classify_size_us, removal_fee_us, liquidation_fee_us,
)

def _sf(v):
    try: return float(v) if v and str(v).strip() else 0.0
    except: return 0.0

CLEARANCE_MONTHS = remaining_months()
CLEARANCE_TARGET = target_label()
DAYS_IN_MONTH = 30

def run_store(store_name):
    cfg = MARKETPLACES[store_name]
    data_dir = data_folder(cfg['data_folder'])
    curr = cfg['currency_symbol']
    RMB_USD = cfg['cny_to_currency']

    # ============ Load Products ============
    product_path = find_data_file(data_dir, cfg['product_excel'], ('*产品信息*.xlsx',))
    prod_wb = openpyxl.load_workbook(product_path, data_only=True)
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
            'procurement_rmb': float(prod_ws.cell(r,5).value or 0),
            'L': float(prod_ws.cell(r,6).value or 20), 'W': float(prod_ws.cell(r,7).value or 10),
            'H': float(prod_ws.cell(r,8).value or 3), 'weight_kg': float(prod_ws.cell(r,9).value or 0.2),
            'fba_fee': float(prod_ws.cell(r,10).value or 0),
        }

    # ============ Load Inventory ============
    inventory = {}
    inv_patterns = ('*haisstronica*库龄*.csv',) if store_name == 'haisstronica-US' else ('*screwish*库龄*.csv',)
    inv_path = find_data_file(data_dir, cfg['inv_csv'], inv_patterns)
    if os.path.exists(inv_path):
        with open(inv_path, 'r', encoding='utf-8-sig') as f:
            for row in csv_m.DictReader(f):
                sku = row.get('sku','').strip()
                if not sku: continue
                inventory[sku] = {
                    'stock': int(_sf(row.get('available',0))),
                    'sold_7d': _sf(row.get('units-shipped-t7',0)),
                    'sold_30d': _sf(row.get('units-shipped-t30',0)),
                    'sold_60d': _sf(row.get('units-shipped-t60',0)),
                    'sold_90d': _sf(row.get('units-shipped-t90',0)),
                    'asin': row.get('asin','').strip(),
                    'price_actual': _sf(row.get('your-price',0)),
                    'age_0_90': int(_sf(row.get('inv-age-0-to-90-days',0))),
                    'age_91_180': int(_sf(row.get('inv-age-91-to-180-days',0))),
                    'age_181_270': int(_sf(row.get('inv-age-181-to-270-days',0))),
                    'age_271_365': int(_sf(row.get('inv-age-271-to-365-days',0))),
                    'age_365_plus': int(_sf(row.get('inv-age-366-to-455-days',0))+_sf(row.get('inv-age-456-plus-days',0))),
                }

    # ============ Load May Profit Data (fixed columns) ============
    # US file row 1=headers, row 2+=data: col 3=店铺, 5=SKU, 9=毛利润, 11=销量, 14=销售额,
    #   19=平台费, 20=FBA配送费, 21=广告费, 22=总仓储费, 24=推广费, 27=采购成本, 28=头程成本
    may = {}
    profit_paths = recent_data_files(data_dir, ('订单利润-ASIN-*.xlsx',), limit=2)
    may_path = profit_paths[-2] if len(profit_paths) >= 2 else None
    june_path = profit_paths[-1] if profit_paths else None
    may_label = period_label(may_path, '较早月份')
    june_label = period_label(june_path, '最近月份')
    if may_path and os.path.exists(may_path):
        try:
            pwb = openpyxl.load_workbook(may_path, data_only=True)
            pws = pwb[pwb.sheetnames[0]]
            for r in range(2, pws.max_row+1):
                sku = str(pws.cell(r, 5).value or '').strip()
                if not sku or sku == 'None': continue
                store = str(pws.cell(r, 3).value or '')
                if 'store_filter' in cfg and cfg['store_filter'].lower() not in store.lower(): continue
                may[sku] = {
                    'units': int(_sf(pws.cell(r, 11).value)),
                    'revenue': _sf(pws.cell(r, 14).value),
                    'storage': _sf(pws.cell(r, 22).value),
                    'ad': _sf(pws.cell(r, 21).value) + _sf(pws.cell(r, 24).value),
                    'profit': _sf(pws.cell(r, 9).value),
                    'commission': _sf(pws.cell(r, 19).value),
                    'fba': _sf(pws.cell(r, 20).value),
                    'procurement': _sf(pws.cell(r, 27).value),
                    'freight': _sf(pws.cell(r, 28).value),
                    'inbound_fee': _sf(pws.cell(r, 26).value),
                }
        except: pass
    # Load June profit (same format as May, same columns)
    june = {}
    if june_path and os.path.exists(june_path):
        try:
            pwb2 = openpyxl.load_workbook(june_path, data_only=True)
            pws2 = pwb2[pwb2.sheetnames[0]]
            for r in range(2, pws2.max_row+1):
                sku = str(pws2.cell(r, 5).value or '').strip()
                if not sku: continue
                store = str(pws2.cell(r, 3).value or '')
                if 'store_filter' in cfg and cfg['store_filter'].lower() not in store.lower(): continue
                june[sku] = {
                    'units': int(_sf(pws2.cell(r, 11).value)),
                    'revenue': _sf(pws2.cell(r, 14).value),
                    'storage': _sf(pws2.cell(r, 22).value),
                    'ad': _sf(pws2.cell(r, 21).value) + _sf(pws2.cell(r, 24).value),
                    'profit': _sf(pws2.cell(r, 9).value),
                    'commission': _sf(pws2.cell(r, 19).value),
                    'fba': _sf(pws2.cell(r, 20).value),
                    'procurement': _sf(pws2.cell(r, 27).value),
                    'freight': _sf(pws2.cell(r, 28).value),
                'inbound_fee': _sf(pws2.cell(r, 26).value),
                }
        except: pass

    def fuzzy_match(sku, data_dict):
        if sku in data_dict: return data_dict[sku]
        base = sku.replace('-US','').replace('-JP','')
        if base in data_dict: return data_dict[base]
        norm = re.sub(r'[^A-Z0-9]','',sku.upper()).replace('US','').replace('JP','')
        for k,v in data_dict.items():
            if re.sub(r'[^A-Z0-9]','',k.upper()).replace('US','').replace('JP','') == norm: return v
        return None

    # ============ Main Analysis ============
    rows = []
    for sku, prod in products.items():
        inv = inventory.get(sku, {})
        stock = inv.get('stock', 0)
        if stock <= 0: continue

        price = inv.get('price_actual',0) or prod['price']
        procurement_rmb = prod['procurement_rmb']
        procurement_usd = procurement_rmb / RMB_USD
        fba_fee = prod['fba_fee']
        wt_kg = prod['weight_kg']
        freight_rmb = wt_kg * cfg['freight_rmb_per_kg']
        freight_usd = freight_rmb / RMB_USD
        landed_usd = procurement_usd + freight_usd  # Full cost per unit
        vol = prod['L'] * prod['W'] * prod['H']

        # Size tier
        wt_lb = wt_kg * 2.20462
        l_in = prod['L']/2.54; w_in = prod['W']/2.54; h_in = prod['H']/2.54
        tier = classify_size_us(wt_lb, l_in, w_in, h_in)
        is_oversize = tier not in ('small_standard','large_standard')
        vol_cuft = vol / 28316.8
        monthly_stg_per_unit = vol_cuft * storage_rate_us(52, is_oversize)  # worst case

        # Velocity
        sold_30d = inv.get('sold_30d', 0)
        sold_60d = inv.get('sold_60d', 0)
        sold_90d = inv.get('sold_90d', 0)
        # Best monthly estimate: use max of 30d, 60d/2, 90d/3
        monthly_vel = max(sold_30d, sold_60d/2, sold_90d/3)

        # Target velocity for the configured analysis window
        target_monthly = stock / CLEARANCE_MONTHS
        vel_gap = target_monthly - monthly_vel

        # Per-unit cost: June > May > formula
        may_data = fuzzy_match(sku, may)
        june_data = fuzzy_match(sku, june)
        may_units = may_data['units'] if may_data else 0
        may_profit = may_data['profit'] if may_data else 0
        may_ad = abs(may_data['ad']) if may_data else 0
        june_units = june_data['units'] if june_data else 0
        june_profit = june_data['profit'] if june_data else 0

        # Pick best data source for cost structure
        cost_source = None
        if june_units > 0 and june_data:
            cost_source = june_data; src_units = june_units; src_label = june_label
        elif may_units > 0 and may_data:
            cost_source = may_data; src_units = may_units; src_label = may_label

        if cost_source:
            md = cost_source
            rev_per_unit = md['revenue']/src_units
            # Use actual profit per unit, excluding one-time 入库配置费
            one_time_fee = abs(md.get('inbound_fee', 0))
            adjusted_profit = md['profit'] + one_time_fee
            net_per_unit = adjusted_profit / src_units
            # For breakeven: use procurement+freight+fba from actual, commission rate from actual
            pu = lambda v: abs(v)/src_units
            actual_commission = pu(md['commission'])
            actual_fba = pu(md['fba'])
            actual_procurement = pu(md['procurement'])
            actual_freight = pu(md['freight'])
            breakeven_price = (actual_procurement + actual_freight + actual_fba) / (1 - actual_commission/rev_per_unit) if rev_per_unit > 0 and actual_commission < rev_per_unit else rev_per_unit * 1.2
            # Configured period: actual net/unit × projected volume − storage.
            q3_profit_pred = net_per_unit * monthly_vel * CLEARANCE_MONTHS - monthly_stg_per_unit * stock * CLEARANCE_MONTHS
        else:
            net_per_unit = price * 0.85 - fba_fee - landed_usd
            breakeven_price = (landed_usd + fba_fee) / 0.85
            q3_profit_pred = net_per_unit * monthly_vel * CLEARANCE_MONTHS - monthly_stg_per_unit * stock * CLEARANCE_MONTHS

        # Breakeven monthly velocity
        breakeven_vel = (monthly_stg_per_unit * stock) / net_per_unit if net_per_unit > 0 else float('inf')

        # Recommendation — 间断折扣 + Coupon，不降底价
        rec = ''; rec_cls = ''; action = ''
        months_to_clear = stock / max(monthly_vel, 0.1)
        # If profitable, max discount before losing money
        max_disc_room = max(0, (price - breakeven_price) / price) if price > 0 else 0

        # Recommendation with breakeven target
        if q3_profit_pred >= 0:
            rec = '✅ 截止期打平'; rec_cls = 'green'
            action = f'月销{monthly_vel:.0f}件可盈利，截止期预测+${q3_profit_pred:,.0f}。'
        elif net_per_unit > 0 and breakeven_vel <= monthly_vel * 1.5:
            rec = '🟢 快打平了'; rec_cls = 'green'
            action = f'月销差{breakeven_vel-monthly_vel:.0f}件即打平(需{breakeven_vel:.0f}/月)。推广告或Coupon。'
        elif net_per_unit > 0 and breakeven_vel <= target_monthly * 2:
            rec = '🟡 需提流速'; rec_cls = 'yellow'
            action = f'需月销{breakeven_vel:.0f}件才能打平。20%off促销+Coupon+广告可追。'
        elif net_per_unit <= 0:
            rec = '🔴 亏损→Coupon清'; rec_cls = 'red'
            action = f'亏${-net_per_unit:.2f}/件。挂Coupon+日$10广告加速，不降价。'
        elif months_to_clear <= 6 and net_per_unit > 2:
            rec = '🟢 匀速卖不着急'; rec_cls = 'green'
            action = f'{months_to_clear:.0f}个月清完。利润${net_per_unit:.2f}/件，不急着折扣。'
        elif max_disc_room > 0.15:
            # Can afford 15%+ discount without losing money
            rec = '🟡 间断20%off'; rec_cls = 'yellow'
            action = f'利润空间{max_disc_room:.0%}，偶尔做20%off促销脉冲，不清底价。当前月销{monthly_vel:.0f}→目标{target_monthly:.0f}。'
        elif max_disc_room > 0.05:
            rec = '🔵 小额Coupon'; rec_cls = 'blue'
            action = f'利润薄(空间{max_disc_room:.0%})，挂10%Coupon+日$5-10广告，谨慎推。月销{monthly_vel:.0f}→目标{target_monthly:.0f}。'
        else:
            rec = '🟠 广告为主'; rec_cls = 'orange'
            action = f'几乎没折扣空间({max_disc_room:.0%})。靠广告、捆绑、站外引流加速。月销{monthly_vel:.0f}→目标{target_monthly:.0f}。'

        # Storage cost through the configured deadline if inventory is not cleared.
        q3_storage = monthly_stg_per_unit * stock * CLEARANCE_MONTHS

        rows.append({
            'sku':sku,'name':prod['name'][:35],'stock':stock,
            'price':price,'landed':landed_usd,'fba_fee':fba_fee,
            'procurement_usd':procurement_usd,'freight_usd':freight_usd,
            'breakeven':breakeven_price,'net_per':net_per_unit,
            'monthly_vel':monthly_vel,'target_monthly':target_monthly,'vel_gap':vel_gap,
            'may_units':may_units,'may_profit':may_profit,'may_ad':may_ad,
            'june_units':june_units,'june_profit':june_profit,
            'q3_storage':q3_storage,'q3_profit_pred':q3_profit_pred,
            'breakeven_vel':breakeven_vel,
            'rec':rec,'rec_cls':rec_cls,'action':action,
        })

    if not rows: return f'<p>No data for {store_name}</p>'

    # Sort by urgency (biggest gap first, then by inventory value)
    rows.sort(key=lambda r: (-r['vel_gap']/max(r['target_monthly'],0.01), -r['stock']*r['landed']))

    # Stats
    total_stock = sum(r['stock'] for r in rows)
    total_value = sum(r['landed']*r['stock'] for r in rows)
    total_proc = sum(r['procurement_usd']*r['stock'] for r in rows)
    total_frt = sum(r['freight_usd']*r['stock'] for r in rows)
    on_track = sum(1 for r in rows if '自然达标' in r['rec'] or '匀速' in r['rec'])
    promote = sum(1 for r in rows if '⚡' in r['rec'] or '🔵' in r['rec'] or '🟡' in r['rec'])
    loss_clear = sum(1 for r in rows if '🔴' in r['rec'])

    # Build HTML table
    rows_html = ''
    for r in rows:
        bv = r["breakeven_vel"]
        bv_display = f"{bv:.0f}" if bv < 99999 else "-"

        rows_html += f'''<tr>
            <td>{r['sku']}</td><td style="max-width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{r['name']}</td>
            <td class="num">{r['stock']}</td><td class="num">${r['price']:,.2f}</td><td class="num">${r['landed']:,.2f}</td>
            <td class="num" style="color:{'#22c55e' if r['net_per']>0 else '#ef4444'}">${r['net_per']:,.2f}</td>
            <td class="num" style="color:{'#22c55e' if r['may_profit']>0 else '#ef4444'}">${r['may_profit']:,.0f}</td>
            <td class="num" style="color:{'#22c55e' if r['june_profit']>0 else '#ef4444'}">${r['june_profit']:,.0f}</td>
            <td class="num">{r['monthly_vel']:.0f}</td><td class="num"><strong>{r['target_monthly']:.0f}</strong></td>
            <td class="num" style="color:{'#ef4444' if r['vel_gap']>0 else '#22c55e'}">{r['vel_gap']:+.0f}</td>
            <td class="num" style="color:{'#22c55e' if r['q3_profit_pred']>0 else '#ef4444'};font-weight:700;">${r['q3_profit_pred']:,.0f}</td>
            <td class="num">{bv_display}</td>
            <td><span class="badge" style="background:{'#dcfce7' if r['rec_cls']=='green' else '#dbeafe' if r['rec_cls']=='blue' else '#fef3c7' if r['rec_cls']=='yellow' else '#fff7ed' if r['rec_cls']=='orange' else '#fee2e2'};color:{'#16a34a' if r['rec_cls']=='green' else '#2563eb' if r['rec_cls']=='blue' else '#d97706' if r['rec_cls']=='yellow' else '#c2410c' if r['rec_cls']=='orange' else '#dc2626'};">{r['rec']}</span></td>
            <td style="font-size:11px;">{r['action']}</td></tr>'''

    html = f'''
    <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-val">{len(rows)}</div><div class="kpi-lab">产品数</div></div>
        <div class="kpi-card"><div class="kpi-val">{total_stock:,}</div><div class="kpi-lab">总库存(件)</div></div>
        <div class="kpi-card"><div class="kpi-val">${total_value:,.0f}</div><div class="kpi-lab">库存落地成本</div></div>
        <div class="kpi-card"><div class="kpi-val">{on_track}/{promote}/{loss_clear}</div><div class="kpi-lab">匀速卖/促销推/亏损清</div></div>
        <div class="kpi-card"><div class="kpi-val">{CLEARANCE_MONTHS:.1f}</div><div class="kpi-lab">剩余月数</div></div>
    </div>
    <div class="note" style="background:#fff8e1;border-left:3px solid #ffc107;padding:12px 16px;border-radius:4px;margin-bottom:20px;font-size:13px;">
        <strong>目标：</strong>{CLEARANCE_TARGET} 尽力清完，不降价、不牺牲利润、不用FBA清货。<br>
        <strong>策略：</strong>用Coupon+广告促销加速，追得上就追，追不上匀速卖。利润好的品不强制在截止日前清完。
    </div>
    <table>
        <thead><tr>
            <th>SKU</th><th>品名</th><th class="num">库存</th><th class="num">售价</th><th class="num">落地成本</th>
            <th class="num">单件利润</th><th class="num">{may_label}利润</th><th class="num">{june_label}利润</th>
            <th class="num">当前月销</th><th class="num">目标月销</th><th class="num">差距</th>
            <th class="num">截止期预测利润</th><th class="num">保本需月销</th><th>建议</th><th>操作</th>
        </tr></thead>
        <tbody>{rows_html}</tbody>
    </table>

    <div class="section" style="margin-top:24px;"><div class="section-h"><h2>整批最终盈亏</h2></div><div class="section-b">
        <table style="max-width:600px;">
            <tr><td colspan="2" style="color:#6c757d;font-weight:700;">已发生成本（沉没，已花出去）</td></tr>
            <tr><td>&nbsp;&nbsp;− 总采购成本</td><td class="num">${total_proc:,.0f}</td></tr>
            <tr><td>&nbsp;&nbsp;− 总头程运费</td><td class="num">${total_frt:,.0f}</td></tr>
            <tr style="border-bottom:1px solid #dee2e6;"><td>&nbsp;&nbsp;= 已投入落地成本合计</td><td class="num" style="font-weight:700;">${total_value:,.0f}</td></tr>
            <tr><td colspan="2" style="color:#6c757d;font-weight:700;padding-top:10px;">历史实际（来自最近两份订单利润表）</td></tr>
            <tr><td style="color:{'#22c55e' if sum(r['may_profit'] for r in rows) > 0 else '#ef4444'};">&nbsp;&nbsp;{may_label}实际毛利润</td><td class="num" style="color:{'#22c55e' if sum(r['may_profit'] for r in rows) > 0 else '#ef4444'};">${sum(r['may_profit'] for r in rows):,.0f}</td></tr>
            <tr><td>&nbsp;&nbsp;{may_label}实际销量</td><td class="num">{sum(r['may_units'] for r in rows)}件</td></tr>
            <tr><td style="color:{'#22c55e' if sum(r['june_profit'] for r in rows) > 0 else '#ef4444'};">&nbsp;&nbsp;{june_label}实际毛利润</td><td class="num" style="color:{'#22c55e' if sum(r['june_profit'] for r in rows) > 0 else '#ef4444'};">${sum(r['june_profit'] for r in rows):,.0f}</td></tr>
            <tr style="border-bottom:1px solid #dee2e6;"><td>&nbsp;&nbsp;{june_label}实际销量</td><td class="num">{sum(r['june_units'] for r in rows)}件</td></tr>
            <tr><td colspan="2" style="color:#6c757d;font-weight:700;padding-top:10px;">截止期目标：不亏钱</td></tr>
            <tr><td style="color:#22c55e;font-weight:700;">&nbsp;&nbsp;目标利润</td><td class="num" style="color:#22c55e;font-weight:700;">$0</td></tr>
            <tr><td>&nbsp;&nbsp;当前流速预测</td><td class="num">${sum(r['q3_profit_pred'] for r in rows):,.0f}</td></tr>
            <tr><td>&nbsp;&nbsp;差距（需补齐）</td><td class="num" style="color:#ef4444;">${-sum(r['q3_profit_pred'] for r in rows):,.0f}</td></tr>
        </table>
        <p style="margin-top:8px;font-size:11px;color:#6c757d;">* 差距为正=需要额外利润才能打平。每行"保本需月销"已列出各产品打平所需月销。控广告+提流速即可清零。</p>
    </div></div>'''

    return html, {
        'products': len(rows), 'stock': total_stock, 'value': total_value,
        'on_track': on_track, 'promote': promote, 'loss_clear': loss_clear,
    }

# ============ Generate ============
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
.tab-content{display:none}.tab-content.active{display:block}
.kpi-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-bottom:24px}
.kpi-card{background:white;border-radius:8px;padding:20px;text-align:center;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi-val{font-size:26px;font-weight:700;color:#0f3460}.kpi-lab{font-size:11px;color:#6c757d;margin-top:4px}
table{width:100%;border-collapse:collapse;font-size:11px}
thead th{background:#f8f9fa;font-weight:600;padding:7px 5px;text-align:left;border-bottom:2px solid #dee2e6;white-space:nowrap}
thead th.num{text-align:right}tbody td{padding:5px;border-bottom:1px solid #f0f0f0}tbody tr:hover{background:#f0f7ff}
td.num{text-align:right;font-variant-numeric:tabular-nums}
.badge{display:inline-block;padding:2px 8px;border-radius:10px;font-size:10px;font-weight:600}
.note{line-height:1.8}
.footer{text-align:center;padding:20px;color:#6c757d;font-size:12px}
'''

if __name__ == '__main__':
    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d %H:%M')

    tabs = ''; contents = ''
    for i, store in enumerate(['haisstronica-US', 'Screwish-US']):
        print(f'Analyzing {store}...')
        html, stats = run_store(store)
        active_cls = ' active' if i==0 else ''
        checked = 'checked' if i==0 else ''
        contents += f'<div class="tab-content{active_cls}" id="tab-{i}"><h3 style="margin:12px 0;">{stats["products"]}产品 | {stats["stock"]}件库存 | 成本${stats["value"]:,.0f}</h3>{html}</div>'
        store_name = {'haisstronica-US':'haisstronica 美国站','Screwish-US':'Screwish 美国站'}[store]
        tabs += f'<input type="radio" name="tabs" id="tab-btn-{i}" {checked}><label for="tab-btn-{i}" onclick="switchTab({i})">{store_name}</label>'

    HTML = f'''<!DOCTYPE html><html lang="zh-CN">
    <head><meta charset="UTF-8"><title>美国站动销方案 - {date_str}</title><style>{CSS}</style>
    <script>function switchTab(i){{document.querySelectorAll(".tab-content").forEach((e,idx)=>e.classList.toggle("active",idx===i));}}</script>
    </head><body><div class="container">
    <div class="header"><h1>美国站动销加速方案</h1><div class="sub">目标：{CLEARANCE_TARGET} 清完库存 | 不考虑FBA清货/移除 | 争取盈利</div></div>
    <div class="tab-nav">{tabs}</div>
    {contents}
    <div class="footer"><p>目标月销 = 库存÷3。差距=目标−当前。达标→不用管；广告可追平→上广告；降价能盈利→降价冲量。</p></div>
    </div></body></html>'''

    ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    fn = report_dir() / f'美国站动销-{ts}.html'
    with open(fn,'w',encoding='utf-8') as f: f.write(HTML)
    print(f'Report: {fn}')
    open_report(fn)

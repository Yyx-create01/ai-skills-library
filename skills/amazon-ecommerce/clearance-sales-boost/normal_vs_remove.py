#!/usr/bin/env python3
"""正常卖 vs 清货对比 — 无Outlet/Deal资格的产品"""
import json, openpyxl, os, sys, io, csv as csv_m, re
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from product_config import (
    channel_normal_sales_recovery, channel_fba_liquidation_recovery,
    channel_removal_cost, calc_storage_cost, calc_jp_removal_fee,
)

# Load eligibility from col I
wb = openpyxl.load_workbook('data/日本补货建议-Asin-20260630.xlsx', data_only=True)
ws = wb[wb.sheetnames[0]]
col_i = {}
for r in range(2, ws.max_row + 1):
    sku = str(ws.cell(r,10).value or '').strip()
    val_i = str(ws.cell(r,9).value or '').strip()
    if sku: col_i[sku] = val_i

# Load products
prod_wb = openpyxl.load_workbook('data/日本产品信息.xlsx', data_only=True)
prod_ws = prod_wb[prod_wb.sheetnames[0]]
products = {}
for r in range(2, prod_ws.max_row + 1):
    sku = str(prod_ws.cell(r,1).value or '').strip()
    if not sku: continue
    products[sku] = {
        'name': str(prod_ws.cell(r,2).value or ''),
        'price': float(prod_ws.cell(r,4).value or 0),
        'cost': float(prod_ws.cell(r,5).value or 0),
        'L': float(prod_ws.cell(r,6).value or 20),
        'W': float(prod_ws.cell(r,7).value or 10),
        'H': float(prod_ws.cell(r,8).value or 3),
        'weight_kg': float(prod_ws.cell(r,9).value or 0.2),
        'fba_fee': float(prod_ws.cell(r,10).value or 0),
    }

# Load inventory
inventory = {}
with open('data/日本库龄.csv', 'r', encoding='utf-8-sig') as f:
    for row in csv_m.DictReader(f):
        sku = row.get('sku','').strip()
        if not sku: continue
        inventory[sku] = {
            'stock': int(float(row.get('available',0) or 0)),
            'daily': float(row.get('配送商品数量（过去 30 天）',0) or 0) / 30.0,
            'asin': row.get('asin','').strip(),
            'price_jpy': float(row.get('您的价格',0) or 0),
        }

def get_tag(sku):
    if sku in col_i: return col_i[sku]
    base = re.sub(r'[^A-Z0-9]', '', sku.upper())
    for k, v in col_i.items():
        if re.sub(r'[^A-Z0-9]', '', k.upper()) == base:
            return v
    return '无'

results = {'正常卖更优': [], 'FBA清货更优': [], '移除销毁更优': []}
total_sunk = 0
total_best_loss = 0

for sku, prod in products.items():
    inv = inventory.get(sku, {})
    stock = inv.get('stock', 0)
    if stock <= 0: continue

    tag = get_tag(sku)
    if tag in ('奥特莱斯', 'BD'): continue

    pj = inv.get('price_jpy', 0) or prod['price']
    cj = prod['cost']
    fj = prod['fba_fee']
    vel = inv.get('daily', 0)
    asin = inv.get('asin', '?')
    wt_g = prod['weight_kg'] * 1000
    vol = prod['L'] * prod['W'] * prod['H']

    dims = sorted([prod['L'], prod['W'], prod['H']], reverse=True)
    if wt_g <= 250 and dims[0] <= 25 and dims[1] <= 18 and dims[2] <= 2 and sum(dims) <= 45:
        tier = 'small'
    elif wt_g <= 9000 and dims[0] <= 45 and dims[1] <= 35 and dims[2] <= 20 and sum(dims) <= 100:
        tier = 'standard'
    else:
        tier = 'oversize'

    is_oversize = tier in ('oversize', 'large_oversize')
    storage_rate = 5.676 + (16.762 if tier in ('standard', 'small') else 3.842)
    sunk = cj * stock
    total_sunk += sunk

    # 正常卖 90天
    nat = channel_normal_sales_recovery(pj, fj, stock, vel, days=90)
    nat_sold = nat['units_sold']
    nat_remain = nat['units_unsold']
    storage_90d = calc_storage_cost(vol, storage_rate, 3, stock, nat_remain)
    disposal_fee = calc_jp_removal_fee(wt_g, tier, nat_remain)
    nat_net = nat['net_recovery_jpy'] - storage_90d - disposal_fee
    nat_loss = sunk - nat_net

    # FBA清货
    liq = channel_fba_liquidation_recovery(pj, stock, is_oversize=is_oversize)
    liq_net = liq['net_recovery_jpy']
    liq_loss = sunk - liq_net

    # 移除销毁
    rem = channel_removal_cost(stock, wt_g, tier)
    rem_net = rem['net_recovery_jpy']
    rem_loss = sunk - rem_net

    options = {'正常卖': (nat_net, nat_loss, nat_sold, nat_remain),
               'FBA清货': (liq_net, liq_loss, stock, 0),
               '移除销毁': (rem_net, rem_loss, 0, stock)}
    best = max(options, key=lambda k: options[k][0])

    best_net, best_loss, sold, remain = options[best]
    total_best_loss += best_loss

    entry = {'sku':sku,'asin':asin,'stock':stock,'cost':cj,'price':pj,'vel':vel,
             'nat_net':nat_net,'nat_loss':nat_loss,'nat_sold':nat_sold,'nat_remain':nat_remain,
             'liq_net':liq_net,'liq_loss':liq_loss,
             'rem_net':rem_net,'rem_loss':rem_loss,
             'storage':storage_90d,'disposal':disposal_fee}

    if best == '正常卖':
        results['正常卖更优'].append(entry)
    elif best == 'FBA清货':
        results['FBA清货更优'].append(entry)
    else:
        results['移除销毁更优'].append(entry)

# Print
print('=' * 130)
print('  正常卖 vs 清货对比 — 无Outlet/Deal资格的53个产品')
print('  逻辑: 比较 [正常卖90天+剩余弃置] vs [FBA清货] vs [移除销毁]，选亏损最少的')
print('=' * 130)

for group in ['正常卖更优', 'FBA清货更优', '移除销毁更优']:
    items = results[group]
    if not items: continue
    gsunk = sum(it['cost']*it['stock'] for it in items)
    gloss = sum(it['cost']*it['stock'] - max(it['nat_net'],it['liq_net'],it['rem_net']) for it in items)
    print(f'\n### {group} ({len(items)}个) 总投入 JP{gsunk:,.0f}  总亏损 JP{gloss:,.0f} ###')

    if group == '正常卖更优':
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"90天售":>6} {"剩余":>5} {"→正常卖":>10} {"FBA清货":>10} {"移除":>10}  {"仓储+弃置":>9}')
        print(f'  {"-"*115}')
        for it in sorted(items, key=lambda x: x['cost']*x['stock'], reverse=True):
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.1f} {it["nat_sold"]:>5}件 {it["nat_remain"]:>4}件 >JP{it["nat_net"]:>9,.0f}  JP{it["liq_net"]:>9,.0f}  JP{it["rem_net"]:>9,.0f}  JP{it["storage"]+it["disposal"]:>8,.0f}')
    elif group == 'FBA清货更优':
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"正常卖":>10} {"→FBA清货":>10} {"移除":>10}')
        print(f'  {"-"*85}')
        for it in sorted(items, key=lambda x: x['cost']*x['stock'], reverse=True):
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.1f}  JP{it["nat_net"]:>9,.0f} >JP{it["liq_net"]:>9,.0f}  JP{it["rem_net"]:>9,.0f}')
    else:
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"正常卖":>10} {"FBA清货":>10} {"→移除":>10}')
        print(f'  {"-"*85}')
        for it in sorted(items, key=lambda x: x['cost']*x['stock'], reverse=True):
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.1f}  JP{it["nat_net"]:>9,.0f}  JP{it["liq_net"]:>9,.0f} >JP{it["rem_net"]:>9,.0f}')

print(f'\n{"="*130}')
print(f'  汇总: 总投入 JP{total_sunk:,.0f} | 最优总亏损 JP{total_best_loss:,.0f}')
for g in ['正常卖更优', 'FBA清货更优', '移除销毁更优']:
    if results[g]:
        gs = sum(it['cost']*it['stock'] - max(it['nat_net'],it['liq_net'],it['rem_net']) for it in results[g])
        print(f'  {g}: {len(results[g])}个  亏损 JP{gs:,.0f}')

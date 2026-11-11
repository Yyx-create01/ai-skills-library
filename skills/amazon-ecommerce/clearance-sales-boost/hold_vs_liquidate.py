#!/usr/bin/env python3
"""清货决策: 售价已保本/亏损 + 降价无效 + LTSF累积 → 继续扛 vs 立即清货"""
import json, openpyxl, os, sys, io, csv as csv_m, re, math
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from product_config import (
    channel_fba_liquidation_recovery, channel_removal_cost,
    calc_storage_cost, calc_jp_removal_fee,
    channel_normal_sales_recovery,
)

# Load products + inventory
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
            'sold_7d': int(float(row.get('配送商品数量（过去 7 天）',0) or 0)),
            'sold_30d': int(float(row.get('配送商品数量（过去 30 天）',0) or 0)),
            'age_0_90': int(float(row.get('库龄 0-90 天',0) or 0)),
            'age_91_180': int(float(row.get('库龄 91-180 天',0) or 0)),
            'age_181_270': int(float(row.get('库龄 181-270 天',0) or 0)),
            'age_271_365': int(float(row.get('库龄 271-365 天',0) or 0)),
            'age_365_plus': int(float(row.get('库龄 365 天以上',0) or 0)),
        }

print('=' * 130)
print('  清货决策分析: 继续扛(付LTSF) vs 立即FBA清货 vs 移除销毁')
print('  前提: 售价已保本/亏损 + 降价对动销无效 + LTSF超龄附加费持续累积')
print('=' * 130)

results = {'hold': [], 'liquidate': [], 'remove': []}
total_inventory_value = 0

for sku, prod in products.items():
    inv = inventory.get(sku, {})
    stock = inv.get('stock', 0)
    if stock <= 0: continue

    pj = inv.get('price_jpy', 0) or prod['price']
    cj = prod['cost']
    fj = prod['fba_fee']
    vel = inv.get('daily', 0)
    asin = inv.get('asin', '?')
    wt_g = prod['weight_kg'] * 1000
    vol = prod['L'] * prod['W'] * prod['H']

    # Size tier
    dims = sorted([prod['L'], prod['W'], prod['H']], reverse=True)
    if wt_g <= 250 and dims[0] <= 25 and dims[1] <= 18 and dims[2] <= 2 and sum(dims) <= 45:
        tier = 'small'
    elif wt_g <= 9000 and dims[0] <= 45 and dims[1] <= 35 and dims[2] <= 20 and sum(dims) <= 100:
        tier = 'standard'
    else:
        tier = 'oversize'

    is_oversize = tier in ('oversize', 'large_oversize')

    # Base storage rate
    base_storage = 5.676 if not is_oversize else 3.278  # per 1000cm3/month

    # Aged inventory surcharge - use actual age distribution
    age_365 = inv.get('age_365_plus', 0)
    age_271 = inv.get('age_271_365', 0)
    age_181 = inv.get('age_181_270', 0)
    age_91 = inv.get('age_91_180', 0)
    age_0 = inv.get('age_0_90', 0)

    # LTSF surcharge rates
    if is_oversize:
        surcharge_rates = {0: 0, 91: 0.316, 181: 1.023, 271: 1.023, 365: 3.842}
    else:
        surcharge_rates = {0: 0, 91: 1.462, 181: 3.997, 271: 3.997, 365: 16.762}

    # Weighted average surcharge per unit per month
    total_aged = age_365 + age_271 + age_181 + age_91 + age_0
    if total_aged > 0 and total_aged > 0:
        weighted_surcharge = (
            age_365 * surcharge_rates[365] +
            age_271 * surcharge_rates[271] +
            age_181 * surcharge_rates[181] +
            age_91 * surcharge_rates[91] +
            age_0 * surcharge_rates[0]
        ) / total_aged
    else:
        weighted_surcharge = surcharge_rates[365]  # assume worst

    total_storage_rate = base_storage + weighted_surcharge
    storage_per_unit_month = (vol / 1000) * total_storage_rate

    inventory_value = cj * stock
    total_inventory_value += inventory_value

    # Monthly storage cost for all stock
    monthly_storage = storage_per_unit_month * stock

    # Annual storage cost (12 months of holding)
    annual_storage = monthly_storage * 12

    # --- Channel 1: 继续扛 (Hold) ---
    # Sell at current velocity, pay storage + LTSF for remaining time
    # At breakeven/below-cost pricing, each sale's net contribution is ~0 or negative
    # So the real cost of holding = storage fees on unsold inventory
    months_to_sellout = stock / vel if vel > 0 else float('inf')

    if vel > 0:
        # Natural sales over next 12 months
        annual_sales = min(vel * 365, stock)
        remain_after_year = stock - annual_sales

        # Revenue contribution (assuming breakeven, net per sale ≈ price*0.85 - fj - cost_per_unit ≈ 0)
        # Just storage cost over the sellout period
        avg_stock = (stock + remain_after_year) / 2
        storage_over_period = (vol / 1000) * total_storage_rate * min(12, months_to_sellout) * avg_stock
        disposal_remain = calc_jp_removal_fee(wt_g, tier, remain_after_year)

        hold_net = -storage_over_period - disposal_remain
        hold_sold = annual_sales
        hold_remain = remain_after_year
        hold_months = min(12, months_to_sellout)
    else:
        # Zero velocity - infinite hold = infinite storage fees
        # Model: 6 more months of storage then forced to liquidate
        storage_6m = monthly_storage * 6
        disposal_all = calc_jp_removal_fee(wt_g, tier, stock)
        hold_net = -storage_6m - disposal_all
        hold_sold = 0
        hold_remain = stock
        hold_months = 6

    # --- Channel 2: FBA清货 (immediate) ---
    liq = channel_fba_liquidation_recovery(pj, stock, is_oversize=is_oversize)
    liq_net = liq['net_recovery_jpy']

    # --- Channel 3: 移除销毁 (immediate) ---
    rem = channel_removal_cost(stock, wt_g, tier)
    rem_net = rem['net_recovery_jpy']

    # Decision: highest net recovery
    options = {'继续扛': hold_net, 'FBA清货': liq_net, '移除销毁': rem_net}
    best = max(options, key=options.get)

    entry = {
        'sku': sku, 'asin': asin, 'stock': stock,
        'cost': cj, 'price': pj, 'vel': vel,
        'monthly_storage': monthly_storage,
        'aged_365': age_365, 'aged_total': total_aged,
        'hold_net': hold_net, 'hold_sold': hold_sold, 'hold_remain': hold_remain, 'hold_months': hold_months,
        'liq_net': liq_net,
        'rem_net': rem_net,
        'storage_rate': total_storage_rate,
    }

    if best == '继续扛':
        results['hold'].append(entry)
    elif best == 'FBA清货':
        results['liquidate'].append(entry)
    else:
        results['remove'].append(entry)

# Print results
for group, label in [('liquidate','[建议] FBA清货 — 立即提交'), ('hold','[建议] 继续扛 — 设Coupon慢慢卖'), ('remove','[建议] 移除销毁')]:
    items = results[group]
    if not items: continue

    tv = sum(it['cost'] * it['stock'] for it in items)
    tl = sum(it['cost'] * it['stock'] - max(it['hold_net'], it['liq_net'], it['rem_net']) for it in items)

    print(f'\n### {label} ({len(items)}个) 库存成本 JP{tv:,.0f} ###')

    if group == 'liquidate':
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"月仓储":>8} {"继续扛":>10} {"→FBA清货":>10} {"移除":>10}  {"365+":>5}  {"决策原因"}')
        print(f'  {"-"*120}')
        for it in sorted(items, key=lambda x: x['monthly_storage'] * x['stock'], reverse=True):
            reason = f'月仓租JP{it["monthly_storage"]:,.0f} > 清货回收JP{it["liq_net"]:,.0f}' if it['monthly_storage'] > abs(it['liq_net']) else f'日销{it["vel"]:.2f}太慢 扛不起'
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.2f} JP{it["monthly_storage"]:>7,.0f}  JP{it["hold_net"]:>9,.0f} >JP{it["liq_net"]:>9,.0f}  JP{it["rem_net"]:>9,.0f}  {it["aged_365"]:>4}件  {reason}')

    elif group == 'hold':
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"→继续扛":>10} {"FBA清货":>10} {"移除":>10}  {"年售出":>6}  {"卖光需":>6}')
        print(f'  {"-"*105}')
        for it in sorted(items, key=lambda x: x['cost'] * x['stock'], reverse=True):
            sellout = f'{it["stock"]/it["vel"]:.0f}月' if it['vel'] > 0 else '永远'
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.2f} >JP{it["hold_net"]:>9,.0f}  JP{it["liq_net"]:>9,.0f}  JP{it["rem_net"]:>9,.0f}  {it["hold_sold"]:>4}件  {sellout:>6}')

    else:
        print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"售价":>7} {"日销":>5} {"继续扛":>10} {"FBA清货":>10} {"→移除":>10}')
        print(f'  {"-"*85}')
        for it in sorted(items, key=lambda x: x['cost'] * x['stock'], reverse=True):
            print(f'  {it["sku"]:<14} {it["stock"]:>5} JP{it["cost"]:>5,.0f} JP{it["price"]:>5,.0f} {it["vel"]:>4.2f}  JP{it["hold_net"]:>9,.0f}  JP{it["liq_net"]:>9,.0f} >JP{it["rem_net"]:>9,.0f}')

# Summary
total_cost = sum(it['cost'] * it['stock'] for items in results.values() for it in items)
print(f'\n{"="*130}')
print(f'  总库存成本: JP{total_cost:,.0f}')
for g, label in [('liquidate','FBA清货'), ('hold','继续扛'), ('remove','移除')]:
    items = results[g]
    if items:
        tv = sum(it['cost'] * it['stock'] for it in items)
        losses = sum(it['cost'] * it['stock'] - max(it['hold_net'], it['liq_net'], it['rem_net']) for it in items)
        print(f'  {label}: {len(items)}个  库存值 JP{tv:,.0f}  最优亏损 JP{losses:,.0f}')

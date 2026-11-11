#!/usr/bin/env python3
"""
All products: every channel, actual loss (JPY).
Decision: Outlet(if eligible) > Deal > Coupon+Ads > 正常卖 > FBA清货 > 移除销毁
All calculations in JPY — single source of truth via product_config shared formulas.
"""
import json, sys, io, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
from product_config import (
    calc_jp_removal_fee, calc_storage_cost,
    channel_outlet_recovery, channel_deal_recovery,
    channel_coupon_ads_recovery, channel_normal_sales_recovery,
    channel_fba_liquidation_recovery, channel_removal_cost,
    SELL_THROUGH_CAPS,
)

with open('output/channel_analysis.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Sort: by decision group then by inventory value
def sort_key(p):
    outlet = p.get('outlet_eligible', False)
    vel = p.get('daily_velocity', 0)
    inv = p.get('fba_total', 0)
    # Outlet first, then by inventory value
    return (0 if outlet else 1, -inv)

data.sort(key=sort_key)

ch_names = ['Outlet', 'Deal秒杀', 'Coupon+广告', '正常卖', 'FBA清货', '移除销毁']
total_sunk_all = 0
total_best_loss = 0
group_counts = {'Outlet': 0, 'Deal秒杀': 0, 'Coupon+广告': 0, '正常卖': 0, '移除/FBA': 0}
group_losses = {'Outlet': 0, 'Deal秒杀': 0, 'Coupon+广告': 0, '正常卖': 0, '移除/FBA': 0}

print("=" * 140)
print("  日本站清货全通道亏损对比 (JPY)")
print("  决策: Outlet > Deal秒杀 > Coupon+广告 > 正常卖 > FBA清货/移除销毁")
print("=" * 140)

for idx, p in enumerate(data):
    inv = p.get('fba_total', 0)
    if inv <= 0: continue
    # All values now in JPY — no conversion needed
    pj = p.get('selling_price_jpy', 0) or p.get('current_price', 0)
    cj = p.get('landed_cost_jpy', 0) or p.get('landed_cost_per_unit', 0)
    fj = p.get('fba_fee_jpy', 0) or p.get('fba_fee_per_unit', 0)
    sunk = cj * inv
    total_sunk_all += sunk
    vel = p.get('daily_velocity', 0)
    outlet_ok = p.get('outlet_eligible', False)
    wt = p.get('weight_grams', 200)
    tier = p.get('size_tier', 'standard')
    L, W, H = p.get('length_cm', 20), p.get('width_cm', 10), p.get('height_cm', 3)
    vol = L * W * H
    storage_rate = 5.676 + (16.762 if tier in ('standard', 'small') else 3.842)
    asin = p['asin']
    sku = p.get('sku', '?')
    name = (p.get('product_name_cn', '') or p.get('product_name', ''))[:50]

    is_oversize = tier in ('oversize', 'large_oversize')
    channels = {}

    # 1. Outlet (only if eligible)
    if outlet_ok:
        op = p.get('outlet_price_jpy', 0)
        result = channel_outlet_recovery(pj, fj, inv, outlet_price_jpy=op)
        net = result['net_recovery_jpy']
        channels['Outlet'] = {'loss': sunk - net, 'net': net, 'd': f'卖JP{op:,.0f}', 'sold': result['units_sold']}

    # 2. Deal秒杀 (20% off, 7 days)
    deal_result = channel_deal_recovery(pj, fj, inv)
    deal_net = deal_result['net_recovery_jpy']
    channels['Deal秒杀'] = {'loss': sunk - deal_net, 'net': deal_net, 'd': f'卖JP{deal_result["deal_price_jpy"]:,.0f}', 'sold': deal_result['units_sold']}

    # 3. Coupon + 小额广告 (日JP500 x 90天, 20% off)
    ca_result = channel_coupon_ads_recovery(pj, fj, inv, vel)
    ca_net = ca_result['net_recovery_jpy']
    channels['Coupon+广告'] = {'loss': sunk - ca_net, 'net': ca_net, 'd': f'广告JP{ca_result["ad_budget_jpy"]:,.0f}卖{ca_result["units_sold"]:.0f}件', 'sold': ca_result['units_sold']}

    # 4. 正常卖 (90 days)
    nat_result = channel_normal_sales_recovery(pj, fj, inv, vel, days=90)
    ns = nat_result['units_sold']
    storage_90d = calc_storage_cost(vol, storage_rate, 3, inv, nat_result['units_unsold'])
    nat_net = nat_result['net_recovery_jpy'] - storage_90d
    channels['正常卖'] = {'loss': sunk - nat_net, 'net': nat_net, 'd': f'仓租JP{storage_90d:,.0f}卖{ns:.0f}件', 'sold': ns}

    # 5. FBA清货
    liq_result = channel_fba_liquidation_recovery(pj, inv, is_oversize=is_oversize)
    liq_net = liq_result['net_recovery_jpy']
    channels['FBA清货'] = {'loss': sunk - liq_net, 'net': liq_net, 'd': f'回收JP{liq_net:,.0f}'}

    # 6. 移除销毁
    rem_result = channel_removal_cost(inv, wt, tier)
    rf = rem_result['removal_fee_jpy']
    channels['移除销毁'] = {'loss': sunk + rf, 'net': -rf, 'd': f'弃置费JP{rf:,.0f}'}

    # Determine best channel: Outlet > Deal > Coupon+Ads > 正常卖 > FBA清货/移除
    decision_order = ['Outlet', 'Deal秒杀', 'Coupon+广告', '正常卖', 'FBA清货', '移除销毁']
    best = None
    for ch in decision_order:
        if ch in channels:
            best = ch
            break
    if best is None:
        best = min(channels, key=lambda k: channels[k]['loss'])

    # Map best to group
    if best == 'Outlet':
        group = 'Outlet'
    elif best == 'Deal秒杀':
        group = 'Deal秒杀'
    elif best == 'Coupon+广告':
        group = 'Coupon+广告'
    elif best in ('正常卖',):
        group = '正常卖'
    else:
        group = '移除/FBA'

    group_counts[group] += 1
    best_loss = channels[best]['loss']
    group_losses[group] += best_loss
    total_best_loss += best_loss

    # Print header every 20 products
    if idx % 20 == 0:
        print(f"\n{'ASIN':<15} {'SKU':<13} {'库存':>4} {'成本':>7} {'售价':>7} {'日销':>4} {'Outlet':>12} {'Deal秒杀':>12} {'Coupon+广告':>12} {'正常卖':>12} {'FBA清货':>12} {'移除销毁':>12}")
        print("-" * 155)

    outlet_str = f"JP{channels['Outlet']['loss']:>10,.0f}" if 'Outlet' in channels else "     —"
    deal_str = f"JP{channels['Deal秒杀']['loss']:>10,.0f}" if 'Deal秒杀' in channels else "     —"
    ca_str = f"JP{channels['Coupon+广告']['loss']:>10,.0f}"
    nat_str = f"JP{channels['正常卖']['loss']:>10,.0f}"
    liq_str = f"JP{channels['FBA清货']['loss']:>10,.0f}"
    rem_str = f"JP{channels['移除销毁']['loss']:>10,.0f}"

    # Mark best with →
    marker = {k: '→' if k == best else ' ' for k in channels}
    outlet_str = (marker.get('Outlet', ' ') + outlet_str).lstrip() if 'Outlet' in channels else "     —"
    deal_str = marker.get('Deal秒杀', ' ') + deal_str
    ca_str = marker.get('Coupon+广告', ' ') + ca_str
    nat_str = marker.get('正常卖', ' ') + nat_str
    liq_str = marker.get('FBA清货', ' ') + liq_str
    rem_str = marker.get('移除销毁', ' ') + rem_str

    tag = " [Outlet]" if outlet_ok else ""
    print(f"{asin:<15} {sku:<13} {inv:>4} JP{cj:>6,.0f} JP{pj:>6,.0f} {vel:>4.1f} {outlet_str:>13} {deal_str:>14} {ca_str:>14} {nat_str:>14} {liq_str:>14} {rem_str:>14}{tag}")

# ======================
print(f"\n{'='*140}")
print(f"  汇总 | 总投入 JP{total_sunk_all:>12,.0f} | 最优总亏损 JP{total_best_loss:>12,.0f} | 回收率 {(1-total_best_loss/total_sunk_all)*100:.1f}%")
print(f"{'='*140}")
for g in ['Outlet', 'Deal秒杀', 'Coupon+广告', '正常卖', '移除/FBA']:
    if group_counts[g] > 0:
        sign = '+' if group_losses[g] < 0 else '-'
        print(f"  {g:<12} {group_counts[g]:>3}个  总亏损 JP{group_losses[g]:>12,.0f}")

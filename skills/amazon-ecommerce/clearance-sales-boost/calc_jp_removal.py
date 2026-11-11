#!/usr/bin/env python3
"""Show JP removal fee estimates for top products."""
import json, sys, io, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import calc_jp_removal_fee, estimate_weight_from_product

with open('output/parsed_inventory.json', 'r', encoding='utf-8') as f:
    inv = json.load(f)

print('=== JP Removal Fee Estimates (Top 15 by inventory risk) ===')
hdr = f"{'ASIN':<15} {'SKU':<12} {'Inv':>5} {'Wt(g)':>6} {'Fee/u':>7} {'TotFee':>10} {'InvVal':>10} {'%':>6}"
print(hdr)
print('-' * 80)

sorted_by_val = sorted(inv, key=lambda r: r.get('inventory_value_at_risk', 0), reverse=True)
for r in sorted_by_val[:15]:
    asin = r['asin']
    sku = r.get('sku', '?')
    qty = r.get('fba_total', 0)
    weight = estimate_weight_from_product(r)
    fee_jpy_per = calc_jp_removal_fee(weight, 'standard', 1)
    fee_jpy_total = fee_jpy_per * qty
    inv_val = r.get('inventory_value_at_risk', 0)
    pct = fee_jpy_total / inv_val * 100 if inv_val > 0 else 0

    print(f"{asin:<15} {sku:<12} {qty:>5} {weight:>5}  JP{fee_jpy_per:>5.0f} JP{fee_jpy_total:>9,.0f} "
          f"¥{inv_val:>9,.0f} {pct:>5.1f}%")

print()
total_removal_cost_jpy = 0
total_inv_value = 0
for r in inv:
    w = estimate_weight_from_product(r)
    fee = calc_jp_removal_fee(w, 'standard', 1)
    qty = r.get('fba_total', 0)
    total_removal_cost_jpy += fee * qty
    total_inv_value += r.get('inventory_value_at_risk', 0)

print(f'Total removal cost (all {len(inv)}): JP{total_removal_cost_jpy:,.0f}')
print(f'Total inventory cost basis: JP{total_inv_value:,.0f}')
if total_inv_value > 0:
    print(f'Removal as % of cost basis: {total_removal_cost_jpy / total_inv_value * 100:.1f}%')

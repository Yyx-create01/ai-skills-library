#!/usr/bin/env python3
"""Full financial analysis on ALL keywords — not just flagged ones."""
import csv, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from product_config import PRODUCT, DATA_KW_CSV

STOP_LOSS = PRODUCT['stop_loss']
ACOS_RED = PRODUCT['margin']
ACOS_YELLOW = PRODUCT['margin'] * 1.5

rows = []
with open(DATA_KW_CSV, encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        term = row.get('用户搜索词', '').strip()
        if not term or term == '--':
            continue
        try:
            clicks = int(float(row.get('点击', 0)))
            spend = float(row.get('花费', 0))
            orders = int(float(row.get('广告订单', 0)))
            sales = float(row.get('广告销售额', 0))
        except:
            clicks = spend = orders = sales = 0
        rows.append({'term': term, 'clicks': clicks, 'spend': spend, 'orders': orders, 'sales': sales})

rows.sort(key=lambda x: x['spend'], reverse=True)

print(f'Total keywords: {len(rows)}')
print(f'Stop loss: ${STOP_LOSS:.2f}, ACoS red: {ACOS_RED*100:.1f}%, ACoS yellow: {ACOS_YELLOW*100:.1f}%')
print()

# Rule 1: Zero orders + spend >= STOP_LOSS
rule1 = [r for r in rows if r['orders'] == 0 and r['spend'] >= STOP_LOSS]
print(f'=== Rule 1: Zero orders + spend >= ${STOP_LOSS:.2f} ===')
print(f'Count: {len(rule1)}, Wasted: ${sum(r["spend"] for r in rule1):.2f}')
for r in sorted(rule1, key=lambda x: x['spend'], reverse=True):
    print(f'  {r["term"][:50]:<50} spend=${r["spend"]:>8.2f}  clicks={r["clicks"]:>5}')

print()

# Rule 2: Zero orders + spend < STOP_LOSS + clicks >= 20
rule2 = [r for r in rows if r['orders'] == 0 and r['spend'] < STOP_LOSS and r['clicks'] >= 20]
print(f'=== Rule 2: Zero orders + spend < ${STOP_LOSS:.2f} + clicks >= 20 ===')
print(f'Count: {len(rule2)}, Wasted: ${sum(r["spend"] for r in rule2):.2f}')
for r in sorted(rule2, key=lambda x: x['spend'], reverse=True):
    print(f'  {r["term"][:50]:<50} spend=${r["spend"]:>8.2f}  clicks={r["clicks"]:>5}')

print()

# Rule 3: Has orders + ACoS > RED + spend >= STOP_LOSS
rule3 = []
for r in rows:
    if r['orders'] > 0 and r['sales'] > 0 and r['spend'] >= STOP_LOSS:
        acos = r['spend'] / r['sales']
        if acos > ACOS_RED:
            rule3.append({**r, 'acos': acos})
print(f'=== Rule 3: Orders>0 + ACoS > {ACOS_RED*100:.1f}% + spend >= ${STOP_LOSS:.2f} ===')
print(f'Count: {len(rule3)}, Spend: ${sum(r["spend"] for r in rule3):.2f}')
for r in sorted(rule3, key=lambda x: x['acos'], reverse=True):
    print(f'  {r["term"][:50]:<50} spend=${r["spend"]:>8.2f}  orders={r["orders"]:>4}  sales=${r["sales"]:>8.2f}  ACoS={r["acos"]*100:.1f}%')

print()

# Top 30 by spend
print(f'=== Top 30 Keywords by Spend ===')
for r in rows[:30]:
    acos_str = f'{r["spend"]/r["sales"]*100:.1f}%' if r['sales'] > 0 else 'N/A'
    print(f'  {r["term"][:50]:<50} spend=${r["spend"]:>8.2f}  orders={r["orders"]:>4}  ACoS={acos_str}')

# Summary
total_wasted = sum(r['spend'] for r in rows if r['orders'] == 0)
total_spend = sum(r['spend'] for r in rows)
print(f'\n=== WASTE SUMMARY ===')
print(f'Total spend: ${total_spend:.2f}')
print(f'Zero-order spend: ${total_wasted:.2f} ({total_wasted/total_spend*100:.1f}%)')
print(f'Zero-order keywords: {sum(1 for r in rows if r["orders"] == 0)} / {len(rows)}')
print(f'Converting keywords: {sum(1 for r in rows if r["orders"] > 0)}')

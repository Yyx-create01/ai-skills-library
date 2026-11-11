#!/usr/bin/env python3
"""Check if any keywords were missed by the AI filter."""
import csv, sys, io, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.path.insert(0, '.')
from product_config import PRODUCT, DATA_KW_CSV

STOP_LOSS = PRODUCT['stop_loss']

with open('output/ai_filter_results.json', encoding='utf-8') as f:
    ai_results = json.load(f)

flagged_terms = set()
for item in ai_results['flagged_items']:
    flagged_terms.add(item['search_term'].lower().strip())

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
            continue
        rows.append({'term': term, 'clicks': clicks, 'spend': spend, 'orders': orders, 'sales': sales})

missed_rule1 = [r for r in rows if r['orders'] == 0 and r['spend'] >= STOP_LOSS and r['term'].lower() not in flagged_terms]

print('=== Keywords missed by AI filter (Rule 1: zero orders + spend >= stop loss) ===')
print('Count:', len(missed_rule1))
for r in sorted(missed_rule1, key=lambda x: x['spend'], reverse=True):
    print(f'  {r["term"][:55]:<55} spend=${r["spend"]:>8.2f}  clicks={r["clicks"]:>5}')

print()
print('If count is 0: AI filter correctly caught all Rule-1-worthy keywords.')
print('If count > 0: these keywords were MISSED by the rule screening — needs investigation.')

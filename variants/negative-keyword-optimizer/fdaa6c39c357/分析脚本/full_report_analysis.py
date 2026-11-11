import openpyxl
from collections import defaultdict

def parse_num(val):
    if val is None: return 0.0
    if isinstance(val, (int, float)): return float(val)
    s = str(val).replace(',', '').replace('%', '').replace('$', '').strip()
    try: return float(s)
    except: return 0.0

wb = openpyxl.load_workbook(r'c:\Users\Administrator\Desktop\haisstronica-US-US-SP搜索词-按词-0611-0610-汇总-923617905408860160.xlsx')
ws = wb.active

# Read summary row
summary = list(ws.iter_rows(min_row=2, max_row=2, values_only=True))[0]
total_orders_all = parse_num(summary[25])
total_spend_all = parse_num(summary[19])
total_sales_all = parse_num(summary[21])
total_impr_all = parse_num(summary[14])
total_clicks_all = parse_num(summary[15])

parsed = []
for row in ws.iter_rows(min_row=3, values_only=True):
    keyword = str(row[10] or '').strip()
    if not keyword or keyword == '--':
        continue
    impressions = parse_num(row[14])
    clicks = parse_num(row[15])
    spend = parse_num(row[19])
    sales = parse_num(row[21])
    orders = parse_num(row[25])
    cpa = parse_num(row[27])
    match_type = str(row[5] or '').strip()
    campaign = str(row[1] or '').strip()
    targeting = str(row[3] or '').strip()

    has_orders = orders > 0
    has_spend_no_orders = spend > 0 and orders == 0
    zero_impr = impressions == 0

    parsed.append({
        'keyword': keyword, 'campaign': campaign, 'targeting': targeting,
        'match_type': match_type, 'impressions': impressions, 'clicks': clicks,
        'spend': spend, 'sales': sales, 'orders': orders, 'cpa': cpa,
        'has_orders': has_orders, 'has_spend_no_orders': has_spend_no_orders,
        'zero_impr': zero_impr,
    })

converting = [r for r in parsed if r['has_orders']]
non_converting = [r for r in parsed if not r['has_orders']]
wasted = [r for r in parsed if r['has_spend_no_orders']]
zero_impr_terms = [r for r in parsed if r['zero_impr']]

print(f'Total search terms: {len(parsed)}')
print(f'Summary check - Spend: ${total_spend_all:,.2f}, Orders: {total_orders_all:.0f}, Sales: ${total_sales_all:,.2f}')
print(f'Summary check - Impr: {total_impr_all:,.0f}, Clicks: {total_clicks_all:,.0f}')

print(f'\n{"="*65}')
print(f'OVERALL PERFORMANCE')
print(f'{"="*65}')
print(f'Search Terms:           {len(parsed)}')
print(f'Converting terms:       {len(converting)} ({len(converting)/len(parsed)*100:.1f}%)')
print(f'Non-converting:         {len(non_converting)} ({len(non_converting)/len(parsed)*100:.1f}%)')

conv_spend = sum(r['spend'] for r in converting)
conv_sales = sum(r['sales'] for r in converting)
conv_orders = sum(r['orders'] for r in converting)
wasted_spend = sum(r['spend'] for r in wasted)

print(f'\nConverting terms:')
print(f'  Orders: {conv_orders:.0f}, Sales: ${conv_sales:,.2f}, Spend: ${conv_spend:,.2f}')
print(f'  CPA: ${conv_spend/conv_orders:.2f}' if conv_orders > 0 else '')
print(f'  ACoS: {conv_spend/conv_sales*100:.2f}%' if conv_sales > 0 else '')

print(f'\nNon-converting (wasted):')
print(f'  Terms with spend+no orders: {len(wasted)}')
print(f'  Wasted spend: ${wasted_spend:,.2f} ({wasted_spend/total_spend_all*100:.1f}% of total spend)')
print(f'  Wasted clicks: {sum(r["clicks"] for r in wasted):.0f}')
print(f'  Wasted impr: {sum(r["impressions"] for r in wasted):,.0f}')

print(f'\nZero impression terms: {len(zero_impr_terms)}')
zis = sum(r['spend'] for r in zero_impr_terms)
print(f'  Their spend: ${zis:.2f}')

# BY MATCH TYPE
print(f'\n{"="*65}')
print(f'BY MATCH TYPE')
print(f'{"="*65}')
mt_stats = defaultdict(lambda: {'t': 0, 'c': 0, 'impr': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0})
for r in parsed:
    mt = r['match_type'] if r['match_type'] else 'auto'
    mt_stats[mt]['t'] += 1
    mt_stats[mt]['impr'] += r['impressions']
    mt_stats[mt]['clicks'] += r['clicks']
    mt_stats[mt]['spend'] += r['spend']
    mt_stats[mt]['sales'] += r['sales']
    mt_stats[mt]['orders'] += r['orders']
    if r['has_orders']: mt_stats[mt]['c'] += 1

for mt in sorted(mt_stats.keys()):
    s = mt_stats[mt]
    cpa = s['spend']/s['orders'] if s['orders'] > 0 else 0
    acos = s['spend']/s['sales']*100 if s['sales'] > 0 else 0
    cvr = s['orders']/s['clicks']*100 if s['clicks'] > 0 else 0
    conv_rate = s['c']/s['t']*100 if s['t'] > 0 else 0
    print(f'\n  [{mt}]')
    print(f'    Terms: {s["t"]} | Conv: {s["c"]} ({conv_rate:.1f}%)')
    print(f'    Impr: {s["impr"]:,.0f} | Clicks: {s["clicks"]:,.0f}')
    print(f'    Spend: ${s["spend"]:,.2f} | Sales: ${s["sales"]:,.2f}')
    print(f'    Orders: {s["orders"]:.0f} | CPA: ${cpa:.2f} | ACoS: {acos:.1f}% | CVR: {cvr:.1f}%')

# PATTERN ANALYSIS - ALL terms including wasted
print(f'\n{"="*65}')
print(f'KEYWORD PATTERN MATRIX (ALL TERMS)')
print(f'{"="*65}')
patterns = {
    '品牌-haisstronica': ['haisstronica'],
    '颜色-blue': ['blue'],
    '颜色-yellow': ['yellow'],
    '颜色-red': ['red'],
    '颜色-pink': ['pink'],
    '性别-female': ['female'],
    '性别-male': ['male'],
    '绝缘-insulated': ['insulated'],
    '绝缘-fully insulated': ['fully insulated'],
    '绝缘-non insulated': ['non insulated'],
    '绝缘-nylon': ['nylon'],
    '绝缘-heat shrink': ['heat shrink', 'heat-shrink'],
    '防水-waterproof': ['water proof', 'waterproof'],
    '场景-marine': ['marine'],
    '场景-automotive': ['automotive', 'car ', 'vehicle'],
    '场景-speaker': ['speaker', 'audio'],
    '尺寸-1/4"': ['1/4', '.250', '6.3mm'],
    '尺寸-3/16"': ['3/16', '.200'],
    '线径-10AWG': ['10 awg', '10awg', '10 gauge', '10ga', '12-10', '10-12', '#10'],
    '线径-12AWG': ['12 awg', '12awg', '12 gauge', '#12'],
    '线径-14AWG': ['14 awg', '14awg', '14 gauge', '16-14', '14-16'],
    '线径-16AWG': ['16 awg', '16awg', '16 gauge', '16ga', '22-16', '16-22'],
    '套装-kit': ['kit'],
    '快速-quick': ['quick'],
    '混搜-butt': ['butt'],
    '混搜-fork': ['fork'],
    '混搜-plug': ['plug'],
    '混搜-blade': ['blade'],
    '拼写错误': ['space connector', 'space insulated', 'mail and female', 'staycon', 'wire spades'],
}

print(f'\n{"Pattern":<28} {"Terms":>5} {"Conv":>5} {"Conv%":>7} {"Orders":>6} {"Spend":>9} {"Wasted":>9} {"Sales":>9} {"CPA":>7} {"ACoS":>6}')
print('-' * 110)
for pname, keywords in patterns.items():
    matched = [r for r in parsed if any(k in r['keyword'].lower() for k in keywords)]
    if not matched: continue
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    ws_sum = sum(r['spend'] for r in matched if r['has_spend_no_orders'])
    cpa = s/o if o > 0 else 0
    acos = s/sa*100 if sa > 0 else 0
    conv = len([r for r in matched if r['has_orders']])
    conv_pct = conv/len(matched)*100
    print(f'{pname:<28} {len(matched):>5} {conv:>5} {conv_pct:>6.1f}% {o:>6.0f} ${s:>8.2f} ${ws_sum:>8.2f} ${sa:>8.2f} ${cpa:>6.2f} {acos:>5.1f}%')

# SPADE vs NON-SPADE
print(f'\n{"="*65}')
print(f'SPADE vs NON-SPADE DEEP DIVE')
print(f'{"="*65}')
for label, filter_fn in [
    ('Contains "spade"', lambda kw: 'spade' in kw),
    ('No "spade"', lambda kw: 'spade' not in kw),
]:
    matched = [r for r in parsed if filter_fn(r['keyword'].lower())]
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    ws_sum = sum(r['spend'] for r in matched if r['has_spend_no_orders'])
    cl = sum(r['clicks'] for r in matched)
    conv = len([r for r in matched if r['has_orders']])
    cpa = s/o if o > 0 else 0
    acos = s/sa*100 if sa > 0 else 0
    cvr = o/cl*100 if cl > 0 else 0
    print(f'\n  {label}: {len(matched)} terms, {conv} converting ({conv/len(matched)*100:.1f}%)')
    print(f'    Orders: {o:.0f} | Sales: ${sa:,.2f} | Spend: ${s:,.2f}')
    print(f'    Wasted: ${ws_sum:,.2f} | CPA: ${cpa:.2f} | ACoS: {acos:.1f}% | CVR: {cvr:.1f}%')

# TOP 30 WASTED SPEND
print(f'\n{"="*65}')
print(f'TOP 30 WASTED SPEND (spend > 0, 0 orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(wasted, key=lambda x: x['spend'], reverse=True)[:30]):
    print(f'{i+1:>2}. [${r["spend"]:.2f}, {r["clicks"]:.0f} clk, {r["impressions"]:.0f} impr, {r["match_type"]}] {r["keyword"]}')

# TOP 30 CONVERTING
print(f'\n{"="*65}')
print(f'TOP 30 CONVERTING (by orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(converting, key=lambda x: x['orders'], reverse=True)[:30]):
    print(f'{i+1:>2}. [{r["orders"]:>3.0f} ord, ${r["cpa"]:.2f} CPA, ${r["sales"]:>8,.2f} sales, {r["match_type"]}] {r["keyword"]}')

# Spend bucket analysis
print(f'\n{"="*65}')
print(f'SPEND CONCENTRATION')
print(f'{"="*65}')
# Sort by spend desc
sorted_by_spend = sorted(parsed, key=lambda x: x['spend'], reverse=True)
for pct in [10, 20, 50, 80]:
    n = int(len(sorted_by_spend) * pct / 100)
    top_terms = sorted_by_spend[:n]
    top_spend = sum(r['spend'] for r in top_terms)
    top_orders = sum(r['orders'] for r in top_terms)
    print(f'  Top {pct}% terms ({n}): Spend ${top_spend:,.2f} ({top_spend/total_spend_all*100:.1f}%), Orders {top_orders:.0f} ({top_orders/total_orders_all*100:.1f}%)')

# Wasted spend by pattern
print(f'\n{"="*65}')
print(f'WASTED SPEND BY KEYWORD CATEGORY')
print(f'{"="*65}')
waste_categories = {
    'Unmodified "wire connectors"': lambda kw: kw.strip().lower() in ['wire connectors', 'wire connector'],
    'Unmodified "spade connectors"': lambda kw: kw.strip().lower() in ['spade connectors', 'spade connector'],
    'Unmodified "terminals"': lambda kw: kw.strip().lower() in ['terminals', 'terminal', 'wire terminals'],
    'Unmodified "quick disconnect"': lambda kw: kw.strip().lower() in ['quick disconnect', 'quick disconnect wire connectors', 'quick connectors'],
    'Contains "ring"': lambda kw: 'ring' in kw.lower(),
    'Contains "ferrule"': lambda kw: 'ferrule' in kw.lower(),
    'Contains "butt"': lambda kw: 'butt' in kw.lower(),
    'Contains "pin"': lambda kw: 'pin' in kw.lower(),
    'Contains "bullet"': lambda kw: 'bullet' in kw.lower(),
    'Contains "flag"': lambda kw: 'flag' in kw.lower(),
    'Contains speaker/audio': lambda kw: any(x in kw.lower() for x in ['speaker', 'audio']),
    'Contains "kit"': lambda kw: 'kit' in kw.lower(),
    'Generic "connectors"': lambda kw: kw.strip().lower() in ['connectors', 'electrical connectors', 'wire connectors kit'],
}
for cat, fn in waste_categories.items():
    matched = [r for r in parsed if fn(r['keyword'])]
    total_s = sum(r['spend'] for r in matched)
    wasted_s = sum(r['spend'] for r in matched if r['has_spend_no_orders'])
    orders = sum(r['orders'] for r in matched)
    print(f'  {cat}: {len(matched)} terms, Spend ${total_s:.2f}, Wasted ${wasted_s:.2f}, Orders {orders:.0f}')

# Keyword word count vs wastage
print(f'\n{"="*65}')
print(f'WORD COUNT vs WASTAGE RATE')
print(f'{"="*65}')
print(f'{"Words":<8} {"Terms":>6} {"Conv%":>7} {"Orders":>6} {"Spend":>9} {"Wasted":>9} {"Waste%":>7}')
print('-' * 60)
len_stats = defaultdict(lambda: {'t': 0, 'c': 0, 'spend': 0, 'wasted': 0, 'orders': 0})
for r in parsed:
    wc = len(r['keyword'].split())
    len_stats[wc]['t'] += 1
    len_stats[wc]['spend'] += r['spend']
    len_stats[wc]['orders'] += r['orders']
    if r['has_orders']: len_stats[wc]['c'] += 1
    if r['has_spend_no_orders']: len_stats[wc]['wasted'] += r['spend']
for wc in sorted(len_stats.keys()):
    s = len_stats[wc]
    conv_pct = s['c']/s['t']*100 if s['t'] > 0 else 0
    waste_pct = s['wasted']/s['spend']*100 if s['spend'] > 0 else 0
    print(f'{wc:<8} {s["t"]:>6} {conv_pct:>6.1f}% {s["orders"]:>6.0f} ${s["spend"]:>8.2f} ${s["wasted"]:>8.2f} {waste_pct:>6.1f}%')

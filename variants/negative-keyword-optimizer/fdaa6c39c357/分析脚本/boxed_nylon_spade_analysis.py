import openpyxl
from collections import defaultdict

def parse_num(val):
    if val is None: return 0.0
    if isinstance(val, (int, float)): return float(val)
    s = str(val).replace(',', '').replace('%', '').replace('$', '').strip()
    try: return float(s)
    except: return 0.0

wb = openpyxl.load_workbook(r'c:\Users\Administrator\Desktop\haisstronica-US-US-SP搜索词-按词-0611-0610-汇总-923630302524825600.xlsx')
ws = wb.active

all_data = []
for row in ws.iter_rows(min_row=3, values_only=True):
    kw = str(row[10] or '').strip()
    if not kw or kw == '--': continue
    all_data.append({
        'keyword': kw,
        'campaign': str(row[1] or '').strip(),
        'ad_group': str(row[2] or '').strip(),
        'targeting': str(row[3] or '').strip(),
        'match_type': str(row[5] or '').strip(),
        'impressions': parse_num(row[14]),
        'clicks': parse_num(row[15]),
        'spend': parse_num(row[19]),
        'sales': parse_num(row[21]),
        'orders': parse_num(row[25]),
        'cpa': parse_num(row[27]),
        'acos': parse_num(row[24]),
        'cvr': parse_num(row[28]),
    })

conv = [r for r in all_data if r['orders'] > 0]
wasted = [r for r in all_data if r['spend'] > 0 and r['orders'] == 0]
total_spend = sum(r['spend'] for r in all_data)
total_orders = sum(r['orders'] for r in all_data)
total_sales = sum(r['sales'] for r in all_data)

print('='*65)
print('BY PRODUCT LINE')
print('='*65)
products = {'120pcs (HX2127)': ['HX2127'], '220pcs (HX2128)': ['HX2128'], '420pcs (HX2129)': ['HX2129']}
for pname, codes in products.items():
    matched = [r for r in all_data if any(c in r['campaign'] for c in codes)]
    if not matched: continue
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    w = sum(r['spend'] for r in matched if r['orders']==0)
    cv = len([r for r in matched if r['orders']>0])
    cpa = s/o if o>0 else 0
    acos = s/sa*100 if sa>0 else 0
    print(f'\n  {pname}: {len(matched)} terms, {cv} conv, {o:.0f} orders')
    print(f'    Spend: ${s:,.2f} | Sales: ${sa:,.2f} | Wasted: ${w:,.2f} ({w/s*100:.1f}%)')
    print(f'    CPA: ${cpa:.2f} | ACoS: {acos:.1f}%')

# SPADE vs NON-SPADE
print(f'\n{"="*65}')
print(f'SPADE vs NON-SPADE')
print(f'{"="*65}')
spade_all = [r for r in all_data if 'spade' in r['keyword'].lower()]
spade_o = sum(r['orders'] for r in spade_all)
spade_s = sum(r['spend'] for r in spade_all)
spade_sa = sum(r['sales'] for r in spade_all)
spade_w = sum(r['spend'] for r in spade_all if r['orders']==0)
spade_cv = len([r for r in spade_all if r['orders']>0])

no_spade = [r for r in all_data if 'spade' not in r['keyword'].lower()]
no_o = sum(r['orders'] for r in no_spade)
no_s = sum(r['spend'] for r in no_spade)
no_sa = sum(r['sales'] for r in no_spade)
no_w = sum(r['spend'] for r in no_spade if r['orders']==0)

print(f'\n  Contains spade: {len(spade_all)} terms, {spade_cv} conv, {spade_o:.0f} orders')
print(f'    Spend: ${spade_s:,.2f} | Sales: ${spade_sa:,.2f} | Wasted: ${spade_w:,.2f}')
print(f'    CPA: ${spade_s/spade_o:.2f} | ACoS: {spade_s/spade_sa*100:.1f}%' if spade_o>0 and spade_sa>0 else '')

print(f'\n  No spade: {len(no_spade)} terms, {no_o:.0f} orders')
print(f'    Spend: ${no_s:,.2f} | Sales: ${no_sa:,.2f} | Wasted: ${no_w:,.2f}')
print(f'    CPA: ${no_s/no_o:.2f} | ACoS: {no_s/no_sa*100:.1f}%' if no_o>0 and no_sa>0 else '')

# KEYWORD PATTERN MATRIX
print(f'\n{"="*65}')
print(f'KEYWORD PATTERN PERFORMANCE MATRIX')
print(f'{"="*65}')
patterns = {
    'brand-haisstronica': ['haisstronica'],
    'color-blue': ['blue'],
    'color-yellow': ['yellow'],
    'color-red': ['red'],
    'color-pink': ['pink'],
    'gender-female': ['female'],
    'gender-male': ['male'],
    'nylon': ['nylon'],
    'insulated': ['insulated'],
    'fully insulated': ['fully insulated'],
    'non insulated': ['non insulated'],
    'marine': ['marine'],
    'automotive': ['automotive', 'car ', 'vehicle'],
    'speaker': ['speaker', 'audio'],
    'size-1/4"': ['1/4', '.250', '6.3mm'],
    'size-3/16"': ['3/16', '.200'],
    'gauge-10AWG': ['10 awg', '10awg', '10 gauge', '12-10', '10-12', '#10'],
    'gauge-12AWG': ['12 awg', '12awg', '12 gauge', '#12'],
    'gauge-14AWG': ['14 awg', '14awg', '14 gauge', '16-14', '14-16'],
    'gauge-16AWG': ['16 awg', '16awg', '16 gauge', '16ga', '22-16', '16-22'],
    'kit': ['kit'],
    'quick': ['quick'],
}

print(f'\n{"Pattern":<28} {"Terms":>5} {"Conv%":>7} {"Orders":>6} {"Spend":>9} {"Wasted":>9} {"Sales":>9} {"CPA":>8} {"ACoS":>6}')
print('-'*100)
for pname, keywords in patterns.items():
    matched = [r for r in all_data if any(k in r['keyword'].lower() for k in keywords)]
    if not matched: continue
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    w = sum(r['spend'] for r in matched if r['orders']==0)
    cv = len([r for r in matched if r['orders']>0])
    cpa = s/o if o>0 else 0
    acos = s/sa*100 if sa>0 else 0
    cp = cv/len(matched)*100
    print(f'{pname:<28} {len(matched):>5} {cp:>6.1f}% {o:>6.0f} ${s:>8.2f} ${w:>8.2f} ${sa:>8.2f} ${cpa:>7.2f} {acos:>5.1f}%')

# WASTED SPEND BY TYPE
print(f'\n{"="*65}')
print(f'WASTED SPEND BY TYPE')
print(f'{"="*65}')
waste_cats = {
    'bare: wire connectors': lambda kw: kw.strip().lower() in ['wire connectors', 'wire connector'],
    'bare: spade connectors': lambda kw: kw.strip().lower() in ['spade connectors', 'spade connector'],
    'bare: terminals': lambda kw: kw.strip().lower() in ['terminals', 'terminal', 'wire terminals'],
    'bare: electrical connectors': lambda kw: kw.strip().lower() in ['electrical connectors', 'electrical connector'],
    'contains: ring': lambda kw: 'ring' in kw.lower(),
    'contains: speaker/audio': lambda kw: any(x in kw.lower() for x in ['speaker', 'audio']),
    'contains: butt': lambda kw: 'butt' in kw.lower(),
    'contains: bullet': lambda kw: 'bullet' in kw.lower(),
    'contains: flag': lambda kw: 'flag' in kw.lower(),
    'contains: pin (no spade)': lambda kw: 'pin' in kw.lower() and 'spade' not in kw.lower(),
    'contains: plug': lambda kw: 'plug' in kw.lower(),
    'contains: kit': lambda kw: 'kit' in kw.lower(),
    'contains: crimp (no spade)': lambda kw: 'crimp' in kw.lower() and 'spade' not in kw.lower(),
}
for cat, fn in waste_cats.items():
    matched = [r for r in all_data if fn(r['keyword'])]
    total_s = sum(r['spend'] for r in matched)
    wasted_s = sum(r['spend'] for r in matched if r['orders']==0)
    orders = sum(r['orders'] for r in matched)
    if total_s > 0:
        print(f'  {cat}: {len(matched)} terms, Spend ${total_s:.2f}, Wasted ${wasted_s:.2f} ({wasted_s/total_s*100:.1f}%), Orders {orders:.0f}')

# EXACT MATCH DEEP DIVE
print(f'\n{"="*65}')
print(f'EXACT MATCH - TOP BY ORDERS')
print(f'{"="*65}')
exact = [r for r in all_data if r['match_type'] == 'exact']
exact.sort(key=lambda x: x['orders'], reverse=True)
for r in exact[:20]:
    kw_info = r['keyword']
    tg_info = r['targeting']
    note = ''
    if kw_info.lower() != tg_info.lower():
        note = f' [actual search: {kw_info}]'
    print(f'  {r["orders"]:>3.0f} orders, ${r["cpa"]:.2f} CPA, ${r["spend"]:>7.2f} spend | targeting: {tg_info}{note}')

# BEST CPA exact
print(f'\n{"="*65}')
print(f'EXACT MATCH - BEST CPA (min 2 orders)')
print(f'{"="*65}')
exact_best = sorted([r for r in exact if r['orders']>=2], key=lambda x: x['cpa'])
for r in exact_best[:10]:
    print(f'  ${r["cpa"]:.2f} CPA, {r["orders"]:.0f} orders, ${r["spend"]:.2f} spend | {r["targeting"]}')

# WORST CPA exact
print(f'\n{"="*65}')
print(f'EXACT MATCH - WORST CPA')
print(f'{"="*65}')
exact_worst = sorted([r for r in exact if r['orders']==0], key=lambda x: x['spend'], reverse=True)
for r in exact_worst[:10]:
    print(f'  ${r["spend"]:.2f} wasted, {r["clicks"]:.0f} clicks | targeting: {r["targeting"]}')

# TOP 30 CONVERTING - with breakdown
print(f'\n{"="*65}')
print(f'TOP 30 CONVERTING BY ORDERS')
print(f'{"="*65}')
for i, r in enumerate(sorted(conv, key=lambda x: x['orders'], reverse=True)[:30]):
    tag = ''
    if 'spade' in r['keyword'].lower(): tag = '[SPADE]'
    if 'nylon' in r['keyword'].lower(): tag += '[NYLON]'
    print(f'  {i+1:>2}. [{r["orders"]:>3.0f} ord, ${r["cpa"]:.2f} CPA, ${r["spend"]:.2f} spend, {r["match_type"]}] {tag} {r["keyword"]}')

# TOP 30 WASTED
print(f'\n{"="*65}')
print(f'TOP 30 WASTED SPEND')
print(f'{"="*65}')
for i, r in enumerate(sorted(wasted, key=lambda x: x['spend'], reverse=True)[:30]):
    tag = ''
    if 'spade' in r['keyword'].lower(): tag = '[SPADE]'
    if 'nylon' in r['keyword'].lower(): tag += '[NYLON]'
    print(f'  {i+1:>2}. [${r["spend"]:.2f}, {r["clicks"]:.0f} clk] {tag} {r["keyword"]}')

# Cross-category
print(f'\n{"="*65}')
print(f'CROSS-CATEGORY TRAFFIC')
print(f'{"="*65}')
cross = {
    'spade + butt': lambda kw: 'spade' in kw and 'butt' in kw,
    'spade + fork': lambda kw: 'spade' in kw and 'fork' in kw,
    'spade + blade': lambda kw: 'spade' in kw and 'blade' in kw,
    'spade + ring': lambda kw: 'spade' in kw and 'ring' in kw,
    'spade + pin': lambda kw: 'spade' in kw and 'pin' in kw,
    'spade + bullet': lambda kw: 'spade' in kw and 'bullet' in kw,
}
for cat, fn in cross.items():
    matched = [r for r in all_data if fn(r['keyword'].lower())]
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    if len(matched) > 0:
        print(f'\n  {cat}: {len(matched)} terms, {o:.0f} orders, ${s:.2f} spend')
        for r in sorted(matched, key=lambda x: x['orders'], reverse=True):
            print(f'    [{r["orders"]:.0f} ord, ${r["cpa"]:.2f} CPA] {r["keyword"]}')

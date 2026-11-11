import openpyxl
from collections import defaultdict

wb = openpyxl.load_workbook(r'c:\Users\Administrator\Desktop\haisstronica-US-US-SP搜索词-按词-0611-0610-汇总-923612435608076288.xlsx')
ws = wb.active

# Column mapping (0-indexed)
# 0: 广告组合, 1: 广告活动, 2: 广告组, 3: 投放, 5: 匹配方式
# 10: 用户搜索词, 14: 曝光量, 15: 点击, 17: CTR, 18: CPC
# 19: 花费, 21: 广告销售额, 24: ACoS, 25: 广告订单, 27: CPA, 28: CVR

def parse_num(val):
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(',', '').replace('%', '').replace('$', '').strip()
    try:
        return float(s)
    except:
        return 0.0

parsed = []
for row in ws.iter_rows(min_row=3, values_only=True):  # skip header and summary
    keyword = str(row[10] or '').strip()
    if not keyword or keyword == '--':
        continue

    impressions = parse_num(row[14])
    clicks = parse_num(row[15])
    ctr_val = parse_num(row[17])
    cpc = parse_num(row[18])
    spend = parse_num(row[19])
    sales = parse_num(row[21])
    acos = parse_num(row[24])
    orders = parse_num(row[25])
    cpa = parse_num(row[27])
    cvr = parse_num(row[28])
    match_type = str(row[5] or '').strip()
    campaign = str(row[1] or '').strip()
    ad_group = str(row[2] or '').strip()
    targeting = str(row[3] or '').strip()

    has_orders = orders > 0
    has_spend_no_orders = spend > 0 and orders == 0

    parsed.append({
        'keyword': keyword,
        'campaign': campaign,
        'ad_group': ad_group,
        'targeting': targeting,
        'match_type': match_type,
        'impressions': impressions,
        'clicks': clicks,
        'spend': spend,
        'sales': sales,
        'orders': orders,
        'cpc': cpc,
        'ctr': ctr_val,
        'cvr': cvr,
        'acos': acos,
        'cpa': cpa,
        'has_orders': has_orders,
        'has_spend_no_orders': has_spend_no_orders,
    })

print(f'Total search terms: {len(parsed)}')

# Aggregate stats
total_impressions = sum(r['impressions'] for r in parsed)
total_clicks = sum(r['clicks'] for r in parsed)
total_spend = sum(r['spend'] for r in parsed)
total_sales = sum(r['sales'] for r in parsed)
total_orders = sum(r['orders'] for r in parsed)

converting = [r for r in parsed if r['has_orders']]
non_converting = [r for r in parsed if not r['has_orders']]
wasted = [r for r in parsed if r['has_spend_no_orders']]

print(f'\n{"="*65}')
print(f'OVERALL PERFORMANCE')
print(f'{"="*65}')
print(f'Search Terms:           {len(parsed)}')
print(f'Impressions:            {total_impressions:,.0f}')
print(f'Clicks:                 {total_clicks:,.0f}')
print(f'CTR:                    {total_clicks/total_impressions*100:.2f}%' if total_impressions > 0 else '')
print(f'Avg CPC:                ${total_spend/total_clicks:.2f}' if total_clicks > 0 else '')
print(f'Total Spend:            ${total_spend:,.2f}')
print(f'Total Sales:            ${total_sales:,.2f}')
print(f'ACoS:                   {total_spend/total_sales*100:.2f}%' if total_sales > 0 else '')
print(f'Total Orders:           {total_orders:.0f}')
print(f'Avg CPA:                ${total_spend/total_orders:.2f}' if total_orders > 0 else '')
print(f'Avg CVR:                {total_orders/total_clicks*100:.2f}%' if total_clicks > 0 else '')

print(f'\n{"="*65}')
print(f' CONVERTING vs NON-CONVERTING')
print(f'{"="*65}')
print(f'Converting keywords:    {len(converting)} ({len(converting)/len(parsed)*100:.1f}%)')
print(f'  ├ Orders:             {sum(r["orders"] for r in converting):.0f}')
print(f'  ├ Sales:              ${sum(r["sales"] for r in converting):,.2f}')
print(f'  └ Spend:              ${sum(r["spend"] for r in converting):,.2f}')
print(f'Non-converting:         {len(non_converting)} ({len(non_converting)/len(parsed)*100:.1f}%)')
print(f'  └ Wasted spend:       ${sum(r["spend"] for r in wasted):,.2f} on {len(wasted)} terms')

# By match type
print(f'\n{"="*65}')
print(f' BY MATCH TYPE')
print(f'{"="*65}')
mt_stats = defaultdict(lambda: {'terms': 0, 'converting': 0, 'impressions': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0})
for r in parsed:
    mt = r['match_type'] if r['match_type'] else 'auto (--)'
    mt_stats[mt]['terms'] += 1
    mt_stats[mt]['impressions'] += r['impressions']
    mt_stats[mt]['clicks'] += r['clicks']
    mt_stats[mt]['spend'] += r['spend']
    mt_stats[mt]['sales'] += r['sales']
    mt_stats[mt]['orders'] += r['orders']
    if r['has_orders']:
        mt_stats[mt]['converting'] += 1

for mt in sorted(mt_stats.keys()):
    s = mt_stats[mt]
    cpa = s['spend'] / s['orders'] if s['orders'] > 0 else 0
    acos = s['spend'] / s['sales'] * 100 if s['sales'] > 0 else 0
    cvr = s['orders'] / s['clicks'] * 100 if s['clicks'] > 0 else 0
    print(f'\n  [{mt}]')
    print(f'    Terms: {s["terms"]} | Converting: {s["converting"]}')
    print(f'    Impr: {s["impressions"]:,.0f} | Clicks: {s["clicks"]:,.0f}')
    print(f'    Spend: ${s["spend"]:.2f} | Sales: ${s["sales"]:.2f}')
    print(f'    Orders: {s["orders"]:.0f} | CPA: ${cpa:.2f} | ACoS: {acos:.1f}% | CVR: {cvr:.1f}%')

# Keyword pattern matrix
print(f'\n{"="*65}')
print(f' KEYWORD PATTERN PERFORMANCE MATRIX')
print(f'{"="*65}')

patterns = {
    '品牌词 (haisstronica)': ['haisstronica'],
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
    '尺寸-2.8mm': ['2.8mm', '0.110'],
    '线径-10AWG(Yellow)': ['10 awg', '10awg', '10 gauge', '10ga', '12-10', '10-12', '#10'],
    '线径-12AWG': ['12 awg', '12awg', '12 gauge', '#12'],
    '线径-14AWG(Blue)': ['14 awg', '14awg', '14 gauge', '16-14', '14-16'],
    '线径-16AWG': ['16 awg', '16awg', '16 gauge', '16ga', '22-16', '16-22'],
    '套装-kit': ['kit'],
    '快速连接-quick': ['quick'],
    '混搜-butt': ['butt'],
    '混搜-blade': ['blade'],
    '混搜-fork': ['fork'],
    '混搜-plug': ['plug'],
    '拼写错误': ['space connector', 'space insulated', 'mail and female', 'staycon', 'wire spades', 'terminal de cable'],
}

print(f'\n{"Pattern":<30} {"Terms":>6} {"Conv":>5} {"Orders":>7} {"Spend":>10} {"Sales":>10} {"CPA":>8} {"ACoS":>7} {"CVR":>6}')
print('-' * 95)
for pname, keywords in patterns.items():
    matched = [r for r in parsed if any(k in r['keyword'].lower() for k in keywords)]
    if not matched:
        continue
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    cl = sum(r['clicks'] for r in matched)
    cpa = s / o if o > 0 else 0
    acos = s / sa * 100 if sa > 0 else 0
    cvr = o / cl * 100 if cl > 0 else 0
    conv = len([r for r in matched if r['has_orders']])
    print(f'{pname:<30} {len(matched):>6} {conv:>5} {o:>7.0f} ${s:>9,.2f} ${sa:>9,.2f} ${cpa:>7.2f} {acos:>6.1f}% {cvr:>5.1f}%')

# Keyword length vs performance
print(f'\n{"="*65}')
print(f' KEYWORD WORD COUNT vs PERFORMANCE')
print(f'{"="*65}')
len_stats = defaultdict(lambda: {'t': 0, 'c': 0, 'impr': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0})
for r in parsed:
    wc = len(r['keyword'].split())
    len_stats[wc]['t'] += 1
    len_stats[wc]['impr'] += r['impressions']
    len_stats[wc]['clicks'] += r['clicks']
    len_stats[wc]['spend'] += r['spend']
    len_stats[wc]['sales'] += r['sales']
    len_stats[wc]['orders'] += r['orders']
    if r['has_orders']:
        len_stats[wc]['c'] += 1

print(f'\n{"Words":<8} {"Terms":>6} {"Conv%":>7} {"Orders":>7} {"Spend":>10} {"Sales":>10} {"CPA":>8} {"ACoS":>7} {"CVR":>6}')
print('-' * 75)
for wc in sorted(len_stats.keys()):
    s = len_stats[wc]
    cpa = s['spend'] / s['orders'] if s['orders'] > 0 else 0
    acos = s['spend'] / s['sales'] * 100 if s['sales'] > 0 else 0
    cvr = s['orders'] / s['clicks'] * 100 if s['clicks'] > 0 else 0
    conv_pct = s['c'] / s['t'] * 100 if s['t'] > 0 else 0
    print(f'{wc:<8} {s["t"]:>6} {conv_pct:>6.1f}% {s["orders"]:>7.0f} ${s["spend"]:>9,.2f} ${s["sales"]:>9,.2f} ${cpa:>7.2f} {acos:>6.1f}% {cvr:>5.1f}%')

# Top 30 converting keywords
print(f'\n{"="*65}')
print(f' TOP 30 CONVERTING KEYWORDS (by orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(converting, key=lambda x: x['orders'], reverse=True)[:30]):
    print(f'{i+1:>2}. [{r["orders"]:>3.0f} ord, ${r["cpa"]:.2f} CPA, ${r["sales"]:>8,.2f} sales] {r["keyword"]}')

# Top 20 wasted spend
print(f'\n{"="*65}')
print(f' TOP 20 WASTED SPEND (spend > 0, 0 orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(wasted, key=lambda x: x['spend'], reverse=True)[:20]):
    print(f'{i+1:>2}. [${r["spend"]:.2f}, {r["clicks"]:.0f} clk, {r["impressions"]:.0f} impr] {r["keyword"]}')

# SPADE specific analysis
print(f'\n{"="*65}')
print(f' SPADE-SPECIFIC DEEP DIVE')
print(f'{"="*65}')
spade_all = [r for r in parsed if 'spade' in r['keyword'].lower()]
spade_conv = [r for r in spade_all if r['has_orders']]
spade_wasted = [r for r in spade_all if r['has_spend_no_orders']]
spade_orders = sum(r['orders'] for r in spade_all)
spade_spend = sum(r['spend'] for r in spade_all)
spade_sales = sum(r['sales'] for r in spade_all)

print(f'Spade keywords:         {len(spade_all)}')
print(f'Converting:             {len(spade_conv)} ({len(spade_conv)/len(spade_all)*100:.1f}%)')
print(f'Wasted spend:           {len(spade_wasted)}')
print(f'Total orders:           {spade_orders:.0f}')
print(f'Total spend:            ${spade_spend:.2f}')
print(f'Total sales:            ${spade_sales:.2f}')
print(f'CPA:                    ${spade_spend/spade_orders:.2f}' if spade_orders > 0 else '')
print(f'ACoS:                   {spade_spend/spade_sales*100:.2f}%' if spade_sales > 0 else '')

# NON-SPADE comparison
non_spade_all = [r for r in parsed if 'spade' not in r['keyword'].lower()]
non_orders = sum(r['orders'] for r in non_spade_all)
non_spend = sum(r['spend'] for r in non_spade_all)
non_sales = sum(r['sales'] for r in non_spade_all)
print(f'\nNon-spade keywords:     {len(non_spade_all)}')
print(f'Converting:             {len([r for r in non_spade_all if r["has_orders"]])}')
print(f'Total orders:           {non_orders:.0f}')
print(f'CPA:                    ${non_spend/non_orders:.2f}' if non_orders > 0 else '')
print(f'ACoS:                   {non_spend/non_sales*100:.2f}%' if non_sales > 0 else '')

# ALL spade converting terms
print(f'\n{"="*65}')
print(f'ALL SPADE CONVERTING TERMS (sorted by orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(spade_conv, key=lambda x: x['orders'], reverse=True)):
    print(f'{i+1:>2}. [{r["orders"]:>3.0f} ord, ${r["cpa"]:.2f} CPA, ${r["sales"]:>8,.2f} sales, {r["impressions"]:>5.0f} impr, {r["match_type"]}] {r["keyword"]}')

# ALL spade wasted terms
print(f'\n{"="*65}')
print(f'ALL SPADE WASTED TERMS (spend, 0 orders)')
print(f'{"="*65}')
for i, r in enumerate(sorted(spade_wasted, key=lambda x: x['spend'], reverse=True)):
    print(f'{i+1:>2}. [${r["spend"]:.2f}, {r["clicks"]:.0f} clk, {r["impressions"]:.0f} impr, {r["match_type"]}] {r["keyword"]}')

# Keyword that have BOTH male and female vs single gender
print(f'\n{"="*65}')
print(f' GENDER COMBINATIONS IN SPADE TERMS')
print(f'{"="*65}')
for combo in ['both (male+female)', 'female only', 'male only']:
    if combo == 'both (male+female)':
        matched = [r for r in spade_all if 'male' in r['keyword'].lower() and 'female' in r['keyword'].lower()]
    elif combo == 'female only':
        matched = [r for r in spade_all if 'female' in r['keyword'].lower() and 'male' not in r['keyword'].lower()]
    else:
        matched = [r for r in spade_all if 'male' in r['keyword'].lower() and 'female' not in r['keyword'].lower()]
    o = sum(r['orders'] for r in matched)
    s = sum(r['spend'] for r in matched)
    sa = sum(r['sales'] for r in matched)
    cl = sum(r['clicks'] for r in matched)
    cpa = s / o if o > 0 else 0
    acos = s / sa * 100 if sa > 0 else 0
    cvr = o / cl * 100 if cl > 0 else 0
    print(f'\n  {combo}: {len(matched)} terms, {o:.0f} orders')
    print(f'    Spend: ${s:.2f} | Sales: ${sa:.2f} | CPA: ${cpa:.2f} | ACoS: {acos:.1f}% | CVR: {cvr:.1f}%')
    # Show top 5
    for r in sorted(matched, key=lambda x: x['orders'], reverse=True)[:5]:
        print(f'    - [{r["orders"]:.0f} ord, ${r["cpa"]:.2f} CPA] {r["keyword"]}')

import csv
import re
from collections import defaultdict

# Read CSV
rows = []
with open(r'c:\Users\Administrator\Desktop\项目文件\广告否词\data\haisstronica-US-US-SP搜索词-按词-1211-0610-汇总.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    for row in reader:
        rows.append(row)

print(f'Total rows: {len(rows)}')

# Parse numeric fields
def parse_num(s):
    if not s:
        return 0.0
    s = str(s).replace(',', '').replace('%', '').replace('$', '').strip()
    try:
        return float(s)
    except:
        return 0.0

parsed = []
for r in rows:
    impressions = parse_num(r.get('曝光量', 0))
    clicks = parse_num(r.get('点击', 0))
    spend = parse_num(r.get('花费', 0))
    sales = parse_num(r.get('广告销售额', 0))
    orders = parse_num(r.get('广告订单', 0))
    cpc = parse_num(r.get('CPC', 0))
    ctr = parse_num(r.get('CTR', 0))
    cvr = parse_num(r.get('CVR', 0))
    acos = parse_num(r.get('ACoS', 0))
    cpa = parse_num(r.get('CPA', 0))

    # Determine if it has conversions
    has_orders = orders > 0
    has_sales = sales > 0
    has_spend_no_sales = spend > 0 and sales == 0

    parsed.append({
        'keyword': r.get('用户搜索词', '').strip(),
        'campaign': r.get('广告活动', '').strip(),
        'ad_group': r.get('广告组', '').strip(),
        'targeting': r.get('投放', '').strip(),
        'match_type': r.get('匹配方式', '').strip(),
        'impressions': impressions,
        'clicks': clicks,
        'spend': spend,
        'sales': sales,
        'orders': orders,
        'cpc': cpc,
        'ctr': ctr,
        'cvr': cvr,
        'acos': acos,
        'cpa': cpa,
        'has_orders': has_orders,
        'has_spend_no_sales': has_spend_no_sales,
    })

# Basic stats
total_impressions = sum(r['impressions'] for r in parsed)
total_clicks = sum(r['clicks'] for r in parsed)
total_spend = sum(r['spend'] for r in parsed)
total_sales = sum(r['sales'] for r in parsed)
total_orders = sum(r['orders'] for r in parsed)
total_keywords = len(parsed)

converting = [r for r in parsed if r['has_orders']]
non_converting = [r for r in parsed if not r['has_orders']]
no_sales_spend = [r for r in parsed if r['has_spend_no_sales']]

print(f'\n{"="*60}')
print(f'OVERALL STATS')
print(f'{"="*60}')
print(f'Total search terms: {total_keywords}')
print(f'Total impressions: {total_impressions:,.0f}')
print(f'Total clicks: {total_clicks:,.0f}')
print(f'CTR: {total_clicks/total_impressions*100:.2f}%' if total_impressions > 0 else '')
print(f'Total spend: ${total_spend:,.2f}')
print(f'Total sales: ${total_sales:,.2f}')
print(f'ACoS: {total_spend/total_sales*100:.2f}%' if total_sales > 0 else '')
print(f'Total orders: {total_orders:.0f}')
print(f'Average CPA: ${total_spend/total_orders:.2f}' if total_orders > 0 else '')
print(f'Average CPC: ${total_spend/total_clicks:.2f}' if total_clicks > 0 else '')
print(f'Average CVR: {total_orders/total_clicks*100:.2f}%' if total_clicks > 0 else '')

print(f'\n{"="*60}')
print(f'CONVERTING vs NON-CONVERTING')
print(f'{"="*60}')
print(f'Converting terms: {len(converting)} ({len(converting)/total_keywords*100:.1f}%)')
print(f'  Orders from converting terms: {sum(r["orders"] for r in converting):.0f}')
print(f'  Sales from converting terms: ${sum(r["sales"] for r in converting):,.2f}')
print(f'Non-converting terms: {len(non_converting)} ({len(non_converting)/total_keywords*100:.1f}%)')
print(f'Terms with spend but no orders: {len(no_sales_spend)}')
print(f'  Wasted spend: ${sum(r["spend"] for r in no_sales_spend):,.2f}')

# By match type
print(f'\n{"="*60}')
print(f'BY MATCH TYPE')
print(f'{"="*60}')
match_stats = defaultdict(lambda: {'terms': 0, 'impressions': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0, 'converting': 0})
for r in parsed:
    mt = r['match_type'] or 'unknown'
    match_stats[mt]['terms'] += 1
    match_stats[mt]['impressions'] += r['impressions']
    match_stats[mt]['clicks'] += r['clicks']
    match_stats[mt]['spend'] += r['spend']
    match_stats[mt]['sales'] += r['sales']
    match_stats[mt]['orders'] += r['orders']
    if r['has_orders']:
        match_stats[mt]['converting'] += 1

for mt in sorted(match_stats.keys()):
    s = match_stats[mt]
    cpa = s['spend'] / s['orders'] if s['orders'] > 0 else 0
    acos = s['spend'] / s['sales'] * 100 if s['sales'] > 0 else 0
    print(f'\n  [{mt}]')
    print(f'    Terms: {s["terms"]}, Converting: {s["converting"]}')
    print(f'    Impressions: {s["impressions"]:,.0f}, Clicks: {s["clicks"]:,.0f}')
    print(f'    Spend: ${s["spend"]:,.2f}, Sales: ${s["sales"]:,.2f}')
    print(f'    Orders: {s["orders"]:.0f}, CPA: ${cpa:.2f}, ACoS: {acos:.1f}%')

# By campaign
print(f'\n{"="*60}')
print(f'BY CAMPAIGN')
print(f'{"="*60}')
campaign_stats = defaultdict(lambda: {'terms': 0, 'impressions': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0})
for r in parsed:
    camp = r['campaign'] or 'unknown'
    campaign_stats[camp]['terms'] += 1
    campaign_stats[camp]['impressions'] += r['impressions']
    campaign_stats[camp]['clicks'] += r['clicks']
    campaign_stats[camp]['spend'] += r['spend']
    campaign_stats[camp]['sales'] += r['sales']
    campaign_stats[camp]['orders'] += r['orders']

for camp in sorted(campaign_stats.keys(), key=lambda x: campaign_stats[x]['spend'], reverse=True):
    s = campaign_stats[camp]
    cpa = s['spend'] / s['orders'] if s['orders'] > 0 else 0
    acos = s['spend'] / s['sales'] * 100 if s['sales'] > 0 else 0
    cvr = s['orders'] / s['clicks'] * 100 if s['clicks'] > 0 else 0
    print(f'\n  {camp}')
    print(f'    Terms: {s["terms"]}, Spend: ${s["spend"]:,.2f}, Sales: ${s["sales"]:,.2f}')
    print(f'    Orders: {s["orders"]:.0f}, CPA: ${cpa:.2f}, ACoS: {acos:.1f}%, CVR: {cvr:.1f}%')

# Top converting keywords
print(f'\n{"="*60}')
print(f'TOP 30 KEYWORDS BY ORDERS')
print(f'{"="*60}')
converting_sorted = sorted(converting, key=lambda x: x['orders'], reverse=True)
for i, r in enumerate(converting_sorted[:30]):
    print(f'  {i+1}. [{r["orders"]:.0f} orders, ${r["cpa"]:.2f} CPA, ${r["sales"]:,.2f} sales] {r["keyword"]}')

# Top keywords by spend with no orders
print(f'\n{"="*60}')
print(f'TOP 20 WASTED SPEND (SPEND BUT NO ORDERS)')
print(f'{"="*60}')
wasted = sorted(no_sales_spend, key=lambda x: x['spend'], reverse=True)
for i, r in enumerate(wasted[:20]):
    print(f'  {i+1}. [${r["spend"]:.2f} spent, {r["clicks"]:.0f} clicks] {r["keyword"]}')

# Keyword pattern analysis
print(f'\n{"="*60}')
print(f'KEYWORD PATTERN ANALYSIS')
print(f'{"="*60}')

patterns = {
    '品牌词 (haisstronica)': ['haisstronica'],
    '颜色词 (blue/yellow/red/pink)': ['blue', 'yellow', 'red', 'pink'],
    '性别词 (male/female)': ['male', 'female'],
    '线径词 (awg/gauge)': ['awg', 'gauge', 'ga '],
    '尺寸词 (1/4, 3/16, .250)': ['1/4', '3/16', '.250', '0.250', '6.3mm', '2.8mm', '0.110'],
    '绝缘词 (insulated)': ['insulated'],
    '尼龙词 (nylon)': ['nylon'],
    '热缩词 (heat shrink)': ['heat shrink', 'heat-shrink'],
    '海洋词 (marine)': ['marine'],
    '汽车词 (automotive/car)': ['automotive', 'car ', 'vehicle', 'auto '],
    '音箱词 (speaker/audio)': ['speaker', 'audio'],
    '套装词 (kit)': ['kit'],
    '快速连接 (quick)': ['quick'],
    '防水词 (waterproof)': ['water proof', 'waterproof'],
    '混搜-but': ['butt'],
    '混搜-blade': ['blade'],
    '混搜-fork': ['fork'],
    '混搜-pin': ['pin'],
    '混搜-plug': ['plug'],
    '拼写错误': ['space connector', 'space insulated', 'mail and female', 'male but conector', 'staycon', 'wire spades', 'terminal de cable'],
    '西班牙语': ['terminal de', 'conector'],
}

for pattern_name, keywords in patterns.items():
    p_terms = 0
    p_impressions = 0
    p_clicks = 0
    p_spend = 0
    p_sales = 0
    p_orders = 0
    p_converting = 0

    for r in parsed:
        kw = r['keyword'].lower()
        if any(k in kw for k in keywords):
            p_terms += 1
            p_impressions += r['impressions']
            p_clicks += r['clicks']
            p_spend += r['spend']
            p_sales += r['sales']
            p_orders += r['orders']
            if r['has_orders']:
                p_converting += 1

    if p_terms > 0:
        cpa = p_spend / p_orders if p_orders > 0 else 0
        acos = p_spend / p_sales * 100 if p_sales > 0 else 0
        cvr = p_orders / p_clicks * 100 if p_clicks > 0 else 0
        print(f'\n  [{pattern_name}]')
        print(f'    Terms: {p_terms}, Converting: {p_converting}, Orders: {p_orders:.0f}')
        print(f'    Spend: ${p_spend:.2f}, Sales: ${p_sales:.2f}')
        print(f'    CPA: ${cpa:.2f}, ACoS: {acos:.1f}%, CVR: {cvr:.1f}%')

# Zero-impression keywords
zero_impressions = [r for r in parsed if r['impressions'] == 0]
print(f'\n{"="*60}')
print(f'ZERO IMPRESSION KEYWORDS: {len(zero_impressions)}')
print(f'{"="*60}')

# High ACOS analysis on converting terms
print(f'\n{"="*60}')
print(f'CONVERTING TERMS BY CPA BUCKET')
print(f'{"="*60}')
buckets = [
    (0, 0.5, 'CPA < $0.50'),
    (0.5, 1.0, 'CPA $0.50-$1.00'),
    (1.0, 2.0, 'CPA $1.00-$2.00'),
    (2.0, 5.0, 'CPA $2.00-$5.00'),
    (5.0, 999, 'CPA > $5.00'),
]
for low, high, label in buckets:
    bucket_terms = [r for r in converting if low <= r['cpa'] < high]
    if bucket_terms:
        bucket_orders = sum(r['orders'] for r in bucket_terms)
        bucket_spend = sum(r['spend'] for r in bucket_terms)
        bucket_sales = sum(r['sales'] for r in bucket_terms)
        print(f'\n  {label}: {len(bucket_terms)} terms, {bucket_orders:.0f} orders')
        print(f'    Spend: ${bucket_spend:.2f}, Sales: ${bucket_sales:.2f}')
        # Show top 5
        top5 = sorted(bucket_terms, key=lambda x: x['orders'], reverse=True)[:5]
        for r in top5:
            print(f'    - [{r["orders"]:.0f} orders, ${r["cpa"]:.2f} CPA] {r["keyword"]}')

# Specific keyword analysis for nylon spade
print(f'\n{"="*60}')
print(f'SPADE + NYLON SPECIFIC ANALYSIS')
print(f'{"="*60}')

# All spade terms
spade_terms = [r for r in parsed if 'spade' in r['keyword'].lower()]
spade_orders = sum(r['orders'] for r in spade_terms)
spade_spend = sum(r['spend'] for r in spade_terms)
spade_sales = sum(r['sales'] for r in spade_terms)
spade_converting = [r for r in spade_terms if r['has_orders']]
spade_wasted = [r for r in spade_terms if r['has_spend_no_sales']]

print(f'\n  All spade terms: {len(spade_terms)}')
print(f'  Converting: {len(spade_converting)}, Orders: {spade_orders:.0f}')
print(f'  Wasted (spend no order): {len(spade_wasted)}, Spend: ${sum(r["spend"] for r in spade_wasted):.2f}')
print(f'  Total Spend: ${spade_spend:.2f}, Sales: ${spade_sales:.2f}')
print(f'  CPA: ${spade_spend/spade_orders:.2f}' if spade_orders > 0 else '')

# Terms that DON'T contain spade
non_spade = [r for r in parsed if 'spade' not in r['keyword'].lower()]
non_spade_orders = sum(r['orders'] for r in non_spade)
non_spade_spend = sum(r['spend'] for r in non_spade)
non_spade_sales = sum(r['sales'] for r in non_spade)
print(f'\n  Non-spade terms: {len(non_spade)}')
print(f'  Converting: {len([r for r in non_spade if r["has_orders"]])}, Orders: {non_spade_orders:.0f}')
print(f'  Total Spend: ${non_spade_spend:.2f}, Sales: ${non_spade_sales:.2f}')
print(f'  CPA: ${non_spade_spend/non_spade_orders:.2f}' if non_spade_orders > 0 else '')

# Keyword length analysis
print(f'\n{"="*60}')
print(f'KEYWORD LENGTH vs PERFORMANCE')
print(f'{"="*60}')
len_stats = defaultdict(lambda: {'terms': 0, 'impressions': 0, 'clicks': 0, 'spend': 0, 'sales': 0, 'orders': 0, 'converting': 0})
for r in parsed:
    word_count = len(r['keyword'].split())
    lk = f'{word_count} words'
    len_stats[lk]['terms'] += 1
    len_stats[lk]['impressions'] += r['impressions']
    len_stats[lk]['clicks'] += r['clicks']
    len_stats[lk]['spend'] += r['spend']
    len_stats[lk]['sales'] += r['sales']
    len_stats[lk]['orders'] += r['orders']
    if r['has_orders']:
        len_stats[lk]['converting'] += 1

for lk in sorted(len_stats.keys(), key=lambda x: int(x.split()[0])):
    s = len_stats[lk]
    cpa = s['spend'] / s['orders'] if s['orders'] > 0 else 0
    acos = s['spend'] / s['sales'] * 100 if s['sales'] > 0 else 0
    conv_rate = s['converting'] / s['terms'] * 100 if s['terms'] > 0 else 0
    print(f'  {lk}: {s["terms"]} terms, {s["orders"]:.0f} orders, CPA ${cpa:.2f}, ACoS {acos:.1f}%, ConvRate {conv_rate:.1f}%')

# Detailed: converting spade terms analysis
print(f'\n{"="*60}')
print(f'SPADE CONVERTING TERMS - BY SUB-TYPE')
print(f'{"="*60}')

spade_features = {
    'brand (haisstronica)': lambda kw: 'haisstronica' in kw,
    'nylon': lambda kw: 'nylon' in kw,
    'blue': lambda kw: 'blue' in kw,
    'yellow': lambda kw: 'yellow' in kw,
    'red': lambda kw: 'red' in kw,
    'pink': lambda kw: 'pink' in kw,
    'female only': lambda kw: 'female' in kw and 'male' not in kw,
    'male only': lambda kw: 'male' in kw and 'female' not in kw,
    'male+female': lambda kw: 'male' in kw and 'female' in kw,
    'insulated': lambda kw: 'insulated' in kw,
    'fully insulated': lambda kw: 'fully insulated' in kw,
    'heat shrink': lambda kw: 'heat shrink' in kw or 'heat-shrink' in kw,
    'non insulated': lambda kw: 'non insulated' in kw or 'non-insulated' in kw,
    'waterproof': lambda kw: 'water proof' in kw or 'waterproof' in kw,
    'marine': lambda kw: 'marine' in kw,
    'automotive': lambda kw: 'automotive' in kw or 'car ' in kw or 'vehicle' in kw,
    'kit': lambda kw: 'kit' in kw,
    '1/4" size': lambda kw: '1/4' in kw or '.250' in kw or '6.3mm' in kw,
    '3/16" size': lambda kw: '3/16' in kw or '.200' in kw,
    '10 AWG': lambda kw: any(x in kw for x in ['10 awg', '10awg', '10 gauge', '10ga', '10 ga', '12-10', '10-12', '#10']),
    '12 AWG': lambda kw: any(x in kw for x in ['12 awg', '12awg', '12 gauge', '#12']),
    '14 AWG': lambda kw: any(x in kw for x in ['14 awg', '14awg', '14 gauge', '16-14', '14-16']),
    '16 AWG': lambda kw: any(x in kw for x in ['16 awg', '16awg', '16 gauge', '16ga', '22-16', '16-22']),
}

for fname, func in spade_features.items():
    matched = [r for r in spade_converting if func(r['keyword'].lower())]
    if matched:
        orders = sum(r['orders'] for r in matched)
        spend = sum(r['spend'] for r in matched)
        sales = sum(r['sales'] for r in matched)
        cpa = spend / orders if orders > 0 else 0
        acos = spend / sales * 100 if sales > 0 else 0
        print(f'  {fname}: {len(matched)} terms, {orders:.0f} orders, CPA ${cpa:.2f}, ACoS {acos:.1f}%')

print(f'\n{"="*60}')
print(f'ALL CONVERTING SPADE TERMS (sorted by orders)')
print(f'{"="*60}')
spade_conv_sorted = sorted(spade_converting, key=lambda x: x['orders'], reverse=True)
for i, r in enumerate(spade_conv_sorted):
    print(f'  {i+1}. [{r["orders"]:.0f} orders, ${r["cpa"]:.2f} CPA, ${r["sales"]:,.2f} sales, {r["impressions"]:.0f} impr] {r["keyword"]}')

# Non-converting spade terms with spend
print(f'\n{"="*60}')
print(f'SPADE TERMS WITH SPEND BUT NO ORDERS (top 30)')
print(f'{"="*60}')
spade_wasted_sorted = sorted(spade_wasted, key=lambda x: x['spend'], reverse=True)
for i, r in enumerate(spade_wasted_sorted[:30]):
    print(f'  {i+1}. [${r["spend"]:.2f}, {r["clicks"]:.0f} clicks, {r["impressions"]:.0f} impr] {r["keyword"]}')

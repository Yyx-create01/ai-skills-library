import sys
from collections import defaultdict

# Raw data: term, orders, cpa
raw = """haisstronica spade terminals	13	0.11
blue spade connectors	10	0.11
1/4 spade connector female	4	0.27
16 awg wire connectors spade	3	0.36
space connector red	1	1.04
wire connectors	6	5.05
yellow spade connectors	5	0.38
terminals	4	2.56
pink spade connectors	2	0.58
male vinyl insulated spade connector red 22-16-6.3mm 1/4	3	0.40
insulated quick connect terminals male	2	0.45
wire connectors	4	3.09
female spade connector	3	0.37
wire spade connectors	2	2.03
electrical wire connectors quick connect 14 awg	3	0.40
piggyback spade connectors	3	0.67
spade connectors	3	3.92
14awg female spade connector	3	0.25
water proof insulated spade connectors	1	0.90
3/16 fully insulated male spade connector	3	0.32
push together butt connectors	3	0.32
haisstronica 120 pcs nylon spade connectors, 12-10 awg	3	0.37
disconnect 16-14 male/female	1	1.15
insulated spade connectors	3	1.68
spade connector	2	2.42
wire terminals	3	1.32
female spade connector	3	1.20
14- 16awg female disconnect wire terminals	1	0.90
non insulated wire connectors	2	0.35
spade connectors 16-14	3	0.27
male spade connectors	2	0.48
marine spade connector kit	2	0.39
fork spade wire connectors	2	0.60
male and female spade wire connectors	2	0.72
female spade connector	1	4.88
16ga wire spade connector	2	0.45
non insulated spade connectors	2	1.11
automotive electrical connectors female spade	2	0.45
female connectors	2	0.63
heat shrink wire connectors	2	0.85
quick disconnect wire connectors	2	2.62
male female spade wire connectors	2	0.62
male and female spade butt connectors	1	1.26
spade connectors	2	1.39
male and female spade connectors pink	2	0.59
yellow wire crimp connectors	2	0.54
spade wire connectors pink	2	0.69
spade connector kit	2	7.27
spade connector	2	1.86
10 gauge wire connectors	2	0.35
female terminal connectors	2	2.16
marine grade assorted 2 to 1 spade connector	2	0.48
spade quick connectors	1	1.08
12 gauge wire connectors male and female	2	0.60
yellow electric connectors	2	0.57
blue spade connectors	1	0.00
quick connectors	2	0.62
gardner bender female spade connector	2	0.51
12 gauge spade connector .250	2	0.51
blue and red spade connectors	2	0.68
12 volt 10 gauge male spade connector	2	0.63
16 awg to 14 awg male and female connectors	2	0.48
wire connectors	2	3.36
crimp wire terminals kit automotive	2	0.48
fully insulated female connector	2	0.60
16gauge wire connectors spade	2	0.68
electric connectors for wiring	2	1.45
spade connector	1	1.90
male spade connector	1	0.80
female spade connectors	1	0.95
dc electrical crimp spade fittings	1	0.96
space insulated wire connectors	1	0.70
spade connectors	1	7.98
12-10 spade butt connectors	1	1.02
14 gauge blade connectors	1	1.02
marine spade connectors salt water trolling motor	1	1.02
100 pcs xhf 16-14 awg nylon female spade connectors	1	6.00
automotive electrical connectors	1	0.80
positive and negative spade connector	1	1.17
male female wire connectors	1	0.95
10 ga spade connectors	1	0.85
18ga male spade connectors	1	0.96
10 gauge wire connectors male female	1	1.20
marine grade 0.110" quick-connect spade terminals (2.8mm faston terminals)	1	0.97
spade connector	1	4.85
mail and female wire connectors	1	1.02
marine quick connectors	1	1.33
spade connector	1	1.38
wire connectors kit	1	3.80
double wire plug in connector	1	2.80
crimp connector kit	1	0.95
spade female connector	1	0.95
10 ga marine wire spade connectors	1	1.38
spade connectors for speakers	1	1.38
wire ends and connectors awg 22-16	1	0.85
12-10 awg (yellow connector) spade terminal	1	1.19
22x16 female wire connector	1	1.08
wire connectors terminals 12-10	1	1.32
wire connectors	1	4.24
spade connectors female	1	2.01
female to male 120v quick connector #12 wire	1	1.44
marine speaker wire female connector 12 awg	1	1.10
wire connectors spade	1	1.90
10awg spade wire connectors	1	1.20
male and female spade butt connectors 12-10 awg	1	1.19
female insulated spade wire connector	1	1.20
1/4 male spade connector insulated	1	0.95
female electric wire crimping connector	1	0.84
male and female spade connectors 16-18 non insulated	1	1.33
female 10 gauge terminal	1	0.96
spade connectors	1	2.52
18 gauge wire connectors	1	2.04
snap connectors for wiring	1	1.02
blue spade electrical connectors with heat shrink	1	0.90
female spade connector	1	5.67
female quick disconnect spade terminals 200pcs	1	0.75
yellow tab connectors	1	1.14
wire tap connectors	1	1.26
spade connectors	1	1.05
female insulated spade quick disconnect wire connectors	1	1.26
14/16 gauge male female waterproof connector	1	0.97
10g wire connector bolt	1	0.85
spade connectors	1	5.35
female terminal for wiring speakers	1	1.23
spade connector	1	1.05
waterproof quick disconnect wire connectors	1	1.38
16awg spade connectors .200 inch	1	0.97
fully insulated female spade connector	1	2.46
wire spades 12-10	1	0.96
16g blade connectors marine grade	1	0.75
red male/female wire connectors	1	1.20
female insulated 16-14 terminals	1	1.33
10 gauge wire spade connector	1	1.20
22-18 spade connectors	1	0.96
spade connector	1	3.15
wire spade connectors	1	1.26
wire connectors	1	5.04
10awg wire plug connector	1	0.90
connectors for embra for electrical cables	1	0.85
wire slip connectors	1	0.80
high temp insulated spade connectors	1	1.33
16-22 gauge female spade connector	1	1.17
insulated spade connector 12 gauge	1	1.26
spade connector kit blue	1	1.26
fully insulated heat shrink spade male butt connectors	1	1.24
awg 22-16 wire insulated male female spade crimp terminal connectors	1	0.80
male and female wire connectors	1	7.81
crimp on wire connectors 10 gauge	1	0.75
1/4 female spade connector 16-14 awg insulated	1	1.23
spade connector kit	1	5.74
22-16 spade connectors	1	0.80
marine 14awg female spade connectors	1	0.85
blue female spade connector	1	1.15
male & female wire terminals	1	1.15
wire push in insulated spade butt connectors	1	0.95
spade connector red 500 pack	1	1.26
spade terminal connectors	1	1.00
wire connectors press	1	1.22
car speaker connectors	1	1.38
22-16 awg spade connectors	1	1.08
wire spade connectors	1	3.84
spade connector	1	1.92
male and female wire connectors	1	2.18
speaker wire connectors	1	1.38
12 gauge female insulated spade connectors	1	1.02
10awg wire female spade connector	1	1.33
28 awg quick disconnect terminal	1	0.85
14 gauge spade terminals	1	1.11
gold spade connectors for 16 gauge ofc speaker wire	1	0.97
female 16 awg crimp connector fully insulated clear nylon	1	1.17
staycon wire connectors	1	0.70
mini spade connectors	1	0.96
12-10 ga 0.250 female insulated quick disconnect terminals	1	1.03
qibaok 1500pcs wire connectors insulated electrical wire terminals	1	1.26
non insulated wire connectors	1	0.95
100 piece insulated spade connectors	1	1.36
quick disconnect wire connectors female	1	1.38
yellow spade connectors	1	1.20
.25 insulated spade connector female and male	1	1.14
10-12 gauge female spade wire connectors	1	1.00
16ga 2.8mm female spade connectors	1	0.97
high-temp ceramic spade connectors	1	0.95
wire disconnect connectors	1	0.78
3/16 spade connector	1	1.98
spade connectors heat shrink	1	1.02
10 12 gauge male/female wire connectors	1	1.20
14ga quick disconnect spade	1	0.98
wire connectors	1	8.11
spade connectors	1	3.00
16 14 quick disconnect female connector	1	1.02
yellow spade connectors	1	1.05
car audio wire connectors	1	1.02
12 gauge crimp connectors spade	1	1.02
wire spade connectors big	1	1.10
terminal de cable	1	0.70
blue spade connectors	1	8.18
female spade connector	1	3.87
crimp wire connectors detachable	1	1.26
quick disconnect wire connectors	1	3.86
auto audio electric connectors	1	0.70
speaker connectors	1	1.05
automotive pin connectors	1	0.95
quick connectors for wiring	1	0.85
spade connector	1	2.85
blue nylon butt connectors	1	0.95
haisstronica 22-16 awg insulated nylon male & female copper spade connectors	1	0.84
12 gauge wire connectors	1	1.87
wire male and female connectors 12 ga	1	1.20
12 awg female spade connectors	1	1.19
wire plug connectors	1	1.21
female spade connector 12-10 gauge 11mm.	1	0.99
1/4 spade connector male	1	0.97
female spade connector	1	3.77
wire connectors for vehicle	1	0.91
female spade connector	1	2.07
wire spade connectors	1	1.38
nylon plug spring wire connectors	1	0.80
#10 male spade connector	1	0.85
atmlcoer female spade connector	1	0.85
male but conector terminal	1	1.26
terminal connectors	1	2.56
12-10 awg female nylon fully insulated disconnects	1	0.96"""

data = []
for line in raw.strip().split('\n'):
    parts = line.split('\t')
    if len(parts) >= 3:
        term = parts[0].strip()
        orders = int(parts[1].strip())
        cpa = float(parts[2].strip())
        data.append({'term': term, 'orders': orders, 'cpa': cpa})

# Sort by orders desc
data.sort(key=lambda x: x['orders'], reverse=True)

# Total stats
total_orders = sum(d['orders'] for d in data)
total_spend = sum(d['orders'] * d['cpa'] for d in data)
avg_cpa = total_spend / total_orders if total_orders else 0

print('=== OVERALL STATS ===')
print(f'Total unique search terms: {len(data)}')
print(f'Total orders: {total_orders}')
print(f'Total spend: ${total_spend:.2f}')
print(f'Average CPA: ${avg_cpa:.2f}')
print()

# Buckets
high_orders = [d for d in data if d['orders'] >= 3]
mid_orders = [d for d in data if d['orders'] == 2]
low_orders = [d for d in data if d['orders'] == 1]

print(f'Terms with 3+ orders: {len(high_orders)}, total orders: {sum(d["orders"] for d in high_orders)}')
print(f'Terms with 2 orders: {len(mid_orders)}, total orders: {sum(d["orders"] for d in mid_orders)}')
print(f'Terms with 1 order: {len(low_orders)}, total orders: {sum(d["orders"] for d in low_orders)}')
print()

# Word frequency for high performers
def extract_features(terms_list, weight_by_orders=True):
    words = defaultdict(float)
    bigrams = defaultdict(float)

    for item in terms_list:
        term = item['term'].lower()
        w = item['orders'] if weight_by_orders else 1

        tokens = term.split()
        for t in tokens:
            words[t] += w

        for i in range(len(tokens)-1):
            bigram = f'{tokens[i]} {tokens[i+1]}'
            bigrams[bigram] += w

    return words, bigrams

print('=== TOP FEATURES IN HIGH PERFORMERS (3+ orders, weighted) ===')
hw, hb = extract_features(high_orders)
exclude = {'connector', 'connectors', 'wire', 'electrical', 'for', 'and', '&', 'to'}
filtered = [(k,v) for k,v in hw.items() if k not in exclude]
filtered.sort(key=lambda x: x[1], reverse=True)
print('Top words (weighted by orders):')
for w, c in filtered[:30]:
    print(f'  {w}: {c:.0f}')

print()
filtered_b = [(k,v) for k,v in hb.items()]
filtered_b.sort(key=lambda x: x[1], reverse=True)
print('Top bigrams (weighted by orders):')
for w, c in filtered_b[:20]:
    print(f'  {w}: {c:.0f}')

# CPA by feature
print()
print('=== CPA BY FEATURE (min 3 orders) ===')
feature_spend = defaultdict(float)
feature_orders = defaultdict(float)

for item in data:
    term = item['term'].lower()
    orders = item['orders']
    spend = orders * item['cpa']
    tokens = set(term.split())
    for t in tokens:
        feature_spend[t] += spend
        feature_orders[t] += orders

feature_cpa = {}
for f in feature_spend:
    if feature_orders[f] >= 3:
        feature_cpa[f] = feature_spend[f] / feature_orders[f]

sorted_features = sorted(feature_cpa.items(), key=lambda x: x[1])
print('Lowest CPA features:')
for f, c in sorted_features[:20]:
    print(f'  {f}: ${c:.2f} ({feature_orders[f]:.0f} orders)')

print()
print('Highest CPA features:')
for f, c in sorted_features[-20:]:
    print(f'  {f}: ${c:.2f} ({feature_orders[f]:.0f} orders)')

# Category analysis
print()
print('=== CATEGORY PERFORMANCE ===')
categories = {
    'brand_haisstronica': ['haisstronica'],
    'brand_other': ['qibaok', 'gardner', 'xfh', 'atmlcoer'],
    'nylon': ['nylon'],
    'insulated': ['insulated'],
    'fully_insulated': ['fully insulated'],
    'heat_shrink': ['heat shrink', 'heat-shrink'],
    'marine': ['marine'],
    'automotive': ['automotive', 'car ', 'vehicle', 'auto '],
    'speaker': ['speaker', 'audio'],
    'waterproof': ['water proof', 'waterproof'],
    'butt': ['butt'],
    'fork': ['fork'],
    'kit': ['kit'],
    'quick': ['quick'],
    'non_insulated': ['non insulated', 'non-insulated'],
    'high_temp': ['high temp', 'high-temp', 'ceramic'],
}

for cat_name, keywords in categories.items():
    cat_orders = 0
    cat_spend = 0
    for item in data:
        term = item['term'].lower()
        if any(k in term for k in keywords):
            cat_orders += item['orders']
            cat_spend += item['orders'] * item['cpa']
    if cat_orders > 0:
        cat_cpa = cat_spend / cat_orders
        print(f'  {cat_name}: {cat_orders:.0f} orders, CPA ${cat_cpa:.2f}')

# Gender
print()
print('=== GENDER PERFORMANCE ===')
for g in ['female', 'male']:
    g_orders = 0
    g_spend = 0
    for item in data:
        term = item['term'].lower()
        if g in term:
            g_orders += item['orders']
            g_spend += item['orders'] * item['cpa']
    if g_orders > 0:
        print(f'  {g}: {g_orders:.0f} orders, CPA ${g_spend/g_orders:.2f}')

# Color/gauge
print()
print('=== COLOR PERFORMANCE ===')
for color in ['yellow', 'blue', 'red', 'pink']:
    c_orders = 0
    c_spend = 0
    for item in data:
        term = item['term'].lower()
        if color in term:
            c_orders += item['orders']
            c_spend += item['orders'] * item['cpa']
    if c_orders > 0:
        print(f'  {color}: {c_orders:.0f} orders, CPA ${c_spend/c_orders:.2f}')

# Gauge
print()
print('=== GAUGE RANGE PERFORMANCE ===')
gauges = {
    '10 awg (yellow)': ['10 awg', '10awg', '10 gauge', '10ga', '10 ga', '12-10', '10-12', '#10'],
    '12 awg': ['12 awg', '12awg', '12 gauge', '12ga', '#12'],
    '14 awg (blue)': ['14 awg', '14awg', '14 gauge', '14ga', '16-14', '14-16', '14/16'],
    '16 awg': ['16 awg', '16awg', '16 gauge', '16ga', '22-16', '16-22'],
    '18 awg': ['18 awg', '18awg', '18 gauge', '18ga'],
    '22 awg (red)': ['22 awg', '22awg', '22 gauge', '22ga', '22-18'],
}
for g, keywords in gauges.items():
    g_orders = 0
    g_spend = 0
    for item in data:
        term = item['term'].lower()
        if any(k in term for k in keywords):
            g_orders += item['orders']
            g_spend += item['orders'] * item['cpa']
    if g_orders > 0:
        g_cpa = g_spend / g_orders
        print(f'  {g}: {g_orders:.0f} orders, CPA ${g_cpa:.2f}')

# Size
print()
print('=== SIZE PERFORMANCE ===')
sizes = {
    '1/4" (.250/6.3mm)': ['1/4', '6.3mm', '.250', '0.250'],
    '3/16" (.200)': ['3/16', '.200'],
    '2.8mm (0.110)': ['2.8mm', '0.110'],
}
for sz, keywords in sizes.items():
    sz_orders = 0
    sz_spend = 0
    for item in data:
        term = item['term'].lower()
        if any(k in term for k in keywords):
            sz_orders += item['orders']
            sz_spend += item['orders'] * item['cpa']
    if sz_orders > 0:
        sz_cpa = sz_spend / sz_orders
        print(f'  {sz}: {sz_orders:.0f} orders, CPA ${sz_cpa:.2f}')

# Generic vs specific
print()
print('=== GENERIC vs SPECIFIC ===')
generic_exact = {'wire connectors', 'terminals', 'spade connectors', 'spade connector', 'wire terminals', 'female connectors', 'terminal connectors', 'quick connectors'}
generic_orders = sum(d['orders'] for d in data if d['term'].lower() in generic_exact)
generic_spend = sum(d['orders'] * d['cpa'] for d in data if d['term'].lower() in generic_exact)
if generic_orders:
    print(f'  Pure generic (exact): {generic_orders:.0f} orders, CPA ${generic_spend/generic_orders:.2f}')

# Specific = has gauge + gender
specific_orders = 0
specific_spend = 0
for d in data:
    term = d['term'].lower()
    has_gauge = any(k in term for k in ['awg', 'gauge', 'ga ', 'ga.'])
    has_gender = any(k in term for k in ['male', 'female'])
    if has_gauge and has_gender:
        specific_orders += d['orders']
        specific_spend += d['orders'] * d['cpa']
if specific_orders:
    print(f'  Specific (gauge+gender): {specific_orders:.0f} orders, CPA ${specific_spend/specific_orders:.2f}')

# Has spade vs no spade
spade_orders = 0
spade_spend = 0
nospade_orders = 0
nospade_spend = 0
for d in data:
    term = d['term'].lower()
    if 'spade' in term:
        spade_orders += d['orders']
        spade_spend += d['orders'] * d['cpa']
    else:
        nospade_orders += d['orders']
        nospade_spend += d['orders'] * d['cpa']
print(f'  Contains "spade": {spade_orders:.0f} orders, CPA ${spade_spend/spade_orders:.2f}')
print(f'  No "spade": {nospade_orders:.0f} orders, CPA ${nospade_spend/nospade_orders:.2f}')

# Top 20 by orders
print()
print('=== TOP 20 BY ORDERS ===')
for d in data[:20]:
    print(f'  [{d["orders"]:2d} orders, ${d["cpa"]:.2f} CPA] {d["term"]}')

# Best CPA (min 2 orders)
print()
print('=== BEST CPA (min 2 orders) ===')
best = sorted([d for d in data if d['orders'] >= 2], key=lambda x: x['cpa'])
for d in best[:15]:
    print(f'  ${d["cpa"]:.2f} CPA, {d["orders"]} orders: {d["term"]}')

# Worst CPA (min 2 orders)
print()
print('=== WORST CPA (min 2 orders) ===')
worst = sorted([d for d in data if d['orders'] >= 2], key=lambda x: x['cpa'], reverse=True)
for d in worst[:15]:
    print(f'  ${d["cpa"]:.2f} CPA, {d["orders"]} orders: {d["term"]}')

# Misspellings
print()
print('=== MISSPELLINGS / VARIANTS ===')
misspellings = ['mail and female', 'space connector', 'space insulated', 'staycon', 'male but conector', 'terminal de cable', 'wire spades']
for d in data:
    term = d['term'].lower()
    if any(m in term for m in misspellings):
        print(f'  [{d["orders"]} orders, ${d["cpa"]:.2f} CPA] {d["term"]}')

# Hybrid terms
print()
print('=== CROSS-CATEGORY HYBRID TERMS ===')
hybrids = ['butt', 'fork', 'blade', 'pin', 'bolt', 'plug', 'tap', 'slip', 'snap', 'press']
for h in hybrids:
    h_orders = 0
    h_spend = 0
    h_terms = []
    for d in data:
        term = d['term'].lower()
        if h in term:
            h_orders += d['orders']
            h_spend += d['orders'] * d['cpa']
            h_terms.append(d['term'])
    if h_orders > 0:
        h_cpa = h_spend / h_orders
        print(f'  "{h}": {h_orders:.0f} orders, CPA ${h_cpa:.2f} — {h_terms[:5]}')

# Package/qty terms
print()
print('=== PACKAGE/QUANTITY TERMS ===')
qty_kw = ['pcs', 'piece', 'pack', 'kit']
for q in qty_kw:
    q_orders = 0
    q_spend = 0
    for d in data:
        term = d['term'].lower()
        if q in term:
            q_orders += d['orders']
            q_spend += d['orders'] * d['cpa']
    if q_orders > 0:
        print(f'  "{q}": {q_orders:.0f} orders, CPA ${q_spend/q_orders:.2f}')

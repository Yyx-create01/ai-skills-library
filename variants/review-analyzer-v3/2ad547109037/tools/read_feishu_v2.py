"""读取飞书表格 - 寻找 TICONN 和竞品数据"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from urllib.request import Request, urlopen

creds = json.load(open('c:/Users/Administrator/.feishu_config.json'))
token_url = 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal'
token = json.loads(urlopen(Request(token_url, data=json.dumps({
    'app_id': creds['app_id'], 'app_secret': creds['app_secret']
}).encode(), headers={'Content-Type': 'application/json'})).read())['tenant_access_token']
base = 'P9L2bZrXbayewqs1QbEc0LaAnhh'
headers = {'Authorization': f'Bearer {token}'}

# Search for TICONN
print('=== Searching TICONN B08BZ972B5 ===')
url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/tblmMBLhbhQ5ExL2/records/search'
body = json.dumps({'filter': {'field_name': 'ASIN', 'operator': 'is', 'value': ['B08BZ972B5']}}).encode()
req = Request(url, data=body, headers={**headers, 'Content-Type': 'application/json'})
d = json.loads(urlopen(req).read())
items = d['data'].get('items', [])
if items:
    f = items[0]['fields']
    print(f"FOUND: {f.get('品名','?')} | {f.get('售价','?')} | {f.get('评分','?')}★")
    for i in range(1,6):
        b = f.get(f'五点{i}', '')
        if b: print(f'  Bullet {i}: {b[:150]}')
else:
    print('TICONN B08BZ972B5 NOT in table')

# Get spade connector competitors - paginate through more records
print('\n=== All spade/connector products ===')
all_spade = []
page_token = None
for page in range(4):
    url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/tblmMBLhbhQ5ExL2/records?page_size=100'
    if page_token:
        url += f'&page_token={page_token}'
    d = json.loads(urlopen(Request(url, headers=headers)).read())
    for item in d['data'].get('items', []):
        f = item['fields']
        pname = str(f.get('品名', '')).lower()
        title = str(f.get('标题', '')).lower()
        if any(kw in pname + title for kw in ['spade', '铲型', 'quick disconnect', 'connector kit', 'terminal kit']):
            all_spade.append(f)
    page_token = d['data'].get('has_more') and d['data'].get('page_token')
    if not page_token:
        break

print(f'Found {len(all_spade)} spade connector products')
for f in all_spade:
    asin = f.get('ASIN', '?')
    brand = f.get('卖家/品牌', '?')
    pname = str(f.get('品名', '?'))
    price = f.get('售价', '?')
    rating = f.get('评分', '?')
    reviews = f.get('评论数', '?')
    print(f'\n  {asin} | {brand} | {pname[:60]}')
    print(f'  Price: {price} | {rating}★ | {reviews} reviews')
    for i in range(1, 6):
        b = str(f.get(f'五点{i}', ''))[:120]
        if b: print(f'  B{i}: {b}')

# Alexa for spade connector ASINs
print('\n=== Alexa questions for spade ASINs ===')
spade_asins = [f.get('ASIN') for f in all_spade if f.get('ASIN')]
url3 = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/tblSlh97FgzK4wCc/records?page_size=50'
d3 = json.loads(urlopen(Request(url3, headers=headers)).read())
for item in d3['data'].get('items', []):
    f = item['fields']
    asin = f.get('ASIN', '')
    if asin in spade_asins:
        print(f'\n  {asin} | {str(f.get(\"品名\",\"?\"))[:50]}')
        for i in range(1, 5):
            q = f.get(f'问题{i}', '')
            if q: print(f'    Q{i}: {q}')

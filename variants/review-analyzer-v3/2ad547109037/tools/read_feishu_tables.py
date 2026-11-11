"""读取飞书多维表格数据"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from urllib.request import Request, urlopen

creds = json.load(open('c:/Users/Administrator/.feishu_config.json'))
token_url = 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal'
req = Request(token_url, data=json.dumps({
    'app_id': creds['app_id'], 'app_secret': creds['app_secret']
}).encode(), headers={'Content-Type': 'application/json'})
token = json.loads(urlopen(req).read())['tenant_access_token']
base = 'P9L2bZrXbayewqs1QbEc0LaAnhh'

# Get listing table - search for connector/terminal products
url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/tblmMBLhbhQ5ExL2/records?page_size=100'
headers = {'Authorization': f'Bearer {token}'}
d = json.loads(urlopen(Request(url, headers=headers)).read())
items = d['data'].get('items', [])
total = d['data'].get('total', 0)
print(f'Listing table: {len(items)} loaded / {total} total')

# Show brands in first 100
brands = {}
spade_items = []
for item in items:
    f = item['fields']
    b = f.get('卖家/品牌', '?')
    brands[b] = brands.get(b, 0) + 1
    pname = str(f.get('品名', '')).lower()
    title = str(f.get('标题', '')).lower()
    if any(kw in pname + title for kw in ['spade', 'connector', 'terminal', 'quick disconnect']):
        spade_items.append(f)

print(f'\nTop brands:')
for b, c in sorted(brands.items(), key=lambda x: -x[1])[:15]:
    print(f'  {b}: {c}')

print(f'\nConnector/terminal products: {len(spade_items)}')
for f in spade_items[:10]:
    print(f"  {f.get('ASIN','?')} | {f.get('卖家/品牌','?')} | {str(f.get('品名','?'))[:60]}")
    print(f"    售价: {f.get('售价','?')} | 评分: {f.get('评分','?')} | 评论: {f.get('评论数','?')}")
    # Show bullet 1
    b1 = str(f.get('五点1', ''))[:80]
    if b1:
        print(f"    五点1: {b1}")

# Get Alexa table
url2 = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/tblSlh97FgzK4wCc/records?page_size=50'
d2 = json.loads(urlopen(Request(url2, headers=headers)).read())
alexa_items = d2['data'].get('items', [])
print(f'\nAlexa table: {len(alexa_items)} loaded / {d2["data"].get("total",0)} total')
for item in alexa_items[:5]:
    f = item['fields']
    print(f"  {f.get('ASIN','?')} | {str(f.get('品名','?'))[:50]}")
    for i in range(1, 5):
        q = f.get(f'问题{i}', '')
        if q:
            print(f"    Q{i}: {q[:120]}")

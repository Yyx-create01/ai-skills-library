"""拉取飞书 listing 表中混装品类本品+竞品的真实数据"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')
from urllib.request import Request, urlopen

creds = json.load(open('c:/Users/Administrator/.feishu_config.json'))
tok = json.loads(urlopen(Request(
    'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
    data=json.dumps({'app_id': creds['app_id'], 'app_secret': creds['app_secret']}).encode(),
    headers={'Content-Type': 'application/json'})).read())
token = tok.get('tenant_access_token')
print('token:', 'OK' if token else tok)

base = 'P9L2bZrXbayewqs1QbEc0LaAnhh'
table = 'tblmMBLhbhQ5ExL2'
headers = {'Authorization': f'Bearer {token}'}

# paginate all records
all_items = []
page_token = None
while True:
    url = f'https://open.feishu.cn/open-apis/bitable/v1/apps/{base}/tables/{table}/records?page_size=500'
    if page_token:
        url += f'&page_token={page_token}'
    d = json.loads(urlopen(Request(url, headers=headers)).read())
    all_items.extend(d['data'].get('items', []))
    if d['data'].get('has_more'):
        page_token = d['data'].get('page_token')
    else:
        break

print(f'总记录: {len(all_items)}')
if all_items:
    print('字段名:', list(all_items[0]['fields'].keys()))

# save raw
json.dump(all_items, open('data/feishu_listing_raw.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('已保存 data/feishu_listing_raw.json')

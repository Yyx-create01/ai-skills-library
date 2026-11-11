"""扫描报告中所有基于抽样推算的比率型结论"""
import json, sys, re
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open('output/盒装混装热缩-v3-07.08/deep_voc_data.json', encoding='utf-8'))

def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + '/' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + f'[{i}]')
    elif isinstance(o, str):
        yield path, o

pats = ['3.96', '18.1%', '差评率', '好评率', '3.05', '3.22', '3.84', '品类最低', '品类中上',
        '204条', '1,049', '1049', '75.5%', '49%', '差评密度']
seen = set()
for p, v in walk(d):
    for pat in pats:
        if pat in v and (p, pat) not in seen:
            seen.add((p, pat))
            i = v.find(pat)
            snippet = re.sub(r'<[^>]+>', '', v[max(0, i-30):i+40])
            print(f'[{pat}] {p}')
            print(f'     ...{snippet}...')

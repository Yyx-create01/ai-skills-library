"""定位残留的旧错误数据"""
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

for p, v in walk(d):
    for b in ['3.96', '3.05', '最不差']:
        if b in v:
            i = v.find(b)
            snip = re.sub(r'<[^>]+>', '', v[max(0, i-45):i+45])
            print(f'[{b}] {p}')
            print(f'     ...{snip}...')

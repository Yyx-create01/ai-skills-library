"""对照飞书事实基准，扫描报告中所有产品规格/构成/材质类论断"""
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

# 涉及产品事实的关键词：规格/构成/材质/工艺/数量
fact_kws = [
    'AWG', 'awg', 'gauge', '线规', '端子类型', 'butt', 'Butt', 'ring', 'Ring', 'fork', 'Fork',
    'spade', 'Spade', 'hook', 'Hook', '铜', 'copper', '镀锡', 'tinned', '材质', '壁厚', 'barrel',
    '收缩比', '3:1', '2:1', '胶', 'adhesive', '钎焊', 'brazed', '520', '颜色', '红', '蓝', '黄',
    '24种', '24Size', '规格', '配比', '数量'
]
seen = set()
for p, v in walk(d):
    for kw in fact_kws:
        if kw in v:
            key = p
            if key in seen:
                continue
            seen.add(key)
            plain = re.sub(r'<[^>]+>', ' ', v)
            plain = re.sub(r'\s+', ' ', plain).strip()
            print(f'### {p}')
            print(f'  {plain[:260]}')
            print()
            break

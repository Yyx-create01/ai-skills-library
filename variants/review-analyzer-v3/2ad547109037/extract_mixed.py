"""提取混装本品+竞品的真实飞书数据"""
import json, sys
sys.stdout.reconfigure(encoding='utf-8')

items = json.load(open('data/feishu_listing_raw.json', encoding='utf-8'))

def txt(v):
    if isinstance(v, list):
        return ' '.join(txt(x) for x in v)
    if isinstance(v, dict):
        return v.get('text', v.get('link', ''))
    return str(v) if v is not None else ''

mixed = {
    'B08JGFGQXL': '本品haisstronica',
    'B0BFW5LLQ6': 'Kuject',
    'B07ZPD8V5W': 'TICONN',
    'B0CYM3J44Q': 'Oiojuct',
    'B0C6KDLC6R': 'Twippo',
    'B09KBF7T6R': 'haisstronica蓝黄盒',
}

found = {}
for it in items:
    f = it['fields']
    asin = txt(f.get('ASIN', ''))
    for a in mixed:
        if a in asin:
            found[a] = f

print(f'找到 {len(found)}/{len(mixed)} 个目标ASIN\n')
result = {}
for a, label in mixed.items():
    if a in found:
        f = found[a]
        rec = {
            'label': label,
            '品牌': txt(f.get('品牌')),
            '品类': txt(f.get('品类')),
            '售价': txt(f.get('售价')),
            '原价': txt(f.get('原价')),
            '评分': txt(f.get('评分')),
            '评论数': txt(f.get('评论数')),
            'BSR大类': txt(f.get('BSR大类排名')),
            '子类排名': txt(f.get('子类排名')),
            '子类目': txt(f.get('子类目')),
            '图片数': txt(f.get('图片数')),
            'A+内容': txt(f.get('A+内容')),
            '主图URL': txt(f.get('主图URL')),
            '标题': txt(f.get('标题'))[:120],
        }
        result[a] = rec
        print(f'=== {a} ({label}) ===')
        for k, v in rec.items():
            if k not in ('label', '标题', '主图URL'):
                print(f'  {k}: {v}')
        print()
    else:
        print(f'=== {a} ({label}) — 未在飞书表中找到 ===\n')

json.dump(result, open('data/feishu_mixed_real.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('已保存 data/feishu_mixed_real.json')

"""Dependency-free search of the unified, source-preserving Amazon catalog."""
from pathlib import Path
import argparse, hashlib, json, re

BASE=Path(__file__).resolve().parent
ALIASES={
 'acos':['acos','花费结构','成本'], '否词':['否词','否定','negative'],
 '低曝光':['低曝光','曝光不足','low-impression'], '自然单':['自然单','自然增量','organic'],
 '卖点':['卖点','功效','利益','benefit'], '选品':['选品','product research'],
 '广告位':['广告位','placement','位置'], 'a+':['a+','aplus'],
 '方法卡':['method-card'], 'hanna':['hanna'], 'apollo':['apollo','阿波罗']}

def search(catalog,query,kind=None,source=None,scenario=None,limit=15):
    terms=re.split(r'\s+',query.strip().lower()) if query.strip() else []
    hits=[]
    for r in catalog['records']:
        if kind and r['kind']!=kind:continue
        if source and source.lower() not in r['source'].lower():continue
        if scenario and scenario not in r['scenarios']:continue
        high=' '.join([r['id'],r['title'],r['source'],r['kind'],r.get('summary',''),r.get('inputs',''),*r.get('scenario_names',[]),json.dumps(r.get('reader',{}),ensure_ascii=False)]).lower()
        low=r.get('content','').lower();score=0
        normalized=''.join(query.lower().split())
        if normalized and any(normalized==''.join(alias.lower().split()) for alias in r.get('query_names', [])):
            hits.append((200, r))
            continue
        for term in terms:
            variants=ALIASES.get(term,[term])
            matches=[(30 if v in r['title'].lower() else 12 if v in high else 2 if v in low else 0) for v in variants]
            best=max(matches)
            if not best:break
            score+=best
        else:
            if query.lower()==r['id'].lower():score+=200
            hits.append((score+(2 if r['kind']=='method-card' else 0),r))
    hits.sort(key=lambda x:(-x[0],x[1]['id']))
    return [r for _,r in hits[:limit]]

def verify(catalog):
    ids=set()
    for r in catalog['records']:
        assert r['id'] not in ids,'duplicate ID';ids.add(r['id'])
        assert hashlib.sha256(r['content'].encode()).hexdigest()==r['content_sha256'],r['id']
        assert re.search(r'/blob/[0-9a-f]{40}/',r['source_url']),r['id']
    assert all(set(r['relation_ids'])<=ids for r in catalog['records'])
    return {'verified':True,'records':len(ids),'source_commit':catalog['source_commit'],'scope':'embedded content integrity and references; not business effectiveness'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('query',nargs='*');p.add_argument('--kind');p.add_argument('--source');p.add_argument('--scenario');p.add_argument('--limit',type=int,default=15)
    p.add_argument('--json',action='store_true');p.add_argument('--verify',action='store_true');p.add_argument('--private',action='store_true',help='include local-only filename inventory, when present')
    a=p.parse_args();c=json.loads((BASE/'catalog.json').read_text(encoding='utf-8'))
    if a.verify:print(json.dumps(verify(c),ensure_ascii=False));return
    if a.private:
        f=BASE/'private-cases.json'
        if not f.is_file():p.error('Local-only inventory is not present in this checkout')
        c['records']+=json.loads(f.read_text(encoding='utf-8'))['records']
    results=search(c,' '.join(a.query),a.kind,a.source,a.scenario,a.limit)
    if a.json:print(json.dumps([{k:v for k,v in r.items() if k!='content'} for r in results],ensure_ascii=False,indent=2));return
    for r in results:
        print(f"{r['id']} | {r['title']} | {r['source']} | {r['kind']}")
        print(r.get('summary','')[:260]);print(r['source_url']);print()
    if not results:print('未找到匹配项；可缩短检索词或分别查询。')
if __name__=='__main__':main()

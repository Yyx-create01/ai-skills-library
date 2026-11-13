#!/usr/bin/env python3
"""Compare confirmed snapshots locally. No fetching, scheduler or messaging."""
from __future__ import annotations
import argparse
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3

FIELDS={'title','price','buy_box','seller','delivery','bullets','category','variants',
        'rating','review_count','availability'}


def compare(snapshot, db_path):
    asin=str(snapshot.get('asin','')).upper()
    if not re.fullmatch(r'[A-Z0-9]{10}',asin): raise ValueError('Invalid ASIN')
    for key in ['site','delivery_context','captured_at']:
        if not isinstance(snapshot.get(key),str) or not snapshot[key].strip():
            raise ValueError(f'Missing {key}')
    captured=datetime.fromisoformat(snapshot['captured_at'])
    if captured.tzinfo is None: raise ValueError('captured_at must include timezone')
    result={'asin':asin,'site':snapshot['site'],'delivery_context':snapshot['delivery_context'],
            'captured_at':snapshot['captured_at'],'status':'not_compared','changes':[]}
    if snapshot.get('page_status')!='ok':
        return dict(result,status='collection_issue',detail='Page not confirmed healthy; baseline unchanged')
    if snapshot.get('identity_confirmed') is not True or str(snapshot.get('observed_asin','')).upper()!=asin:
        return dict(result,status='identity_review',detail='Observed identity not verified; baseline unchanged')
    fields=snapshot.get('fields')
    if not isinstance(fields,dict) or set(fields)-FIELDS: raise ValueError('Invalid fields')
    valid={k:v for k,v in fields.items() if v is not None and v!='' and v!=[] and v!={}}
    if not isinstance(valid.get('title'),str) or not valid['title'].strip() or len(valid)<2:
        return dict(result,status='incomplete',detail='Need title and another observed field; baseline unchanged')
    key=json.dumps([asin,snapshot['site'].upper(),snapshot['delivery_context']],ensure_ascii=False)
    db_path=Path(db_path); db_path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS baseline (scope TEXT PRIMARY KEY, captured TEXT NOT NULL, fields TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, scope TEXT NOT NULL, captured TEXT NOT NULL, payload TEXT NOT NULL)')
        row=conn.execute('SELECT captured,fields FROM baseline WHERE scope=?',(key,)).fetchone()
        old=json.loads(row[1]) if row else {}
        if row and captured<=datetime.fromisoformat(row[0]):
            return dict(result,status='stale_snapshot',detail='Older or same-time snapshot; baseline unchanged')
        changes=[{'field':k,'before':old[k],'after':v} for k,v in valid.items() if k in old and old[k]!=v] if row else []
        merged=dict(old,**valid)
        result.update(status='changed' if changes else 'unchanged' if row else 'baseline_created',
                      changes=changes,missing_fields=sorted(set(old)-set(valid)),observed_fields=sorted(valid))
        conn.execute('INSERT OR REPLACE INTO baseline VALUES (?,?,?)',(key,snapshot['captured_at'],json.dumps(merged,ensure_ascii=False)))
        conn.execute('INSERT INTO events(scope,captured,payload) VALUES (?,?,?)',(key,snapshot['captured_at'],json.dumps(result,ensure_ascii=False)))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('snapshot');p.add_argument('--db',required=True);p.add_argument('--output',required=True)
    args=p.parse_args()
    result=compare(json.loads(Path(args.snapshot).read_text(encoding='utf-8-sig')),args.db)
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(result['status'])

if __name__=='__main__': main()

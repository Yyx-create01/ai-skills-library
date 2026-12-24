"""Read-only Feishu library -> frozen research inputs (stdlib only).

Config format and source boundaries: ../references/competitor-library.md.
Never marks new reviews as semantically analyzed and never writes Feishu.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def text(value):
    if value is None:
        return ''
    if isinstance(value, list):
        return ''.join(text(v) for v in value)
    if isinstance(value, dict):
        return text(value.get('text', value.get('value', '')))
    return str(value)


def digest(title, body):
    # Whitespace-only differences need no semantic rereview; retain raw fields separately.
    normalized = [' '.join(text(x).split()) for x in (title, body)]
    return hashlib.sha256(json.dumps(normalized, ensure_ascii=False).encode()).hexdigest()


def asins(value):
    return set(re.findall(r'\b[A-Z0-9]{10}\b', text(value).upper()))


def field_equal(left, right):
    # Feishu omits empty text fields on readback.
    if left in (None, '') and right in (None, ''):
        return True
    return left == right


class Client:
    def __init__(self, env_file=None):
        env = dict(os.environ)
        if env_file:
            for line in Path(env_file).read_text('utf-8-sig').splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    key, value = line.split('=', 1)
                    env[key.strip()] = value.strip().strip('\"').strip("'")
        auth = self.request('auth/v3/tenant_access_token/internal', {
            'app_id': env['FEISHU_APP_ID'], 'app_secret': env['FEISHU_APP_SECRET']})
        self.token = auth['tenant_access_token']

    def request(self, path, payload=None):
        headers = {'Content-Type': 'application/json; charset=utf-8'}
        if hasattr(self, 'token'):
            headers['Authorization'] = 'Bearer ' + self.token
        req = Request('https://open.feishu.cn/open-apis/' + path,
                      data=None if payload is None else json.dumps(payload).encode(),
                      headers=headers, method='GET' if payload is None else 'POST')
        with urlopen(req, timeout=60) as response:
            result = json.load(response)
        if result.get('code', 0):
            raise RuntimeError('Feishu code ' + str(result['code']) + ': ' + result.get('msg', ''))
        return result

    def records(self, spec, filter_formula=None):
        rows, seen = [], set()
        query = {'page_size': 100}
        if spec.get('view'):
            query['view_id'] = spec['view']
        if filter_formula:
            query['filter'] = filter_formula
        while True:
            data = self.request('bitable/v1/apps/' + spec['base'] + '/tables/' +
                                spec['table'] + '/records?' + urlencode(query))['data']
            rows.extend(data.get('items', []))
            if not data.get('has_more'):
                return rows
            cursor = data.get('page_token')
            if not cursor or cursor in seen:
                raise RuntimeError('Missing or repeated pagination cursor')
            seen.add(cursor)
            query['page_token'] = cursor


def export(config, client, out):
    scope = {x.upper() for x in config['asins']}
    if not scope or any(not re.fullmatch(r'[A-Z0-9]{10}', x) for x in scope):
        raise ValueError('Explicit valid ASIN scope required')
    site = config['site']
    source = config['review_source']
    # Source field name is configuration, never raw formula input from a query.
    source_asin = source.get('asin_field', 'ASIN')
    if any(c in source_asin for c in '[]\"\\'):
        raise ValueError('Unsupported ASIN field name')
    source_rows = []
    for offset in range(0, len(scope), 20):
        chunk = sorted(scope)[offset:offset + 20]
        formula = 'OR(' + ','.join('CurrentValue.[' + source_asin + ']="' + a + '"' for a in chunk) + ')'
        source_rows.extend(client.records(source, formula))
    source_rows = list({r['record_id']: r for r in source_rows}.values())
    raw_tables = {name: client.records(spec) for name, spec in config['library_tables'].items()}
    products = [r for r in raw_tables['products'] if text(r['fields'].get('站点')) == site
                and asins(r['fields'].get('ASIN')) & scope]
    product_ids = {r['record_id'] for r in products}

    def scoped(row):
        fields = row['fields']
        if (asins(fields.get('ASIN')) | asins(fields.get('采集入口ASIN'))) & scope:
            return True
        for key in ('关联商品', '关联商品（采集入口）'):
            value = fields.get(key, [])
            if isinstance(value, list):
                for entry in value:
                    ids = [entry] if isinstance(entry, str) else entry.get('record_ids', [entry.get('record_id')])
                    if product_ids.intersection(ids):
                        return True
        return False

    selected = {'products': products}
    for name, rows in raw_tables.items():
        if name != 'products':
            # Relations can be rich objects in responses: preserve unmatched rows separately.
            selected[name] = [r for r in rows if scoped(r)]
    evidence = selected.get('evidence', [])
    old = {}
    for row in evidence:
        rid = text(row['fields'].get('亚马逊评论ID')).strip()
        if rid:
            old.setdefault(rid, []).append(row)
    groups, quarantine, rejected = {}, [], Counter()
    for row in source_rows:
        fields = row['fields']
        market = text(fields.get(source.get('site_field', '市场'))).strip()
        mapped = config.get('site_aliases', {}).get(market, market)
        if mapped != site:
            rejected[market or '未明确'] += 1
            continue
        if not asins(fields.get(source_asin)) & scope:
            rejected['ASIN不在范围'] += 1
            continue
        rid = text(fields.get('亚马逊评论ID')).strip()
        if not rid:
            quarantine.append(row)
            continue
        groups.setdefault(rid, []).append(row)
    merged, queue = [], []
    for rid, rows in sorted(groups.items()):
        versions = {digest(r['fields'].get('评论标题'), r['fields'].get('评论正文')) for r in rows}
        prior = old.get(rid, [])
        matching = [r for r in prior if digest(r['fields'].get('标题原文'),
                                              r['fields'].get('正文原文')) in versions]
        qualified = [r for r in matching if text(r['fields'].get('复核状态')) == '已逐条复核']
        body = any(text(r['fields'].get('评论正文')).strip() for r in rows)
        status = ('源内原文冲突' if len(versions) > 1 else
                  '缺正文' if not body else
                  '可复用已复核底表' if qualified else
                  '原文变更需重审' if prior and not matching else '待逐条语义分析或补标')
        item = {'key': site + '|' + rid, 'review_id': rid, 'status': status,
                'source_hashes': sorted(versions), 'source_records': rows,
                'source_urls': [source['url'].split('?')[0] + '?table=' + source['table'] +
                                '&record=' + r['record_id'] for r in rows],
                'existing_evidence': prior,
                'entry_asins': sorted(set().union(*(asins(r['fields'].get(source_asin)) for r in rows))),
                'variant_attribution': '采集入口；具体购买变体以原文另核'}
        merged.append(item)
        if status != '可复用已复核底表':
            queue.append(item)
    count = Counter(r['status'] for r in merged)
    coverage = {'site': site, 'scope_asins': len(scope), 'source_rows_in_asin_scope': len(source_rows),
                'deduplicated_review_ids': len(groups), 'missing_id_records': len(quarantine),
                'statuses': dict(count), 'rejected_market_or_scope': dict(rejected),
                'existing_evidence_records': len(evidence),
                'existing_ids_absent_from_source': sorted(set(old) - set(groups)),
                'warning': '可复用仅核验原文一致及已有复核状态；报告仍须核对本轮要求字段。缺正文及原文冲突不计已完成。'}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    files = dict(selected, reviews=merged, semantic_queue=queue, review_coverage=coverage,
                 missing_id_records=quarantine, raw_review_source=source_rows)
    checksums = {}
    for name, value in files.items():
        data = json.dumps(value, ensure_ascii=False, indent=2).encode('utf-8')
        filename = name + '.json'
        (out / filename).write_bytes(data)
        checksums[filename] = hashlib.sha256(data).hexdigest()
    manifest = {'exported_at_utc': datetime.now(timezone.utc).isoformat(),
                'project': config['project'], 'site': site, 'asins': sorted(scope),
                'market_window': config.get('market_window', '未指定；不可由导出日推断'),
                'review_source': source, 'library_tables': config['library_tables'],
                'sha256': checksums, 'source_write_operations': 0,
                'unscoped_library_rows': {k: len(v) - len(selected[k]) for k, v in raw_tables.items()}}
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), 'utf8')
    return coverage


def sync_reviews(config, client, snapshot, apply=False):
    """Link raw source into evidence table; keep semantic fields and prior originals intact."""
    snapshot = Path(snapshot)
    manifest = json.loads((snapshot / 'manifest.json').read_text('utf8'))
    if manifest['site'] != config['site'] or set(manifest['asins']) != set(config['asins']):
        raise ValueError('Snapshot does not match configured scope')
    for filename, expected in manifest['sha256'].items():
        if hashlib.sha256((snapshot / filename).read_bytes()).hexdigest() != expected:
            raise ValueError('Snapshot checksum mismatch: ' + filename)
    reviews = json.loads((snapshot / 'reviews.json').read_text('utf8'))
    spec = config['library_tables']['evidence']
    path = 'bitable/v1/apps/' + spec['base'] + '/tables/' + spec['table']
    # Read again before writes: snapshot IDs or content may have changed meanwhile.
    existing = client.records(spec)
    products = client.records(config['library_tables']['products'])
    product_lookup = {}
    sites_by_asin = {}
    for row in products:
        f = row['fields']
        site = text(f.get('站点'))
        for asin in asins(f.get('ASIN')):
            sites_by_asin.setdefault(asin, set()).add(site)
            product_lookup[(site, asin)] = row['record_id']
    index = {}
    for row in existing:
        fields = row['fields']
        rid = text(fields.get('亚马逊评论ID')).strip()
        site = text(fields.get('评论站点'))
        if not site:
            inferred = set().union(*(sites_by_asin.get(a, set())
                                     for a in asins(fields.get('采集入口ASIN'))))
            site = next(iter(inferred)) if len(inferred) == 1 else ''
        if rid and not site and any(r['review_id'] == rid for r in reviews):
            raise ValueError('Existing review site is ambiguous: ' + rid)
        if rid and site:
            key = (site, rid)
            if key in index:
                raise ValueError('Duplicate existing review key: ' + str(key))
            index[key] = row
    updates, creates = [], []
    stamp = int(datetime.now(timezone.utc).timestamp() * 1000)
    for item in reviews:
        if len(item['source_hashes']) != 1:
            continue  # Conflicting source copies remain in queue; do not pick one silently.
        source = item['source_records'][0]['fields']
        prior = index.get((config['site'], item['review_id']))
        pf = prior['fields'] if prior else {}
        title, body = text(source.get('评论标题')), text(source.get('评论正文'))
        same = prior is not None and digest(pf.get('标题原文'), pf.get('正文原文')) == digest(title, body)
        state = '已关联原文一致' if same else '来源原文变化需重审' if prior else '新增待逐条分析'
        fields = {'评论站点': config['site'], '来源记录链接': '\n'.join(item['source_urls']),
                  '来源记录ID': '\n'.join(r['record_id'] for r in item['source_records']),
                  '来源原文哈希': digest(title, body), '当前来源标题': title,
                  '当前来源正文': body, '评论同步状态': state,
                  '来源采集批次': text(source.get('采集批次')),
                  '来源图片链接': text(source.get('图片链接')),
                  '来源图片附件索引': json.dumps(source.get('评论图片', []), ensure_ascii=False)}
        if source.get('采集日期') is not None:
            fields['来源采集日期'] = source['采集日期']
        if not prior:
            entry = item['entry_asins']
            fields.update({'证据编号': 'SYNC|' + item['key'], '亚马逊评论ID': item['review_id'],
                           '采集入口ASIN': '、'.join(entry), '标题原文': title, '正文原文': body,
                           '复核状态': '待核原文' if body else '标题无正文',
                           '关联商品（采集入口）': sorted({product_lookup[(config['site'], a)]
                                                     for a in entry if (config['site'], a) in product_lookup})})
            for src, dst in [('评论日期', '评论日期'), ('采集日期', '采集日期')]:
                if source.get(src) is not None:
                    fields[dst] = source[src]
            # Cross-base attachment file_tokens are not copied as target attachments.
            creates.append({'fields': fields})
        else:
            if not same:
                fields['复核状态'] = '待核原文'
            changed = {k: v for k, v in fields.items() if not field_equal(pf.get(k), v)}
            if changed:
                changed['评论同步日期'] = stamp
                updates.append({'record_id': prior['record_id'], 'fields': changed})
    result = {'creates': len(creates), 'updates': len(updates),
              'source_conflicts_skipped': sum(len(i['source_hashes']) != 1 for i in reviews),
              'applied': apply, 'source_writes': 0}
    if apply:
        fields_now = client.request(path + '/fields?page_size=100')['data'].get('items', [])
        have = {f['field_name'] for f in fields_now}
        extra = ['评论站点', '来源记录链接', '来源记录ID', '来源原文哈希', '当前来源标题',
                 '当前来源正文', '评论同步状态', '来源采集批次', '来源图片链接', '来源图片附件索引']
        # Back up the live records before any mutation; do not overwrite an earlier run.
        backup = snapshot.parent / (snapshot.name + '-sync-backup-' + str(stamp) + '.json')
        backup.write_text(json.dumps(existing, ensure_ascii=False, indent=2), 'utf8')
        for name in extra + ['来源采集日期', '评论同步日期']:
            if name not in have:
                client.request(path + '/fields', {'field_name': name,
                                                 'type': 5 if name.endswith('日期') else 1})
        for operation, rows in [('batch_create', creates), ('batch_update', updates)]:
            for start in range(0, len(rows), 100):
                client.request(path + '/records/' + operation, {'records': rows[start:start + 100]})
        after = client.records(spec)
        by_id = {r['record_id']: r for r in after}
        if len(after) != len(existing) + len(creates):
            raise RuntimeError('Record count readback mismatch; inspect live state before retry')
        for row in updates:
            if any(not field_equal(by_id[row['record_id']]['fields'].get(k), v) for k, v in row['fields'].items()):
                raise RuntimeError('Updated fields readback mismatch; inspect before retry')
        result['verified_records'] = len(after)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    parser.add_argument('--env-file', help='Local credential file; never copy to a report or repository')
    parser.add_argument('--out', required=True, help='New directory only; previous research snapshots are preserved')
    parser.add_argument('--sync-reviews', action='store_true', help='Use an existing --out snapshot to plan source linkage')
    parser.add_argument('--apply', action='store_true', help='Apply review sync only; source database remains read-only')
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text('utf-8-sig'))
    if args.apply and not args.sync_reviews:
        parser.error('--apply requires --sync-reviews')
    client = Client(args.env_file)
    result = sync_reviews(config, client, args.out, args.apply) if args.sync_reviews else export(config, client, args.out)
    print(json.dumps(result, ensure_ascii=False, indent=2))

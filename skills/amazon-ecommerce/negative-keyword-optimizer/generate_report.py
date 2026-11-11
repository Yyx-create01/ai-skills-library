#!/usr/bin/env python3
"""
Phase 3: Generate complete self-contained HTML report.
Reads all analysis results and produces the final deliverable.
"""
import csv
import json
import sys
import io
from datetime import datetime
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import PRODUCT, DATA_KW_CSV, DATA_ASIN_CSV, DATA_DATE_RANGE, DATA_PERIOD_DAYS

ACOS_RED = PRODUCT['margin']
ACOS_YELLOW = PRODUCT['margin'] * 1.5

def format_number(n):
    """Format number with commas."""
    try:
        n = float(n)
        if n >= 1000:
            return f"{n:,.0f}"
        return f"{n:.2f}"
    except (ValueError, TypeError):
        return str(n)

def format_currency(n):
    """Format as currency."""
    try:
        n = float(n)
        return f"${n:,.2f}"
    except (ValueError, TypeError):
        return str(n)

def load_keyword_results():
    try:
        with open('output/ai_filter_results.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print('ERROR: output/ai_filter_results.json not found. Run ai_filter.py first.')
        return {}

def load_asin_results():
    try:
        with open('output/asin_filter_results.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print('ERROR: output/asin_filter_results.json not found. Run asin_filter.py first.')
        return {}

def load_root_analysis():
    try:
        with open('output/word_root_analysis.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def escape_html(text):
    """Escape text for HTML."""
    if not text:
        return ''
    return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

def label_to_css_class(label):
    """Map label to CSS class."""
    if '🔴' in label or '紧急否定' in label:
        return 'danger'
    if '🟡' in label or '建议否定' in label:
        return 'warning'
    if '👀' in label or '观察' in label:
        return 'info'
    if '✅' in label or '保留' in label:
        return 'success'
    if '🛡️' in label or '核心词' in label:
        return 'core-protect'
    return ''

def label_badge(label):
    """Generate colored badge HTML."""
    cls = label_to_css_class(label)
    return f'<span class="badge badge-{cls}">{escape_html(label)}</span>'

def generate_kpi_cards(kw_data, asin_data):
    """Generate KPI summary cards."""
    # Aggregate from all data
    total_spend = 0
    total_sales = 0
    total_orders = 0
    total_clicks = 0

    csv_path = DATA_KW_CSV
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                total_spend += float(row.get('花费', 0))
                total_sales += float(row.get('广告销售额', 0))
                total_orders += int(row.get('广告订单', 0))
                total_clicks += int(row.get('点击', 0))
            except (ValueError, TypeError):
                pass

    asin_csv = DATA_ASIN_CSV
    if asin_csv:
        with open(asin_csv, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    total_spend += float(row.get('花费', 0))
                    total_sales += float(row.get('广告销售额', 0))
                    total_orders += int(row.get('广告订单', 0))
                    total_clicks += int(row.get('点击', 0))
                except (ValueError, TypeError):
                    pass

    total_acos = (total_spend / total_sales * 100) if total_sales > 0 else 0

    # Count labels
    emergency = 0
    suggest = 0
    watch = 0
    keep = 0

    for item in kw_data.get('flagged_items', []):
        ai_label = item.get('ai_label', '')
        if '🔴' in ai_label:
            emergency += 1
        elif '🟡' in ai_label:
            suggest += 1

    # Add rule screening counts
    rule_summary = kw_data.get('rule_screening_summary', {})
    watch = rule_summary.get('👀 观察', 0)
    keep = rule_summary.get('✅ 保留', 0)

    # Also count from ASIN data
    asin_rule = asin_data.get('rule_screening_summary', {})
    asin_emergency = asin_rule.get('🔴 需否定', 0) + asin_rule.get('🔴 需否定(擦边词)', 0)
    asin_watch = asin_rule.get('👀 观察', 0) + asin_rule.get('🟡 需否定/观察(边界)', 0) + asin_rule.get('🟡 需否定/观察(ACoS警戒)', 0)
    asin_keep = asin_rule.get('✅ 保留', 0)

    cards = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(total_spend)}</div>
            <div class="kpi-label">总花费</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{format_currency(total_sales)}</div>
            <div class="kpi-label">总销售额</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{total_acos:.1f}%</div>
            <div class="kpi-label">整体 ACoS</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{total_orders}</div>
            <div class="kpi-label">总订单</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{total_clicks:,}</div>
            <div class="kpi-label">总点击</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{emergency + suggest}</div>
            <div class="kpi-label">建议否定词</div>
        </div>
    </div>
    """
    return cards

def generate_summary_rows(kw_data, asin_data, asin_deep=None):
    """Generate summary classification table."""
    # Keywords
    kw_rule = kw_data.get('rule_screening_summary', {})
    kw_ai = kw_data.get('ai_filtering_summary', {})

    # Count from rule screening only: AI cannot downgrade 🔴 (protected by ai_filter fix),
    # and ai_filtering_summary may double-count the same items
    emergency = kw_rule.get('🔴 需否定', 0) + kw_rule.get('🔴 需否定(擦边词)', 0)
    suggest_neg = kw_rule.get('🟡 需否定/观察(边界)', 0) + kw_rule.get('🟡 需否定/观察(ACoS警戒)', 0)
    watch = kw_rule.get('👀 观察', 0)
    keep = kw_rule.get('✅ 保留', 0)

    # ASIN — count from deep analysis labels (the actual final classification)
    asin_emergency = 0
    asin_suggest = 0
    asin_watch = 0
    asin_keep = 0
    if asin_deep:
        for r in asin_deep.get('results', asin_deep.get('detailed_results', [])):
            lbl = r.get('label', r.get('final_label', ''))
            if '精准否定' in lbl:
                asin_emergency += 1
            elif '降价' in lbl or 'ACoS超标' in lbl or '建议移除' in lbl:
                asin_suggest += 1
            elif '观察' in lbl:
                asin_watch += 1
            elif '保留' in lbl or '自有品牌' in lbl:
                asin_keep += 1

    rows = f"""
    <table class="summary-table">
        <thead>
            <tr><th>报告类型</th><th>🔴 紧急否定</th><th>🟡 建议否定</th><th>👀 观察</th><th>✅ 保留</th><th>总计</th></tr>
        </thead>
        <tbody>
            <tr>
                <td>按搜索词</td>
                <td><span class="dot dot-danger"></span> {emergency}</td>
                <td><span class="dot dot-warning"></span> {suggest_neg}</td>
                <td><span class="dot dot-info"></span> {watch}</td>
                <td><span class="dot dot-success"></span> {keep}</td>
                <td>{emergency + suggest_neg + watch + keep}</td>
            </tr>
            <tr>
                <td>按 ASIN</td>
                <td><span class="dot dot-danger"></span> {asin_emergency}</td>
                <td><span class="dot dot-warning"></span> {asin_suggest}</td>
                <td><span class="dot dot-info"></span> {asin_watch}</td>
                <td><span class="dot dot-success"></span> {asin_keep}</td>
                <td>{asin_emergency + asin_suggest + asin_watch + asin_keep}</td>
            </tr>
        </tbody>
    </table>
    """
    return rows

def generate_negation_suggestions(kw_data):
    """Generate merged negation suggestions (🔴 urgent + 🟡 suggested) with severity column."""
    items = []
    for item in kw_data.get('flagged_items', []):
        ai_label = item.get('ai_label', '')
        if '🔴' in ai_label:
            items.append((item, '🔴 紧急'))
        elif '🟡' in ai_label:
            items.append((item, '🟡 建议'))

    if not items:
        return '<p class="empty-state">无需否定的搜索词</p>'

    rows = ''
    for item, severity in sorted(items, key=lambda x: (x[1] != '🔴 紧急', -float(x[0].get('spend', 0)))):
        spend = float(item.get('spend', 0))
        clicks = item.get('clicks', '0')
        orders = item.get('orders', '0')
        sales = float(item.get('sales', 0))
        acos = f"{(spend/sales*100):.1f}%" if sales > 0 else '-'
        st = escape_html(item['search_term'])
        reason = escape_html(item.get('ai_reason', ''))
        sev_class = 'badge-danger' if '紧急' in severity else 'badge-warning'

        rows += f"""
        <tr>
            <td class="term-cell">{st}</td>
            <td style="max-width:200px;word-break:break-all;">{escape_html(item.get('campaign', '-'))}</td>
            <td>{escape_html(item.get('match_type', '-'))}</td>
            <td class="num">{clicks}</td>
            <td class="num">{format_currency(spend)}</td>
            <td class="num">{orders}</td>
            <td class="num">{format_currency(sales)}</td>
            <td class="num">{acos}</td>
            <td style="font-size:12px;max-width:200px">{reason}</td>
            <td><span class="badge {sev_class}">{severity}</span></td>
            <td>广告组级</td>
        </tr>"""

    return f"""
    <table class="negate-table">
        <thead>
            <tr>
                <th>搜索词</th><th>广告活动</th><th>匹配方式</th><th>点击</th><th>花费</th><th>订单</th><th>销售额</th><th>ACoS</th><th>AI 判断理由</th><th>严重程度</th><th>否定层级</th>
            </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    """

def generate_converting_keywords(kw_data):
    csv_path = DATA_KW_CSV
    converting = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            st = row.get('用户搜索词', '').strip()
            if not st or row.get('用户搜索词是否否定', '').strip() == '精准否定':
                continue
            try:
                orders = int(row.get('广告订单', 0))
                sales = float(row.get('广告销售额', 0))
                spend = float(row.get('花费', 0))
                clicks = int(row.get('点击', 0))
            except (ValueError, TypeError):
                continue

            if orders > 0 and sales > 0:
                acos = (spend / sales * 100) if sales > 0 else 0
                converting.append({
                    'search_term': st,
                    'campaign': row.get('广告活动', ''),
                    'clicks': clicks,
                    'spend': spend,
                    'orders': orders,
                    'sales': sales,
                    'acos': acos,
                })

    # Sort by orders desc, take top 30
    converting.sort(key=lambda x: x['orders'], reverse=True)
    converting = converting[:30]

    if not converting:
        return '<p class="empty-state">无转化数据</p>'

    rows = ''
    for item in converting:
        rows += f"""
        <tr>
            <td class="term-cell">{escape_html(item['search_term'])}</td>
            <td style="max-width:200px;word-break:break-all;">{escape_html(item['campaign'])}</td>
            <td class="num">{item['clicks']}</td>
            <td class="num">{format_currency(item['spend'])}</td>
            <td class="num">{item['orders']}</td>
            <td class="num">{format_currency(item['sales'])}</td>
            <td class="num">{item['acos']:.1f}%</td>
            <td><span class="badge badge-success">出单词</span></td>
        </tr>"""

    return f"""
    <p class="section-note">以下为有转化的搜索词（Top 30，按订单数排序）。表现优秀的词建议加入手动精准投放。</p>
    <table class="convert-table">
        <thead>
            <tr><th>搜索词</th><th>广告活动</th><th>点击</th><th>花费</th><th>订单</th><th>销售额</th><th>ACoS</th><th>建议</th></tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    """

def load_converting_keywords_for_export():
    """Load converting keywords for export panel (ACoS < ACOS_YELLOW, orders > 0).
    Returns list of (search_term, spend, orders, recommendation) tuples."""
    csv_path = DATA_KW_CSV
    aggregated = {}  # key = search_term.lower()
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            st = row.get('用户搜索词', '').strip()
            if not st or row.get('用户搜索词是否否定', '').strip() == '精准否定':
                continue
            try:
                orders = int(row.get('广告订单', 0))
                sales = float(row.get('广告销售额', 0))
                spend = float(row.get('花费', 0))
            except (ValueError, TypeError):
                continue
            if orders <= 0 or sales <= 0:
                continue
            acos = spend / sales
            if acos >= ACOS_YELLOW:
                continue
            key = st.lower()
            if key not in aggregated:
                aggregated[key] = {'search_term': st, 'spend': spend, 'orders': orders}
            else:
                aggregated[key]['spend'] += spend
                aggregated[key]['orders'] += orders
    items = [(v['search_term'], round(v['spend'], 2), v['orders'], '高转化')
             for v in sorted(aggregated.values(), key=lambda x: x['orders'], reverse=True)]
    return items[:30]


def load_keyword_opportunities():
    """Discover converting search terms from non-exact-match (broad/phrase) spillover.
    These terms are already being reached by existing keywords but lack exact match
    targeting for better bid/budget control. Skips terms where the targeting keyword
    exactly matches the search term (those are already on precise targeting).
    Returns list of dicts with keys: search_term, spend, orders, sales, clicks, acos,
    targeting_keywords, match_types."""
    csv_path = DATA_KW_CSV
    aggregated = {}
    # Pass 1: find all search terms that already have exact match coverage
    exact_matched_terms = set()
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            match_type = row.get('匹配方式', '').strip().lower()
            targeting = row.get('投放', '').strip()
            search_term = row.get('用户搜索词', '').strip()
            if not search_term:
                continue
            # Exact match coverage: match_type is 'exact' OR targeting == search_term
            if match_type == 'exact':
                exact_matched_terms.add(search_term.lower())
            elif targeting and targeting.lower().strip() == search_term.lower().strip():
                exact_matched_terms.add(search_term.lower())
    # Pass 2: collect non-exact-match spillover terms
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('投放是否否定', '').strip() in ('精准否定', '词组否定'):
                continue
            if row.get('用户搜索词是否否定', '').strip() in ('精准否定', '词组否定'):
                continue
            match_type = row.get('匹配方式', '').strip()
            if not match_type or match_type == '--':
                continue
            targeting = row.get('投放', '').strip()
            search_term = row.get('用户搜索词', '').strip()
            if not targeting or not search_term:
                continue
            t_lower = targeting.lower().strip()
            s_lower = search_term.lower().strip()
            if match_type.lower() == 'exact' and t_lower == s_lower:
                continue  # already on exact match keyword — skip
            if s_lower in exact_matched_terms:
                continue  # this term already has exact match coverage elsewhere
            try:
                orders = int(row.get('广告订单', 0))
                sales = float(row.get('广告销售额', 0))
                spend = float(row.get('花费', 0))
                clicks = int(row.get('点击', 0))
            except (ValueError, TypeError):
                continue
            if orders <= 0 or sales <= 0:
                continue
            acos = spend / sales
            if acos >= ACOS_YELLOW:
                continue
            key = search_term.lower()
            if key not in aggregated:
                aggregated[key] = {
                    'search_term': search_term,
                    'spend': spend, 'orders': orders, 'sales': sales, 'clicks': clicks,
                    'targeting_keywords': {targeting},
                    'match_types': {match_type},
                }
            else:
                agg = aggregated[key]
                agg['spend'] += spend
                agg['orders'] += orders
                agg['sales'] += sales
                agg['clicks'] += clicks
                agg['targeting_keywords'].add(targeting)
                agg['match_types'].add(match_type)
    results = []
    for v in aggregated.values():
        acos = v['spend'] / v['sales'] if v['sales'] > 0 else float('inf')
        if acos >= ACOS_YELLOW:
            continue
        v['acos'] = acos
        v['targeting_keywords'] = ', '.join(sorted(v['targeting_keywords'])[:3])
        v['match_types'] = ', '.join(sorted(v['match_types']))
        results.append(v)
    results.sort(key=lambda x: x['orders'], reverse=True)
    return results[:20]


def generate_click_no_order_section(kw_data, nc_data, conv_root_data):
    """Generate 💸 点击不出单 + 语义不相关 section — cross-referenced with root collision analysis."""
    items = kw_data.get('click_no_order_irrelevant', [])
    if not items:
        return ''

    total_spend = sum(r['spend'] for r in items)
    total_clicks = sum(r['clicks'] for r in items)

    # Deduplicate by search term
    seen = set()
    unique_items = []
    for r in items:
        st = r['search_term'].strip().lower()
        if st not in seen:
            seen.add(st)
            unique_items.append(r)
    items = unique_items

    # Build root → safety lookup from word_root_analysis DECISIONS (not raw counts)
    # Trust the root analysis: if it decided "词组否定", the root is safe
    # If it decided "关注" or "精准否定", the root has collision risk
    phrase_safe_roots = set()   # roots vetted as safe for phrase negation
    phrase_risky_roots = {}     # roots with collision risk → why
    if nc_data:
        for r in nc_data.get('phrase_negate_safe', []):
            phrase_safe_roots.add(r['root'].lower())
        for r in nc_data.get('phrase_negate_cautious', []):
            phrase_safe_roots.add(r['root'].lower())  # cautious = still phrase negate, just with caution
        for r in nc_data.get('watch_roots', []):
            phrase_risky_roots[r['root'].lower()] = r.get('recommendation', '好词冲突')
    if conv_root_data:
        for r in conv_root_data.get('phrase_negate', []):
            phrase_safe_roots.add(r['root'].lower())
        for r in conv_root_data.get('watch_roots', []):
            phrase_risky_roots[r['root'].lower()] = r.get('recommendation', '好词冲突')

    # Extract distinct root clusters from click-no-order items
    # Auto-extract 2-gram roots from the terms (not hardcoded)
    import re as _re_module
    from collections import Counter as _Counter

    # Extract all 2-3 word roots from the click-no-order terms
    _ngram_candidates = _Counter()
    _stop_words = {'for', 'the', 'and', 'with', 'non', 'kit', 'pcs', 'piece', 'awg',
                   'gauge', 'ga', 'type', 'size', 'wire', 'copper', 'tinned', 'crimp',
                   'set', 'pack', 'box', 'assortment', 'female', 'male', 'auto', 'electrical'}
    for item in items:
        words = item['search_term'].lower().split()
        for i in range(len(words)):
            for n in [2, 3]:
                if i + n <= len(words):
                    ngram = ' '.join(words[i:i+n])
                    # Skip if all words are stop words
                    if all(w in _stop_words for w in words[i:i+n]):
                        continue
                    # Skip if too generic (single character words)
                    if any(len(w) <= 1 for w in words[i:i+n]):
                        continue
                    _ngram_candidates[ngram] += 1

    # Filter: keep ngrams that appear in >= 2 terms and aren't overly generic
    _valid_ngrams = {ng for ng, cnt in _ngram_candidates.items()
                     if cnt >= 2 and len(ng.split()) >= 2}

    # Assign each term to its best-matching root cluster
    root_clusters = {}
    for item in items:
        st = item['search_term'].lower()
        # Find the longest matching ngram (prefer 3-gram over 2-gram)
        best_root = None
        best_len = 0
        for ng in _valid_ngrams:
            if ng in st:
                ng_len = len(ng.split())
                if ng_len > best_len or (ng_len == best_len and len(ng) > best_len):
                    best_root = ng
                    best_len = ng_len
        if best_root is None:
            best_root = 'other'
        if best_root not in root_clusters:
            root_clusters[best_root] = []
        root_clusters[best_root].append(item)

    # Merge sub-roots: if root A is fully contained in root B, merge A into B
    _merged = {}
    _sorted_roots = sorted(root_clusters.keys(), key=lambda r: -len(r))
    for root in _sorted_roots:
        if any(root in other and root != other for other in _sorted_roots):
            # This root is contained in a longer one — merge
            for other in _sorted_roots:
                if root in other and root != other and other in root_clusters:
                    root_clusters[other].extend(root_clusters[root])
                    break
        else:
            _merged[root] = root_clusters[root]
    root_clusters = _merged

    # Direct CSV check for roots NOT covered by word_root_analysis
    # Search raw data: does this root appear in any term with orders?
    _root_csv_check = {}
    _csv_rows = []
    with open(DATA_KW_CSV, 'r', encoding='utf-8-sig') as _f:
        _csv_rows = list(csv.DictReader(_f))

    for root in root_clusters:
        if root in phrase_safe_roots or root in phrase_risky_roots:
            continue  # Already covered by word_root_analysis
        # Check raw data
        _total_terms = 0
        _order_terms = 0
        _order_spend = 0.0
        for _row in _csv_rows:
            _st = (_row.get('用户搜索词', '') or '').lower().strip()
            if not _st or _st == '--':
                continue
            if root in _st:
                _total_terms += 1
                try:
                    _od = int(float(_row.get('广告订单', 0)))
                    _sp = float(_row.get('花费', 0))
                except:
                    _od, _sp = 0, 0.0
                if _od > 0:
                    _order_terms += 1
                    _order_spend += _sp
        _root_csv_check[root] = {
            'total_terms': _total_terms,
            'order_terms': _order_terms,
            'order_spend': _order_spend,
        }

    # Determine recommendation for each root cluster
    # Cross-reference with word_root_analysis decisions
    cluster_recs = {}
    for root, cluster_items in root_clusters.items():
        total = sum(r['spend'] for r in cluster_items)

        # Check: is this root vetted safe for phrase negation by word_root_analysis?
        is_safe_phrase = root in phrase_safe_roots
        # Or is a containing root safe? (e.g. 'butt' ⊂ 'butt connector' which is safe)
        for safe_root in phrase_safe_roots:
            if root in safe_root or safe_root in root:
                is_safe_phrase = True
                break

        # Check: does this root have collision risk?
        collision_reason = None
        for risky_root, reason in phrase_risky_roots.items():
            if root in risky_root or risky_root in root:
                collision_reason = reason
                break

        if is_safe_phrase and len(cluster_items) >= 2:
            cluster_recs[root] = ('safe_phrase', '词组否定 ✅ 词根分析已验证安全', len(cluster_items), total)
        elif is_safe_phrase and len(cluster_items) == 1:
            cluster_recs[root] = ('precise', '精准否定（仅1条，词组否效益不高）', len(cluster_items), total)
        elif collision_reason:
            cluster_recs[root] = ('precise_risky',
                                   f'⚠️ 精准否定 — 词组否会误伤: {collision_reason[:50]}',
                                   len(cluster_items), total)
        elif len(cluster_items) >= 2:
            # Not in word_root_analysis — check raw CSV data
            csv_info = _root_csv_check.get(root, {})
            if csv_info.get('order_terms', 0) == 0:
                cluster_recs[root] = ('safe_phrase',
                    f'词组否定 ✅ CSV查证: 全站{csv_info.get("total_terms", 0)}条含此根，0出单',
                    len(cluster_items), total)
            else:
                cluster_recs[root] = ('precise_risky',
                    f'⚠️ 精准否定 — CSV查证: {csv_info.get("order_terms", 0)}条出单${csv_info.get("order_spend", 0):.2f}',
                    len(cluster_items), total)
        else:
            cluster_recs[root] = ('precise', '精准否定（仅1条）', len(cluster_items), total)

    # Generate root-level recommendation summary
    root_summary_rows = ''
    for root, (rec_type, rec_text, count, spend) in sorted(cluster_recs.items(),
                                                            key=lambda x: -x[1][3]):
        badge = 'badge-success' if '安全' in rec_text else 'badge-warning'
        negate_type = '词组否定' if rec_type == 'safe_phrase' else '精准否定'
        root_summary_rows += f"""
        <tr>
            <td><strong>{escape_html(root)}</strong></td>
            <td class="num">{count}</td>
            <td class="num">{format_currency(spend)}</td>
            <td style="font-size:12px">{rec_text}</td>
            <td><span class="badge {badge}">{negate_type}</span></td>
        </tr>"""

    # Per-keyword detail rows
    detail_rows = ''
    for item in sorted(items, key=lambda x: x['spend'], reverse=True):
        st = escape_html(item['search_term'])
        label = item.get('label', '')
        sev_class = 'badge-danger' if '🔴' in label else 'badge-warning'
        reason = escape_html(item.get('reason', '')[:80])
        # Find which cluster and its recommendation
        item_root = None
        for root in root_clusters:
            if item in root_clusters[root]:
                item_root = root
                break
        rec = cluster_recs.get(item_root, ('precise', '精准否定', 1, 0))
        neg_type = '词组否定' if 'safe_phrase' in rec[0] else '精准否定'
        detail_rows += f"""
        <tr>
            <td class="term-cell">{st}</td>
            <td class="num">{item['clicks']}</td>
            <td class="num">{format_currency(item['spend'])}</td>
            <td class="num">0</td>
            <td style="font-size:12px;max-width:200px">{reason}</td>
            <td><span class="badge {sev_class}">{label}</span></td>
            <td>{neg_type}</td>
            <td>广告组级</td>
        </tr>"""

    safe_phrase_count = sum(1 for r, (t, _, _, _) in cluster_recs.items() if t == 'safe_phrase')
    safe_phrase_spend = sum(spend for _, (t, _, _, spend) in cluster_recs.items() if t == 'safe_phrase')

    return f"""
    <div class="section" style="border-left:3px solid #e67e22;">
        <h2>💸 点击不出单 + 语义不相关 <span class="badge badge-warning" style="margin-left:8px;">已联动词根分析</span></h2>
        <p class="section-note">
            这些词有实际<strong>点击消耗</strong>但零转化，且AI语义判断为<strong>明确不相关</strong>。
            已与<strong>出单词根聚合分析</strong>联动校验——
            {safe_phrase_count} 个词根可安全词组否定（省钱 <strong style="color:#27ae60;">${safe_phrase_spend:.2f}</strong>），
            其余建议精准否定以避免误伤好词。
        </p>

        <h3 style="margin-top:16px;">📊 词根联动建议（按词根聚合）</h3>
        <table class="negate-table">
            <thead>
                <tr>
                    <th>词根</th><th>覆盖词数</th><th>浪费金额</th><th>联动校验结果</th><th>建议操作</th>
                </tr>
            </thead>
            <tbody>{root_summary_rows}</tbody>
        </table>

        <h3 style="margin-top:16px;">📋 逐条明细</h3>
        <table class="negate-table">
            <thead>
                <tr>
                    <th>搜索词</th><th>点击</th><th>花费</th><th>订单</th><th>不相关原因</th><th>严重程度</th><th>否定类型</th><th>否定层级</th>
                </tr>
            </thead>
            <tbody>{detail_rows}</tbody>
        </table>
        <p class="section-note" style="margin-top:8px;">
            共 <strong>{len(items)}</strong> 条 | 浪费 <strong>${total_spend:.2f}</strong> / {total_clicks}次点击 |
            🔒 安全词组否定: <strong style="color:#27ae60;">{safe_phrase_count} 个词根</strong> |
            🎯 精准否定: <strong>{len(cluster_recs) - safe_phrase_count} 个词根</strong>
        </p>
    </div>
    """


def generate_opportunity_section(opportunities):
    """Generate HTML section for new keyword opportunities."""
    if not opportunities:
        return ''
    rows = ''
    for item in opportunities:
        acos_pct = item['acos'] * 100
        rows += f"""
        <tr>
            <td class="term-cell">{escape_html(item['search_term'])}</td>
            <td style="font-size:12px;">{escape_html(item.get('targeting_keywords', '-')[:45])}</td>
            <td style="font-size:11px;">{escape_html(item.get('match_types', '-'))}</td>
            <td class="num">{item['clicks']}</td>
            <td class="num">{format_currency(item['spend'])}</td>
            <td class="num">{item['orders']}</td>
            <td class="num">{format_currency(item['sales'])}</td>
            <td class="num">{acos_pct:.1f}%</td>
            <td><span class="badge badge-success">\U0001f4cc 建议添加精准匹配</span></td>
        </tr>"""
    return f"""
    <h2>\U0001f50d 新词投放机会（非精准匹配溢出词）</h2>
    <p class="section-note">以下搜索词通过广泛/词组匹配溢出产生订单，<strong>已被投放但非精准匹配</strong>。ACoS 健康（<{ACOS_YELLOW*100:.0f}%），建议添加为精准匹配关键词以更好地控制出价和预算。</p>
    <table class="convert-table">
        <thead>
            <tr><th>搜索词</th><th>来源投放词</th><th>匹配方式</th><th>点击</th><th>花费</th><th>订单</th><th>销售额</th><th>ACoS</th><th>建议</th></tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    """


def load_asin_deep_analysis():
    """Load the Dimension 6 deep analysis results."""
    try:
        with open('output/asin_deep_analysis.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def generate_asin_section(asin_data, deep_data):
    """Generate ASIN analysis section using Dimension 6 classification."""
    converting = asin_data.get('top_converting', [])

    # Normalize data fields (v1 uses 'spend'/'clicks'/'orders', v2 uses 'total_spend'/'total_clicks'/'total_orders')
    def sp(r):
        return r.get('total_spend', r.get('spend', 0))
    def cl(r):
        return r.get('total_clicks', r.get('clicks', 0))
    def od(r):
        return r.get('total_orders', r.get('orders', 0))
    def sa(r):
        return r.get('total_sales', r.get('sales', 0))
    def sig(r):
        s = r.get('signals', ['-'])
        if isinstance(s, list) and s:
            return s[0][:40]
        return str(s)[:40] if s else '-'
    def cat(r):
        return r.get('category', r.get('category_guess', '-'))
    def cat_html(r):
        raw = cat(r)
        return '<br>'.join(escape_html(line) for line in raw.split(chr(10)))
    def lbl(r):
        return r.get('label', r.get('final_label', ''))

    html = '<h2>商品投放 ASIN 分析</h2>'

    if not deep_data:
        html += '<p class="section-note">ASIN 深度分析数据不可用。</p>'
        return html

    # Helper: get targeting display string (handles both list and string)
    def tgt(r):
        t = r.get('targeting_types', r.get('targeting', '-'))
        if isinstance(t, list):
            return t[0][:35] if t else '-'
        return str(t)[:35]

    # Method banner
    html += f"""
    <div class="info-callout">
        <strong>分析方法：</strong>{deep_data.get('analysis_method', '')}。
        利用 <strong>四维竞品评分（功能替代性+价格区间+使用场景+类目节点）+ CPA/ACoS/花费 三指标判定</strong> 实现全自主判定。
    </div>
    """

    results = deep_data.get('results', deep_data.get('detailed_results', []))

    # Group by label (mutually exclusive — own-brand excluded from competitor groups)
    own_brand = [r for r in results if '自有品牌' in lbl(r)]
    confirmed_negate = [r for r in results if '精准否定' in lbl(r)]
    # Split by 4D competitor evaluation result
    true_comp_bid = [r for r in results if '直接竞品' in cat(r) and '降价' in lbl(r)]
    true_comp_keep = [r for r in results if '直接竞品' in cat(r) and '保留' in lbl(r)]
    # Suspected competitor: split healthy (CPA≤profit → 保留) vs needs-action
    suspected_comp_bid = [r for r in results if '疑似竞品' in cat(r) and '降价' in lbl(r)]
    suspected_comp_keep = [r for r in results if '疑似竞品' in cat(r) and '保留' in lbl(r)]
    # Non-competitor: split healthy (CPA≤profit) vs needs-action (CPA超标)
    non_comp_cross_sale = [r for r in results if '非竞品' in cat(r) and '交叉销售' in cat(r) and '保留' not in lbl(r)]
    non_comp_keep = [r for r in results if '非竞品' in cat(r) and '交叉销售' in cat(r) and '保留' in lbl(r)]
    # Catch-all for 降价观察 items not fitting the above
    other_lower_bid = [r for r in results if '降价' in lbl(r) and '自有品牌' not in lbl(r)
                       and r not in true_comp_bid and r not in suspected_comp_bid and r not in non_comp_cross_sale]
    # Section A: Auto-confirmed negation
    if confirmed_negate:
        html += '<h3>A. 系统判定 — 建议精准否定</h3>'
        html += '<p class="section-note">以下 ASIN 花费超止损线且零转化，系统判定为应否定。<strong>建议在对应广告活动中添加精准否定。</strong></p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>广告组数</th><th>判定依据</th><th>建议操作</th></tr></thead><tbody>'
        for r in sorted(confirmed_negate, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{od(r)}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td><span class="badge badge-danger">{cat_html(r)}</span></td>
                <td><strong>精准否定（广告组级）</strong></td>
            </tr>"""
        html += '</tbody></table>'

    # Section D: True competitors — bid adjustment
    if true_comp_bid:
        html += '<h3>D. 直接竞品（4D评分≥5）— 降价观察</h3>'
        html += '<p class="section-note">以下 ASIN 经<strong>四维竞品评估确认</strong>为直接竞品（功能替代性+价格+场景+类目综合评分≥5/6）。ACoS 偏高或零转化，问题在竞价/广告位/产品力。<strong>不否定——降低竞价后继续观察。</strong></p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>广告组</th><th>验证结果</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(true_comp_bid, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            acos_val = (sp(r) / s_val * 100) if s_val > 0 else 0
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{od(r)}</td>
                <td class="num">{acos_val:.1f}%</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td class="cell-trunc" title="{escape_html(cat(r).replace(chr(10), " "))}">{cat_html(r)}</td>
                <td><span class="badge badge-info">降价观察</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section D2: Suspected competitors (score 3-4) — ACoS超标需降价
    if suspected_comp_bid:
        html += '<h3>D2. 疑似竞品（4D评分3-4）— ACoS超标需降价</h3>'
        html += '<p class="section-note">以下 ASIN 四维评分在<strong>3-4分</strong>，有竞争可能性但ACoS偏高。<strong>不否定——降低竞价后继续观察。</strong></p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>CPA</th><th>广告组</th><th>验证结果</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(suspected_comp_bid, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            o_val = od(r)
            acos_val = (sp(r) / s_val * 100) if s_val > 0 else 0
            cpa_val = sp(r) / o_val if o_val > 0 else 0
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{o_val}</td>
                <td class="num">{acos_val:.1f}%</td>
                <td class="num">${cpa_val:.2f}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td class="cell-trunc" title="{escape_html(cat(r).replace(chr(10), " "))}">{cat_html(r)}</td>
                <td><span class="badge badge-info">降价观察</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section D3: Non-competitor cross-sale (score 0-2 but has orders)
    if non_comp_cross_sale:
        html += '<h3>D3. 非竞品（4D评分0-2）— 交叉销售</h3>'
        html += '<p class="section-note">以下 ASIN 四维评分<strong>0-2分确认为非竞品</strong>，有交叉销售但CPA超标。<strong>降低竞价观察。</strong>一旦转化消失则建议否定。</p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>CPA</th><th>广告组</th><th>验证结果</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(non_comp_cross_sale, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            o_val = od(r)
            acos_val = (sp(r) / s_val * 100) if s_val > 0 else 0
            cpa_val = sp(r) / o_val if o_val > 0 else 0
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{o_val}</td>
                <td class="num">{acos_val:.1f}%</td>
                <td class="num">${cpa_val:.2f}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td class="cell-trunc" title="{escape_html(cat(r).replace(chr(10), " "))}">{cat_html(r)}</td>
                <td><span class="badge badge-info">降价观察</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section D4: Suspected competitors — zero conversions but price/category proximity
    if other_lower_bid:
        html += '<h3>D4. 其他降价观察</h3>'
        html += '<p class="section-note">以下 ASIN 不属于上述分类，但建议<strong>降低竞价后继续观察</strong>。</p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>广告组</th><th>验证结果</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(other_lower_bid, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            acos_val = f"{(sp(r) / s_val * 100):.1f}%" if s_val > 0 else '-'
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{od(r)}</td>
                <td class="num">{acos_val}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td class="cell-trunc" title="{escape_html(cat(r).replace(chr(10), " "))}">{cat_html(r)}</td>
                <td><span class="badge badge-info">降价观察</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section D5: Healthy competitors (ACoS+CPA healthy, no action needed)
    all_healthy = true_comp_keep + suspected_comp_keep + non_comp_keep
    if all_healthy:
        html += '<h3>D5. 健康竞品/交叉销售（无需操作）</h3>'
        html += '<p class="section-note">以下 ASIN ACoS+CPA 均在健康范围内，<strong>保留投放无需操作</strong>。显示花费 Top 20。</p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>CPA</th><th>广告组</th><th>验证结果</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(all_healthy, key=sp, reverse=True)[:20]:
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            o_val = od(r)
            acos_val = (sp(r) / s_val * 100) if s_val > 0 else 0
            cpa_val = sp(r) / o_val if o_val > 0 else 0
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{o_val}</td>
                <td class="num">{acos_val:.1f}%</td>
                <td class="num">${cpa_val:.2f}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td class="cell-trunc" title="{escape_html(cat(r).replace(chr(10), " "))}">{cat_html(r)}</td>
                <td><span class="badge badge-success">保留</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section E: Own-brand — split actionable vs healthy
    own_actionable = [r for r in own_brand if 'ACoS超标' in lbl(r) or '建议移除' in lbl(r)]
    own_healthy = [r for r in own_brand if r not in own_actionable]

    def own_reason(r):
        """Extract short reason from own-brand label (no '自有品牌' prefix needed)."""
        label = lbl(r)
        if 'ACoS超标' in label:
            return 'ACoS超标'
        elif '建议移除' in label:
            return '零转化超止损线'
        elif '观察' in label:
            return '数据不足'
        return 'ACoS正常'

    def own_action(r):
        """Short actionable advice for own-brand items."""
        label = lbl(r)
        if 'ACoS超标' in label:
            return '阶段性否定止损'
        elif '建议移除' in label:
            return '否定或移出竞品投放'
        elif '观察' in label:
            return '继续观察'
        return '保留投放'

    if own_actionable:
        html += '<h3>E. 自有品牌 — 需处理</h3>'
        html += '<p class="section-note" style="background:#fef3c7;border-left:4px solid #e6a817;">以下自有品牌 ACoS 超标或零转化超止损线，品牌内竞争造成浪费。<strong>建议降价、阶段性否定或移出竞品投放。</strong></p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>广告组</th><th>判定</th><th>建议</th></tr></thead><tbody>'
        for r in sorted(own_actionable, key=sp, reverse=True):
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            acos_val = f"{(sp(r) / s_val * 100):.1f}%" if s_val > 0 else '-'
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{od(r)}</td>
                <td class="num">{acos_val}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td><span class="badge" style="background:#e6a817;color:#fff;">{escape_html(own_reason(r))}</span></td>
                <td><strong>{escape_html(own_action(r))}</strong></td>
            </tr>"""
        html += '</tbody></table>'

    if own_healthy:
        total_healthy_spend = sum(sp(r) for r in own_healthy)
        total_healthy_orders = sum(od(r) for r in own_healthy)
        html += '<h3>E2. 自有品牌 — 保留观察</h3>'
        html += f'<p class="section-note" style="background:#f0fdf4;border-left:4px solid #16a34a;">{len(own_healthy)} 个自有品牌 ACoS 正常或数据不足，无需操作。合计花费 ${total_healthy_spend:.2f}，{total_healthy_orders} 单转化。以下仅列出花费 Top 5。</p>'
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>点击</th><th>订单</th><th>ACoS</th><th>广告组</th><th>判定</th></tr></thead><tbody>'
        for r in sorted(own_healthy, key=sp, reverse=True)[:5]:
            asin_s = escape_html(r['asin'])
            s_val = sa(r)
            acos_val = f"{(sp(r) / s_val * 100):.1f}%" if s_val > 0 else '-'
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(sp(r))}</td>
                <td class="num">{cl(r)}</td>
                <td class="num">{od(r)}</td>
                <td class="num">{acos_val}</td>
                <td class="num">{r.get('num_ad_groups', 1)}</td>
                <td><span class="badge" style="background:#16a34a;color:#fff;">{escape_html(own_reason(r))}</span></td>
            </tr>"""
        html += '</tbody></table>'

    # Section G: Top converting
    html += '<h3>G. 高价值转化 ASIN（Top 10）</h3>'
    html += '<p class="section-note">以下 ASIN 有出单且 ACoS 合理，是<strong>高价值的商品投放目标</strong>。建议保留并考虑加大投放。</p>'
    if converting:
        html += '<table class="asin-table"><thead><tr><th>ASIN</th><th>花费</th><th>订单</th><th>销售额</th><th>ACoS</th><th>评估</th></tr></thead><tbody>'
        for c in converting[:10]:
            asin_s = escape_html(c['asin'])
            acos_str = c.get('acos', '-')
            try:
                acos_val = float(str(acos_str).replace('%', ''))
                if acos_val < ACOS_RED * 100:
                    badge = '<span class="badge badge-success">高价值竞品</span>'
                elif acos_val < ACOS_YELLOW * 100:
                    badge = '<span class="badge badge-info">可保留</span>'
                else:
                    badge = '<span class="badge badge-warning">需降价</span>'
            except (ValueError, TypeError):
                badge = '<span class="badge badge-info">-</span>'
            html += f"""
            <tr>
                <td><a href="https://www.amazon.com/dp/{asin_s}" target="_blank" class="asin-link">{asin_s}</a></td>
                <td class="num">{format_currency(c['spend'])}</td>
                <td class="num">{c['orders']}</td>
                <td class="num">{format_currency(c['sales'])}</td>
                <td class="num">{acos_str}</td>
                <td>{badge}</td>
            </tr>"""
        html += '</tbody></table>'

    # Summary — count from actual results
    from collections import defaultdict as _dd
    _summary = _dd(lambda: {'count': 0, 'spend': 0.0})
    own_brand_total = 0
    own_brand_spend = 0.0
    for r in results:
        _lbl = r.get('label', r.get('final_label', ''))
        if '自有品牌' in _lbl:
            own_brand_total += 1
            own_brand_spend += sp(r)
        elif '精准否定' in _lbl:
            _summary['negate']['count'] += 1
            _summary['negate']['spend'] += sp(r)
        elif '降价' in _lbl:
            _summary['lower_bid']['count'] += 1
            _summary['lower_bid']['spend'] += sp(r)
        elif '观察' in _lbl:
            _summary['watch']['count'] += 1
            _summary['watch']['spend'] += sp(r)
        else:
            _summary['keep']['count'] += 1
            _summary['keep']['spend'] += sp(r)

    html += '<h3>ASIN 分析汇总</h3>'
    html += '<table class="summary-table"><thead><tr><th>分类</th><th>数量</th><th>总花费</th><th>处理建议</th></tr></thead><tbody>'

    category_order = [
        ('negate', '🔴 建议精准否定', '精准否定'),
        ('lower_bid', '👀 降价观察', '降低竞价后观察'),
        ('watch', '👀 观察', '数据不足，继续积累'),
        ('keep', '✅ 保留', '保留/加大投放'),
    ]
    for key, label, desc in category_order:
        s = _summary.get(key, {})
        count = s.get('count', 0)
        spend = s.get('spend', 0)
        if count > 0:
            html += f"<tr><td>{label}</td><td class=\"num\">{count}</td><td class=\"num\">{format_currency(spend)}</td><td>{desc}</td></tr>"

    # Own-brand row
    if own_brand_total > 0:
        html += f"<tr><td>🏷️ 自有品牌（各类）</td><td class=\"num\">{own_brand_total}</td><td class=\"num\">{format_currency(own_brand_spend)}</td><td>ACoS/CPA决定：保留/降价/否定</td></tr>"
    html += '</tbody></table>'

    # Count own-brand that need action (phased negation or remove)
    own_brand_action = len([r for r in results if '自有品牌' in lbl(r) and ('ACoS超标' in lbl(r) or '建议移除' in lbl(r))])
    html += f"""
    <div class="info-callout" style="margin-top:16px;">
        <strong>关键结论：</strong>本轮分析 {len(results)} 个 ASIN，
        <strong>{own_brand_total} 个为本品牌产品</strong>（其中 {own_brand_action} 个因 ACoS+CPA双超标或零转化建议采取行动）。
        判定依据：四维竞品评分（功能替代性+价格区间+使用场景+类目节点）+ CPA/ACoS/花费三指标综合判定。
    </div>
    """

    return html

def load_non_converting_root_analysis():
    try:
        with open('output/non_converting_root_analysis.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def load_converting_root_analysis():
    try:
        with open('output/converting_root_analysis.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def generate_non_converting_section(nc_data):
    """Generate non-converting root analysis — only actionable 词组否定 recommendations."""
    if not nc_data or not nc_data.get('significant_roots'):
        return ''

    safe = nc_data.get('phrase_negate_safe', [])
    cautious = nc_data.get('phrase_negate_cautious', [])

    if not safe and not cautious:
        return ''

    total = nc_data['nc_term_count']
    total_spend = nc_data['nc_total_spend']
    total_clicks = nc_data['nc_total_clicks']
    conv_size = nc_data.get('converting_pool_size', 0)
    phrase_count = len(safe) + len(cautious)

    total_savings = sum(r.get('nc_spend', 0) for r in (safe + cautious))

    html = '<h2>不出单词根分析 <span style="font-size:14px;color:#888;">v4 — 全量验证</span></h2>'
    html += '<p class="section-note">词根从<strong>全量搜索词</strong>提取，在 {} 个零出单词 + {} 个出单词中双向验证。'.format(total, conv_size)
    html += '累计零出单浪费 <strong style="color:#c00;">{}</strong>（{} 次点击）。'.format(
        format_currency(total_spend), total_clicks)
    html += '发现 <strong>{} 个可词组否定的词根</strong> ({} 安全, {} 谨慎)，预计节省 <strong style="color:#28a745;">${:,.2f}</strong>。</p>'.format(
        phrase_count, len(safe), len(cautious), total_savings)

    html += '<h3 style="margin-top:20px;">💠 词组否定</h3>'
    html += '<table class="root-table"><thead><tr>'
    html += '<th>词根</th><th>全部词</th><th>零出单词</th><th>出单词</th><th>不出单花费</th><th>出单花费</th><th>出单量</th><th>出单销售额</th><th>排他性</th><th>根级ACoS</th><th>根级CPA</th><th>建议</th>'
    html += '</tr></thead><tbody>'

    for r in (safe + cautious):
        nc_spend = r.get('nc_spend', 0)
        conv_spend = r.get('conv_spend', 0)
        conv_orders = r.get('conv_orders', 0)
        conv_sales = r.get('conv_sales', 0)
        excl = r.get('exclusivity', 0)
        root_acos = r.get('root_acos')
        root_cpa = r.get('root_cpa')
        acos_str = '{:.0f}%'.format(root_acos * 100) if root_acos is not None else '-'
        cpa_str = '${:.2f}'.format(root_cpa) if root_cpa is not None else '-'
        total_freq = r.get('total_frequency', r.get('frequency', 0))
        nc_count = r.get('nc_count', r.get('frequency', 0))
        conv_count = r.get('conv_count', r.get('converting_collision', 0))
        is_safe = r in safe
        row_style = ' style="background:#e6ffe6"' if is_safe else ' style="background:#fff5e6"'

        html += '<tr{}>'.format(row_style)
        html += '<td class="term-cell"><strong>{}</strong></td>'.format(escape_html(r['root']))
        html += '<td class="num">{}</td>'.format(total_freq)
        html += '<td class="num">{}</td>'.format(nc_count)
        html += '<td class="num">{}</td>'.format(conv_count)
        html += '<td class="num" style="color:#c00;">{}</td>'.format(format_currency(nc_spend))
        html += '<td class="num">{}</td>'.format(format_currency(conv_spend))
        html += '<td class="num">{}</td>'.format(conv_orders)
        html += '<td class="num">{}</td>'.format(format_currency(conv_sales))
        html += '<td class="num">{:.0f}%</td>'.format(excl)
        html += '<td class="num">{}</td>'.format(acos_str)
        html += '<td class="num">{}</td>'.format(cpa_str)
        html += '<td style="font-size:13px">{}</td>'.format(escape_html(r.get('recommendation', '')))
        html += '</tr>\n'
    html += '</tbody></table>'

    return html


def generate_word_root_section(conv_root_data):
    """Generate converting root analysis with 词组否定 + 精准否定 sub-modules.

    Uses data from analyze_converting_roots: analyzes ALL converting terms
    to find those with poor profitability (CPA > profit, few orders, high spend).
    """
    if not conv_root_data or not conv_root_data.get('significant_roots'):
        return ''

    roots = conv_root_data['significant_roots']
    if not roots:
        return ''

    wasteful_count = conv_root_data['wasteful_count']
    good_count = conv_root_data['good_count']
    total_waste_spend = conv_root_data['total_waste_spend']
    total_waste_orders = conv_root_data['total_waste_orders']
    total_waste_sales = conv_root_data['total_waste_sales']
    profit_per_order = conv_root_data['profit_per_order']

    phrase_roots = conv_root_data.get('phrase_negate', [])
    precise_roots = conv_root_data.get('precise_negate', [])
    watch_roots = conv_root_data.get('watch_roots', [])

    html = '<h2>出单词根聚合分析 <span style="font-size:14px;color:#888;">v3 — 转化盈利能力</span></h2>'
    html += '<p class="section-note">分析所有<strong>有出单但亏损</strong>的搜索词（CPA > 单笔毛利 ${:.2f}），寻找可整理否定的词根。'.format(profit_per_order)
    html += '亏损词 {} 个 | 健康出单词 {} 个 | 累计浪费 <strong style="color:#c00;">${:,.2f}</strong> | {} 单 | ${:,.2f} 销售额'.format(
        wasteful_count, good_count, total_waste_spend, total_waste_orders, total_waste_sales)
    html += '<br><strong>词组否定</strong> {} 个 | <strong>精准否定</strong> {} 个 | <strong>关注</strong> {} 个。</p>'.format(
        len(phrase_roots), len(precise_roots), len(watch_roots))

    def root_table_rows(root_list, show_excl=True):
        rows_html = ''
        for r in root_list:
            waste_spend = r.get('waste_spend', 0)
            waste_sales = r.get('waste_sales', 0)
            waste_orders = r.get('waste_orders', 0)
            root_acos = r.get('root_acos')
            root_cpa = r.get('root_cpa')
            acos_str = '{:.0f}%'.format(root_acos * 100) if root_acos is not None else '-'
            cpa_str = '${:.2f}'.format(root_cpa) if root_cpa is not None else '-'
            rec = r.get('recommendation', '')

            row_style = ''
            if '词组否定' in rec:
                row_style = ' style="background:#fff5e6"' if '⚠️' in rec else ' style="background:#e6ffe6"'

            rows_html += '<tr{}>'.format(row_style)
            rows_html += '<td class="term-cell"><strong>{}</strong></td>'.format(escape_html(r['root']))
            rows_html += '<td class="num">{}</td>'.format(r['frequency'])
            rows_html += '<td class="num" style="color:#c00;font-weight:600">${:.2f}</td>'.format(waste_spend)
            rows_html += '<td class="num">{}</td>'.format(waste_orders)
            rows_html += '<td class="num">${:.2f}</td>'.format(waste_sales)
            rows_html += '<td class="num">{}</td>'.format(acos_str)
            rows_html += '<td class="num">{}</td>'.format(cpa_str)
            if show_excl:
                rows_html += '<td class="num">{:.0f}%</td>'.format(r.get('exclusivity', 0))
            rows_html += '<td style="font-size:13px">{}</td>'.format(escape_html(rec))
            rows_html += '</tr>\n'
        return rows_html

    # === Sub-module 1: 词组否定 ===
    if phrase_roots:
        html += '<h3 style="margin-top:20px;">💠 词组否定</h3>'
        html += '<table class="root-table"><thead><tr>'
        html += '<th>词根</th><th>频次</th><th>不出单花费</th><th>出单量</th><th>出单销售额</th><th>根级ACoS</th><th>根级CPA</th><th>排他性</th><th>建议</th>'
        html += '</tr></thead><tbody>'
        html += root_table_rows(phrase_roots)
        html += '</tbody></table>'

        total_savings = sum(r.get('waste_spend', 0) for r in phrase_roots)
        html += '<div class="export-group" style="background:#fff9e6;padding:10px;margin-top:10px;border-left:4px solid #f0c040">'
        html += '<strong>词组否定建议汇总</strong>（预计节省 <strong>${:.2f}</strong>）：'.format(total_savings)
        for pr in phrase_roots:
            good_orders = pr.get('good_orders', 0)
            good_terms = pr.get('good_terms_sample', [])
            waste_spend = pr.get('waste_spend', 0)
            html += '<br>• <strong>{}</strong> — {}次, 浪费${:.2f}'.format(
                escape_html(pr['root']), pr['frequency'], waste_spend)
            if good_orders:
                html += ', 好词{}单'.format(good_orders)
            if good_terms:
                html += ', 好词示例: {}'.format(', '.join(good_terms[:2]))
        html += '</div>'

    # === Sub-module 2: 精准否定 ===
    if precise_roots:
        html += '<h3 style="margin-top:20px;">🎯 精准否定</h3>'
        html += '<table class="root-table"><thead><tr>'
        html += '<th>词根</th><th>频次</th><th>不出单花费</th><th>出单量</th><th>出单销售额</th><th>根级ACoS</th><th>根级CPA</th><th>排他性</th><th>建议</th>'
        html += '</tr></thead><tbody>'
        html += root_table_rows(precise_roots)
        html += '</tbody></table>'

    # === Sub-module: 关注 ===
    if watch_roots:
        html += '<h3 style="margin-top:20px;">👀 关注词根</h3>'
        html += '<p class="section-note">以下词根好词占比高，不应否定，但需关注其亏损趋势。如好词转化下降，可转为精准否定。</p>'
        html += '<table class="root-table"><thead><tr>'
        html += '<th>词根</th><th>频次</th><th>不出单花费</th><th>出单量</th><th>出单销售额</th><th>根级ACoS</th><th>根级CPA</th><th>排他性</th><th>建议</th>'
        html += '</tr></thead><tbody>'
        html += root_table_rows(watch_roots)
        html += '</tbody></table>'

    return html


def generate_export_panel(kw_data, asin_data, asin_deep, converting_kw, opportunities, root_data=None, nc_data=None, conv_root_data=None):
    """Generate export panel with copyable textareas for bulk negation."""
    asin_deep = asin_deep or {}
    results = asin_deep.get('results', asin_deep.get('detailed_results', []))

    # Normalize helpers
    def sp(r):
        return r.get('total_spend', r.get('spend', 0))
    def od(r):
        return r.get('total_orders', r.get('orders', 0))
    def lbl(r):
        return r.get('label', r.get('final_label', ''))

    # Collect ASINs (own-brand kept separate from competitor groups)
    negate_asins = []
    phased_asins = []
    own_brand_phased = []
    for r in results:
        label = lbl(r)
        if '建议精准否定' in label:
            negate_asins.append((r['asin'], sp(r), od(r), r.get('recommendation', '')))
        elif ('阶段性否定' in label or '建议移除' in label or 'ACoS超标' in label) and '自有品牌' not in label:
            phased_asins.append((r['asin'], sp(r), od(r), r.get('recommendation', '')))
        elif ('阶段性否定' in label or '建议移除' in label or 'ACoS超标' in label) and '自有品牌' in label:
            own_brand_phased.append((r['asin'], sp(r), od(r), r.get('recommendation', '')))

    # Collect keywords — precise negation from ai_filter (source = 否定建议（按搜索词）)
    prec_negate_kw = []
    for kw_item in kw_data.get('flagged_items', []):
        ai_label = kw_item.get('ai_label', '')
        if '🔴' in ai_label or '🟡' in ai_label:
            prec_negate_kw.append((kw_item['search_term'], float(kw_item.get('spend', 0))))

    # Collect click-no-order irrelevant keywords (source = 💸 点击不出单+语义不相关)
    click_no_order_kw = []
    for item in kw_data.get('click_no_order_irrelevant', []):
        st = item['search_term'].strip()
        label = item.get('label', '')
        if '🔴' in label or '🟡' in label:
            click_no_order_kw.append((st, item['spend'], item['clicks'], '点击不出单+不相关'))

    # Derive safe phrase roots from click-no-order via CSV verification
    # Auto-extract 2-gram roots that appear in >= 2 click-no-order terms
    # and have 0 orders across the entire dataset
    click_no_order_safe_roots = set()
    from collections import Counter as _C
    _ngrams_c = _C()
    _stop = {'for','the','and','with','non','kit','pcs','piece','awg','gauge','ga','type',
             'size','wire','copper','tinned','crimp','set','pack','box','assortment','female',
             'male','auto','electrical'}
    for item in kw_data.get('click_no_order_irrelevant', []):
        words = item['search_term'].lower().split()
        for i in range(len(words)):
            for n in [2, 3]:
                if i + n <= len(words) and not all(w in _stop for w in words[i:i+n]):
                    _ngrams_c[' '.join(words[i:i+n])] += 1
    _candidate_roots = {ng for ng, cnt in _ngrams_c.items() if cnt >= 2 and ' ' in ng}

    # CSV verify each candidate root: 0 orders across dataset = safe for phrase
    if _candidate_roots:
        # Read raw CSV for verification (local scope)
        _csv_check_rows = []
        with open(DATA_KW_CSV, 'r', encoding='utf-8-sig') as _f:
            _csv_check_rows = list(csv.DictReader(_f))
        for _root in _candidate_roots:
            _has_order = False
            for _row in _csv_check_rows:
                _st = (_row.get('用户搜索词', '') or '').lower().strip()
                if not _st or _st == '--':
                    continue
                if _root in _st:
                    try:
                        if int(float(_row.get('广告订单', 0))) > 0:
                            _has_order = True
                            break
                    except:
                        pass
            if not _has_order:
                click_no_order_safe_roots.add(_root)

    # Collect phrase negation roots from non-converting analysis (safe only)
    nc_phrase_roots = []
    if nc_data:
        for r in nc_data.get('phrase_negate_safe', []):
            nc_phrase_roots.append((r['root'], r.get('total_frequency', r.get('frequency', 0)),
                                    r.get('conv_count', r.get('converting_collision', 0)),
                                    r.get('nc_spend', 0), r.get('exclusivity', 0)))

    # Collect phrase negation roots from converting root analysis
    conv_phrase_roots = []
    if conv_root_data:
        for r in conv_root_data.get('phrase_negate', []):
            conv_phrase_roots.append((r['root'], r['frequency'], r.get('good_orders', 0),
                                     r.get('waste_spend', 0), r.get('exclusivity', 0)))

    conv_kw_items = [(it[0], it[1], it[2], it[3]) for it in (converting_kw or [])]

    conv_asin_items = []
    for item in asin_data.get('top_converting', []):
        try:
            if int(item.get('orders', 0)) <= 0:
                continue
            acos_val = float(str(item.get('acos', '0%')).replace('%', '')) / 100.0
        except (ValueError, TypeError):
            continue
        if acos_val >= ACOS_YELLOW:
            continue
        conv_asin_items.append((item['asin'], float(item.get('spend', 0)), int(item.get('orders', 0)), '高价值竞品'))

    opp_items = [(item['search_term'], item['spend'], item['orders'], '新词机会') for item in (opportunities or [])]

    if not negate_asins and not phased_asins and not own_brand_phased and not prec_negate_kw \
       and not nc_phrase_roots and not conv_kw_items and not conv_asin_items and not opp_items:
        return ''

    html = '<div class="section" id="export-panel">'
    html += '<h2>\U0001f4cb 导出面板（一键复制否定项）</h2>'
    html += '<p class="section-note">以下为所有否定候选的纯文本列表，点击<strong>"复制"</strong>按钮即可批量复制，直接粘贴到 Amazon Advertising 后台的否定关键词/否定商品批量上传。</p>'

    def export_group(title, count, items, textarea_id, rows):
        """Generate export group HTML. Returns string."""
        lines = [it[0] for it in items]
        text = chr(10).join(escape_html(x) for x in lines)
        return (
            '<div class="export-group">'
            + f'<div class="export-header"><strong>{title}</strong> <span class="export-count">{count} 个</span></div>'
            + f'<textarea readonly class="export-textarea" id="{textarea_id}" rows="{min(len(lines), rows)}">'
            + text
            + '</textarea>'
            + '<button class="copy-btn" onclick="copyExport(&quot;' + textarea_id + '&quot;)">📋 复制</button>'
            + '</div>'
        )

    # --- ASIN 商品投放 ---
    has_asin_group = negate_asins or phased_asins or own_brand_phased or conv_asin_items
    if has_asin_group:
        html += '<hr style="margin:20px 0 12px;border:none;border-top:1px solid var(--gray-300);">'
        html += '<h3 style="margin-bottom:12px;color:var(--dark);font-size:14px;">📦 ASIN 商品投放</h3>'

    if negate_asins:
        html += export_group('🔴 精准否定 ASIN', len(negate_asins), negate_asins, 'negate-asins', 12)

    if phased_asins:
        html += export_group('🟡 阶段性否定 ASIN', len(phased_asins), phased_asins, 'phased-asins', 12)

    all_asins = negate_asins + phased_asins
    if len(all_asins) > 1:
        html += export_group('📦 全部否定候选 ASIN（合并）', len(all_asins), all_asins, 'all-asins', 15)

    if own_brand_phased:
        html += export_group('🏷️ 自有品牌（ACoS超标/零转化）', len(own_brand_phased), own_brand_phased, 'own-brand-phased', 12)

    if conv_asin_items:
        html += export_group('🎯 高价值转化 ASIN', len(conv_asin_items), conv_asin_items, 'convert-asins', 12)

    # --- 关键词投放 ---
    has_kw_group = prec_negate_kw or nc_phrase_roots or conv_phrase_roots or conv_kw_items or opp_items or click_no_order_kw
    if has_kw_group:
        html += '<hr style="margin:20px 0 12px;border:none;border-top:1px solid var(--gray-300);">'
        html += '<h3 style="margin-bottom:12px;color:var(--dark);font-size:14px;">🔤 关键词投放</h3>'

    # Side-by-side: left = precise negation, right = phrase negation
    if prec_negate_kw or nc_phrase_roots or conv_phrase_roots or click_no_order_kw:
        html += '<div style="display:flex;gap:16px;">'

        # Left: precise negation (search terms)
        html += '<div style="flex:1;min-width:0;">'

        # Merge all precise negation sources
        all_prec = prec_negate_kw[:]
        for item in click_no_order_kw:
            all_prec.append((item[0], item[1]))

        if all_prec:
            top_prec = all_prec[:200]
            html += export_group('🎯 否定精准 (Exact)', len(top_prec), top_prec, 'prec-negate-kw', 15)
            if click_no_order_kw:
                html += '<p style="font-size:11px;color:#e67e22;margin-top:2px;">含 {} 个来自「点击不出单+不相关」模块</p>'.format(len(click_no_order_kw))
            if len(all_prec) > 200:
                html += '<p style="font-size:11px;color:#888;margin-top:2px;">共 {} 个精准否定候选，显示前 200 个</p>'.format(len(all_prec))
        else:
            html += '<div class="export-group" style="opacity:0.5;"><div class="export-header"><strong>否定精准</strong></div><p style="font-size:12px;color:#888;">无可精准否定的搜索词</p></div>'
        html += '</div>'

        # Right: phrase negation (roots only)
        html += '<div style="flex:1;min-width:0;">'

        # Merge all phrase negation roots
        all_phrase_items = [(r[0], r[1], r[2], r[3], '不出单词根') for r in nc_phrase_roots]
        all_phrase_items.extend([(r[0], r[1], r[2], r[3], '出单亏损词根') for r in conv_phrase_roots])
        # Add safe phrase roots from click-no-order module
        for root in click_no_order_safe_roots:
            all_phrase_items.append((root, 0, 0, 0, '点击不出单+不相关'))

        if all_phrase_items:
            phr_lines = [it[0] for it in all_phrase_items]
            phr_text = chr(10).join(escape_html(x) for x in phr_lines)
            textarea_rows = min(len(phr_lines), 15)
            html += '<div class="export-group">'
            html += '<div class="export-header"><strong>💠 否定词组 (Phrase)</strong> <span class="export-count">{} 个</span></div>'.format(len(all_phrase_items))
            if nc_phrase_roots:
                html += '<p style="font-size:11px;color:#28a745;margin:0 0 4px 0;">{} 个来自不出单分析</p>'.format(len(nc_phrase_roots))
            if conv_phrase_roots:
                html += '<p style="font-size:11px;color:#e6a817;margin:0 0 4px 0;">{} 个来自出单亏损分析</p>'.format(len(conv_phrase_roots))
            if click_no_order_safe_roots:
                html += '<p style="font-size:11px;color:#e67e22;margin:0 0 4px 0;">{} 个来自点击不出单+不相关</p>'.format(len(click_no_order_safe_roots))
            html += '<textarea readonly class="export-textarea" id="phr-negate-kw" rows="{}">{}</textarea>'.format(textarea_rows, phr_text)
            html += '<button class="copy-btn" onclick="copyExport(&quot;phr-negate-kw&quot;)">📋 复制</button>'
            html += '</div>'
        else:
            html += '<div class="export-group" style="opacity:0.5;"><div class="export-header"><strong>否定词组</strong></div><p style="font-size:12px;color:#888;">无可词组否定的词根</p></div>'
        html += '</div>'

        html += '</div>'

    if conv_kw_items:
        html += export_group('✅ 高价值转化关键词', len(conv_kw_items), conv_kw_items, 'convert-kw', 12)

    if opp_items:
        html += export_group('🔍 新词投放机会', len(opp_items), opp_items, 'new-opps', 10)

    html += '</div>'
    return html



def generate_aggregated_search_term_table(kw_data):
    """Generate the aggregated search term performance table — shows all search terms
    merged across campaigns, grouped by final label (🔴→🟡→👀→✅)."""
    all_results = kw_data.get('all_results_summary', [])
    agg_info = kw_data.get('aggregation', {})
    if not all_results:
        return ''

    raw_rows = agg_info.get('raw_rows', 0)
    unique_terms = agg_info.get('unique_search_terms', len(all_results))
    merged_terms = agg_info.get('merged_terms', 0)

    # Group by final label
    groups = {
        '🔴 紧急否定': [],
        '🟡 建议否定': [],
        '👀 观察': [],
        '🛡️ 核心词（承接差）': [],
        '✅ 保留': [],
    }

    for r in all_results:
        final_label = r.get('ai_label') or r.get('rule_label') or '✅ 保留'
        # Simplify label for grouping
        if '🔴' in final_label:
            group_key = '🔴 紧急否定'
        elif '🟡' in final_label:
            group_key = '🟡 建议否定'
        elif '👀' in final_label:
            group_key = '👀 观察'
        elif '🛡️' in final_label or '核心词' in final_label:
            group_key = '🛡️ 核心词（承接差）'
        else:
            group_key = '✅ 保留'

        try:
            clicks = int(float(r.get('clicks', 0)))
            spend = float(r.get('spend', 0))
            orders = int(float(r.get('orders', 0)))
            sales = float(r.get('sales', 0))
        except (ValueError, TypeError):
            clicks = 0; spend = 0; orders = 0; sales = 0

        groups[group_key].append({
            'search_term': r['search_term'],
            'clicks': clicks,
            'spend': spend,
            'orders': orders,
            'sales': sales,
            'acos': (spend / sales * 100) if sales > 0 else None,
            'merged_from': r.get('_merged_from', 1),
            'campaign_count': r.get('_campaign_count', 1),
            'final_label': final_label,
            'reason': r.get('reason', ''),
        })

    # Sort each group by spend descending
    for k in groups:
        groups[k].sort(key=lambda x: x['spend'], reverse=True)

    # Build HTML
    html_parts = []
    html_parts.append(f'''<div class="section">
        <h2>📊 搜索词全量聚合视图</h2>
        <p class="section-note">{raw_rows} 条原始行 → <strong>{unique_terms}</strong> 个唯一搜索词（{merged_terms} 个词跨活动合并）。
        同一搜索词在不同广告活动中的数据已汇总。按最终判定分组，花费从高到低排列。</p>''')

    group_colors = {
        '🔴 紧急否定': '#c0392b',
        '🟡 建议否定': '#e67e22',
        '👀 观察': '#2980b9',
        '🛡️ 核心词（承接差）': '#8e44ad',
        '✅ 保留': '#27ae60',
    }

    # 🔴🟡 need action → show; others → skip
    _group_idx = 0
    for group_key in ['🔴 紧急否定', '🟡 建议否定']:
        items = groups[group_key]
        if not items:
            continue
        _group_idx += 1
        total_spend = sum(it['spend'] for it in items)
        total_orders = sum(it['orders'] for it in items)
        total_sales = sum(it['sales'] for it in items)
        total_clicks = sum(it['clicks'] for it in items)
        group_acos = (total_spend / total_sales * 100) if total_sales > 0 else None

        color = group_colors[group_key]
        collapse = len(items) > 10
        gid = f'agg-grp-{_group_idx}'

        html_parts.append(f'''
        <h3 style="color:{color};margin-top:20px;border-bottom:2px solid {color};padding-bottom:4px;">
            {group_key}（{len(items)} 词 | {total_clicks} 点击 | ${total_spend:.2f} 花费 | {total_orders} 单 | ${total_sales:.2f} 销售额{(' | ACoS ' + f'{group_acos:.1f}%') if group_acos else ''}）
        </h3>
        <table class="negation-table" id="{gid}">
        <thead><tr>
            <th>搜索词</th>
            <th>点击</th>
            <th>花费</th>
            <th>订单</th>
            <th>ACoS</th>
            <th>理由</th>
            <th>判定</th>
        </tr></thead><tbody>''')

        for i, it in enumerate(items):
            row_class = ' class=\"collapsed-row\"' if collapse and i >= 10 else ''
            acos_str = f'{it["acos"]:.1f}%' if it["acos"] is not None else '—'
            label_badge_html = label_badge(it['final_label'])
            reason = it.get('reason', '')
            html_parts.append(f'''<tr{row_class}>
                <td class="term-cell">{escape_html(it['search_term'][:60])}</td>
                <td class="num">{it['clicks']}</td>
                <td class="num" style="color:#c00;">${it['spend']:.2f}</td>
                <td class="num">{it['orders']}</td>
                <td class="num">{acos_str}</td>
                <td style="font-size:12px;max-width:150px;">{escape_html(reason)}</td>
                <td>{label_badge_html}</td>
            </tr>''')

        html_parts.append('</tbody></table>')
        if collapse:
            html_parts.append(f'<p style="margin:4px 0 16px 0;font-size:12px;color:var(--gray-500);cursor:pointer;" onclick="var r=document.querySelectorAll(\'#{gid} .collapsed-row\');var b=this;var v=r[0].style.display!==\'table-row\';r.forEach(x=>x.style.display=v?\'table-row\':\'none\');b.textContent=v?\'▲ 收起（显示全部{len(items)}条）\':\'▼ 展开全部（当前显示前10条，共{len(items)}条）\'">▼ 展开全部（当前显示前10条，共{len(items)}条）</p>')
        else:
            html_parts.append('<br>')

    html_parts.append('</div>')
    return ''.join(html_parts)

def generate_root_analysis_section(nc_data, conv_root_data):
    """Merged root analysis — full financial picture per root, not NC vs converting split."""
    rows = []
    if nc_data and nc_data.get('significant_roots'):
        for r in nc_data.get('phrase_negate_safe', []):
            nc_spend = r.get('nc_spend', 0)
            conv_spend = r.get('conv_spend', 0)
            conv_orders = r.get('conv_orders', 0)
            conv_sales = r.get('conv_sales', 0)
            total_spend = nc_spend + conv_spend
            net_waste = nc_spend  # pure waste from NC side
            cpa = total_spend / conv_orders if conv_orders > 0 else float('inf')
            rows.append({
                'root': r['root'],
                'total_spend': total_spend,
                'total_orders': conv_orders,
                'total_sales': conv_sales,
                'net_waste': net_waste,
                'cpa': cpa,
                'recommendation': r.get('recommendation', ''),
            })
    if conv_root_data and conv_root_data.get('significant_roots'):
        for r in conv_root_data.get('phrase_negate', []):
            nc_spend = r.get('waste_spend', r.get('bad_spend', 0))
            conv_spend = r.get('good_spend', 0)
            conv_orders = r.get('good_orders', 0)
            conv_sales = r.get('good_sales', 0)
            total_spend = nc_spend + conv_spend
            net_waste = nc_spend
            cpa = total_spend / conv_orders if conv_orders > 0 else float('inf')
            rows.append({
                'root': r['root'],
                'total_spend': total_spend,
                'total_orders': conv_orders,
                'total_sales': conv_sales,
                'net_waste': net_waste,
                'cpa': cpa,
                'recommendation': r.get('recommendation', ''),
            })
    if not rows:
        return ''
    seen = {}
    for r in sorted(rows, key=lambda x: x['net_waste'], reverse=True):
        if r['root'] not in seen:
            seen[r['root']] = r
    rows = list(seen.values())
    total_savings = sum(r['net_waste'] for r in rows)
    html = '<h2>💠 词组否定建议 <span style="font-size:14px;color:#888;">— 词根级</span></h2>'
    html += '<p class="section-note">词根从全量搜索词提取，合并零出单和出单词数据。'
    html += '{} 个词根建议词组否定，预计节省 <strong style="color:#28a745;">${:,.2f}</strong>。</p>'.format(len(rows), total_savings)
    profit_per_order = PRODUCT['price'] * PRODUCT['margin']
    html += '<table class="root-table"><thead><tr>'
    html += '<th>词根</th><th>总花费</th><th>总订单</th><th>总销售额</th><th>净浪费</th><th>每单成本</th><th>建议操作</th>'
    html += '</tr></thead><tbody>'
    for r in rows:
        cpa = r['cpa']
        if cpa == float('inf'):
            cpa_str = '—'
            action = '词组否定（纯浪费）'
        elif cpa < profit_per_order:
            cpa_str = '${:.2f}'.format(cpa)
            action = '保留（CPA < 毛利${:.2f}）'.format(profit_per_order)
        else:
            cpa_str = '${:.2f}'.format(cpa)
            action = '词组否定（CPA ≥ 毛利${:.2f}）'.format(profit_per_order)
        html += '<tr>'
        html += '<td class="term-cell"><strong>{}</strong></td>'.format(escape_html(r['root']))
        html += '<td class="num">${:,.2f}</td>'.format(r['total_spend'])
        html += '<td class="num">{}</td>'.format(r['total_orders'])
        html += '<td class="num">${:,.2f}</td>'.format(r['total_sales'])
        html += '<td class="num" style="color:#c00;">${:,.2f}</td>'.format(r['net_waste'])
        html += '<td class="num">{}</td>'.format(cpa_str)
        html += '<td style="font-size:13px">{}</td>'.format(action)
        html += '</tr>\n'
    html += '</tbody></table>'
    return html


def build_html():
    """Build the complete HTML report."""
    kw_data = load_keyword_results()
    root_data = load_root_analysis()
    converting_kw_export = load_converting_keywords_for_export()
    opportunities = load_keyword_opportunities()

    # Skip ASIN analysis when no ASIN CSV provided
    if DATA_ASIN_CSV:
        asin_data = load_asin_results()
        asin_deep = load_asin_deep_analysis()
    else:
        asin_data = {}
        asin_deep = {}

    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H:%M')
    report_title = f'{PRODUCT["brand"]} 否定关键词分析报告'

    # Build each section
    kpi_cards = generate_kpi_cards(kw_data, asin_data)
    summary_rows = generate_summary_rows(kw_data, asin_data, asin_deep)
    negation_table = generate_negation_suggestions(kw_data)
    convert_table = generate_converting_keywords(kw_data)

    # Data-insufficient counts for summary note
    kw_watch = kw_data.get('rule_screening_summary', {}).get('👀 观察', 0)
    asin_watch = 0
    if asin_deep:
        results_tmp = asin_deep.get('results', asin_deep.get('detailed_results', []))
        asin_watch = len([r for r in results_tmp
            if '观察' in r.get('label', r.get('final_label', ''))
            and '降价' not in r.get('label', r.get('final_label', ''))
            and '自有品牌' not in r.get('label', r.get('final_label', ''))])
    data_note = f'<p style="color:var(--gray-600);font-size:13px;margin-top:12px;">📊 {kw_watch} 个搜索词、{asin_watch} 个 ASIN 数据不足，继续积累中，暂不展示。</p>' if (kw_watch or asin_watch) else ''
    aggregated_table = generate_aggregated_search_term_table(kw_data)
    nc_data = load_non_converting_root_analysis()
    conv_root_data = load_converting_root_analysis()
    root_section = generate_root_analysis_section(nc_data, conv_root_data)
    nc_section = ''  # merged into root_section
    asin_section = generate_asin_section(asin_data, asin_deep)
    opportunity_section = generate_opportunity_section(opportunities)
    click_no_order_section = generate_click_no_order_section(kw_data, nc_data, conv_root_data)
    export_panel = generate_export_panel(kw_data, asin_data, asin_deep, converting_kw_export, opportunities, root_data, nc_data, conv_root_data)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{report_title} - {date_str}</title>
<style>
/* ============================================================
   CLEAN BUSINESS STYLE - Negative Keyword Report
   ============================================================ */
:root {{
    --danger: #dc3545;
    --danger-bg: #fff5f5;
    --warning: #e6a817;
    --warning-bg: #fffdf5;
    --info: #17a2b8;
    --info-bg: #f5fcff;
    --success: #28a745;
    --success-bg: #f5fff7;
    --dark: #1a2332;
    --gray-100: #f8f9fa;
    --gray-200: #e9ecef;
    --gray-300: #dee2e6;
    --gray-600: #6c757d;
    --gray-800: #343a40;
    --white: #ffffff;
    --radius: 8px;
    --shadow: 0 1px 3px rgba(0,0,0,0.08);
}}

* {{ margin: 0; padding: 0; box-sizing: border-box; }}

html {{ scroll-behavior: smooth; }}

body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "PingFang SC", "Microsoft YaHei", sans-serif;
    font-size: 14px;
    line-height: 1.6;
    color: var(--gray-800);
    background: #f5f6f8;
}}

.container {{
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}}

/* Header */
.header {{
    background: linear-gradient(135deg, var(--dark) 0%, #2c3e50 100%);
    color: var(--white);
    padding: 32px 40px;
    border-radius: var(--radius);
    margin-bottom: 24px;
    box-shadow: var(--shadow);
}}

.header h1 {{
    font-size: 24px;
    font-weight: 600;
    margin-bottom: 8px;
}}

.header .meta {{
    font-size: 13px;
    color: rgba(255,255,255,0.75);
    display: flex;
    gap: 24px;
    flex-wrap: wrap;
    margin-top: 12px;
}}

.header .meta span {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
}}

/* Nav Bar */
.nav-bar {{
    position: sticky;
    top: 0;
    z-index: 100;
    background: var(--white);
    border-bottom: 2px solid var(--dark);
    margin-bottom: 24px;
    display: flex;
    gap: 0;
    border-radius: 0 0 var(--radius) var(--radius);
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}}
.nav-bar a {{
    display: block;
    padding: 13px 24px;
    text-decoration: none;
    color: var(--gray-600);
    font-size: 13px;
    font-weight: 600;
    border-bottom: 3px solid transparent;
    transition: all 0.15s;
}}
.nav-bar a:hover,
.nav-bar a:target {{
    color: var(--dark);
    border-bottom-color: var(--dark);
    background: var(--gray-100);
}}

/* Section */
.section {{
    background: var(--white);
    border-radius: var(--radius);
    padding: 28px 32px;
    margin-bottom: 20px;
    box-shadow: var(--shadow);
}}

.section h2 {{
    font-size: 18px;
    font-weight: 600;
    color: var(--dark);
    margin-bottom: 16px;
    padding-bottom: 12px;
    border-bottom: 2px solid var(--gray-200);
}}

/* Mega Section —— 四大板块容器 */
.mega-section {{
    margin-bottom: 32px;
    box-shadow: var(--shadow);
}}
.mega-section-header {{
    background: var(--dark);
    color: #fff;
    padding: 14px 24px;
    font-size: 16px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 10px;
    border-radius: var(--radius) var(--radius) 0 0;
}}
.mega-section-header .mega-num {{
    background: rgba(255,255,255,0.18);
    width: 28px; height: 28px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px;
    flex-shrink: 0;
}}
.mega-section-body {{
    border: 2px solid var(--gray-200);
    border-top: none;
    border-radius: 0 0 var(--radius) var(--radius);
    padding: 16px;
    background: #fafbfc;
}}
.mega-section-body .section {{
    box-shadow: none;
    border: 1px solid var(--gray-200);
    margin-bottom: 12px;
}}
.mega-section-body .section:last-child {{
    margin-bottom: 0;
}}
.mega-section-body > #export-panel {{
    box-shadow: none;
    border: 1px solid var(--gray-200);
    margin-bottom: 0;
}}

.section h3 {{
    font-size: 15px;
    font-weight: 600;
    color: var(--gray-800);
    margin: 20px 0 12px;
}}

.section-note {{
    font-size: 13px;
    color: var(--gray-600);
    margin-bottom: 16px;
    padding: 8px 12px;
    background: var(--gray-100);
    border-radius: 4px;
    border-left: 3px solid var(--info);
}}

.empty-state {{
    text-align: center;
    color: var(--gray-600);
    padding: 40px;
    font-size: 15px;
}}

/* Info callout */
.info-callout {{
    background: #e8f4fd;
    border: 1px solid #b3d9ff;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 16px;
    font-size: 13px;
    color: #1a5c8a;
    line-height: 1.7;
}}

.info-callout strong {{
    color: #0d3b5e;
}}

/* KPI Cards */
.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 16px;
    margin-bottom: 8px;
}}

.kpi-card {{
    background: var(--white);
    border: 1px solid var(--gray-200);
    border-radius: var(--radius);
    padding: 20px 16px;
    text-align: center;
    transition: box-shadow 0.15s;
}}

.kpi-card:hover {{
    box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}}

.kpi-value {{
    font-size: 28px;
    font-weight: 700;
    color: var(--dark);
    margin-bottom: 4px;
}}

.kpi-label {{
    font-size: 12px;
    color: var(--gray-600);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}

/* Summary Table */
.summary-table {{
    width: 100%;
    border-collapse: collapse;
}}

.summary-table th {{
    background: var(--gray-100);
    padding: 10px 14px;
    text-align: center;
    font-weight: 600;
    font-size: 13px;
    border-bottom: 2px solid var(--gray-300);
}}

.summary-table td {{
    padding: 10px 14px;
    text-align: center;
    font-size: 14px;
    border-bottom: 1px solid var(--gray-200);
}}

.dot {{
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 4px;
}}

.dot-danger {{ background: var(--danger); }}
.dot-warning {{ background: var(--warning); }}
.dot-info {{ background: var(--info); }}
.dot-success {{ background: var(--success); }}

/* Tables */
table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}}

thead th {{
    position: sticky;
    top: 0;
    z-index: 5;
    background: var(--gray-100);
    padding: 10px 10px;
    text-align: left;
    font-weight: 600;
    font-size: 12px;
    color: var(--gray-800);
    border-bottom: 2px solid var(--gray-300);
    white-space: nowrap;
}}

tbody td {{
    padding: 8px 10px;
    border-bottom: 1px solid var(--gray-200);
    vertical-align: top;
}}

tr.collapsed-row {{ display: none; }}
tbody tr:hover {{
    background: #e8f0fe;
}}

/* Long-text truncation — clamp to 2 lines */
.cell-trunc {{
    max-width: 180px;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    font-size: 11px;
    line-height: 1.4;
    word-break: break-all;
}}

.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
.term-cell {{ font-weight: 500; max-width: 280px; word-break: break-word; }}

/* Badges */
.badge {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
}}

.badge-danger {{ background: var(--danger-bg); color: var(--danger); border: 1px solid var(--danger); }}
.badge-warning {{ background: var(--warning-bg); color: #b8860b; border: 1px solid var(--warning); }}
.badge-info {{ background: var(--info-bg); color: var(--info); border: 1px solid var(--info); }}
.badge-success {{ background: var(--success-bg); color: var(--success); border: 1px solid var(--success); }}

/* ASIN links */
.asin-link {{
    color: #007bff;
    text-decoration: none;
    font-family: "SF Mono", "Fira Code", monospace;
    font-size: 12px;
}}

.asin-link:hover {{
    text-decoration: underline;
}}

/* Strategy box */
.strategy-box {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
}}

.strategy-item {{
    background: var(--gray-100);
    border-radius: 6px;
    padding: 14px 16px;
}}

.strategy-item .label {{
    font-size: 11px;
    color: var(--gray-600);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 4px;
}}

.strategy-item .value {{
    font-size: 15px;
    font-weight: 600;
    color: var(--dark);
}}

/* Print */
@media print {{
    body {{ background: white; }}
    .section {{ box-shadow: none; border: 1px solid #ddd; break-inside: avoid; }}
    .header {{ background: var(--dark) !important; -webkit-print-color-adjust: exact; }}
}}

/* Footer */
.footer {{
    text-align: center;
    color: var(--gray-600);
    font-size: 12px;
    padding: 24px;
}}

.footer p {{ margin-bottom: 4px; }}

    /* Export Panel */
    .export-group {{
        margin-bottom: 16px;
        border: 1px solid var(--gray-300);
        border-radius: 6px;
        overflow: hidden;
    }}
    .export-header {{
        background: var(--gray-100);
        padding: 8px 12px;
        font-size: 13px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .export-count {{
        font-size: 11px;
        color: var(--gray-600);
        background: var(--white);
        padding: 2px 8px;
        border-radius: 10px;
    }}
    .export-textarea {{
        width: 100%;
        border: none;
        padding: 10px 12px;
        font-family: "SF Mono", "Fira Code", "Consolas", monospace;
        font-size: 12px;
        line-height: 1.6;
        resize: vertical;
        background: #fafafa;
        color: var(--dark);
        box-sizing: border-box;
    }}
    .export-textarea:focus {{
        outline: 2px solid #adb5bd;
        background: #fff;
    }}
    .copy-btn {{
        display: block;
        width: 100%;
        padding: 8px;
        background: #6c757d;
        color: #fff;
        border: none;
        border-radius: 4px;
        font-size: 13px;
        font-weight: 500;
        cursor: pointer;
        transition: background 0.15s;
    }}
    .copy-btn:hover {{
        background: #545b62;
    }}
    .copy-btn.copied {{
        background: #6b8a7a;
    }}

</style>
</head>
<body>
<div class="container">

<!-- HEADER -->
<div class="header">
    <h1>{report_title}</h1>
    <div class="meta">
        <span>生成时间: {date_str} {time_str}</span>
        <span>品牌: {PRODUCT['brand']}</span>
        <span>产品: {PRODUCT['name_cn']}</span>
        <span>售价: {format_currency(PRODUCT['price'])}</span>
        <span>毛利率: {PRODUCT['margin']*100:.0f}%</span>
        <span>止损线: {format_currency(PRODUCT['stop_loss'])}</span>
    </div>
</div>

<!-- NAV BAR -->
<div class="nav-bar">
    <a href="#sec-overview">一 · 产品表现</a>
    <a href="#sec-export">二 · 导出面板</a>
    <a href="#sec-diagnosis">三 · 搜索词诊断</a>
    <a href="#sec-actions">四 · ASIN 诊断</a>
</div>

<!-- ============================================================
     板块一：产品表现
     ============================================================ -->
<div class="mega-section" id="sec-overview">
    <div class="mega-section-header">
        <span class="mega-num">一</span> 产品表现
    </div>
    <div class="mega-section-body">

        <!-- 分析策略 -->
        <div class="section">
            <h2>分析策略</h2>
            <div class="strategy-box">
                <div class="strategy-item">
                    <div class="label">产品阶段</div>
                    <div class="value">{PRODUCT['stage']}</div>
                </div>
                <div class="strategy-item">
                    <div class="label">否定策略</div>
                    <div class="value">{PRODUCT['strategy']}</div>
                </div>
                <div class="strategy-item">
                    <div class="label">广告目标</div>
                    <div class="value">{PRODUCT['goal']}</div>
                </div>
                <div class="strategy-item">
                    <div class="label">止损线 / ACoS 红线 / ACoS 黄线</div>
                    <div class="value">{format_currency(PRODUCT['stop_loss'])} / {PRODUCT['acos_red']} / {PRODUCT['acos_yellow']}</div>
                </div>
                <div class="strategy-item">
                    <div class="label">数据周期</div>
                    <div class="value">{DATA_DATE_RANGE}</div>
                </div>
                <div class="strategy-item">
                    <div class="label">报告类型</div>
                    <div class="value">搜索词 + ASIN 商品投放</div>
                </div>
            </div>
        </div>

        <!-- KPI Overview + 四级标签 -->
        <div class="section">
            <h2>分析概览</h2>
            {kpi_cards}
            {summary_rows}
            {data_note}
        </div>

    </div>
</div>

<!-- ============================================================
     板块二：导出面板
     ============================================================ -->
{(''.join(['<div class="mega-section" id="sec-export"><div class="mega-section-header"><span class="mega-num">二</span> 导出面板</div><div class="mega-section-body"><div class="section"><h2>📋 导出面板</h2>', export_panel, '</div></div></div>']) if export_panel else '')}

<!-- ============================================================
     板块三：搜索词诊断
     ============================================================ -->
<div class="mega-section" id="sec-diagnosis">
    <div class="mega-section-header">
        <span class="mega-num">三</span> 搜索词诊断
    </div>
    <div class="mega-section-body">

        <!-- 📊 搜索词全量聚合视图 -->
        {aggregated_table}

        <!-- 词组否定词根分析 (conditional) -->
        {(''.join(['<div class="section">', root_section, '</div>']) if root_section else '')}

        <!-- 新词投放机会 (conditional) -->
        {(''.join(['<div class="section">', opportunity_section, '</div>']) if opportunity_section else '')}

    </div>
</div>

<!-- ============================================================
     板块四：ASIN 诊断
     ============================================================ -->
<div class="mega-section" id="sec-actions">
    <div class="mega-section-header">
        <span class="mega-num">四</span> ASIN 诊断
    </div>
    <div class="mega-section-body">

        <!-- ASIN 分析 (conditional) -->
        {(''.join(['<div class="section"><h2>商品投放 ASIN 分析</h2>', asin_section, '</div>']) if asin_section else '')}

    </div>
</div>

<!-- FOOTER -->
<div class="footer">
    <p>此报告由 {PRODUCT["brand"]} 否定关键词优化工具自动生成</p>
    <p>生成时间: {date_str} {time_str} | 基于过去{DATA_PERIOD_DAYS}天广告数据</p>
    <p style="margin-top:8px; color:#999;">否定建议仅供参考，最终决策请结合业务判断。核心品类词永不否定。</p>
</div>

</div>





"""
    # Append </body>, clipboard JS, then </html>
    html += '</body>\n<script>\nfunction copyExport(id) {\n    var el = document.getElementById(id);\n    if (!el) return;\n    el.select();\n    el.setSelectionRange(0, 99999);\n    try {\n        navigator.clipboard.writeText(el.value).then(function() {\n            var btn = el.nextElementSibling;\n            var orig = btn.textContent;\n            btn.textContent = "✅ 已复制!";\n            btn.classList.add("copied");\n            setTimeout(function() {\n                btn.textContent = orig;\n                btn.classList.remove("copied");\n            }, 1500);\n        });\n    } catch(e) {\n        document.execCommand("copy");\n        var btn = el.nextElementSibling;\n        var orig = btn.textContent;\n        btn.textContent = "✅ 已复制!";\n        btn.classList.add("copied");\n        setTimeout(function() {\n            btn.textContent = orig;\n            btn.classList.remove("copied");\n        }, 1500);\n    }\n}\n</script>\n</html>\n'

    return html

def main():
    html = build_html()

    # Save
    now = datetime.now()
    filename = f"reports/negative-keyword-report-{now.strftime('%Y-%m-%d')}-{now.strftime('%H%M')}.html"
    import os
    os.makedirs('reports', exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"Report saved to: {filename}")
    print(f"File size: {len(html):,} bytes")

    # Print absolute path for browser opening
    abs_path = os.path.abspath(filename)
    print(f"Absolute path: {abs_path}")

    return abs_path

if __name__ == '__main__':
    path = main()
    print(f"\nFILEPATH:{path}")

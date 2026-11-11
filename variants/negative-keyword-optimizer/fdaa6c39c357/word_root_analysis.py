#!/usr/bin/env python3
"""
Phase 2.5: Word Root Aggregation Analysis v2
- 财务影响评分（词频 + 花费加权）
- 动态绝对有害词根检测（数据驱动，不依赖硬编码白名单）
- 严格噪音过滤（好词池只保留有数据支撑的词）
- 共现聚合（语义相近的词根自动归组）
"""
import csv
import json
import re
import sys
import io
from collections import defaultdict, Counter
from product_config import PRODUCT, DATA_KW_CSV, DATA_ASIN_CSV

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# ============================================================
# CONFIG
# ============================================================
STOP_LOSS = PRODUCT['stop_loss']
ACOS_RED = PRODUCT['margin']
ACOS_YELLOW = PRODUCT['margin'] * 1.5  # M × 1.5

STOP_WORDS = {'for', 'with', 'and', 'of', 'in', 'the', 'a', 'an', 'to', 'at', 'on', 'by', 'is', 'are', 'or', 'as', 'it', 'be', 'no', 'not', 'but', 'from'}

WEAK_SIGNAL = {'kit', 'set', 'pack', 'assortment', 'variety', 'piece', 'lot', 'bulk', 'pcs', 'pack of', 'box'}

PRODUCT_KW = set(PRODUCT.get('product_keywords', []))

CORE_PRODUCT_WORDS = PRODUCT_KW | {
    'terminal', 'terminals', 'connector', 'connectors', 'crimp', 'crimping',
    'wire', 'wires', 'cable', 'cables', 'electrical', 'electric', 'heat shrink',
    'heat', 'shrink', 'tubing', 'shrink tubing',
    'spade', 'spades', 'fork', 'female', 'male',
}

# Roots appearing in proven_good at > 20:1 ratio vs bad frequency
# are too common to be useful negation signals (e.g., product attribute words)
COMMONALITY_RATIO_THRESHOLD = 20

BRAND_WORDS = set(PRODUCT['brand_variants']) | set(PRODUCT.get('competitor_brands', []))

QUALITY_ADJ = {'heavy duty', 'durable', 'high quality', 'professional', 'premium', 'best', 'superior', 'good'}

# Spec-indicator root protection: roots that match spec patterns are NEVER phrase-negated.
# They describe the product itself (gauge, size, color, etc.) — different notations
# of the same spec (e.g., 12awg vs 12-10) must not be killed by one notation's poor data.
_raw_specs = PRODUCT.get('spec_indicators', [])
SPEC_PROTECTED = set()
for _s in _raw_specs:
    _s_norm = _s.lower().replace('-', '').replace(' ', '')
    SPEC_PROTECTED.add(_s.lower())
    SPEC_PROTECTED.add(_s_norm)
# Also protect common gauge/spec measurement units
SPEC_PROTECTED.update({'awg', 'gauge', 'ga', 'mm', 'inch', 'inches'})

def _is_spec_root(root):
    """Check if a root is a specification indicator (gauge, size, etc.)
    that should never be phrase-negated."""
    r = root.lower().replace('-', '').replace(' ', '')
    if r in SPEC_PROTECTED:
        return True
    # Check if root contains a spec indicator (e.g., "12awg" contains "awg")
    for sp in SPEC_PROTECTED:
        if len(sp) >= 2 and (sp in r or r in sp):
            return True
    # Check if root is purely numeric+unit (e.g., "10awg", "12-10", "16ga")
    if re.match(r'^[\d#][\d\-/]*\s*(awg|ga|gauge|mm)?$', root.lower()):
        return True
    return False

# Static harmful whitelist — still used as a supplemental signal,
# but dynamic detection (§4) is the primary mechanism
ABSOLUTE_HARMFUL = {
    'free', 'free shipping', 'free sample', 'giveaway',
    'used', 'refurbished', 'second hand', 'pre owned',
    'repair', 'fix', 'how to', 'tutorial', 'diy', 'replacement parts',
    'manual', 'instructions', 'diagram', 'schematic', 'video', 'youtube',
    'wholesale', 'custom', 'customized', 'oem', 'private label', 'bulk order',
    'cheapest', 'clearance', 'liquidation', 'discount code', 'coupon code',
    'jobs', 'hiring', 'career', 'internship',
}

NORMALIZE = {
    'waterproof': 'waterproof',
    'water proof': 'waterproof',
    'water resistant': 'waterproof',
    'connector': 'connector',
    'connectors': 'connector',
    'connecting': 'connector',
    'stainless': 'stainless steel',
    'insulated': 'insulated',
    'uninsulated': 'uninsulated',
    'non insulated': 'uninsulated',
    'non-insulated': 'uninsulated',
    'butt connector': 'butt connector',
    'butt connectors': 'butt connector',
}


def normalize_word(w):
    w = w.lower().strip()
    return NORMALIZE.get(w, w)


def segment_search_term(term):
    """Split search term into word roots, removing stop words and core words."""
    term_lower = term.lower().strip()
    words = term_lower.split()
    filtered = []
    for w in words:
        w = normalize_word(w)
        if w in STOP_WORDS:
            continue
        if w in WEAK_SIGNAL:
            continue
        if w in BRAND_WORDS:
            continue
        if w in QUALITY_ADJ:
            continue
        if re.match(r'^[\d]+[/\d]*$', w):
            continue
        if w in {'awg', 'gauge', 'inch', 'mm', 'cm', 'ft', 'feet', 'pack'}:
            continue
        filtered.append(w)

    roots = []
    for w in filtered:
        if w not in CORE_PRODUCT_WORDS:
            roots.append(w)

    for i in range(len(filtered) - 1):
        bigram = f"{filtered[i]} {filtered[i+1]}"
        if bigram not in CORE_PRODUCT_WORDS:
            roots.append(bigram)

    return roots


def classify_terms(all_rows_lookup, bad_lower):
    """Classify all terms into tiers based on data quality.

    Returns:
        proven_good: {term: row} — has orders OR (spend >= stop_loss AND has product_kw)
        unproven: {term: row} — some data but not enough to judge
        noise: set of terms — excluded from analysis entirely
    """
    proven_good = {}
    unproven = {}
    noise = set()

    for term, row in all_rows_lookup.items():
        if term in bad_lower:
            continue

        orders = row.get('orders', 0)
        spend = row.get('spend', 0)
        clicks = row.get('clicks', 0)
        has_kw = any(kw.lower() in term.lower() for kw in PRODUCT_KW)

        if orders > 0 or has_kw:
            # Has real signal: either converted or clearly about our product
            proven_good[term] = row
        elif spend >= STOP_LOSS or clicks >= 15:
            # Sufficient data to judge: spent enough or had enough clicks
            unproven[term] = row
        else:
            # Noise: 0 orders, low spend, low clicks — not enough data
            noise.add(term)

    return proven_good, unproven, noise


def check_collateral_damage(root, proven_good, unproven):
    """Smart collateral check using tiered term pools.

    Returns: (true_good_terms, unproven_terms)
    - true_good: terms from proven_good pool containing this root
    - unproven: terms from unproven pool containing this root
    - Noise terms are excluded entirely
    """
    root_lower = root.lower()
    true_good = []
    unproven_terms = []

    for term in proven_good:
        if root_lower in term.lower():
            true_good.append(term)

    for term in unproven:
        if root_lower in term.lower():
            unproven_terms.append(term)

    return true_good, unproven_terms


def detect_dynamic_harmful(root, bad_terms, all_rows_lookup):
    """Data-driven detection of absolutely harmful roots.

    A root is dynamically harmful if:
    1. Total orders across ALL terms (bad + good) containing this root == 0, AND
    2. Total bad spend >= stop_loss (real money being wasted)

    Also checks: root appears ONLY in bad terms (nowhere in any non-bad term).
    """
    root_lower = root.lower()

    total_orders_all = 0
    total_bad_spend = 0.0
    appears_in_good = False

    for term, row in all_rows_lookup.items():
        if root_lower not in term.lower():
            continue
        total_orders_all += row.get('orders', 0)

        # Check if this term is bad
        if term.lower() in {b.lower() for b in bad_terms}:
            total_bad_spend += row.get('spend', 0)
        else:
            appears_in_good = True

    # Criterion 1: zero orders everywhere + significant money wasted
    if total_orders_all == 0 and total_bad_spend >= STOP_LOSS:
        return True, f'全网零转化 + 浪费${total_bad_spend:.2f}'

    # Criterion 2: root only exists in bad terms (nowhere in any good/unproven/noise term)
    if not appears_in_good and total_bad_spend >= STOP_LOSS:
        return True, f'仅出现在坏词中 + 浪费${total_bad_spend:.2f}'

    return False, ''


def compute_financial_impact(root, bad_terms, all_rows_lookup):
    """Calculate financial metrics for a root.

    Returns: {bad_spend, bad_sales, bad_clicks, bad_orders, bad_term_count,
              good_spend, good_sales, good_clicks, good_orders}
    """
    root_lower = root.lower()
    metrics = {'bad_spend': 0.0, 'bad_sales': 0.0, 'bad_clicks': 0, 'bad_orders': 0, 'bad_term_count': 0,
               'good_spend': 0.0, 'good_sales': 0.0, 'good_clicks': 0, 'good_orders': 0}

    bad_lower = {b.lower() for b in bad_terms}
    for term, row in all_rows_lookup.items():
        if root_lower not in term.lower():
            continue
        if term.lower() in bad_lower:
            metrics['bad_spend'] += row.get('spend', 0)
            metrics['bad_sales'] += row.get('sales', 0)
            metrics['bad_clicks'] += row.get('clicks', 0)
            metrics['bad_orders'] += row.get('orders', 0)
            metrics['bad_term_count'] += 1
        else:
            metrics['good_spend'] += row.get('spend', 0)
            metrics['good_sales'] += row.get('sales', 0)
            metrics['good_clicks'] += row.get('clicks', 0)
            metrics['good_orders'] += row.get('orders', 0)

    return metrics


def compute_cooccurrence(roots_list, term_roots_map, bad_terms):
    """Group roots that co-occur in the same bad terms.

    Uses Jaccard similarity: shared_terms / union_terms.
    Roots with Jaccard >= 0.25 are considered related.
    """
    # Build root → source terms mapping
    root_terms = defaultdict(set)
    for term in bad_terms:
        roots = term_roots_map.get(term, [])
        for r in roots:
            root_terms[r].add(term.lower())

    # Compute pairwise Jaccard for significant roots
    related = defaultdict(list)
    root_list = list(set(roots_list))

    for i, r1 in enumerate(root_list):
        terms1 = root_terms.get(r1, set())
        if not terms1:
            continue
        for r2 in root_list[i + 1:]:
            terms2 = root_terms.get(r2, set())
            if not terms2:
                continue
            intersection = terms1 & terms2
            if len(intersection) < 2:
                continue
            union = terms1 | terms2
            jaccard = len(intersection) / len(union)
            if jaccard >= 0.25:
                related[r1].append(r2)
                related[r2].append(r1)

    return dict(related)


def main():
    # Load AI filter results
    with open('output/ai_filter_results.json', 'r', encoding='utf-8') as f:
        keyword_results = json.load(f)

    # Collect all flagged bad terms
    bad_terms = []
    for item in keyword_results['flagged_items']:
        ai_label = item.get('ai_label', item['rule_label'])
        if '🔴' in item['rule_label'] or '🟡' in item['rule_label']:
            if ai_label in ('🔴 紧急否定', '🟡 建议否定'):
                bad_terms.append(item['search_term'])
            elif ai_label == '👀 观察':
                bad_terms.append(item['search_term'])

    # Build all_rows_lookup with full metrics
    all_rows_lookup = {}
    csv_path = DATA_KW_CSV
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            st = row.get('用户搜索词', '').strip()
            if st and row.get('用户搜索词是否否定', '').strip() != '精准否定':
                try:
                    orders = int(float(row.get('广告订单', 0)))
                except (ValueError, TypeError):
                    orders = 0
                try:
                    sales = float(row.get('广告销售额', 0))
                except (ValueError, TypeError):
                    sales = 0
                try:
                    spend = float(row.get('花费', 0))
                except (ValueError, TypeError):
                    spend = 0
                try:
                    clicks = int(float(row.get('点击', 0)))
                except (ValueError, TypeError):
                    clicks = 0
                all_rows_lookup[st.lower()] = {
                    'orders': orders, 'sales': sales, 'spend': spend, 'clicks': clicks
                }

    # Classify terms into tiers
    bad_lower = {b.lower() for b in bad_terms}
    proven_good, unproven, noise = classify_terms(all_rows_lookup, bad_lower)

    print(f"Bad terms (🔴+🟡 flagged): {len(bad_terms)}")
    print(f"Term pool: 真·好词={len(proven_good)}, 未验证={len(unproven)}, 噪音(已排除)={len(noise)}")

    # Segment bad terms into roots
    all_roots = []
    term_roots_map = {}
    for term in bad_terms:
        roots = segment_search_term(term)
        term_roots_map[term] = roots
        all_roots.extend(roots)

    root_counts = Counter(all_roots)
    significant_roots = {r: c for r, c in root_counts.items() if c >= 2}

    print(f"\n=== Word Root Analysis v2 ===")
    print(f"Total unique roots: {len(root_counts)}")
    print(f"Roots appearing >= 2 times: {len(significant_roots)}")

    if significant_roots:
        # Compute co-occurrence for semantic grouping
        cooccurrence = compute_cooccurrence(list(significant_roots.keys()), term_roots_map, bad_terms)

        # Header
        print(f"\n{'Root':<28} {'Freq':>4} {'Bad Spend':>10} {'Abs':>3} {'Dyn':>3} {'好词':>5} {'未验':>5} {'Financial Impact'}")
        print("-" * 110)

        root_results = []
        for root, count in sorted(significant_roots.items(), key=lambda x: -x[1]):
            # Financial impact
            fin = compute_financial_impact(root, bad_terms, all_rows_lookup)

            # Dynamic harmful detection
            is_dynamic, dynamic_reason = detect_dynamic_harmful(root, bad_terms, all_rows_lookup)
            is_abs = root.lower() in ABSOLUTE_HARMFUL
            combined_harmful = is_abs or is_dynamic

            # Collateral check using tiered pools
            true_good, unproven_terms = check_collateral_damage(root, proven_good, unproven)
            real_risk = len(true_good)

            # Filter: skip roots that are too common (appear in proven good at >20:1 ratio)
            # These are generic product attributes, not harmful signals
            if real_risk > 0 and real_risk / count > COMMONALITY_RATIO_THRESHOLD:
                print(f"{root:<28} {count:>4}  ─── 跳过 (过于常见, 好词/坏词比={real_risk}/{count})")
                continue

            # Related roots from co-occurrence
            related = cooccurrence.get(root, [])

            # === Decision matrix ===
            unproven_count = len(unproven_terms)
            bad_spend = fin['bad_spend']

            # Build recommendation
            if is_dynamic:
                harm_label = f'动态({dynamic_reason[:20]})'
            elif is_abs:
                harm_label = '白名单'
            else:
                harm_label = '-'

            if combined_harmful:
                # Either static or dynamic harmful — strong push for phrase negation
                if count >= 3 and bad_spend >= STOP_LOSS:
                    rec = '词组否定 (广告组级) ⚡ 财务止损'
                elif count >= 2:
                    rec = '词组否定 (广告组级, 有害词根)'
                else:
                    rec = '精准否定，关注此词根'
            elif real_risk == 0:
                # No proven good terms harmed — safe
                if bad_spend >= STOP_LOSS * 2 and count >= 3:
                    rec = f'词组否定 ✅ 安全 (节省${bad_spend:.0f})'
                elif count >= 5:
                    rec = '词组否定 (广告组级) ✅ 安全'
                elif count >= 3:
                    rec = '建议词组否定 (词频偏低)'
                else:
                    rec = '精准否定'
            elif real_risk <= 2 and bad_spend >= STOP_LOSS * 2:
                # High financial waste justifies small risk
                rec = f'词组否定 ⚠️ 误伤{real_risk}好词 (节省${bad_spend:.0f})'
            elif real_risk <= 2 and count >= 5:
                rec = f'词组否定 (广告组级) ⚠️ 可能误伤{real_risk}真·好词'
            elif real_risk <= 5 and count >= 3:
                rec = f'建议词组否定 ⚠️ 风险: 误伤{real_risk}真·好词'
            else:
                rec = f'降级为精准否定 (真·误伤{real_risk}词, 风险高)'

            # Display
            true_str = f'{real_risk}词' if real_risk else '无'
            unproven_str = f'{unproven_count}词' if unproven_count else '-'
            print(f"{root:<28} {count:>4} ${bad_spend:>8.2f} {('Y' if is_abs else '-'):>3} {('Y' if is_dynamic else '-'):>3} {true_str:>5} {unproven_str:>5} {rec}")

            if true_good and len(true_good) <= 3:
                print(f"  ⚠️ 真·好词受影响: {', '.join(true_good[:3])}")
            if unproven_terms and len(unproven_terms) <= 2:
                print(f"  ℹ️ 未验证词: {', '.join(unproven_terms[:2])}")
            if related:
                print(f"  🔗 关联词根: {', '.join(related[:4])}")

            # Root-level ACoS and CPA (across all terms containing this root)
            total_root_spend = fin['bad_spend'] + fin['good_spend']
            total_root_sales = fin['bad_sales'] + fin['good_sales']
            total_root_orders = fin['bad_orders'] + fin['good_orders']
            root_acos = (total_root_spend / total_root_sales) if total_root_sales > 0 else None
            root_cpa = (total_root_spend / total_root_orders) if total_root_orders > 0 else None

            root_results.append({
                'root': root,
                'frequency': count,
                'bad_spend': round(bad_spend, 2),
                'bad_sales': round(fin['bad_sales'], 2),
                'bad_clicks': fin['bad_clicks'],
                'bad_orders': fin['bad_orders'],
                'good_spend': round(fin['good_spend'], 2),
                'good_sales': round(fin['good_sales'], 2),
                'good_clicks': fin['good_clicks'],
                'good_orders': fin['good_orders'],
                'root_acos': round(root_acos, 4) if root_acos is not None else None,
                'root_cpa': round(root_cpa, 2) if root_cpa is not None else None,
                'absolute_harmful': is_abs,
                'dynamic_harmful': is_dynamic,
                'dynamic_harmful_reason': dynamic_reason if is_dynamic else '',
                'true_good_collateral': real_risk,
                'true_good_terms': true_good[:5],
                'unproven_collateral': unproven_count,
                'unproven_terms': unproven_terms[:5],
                'recommendation': rec,
                'related_roots': related[:5],
                'source_terms': [t for t in bad_terms if root.lower() in t.lower()],
            })

        # Save root analysis
        output = {
            'bad_terms_count': len(bad_terms),
            'proven_good_count': len(proven_good),
            'unproven_count': len(unproven),
            'noise_count': len(noise),
            'significant_roots': root_results,
        }
        with open('output/word_root_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"\nRoot analysis saved to output/word_root_analysis.json")

        # Print financial summary for top waste roots
        print(f"\n=== Top 5 Root by Financial Waste ===")
        by_waste = sorted(root_results, key=lambda x: -x['bad_spend'])[:5]
        for r in by_waste:
            print(f"  {r['root']:<30} 浪费${r['bad_spend']:.2f} ({r['frequency']}个坏词, {r['bad_clicks']}次点击, {r['bad_orders']}单)")

    else:
        print("No significant word roots found (all < 2 occurrences).")
        print("Recommendation: Use 精准否定 for individual search terms.")
        output = {
            'bad_terms_count': len(bad_terms),
            'proven_good_count': len(proven_good),
            'unproven_count': len(unproven),
            'noise_count': len(noise),
            'significant_roots': [],
        }
        with open('output/word_root_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

    # Print bad terms and their roots for reference
    print(f"\n=== Bad Terms and Their Roots ===")
    for term in sorted(bad_terms):
        roots = term_roots_map.get(term, [])
        non_core_roots = [r for r in roots if r not in CORE_PRODUCT_WORDS]
        if non_core_roots:
            print(f"  {term:<50} → {', '.join(non_core_roots[:5])}")

    # === Converting keyword root analysis (profitability of converting terms) ===
    conv_root_results = analyze_converting_roots(all_rows_lookup)
    if conv_root_results:
        with open('output/converting_root_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(conv_root_results, f, ensure_ascii=False, indent=2)
        print(f"\nConverting root analysis saved to output/converting_root_analysis.json")

    # === Non-converting keyword root analysis (v3 — tiered stop-loss) ===
    nc_results = analyze_non_converting_roots(all_rows_lookup)
    if nc_results:
        with open('output/non_converting_root_analysis.json', 'w', encoding='utf-8') as f:
            json.dump(nc_results, f, ensure_ascii=False, indent=2)
        print(f"\nNon-converting root analysis saved to output/non_converting_root_analysis.json")

    print("\nDone.")


# Single-char roots that are meaningless as negation signals
SINGLE_CHAR_FILTER = set('abcdefghijklmnopqrstuvwxyz0123456789-/.')

# Decimal spec patterns like "4.8", ".187", "2.8mm"
import re as _re
_DECIMAL_SPEC_RE = _re.compile(r'^\.?\d+\.?\d*(mm|cm|inch|in)?$')

def _is_noise_root(root):
    """Filter out single chars, pure numbers, decimal specs."""
    r = root.strip().lower()
    if len(r) <= 1:
        return True
    if r in SINGLE_CHAR_FILTER:
        return True
    if _DECIMAL_SPEC_RE.match(r):
        return True
    return False


def analyze_non_converting_roots(all_rows_lookup):
    """Root analysis across ALL search terms — not just non-converting.

    Pipeline:
    1. Split terms into converting (orders>0) vs non-converting (orders==0, spend>0)
    2. Extract roots from ALL terms (both pools together)
    3. For each root: NC waste + converting profit → true exclusivity
    4. Tiered decision: STOP_LOSS * coef (90%+ → ×2, 70-90% → ×3, 50-70% → ×5, <50% → never phrase negate)
    """
    # Step 1: Split pools
    converting_terms = {}
    nc_terms = []
    for term, row in all_rows_lookup.items():
        if row['spend'] <= 0:
            continue
        if row['orders'] > 0:
            converting_terms[term] = row
        else:
            nc_terms.append(term)

    if len(nc_terms) < 3:
        print(f"\n=== Root Analysis (All Terms) ===")
        print(f"Only {len(nc_terms)} non-converting terms, too few for root analysis.")
        return None

    total_nc_spend = sum(all_rows_lookup[t]['spend'] for t in nc_terms)
    total_nc_clicks = sum(all_rows_lookup[t]['clicks'] for t in nc_terms)

    print(f"\n=== Root Analysis (All Terms — validated across both pools) ===")
    print(f"Converting pool: {len(converting_terms)}, Non-converting: {len(nc_terms)}")
    print(f"Total NC waste: ${total_nc_spend:.2f}, clicks: {total_nc_clicks}")

    # Step 2: Extract roots from ALL terms (both pools)
    # Track per-term: which pool it belongs to, its roots
    all_terms = list(nc_terms) + list(converting_terms.keys())
    term_pool = {}  # term → 'nc' or 'conv'
    for t in nc_terms:
        term_pool[t] = 'nc'
    for t in converting_terms:
        term_pool[t] = 'conv'

    all_roots = []
    term_roots = {}
    for term in all_terms:
        roots = segment_search_term(term)
        term_roots[term] = roots
        all_roots.extend(roots)

    all_root_counts = Counter(all_roots)
    # Filter noise roots
    all_root_counts = Counter({r: c for r, c in all_root_counts.items() if not _is_noise_root(r)})

    display_threshold = 2
    significant = {r: c for r, c in all_root_counts.items() if c >= display_threshold}

    if not significant:
        print(f"  No roots appearing >= {display_threshold} times across all terms.")
        return None

    print(f"  Unique roots: {len(all_root_counts)}, significant (>={display_threshold}): {len(significant)}")

    # Spend brackets (NC only)
    high_spend_terms = [t for t in nc_terms if all_rows_lookup[t]['spend'] >= STOP_LOSS]
    mid_spend_terms = [t for t in nc_terms if STOP_LOSS * 0.5 <= all_rows_lookup[t]['spend'] < STOP_LOSS]

    print(f"  ≥ 止损线(${STOP_LOSS:.0f}): {len(high_spend_terms)} NC terms,  接近止损线: {len(mid_spend_terms)} NC terms")

    # Step 3: Per-root analysis — count from BOTH pools separately
    # For each root: how many NC terms contain it, and how many converting terms contain it
    root_nc_data = defaultdict(lambda: {'terms': set(), 'spend': 0.0, 'clicks': 0})
    root_conv_data = defaultdict(lambda: {'terms': set(), 'spend': 0.0, 'sales': 0.0, 'orders': 0})

    for term in nc_terms:
        term_lower = term.lower()
        for root in significant:
            if root.lower() in term_lower:
                row = all_rows_lookup[term]
                root_nc_data[root]['terms'].add(term)
                root_nc_data[root]['spend'] += row.get('spend', 0)
                root_nc_data[root]['clicks'] += row.get('clicks', 0)

    for term in converting_terms:
        term_lower = term.lower()
        row = converting_terms[term]
        for root in significant:
            if root.lower() in term_lower:
                root_conv_data[root]['terms'].add(term)
                root_conv_data[root]['spend'] += row.get('spend', 0)
                root_conv_data[root]['sales'] += row.get('sales', 0)
                root_conv_data[root]['orders'] += row.get('orders', 0)

    # === Tiered stop-loss definitions ===
    # (exclusivity_min, coefficient, label, decision)
    TIERS = [
        (90, 2.0, '词组否定', '词组否定'),
        (70, 3.0, '词组否定 ⚠️ 不可逆', '词组否定'),
        (50, 5.0, '关注 (排他性50-70%)', '关注'),
        (0,  float('inf'), '关注', '关注'),
    ]

    def get_tier(exclusivity):
        for excl_min, coeff, label, decision in TIERS:
            if exclusivity >= excl_min:
                return excl_min, STOP_LOSS * coeff, label, decision
        return 0, float('inf'), '关注', '关注'

    print(f"\n  {'Root':<28} {'全部词':>5} {'NC词':>4} {'出单词':>4} {'NC花费':>10} {'出单花费':>9} {'出单量':>6} {'出单销售额':>10} {'排他性':>7} {'根级ACoS':>8} {'根级CPA':>8} {'止损线':>8} {'决策'}")
    print("  " + "-" * 145)

    results = []
    for root, total_freq in sorted(significant.items(), key=lambda x: -x[1]):
        root_lower = root.lower()

        # NC data
        nd = root_nc_data[root]
        nc_count = len(nd['terms'])
        nc_spend = nd['spend']

        # Converting data
        cd = root_conv_data[root]
        conv_count = len(cd['terms'])
        conv_spend = cd['spend']
        conv_sales = cd['sales']
        conv_orders = cd['orders']

        # Exclusivity: what % of terms containing this root are NC
        total_terms_with_root = nc_count + conv_count
        exclusivity = (nc_count / total_terms_with_root * 100) if total_terms_with_root > 0 else 100.0

        # Tiered stop-loss
        excl_min, root_stop_loss, tier_label, decision_type = get_tier(exclusivity)

        # Revenue guard: root-level ACoS + CPA vs profit-per-order
        root_total_spend = nc_spend + conv_spend
        profit_per_order = PRODUCT['price'] * PRODUCT['margin']
        if conv_orders > 0:
            root_cpa = root_total_spend / conv_orders
        else:
            root_cpa = float('inf')
        if conv_sales > 0:
            root_acos = root_total_spend / conv_sales
        else:
            root_acos = float('inf')

        revenue_safe = root_cpa > profit_per_order

        # Spec root protection: gauge/size/color roots describe the product itself.
        # Different notations of the same spec (12awg vs 12-10) MUST NOT be
        # phrase-negated just because one notation has poor data.
        if _is_spec_root(root) and decision_type == '词组否定':
            decision_type = '关注'
            tier_label = '规格词根保护'

        # Decision
        if nc_spend >= root_stop_loss and revenue_safe:
            if decision_type == '词组否定':
                rec = '词组否定' if exclusivity >= 90 else '词组否定 ⚠️ 不可逆'
            else:
                rec = '关注 (花费${:.0f}/止损, 出单词碰撞{}词)'.format(nc_spend, conv_count)
                decision_type = '关注'
        elif nc_spend >= root_stop_loss and not revenue_safe:
            rec = '关注 (花费${:.0f}/止损, 但转化价值高)'.format(nc_spend)
            decision_type = '关注'
        elif exclusivity >= 50 and nc_spend >= root_stop_loss * 0.7:
            rec = '关注词根 (接近止损线, ${:.0f}/${:.0f})'.format(nc_spend, root_stop_loss)
            decision_type = '关注'
        elif nc_spend >= STOP_LOSS:
            rec = '关注 (花费${:.0f}/止损, 出单词碰撞{}词)'.format(nc_spend, conv_count)
            decision_type = '关注'
        else:
            rec = '不处理 (花费<${:.2f})'.format(STOP_LOSS)
            decision_type = '不处理'

        cpa_display = '${:.2f}'.format(root_cpa) if root_cpa != float('inf') else '∞'
        acos_display = '{:.0f}%'.format(root_acos * 100) if root_acos != float('inf') else '∞'
        print(f"  {root:<28} {total_freq:>5} {nc_count:>4} {conv_count:>4} ${nc_spend:>9.2f} ${conv_spend:>8.2f} {conv_orders:>6} ${conv_sales:>9.2f} {exclusivity:>6.0f}% {acos_display:>8} {cpa_display:>8} ${root_stop_loss:>7.2f} {rec}")

        if conv_count <= 3 and conv_count > 0:
            print(f"    ⚠️ 出单碰撞词: {', '.join(list(cd['terms'])[:3])}")

        nc_term_list = list(nd['terms'])
        results.append({
            'root': root,
            'total_frequency': total_freq,
            'nc_count': nc_count,
            'conv_count': conv_count,
            'nc_spend': round(nc_spend, 2),
            'nc_term_count': nc_count,
            'nc_terms_sample': nc_term_list[:5],
            '_nc_terms': nc_term_list,
            'exclusivity': round(exclusivity, 1),
            'converting_terms_sample': list(cd['terms'])[:5],
            'conv_spend': round(conv_spend, 2),
            'conv_sales': round(conv_sales, 2),
            'conv_orders': conv_orders,
            'root_acos': round(root_acos, 4) if root_acos != float('inf') else None,
            'root_cpa': round(root_cpa, 2) if root_cpa != float('inf') else None,
            'revenue_safe': revenue_safe,
            'tier_label': tier_label,
            'root_stop_loss': round(root_stop_loss, 2),
            'tier_exclusivity_min': excl_min,
            'decision_type': decision_type,
            'recommendation': rec,
        })

    # Split results by decision type (initial)
    phrase_negate = [r for r in results if r['decision_type'] == '词组否定' and r['exclusivity'] >= 90]
    phrase_negate_cautious = [r for r in results if r['decision_type'] == '词组否定' and r['exclusivity'] < 90]
    watch = [r for r in results if r['decision_type'] == '关注']

    # Step 4: Root containment optimization
    # When 1-gram is contained in 2-grams and both are safe, compare financial impact:
    #   Phrase-negating 1-gram = kill ALL its traffic → lose conv_profit
    #   Phrase-negating only 2-grams = keep conv traffic, uncover some waste → leave uncovered_waste
    # Downgrade 1-gram when conv_profit > uncovered_waste (killing profit worse than leaving waste)
    margin = PRODUCT['margin']
    profit_per_order = PRODUCT['price'] * margin
    containment_log = []

    for r in phrase_negate[:]:  # iterate copy since we may modify the list
        root_lower = r['root'].lower()

        # Find longer safe roots that contain this one (substring containment)
        containing = [c for c in phrase_negate
                      if c['root'].lower() != root_lower
                      and root_lower in c['root'].lower()]

        if not containing:
            continue

        # Get the set of non-converting terms for this root
        r_nc_terms = set()
        for t in nc_terms:
            if root_lower in t.lower():
                r_nc_terms.add(t)

        # Get union of non-converting terms covered by containing roots
        covered_terms = set()
        for c in containing:
            c_lower = c['root'].lower()
            for t in nc_terms:
                if c_lower in t.lower():
                    covered_terms.add(t)

        uncovered_terms = r_nc_terms - covered_terms
        uncovered_waste = sum(all_rows_lookup[t]['spend'] for t in uncovered_terms)
        covered_waste = r['nc_spend'] - uncovered_waste

        # Profit at risk: if we phrase-negate this root, we lose ALL its converting traffic
        conv_profit = (r['conv_sales'] * margin - r['conv_spend']) if r['conv_orders'] > 0 else 0.0

        # Decision: containment always triggers downgrade
        #   1. uncovered_waste ≤ 0 → fully redundant, downgrade to watch (same terms)
        #   2. uncovered_waste > 0 → downgrade to precise negation (longer root covers bulk)
        #   3. Always: shorter root must not remain as phrase negation alongside longer root
        should_downgrade = True
        downgrade_reason = ''
        new_decision_type = '关注'

        containing_names = ', '.join(c['root'] for c in containing[:3])

        if uncovered_waste <= 0.01:
            # Fully redundant — longer root already covers everything
            downgrade_reason = '冗余 (与 {} 提取词完全相同)'.format(
                ', '.join(c['root'] for c in containing[:2]))
        else:
            # Partial overlap — downgrade to precise negation for uncovered terms only
            uncovered_term_list = sorted(uncovered_terms, key=lambda t: all_rows_lookup[t]['spend'], reverse=True)[:5]
            uncovered_term_preview = ', '.join(uncovered_term_list[:3])
            downgrade_reason = '降级为精准否定 ({c}词组已覆盖${covered:.0f}, 精准否定剩余${uncovered:.0f}: {terms})'.format(
                c=containing_names,
                covered=covered_waste,
                uncovered=uncovered_waste,
                terms=uncovered_term_preview)

        r['decision_type'] = new_decision_type
        r['recommendation'] = downgrade_reason
        r['containment_downgraded'] = True
        r['contained_by'] = [c['root'] for c in containing]
        r['covered_waste'] = round(covered_waste, 2)
        r['uncovered_waste'] = round(uncovered_waste, 2)
        r['conv_profit_at_risk'] = round(conv_profit, 2)

        phrase_negate.remove(r)
        watch.append(r)

        containment_log.append(
            f"  ↓ '{r['root']}': {downgrade_reason}"
        )

    if containment_log:
        print(f"\n  --- Containment Optimization ---")
        for log in containment_log:
            print(log)

    # Split results by classification
    low_spend_roots = [r for r in results if r['decision_type'] == '不处理']

    print(f"\n  Results: {len(phrase_negate)} phrase (safe), {len(phrase_negate_cautious)} phrase (cautious), "
          f"{len(watch)} watch, {len(low_spend_roots)} low-spend")

    # === Dual-root extraction from low-spend roots' non-converting terms ===
    # When individual roots have < STOP_LOSS waste, their terms may still reveal
    # valuable patterns when two roots co-occur in the same search term.
    dual_roots = []
    if low_spend_roots:
        # Collect all unique non-converting terms from low-spend roots
        low_spend_terms = set()
        for r in low_spend_roots:
            for t in r.get('_nc_terms', []):
                low_spend_terms.add(t)

        # For each term, extract roots and generate all 2-root combinations
        from collections import defaultdict as _dd
        dual_root_data = _dd(lambda: {'spend': 0.0, 'terms': set()})
        for term in low_spend_terms:
            roots = segment_search_term(term)
            if len(roots) < 2:
                continue
            for i in range(len(roots)):
                for j in range(i + 1, len(roots)):
                    pair = tuple(sorted([roots[i], roots[j]]))
                    dual_root_data[pair]['spend'] += all_rows_lookup[term]['spend']
                    dual_root_data[pair]['terms'].add(term)

        # Build sorted list of significant dual-roots (freq >= 2)
        dual_roots = []
        for pair, d in dual_root_data.items():
            freq = len(d['terms'])
            if freq >= 2:
                dual_roots.append({
                    'root_pair': ' + '.join(pair),
                    'frequency': freq,
                    'total_spend': round(d['spend'], 2),
                    'terms': sorted(d['terms'])[:5],
                })
        dual_roots.sort(key=lambda x: -x['total_spend'])

        if dual_roots:
            print(f"\n  --- Dual-Root Co-occurrence (低花费词根组合) ---")
            print(f"  {'Root Pair':<40} {'Freq':>4} {'Total Spend':>12}  Sample Terms")
            print("  " + "-" * 100)
            for dr in dual_roots[:30]:
                samples = ', '.join(dr['terms'][:2])
                print(f"  {dr['root_pair']:<40} {dr['frequency']:>4} ${dr['total_spend']:>11.2f}  {samples[:60]}")
            if len(dual_roots) > 30:
                print(f"  ... and {len(dual_roots) - 30} more dual-root pairs")
        else:
            print(f"\n  No significant dual-root pairs found among {len(low_spend_terms)} low-spend terms.")

    return {
        'nc_term_count': len(nc_terms),
        'nc_total_spend': round(total_nc_spend, 2),
        'nc_total_clicks': total_nc_clicks,
        'converting_pool_size': len(converting_terms),
        'high_spend_count': len(high_spend_terms),
        'high_spend_total': round(sum(all_rows_lookup[t]['spend'] for t in high_spend_terms), 2),
        'mid_spend_count': len(mid_spend_terms),
        'mid_spend_total': round(sum(all_rows_lookup[t]['spend'] for t in mid_spend_terms), 2),
        'significant_roots': results,
        'phrase_negate_safe': phrase_negate,
        'phrase_negate_cautious': phrase_negate_cautious,
        'watch_roots': watch,
        'low_spend_root_count': len(low_spend_roots),
        'low_spend_total_waste': round(sum(r['nc_spend'] for r in low_spend_roots), 2),
        'dual_roots': dual_roots,
    }

def analyze_converting_roots(all_rows_lookup):
    """Root analysis for CONVERTING keywords with poor performance.

    Finds word roots among terms that DO convert, but at a loss:
    - CPA exceeds profit per order (each sale costs more than it earns)
    - High spend, few orders, low sales — converting but not worth it

    Pipeline:
    1. Split converting terms by profitability: wasteful vs good
    2. Extract roots from wasteful-converting pool only
    3. Per-root: spend, orders, sales, CPA, ACoS, collision with good pool
    4. Decision: phrase negation (exclusive to waste) or precise negation (mixed)
    """
    profit_per_order = PRODUCT['price'] * PRODUCT['margin']

    # Step 1: Split converting terms
    wasteful_conv = {}
    good_conv = {}
    for term, row in all_rows_lookup.items():
        if row['spend'] <= 0 or row['orders'] <= 0:
            continue
        cpa = row['spend'] / row['orders']
        # Wasteful: CPA exceeds profit, or high spend with very few orders
        if cpa > profit_per_order or (row['orders'] <= 2 and row['spend'] >= STOP_LOSS * 2):
            wasteful_conv[term] = row
        else:
            good_conv[term] = row

    if len(wasteful_conv) < 3:
        print(f"\n=== Converting Root Analysis ===")
        print(f"Wasteful-converting: {len(wasteful_conv)} terms, Good-converting: {len(good_conv)}")
        print(f"Too few wasteful-converting terms for root analysis.")
        return None

    total_waste_spend = sum(r['spend'] for r in wasteful_conv.values())
    total_waste_orders = sum(r['orders'] for r in wasteful_conv.values())
    total_waste_sales = sum(r['sales'] for r in wasteful_conv.values())

    print(f"\n=== Converting Root Analysis (Poor ROAS) ===")
    print(f"Wasteful-converting: {len(wasteful_conv)} terms, Good-converting: {len(good_conv)}")
    print(f"Waste spend: ${total_waste_spend:.2f}, orders: {total_waste_orders}, sales: ${total_waste_sales:.2f}")
    print(f"Profit/order: ${profit_per_order:.2f}")

    # Step 2: Extract roots from wasteful-converting pool
    wc_roots = []
    wc_term_roots = {}
    for term in wasteful_conv:
        roots = segment_search_term(term)
        wc_term_roots[term] = roots
        wc_roots.extend(roots)

    wc_root_counts = Counter(wc_roots)
    wc_root_counts = Counter({r: c for r, c in wc_root_counts.items() if not _is_noise_root(r)})

    display_threshold = 2
    significant = {r: c for r, c in wc_root_counts.items() if c >= display_threshold}

    if not significant:
        print(f"  No roots appearing >= {display_threshold} times among wasteful-converting terms.")
        return None

    print(f"  Unique roots: {len(wc_root_counts)}, significant (>={display_threshold}): {len(significant)}")

    # Step 3: Per-root analysis — collision with good converting pool
    root_good_data = defaultdict(lambda: {'terms': set(), 'spend': 0.0, 'sales': 0.0, 'orders': 0})
    for term in good_conv:
        term_lower = term.lower()
        row = good_conv[term]
        for root in significant:
            if root.lower() in term_lower:
                root_good_data[root]['terms'].add(term)
                root_good_data[root]['spend'] += row.get('spend', 0)
                root_good_data[root]['sales'] += row.get('sales', 0)
                root_good_data[root]['orders'] += row.get('orders', 0)

    # Root-level metrics
    def compute_root_conv_metrics(root_lower):
        """Get waste + good metrics for a root."""
        w_spend = 0.0; w_sales = 0.0; w_orders = 0; w_terms = []
        for t in wasteful_conv:
            if root_lower in t.lower():
                r = wasteful_conv[t]
                w_spend += r['spend']; w_sales += r['sales']; w_orders += r['orders']
                w_terms.append(t)

        gd = root_good_data.get(root_lower, {'spend': 0, 'sales': 0, 'orders': 0, 'terms': set()})
        return w_spend, w_sales, w_orders, w_terms, gd['spend'], gd['sales'], gd['orders'], gd['terms']

    results = []
    for root, count in sorted(significant.items(), key=lambda x: -x[1]):
        root_lower = root.lower()
        w_spend, w_sales, w_orders, w_terms, g_spend, g_sales, g_orders, g_terms = compute_root_conv_metrics(root_lower)

        # Exclusivity: what % of total root occurrences are in wasteful pool
        total_terms_with_root = count + len(g_terms)
        exclusivity = (count / total_terms_with_root * 100) if total_terms_with_root > 0 else 100.0

        # Root-level CPA and ACoS (across all terms containing this root)
        total_root_spend = w_spend + g_spend
        total_root_sales = w_sales + g_sales
        total_root_orders = w_orders + g_orders
        root_acos = (total_root_spend / total_root_sales) if total_root_sales > 0 else None
        root_cpa = (total_root_spend / total_root_orders) if total_root_orders > 0 else None

        # Decision: financial test — does saving waste outweigh losing good profit?
        # Good profit = revenue we'd lose if we phrase-negate this root
        good_profit = (g_sales * PRODUCT['margin'] - g_spend) if g_orders > 0 else 0
        net_benefit = w_spend - good_profit  # positive = we save more than we lose

        if exclusivity >= 40 and w_spend >= STOP_LOSS * 2 and net_benefit > 0:
            decision_type = '词组否定'
            rec = '词组否定 (节省${:.0f}, 好词利润${:.0f})'.format(w_spend, good_profit)
        elif exclusivity >= 20 and w_spend >= STOP_LOSS:
            decision_type = '精准否定'
            rec = '精准否定浪费词 (${:.0f}浪费)'.format(w_spend)
        else:
            decision_type = '关注'
            rec = '保留 ⚠️ net=${:.0f} (浪费${:.0f}/好词利润${:.0f})'.format(net_benefit, w_spend, good_profit)

        results.append({
            'root': root,
            'frequency': count,
            'waste_spend': round(w_spend, 2),
            'waste_sales': round(w_sales, 2),
            'waste_orders': w_orders,
            'waste_terms': w_terms[:5],
            'good_spend': round(g_spend, 2),
            'good_sales': round(g_sales, 2),
            'good_orders': g_orders,
            'root_acos': round(root_acos, 4) if root_acos is not None else None,
            'root_cpa': round(root_cpa, 2) if root_cpa is not None else None,
            'exclusivity': round(exclusivity, 1),
            'decision_type': decision_type,
            'recommendation': rec,
            'good_terms_sample': list(g_terms)[:3],
        })

    # Split results
    phrase_negate = [r for r in results if r['decision_type'] == '词组否定']
    precise_negate = [r for r in results if r['decision_type'] == '精准否定']
    watch = [r for r in results if r['decision_type'] == '关注']

    # --- Containment Optimization for converting roots ---
    # When root A is fully contained within root B, downgrade shorter root
    conv_containment_log = []
    for r in phrase_negate[:]:
        root_lower = r['root'].lower()
        containing = [c for c in phrase_negate
                      if c['root'].lower() != root_lower
                      and root_lower in c['root'].lower()]
        if not containing:
            continue

        r_waste_terms = set(r['waste_terms'])
        covered_terms = set()
        for c in containing:
            covered_terms.update(c['waste_terms'])
        uncovered_waste_terms = r_waste_terms - covered_terms

        containing_names = ', '.join(c['root'] for c in containing[:3])

        if not uncovered_waste_terms:
            downgrade_reason = '冗余 (与 {} 提取词完全相同)'.format(
                ', '.join(c['root'] for c in containing[:2]))
        else:
            downgrade_reason = '降级为精准否定 ({}词组已覆盖, 精准否定剩余: {})'.format(
                containing_names, ', '.join(sorted(uncovered_waste_terms)[:3]))

        r['decision_type'] = '关注'
        r['recommendation'] = downgrade_reason
        r['containment_downgraded'] = True
        r['contained_by'] = [c['root'] for c in containing]

        phrase_negate.remove(r)
        watch.append(r)

        conv_containment_log.append(
            f"  ↓ '{r['root']}': {downgrade_reason}"
        )

    if conv_containment_log:
        print(f"\n  --- Converting Containment Optimization ---")
        for log in conv_containment_log:
            print(log)

    for r in results:
        w_spend = r['waste_spend']
        acos_str = '{:.0f}%'.format(r['root_acos'] * 100) if r['root_acos'] else '-'
        cpa_str = '${:.2f}'.format(r['root_cpa']) if r['root_cpa'] else '-'
        print(f"  {r['root']:<28} {r['frequency']:>4} 浪费${w_spend:>8.2f} {r['waste_orders']:>4}单 "
              f"出单${r['waste_sales']:>8.2f} 排他{r['exclusivity']:>5.0f}% "
              f"ACoS{acos_str:>7} CPA{cpa_str:>8} → {r['recommendation']}")

    print(f"\n  Results: {len(phrase_negate)} phrase, {len(precise_negate)} precise, {len(watch)} watch")

    return {
        'wasteful_count': len(wasteful_conv),
        'good_count': len(good_conv),
        'total_waste_spend': round(total_waste_spend, 2),
        'total_waste_orders': total_waste_orders,
        'total_waste_sales': round(total_waste_sales, 2),
        'profit_per_order': round(profit_per_order, 2),
        'significant_roots': results,
        'phrase_negate': phrase_negate,
        'precise_negate': precise_negate,
        'watch_roots': watch,
    }


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Process Amazon SP ASIN (Product Targeting) search term report.
Applies rule screening and identifies ASINs needing WebFetch lookup.
"""
import csv
import json
import re
import sys
import io
from collections import defaultdict
from product_config import PRODUCT, DATA_KW_CSV, DATA_ASIN_CSV

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Calibrated thresholds
STOP_LOSS = PRODUCT['stop_loss']
ACOS_RED = PRODUCT['margin']
ACOS_YELLOW = PRODUCT['margin'] * 1.5  # M × 1.5

# Brand
BRAND_VARIANTS = PRODUCT['brand_variants']

# Core product words (for ASIN context, check if search term ASIN relates to these)
CORE_TERMS = ['lug', 'terminal', 'connector', 'crimp', 'copper', 'wire', 'cable',
              'battery', 'eyelet', 'ring terminal', 'heat shrink']

def rule_screening_asin(row):
    """Rule screening for ASIN report."""
    try:
        clicks = int(row.get('点击', 0))
        spend = float(row.get('花费', 0))
        orders = int(row.get('广告订单', 0))
        sales = float(row.get('广告销售额', 0))
    except (ValueError, TypeError):
        return '👀 观察', '数据解析失败'

    asin = row.get('用户搜索词', '').strip().lower()
    acos = spend / sales if sales > 0 else float('inf')

    # Rule 1: Zero orders + spend >= STOP_LOSS
    if orders == 0 and spend >= STOP_LOSS:
        return '🔴 需否定', f'零转化+花费≥止损线(${spend:.2f}≥${STOP_LOSS:.2f})'

    # Rule 2: Zero orders + high clicks
    if orders == 0 and spend < STOP_LOSS and clicks >= 20:
        return '🔴 需否定', f'零转化+高点击({clicks}次≥20)'

    # Rule 3: Has orders + ACoS > RED + spend >= STOP_LOSS
    if orders > 0 and acos > ACOS_RED and spend >= STOP_LOSS:
        return '🔴 需否定(擦边词)', f'ACoS({acos:.1%})>红线+花费≥止损线'

    # Rule 4: Borderline
    if orders == 0 and spend >= STOP_LOSS * 0.5 and spend < STOP_LOSS and clicks < 20:
        return '🟡 需否定/观察(边界)', f'零转化+花费逼近止损线'

    # Rule 5: ACoS warning
    if orders > 0 and acos >= ACOS_RED and acos < ACOS_YELLOW:
        return '🟡 需否定/观察(ACoS警戒)', f'ACoS({acos:.1%})在警戒区'

    # Rule 6: Low data
    if orders == 0 and spend < STOP_LOSS and clicks < 10:
        return '👀 观察', f'零转化+低花费+低点击'

    if orders == 0 and clicks < 5:
        return '👀 观察', '数据不足(点击<5)'

    if orders > 0 and acos < ACOS_RED:
        # Has orders - check if ASIN is complementary or competitor
        return '✅ 保留', f'有转化+ACoS({acos:.1%})合理'

    return '👀 观察', '其他'


def check_asin_campaign_type(row):
    """Check the campaign targeting type from 投放 column."""
    targeting = row.get('投放', '')
    campaign = row.get('广告活动', '')
    return targeting, campaign


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else DATA_ASIN_CSV

    rows = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"Total ASIN rows: {len(rows)}")

    results = []
    flagged = []
    converted = []

    for row in rows:
        asin = row.get('用户搜索词', '').strip()
        if not asin:
            continue

        # Skip already negated
        if row.get('用户搜索词是否否定', '').strip() in ('精准否定', '词组否定'):
            continue
        if row.get('投放是否否定', '').strip() in ('精准否定', '词组否定'):
            continue

        targeting, campaign = check_asin_campaign_type(row)

        rule_label, rule_reason = rule_screening_asin(row)

        try:
            orders = int(row.get('广告订单', 0))
            spend = float(row.get('花费', 0))
            sales = float(row.get('广告销售额', 0))
            clicks = int(row.get('点击', 0))
        except (ValueError, TypeError):
            orders = 0
            spend = 0
            sales = 0
            clicks = 0

        entry = {
            'asin': asin.upper(),
            'campaign': campaign,
            'ad_group': row.get('广告组', ''),
            'targeting': targeting,
            'clicks': clicks,
            'spend': spend,
            'orders': orders,
            'sales': sales,
            'acos': row.get('ACoS', ''),
            'rule_label': rule_label,
            'rule_reason': rule_reason,
            'needs_webfetch': False,
            'webfetch_reason': '',
        }

        results.append(entry)

        if rule_label not in ('✅ 保留', '👀 观察'):
            flagged.append(entry)

        if orders > 0:
            converted.append(entry)

    # Rule screening summary
    rule_counts = defaultdict(int)
    for r in results:
        rule_counts[r['rule_label']] += 1

    print("\n=== ASIN Rule Screening Results ===")
    for label, count in sorted(rule_counts.items()):
        print(f"  {label}: {count}条")

    print(f"\nFlagged for review: {len(flagged)}条")
    print(f"Converting ASINs (has orders): {len(converted)}条")

    # Identify ASINs needing WebFetch lookup
    # Priority: highest spend, zero orders, flagged
    webfetch_candidates = sorted(
        [f for f in flagged if f['orders'] == 0 and f['spend'] >= STOP_LOSS],
        key=lambda x: x['spend'],
        reverse=True
    )

    # Limit to top 10
    webfetch_top = webfetch_candidates[:10]
    for wf in webfetch_top:
        wf['needs_webfetch'] = True
        wf['webfetch_reason'] = f"零转化+高花费(${wf['spend']:.2f})，需确认ASIN品类"

    print(f"\n=== WebFetch Candidates (spend>=${STOP_LOSS}, zero orders) ===")
    if webfetch_top:
        for wf in webfetch_top:
            print(f"  {wf['asin']}: ${wf['spend']:.2f} spend, {wf['clicks']} clicks, {wf['targeting']}")
        print(f"\n  Total WebFetch candidates: {len(webfetch_top)} (max 10)")
    else:
        print("  None - all flagged ASINs are below stop loss threshold")

    # Print flagged ASINs
    print(f"\n=== All Flagged ASINs ({len(flagged)}条) ===")
    print(f"{'ASIN':<14} {'花费':>8} {'点击':>6} {'订单':>4} {'销售额':>10} {'规则标签':<22} {'投放'}")
    print("-" * 100)
    for f in sorted(flagged, key=lambda x: x['spend'], reverse=True):
        print(f"{f['asin']:<14} ${f['spend']:>7.2f} {f['clicks']:>5} {f['orders']:>4} ${f['sales']:>9.2f} {f['rule_label']:<22} {f['targeting'][:30]}")

    # Converting ASINs (has orders - potential for positive targeting or competitor analysis)
    print(f"\n=== Top Converting ASINs (by spend) ===")
    print(f"{'ASIN':<14} {'花费':>8} {'订单':>4} {'销售额':>10} {'ACoS':>8} {'投放'}")
    print("-" * 80)
    for c in sorted(converted, key=lambda x: x['spend'], reverse=True)[:20]:
        acos_str = c['acos']
        print(f"{c['asin']:<14} ${c['spend']:>7.2f} {c['orders']:>4} ${c['sales']:>9.2f} {acos_str:>8} {c['targeting'][:30]}")

    # Save results
    output = {
        'total_rows': len(rows),
        'analyzed': len(results),
        'rule_screening_summary': dict(rule_counts),
        'flagged_count': len(flagged),
        'converting_count': len(converted),
        'webfetch_candidates': [
            {'asin': w['asin'], 'spend': w['spend'], 'clicks': w['clicks'],
             'targeting': w['targeting'], 'reason': w['webfetch_reason']}
            for w in webfetch_top
        ],
        'flagged_asins': [
            {'asin': f['asin'], 'spend': f['spend'], 'clicks': f['clicks'],
             'orders': f['orders'], 'sales': f['sales'], 'rule_label': f['rule_label'],
             'rule_reason': f['rule_reason'], 'targeting': f['targeting']}
            for f in flagged
        ],
        'top_converting': [
            {'asin': c['asin'], 'spend': c['spend'], 'orders': c['orders'],
             'sales': c['sales'], 'acos': c['acos'], 'targeting': c['targeting']}
            for c in sorted(converted, key=lambda x: x['spend'], reverse=True)[:20]
        ],
    }

    with open('output/asin_filter_results.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"\nResults saved to output/asin_filter_results.json")
    print("Done.")


if __name__ == '__main__':
    main()

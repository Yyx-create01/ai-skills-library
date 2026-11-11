#!/usr/bin/env python3
"""
Step 4: Multi-factor ranking → tiered action plan.
Ranks products by urgency × value, channels by composite score.
"""

import json
import math
import os
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    ACTION_TIERS, get_output_dir, CHANNELS as CHANNEL_CONFIG,
)


def load_channel_analysis():
    path = os.path.join(get_output_dir(), 'channel_analysis.json')
    if not os.path.exists(path):
        print(f"ERROR: {path} not found. Run channel_analysis.py first.")
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def assign_action_tier(priority_score):
    """Assign action tier based on priority score percentile among products.
    Since we don't know the full distribution here, use absolute thresholds:
    > 0.7 → immediate, > 0.5 → this_week, > 0.3 → within_30d, else monitor.
    """
    if priority_score >= 0.7:
        return "immediate"
    elif priority_score >= 0.5:
        return "this_week"
    elif priority_score >= 0.3:
        return "within_30_days"
    else:
        return "monitor"


def apply_urgency_routing(rec):
    """
    Tier 1: Urgency Gate — filter available channels based on age tier.
    Returns list of allowed channel keys.
    """
    age_tier = rec.get('age_tier', 'normal')

    routing = {
        'emergency': ['coupon_discount', 'outlet_deal', 'lightning_deal', 'removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'critical': ['coupon_discount', 'outlet_deal', 'lightning_deal', 'removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'high': ['coupon_discount', 'outlet_deal', 'lightning_deal', 'removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'monitor': ['coupon_discount', 'outlet_deal', 'lightning_deal', 'do_nothing'],
        'normal': ['coupon_discount', 'do_nothing'],
    }
    return routing.get(age_tier, routing['high'])


def apply_margin_routing(rec, allowed_channels):
    """
    Tier 2: Margin Gate — further filter based on margin tier.
    """
    margin_tier = rec.get('margin_tier', 'moderate')

    margin_filter = {
        'negative': ['removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'thin': ['coupon_discount', 'bundle_bogo', 'removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'moderate': ['coupon_discount', 'outlet_deal', 'deal_sites', 'bundle_bogo', 'ad_push', 'removal_order_dispose', 'removal_order_return', 'fba_liquidation'],
        'healthy': ['coupon_discount', 'outlet_deal', 'bundle_bogo', 'ad_push'],
    }

    margin_allowed = margin_filter.get(margin_tier, margin_filter['moderate'])
    return [ch for ch in allowed_channels if ch in margin_allowed]


def rank_channels_for_product(rec):
    """Rank channels within a product by composite score, applying routing gates."""
    channels = rec.get('channel_analysis', {})

    # Apply routing gates
    allowed = apply_urgency_routing(rec)
    allowed = apply_margin_routing(rec, allowed)

    # Decision tree (hard rules, not score comparison):
    # 1. Outlet eligible? → Outlet (zero cost + free traffic = always best)
    # 2. Deal eligible? → Deal (paid traffic but huge exposure)
    # 3. Coupon+Ads better than doing nothing? → Coupon+Ads
    # 4. Else → 正常卖 (storage costs < removal costs for almost all products)
    # 5. Only recommend removal if storage costs REALLY exceed removal

    ranked = []
    do_nothing = channels.get('do_nothing', {})
    dn_net = do_nothing.get('net_pl', 0) if do_nothing else 0

    # Use actual computed composite_score from channel_analysis (fixes Bug 3)
    for key in allowed:
        if key not in channels:
            continue
        ch = channels[key]
        if not ch.get('eligible', False):
            continue

        # Use channel_analysis.py's computed composite_score
        actual_score = ch.get('composite_score', 0.0)

        # Only include if better than doing nothing (or is do_nothing itself)
        if key == 'do_nothing' or ch.get('net_pl', -999) > dn_net:
            ranked.append({
                'channel_key': key,
                'result': ch,
                'composite_score': actual_score,
                'adjusted_score': actual_score,
            })

    ranked.sort(key=lambda x: x['adjusted_score'], reverse=True)
    return ranked


def generate_action_plan(records):
    """Generate the full action plan across all products."""
    print("\n" + "=" * 50)
    print("Step 4: Rank Recommendations → Action Plan")
    print("=" * 50)

    # Rank products by priority score
    products_ranked = sorted(records, key=lambda r: r.get('priority_score', 0), reverse=True)

    # Normalize action tiers using percentile
    scores = [r.get('priority_score', 0) for r in products_ranked]
    n = len(scores)

    action_plan = {
        'immediate': [],
        'this_week': [],
        'within_30_days': [],
        'monitor': [],
    }

    summary_stats = {
        'total_products': n,
        'total_inventory_value_at_risk': 0,
        'total_est_ltsf': 0,
        'total_recommended_recovery': 0,
        'best_case_recovery': 0,
        'worst_case_recovery': 0,
        'by_tier': {},
    }

    for i, rec in enumerate(products_ranked):
        percentile = i / n if n > 0 else 0

        # Assign tier by percentile
        if percentile < 0.25:
            tier = "immediate"
        elif percentile < 0.50:
            tier = "this_week"
        elif percentile < 0.75:
            tier = "within_30_days"
        else:
            tier = "monitor"

        tier_info = ACTION_TIERS[tier]
        rec['action_tier'] = tier
        rec['action_label'] = tier_info[1]
        rec['action_color'] = tier_info[2]
        rec['action_timeframe'] = tier_info[3]

        # Rank channels for this product
        channel_rankings = rank_channels_for_product(rec)
        rec['ranked_channels'] = channel_rankings

        # Top recommendation
        if channel_rankings:
            top = channel_rankings[0]
            rec['top_recommendation'] = {
                'channel_key': top['channel_key'],
                'channel_name': CHANNEL_CONFIG.get(top['channel_key'], {}).get('name', top['channel_key']),
                'composite_score': top['composite_score'],
                'net_recovery': top['result'].get('net_recovery', 0),
                'roi': top['result'].get('roi', -1),
                'days_to_liquidate': top['result'].get('est_days_to_liquidate', 90),
            }
            rec['has_recommendation'] = True
        else:
            rec['top_recommendation'] = None
            rec['has_recommendation'] = False

        action_plan[tier].append(rec)

        # Update stats
        summary_stats['total_inventory_value_at_risk'] += rec.get('inventory_value_at_risk', 0)
        summary_stats['total_est_ltsf'] += rec.get('est_ltsf_amount', 0)

        if rec.get('top_recommendation'):
            summary_stats['total_recommended_recovery'] += rec['top_recommendation']['net_recovery']

    # Channel-specific recovery stats
    all_best_recovery = 0
    all_worst_recovery = 0
    for rec in products_ranked:
        chs = rec.get('channel_analysis', {})
        recoveries = [c.get('net_recovery', 0) for c in chs.values() if c.get('eligible', False)]
        if recoveries:
            all_best_recovery += max(recoveries)
            all_worst_recovery += min(recoveries)

    summary_stats['best_case_recovery'] = all_best_recovery
    summary_stats['worst_case_recovery'] = all_worst_recovery

    # Per-tier stats
    for tier, products in action_plan.items():
        tier_info = ACTION_TIERS[tier]
        summary_stats['by_tier'][tier] = {
            'label': tier_info[1],
            'color': tier_info[2],
            'count': len(products),
            'total_value': sum(p.get('inventory_value_at_risk', 0) for p in products),
            'total_ltsf': sum(p.get('est_ltsf_amount', 0) for p in products),
            'products': [p['asin'] for p in products],
        }

    # Print summary
    print(f"\n  Products analyzed: {n}")
    for tier in ['immediate', 'this_week', 'within_30_days', 'monitor']:
        info = summary_stats['by_tier'].get(tier, {'count': 0, 'label': tier})
        print(f"  {ACTION_TIERS[tier][1]:8s}: {info['count']} products (value: ${info.get('total_value', 0):,.0f})")

    # Compile final output
    output = {
        'summary': summary_stats,
        'action_plan': action_plan,
        'products': products_ranked,
        'generated_at': '',
    }

    # Save
    output_path = os.path.join(get_output_dir(), 'ranked_recommendations.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  → {output_path}")

    return output


if __name__ == '__main__':
    records = load_channel_analysis()
    if records:
        generate_action_plan(records)
    else:
        print("No channel analysis data found. Run channel_analysis.py first.")

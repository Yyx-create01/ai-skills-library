#!/usr/bin/env python3
"""
Step 3: Run all 7 liquidation channels for each product, compute ROI projections.
"""

import json
import os
import sys
import io
import math

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    CHANNELS, get_output_dir, get_removal_fee,
    AGE_TIERS, MARGIN_TIERS, ESTIMATION_DEFAULTS, CATEGORY_REFERRAL_FEES,
    SELL_THROUGH_CAPS, VELOCITY_MULTIPLIER_CAPS,
)


def load_classification():
    path = os.path.join(get_output_dir(), 'classification_results.json')
    if not os.path.exists(path):
        print(f"ERROR: {path} not found. Run classify_inventory.py first.")
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


# ============================================================
# Channel Eligibility Checks
# ============================================================

def is_eligible(rec, channel_key):
    """Check if a product is eligible for a given channel."""
    ch = CHANNELS[channel_key]
    el = ch['eligibility']

    if el.get('all_products', False):
        return True, None

    # Review requirements
    if rec.get('review_rating', 0) < el.get('min_rating', 0):
        return False, f"评分不足 (需≥{el['min_rating']}, 当前{rec.get('review_rating', 0)})"
    if rec.get('review_count', 0) < el.get('min_reviews', 0):
        return False, f"评价数不足 (需≥{el['min_reviews']}, 当前{rec.get('review_count', 0)})"

    # Margin requirements
    if 'min_margin_pct' in el:
        if rec.get('gross_margin_pct', 0) < el['min_margin_pct']:
            return False, f"毛利不足 (需≥{el['min_margin_pct']:.0%}, 当前{rec.get('gross_margin_pct', 0):.1%})"

    # Outlet invite
    if el.get('requires_outlet_invite', False):
        # Can't confirm from CSV alone; flag as uncertain
        return True, "⚠️ 需确认是否有Outlet邀请"

    # Deal site approval
    if el.get('requires_deal_approval', False):
        return True, f"⚠️ 需Deal站审核 (预估通过率{ESTIMATION_DEFAULTS['default_deal_site_approval_chance']:.0%})"

    # Bundle requires complementary
    if el.get('requires_complementary_product', False):
        return True, "⚠️ 需确认有互补品库存"

    # Restricted categories for liquidation
    if channel_key == 'fba_liquidation':
        if rec.get('is_hazmat', False):
            return False, "危险品不可用FBA清货计划"
        if rec.get('is_restricted_for_liquidation', False):
            return False, "类目受限，不可用FBA清货计划"

    return True, None


# ============================================================
# Channel 1: Coupon + Price Reduction
# ============================================================

def analyze_coupon_discount(rec, discount_pct=None):
    """
    Cost model for Coupon + Price Reduction (JP).
    Tries multiple discount levels (5%-40%) and picks the one with best net recovery.
    No automatic coupon — just price discount.
    """
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)
    is_jp = rec.get('marketplace') == 'JP'

    if price <= 0 or inventory <= 0:
        return None

    # Try multiple discount levels, pick best net_recovery that sells out in 90 days
    discount_levels = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]
    best_result = None
    best_net_recovery = -float('inf')

    for d in discount_levels:
        new_price = price * (1 - d)
        coupon_cost_per_unit = 0

        # Velocity lift
        velocity_multiplier = estimate_velocity_multiplier(rec, 'coupon_discount', d)
        # Base velocity: use 30d avg if available, else assume slow
        base_vel = daily_vel if daily_vel > 0 else 0.05  # min 0.05/day for estimation
        est_daily = base_vel * velocity_multiplier
        # Constraint: must be able to sell out within 90 days
        sellout_days = inventory / est_daily if est_daily > 0 else float('inf')
        if sellout_days > 90:
            continue  # Too slow at this discount

        gross_revenue = new_price * inventory
        referral_fees = gross_revenue * referral_pct
        fba_fees = fba_fee * inventory
        total_coupon_cost = coupon_cost_per_unit * inventory
        net_rec = gross_revenue - referral_fees - fba_fees - total_coupon_cost

        if net_rec > best_net_recovery:
            best_net_recovery = net_rec
            total_cost = landed_cost * inventory + est_ltsf
            net_pl = net_rec - total_cost
            roi = (net_rec / total_cost - 1.0) if total_cost > 0 else -1.0
            best_result = {
                'discount_pct': d, 'new_price': new_price,
                'velocity_multiplier': velocity_multiplier,
                'sellout_days': sellout_days,
                'gross_revenue': gross_revenue, 'net_recovery': net_rec,
                'total_cost': total_cost, 'net_pl': net_pl, 'roi': roi,
            }

    br = best_result
    if br is None:
        return None

    days = inventory / (daily_vel * br['velocity_multiplier']) if daily_vel > 0 else inventory / 30.0
    days = max(days, inventory / 90.0)

    return {
        'channel': 'coupon_discount',
        'eligible': True,
        'eligibility_note': f"最优折扣{br['discount_pct']:.0%}",
        'discount_pct': round(br['discount_pct'], 3),
        'new_price': round(br['new_price'], 2),
        'velocity_multiplier': round(br['velocity_multiplier'], 1),
        'est_units_sold': inventory,
        'est_days_to_liquidate': round(days, 1),
        'gross_revenue': round(br['gross_revenue'], 2),
        'channel_costs': round((price - br['new_price']) * inventory, 2),
        'net_recovery': round(br['net_recovery'], 2),
        'total_cost': round(br['total_cost'], 2),
        'net_pl': round(br['net_pl'], 2),
        'roi': round(br['roi'], 4),
        'recovery_rate': round(br['net_recovery'] / (price * inventory) if (price * inventory) > 0 else 0, 4),
        'risk_factor': 0.1,
    }


# ============================================================
# Channel 2: Amazon Outlet Deal
# ============================================================

def analyze_outlet_deal(rec):
    ch = CHANNELS['outlet_deal']
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)

    if price <= 0 or inventory <= 0:
        return None

    # Use actual Outlet price if product is eligible (from Seller Central data)
    if rec.get('outlet_eligible') and rec.get('outlet_price_jpy', 0) > 0:
        outlet_price = rec['outlet_price_jpy']  # Already in JPY
        discount_pct = (price - outlet_price) / price if price > 0 else 0.35
        eligibility, note = True, f"可报名 {rec.get('outlet_window_start','')}~{rec.get('outlet_window_end','')}"
    else:
        discount_pct = 0.35  # 35% off estimated
        outlet_price = price * (1 - discount_pct)
        eligibility, note = is_eligible(rec, 'outlet_deal')
    outlet_fee = ch['cost_structure']['outlet_fee_per_unit']

    velocity_multiplier = estimate_velocity_multiplier(rec, 'outlet_deal', discount_pct)
    est_daily_velocity = daily_vel * velocity_multiplier if daily_vel > 0 else inventory / 60.0 * velocity_multiplier
    est_daily_velocity = max(est_daily_velocity, inventory / 60.0)
    days_to_liquidate = inventory / est_daily_velocity if est_daily_velocity > 0 else float('inf')
    est_units_sold = int(inventory * SELL_THROUGH_CAPS.get('outlet_deal', 0.85))

    gross_revenue = outlet_price * est_units_sold
    referral_fees = gross_revenue * referral_pct
    fba_fees = fba_fee * est_units_sold
    outlet_costs = outlet_fee * est_units_sold
    total_channel_cost = (price - outlet_price) * est_units_sold + outlet_costs
    net_recovery = gross_revenue - referral_fees - fba_fees - outlet_costs
    total_cost = landed_cost * est_units_sold + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_rate = net_recovery / (price * est_units_sold) if (price * est_units_sold) > 0 else 0

    # eligibility already set above (with actual Outlet data if available)

    return {
        'channel': 'outlet_deal',
        'eligible': eligibility,
        'eligibility_note': note,
        'discount_pct': round(discount_pct, 3),
        'outlet_price': round(outlet_price, 2),
        'velocity_multiplier': round(velocity_multiplier, 1),
        'est_units_sold': round(est_units_sold),
        'est_days_to_liquidate': round(days_to_liquidate, 1),
        'gross_revenue': round(gross_revenue, 2),
        'channel_costs': round(total_channel_cost, 2),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.35,  # Medium risk — outlet may be slow, invite-required
    }


# ============================================================
# Channel 3: External Deal Sites
# ============================================================

def analyze_deal_sites(rec):
    ch = CHANNELS['deal_sites']
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)

    if price <= 0 or inventory <= 0:
        return None

    discount_pct = 0.55  # Deep discount for deal sites
    deal_price = price * (1 - discount_pct)
    deal_commission = ch['cost_structure']['deal_commission_pct']

    velocity_multiplier = estimate_velocity_multiplier(rec, 'deal_sites', discount_pct)
    est_daily_velocity = daily_vel * velocity_multiplier if daily_vel > 0 else inventory / 14.0 * velocity_multiplier
    est_daily_velocity = max(est_daily_velocity, inventory / 30.0)
    days_to_liquidate = inventory / est_daily_velocity if est_daily_velocity > 0 else float('inf')
    est_units_sold = int(inventory * SELL_THROUGH_CAPS.get('deal_sites', 0.80))

    gross_revenue = deal_price * est_units_sold
    referral_fees = gross_revenue * referral_pct
    fba_fees = fba_fee * est_units_sold
    commission_cost = gross_revenue * deal_commission
    total_channel_cost = (price - deal_price) * est_units_sold + commission_cost
    net_recovery = gross_revenue - referral_fees - fba_fees - commission_cost
    total_cost = landed_cost * est_units_sold + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_rate = net_recovery / (price * est_units_sold) if (price * est_units_sold) > 0 else 0

    eligibility, note = is_eligible(rec, 'deal_sites')

    return {
        'channel': 'deal_sites',
        'eligible': eligibility,
        'eligibility_note': note,
        'discount_pct': round(discount_pct, 3),
        'deal_price': round(deal_price, 2),
        'velocity_multiplier': round(velocity_multiplier, 1),
        'est_units_sold': round(est_units_sold),
        'est_days_to_liquidate': round(days_to_liquidate, 1),
        'gross_revenue': round(gross_revenue, 2),
        'channel_costs': round(total_channel_cost, 2),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.45,  # Higher risk: deal site may reject, review risk, brand perception
    }


# ============================================================
# Channel 4: Bundle / BOGO
# ============================================================

# ============================================================
# Channel JP: Lightning Deal / 秒杀
# ============================================================

def analyze_lightning_deal(rec, deal_discount_pct=None):
    """Amazon JP Lightning Deal: 一天JP150 + 1%销售额(封顶JP20000)"""
    ch = CHANNELS['lightning_deal']
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)

    if price <= 0 or inventory <= 0:
        return None

    # Deal discount: 15-25% off
    if deal_discount_pct is None:
        deal_discount_pct = 0.20
    deal_price = price * (1 - deal_discount_pct)

    # Deal cost: ¥150/day + 1% sales (max ¥20,000) — all in JPY
    daily_fee = ch['cost_structure']['daily_fee_jpy']  # ¥150/day
    est_sales = deal_price * inventory
    variable_fee = min(est_sales * ch['cost_structure']['variable_fee_pct'],
                       ch['cost_structure']['variable_fee_cap_jpy'])  # max ¥20,000
    total_deal_cost = daily_fee + variable_fee

    # Velocity: Deal brings traffic spike (capped)
    velocity_multiplier = estimate_velocity_multiplier(rec, 'lightning_deal', deal_discount_pct)
    est_daily_velocity = daily_vel * velocity_multiplier if daily_vel > 0 else inventory / 3.0
    est_daily_velocity = max(est_daily_velocity, inventory / 7.0)
    days_to_liquidate = inventory / est_daily_velocity if est_daily_velocity > 0 else float('inf')
    est_units_sold = int(inventory * SELL_THROUGH_CAPS.get('lightning_deal', 0.90))

    # Revenue
    gross_revenue = deal_price * est_units_sold
    referral_fees = gross_revenue * referral_pct
    fba_fees = fba_fee * est_units_sold
    channel_cost = (price - deal_price) * est_units_sold + total_deal_cost
    net_recovery = gross_revenue - referral_fees - fba_fees - total_deal_cost
    total_cost = landed_cost * est_units_sold + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_rate = net_recovery / (price * est_units_sold) if (price * est_units_sold) > 0 else 0

    eligibility = rec.get('review_rating', 0) >= 3.5
    if not eligibility:
        note = "评分不足(需≥3.5)"
    else:
        note = "需Amazon Deal邀请"

    return {
        'channel': 'lightning_deal',
        'eligible': eligibility,
        'eligibility_note': note,
        'discount_pct': round(deal_discount_pct, 3),
        'deal_price': round(deal_price, 2),
        'daily_fee': round(daily_fee, 2),
        'variable_fee': round(variable_fee, 2),
        'velocity_multiplier': round(velocity_multiplier, 1),
        'est_units_sold': round(est_units_sold),
        'est_days_to_liquidate': round(days_to_liquidate, 1),
        'gross_revenue': round(gross_revenue, 2),
        'channel_costs': round(channel_cost, 2),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.30,
    }


def analyze_bundle_bogo(rec):
    ch = CHANNELS['bundle_bogo']
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)

    if price <= 0 or inventory <= 0:
        return None

    bundle_discount = ch['cost_structure']['typical_bundle_discount']
    effective_price = price * (1 - bundle_discount)

    velocity_multiplier = estimate_velocity_multiplier(rec, 'bundle_bogo', bundle_discount)
    est_daily_velocity = daily_vel * velocity_multiplier if daily_vel > 0 else inventory / 45.0 * velocity_multiplier
    est_daily_velocity = max(est_daily_velocity, inventory / 90.0)
    days_to_liquidate = inventory / est_daily_velocity if est_daily_velocity > 0 else float('inf')
    est_units_sold = int(inventory * SELL_THROUGH_CAPS.get('bundle_bogo', 0.80))

    gross_revenue = effective_price * est_units_sold
    referral_fees = gross_revenue * referral_pct
    fba_fees = fba_fee * est_units_sold
    total_channel_cost = (price - effective_price) * est_units_sold
    net_recovery = gross_revenue - referral_fees - fba_fees
    total_cost = landed_cost * est_units_sold + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_rate = net_recovery / (price * est_units_sold) if (price * est_units_sold) > 0 else 0

    eligibility, note = is_eligible(rec, 'bundle_bogo')

    return {
        'channel': 'bundle_bogo',
        'eligible': eligibility,
        'eligibility_note': note,
        'discount_pct': round(bundle_discount, 3),
        'effective_price': round(effective_price, 2),
        'velocity_multiplier': round(velocity_multiplier, 1),
        'est_units_sold': round(est_units_sold),
        'est_days_to_liquidate': round(days_to_liquidate, 1),
        'gross_revenue': round(gross_revenue, 2),
        'channel_costs': round(total_channel_cost, 2),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.15,  # Low risk — maintains brand perception, moderate velocity
    }


# ============================================================
# Channel 5: Aggressive Advertising Push
# ============================================================

def analyze_ad_push(rec, ad_budget=None):
    ch = CHANNELS['ad_push']
    price = rec.get('current_price', 0)
    inventory = rec.get('fba_total', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)
    margin_pct = rec.get('gross_margin_pct', 0)

    if price <= 0 or inventory <= 0:
        return None

    # Estimate ad budget needed
    if ad_budget is None:
        # Target: spend enough to sell inventory within 60 days
        target_daily_units = inventory / 60.0
        incremental_units = max(0, target_daily_units - daily_vel)
        est_cpc = ESTIMATION_DEFAULTS['default_cpc']
        est_cvr = ESTIMATION_DEFAULTS['default_conversion_rate']
        clicks_needed = incremental_units / est_cvr if est_cvr > 0 else 0
        ad_budget = clicks_needed * est_cpc

    velocity_multiplier = estimate_velocity_multiplier(rec, 'ad_push', 0)
    est_daily_velocity = daily_vel * velocity_multiplier if daily_vel > 0 else inventory / 60.0
    est_daily_velocity = max(est_daily_velocity, 0.5)
    days_to_liquidate = inventory / est_daily_velocity if est_daily_velocity > 0 else float('inf')
    est_units_sold = int(inventory * SELL_THROUGH_CAPS.get('ad_push', 0.75))

    gross_revenue = price * est_units_sold
    referral_fees = gross_revenue * referral_pct
    fba_fees = fba_fee * est_units_sold
    total_channel_cost = ad_budget
    net_recovery = gross_revenue - referral_fees - fba_fees - ad_budget
    total_cost = landed_cost * est_units_sold + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_rate = net_recovery / (price * est_units_sold) if (price * est_units_sold) > 0 else 0

    eligibility, note = is_eligible(rec, 'ad_push')

    return {
        'channel': 'ad_push',
        'eligible': eligibility,
        'eligibility_note': note,
        'ad_budget': round(ad_budget, 2),
        'est_cpc': ESTIMATION_DEFAULTS['default_cpc'],
        'est_cvr': ESTIMATION_DEFAULTS['default_conversion_rate'],
        'velocity_multiplier': round(velocity_multiplier, 1),
        'est_units_sold': round(est_units_sold),
        'est_days_to_liquidate': round(days_to_liquidate, 1),
        'gross_revenue': round(gross_revenue, 2),
        'channel_costs': round(total_channel_cost, 2),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.40,  # Medium-high: ad spend may not convert, ACoS overshoot
    }


# ============================================================
# Channel 6: Removal Order
# ============================================================

def analyze_removal_order(rec, disposal=True):
    """Removal Order: dispose or return. Uses JP-specific fee formula for Japan marketplace."""
    inventory = rec.get('fba_total', 0)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    size_tier = rec.get('size_tier', 'standard')
    price = rec.get('current_price', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)

    if inventory <= 0:
        return None

    # Use JP-specific formula if marketplace is Japan (keeps JPY native)
    is_jp = rec.get('marketplace') == 'JP'
    if is_jp:
        try:
            from product_config import calc_jp_removal_fee, estimate_weight_from_product
            weight = estimate_weight_from_product(rec)
            removal_fee = calc_jp_removal_fee(weight, size_tier, 1)  # Already in JPY
        except ImportError:
            removal_fee = get_removal_fee(size_tier, include_return_shipping=False)
    else:
        removal_fee = get_removal_fee(size_tier, include_return_shipping=False)

    if disposal:
        # Dispose: pay removal fee, no recovery
        # Total sunk loss = (landed_cost + removal_fee) * inventory + LTSF
        total_removal_cost = removal_fee * inventory
        net_recovery = 0  # nothing recovered
        total_cost = landed_cost * inventory + total_removal_cost + est_ltsf
        net_pl = -total_cost
        roi = -1.0
        recovery_rate = 0.0
        return_label = "销毁"
    else:
        # Return to seller
        if not is_jp:
            removal_fee = get_removal_fee(size_tier, include_return_shipping=True)
        total_removal_cost = removal_fee * inventory
        off_amazon_recovery = landed_cost * inventory * CHANNELS['removal_order']['cost_structure']['off_amazon_recovery_pct']
        net_recovery = off_amazon_recovery
        total_cost = landed_cost * inventory + total_removal_cost + est_ltsf
        net_pl = net_recovery - total_cost
        roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
        recovery_rate = net_recovery / (price * inventory) if (price * inventory) > 0 else 0
        return_label = "退回"

    return {
        'channel': 'removal_order',
        'eligible': True,
        'eligibility_note': None,
        'disposal': disposal,
        'return_label': return_label,
        'removal_fee_per_unit': round(removal_fee, 2),
        'total_removal_cost': round(total_removal_cost, 2),
        'est_units_removed': inventory,
        'est_days_to_liquidate': 14,
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_rate, 4),
        'risk_factor': 0.0 if disposal else 0.25,
    }


# ============================================================
# Channel 7: FBA Liquidation Program
# ============================================================

def analyze_fba_liquidation(rec):
    """FBA Liquidation (JP): 5-10% of avg selling price, minus 11% commission and ¥50/160 processing fee."""
    inventory = rec.get('fba_total', 0)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    price = rec.get('current_price', 0)
    size_tier = rec.get('size_tier', 'standard')
    est_ltsf = rec.get('est_ltsf_amount', 0)
    is_jp = rec.get('marketplace') == 'JP'

    if inventory <= 0:
        return None

    if is_jp:
        # JP: 5-10% of avg selling price (use 7.5% midpoint)
        recovery_rate = 0.075
        gross_recovery = price * recovery_rate * inventory

        # Processing fee: ¥50 standard, ¥160 oversize (kept in JPY)
        is_oversize = size_tier in ('oversize', 'large_oversize')
        processing_fee_per_unit = 160 if is_oversize else 50
        processing_fee = processing_fee_per_unit * inventory  # Already JPY

        # Commission: 11% of gross recovery
        commission = gross_recovery * 0.11

        net_recovery = gross_recovery - commission - processing_fee
    else:
        # US/generic: 10% of MSRP
        recovery_rate = 0.10
        msrp = rec.get('msrp', price)
        if msrp <= 0: msrp = price
        net_recovery = msrp * recovery_rate * inventory
        processing_fee = 0

    total_cost = landed_cost * inventory + est_ltsf
    net_pl = net_recovery - total_cost
    roi = (net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0
    recovery_pct = net_recovery / (price * inventory) if (price * inventory) > 0 else 0

    eligibility, note = is_eligible(rec, 'fba_liquidation')

    return {
        'channel': 'fba_liquidation',
        'eligible': eligibility,
        'eligibility_note': note,
        'recovery_rate': round(recovery_rate, 4),
        'gross_recovery': round(gross_recovery if is_jp else net_recovery, 2),
        'processing_fee': round(processing_fee if is_jp else 0, 2),
        'commission': round(commission if is_jp else 0, 2),
        'est_units_removed': inventory,
        'est_days_to_liquidate': 30,
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round(roi, 4),
        'recovery_rate': round(recovery_pct, 4),
        'risk_factor': 0.05,
    }


# ============================================================
# Do-Nothing Baseline
# ============================================================

def analyze_do_nothing(rec):
    """Project cost of doing nothing for 90 days."""
    inventory = rec.get('fba_total', 0)
    price = rec.get('current_price', 0)
    landed_cost = rec.get('landed_cost_per_unit', 0)
    daily_vel = rec.get('daily_velocity', 0)
    storage_fee_per_unit_month = rec.get('storage_fee_per_unit_month', 0)
    est_ltsf = rec.get('est_ltsf_amount', 0)
    fba_fee = rec.get('fba_fee_per_unit', 0)
    referral_pct = rec.get('referral_fee_pct', 0.15)

    if inventory <= 0:
        return None

    # Natural velocity over 90 days
    natural_sales = daily_vel * 90
    remaining = max(0, inventory - natural_sales)

    # Revenue from natural sales
    natural_revenue = price * natural_sales
    natural_fba_fees = fba_fee * natural_sales
    natural_referral = natural_revenue * referral_pct
    natural_net = natural_revenue - natural_fba_fees - natural_referral

    # Storage costs
    storage_cost_90d = storage_fee_per_unit_month * 3 * (inventory + remaining) / 2

    # Remaining inventory cost (potential total loss)
    remaining_cost = landed_cost * remaining

    # LTSF
    total_ltsf = est_ltsf

    # Total cost
    total_cost = landed_cost * inventory + storage_cost_90d + total_ltsf
    net_recovery = natural_net
    net_pl = net_recovery - total_cost

    return {
        'channel': 'do_nothing',
        'eligible': True,
        'eligibility_note': None,
        'natural_sales_90d': round(natural_sales, 1),
        'remaining_units': round(remaining),
        'natural_revenue': round(natural_revenue, 2),
        'storage_cost_90d': round(storage_cost_90d, 2),
        'ltsf_exposure': round(total_ltsf, 2),
        'remaining_inventory_cost': round(remaining_cost, 2),
        'est_days_to_liquidate': float('inf') if daily_vel <= 0 else round(inventory / daily_vel, 1),
        'net_recovery': round(net_recovery, 2),
        'total_cost': round(total_cost, 2),
        'net_pl': round(net_pl, 2),
        'roi': round((net_recovery / total_cost - 1.0) if total_cost > 0 else -1.0, 4),
        'recovery_rate': round(net_recovery / (price * inventory) if (price * inventory) > 0 else 0, 4),
        'risk_factor': 1.0,  # Maximum risk — you're betting on natural velocity
        'is_baseline': True,
    }


# ============================================================
# Velocity Multiplier Estimation
# ============================================================

def estimate_velocity_multiplier(rec, channel_key, discount_pct):
    """Estimate velocity multiplier based on discount depth and channel."""
    ch = CHANNELS[channel_key]
    mult_range = ch['cost_structure']['velocity_multiplier_range']

    # Base multiplier scales with discount depth
    # Deeper discount → higher multiplier
    if channel_key == 'deal_sites' or channel_key == 'lightning_deal':
        # Deal/Lightning Deal have massive reach
        base = mult_range[1] * min(discount_pct / 0.25, 1.0)
    elif channel_key == 'coupon_discount':
        base = mult_range[0] + (mult_range[1] - mult_range[0]) * (discount_pct / 0.40)
    elif channel_key == 'outlet_deal':
        base = mult_range[0] + (mult_range[1] - mult_range[0]) * (discount_pct / 0.50)
    else:
        base = mult_range[0] + (mult_range[1] - mult_range[0]) * (discount_pct / 0.40)

    # Adjust for review rating (better rating → more velocity)
    rating = rec.get('review_rating', 3.5)
    rating_factor = 0.7 + 0.3 * (max(0, min(rating, 5.0)) / 5.0)

    # Adjust for review count (more reviews → more credibility → more velocity)
    review_count = rec.get('review_count', 0)
    review_factor = 0.8 + 0.2 * min(review_count / 100.0, 1.0)

    multiplier = max(1.0, base * rating_factor * review_factor)

    # Cap to realistic maximum (fixes Bug 5)
    cap = VELOCITY_MULTIPLIER_CAPS.get(channel_key, 5.0)
    return min(multiplier, cap)


# ============================================================
# Risk-Adjusted ROI
# ============================================================

def risk_adjusted_roi(roi, risk_factor):
    """Apply risk adjustment to ROI."""
    return roi * (1 - risk_factor)


# ============================================================
# Composite Score
# ============================================================

def compute_composite_score(channel_result, rec):
    """Compute composite 0-1 score for ranking channels within a product."""
    from product_config import DECISION_WEIGHTS as DW

    if channel_result is None:
        return 0.0

    inventory_value = rec.get('inventory_value_at_risk', 1)
    net_recovery = channel_result.get('net_recovery', 0)
    days = channel_result.get('est_days_to_liquidate', 90)
    roi = channel_result.get('roi', -1.0)
    risk = channel_result.get('risk_factor', 0.5)
    eligible = channel_result.get('eligible', True)

    if not eligible:
        return 0.0

    # Normalize each component to 0-1
    recovery_score = max(0, min(1, net_recovery / max(inventory_value, 0.01)))
    speed_score = max(0, 1 - min(days / 90.0, 1.0))  # faster = higher
    roi_score = max(0, min(1, (roi + 1.0) / 2.0))    # -100% ROI = 0, +100% ROI = 1
    certainty_score = max(0, 1 - risk)

    score = (
        DW['recovery_weight'] * recovery_score +
        DW['speed_weight'] * speed_score +
        DW['roi_weight'] * roi_score +
        DW['certainty_weight'] * certainty_score
    )

    return round(score, 4)


# ============================================================
# Main Analysis
# ============================================================

def analyze_all(records):
    """Run channel analysis for all products."""
    print("\n" + "=" * 50)
    print("Step 3: Channel Analysis (7 channels x N products)")
    print("=" * 50)

    all_results = []

    for rec in records:
        asin = rec.get('asin', '')
        name = rec.get('product_name', asin)

        print(f"\n  Analyzing {asin} — {name[:60]}...")
        print(f"    Age: {rec.get('age_days', 0)}d | Velocity: {rec.get('daily_velocity', 0):.1f}/day | Margin: {rec.get('gross_margin_pct', 0):.1%} | Inventory: {rec.get('fba_total', 0)}")

        # Run all channels
        channels = {}
        channel_funcs = {
            'do_nothing': analyze_do_nothing,
            'coupon_discount': analyze_coupon_discount,
            'outlet_deal': analyze_outlet_deal,
            'lightning_deal': analyze_lightning_deal,
            'removal_order_dispose': lambda r: analyze_removal_order(r, disposal=True),
            'removal_order_return': lambda r: analyze_removal_order(r, disposal=False),
            'fba_liquidation': analyze_fba_liquidation,
        }

        for key, func in channel_funcs.items():
            try:
                result = func(rec)
                if result:
                    result['composite_score'] = compute_composite_score(result, rec)
                    channels[key] = result
            except Exception as e:
                print(f"    ⚠ {key}: ERROR — {e}")

        # Find best channel
        best = None
        best_score = -999
        for key, ch in channels.items():
            if ch.get('eligible', False) and ch['composite_score'] > best_score:
                best_score = ch['composite_score']
                best = key

        rec['channel_analysis'] = channels
        rec['best_channel'] = best
        rec['best_channel_score'] = round(best_score, 4)

        if best:
            best_ch = channels[best]
            print(f"    → Best: {best} (score={best_score:.3f}, ROI={best_ch.get('roi', 0):.1%}, recovery=${best_ch.get('net_recovery', 0):,.0f})")

        all_results.append(rec)

    # Save
    output_path = os.path.join(get_output_dir(), 'channel_analysis.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2, default=str)
    print(f"\n  → {output_path}")

    return all_results


if __name__ == '__main__':
    records = load_classification()
    if records:
        analyze_all(records)
    else:
        print("No classification data found. Run classify_inventory.py first.")

#!/usr/bin/env python3
"""
Product & Liquidation Configuration — shared by all modules.
Update this file when switching products or adjusting liquidation thresholds.
All channel analysis scripts read from this central config.
"""

import glob
import os
import re
from datetime import datetime

# ============================================================
# Auto-detect data files from data/ directory
# ============================================================
_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

_inv_health_files = sorted(glob.glob(os.path.join(_data_dir, '*Inventory-Health*.*sv')))
_aged_files = sorted(glob.glob(os.path.join(_data_dir, '*Aged-Inventory*.*sv')))
_biz_report_files = sorted(glob.glob(os.path.join(_data_dir, '*Business-Report*.*sv')))

DATA_INV_HEALTH = _inv_health_files[-1] if _inv_health_files else None
DATA_AGED_INV = _aged_files[-1] if _aged_files else None
DATA_BIZ_REPORT = _biz_report_files[-1] if _biz_report_files else None

# Fallback: if no named patterns match, grab any CSV/TSV file
_any_csv = sorted(glob.glob(os.path.join(_data_dir, '*.csv')) + glob.glob(os.path.join(_data_dir, '*.tsv')))
_fallback_file = _any_csv[-1] if _any_csv else None
if _fallback_file and not any([DATA_INV_HEALTH, DATA_AGED_INV, DATA_BIZ_REPORT]):
    # Auto-assign based on content sniffing later; use as inv_health by default
    DATA_INV_HEALTH = _fallback_file

# Convenience flag: any CSV data available?
HAS_CSV_DATA = bool(DATA_INV_HEALTH or DATA_AGED_INV or DATA_BIZ_REPORT or _fallback_file)

# Auto-detect marketplace from data (JP vs US)
def detect_marketplace():
    """Detect marketplace from CSV content. Returns 'JP' or 'US'."""
    for f in [DATA_INV_HEALTH, DATA_AGED_INV, DATA_BIZ_REPORT, _fallback_file]:
        if not f:
            continue
        try:
            with open(f, 'r', encoding='utf-8-sig') as fh:
                first_line = fh.readline()
                if 'JPY' in first_line or '快照日期' in first_line:
                    return 'JP'
        except Exception:
            pass
    return 'US'

MARKETPLACE = detect_marketplace()

# Parse date range from any available file
_date_range_str = ''
_data_period_days = 90
for _f in [DATA_INV_HEALTH, DATA_AGED_INV, DATA_BIZ_REPORT]:
    if _f:
        _basename = os.path.basename(_f)
        _m = re.search(r'(\d{4})-(\d{4})', _basename)
        if _m:
            _now = datetime.now()
            _y = str(_now.year)
            _start = f'{_y}-{_m.group(1)[:2]}-{_m.group(1)[2:]}'
            _end = f'{_y}-{_m.group(2)[:2]}-{_m.group(2)[2:]}'
            try:
                _d1 = datetime.strptime(_start, '%Y-%m-%d')
                _d2 = datetime.strptime(_end, '%Y-%m-%d')
                _data_period_days = (_d2 - _d1).days
            except ValueError:
                pass
            _date_range_str = f'{_start} 至 {_end} ({_data_period_days}天)'
        break

DATA_DATE_RANGE = _date_range_str
DATA_PERIOD_DAYS = _data_period_days

# ============================================================
# Brand & Product Configuration
# ============================================================
PRODUCT = {
    # --- Basic ---
    "brand": "haisstronica",
    "brand_variants": ["haisstronica", "hais tronica", "haistronica"],
    "name": "haisstronica JP — 端子/工具/热缩管",
    "name_cn": "haisstronica 日本站端子/工具/热缩管系列",

    # --- Default Cost Structure (per-unit, used when CSV lacks detail) ---
    # All values in JPY — this is a Japan-only tool
    "default_landed_cost_per_unit": 218,       # ~¥218/unit average for small connectors
    "default_fba_fee_per_unit": 350,           # JP FBA fee (small standard ~¥350)
    "default_referral_fee_pct": 0.15,          # Amazon referral fee
    "default_storage_fee_per_unit_month": 7,   # JP storage fee est. ~¥7/unit/month
    "default_price": 800,                      # Average ~¥800

    # --- Category ---
    "category": "gl_home_improvement",
    "size_tier": "standard",  # "standard" | "oversize" | "large_oversize"
    "is_hazmat": False,
    "is_restricted_for_liquidation": False,
}

# ============================================================
# Liquidation Channel Configuration
# ============================================================

CHANNELS = {
    # Channel 1: Coupon + Price Reduction
    "coupon_discount": {
        "enabled": True,
        "name": "Coupon + 降价",
        "name_en": "Coupon + Price Reduction",
        "description": "在Amazon前台设置Coupon + 降低售价，吸引价格敏感买家",
        "cost_structure": {
            "coupon_redemption_fee": 0.60,       # $0.60 per redemption (Amazon coupon fee)
            "typical_discount_range": (0.10, 0.40),  # 10%-40% off
            "velocity_multiplier_range": (1.2, 5.0),  # 1.2x-5.0x velocity lift
        },
        "eligibility": {
            "all_products": True,
            "min_rating": 0,
            "min_reviews": 0,
        },
    },

    # Channel 2: Amazon Outlet Deal
    "outlet_deal": {
        "enabled": True,
        "name": "Outlet Deal",
        "name_en": "Amazon Outlet Deal",
        "description": "通过Amazon Outlet渠道以折扣价出售超额库存",
        "cost_structure": {
            "outlet_fee_per_unit": 0.50,         # Estimated outlet processing fee/unit
            "typical_discount_range": (0.25, 0.60),  # 25%-60% off
            "velocity_multiplier_range": (2.0, 8.0),  # 2x-8x velocity lift
        },
        "eligibility": {
            "all_products": False,
            "requires_outlet_invite": True,       # Amazon must invite the product
            "min_rating": 3.0,
            "min_reviews": 5,
        },
    },

    # Channel 3: External Deal Sites (Slickdeals, Kinja, etc.)
    "deal_sites": {
        "enabled": True,
        "name": "Deal站 (Slickdeals等)",
        "name_en": "External Deal Sites",
        "description": "在Slickdeals、Kinja等美国主流Deal站发布折扣信息，获取大量流量",
        "cost_structure": {
            "deal_commission_pct": 0.10,          # 10% commission to deal platform/affiliate
            "typical_discount_range": (0.40, 0.70),  # 40%-70% off (deep discount expected)
            "velocity_multiplier_range": (5.0, 10.0),  # Realistic deal site spike (was 30x)
        },
        "eligibility": {
            "all_products": False,
            "min_rating": 4.0,
            "min_reviews": 50,
            "requires_deal_approval": True,       # Deal sites may reject unattractive deals
        },
    },

    # Channel JP: Lightning Deal / 秒杀 (Amazon JP)
    "lightning_deal": {
        "enabled": True,
        "name": "Deal秒杀",
        "name_en": "Lightning Deal (JP)",
        "description": "Amazon JP Lightning Deal / 最划算，一天参与费JP150 + 1%销售额(封顶JP20000)",
        "cost_structure": {
            "daily_fee_jpy": 150,                # Participation fee per day
            "variable_fee_pct": 0.01,             # 1% of sales
            "variable_fee_cap_jpy": 20000,        # JPY 20,000 cap
            "typical_discount_range": (0.15, 0.25),  # 15-25% off
            "velocity_multiplier_range": (3.0, 10.0),   # Realistic Deal spike
        },
        "eligibility": {
            "all_products": False,
            "requires_deal_invite": True,          # Amazon must invite
            "min_rating": 3.5,
            "min_reviews": 5,
        },
    },

    # Channel 4: Bundle / BOGO (Buy One Get One)
    "bundle_bogo": {
        "enabled": True,
        "name": "捆绑/BOGO",
        "name_en": "Bundle / BOGO",
        "description": "将滞销品与畅销品捆绑销售，或设置买一送一，提升客单价的同时清库存",
        "cost_structure": {
            "typical_bundle_discount": 0.25,       # 25% off total bundle price
            "velocity_multiplier_range": (1.5, 4.0),  # 1.5x-4x velocity lift
        },
        "eligibility": {
            "all_products": False,
            "requires_complementary_product": True,
            "min_rating": 3.5,
            "min_reviews": 10,
        },
    },

    # Channel 5: Aggressive Advertising Push
    "ad_push": {
        "enabled": True,
        "name": "广告强推",
        "name_en": "Aggressive Advertising",
        "description": "提高广告竞价和预算，以牺牲短期ACoS为代价加速动销",
        "cost_structure": {
            "default_target_acos": 0.40,           # Target ACoS during push (may be above breakeven)
            "additional_budget_estimate_per_unit": 5.00,  # Ad spend needed per incremental unit
            "velocity_multiplier_range": (1.5, 5.0),  # 1.5x-5x velocity lift
        },
        "eligibility": {
            "all_products": False,
            "min_margin_pct": -0.10,               # Can't stomach ad spend if margin below -10%
            "min_rating": 3.5,
            "min_reviews": 15,
        },
    },

    # Channel 6: Removal Order (Dispose / Return)
    "removal_order": {
        "enabled": True,
        "name": "Removal Order (移除/销毁)",
        "name_en": "Removal Order",
        "description": "创建FBA移除订单，销毁库存或退回海外仓",
        "cost_structure": {
            # Removal fees by size tier (Amazon 2025 rates)
            "removal_fee_standard": 1.50,          # Per unit, standard size (disposal or return)
            "removal_fee_oversize": 3.00,          # Per unit, oversize
            "removal_fee_large_oversize": 5.00,    # Per unit, large oversize
            "return_shipping_estimate": 0.50,       # Additional per-unit shipping if returning (est)
            "off_amazon_recovery_pct": 0.15,        # If returned, estimated recovery via other channels
        },
        "eligibility": {
            "all_products": True,
        },
    },

    # Channel 7: FBA Liquidation Program
    "fba_liquidation": {
        "enabled": True,
        "name": "FBA 清货计划",
        "name_en": "FBA Liquidation Program",
        "description": "通过Amazon官方清货计划，由Amazon认可的清算商批量回收库存",
        "cost_structure": {
            "recovery_rate_of_msrp": 0.10,          # ~10% of MSRP recovered (range 5-20%)
            "processing_fee_included": True,        # Fee already deducted from recovery amount
            "typical_time_to_liquidate_days": 30,   # How long the program typically takes
        },
        "eligibility": {
            "all_products": False,
            "excluded_categories": ["hazmat", "consumables", "personal_care", "certain_electronics"],
            "min_inventory_value": 0,
        },
    },
}

# ============================================================
# Decision Engine Configuration
# ============================================================

# Scoring weights for channel ranking
DECISION_WEIGHTS = {
    "recovery_weight": 0.35,      # Weight for net recovery amount
    "speed_weight": 0.30,         # Weight for speed of liquidation
    "roi_weight": 0.20,           # Weight for risk-adjusted ROI
    "certainty_weight": 0.15,     # Weight for estimate confidence
}

# Age-tier thresholds (days since first FBA receipt)
AGE_TIERS = {
    "normal": (0, 90, "正常", "#22c55e"),
    "monitor": (90, 180, "关注", "#3b82f6"),
    "high": (180, 270, "高风险", "#f59e0b"),
    "critical": (270, 365, "紧急", "#f97316"),
    "emergency": (365, 9999, "危急", "#ef4444"),
}

# Margin tier thresholds
MARGIN_TIERS = {
    "negative": (-999, 0, "负毛利", "#ef4444"),
    "thin": (0, 0.10, "薄利", "#f59e0b"),
    "moderate": (0.10, 0.25, "中等", "#3b82f6"),
    "healthy": (0.25, 999, "健康", "#22c55e"),
}

# Velocity scoring (units/day benchmarks — category dependent)
VELOCITY_BENCHMARKS = {
    "high_velocity": 5.0,         # >5 units/day = fast moving
    "moderate_velocity": 1.0,     # 1-5 units/day = moderate
    "slow_velocity": 0.14,        # 1-2 units/week = slow
    "dead_velocity": 0.0,         # 0 units/day = dead
}

# LTSF risk: flag if Long-Term Storage Fee within this many days
LTSF_RISK_DAYS = 30

# Action tiers based on priority score percentiles
ACTION_TIERS = {
    "immediate": (0.75, "立即执行", "#ef4444", "7天内"),
    "this_week": (0.50, "本周", "#f97316", "14天内"),
    "within_30_days": (0.25, "30天内", "#3b82f6", "30天内"),
    "monitor": (0.0, "监控", "#22c55e", "下次复查"),
}

# ============================================================
# FBA Size Tier Fee Schedule (for estimation when not in CSV)
# Based on Amazon US 2025 standard rates
# ============================================================
FBA_FEE_SCHEDULE = {
    "small_standard": {
        "fulfillment": 3.22,
        "monthly_storage_per_cuft": 0.87,
        "removal": 1.50,
    },
    "large_standard": {
        "fulfillment": 5.40,
        "monthly_storage_per_cuft": 0.87,
        "removal": 1.50,
    },
    "oversize": {
        "fulfillment": 9.73,
        "monthly_storage_per_cuft": 0.87,
        "removal": 3.00,
    },
    "large_oversize": {
        "fulfillment": 26.33,
        "monthly_storage_per_cuft": 0.87,
        "removal": 5.00,
    },
}

# ============================================================
# Default Category Referral Fee Percentages
# ============================================================
CATEGORY_REFERRAL_FEES = {
    "electronics": 0.15,
    "home": 0.15,
    "kitchen": 0.15,
    "tools": 0.15,
    "automotive": 0.12,
    "sports": 0.15,
    "toys": 0.15,
    "clothing": 0.17,
    "beauty": 0.15,
    "health": 0.15,
    "office": 0.15,
    "pet_supplies": 0.15,
    "grocery": 0.08,
    "default": 0.15,
}

# ============================================================
# Estimation Defaults (used when data is missing)
# ============================================================
ESTIMATION_DEFAULTS = {
    "default_conversion_rate": 0.05,     # 5% CVR for estimation
    "default_cpc": 0.80,                 # $0.80 CPC for estimation
    "default_coupon_redemption_rate": 0.10,  # 10% of viewers clip coupon
    "default_deal_site_approval_chance": 0.60,  # 60% chance deal gets approved
    "default_outlet_approval_chance": 0.40,     # 40% chance outlet invite exists
}

# ============================================================
# Japan Marketplace — Size Tier Classification
# Based on Amazon JP packaging rules (user-provided)
# ============================================================

def classify_jp_size_tier(weight_grams, length_cm, width_cm, height_cm):
    """
    Classify product into Amazon JP size tier based on packaged dimensions.

    小号 (Small):
      weight <= 250g, longest <= 25cm, middle <= 18cm, shortest <= 2cm, sum <= 45cm

    標準サイズ (Standard):
      weight <= 9kg, longest <= 45cm, middle <= 35cm, shortest <= 20cm, sum <= 100cm

    大件 (Oversize):
      weight <= 40kg, sum <= 200cm

    超大件 (Large Oversize):
      weight <= 50kg, longest <= 250cm, sum <= 400cm
    """
    dims = sorted([length_cm, width_cm, height_cm], reverse=True)
    longest = dims[0]
    middle = dims[1]
    shortest = dims[2]
    total = sum(dims)
    w = weight_grams

    if w <= 250 and longest <= 25 and middle <= 18 and shortest <= 2 and total <= 45:
        return 'small', '小号'
    if w <= 9000 and longest <= 45 and middle <= 35 and shortest <= 20 and total <= 100:
        return 'standard', '標準サイズ'
    if w <= 40000 and total <= 200:
        return 'oversize', '大件'
    if w <= 50000 and longest <= 250 and total <= 400:
        return 'large_oversize', '超大件'
    return 'beyond', '超出FBA限制'


def estimate_jp_size_tier(rec):
    """Estimate JP size tier from product name when dimensions unavailable."""
    name = (rec.get('product_name', '') + ' ' + rec.get('product_name_cn', '')).lower()
    weight = estimate_weight_from_product(rec)

    small_indicators = ['50個', '50pcs', '50 pcs', '10個', '10pcs']
    is_small = any(ind in name for ind in small_indicators) and weight <= 250

    if is_small:
        return 'small', '小号'
    elif weight > 9000:
        return 'oversize', '大件'
    else:
        return 'standard', '標準サイズ'


# ============================================================
# Sell-Through Assumptions — no channel sells 100% of inventory
# ============================================================
SELL_THROUGH_CAPS = {
    "outlet_deal": 0.85,
    "lightning_deal": 0.90,
    "deal_sites": 0.80,
    "coupon_discount": 0.85,
    "ad_push": 0.75,
    "bundle_bogo": 0.80,
    "do_nothing": 0.70,
}

# ============================================================
# Velocity Multiplier Caps — prevent unrealistic projections
# ============================================================
VELOCITY_MULTIPLIER_CAPS = {
    "outlet_deal": 3.0,
    "lightning_deal": 10.0,
    "deal_sites": 10.0,
    "coupon_discount": 5.0,
    "ad_push": 5.0,
    "bundle_bogo": 4.0,
}

# ============================================================
# Shared Channel Formula Functions (ALL IN JPY)
# Single source of truth for every channel's net recovery.
# ============================================================

def calc_storage_cost(vol_cm3, storage_rate_per_1000cm3, months,
                       initial_inventory, remaining_inventory):
    """
    Calculate storage cost using average inventory (fixes Bug 6).

    Args:
        vol_cm3: Per-unit volume in cm³
        storage_rate_per_1000cm3: Monthly storage rate per 1000 cm³ (JPY)
        months: Duration in months
        initial_inventory: Starting stock count
        remaining_inventory: Ending stock count (after sales)

    Returns:
        Storage cost in JPY (rounded)
    """
    avg_inventory = (initial_inventory + remaining_inventory) / 2
    cost = (vol_cm3 / 1000) * storage_rate_per_1000cm3 * months * avg_inventory
    return round(cost)


def channel_outlet_recovery(price_jpy, fba_fee_jpy, inventory,
                             outlet_price_jpy=None, referral_pct=0.15,
                             sell_through_pct=None):
    """
    Outlet channel net recovery in JPY.
    Zero promotion fee + free Outlet traffic.
    """
    if sell_through_pct is None:
        sell_through_pct = SELL_THROUGH_CAPS.get('outlet_deal', 0.85)

    if outlet_price_jpy is None or outlet_price_jpy <= 0:
        outlet_price_jpy = price_jpy * 0.65  # 35% default discount

    units_sold = int(inventory * sell_through_pct)
    units_unsold = inventory - units_sold

    gross_revenue = outlet_price_jpy * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    net_recovery = gross_revenue - referral_fee - fba_fees

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'clearance_price_jpy': outlet_price_jpy,
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': 'Outlet',
    }


def channel_deal_recovery(price_jpy, fba_fee_jpy, inventory,
                           referral_pct=0.15, discount_pct=0.20,
                           deal_days=7, sell_through_pct=None):
    """
    Lightning Deal / 秒杀 net recovery in JPY.
    ¥150/day participation + 1% sales (cap ¥20,000).
    """
    if sell_through_pct is None:
        sell_through_pct = SELL_THROUGH_CAPS.get('lightning_deal', 0.90)

    deal_price = price_jpy * (1 - discount_pct)
    units_sold = int(inventory * sell_through_pct)
    units_unsold = inventory - units_sold

    gross_revenue = deal_price * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    # Deal fee: ¥150/day + 1% sales (cap ¥20,000)
    deal_variable = min(gross_revenue * 0.01, 20000)
    deal_fee = 150 * deal_days + deal_variable

    net_recovery = gross_revenue - referral_fee - fba_fees - deal_fee

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'deal_price_jpy': round(deal_price),
        'deal_fee_jpy': round(deal_fee),
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': 'Deal秒杀',
    }


def channel_coupon_ads_recovery(price_jpy, fba_fee_jpy, inventory, daily_velocity,
                                 referral_pct=0.15, discount_pct=0.20,
                                 ad_daily_budget_jpy=500, ad_days=90,
                                 cpc_jpy=115, cvr=0.03, sell_through_pct=None):
    """
    Coupon + Advertising net recovery in JPY.
    Coupon: ¥150 upfront + 1.5% of sales. Ad: daily budget x days.
    """
    if sell_through_pct is None:
        sell_through_pct = SELL_THROUGH_CAPS.get('coupon_discount', 0.85)

    coupon_price = price_jpy * (1 - discount_pct)
    max_sellable = int(inventory * sell_through_pct)

    ad_budget = ad_daily_budget_jpy * ad_days
    ad_units = (ad_budget / cpc_jpy) * cvr if cpc_jpy > 0 else 0
    natural_units = daily_velocity * ad_days
    units_sold = int(min(ad_units + natural_units, max_sellable))
    units_unsold = inventory - units_sold

    gross_revenue = coupon_price * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    coupon_fee = 150 + gross_revenue * 0.015

    net_recovery = gross_revenue - referral_fee - fba_fees - coupon_fee - ad_budget

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'coupon_price_jpy': round(coupon_price),
        'coupon_fee_jpy': round(coupon_fee),
        'ad_budget_jpy': round(ad_budget),
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': 'Coupon+广告',
    }


def channel_normal_sales_recovery(price_jpy, fba_fee_jpy, inventory, daily_velocity,
                                   referral_pct=0.15, days=90):
    """
    Normal (do-nothing) sales net recovery in JPY.
    Only natural velocity — no promotion.
    """
    units_sold = min(int(daily_velocity * days), inventory)
    units_unsold = inventory - units_sold

    gross_revenue = price_jpy * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    net_recovery = gross_revenue - referral_fee - fba_fees

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': '正常卖',
    }


def channel_fba_liquidation_recovery(price_jpy, inventory, is_oversize=False):
    """
    FBA Liquidation Program net recovery in JPY.
    7.5% of selling price - 11% commission - ¥50/160 processing fee.
    """
    processing_per_unit = 160 if is_oversize else 50

    gross_recovery = price_jpy * 0.075 * inventory
    commission = gross_recovery * 0.11
    processing = processing_per_unit * inventory

    net_recovery = gross_recovery - commission - processing

    return {
        'net_recovery_jpy': round(net_recovery),
        'gross_recovery_jpy': round(gross_recovery),
        'commission_jpy': round(commission),
        'processing_fee_jpy': round(processing),
        'channel_name': 'FBA清货',
    }


def channel_removal_cost(inventory, weight_grams, size_tier='standard'):
    """
    Removal/disposal cost in JPY. Uses Amazon JP fee schedule.
    Returns negative net_recovery_jpy (= cost).
    """
    fee_per_unit = calc_jp_removal_fee(weight_grams, size_tier, 1)
    total_fee = fee_per_unit * inventory

    return {
        'net_recovery_jpy': -round(total_fee),
        'removal_fee_jpy': round(total_fee),
        'units_removed': inventory,
        'channel_name': '移除销毁',
    }


def channel_bundle_recovery(price_jpy, fba_fee_jpy, inventory,
                             referral_pct=0.15, bundle_discount=0.25,
                             sell_through_pct=None):
    """
    Bundle/BOGO channel net recovery in JPY.
    """
    if sell_through_pct is None:
        sell_through_pct = SELL_THROUGH_CAPS.get('bundle_bogo', 0.80)

    effective_price = price_jpy * (1 - bundle_discount)
    units_sold = int(inventory * sell_through_pct)
    units_unsold = inventory - units_sold

    gross_revenue = effective_price * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    net_recovery = gross_revenue - referral_fee - fba_fees

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'effective_price_jpy': round(effective_price),
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': '捆绑/BOGO',
    }


def channel_ad_push_recovery(price_jpy, fba_fee_jpy, inventory, daily_velocity,
                              referral_pct=0.15, ad_budget_jpy=None,
                              cpc_jpy=80, cvr=0.05, sell_through_pct=None):
    """
    Advertising push channel net recovery in JPY.
    """
    if sell_through_pct is None:
        sell_through_pct = SELL_THROUGH_CAPS.get('ad_push', 0.75)

    if ad_budget_jpy is None:
        target_daily_units = inventory / 60.0
        incremental = max(0, target_daily_units - daily_velocity)
        clicks_needed = incremental / cvr if cvr > 0 else 0
        ad_budget_jpy = clicks_needed * cpc_jpy

    max_sellable = int(inventory * sell_through_pct)
    units_sold = max_sellable
    units_unsold = inventory - units_sold

    gross_revenue = price_jpy * units_sold
    referral_fee = gross_revenue * referral_pct
    fba_fees = fba_fee_jpy * units_sold

    net_recovery = gross_revenue - referral_fee - fba_fees - ad_budget_jpy

    return {
        'net_recovery_jpy': round(net_recovery),
        'units_sold': units_sold,
        'units_unsold': units_unsold,
        'ad_budget_jpy': round(ad_budget_jpy),
        'gross_revenue_jpy': round(gross_revenue),
        'referral_fee_jpy': round(referral_fee),
        'fba_fees_jpy': round(fba_fees),
        'channel_name': '广告强推',
    }


# JP removal fee to USD (approximate)
JPY_TO_USD = 0.0069

# ============================================================
# Japan Marketplace — Removal/Disposal Fee Formula
# Based on Amazon JP 2025 fee schedule (user-provided)
# ============================================================

def calc_jp_removal_fee(weight_grams, size_tier='standard', inventory_qty=1):
    """
    Calculate Amazon JP removal (disposal) fee per unit.

    For Small/Standard size:
      <= 200g:  60 JPY
      <= 500g:  90 JPY
      <= 1000g: 130 JPY
      > 1000g:  200 + ROUNDUP((weight - 1000) / 1000, 0) * 85 JPY

    For Oversize:
      <= 500g:  170 JPY
      <= 1000g: 220 JPY
      <= 2000g: 310 JPY
      <= 5000g: 520 JPY
      > 5000g:  870 + ROUNDUP((weight - 5000) / 1000, 0) * 100 JPY

    Returns fee in JPY (multiply by inventory_qty for total).
    """
    import math

    w = weight_grams

    if size_tier in ('standard', 'small_standard', 'large_standard', 'small', '标准尺寸'):
        if w <= 200:
            fee_per_unit = 60
        elif w <= 500:
            fee_per_unit = 90
        elif w <= 1000:
            fee_per_unit = 130
        else:
            fee_per_unit = 200 + math.ceil((w - 1000) / 1000) * 85
    else:  # Oversize
        if w <= 500:
            fee_per_unit = 170
        elif w <= 1000:
            fee_per_unit = 220
        elif w <= 2000:
            fee_per_unit = 310
        elif w <= 5000:
            fee_per_unit = 520
        else:
            fee_per_unit = 870 + math.ceil((w - 5000) / 1000) * 100

    return fee_per_unit * inventory_qty


def estimate_weight_from_product(rec):
    """
    Estimate product weight (grams) based on product name and category.
    Used when actual weight data is unavailable.

    Heuristics (based on haisstronica JP product line):
    - Small terminals/connectors (50-100pcs): ~50-80g
    - Medium kits (200-400pcs): ~150-300g
    - Large kits (500-620pcs): ~400-600g
    - Crimping tools / wire strippers: ~300-500g
    - Tool sets (multiple tools): ~600-1000g
    - Heat shrink tubing kits: ~200-400g
    - Ratchet wrenches: ~800-1200g
    """
    name = (rec.get('product_name', '') + ' ' + rec.get('product_name_cn', '')).lower()

    # Check for tool keywords first (heavier)
    tool_keywords = ['crimper', 'crimping', '圧着ペンチ', '圧着工具', 'ストリッパー', 'stripper',
                     'カッター', 'cutter', 'ラチェット', 'ratchet', 'レンチ', 'wrench',
                     'plier', 'プライヤー', '工具', 'tool set', 'ツールセット']
    is_tool = any(kw in name for kw in tool_keywords)

    # Check for large kits
    large_kit_indicators = ['520', '560', '600', '620', '1200', '420pcs', '520個', '620個']
    medium_kit_indicators = ['260', '280', '300', '330', '340', '360', '400']

    # Extract quantity from name
    import re
    qty_match = re.search(r'(\d+)\s*(?:個|pcs|ピース|入)', name)
    qty = int(qty_match.group(1)) if qty_match else 0

    if is_tool:
        if 'set' in name or 'セット' in name or 'キット' in name:
            return 700  # Tool set
        return 400  # Single tool

    # Connector/terminal kits
    if any(ind in name for ind in large_kit_indicators) or qty >= 500:
        return 500
    elif any(ind in name for ind in medium_kit_indicators) or qty >= 200:
        return 250
    elif qty >= 100:
        return 120
    else:
        return 60  # Small packs


# Legacy: JP removal fee to USD (kept for backward compatibility, deprecated)
JPY_TO_USD = 0.0069


def get_jp_removal_fee_usd(rec):
    """[DEPRECATED] Get JP removal fee for a product in USD. Use calc_jp_removal_fee() directly for JPY."""
    weight = estimate_weight_from_product(rec)
    size = rec.get('size_tier', 'standard')
    qty = rec.get('fba_total', 1)
    fee_jpy = calc_jp_removal_fee(weight, size, 1)  # per unit
    return round(fee_jpy * JPY_TO_USD, 2), weight, fee_jpy
def get_project_dir():
    """Return the project root directory."""
    return os.path.dirname(os.path.abspath(__file__))

def get_output_dir():
    """Return output/ directory, create if needed."""
    d = os.path.join(get_project_dir(), 'output')
    os.makedirs(d, exist_ok=True)
    return d

def get_reports_dir():
    """Return reports/ directory, create if needed."""
    d = os.path.join(get_project_dir(), 'reports')
    os.makedirs(d, exist_ok=True)
    return d

def get_data_dir():
    """Return data/ directory."""
    return os.path.join(get_project_dir(), 'data')

def get_removal_fee(size_tier, include_return_shipping=False):
    """Get removal fee based on size tier."""
    schedule = CHANNELS['removal_order']['cost_structure']
    fee_map = {
        'standard': schedule['removal_fee_standard'],
        'small_standard': schedule['removal_fee_standard'],
        'large_standard': schedule['removal_fee_standard'],
        'oversize': schedule['removal_fee_oversize'],
        'large_oversize': schedule['removal_fee_large_oversize'],
    }
    fee = fee_map.get(size_tier, schedule['removal_fee_standard'])
    if include_return_shipping:
        fee += schedule['return_shipping_estimate']
    return fee

def classify_age_tier(age_days):
    """Classify inventory into age tier."""
    for tier_name, (lo, hi, label, color) in AGE_TIERS.items():
        if lo <= age_days < hi:
            return tier_name, label, color
    return "emergency", "危急", "#ef4444"

def classify_margin_tier(margin_pct):
    """Classify margin into tier."""
    for tier_name, (lo, hi, label, color) in MARGIN_TIERS.items():
        if lo <= margin_pct < hi:
            return tier_name, label, color
    return "healthy", "健康", "#22c55e"

def classify_velocity_score(daily_velocity):
    """Score velocity 0-10 based on benchmarks."""
    bm = VELOCITY_BENCHMARKS
    if daily_velocity >= bm["high_velocity"]:
        return min(10, daily_velocity / bm["high_velocity"] * 7)
    elif daily_velocity >= bm["moderate_velocity"]:
        return 4 + (daily_velocity - bm["moderate_velocity"]) / (bm["high_velocity"] - bm["moderate_velocity"]) * 3
    elif daily_velocity > bm["dead_velocity"]:
        return 1 + (daily_velocity / bm["moderate_velocity"]) * 3
    else:
        return 0.0

def print_config_summary():
    """Print current configuration summary for Phase 0 confirmation."""
    print("=" * 60)
    print("Clearance & Sales Boost — Product Configuration")
    print("=" * 60)
    p = PRODUCT
    print(f"  Brand:         {p['brand'] or '(not set)'}")
    print(f"  Product:       {p['name_cn'] or p['name'] or '(not set)'}")
    print(f"  Category:      {p['category'] or '(not set)'}")
    print(f"  Size Tier:     {p['size_tier']}")
    print(f"  Default Cost:  ${p['default_landed_cost_per_unit']:.2f}/unit")
    print(f"  Default Price: ${p['default_price']:.2f}")
    print(f"  FBA Fee Est:   ${p['default_fba_fee_per_unit']:.2f}/unit")
    print(f"  Referral Fee:  {p['default_referral_fee_pct']:.0%}")
    print()
    print("Data Files:")
    print(f"  Inventory Health: {'[OK]' if DATA_INV_HEALTH else '[  ]'} {os.path.basename(DATA_INV_HEALTH) if DATA_INV_HEALTH else ''}")
    print(f"  Aged Inventory:   {'[OK]' if DATA_AGED_INV else '[  ]'} {os.path.basename(DATA_AGED_INV) if DATA_AGED_INV else ''}")
    print(f"  Business Report:  {'[OK]' if DATA_BIZ_REPORT else '[  ]'} {os.path.basename(DATA_BIZ_REPORT) if DATA_BIZ_REPORT else ''}")
    print(f"  Date Range:       {DATA_DATE_RANGE or '(unknown)'}")
    print()
    print("Decision Thresholds:")
    print(f"  LTSF Risk Window: {LTSF_RISK_DAYS} days")
    print(f"  Weights: recovery={DECISION_WEIGHTS['recovery_weight']}, speed={DECISION_WEIGHTS['speed_weight']}, roi={DECISION_WEIGHTS['roi_weight']}, certainty={DECISION_WEIGHTS['certainty_weight']}")
    print("=" * 60)


if __name__ == '__main__':
    print_config_summary()

"""Marketplace-specific rate schedules for JP and US"""
import math

# ============================================================
# Size Tier Classification
# ============================================================

def classify_size_jp(weight_g, l_cm, w_cm, h_cm):
    """Amazon JP size tier from packaged dimensions."""
    dims = sorted([l_cm, w_cm, h_cm], reverse=True)
    L, M, S, total = dims[0], dims[1], dims[2], sum(dims)
    w = weight_g
    if w <= 250 and L <= 25 and M <= 18 and S <= 2 and total <= 45: return 'small'
    if w <= 9000 and L <= 45 and M <= 35 and S <= 20 and total <= 100: return 'standard'
    if w <= 40000 and total <= 200: return 'oversize'
    if w <= 50000 and L <= 250 and total <= 400: return 'large_oversize'
    return 'beyond'

def classify_size_us(weight_lb, l_in, w_in, h_in):
    """Amazon US size tier (2026). Weight in pounds, dims in inches."""
    dims = sorted([l_in, w_in, h_in], reverse=True)
    L, M, S = dims[0], dims[1], dims[2]
    girth = L + 2*(M+S)
    if weight_lb <= 1 and L <= 15 and M <= 12 and S <= 0.75: return 'small_standard'
    if weight_lb <= 20 and L <= 18 and M <= 14 and S <= 8: return 'large_standard'
    if weight_lb <= 50 and L <= 37 and M <= 28 and S <= 20 and girth <= 130: return 'small_oversize'
    if weight_lb <= 50 and L <= 59 and M <= 33 and S <= 33 and girth <= 130: return 'large_oversize'
    if weight_lb <= 50: return 'oversize_0_50'
    if weight_lb <= 70: return 'oversize_50_70'
    if weight_lb <= 150: return 'oversize_70_150'
    return 'oversize_150_plus'

# ============================================================
# Storage Fee
# ============================================================

def storage_rate_jp(age_days, is_oversize=False):
    """JP monthly storage rate per 1000cm³."""
    base = 3.278 if is_oversize else 5.676
    if age_days <= 90: surcharge = 0
    elif age_days <= 180: surcharge = 0.316 if is_oversize else 1.462
    elif age_days <= 270: surcharge = 1.023 if is_oversize else 3.997
    elif age_days <= 365: surcharge = 1.023 if is_oversize else 3.997
    else: surcharge = 3.842 if is_oversize else 16.762
    return base + surcharge

def storage_rate_us(utilization_weeks=52, is_oversize=False):
    """US monthly storage rate per cubic foot. Non-peak (Jan-Sep)."""
    base = 0.56 if is_oversize else 0.78
    if utilization_weeks <= 22: surcharge = 0
    elif utilization_weeks <= 28: surcharge = 0.23 if is_oversize else 0.44
    elif utilization_weeks <= 36: surcharge = 0.46 if is_oversize else 0.76
    elif utilization_weeks <= 44: surcharge = 0.63 if is_oversize else 1.16
    elif utilization_weeks <= 52: surcharge = 0.76 if is_oversize else 1.58
    else: surcharge = 1.26 if is_oversize else 1.88
    return base + surcharge

# ============================================================
# Removal / Disposal Fee
# ============================================================

def removal_fee_jp(weight_g, size_tier='standard'):
    """JP removal fee per unit (JPY)."""
    if size_tier in ('small', 'standard', 'small_standard', 'large_standard'):
        if weight_g <= 200: return 60
        elif weight_g <= 500: return 90
        elif weight_g <= 1000: return 130
        else: return 200 + math.ceil((weight_g-1000)/1000)*85
    else:
        if weight_g <= 500: return 170
        elif weight_g <= 1000: return 220
        elif weight_g <= 2000: return 310
        elif weight_g <= 5000: return 520
        else: return 870 + math.ceil((weight_g-5000)/1000)*100

def removal_fee_us(weight_lb, size_tier='large_standard'):
    """US removal fee per unit (USD). 2026 rates."""
    is_oversize = size_tier not in ('small_standard','large_standard')
    if not is_oversize:
        if weight_lb <= 0.5: return 0.84
        elif weight_lb <= 1.0: return 1.53
        elif weight_lb <= 2.0: return 2.27
        else: return 2.89 + 1.06*(weight_lb-2)
    else:
        if weight_lb <= 1.0: return 3.12
        elif weight_lb <= 2.0: return 4.30
        elif weight_lb <= 4.0: return 6.36
        elif weight_lb <= 10.0: return 10.04
        else: return 14.32 + 1.06*(weight_lb-10)

# ============================================================
# FBA Liquidation
# ============================================================

def liquidation_recovery_jp(price_jpy, inventory, is_oversize=False):
    """JP FBA liquidation net recovery."""
    gross = price_jpy * 0.075 * inventory
    commission = gross * 0.11
    processing = (160 if is_oversize else 50) * inventory
    return gross - commission - processing

def liquidation_fee_us(weight_lb, is_oversize=False):
    """US FBA liquidation processing fee per unit."""
    if not is_oversize:
        if weight_lb <= 0.5: return 0.25
        elif weight_lb <= 1.0: return 0.30
        elif weight_lb <= 2.0: return 0.35
        else: return 0.40 + 0.20*(weight_lb-2)
    else:
        if weight_lb <= 1.0: return 0.60
        elif weight_lb <= 2.0: return 0.70
        elif weight_lb <= 4.0: return 0.90
        elif weight_lb <= 10.0: return 1.45
        else: return 1.90 + 0.20*(weight_lb-10)

# ============================================================
# Marketplace Config
# ============================================================

MARKETPLACES = {
    'haisstronica-JP': {
        'currency': 'JPY', 'currency_symbol': 'JPY',
        'freight_rmb_per_kg': 20, 'cny_to_currency': 20.5,  # 20 RMB/kg × 20.5
        'procurement_currency': 'JPY',
        'referral_pct': 0.15,
        'storage_rate_fn': 'jp',
        'removal_fee_fn': 'jp',
        'liquidation_fn': 'jp',
        'classify_size_fn': 'jp',
        'data_folder': '日本',
        'inv_csv': '日本库龄.csv',
        'product_excel': '日本产品信息.xlsx',
        'replenish_excel': '日本补货建议-Asin-20260630.xlsx',
        'profit_may_excel': '日本5月利润统计-MSKU-930861286685556736.xlsx',
        'profit_june_excel': '订单利润-ASIN-2026-06-01~2026-06-30-930884301065564160.xlsx',
        'is_japan': True,
    },
    'haisstronica-US': {
        'currency': 'USD', 'currency_symbol': '$',
        'freight_rmb_per_kg': 10, 'cny_to_currency': 7.15,  # 10 RMB/kg, ~7.15 RMB/USD
        'procurement_currency': 'RMB',
        'referral_pct': 0.15,
        'storage_rate_fn': 'us',
        'removal_fee_fn': 'us',
        'liquidation_fn': 'us',
        'classify_size_fn': 'us',
        'data_folder': '美国',
        'inv_csv': 'haisstronica库龄.csv',
        'product_excel': '产品信息表.xlsx',
        'replenish_excel': '补货建议-Asin-20260703-931514631691485184.xlsx',
        'profit_may_excel': '订单利润-ASIN-2026-05-01~2026-05-31-931514852740530176.xlsx',
        'profit_june_excel': '产品表现ASIN（2026-06-01~2026-06-30，全部广告）-931214780986839040.xlsx',
        'store_filter': 'haisstronica-US',
        'is_japan': False,
    },
    'Screwish-US': {
        'currency': 'USD', 'currency_symbol': '$',
        'freight_rmb_per_kg': 10, 'cny_to_currency': 7.15,
        'procurement_currency': 'RMB',
        'referral_pct': 0.15,
        'storage_rate_fn': 'us',
        'removal_fee_fn': 'us',
        'liquidation_fn': 'us',
        'classify_size_fn': 'us',
        'data_folder': '美国',
        'inv_csv': 'screwish-us库龄.csv',
        'product_excel': '产品信息表.xlsx',
        'replenish_excel': '补货建议-Asin-20260703-931514631691485184.xlsx',
        'profit_may_excel': '订单利润-ASIN-2026-05-01~2026-05-31-931514852740530176.xlsx',
        'profit_june_excel': '产品表现ASIN（2026-06-01~2026-06-30，全部广告）-931214780986839040.xlsx',
        'store_filter': 'Screwish-US',
        'is_japan': False,
    },
}

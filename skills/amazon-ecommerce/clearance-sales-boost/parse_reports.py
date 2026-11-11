#!/usr/bin/env python3
"""
Step 1: Parse Seller Central reports into unified inventory data model.
Supports 3 CSV types + manual JSON input fallback.
"""

import csv
import json
import os
import re
import sys
import io
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    DATA_INV_HEALTH, DATA_AGED_INV, DATA_BIZ_REPORT,
    get_output_dir, HAS_CSV_DATA,
)

# ============================================================
# Column Name Fuzzy Matching — maps variations to canonical field
# ============================================================

INV_HEALTH_COLUMN_MAP = {
    # (aliases...) -> canonical field name
    "asin": ['asin', 'asin'],
    "sku": ['sku', 'seller sku', 'seller_sku', 'merchant sku'],
    "fnsku": ['fnsku', 'fulfillment network sku'],
    "product_name": ['product name', 'product-name', 'title', 'item name', 'item-name'],
    "fba_available": ['fulfillable quantity', 'fulfillable', 'available quantity', 'available', 'afn-fulfillable-quantity'],
    "fba_inbound": ['inbound quantity', 'inbound', 'inbound qty'],
    "fba_reserved": ['reserved quantity', 'reserved', 'reserved qty'],
    "fba_total": ['total quantity', 'total', 'total qty', 'afn-total-quantity'],
    "current_price": ['your price', 'your_price', 'price', 'current price', 'listing price'],
    "est_ltsf_amount": ['estimated long-term storage fee', 'est ltsf', 'projected ltsf', 'est_long_term_storage_fee'],
}

AGED_INV_COLUMN_MAP = {
    "asin": ['asin'],
    "sku": ['sku', 'seller sku'],
    "fnsku": ['fnsku'],
    "product_name": ['product name', 'title', 'item name'],
    "age_days": ['age of oldest unit (days)', 'age-of-oldest-unit-days', 'inv-age', 'inventory age', 'age_days'],
    "fba_aged_180_270": ['qty-to-be-charged-longtermstoragefee-6-mo', 'qty to be charged ltsf 6 mo', 'aged 180-270', 'inv-age-180-to-270-days'],
    "fba_aged_270_365": ['qty-to-be-charged-longtermstoragefee-12-mo', 'qty to be charged ltsf 12 mo', 'aged 270-365'],
    "fba_aged_365_plus": ['qty-to-be-charged-longtermstoragefee-12-mo-plus', 'aged 365+', 'inv-age-365-plus-days'],
    "fba_aged_total": ['qty-to-be-charged-longtermstoragefee', 'total aged qty', 'aged total', 'inv-age-total'],
    "est_ltsf_amount": ['estimated long-term storage fee', 'projected ltsf amount'],
}

# --- Japanese Marketplace (Chinese/JP Headers) ---
JAPAN_INV_HEALTH_COLUMN_MAP = {
    "asin": ['asin', 'asin'],
    "sku": ['sku', 'seller sku'],
    "fnsku": ['fnsku', 'fulfillment network sku'],
    "product_name": ['商品名称', 'product name', 'title', 'item name'],
    "condition": ['condition', '状态'],
    "fba_available": ['available', '可售数量', 'fulfillable quantity'],
    "fba_removing": ['正在移除的库存数量', 'removing quantity'],
    "fba_aged_0_90": ['库龄 0-90 天', 'inv-age-0-to-90-days'],
    "fba_aged_91_180": ['库龄 91-180 天', 'inv-age-91-to-180-days'],
    "fba_aged_181_270": ['库龄 181-270 天', 'inv-age-181-to-270-days'],
    "fba_aged_271_365": ['库龄 271-365 天', 'inv-age-271-to-365-days'],
    "fba_aged_365_plus": ['库龄 365 天以上', 'inv-age-365-plus-days'],
    "currency": ['currency', '货币'],
    "units_sold_7d": ['配送商品数量（过去 7 天）', 'units shipped 7d', '过去 7 天内配送的售出商品'],
    "units_sold_30d": ['配送商品数量（过去 30 天）', 'units shipped 30d', '过去 30 天内配送的售出商品'],
    "units_sold_60d": ['配送商品数量（过去 60 天）', 'units shipped 60d'],
    "units_sold_90d": ['配送商品数量（过去 90 天）', 'units shipped 90d'],
    "current_price": ['您的价格', 'your price', 'current price'],
    "promo_price": ['促销价格', 'promo price'],
    "recommended_action": ['建议操作', 'recommended action'],
    "sell_through_rate": ['售出率', 'sell-through rate'],
    "product_category": ['商品类别', 'product category', 'category'],
    "sales_rank": ['销售排名', 'sales rank'],
    "days_of_supply": ['供货天数', 'days of supply'],
    "est_excess_qty": ['预计冗余数量', 'estimated excess quantity'],
    "alert": ['alert', '警报'],
    "est_storage_next_30d": ['未来 30 天预计仓储成本', 'estimated storage cost next 30 days'],
    "reserved_total": ['预留总数量', 'reserved total'],
    "unsellable_qty": ['不可售数量', 'unsellable quantity'],
    "ais_365_plus_qty": ['quantity-to-be-charged-ais-365-plus-days'],
    "est_ais_365_plus": ['estimated-ais-365-plus-days'],
    "est_savings": ['采取建议操作预计节省成本', 'estimated savings'],
    "msrp": ['推荐报价的价格', 'recommended offer price'],
}

BIZ_REPORT_COLUMN_MAP = {
    "asin": ['asin', '(child) asin'],
    "parent_asin": ['(parent) asin', 'parent asin'],
    "product_name": ['title', 'product title'],
    "sku": ['sku', 'seller sku'],
    "asin_session_count_30d": ['sessions - total', 'sessions', 'session count'],
    "asin_page_views_30d": ['page views - total', 'page views', 'page view count'],
    "asin_ordered_units_30d": ['units ordered', 'ordered units', 'ordered product sales'],
    "asin_ordered_revenue_30d": ['ordered revenue', 'total order revenue', 'ordered product sales amount'],
    "asin_conversion_rate_30d": ['unit session percentage', 'conversion rate', 'cvr'],
}


def build_column_index(headers, column_map):
    """Given raw CSV headers and a column_map, return {canonical: column_index}."""
    index = {}
    headers_lower = [h.strip().lower() if h else '' for h in headers]
    for canonical, aliases in column_map.items():
        for i, h in enumerate(headers_lower):
            if h in [a.lower() for a in aliases]:
                index[canonical] = i
                break
    return index


def safe_float(val, default=0.0):
    """Safely parse float, handling $, %, commas."""
    if val is None:
        return default
    s = str(val).strip().replace('$', '').replace('%', '').replace(',', '')
    if s in ('', '--', '-', 'null', 'N/A', 'n/a'):
        return default
    try:
        return float(s)
    except (ValueError, TypeError):
        return default


def safe_int(val, default=0):
    """Safely parse int."""
    return int(safe_float(val, default))


def parse_inventory_health():
    """Parse Inventory Health Report CSV."""
    records = {}
    if not DATA_INV_HEALTH:
        print("  [parse] Inventory Health Report: not found, skipping")
        return records

    print(f"  [parse] Reading Inventory Health: {os.path.basename(DATA_INV_HEALTH)}")
    with open(DATA_INV_HEALTH, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        col_idx = build_column_index(headers, INV_HEALTH_COLUMN_MAP)
        rows = list(reader)

    for row in rows:
        asin = (row[headers[col_idx['asin']]] if 'asin' in col_idx else '').strip()
        if not asin or asin.lower().startswith(('total', '合计', 'sum')):
            continue

        rec = records.setdefault(asin, {})
        rec['asin'] = asin
        if 'sku' in col_idx:
            rec['sku'] = str(row.get(headers[col_idx.get('sku', -1)], '')).strip()
        if 'fnsku' in col_idx:
            rec['fnsku'] = str(row.get(headers[col_idx.get('fnsku', -1)], '')).strip()
        if 'product_name' in col_idx:
            rec['product_name'] = str(row.get(headers[col_idx.get('product_name', -1)], '')).strip()
        if 'fba_available' in col_idx:
            rec['fba_available'] = safe_int(row.get(headers[col_idx['fba_available']], 0))
        if 'fba_inbound' in col_idx:
            rec['fba_inbound'] = safe_int(row.get(headers[col_idx['fba_inbound']], 0))
        if 'fba_reserved' in col_idx:
            rec['fba_reserved'] = safe_int(row.get(headers[col_idx['fba_reserved']], 0))
        if 'fba_total' in col_idx:
            rec['fba_total'] = safe_int(row.get(headers[col_idx['fba_total']], 0))
        if 'current_price' in col_idx:
            rec['current_price'] = safe_float(row.get(headers[col_idx['current_price']], 0))
        if 'est_ltsf_amount' in col_idx:
            rec['est_ltsf_amount'] = safe_float(row.get(headers[col_idx['est_ltsf_amount']], 0))

    print(f"  [parse] Inventory Health: {len(records)} ASINs parsed")
    return records


def parse_aged_inventory():
    """Parse FBA Aged Inventory Report CSV."""
    records = {}
    if not DATA_AGED_INV:
        print("  [parse] Aged Inventory Report: not found, skipping")
        return records

    print(f"  [parse] Reading Aged Inventory: {os.path.basename(DATA_AGED_INV)}")
    with open(DATA_AGED_INV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        col_idx = build_column_index(headers, AGED_INV_COLUMN_MAP)
        rows = list(reader)

    for row in rows:
        asin = str(row.get(headers[col_idx['asin']], '')).strip() if 'asin' in col_idx else ''
        if not asin or asin.lower().startswith(('total', '合计', 'sum')):
            continue

        rec = records.setdefault(asin, {})
        rec['asin'] = asin
        if 'sku' in col_idx:
            rec['sku'] = str(row.get(headers[col_idx.get('sku', -1)], '')).strip()
        if 'fnsku' in col_idx:
            rec['fnsku'] = str(row.get(headers[col_idx.get('fnsku', -1)], '')).strip()
        if 'product_name' in col_idx:
            rec['product_name'] = str(row.get(headers[col_idx.get('product_name', -1)], '')).strip()
        if 'age_days' in col_idx:
            rec['age_days'] = safe_int(row.get(headers[col_idx['age_days']], 0))
        if 'fba_aged_180_270' in col_idx:
            rec['fba_aged_180_270'] = safe_int(row.get(headers[col_idx['fba_aged_180_270']], 0))
        if 'fba_aged_270_365' in col_idx:
            rec['fba_aged_270_365'] = safe_int(row.get(headers[col_idx['fba_aged_270_365']], 0))
        if 'fba_aged_365_plus' in col_idx:
            rec['fba_aged_365_plus'] = safe_int(row.get(headers[col_idx['fba_aged_365_plus']], 0))
        if 'fba_aged_total' in col_idx:
            rec['fba_aged_total'] = safe_int(row.get(headers[col_idx['fba_aged_total']], 0))
        if 'est_ltsf_amount' in col_idx:
            rec['est_ltsf_amount'] = safe_float(row.get(headers[col_idx['est_ltsf_amount']], 0))

    print(f"  [parse] Aged Inventory: {len(records)} ASINs parsed")
    return records


def parse_business_report():
    """Parse Business Report by ASIN CSV."""
    records = {}
    if not DATA_BIZ_REPORT:
        print("  [parse] Business Report: not found, skipping")
        return records

    print(f"  [parse] Reading Business Report: {os.path.basename(DATA_BIZ_REPORT)}")
    with open(DATA_BIZ_REPORT, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        col_idx = build_column_index(headers, BIZ_REPORT_COLUMN_MAP)
        rows = list(reader)

    for row in rows:
        asin = str(row.get(headers[col_idx['asin']], '')).strip() if 'asin' in col_idx else ''
        if not asin or asin.lower().startswith(('total', '合计', 'sum')):
            continue

        rec = records.setdefault(asin, {})
        rec['asin'] = asin
        if 'parent_asin' in col_idx:
            rec['parent_asin'] = str(row.get(headers[col_idx.get('parent_asin', -1)], '')).strip()
        if 'product_name' in col_idx:
            rec['product_name'] = str(row.get(headers[col_idx.get('product_name', -1)], '')).strip()
        if 'sku' in col_idx:
            rec['sku'] = str(row.get(headers[col_idx.get('sku', -1)], '')).strip()
        if 'asin_session_count_30d' in col_idx:
            rec['asin_session_count_30d'] = safe_int(row.get(headers[col_idx['asin_session_count_30d']], 0))
        if 'asin_page_views_30d' in col_idx:
            rec['asin_page_views_30d'] = safe_int(row.get(headers[col_idx['asin_page_views_30d']], 0))
        if 'asin_ordered_units_30d' in col_idx:
            rec['asin_ordered_units_30d'] = safe_int(row.get(headers[col_idx['asin_ordered_units_30d']], 0))
        if 'asin_ordered_revenue_30d' in col_idx:
            rec['asin_ordered_revenue_30d'] = safe_float(row.get(headers[col_idx['asin_ordered_revenue_30d']], 0))
        if 'asin_conversion_rate_30d' in col_idx:
            rec['asin_conversion_rate_30d'] = safe_float(row.get(headers[col_idx['asin_conversion_rate_30d']], 0))

    print(f"  [parse] Business Report: {len(records)} ASINs parsed")
    return records


def parse_japan_inv_health():
    """Parse Japanese marketplace Inventory Health report (Chinese/JP headers, JPY currency)."""
    from product_config import DATA_INV_HEALTH
    if not DATA_INV_HEALTH:
        print("  [parse] Japan Inventory Health: not found, skipping")
        return {}

    print(f"  [parse] Reading Japan Inventory Health: {os.path.basename(DATA_INV_HEALTH)}")
    with open(DATA_INV_HEALTH, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        col_idx = build_column_index(headers, JAPAN_INV_HEALTH_COLUMN_MAP)
        rows = list(reader)

    # Detect if this is actually the JP format (check forJPY currency or 快照日期 header)
    is_jp = any('JPY' in str(row.get('currency', row.get('currency', ''))).upper() for row in rows[:5])
    jp_header = any('快照日期' in (h or '') for h in headers)
    if not is_jp and not jp_header:
        print("  [parse] Not a Japan-format report, skipping JP parser")
        return {}

    records = {}
    for row in rows:
        # Get ASIN — try multiple column names
        asin = ''
        if 'asin' in col_idx:
            asin = str(row.get(headers[col_idx['asin']], '')).strip()
        if not asin:
            # Try raw 'asin' column name
            asin = str(row.get('asin', '')).strip()
        if not asin or asin.lower().startswith(('total', '合计', 'sum')):
            continue

        rec = records.setdefault(asin, {})
        rec['asin'] = asin
        rec['marketplace'] = 'JP'
        rec['currency'] = 'JPY'

        if 'sku' in col_idx:
            rec['sku'] = str(row.get(headers[col_idx['sku']], '')).strip()
        if 'fnsku' in col_idx:
            rec['fnsku'] = str(row.get(headers[col_idx['fnsku']], '')).strip()
        if 'product_name' in col_idx:
            rec['product_name'] = str(row.get(headers[col_idx['product_name']], '')).strip()
        if 'condition' in col_idx:
            rec['condition'] = str(row.get(headers[col_idx['condition']], '')).strip()
        if 'product_category' in col_idx:
            rec['product_category'] = str(row.get(headers[col_idx['product_category']], '')).strip()
        if 'alert' in col_idx:
            rec['alert'] = str(row.get(headers[col_idx['alert']], '')).strip()
        if 'recommended_action' in col_idx:
            rec['recommended_action'] = str(row.get(headers[col_idx['recommended_action']], '')).strip()

        # Inventory age buckets
        rec['fba_aged_0_90'] = safe_int(row.get(headers[col_idx['fba_aged_0_90']], 0)) if 'fba_aged_0_90' in col_idx else 0
        rec['fba_aged_91_180'] = safe_int(row.get(headers[col_idx['fba_aged_91_180']], 0)) if 'fba_aged_91_180' in col_idx else 0
        rec['fba_aged_181_270'] = safe_int(row.get(headers[col_idx['fba_aged_181_270']], 0)) if 'fba_aged_181_270' in col_idx else 0
        rec['fba_aged_271_365'] = safe_int(row.get(headers[col_idx['fba_aged_271_365']], 0)) if 'fba_aged_271_365' in col_idx else 0
        rec['fba_aged_365_plus'] = safe_int(row.get(headers[col_idx['fba_aged_365_plus']], 0)) if 'fba_aged_365_plus' in col_idx else 0

        # Available inventory
        if 'fba_available' in col_idx:
            rec['fba_available'] = safe_int(row.get(headers[col_idx['fba_available']], 0))
        elif 'available' in [h.lower() for h in headers]:
            # Try raw 'available' column
            avail_idx = [i for i, h in enumerate(headers) if h.lower() == 'available']
            if avail_idx:
                rec['fba_available'] = safe_int(row.get(headers[avail_idx[0]], 0))

        if 'fba_removing' in col_idx:
            rec['fba_removing'] = safe_int(row.get(headers[col_idx['fba_removing']], 0))
        if 'reserved_total' in col_idx:
            rec['fba_reserved'] = safe_int(row.get(headers[col_idx['reserved_total']], 0))
        if 'unsellable_qty' in col_idx:
            rec['unsellable_qty'] = safe_int(row.get(headers[col_idx['unsellable_qty']], 0))

        # FBA total = available + reserved + unsellable
        rec['fba_total'] = rec['fba_available'] + rec.get('fba_reserved', 0) + rec.get('unsellable_qty', 0)

        # Compute age_days from distribution — weighted average (fixes Bug 7)
        age_buckets = [
            (rec.get('fba_aged_0_90', 0), 45),       # midpoint 45 days
            (rec.get('fba_aged_91_180', 0), 135),     # midpoint 135 days
            (rec.get('fba_aged_181_270', 0), 225),    # midpoint 225 days
            (rec.get('fba_aged_271_365', 0), 318),    # midpoint 318 days
            (rec.get('fba_aged_365_plus', 0), 450),   # midpoint ~450 days
        ]
        total_in_buckets = sum(qty for qty, _ in age_buckets)
        if total_in_buckets > 0:
            weighted_age = sum(qty * mid for qty, mid in age_buckets) / total_in_buckets
            rec['age_days'] = round(weighted_age)
            rec['age_days_max'] = max(mid for qty, mid in age_buckets if qty > 0)
        else:
            rec['age_days'] = 0
            rec['age_days_max'] = 0

        # Sales velocity
        if 'units_sold_30d' in col_idx:
            rec['units_sold_30d'] = safe_int(row.get(headers[col_idx['units_sold_30d']], 0))
        if 'units_sold_7d' in col_idx:
            rec['units_sold_7d'] = safe_int(row.get(headers[col_idx['units_sold_7d']], 0))
        if 'units_sold_60d' in col_idx:
            rec['units_sold_60d'] = safe_int(row.get(headers[col_idx['units_sold_60d']], 0))
        if 'units_sold_90d' in col_idx:
            rec['units_sold_90d'] = safe_int(row.get(headers[col_idx['units_sold_90d']], 0))

        # Pricing (JPY)
        if 'current_price' in col_idx:
            rec['current_price'] = safe_float(row.get(headers[col_idx['current_price']], 0))
        if 'promo_price' in col_idx:
            rec['promo_price'] = safe_float(row.get(headers[col_idx['promo_price']], 0))
        if 'msrp' in col_idx:
            rec['msrp'] = safe_float(row.get(headers[col_idx['msrp']], 0))

        # Other metrics
        if 'sell_through_rate' in col_idx:
            rec['sell_through_rate'] = safe_float(row.get(headers[col_idx['sell_through_rate']], 0))
        if 'days_of_supply' in col_idx:
            rec['days_of_supply'] = safe_int(row.get(headers[col_idx['days_of_supply']], 0))
        if 'est_excess_qty' in col_idx:
            rec['est_excess_qty'] = safe_int(row.get(headers[col_idx['est_excess_qty']], 0))
        if 'est_storage_next_30d' in col_idx:
            rec['est_storage_next_30d'] = safe_float(row.get(headers[col_idx['est_storage_next_30d']], 0))
        if 'ais_365_plus_qty' in col_idx:
            rec['ais_365_plus_qty'] = safe_int(row.get(headers[col_idx['ais_365_plus_qty']], 0))
        if 'est_ais_365_plus' in col_idx:
            rec['est_ais_365_plus'] = safe_float(row.get(headers[col_idx['est_ais_365_plus']], 0))
        if 'est_savings' in col_idx:
            rec['est_savings'] = safe_float(row.get(headers[col_idx['est_savings']], 0))

    print(f"  [parse] Japan Inventory Health: {len(records)} ASINs parsed (prices in JPY)")
    return records


def merge_records(*record_dicts):
    """Merge multiple ASIN record dictionaries. Later values take precedence for non-empty fields."""
    merged = {}
    for records in record_dicts:
        for asin, data in records.items():
            if asin not in merged:
                merged[asin] = {}
            for k, v in data.items():
                # Only overwrite if value is non-empty
                if v or (isinstance(v, (int, float)) and v != 0) or k not in merged[asin]:
                    merged[asin][k] = v
    return merged


def fill_defaults(records):
    """Fill computed and default fields for every record."""
    from product_config import PRODUCT

    for asin, rec in records.items():
        # Ensure all numeric fields exist
        rec.setdefault('fba_available', 0)
        rec.setdefault('fba_inbound', 0)
        rec.setdefault('fba_reserved', 0)
        rec.setdefault('fba_total', rec['fba_available'] + rec['fba_inbound'] + rec['fba_reserved'])
        rec.setdefault('fba_aged_180_270', 0)
        rec.setdefault('fba_aged_270_365', 0)
        rec.setdefault('fba_aged_365_plus', 0)
        rec.setdefault('fba_aged_total', rec['fba_aged_180_270'] + rec['fba_aged_270_365'] + rec['fba_aged_365_plus'])
        rec.setdefault('age_days', 0)
        # Keep current_price as-is (JPY). Only set default if missing.
        rec.setdefault('current_price', PRODUCT['default_price'])
        rec.setdefault('est_ltsf_amount', 0.0)
        rec.setdefault('landed_cost_per_unit', PRODUCT['default_landed_cost_per_unit'])
        rec.setdefault('fba_fee_per_unit', PRODUCT['default_fba_fee_per_unit'])
        rec.setdefault('referral_fee_pct', PRODUCT['default_referral_fee_pct'])
        rec.setdefault('storage_fee_per_unit_month', PRODUCT['default_storage_fee_per_unit_month'])
        rec.setdefault('review_count', 0)
        rec.setdefault('review_rating', 0.0)
        rec.setdefault('size_tier', PRODUCT['size_tier'])
        rec.setdefault('is_hazmat', PRODUCT['is_hazmat'])
        rec.setdefault('is_restricted_for_liquidation', PRODUCT['is_restricted_for_liquidation'])
        rec.setdefault('category', PRODUCT['category'])
        rec.setdefault('brand', PRODUCT['brand'])

        # Sales velocity
        rec.setdefault('units_sold_30d', 0)
        rec.setdefault('units_sold_7d', 0)
        rec.setdefault('asin_session_count_30d', 0)
        rec.setdefault('asin_page_views_30d', 0)
        rec.setdefault('asin_ordered_units_30d', 0)
        rec.setdefault('asin_ordered_revenue_30d', 0.0)
        rec.setdefault('asin_conversion_rate_30d', 0.0)

        # Compute derived velocity (preserve manually provided value if set)
        if rec.get('daily_velocity', 0) > 0:
            pass  # Keep manually provided velocity
        elif rec['units_sold_30d'] > 0:
            rec['daily_velocity'] = rec['units_sold_30d'] / 30.0
        elif rec['units_sold_7d'] > 0:
            rec['daily_velocity'] = rec['units_sold_7d'] / 7.0
        elif rec['asin_ordered_units_30d'] > 0:
            rec['daily_velocity'] = rec['asin_ordered_units_30d'] / 30.0
        else:
            rec['daily_velocity'] = 0.0

        # Gross margin
        price = rec['current_price']
        if price > 0:
            rec['gross_margin_per_unit'] = price - rec['landed_cost_per_unit'] - rec['fba_fee_per_unit'] - (price * rec['referral_fee_pct'])
            rec['gross_margin_pct'] = rec['gross_margin_per_unit'] / price
        else:
            rec['gross_margin_per_unit'] = 0.0
            rec['gross_margin_pct'] = 0.0

        # Inventory value at risk
        rec['inventory_value_at_risk'] = rec['fba_total'] * rec['landed_cost_per_unit']

        # Days until sellout
        if rec['daily_velocity'] > 0:
            rec['days_until_sellout'] = rec['fba_total'] / rec['daily_velocity']
        else:
            rec['days_until_sellout'] = float('inf')

    return records


def parse_manual_input(manual_data):
    """Parse manually provided product data (list of dicts or single dict).
    Each dict should have: asin, fba_total, landed_cost_per_unit, current_price, daily_velocity (at minimum).
    """
    if isinstance(manual_data, dict):
        manual_data = [manual_data]

    records = {}
    for item in manual_data:
        asin = item.get('asin', '').strip()
        if not asin:
            continue
        rec = {
            'asin': asin,
            'sku': item.get('sku', ''),
            'fnsku': item.get('fnsku', ''),
            'product_name': item.get('product_name', ''),
            'fba_available': item.get('fba_available', item.get('fba_total', 0)),
            'fba_inbound': item.get('fba_inbound', 0),
            'fba_reserved': item.get('fba_reserved', 0),
            'fba_total': item.get('fba_total', 0),
            'age_days': item.get('age_days', 0),
            'fba_aged_180_270': item.get('fba_aged_180_270', 0),
            'fba_aged_270_365': item.get('fba_aged_270_365', 0),
            'fba_aged_365_plus': item.get('fba_aged_365_plus', 0),
            'current_price': item.get('current_price', 0),
            'est_ltsf_amount': item.get('est_ltsf_amount', 0),
            'landed_cost_per_unit': item.get('landed_cost_per_unit', 0),
            'fba_fee_per_unit': item.get('fba_fee_per_unit', 0),
            'referral_fee_pct': item.get('referral_fee_pct', 0.15),
            'storage_fee_per_unit_month': item.get('storage_fee_per_unit_month', 0),
            'review_count': item.get('review_count', 0),
            'review_rating': item.get('review_rating', 0.0),
            'size_tier': item.get('size_tier', 'standard'),
            'is_hazmat': item.get('is_hazmat', False),
            'is_restricted_for_liquidation': item.get('is_restricted_for_liquidation', False),
            'category': item.get('category', ''),
            'brand': item.get('brand', ''),
            'daily_velocity': item.get('daily_velocity', 0),
            'units_sold_30d': item.get('units_sold_30d', 0),
            'units_sold_7d': item.get('units_sold_7d', 0),
            'asin_session_count_30d': item.get('asin_session_count_30d', 0),
            'asin_page_views_30d': item.get('asin_page_views_30d', 0),
            'asin_ordered_units_30d': item.get('asin_ordered_units_30d', 0),
            'asin_ordered_revenue_30d': item.get('asin_ordered_revenue_30d', 0),
            'asin_conversion_rate_30d': item.get('asin_conversion_rate_30d', 0),
            'parent_asin': item.get('parent_asin', ''),
        }
        records[asin] = rec

    return records


def parse_all(manual_data=None):
    """
    Main entry point. Parse CSV reports + optional manual data.
    Returns sorted list of unified inventory records.
    """
    print("\n" + "=" * 50)
    print("Step 1: Parse Reports → Unified Data Model")
    print("=" * 50)

    all_records = {}

    if HAS_CSV_DATA:
        # Try Japan format first (auto-detected by header sniffing)
        jp_records = parse_japan_inv_health()
        inv_health = parse_inventory_health()
        aged_inv = parse_aged_inventory()
        biz_report = parse_business_report()
        all_records = merge_records(jp_records, inv_health, aged_inv, biz_report)
    else:
        print("  [parse] No CSV data files found in data/")

    if manual_data:
        manual_records = parse_manual_input(manual_data)
        all_records = merge_records(all_records, manual_records)
        print(f"  [parse] Manual input: {len(manual_records)} ASINs added")

    if not all_records:
        print("  [parse] WARNING: No product data found. Provide CSV files or manual input.")
        return []

    all_records = fill_defaults(all_records)

    # Convert to sorted list
    result = sorted(all_records.values(), key=lambda r: r['asin'])

    # Save
    output_path = os.path.join(get_output_dir(), 'parsed_inventory.json')
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n  [parse] Total: {len(result)} ASINs → {output_path}")
    return result


if __name__ == '__main__':
    parse_all()

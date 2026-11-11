#!/usr/bin/env python3
"""
清仓动销利润计算器
只呈现数据，不做决策推荐。
"""
import json, sys, io, os, math, openpyxl, glob
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from product_config import (
    channel_outlet_recovery, channel_deal_recovery,
    channel_coupon_ads_recovery, channel_normal_sales_recovery,
    channel_fba_liquidation_recovery, channel_removal_cost,
    calc_storage_cost, SELL_THROUGH_CAPS,
)

CNY_JPY = 20.5   # 1 RMB = 20.5 JPY

# ============================================================
# 费率表（已内置）
# ============================================================

# 月度仓储费 /1000cm³/月
STORAGE_RATE = {
    ('standard', '1-9'): 5.676,   ('standard', '10-12'): 10.087,
    ('oversize', '1-9'): 3.278,   ('oversize', '10-12'): 6.984,
}

# 超龄库存附加费 /1000cm³/月
AGED_SURCHARGE = {
    ('standard', '0-26w'): 0,       ('standard', '26-39w'): 1.462,
    ('standard', '39-52w'): 3.997,  ('standard', '52w+'): 16.762,
    ('oversize', '0-26w'): 0,       ('oversize', '26-39w'): 0.316,
    ('oversize', '39-52w'): 1.023,  ('oversize', '52w+'): 3.842,
}

# 弃置费
def removal_fee_jpy(weight_g, size_tier):
    w = weight_g
    if size_tier in ('small', 'standard', 'small_standard', 'large_standard'):
        if w <= 200: return 60
        elif w <= 500: return 90
        elif w <= 1000: return 130
        else: return 200 + math.ceil((w - 1000) / 1000) * 85
    else:
        if w <= 500: return 170
        elif w <= 1000: return 220
        elif w <= 2000: return 310
        elif w <= 5000: return 520
        else: return 870 + math.ceil((w - 5000) / 1000) * 100

# 尺寸等级判定
def classify_size(w_g, l, w_cm, h):
    dims = sorted([l, w_cm, h], reverse=True)
    longest, middle, shortest = dims[0], dims[1], dims[2]
    total = sum(dims)
    if w_g <= 250 and longest <= 25 and middle <= 18 and shortest <= 2 and total <= 45:
        return 'small', '小号'
    if w_g <= 9000 and longest <= 45 and middle <= 35 and shortest <= 20 and total <= 100:
        return 'standard', '標準サイズ'
    if w_g <= 40000 and total <= 200:
        return 'oversize', '大件'
    if w_g <= 50000 and longest <= 250 and total <= 400:
        return 'large_oversize', '超大件'
    return 'beyond', '超出限制'

# ============================================================
# 数据加载
# ============================================================

def load_data(data_dir):
    """Auto-detect and load product Excel + inventory Excel/CSV + outlet JSON."""
    xlsx_files = glob.glob(os.path.join(data_dir, '*.xlsx'))
    csv_files = glob.glob(os.path.join(data_dir, '*.csv'))
    outlet_json = os.path.join(data_dir, 'outlet_prices.json')

    # Separate product file from inventory file
    prod_file, inv_file = None, None
    for f in xlsx_files:
        wb = openpyxl.load_workbook(f, data_only=True)
        h1 = str(wb[wb.sheetnames[0]].cell(1,1).value or '')
        if h1 == 'SKU':
            prod_file = f
        else:
            inv_file = f

    if not prod_file:
        raise FileNotFoundError("需要产品Excel（首列标题为SKU）")

    # Load products
    wb = openpyxl.load_workbook(prod_file, data_only=True)
    ws = wb[wb.sheetnames[0]]
    products = {}
    for r in range(2, ws.max_row + 1):
        sku = str(ws.cell(r, 1).value or '').strip()
        if not sku: continue
        products[sku] = {
            'sku': sku, 'name': str(ws.cell(r, 2).value or ''),
            'store': str(ws.cell(r, 3).value or ''),
            'price_jpy': float(ws.cell(r, 4).value or 0),
            'procurement_jpy': float(ws.cell(r, 5).value or 0),
            'L': float(ws.cell(r, 6).value or 20),
            'W': float(ws.cell(r, 7).value or 10),
            'H': float(ws.cell(r, 8).value or 3),
            'weight_kg': float(ws.cell(r, 9).value or 0.2),
            'fba_fee_jpy': float(ws.cell(r, 10).value or 0),
        }

    # Load inventory
    inventory = {}
    inv_sources = [inv_file] if inv_file else []
    inv_sources += csv_files
    for f in inv_sources:
        if not f: continue
        ext = os.path.splitext(f)[1].lower()
        if ext == '.csv':
            import csv as csv_m
            with open(f, 'r', encoding='utf-8-sig') as fh:
                for row in csv_m.DictReader(fh):
                    sku = row.get('sku','').strip() or row.get('SKU','').strip()
                    if not sku: continue
                    inventory[sku] = {
                        'fba_stock': int(float(row.get('available',0) or 0)),
                        'daily_sales': float(row.get('daily_velocity',0) or row.get('30天日均',0) or 0),
                        'asin': row.get('asin','').strip(),
                    }
        else:
            wb2 = openpyxl.load_workbook(f, data_only=True)
            ws2 = wb2[wb2.sheetnames[0]]
            cols = {}
            for c in range(1, ws2.max_column + 1):
                cols[str(ws2.cell(1, c).value or '')] = c
            for r in range(2, ws2.max_row + 1):
                sku = str(ws2.cell(r, cols.get('MSKU', cols.get('SKU', 0))).value or '').strip()
                if not sku: continue
                inventory[sku] = {
                    'fba_stock': int(float(ws2.cell(r, cols.get('FBA库存', 0)).value or 0)),
                    'daily_sales': float(ws2.cell(r, cols.get('30天日均', cols.get('日均销量', 0))).value or 0),
                    'asin': str(ws2.cell(r, cols.get('ASIN', 0)).value or '').strip(),
                }

    # Outlet
    outlet = {}
    if os.path.exists(outlet_json):
        with open(outlet_json, 'r', encoding='utf-8') as f:
            outlet = json.load(f)

    return products, inventory, outlet

# ============================================================
# 费率推算
# ============================================================

def estimate_fees(prod, inv):
    """Auto-calculate all applicable fees for a product."""
    L, W_cm, H, wt_kg = prod['L'], prod['W'], prod['H'], prod['weight_kg']
    wt_g = wt_kg * 1000
    tier, tier_label = classify_size(wt_g, L, W_cm, H)
    vol_cm3 = L * W_cm * H
    stock = inv.get('fba_stock', 0)
    price = prod['price_jpy']
    fba_fee = prod['fba_fee_jpy']
    daily_sales = inv.get('daily_sales', 0)

    # 头程运费
    headway_jpy = wt_kg * 20 * CNY_JPY
    landed_jpy = prod['procurement_jpy'] + headway_jpy

    # 佣金
    referral_pct = 0.15
    referral_jpy = price * referral_pct

    # 月仓储费率（取旺季平均 ≈ (5.676*9 + 10.087*3)/12 ≈ 6.83，简化为标准）
    is_oversize = tier in ('oversize', 'large_oversize')
    base_storage = (5.676 if not is_oversize else 3.278)  # per 1000cm³/month
    storage_per_unit_month = (vol_cm3 / 1000) * base_storage

    # 超龄附加费（使用每1000cm³单价）
    surcharge_per_unit_month = (vol_cm3 / 1000) * (16.762 if not is_oversize else 3.842)

    # 弃置费
    removal_per_unit = removal_fee_jpy(wt_g, tier)

    # 秒杀费
    deal_daily_fee = 150
    deal_variable_pct = 0.01
    deal_variable_cap = 20000

    # Coupon费
    coupon_upfront = 150
    coupon_variable_pct = 0.015

    return {
        'tier': tier, 'tier_label': tier_label,
        'vol_cm3': vol_cm3, 'weight_g': wt_g,
        'landed_jpy': landed_jpy,
        'headway_jpy': headway_jpy,
        'referral_pct': referral_pct, 'referral_jpy': referral_jpy,
        'fba_fee_jpy': fba_fee,
        'storage_per_unit_month': storage_per_unit_month,
        'surcharge_per_unit_month': surcharge_per_unit_month,
        'removal_per_unit': removal_per_unit,
        'deal_daily_fee': deal_daily_fee,
        'deal_variable_pct': deal_variable_pct,
        'deal_variable_cap': deal_variable_cap,
        'coupon_upfront': coupon_upfront,
        'coupon_variable_pct': coupon_variable_pct,
        'daily_sales': daily_sales,
        'stock': stock,
        'price_jpy': price,
        'landed_total': landed_jpy * stock,
    }

# ============================================================
# 已发生成本估算
# ============================================================

def calc_sunk_cost(prod, fees, age_days=365):
    """已发生成本 = 采购+头程 + 入仓到今天的累计仓储费"""
    stock = fees['stock']
    if stock <= 0:
        return 0, 0

    landed = fees['landed_jpy'] * stock

    # 累计仓储费：按天数分段
    storage_per_unit = fees['storage_per_unit_month']  # per month
    surcharge_per_unit = fees['surcharge_per_unit_month']

    months_in_warehouse = max(age_days / 30, 0)
    # 简化：按月估算
    cumulative_storage = (storage_per_unit + surcharge_per_unit) * months_in_warehouse * stock

    return round(landed + cumulative_storage), round(cumulative_storage)

# ============================================================
# 方案计算
# ============================================================

def calc_do_nothing(fees, age_days=365):
    """什么都不做：自然卖6个月 → 剩余弃置"""
    stock = fees['stock']
    if stock <= 0:
        return None

    result = channel_normal_sales_recovery(
        price_jpy=fees['price_jpy'],
        fba_fee_jpy=fees['fba_fee_jpy'],
        inventory=stock,
        daily_velocity=fees['daily_sales'],
        referral_pct=fees['referral_pct'],
        days=180,
    )

    sold = result['units_sold']
    remain = result['units_unsold']

    # 仓储费（用平均库存）
    months = 6
    storage_per = fees['storage_per_unit_month']
    surcharge_per = fees['surcharge_per_unit_month']
    new_storage = calc_storage_cost(
        fees['vol_cm3'], storage_per + surcharge_per, months, stock, remain
    )

    # 剩余弃置
    disposal = fees['removal_per_unit'] * remain

    future_net = result['net_recovery_jpy'] - new_storage - disposal
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': '什么都不做',
        'clearance_price': fees['price_jpy'],
        'est_days': 180,
        'units_sold': sold,
        'promo_fee': 0,
        'ad_fee': 0,
        'new_storage': round(new_storage),
        'disposal_fee': round(disposal),
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }


def calc_outlet(fees, outlet_price, age_days=365):
    """Outlet：以Amazon给定的Outlet价格清货，零促销费，sell-through 85%"""
    stock = fees['stock']
    if stock <= 0 or not outlet_price:
        return None

    result = channel_outlet_recovery(
        price_jpy=fees['price_jpy'],
        fba_fee_jpy=fees['fba_fee_jpy'],
        inventory=stock,
        outlet_price_jpy=outlet_price,
        referral_pct=fees['referral_pct'],
    )

    est_days = 14
    months = est_days / 30
    storage_per = fees['storage_per_unit_month']
    surcharge_per = fees['surcharge_per_unit_month']
    new_storage = calc_storage_cost(
        fees['vol_cm3'], storage_per + surcharge_per, months, stock, result['units_unsold']
    )

    disposal = fees['removal_per_unit'] * result['units_unsold']

    future_net = result['net_recovery_jpy'] - new_storage - disposal
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': f'Outlet (JP{outlet_price:,.0f})',
        'clearance_price': outlet_price,
        'est_days': est_days,
        'units_sold': result['units_sold'],
        'promo_fee': 0,
        'ad_fee': 0,
        'new_storage': round(new_storage),
        'disposal_fee': round(disposal),
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }


def calc_deal(fees, deal_discount=0.20, age_days=365):
    """秒杀：20% off，JP150/天+1%销售额(封顶JP20,000)，sell-through 90%"""
    stock = fees['stock']
    if stock <= 0:
        return None

    result = channel_deal_recovery(
        price_jpy=fees['price_jpy'],
        fba_fee_jpy=fees['fba_fee_jpy'],
        inventory=stock,
        referral_pct=fees['referral_pct'],
        discount_pct=deal_discount,
        deal_days=7,
    )

    est_days = 7
    months = est_days / 30
    storage_per = fees['storage_per_unit_month']
    surcharge_per = fees['surcharge_per_unit_month']
    new_storage = calc_storage_cost(
        fees['vol_cm3'], storage_per + surcharge_per, months, stock, result['units_unsold']
    )

    disposal = fees['removal_per_unit'] * result['units_unsold']

    future_net = result['net_recovery_jpy'] - new_storage - disposal
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': f'Deal秒杀 (JP{result["deal_price_jpy"]:,.0f})',
        'clearance_price': result['deal_price_jpy'],
        'est_days': est_days,
        'units_sold': result['units_sold'],
        'promo_fee': round(result['deal_fee_jpy']),
        'ad_fee': 0,
        'new_storage': round(new_storage),
        'disposal_fee': round(disposal),
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }


def calc_coupon_ads(fees, coupon_discount=0.20, ad_daily=500, ad_days=90, age_days=365):
    """Coupon + 小额广告：折扣20% + 日预算JP500广告引流 + Coupon费"""
    stock = fees['stock']
    if stock <= 0:
        return None

    result = channel_coupon_ads_recovery(
        price_jpy=fees['price_jpy'],
        fba_fee_jpy=fees['fba_fee_jpy'],
        inventory=stock,
        daily_velocity=fees['daily_sales'],
        referral_pct=fees['referral_pct'],
        discount_pct=coupon_discount,
        ad_daily_budget_jpy=ad_daily,
        ad_days=ad_days,
    )

    # 仓储
    months = ad_days / 30
    storage_per = fees['storage_per_unit_month']
    surcharge_per = fees['surcharge_per_unit_month']
    new_storage = calc_storage_cost(
        fees['vol_cm3'], storage_per + surcharge_per, months, stock, result['units_unsold']
    )

    # 剩余弃置
    disposal = fees['removal_per_unit'] * result['units_unsold']

    future_net = result['net_recovery_jpy'] - new_storage - disposal
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': f'Coupon+广告 ({coupon_discount:.0%}off)',
        'clearance_price': result['coupon_price_jpy'],
        'est_days': ad_days,
        'units_sold': result['units_sold'],
        'promo_fee': round(result['coupon_fee_jpy']),
        'ad_fee': round(result['ad_budget_jpy']),
        'new_storage': round(new_storage),
        'disposal_fee': round(disposal),
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }


def calc_liquidation(fees, age_days=365):
    """FBA清货计划：7.5%售价回收 - 11%佣金 - JP50/160件处理费"""
    stock = fees['stock']
    if stock <= 0:
        return None

    is_oversize = fees['tier'] in ('oversize', 'large_oversize')
    result = channel_fba_liquidation_recovery(
        price_jpy=fees['price_jpy'],
        inventory=stock,
        is_oversize=is_oversize,
    )

    future_net = result['net_recovery_jpy']
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': 'FBA清货计划',
        'clearance_price': 0,
        'est_days': 30,
        'units_sold': stock,
        'promo_fee': 0,
        'ad_fee': 0,
        'new_storage': 0,
        'disposal_fee': 0,
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }


def calc_removal(fees, age_days=365):
    """移除销毁"""
    stock = fees['stock']
    if stock <= 0:
        return None

    result = channel_removal_cost(
        inventory=stock,
        weight_grams=fees['weight_g'],
        size_tier=fees['tier'],
    )

    future_net = result['net_recovery_jpy']  # negative = cost
    sunk, _ = calc_sunk_cost(None, fees, age_days)
    total_loss = sunk - future_net

    return {
        'plan': '移除销毁',
        'clearance_price': 0,
        'est_days': 14,
        'units_sold': 0,
        'promo_fee': 0,
        'ad_fee': 0,
        'new_storage': 0,
        'disposal_fee': result['removal_fee_jpy'],
        'future_net': round(future_net),
        'sunk_cost': round(sunk),
        'total_loss': round(total_loss),
    }

# ============================================================
# 主输出
# ============================================================

def print_product_report(prod, inv, fees, outlet_price, age_days):
    stock = fees['stock']
    if stock <= 0:
        return

    # Header
    print(f"\n{'='*140}")
    print(f"  {prod['sku']} | {prod['name'][:60]}")
    print(f"  库存{stock}件 | 售价JP{fees['price_jpy']:,.0f} | 落地成本JP{fees['landed_jpy']:,.0f}/件")
    print(f"  尺寸{prod['L']}×{prod['W']}×{prod['H']}cm | 体积{fees['vol_cm3']:.0f}cm³ | 重量{fees['weight_g']:.0f}g | {fees['tier_label']}")
    print(f"  日销{fees['daily_sales']:.2f}件 | FBA费JP{fees['fba_fee_jpy']:,.0f} | 弃置费JP{fees['removal_per_unit']:,.0f}/件 | 库龄约{age_days}天")

    # Fee assumptions
    print(f"  费率推算: 佣金{fees['referral_pct']:.0%} | 月仓储JP{fees['storage_per_unit_month']:.0f}/件 | 超龄附加JP{fees['surcharge_per_unit_month']:.0f}/件")

    # Run all plans
    plans = []
    plans.append(calc_do_nothing(fees, age_days))
    if outlet_price:
        plans.append(calc_outlet(fees, outlet_price, age_days))
    plans.append(calc_deal(fees, 0.20, age_days))
    plans.append(calc_coupon_ads(fees, 0.20, 500, 90, age_days))
    plans.append(calc_liquidation(fees, age_days))
    plans.append(calc_removal(fees, age_days))

    plans = [p for p in plans if p is not None]

    # Table
    cols = ['plan', 'clearance_price', 'est_days', 'units_sold', 'promo_fee', 'ad_fee',
            'new_storage', 'disposal_fee', 'future_net', 'sunk_cost', 'total_loss']
    headers = ['方案', '清货价', '天数', '售出', '促销费', '广告费', '新增仓储', '弃置费', '未来净回收', '已发生成本', '总亏损']

    # Print simple aligned table
    fmt = "{:<22} {:>8} {:>6} {:>5} {:>10} {:>10} {:>10} {:>10} {:>12} {:>12} {:>12}"
    print(fmt.format(*headers))
    print('-' * 137)

    for p in plans:
        price_str = f"JP{p['clearance_price']:,.0f}" if p['clearance_price'] > 0 else '—'
        print(fmt.format(
            p['plan'], price_str, str(p['est_days']), str(p['units_sold']),
            f"JP{p['promo_fee']:,.0f}" if p['promo_fee'] else '—',
            f"JP{p['ad_fee']:,.0f}" if p['ad_fee'] else '—',
            f"JP{p['new_storage']:,.0f}",
            f"JP{p['disposal_fee']:,.0f}" if p['disposal_fee'] else '—',
            f"JP{p['future_net']:,.0f}",
            f"JP{p['sunk_cost']:,.0f}",
            f"JP{p['total_loss']:,.0f}",
        ))

    # Assumptions
    print(f"\n  假设: Deal秒杀20%off,7天 | Coupon20%off+日广告JP500×90天 | CPC JP115, CVR 3%")
    print(f"  Sell-through: Outlet {SELL_THROUGH_CAPS['outlet_deal']:.0%} | Deal {SELL_THROUGH_CAPS['lightning_deal']:.0%} | Coupon {SELL_THROUGH_CAPS['coupon_discount']:.0%} | 剩余按弃置处理")


def main():
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    products, inventory, outlet = load_data(data_dir)

    print(f"产品: {len(products)} | 库存记录: {len(inventory)} | Outlet: {len(outlet)}")

    # Age assumption: 365 days unless we have data
    AGE_DAYS = 365

    for sku, prod in products.items():
        # Match inventory
        inv = inventory.get(sku, inventory.get(sku.replace('-JP', ''), {}))
        if not inv.get('fba_stock', 0):
            continue  # skip if no stock data

        fees = estimate_fees(prod, inv)
        outlet_price = outlet.get(sku, outlet.get(sku.replace('-JP', ''), None))

        print_product_report(prod, inv, fees, outlet_price, AGE_DAYS)


if __name__ == '__main__':
    main()

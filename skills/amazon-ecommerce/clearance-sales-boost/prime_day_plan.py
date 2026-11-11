#!/usr/bin/env python3
"""Prime Day 提价保本方案 — 算每个产品的保本价和Prime折扣价"""
import openpyxl, csv, io, sys, os, csv as csv_m, re
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Load
prod_wb = openpyxl.load_workbook('data/日本产品信息.xlsx', data_only=True)
prod_ws = prod_wb[prod_wb.sheetnames[0]]

# Load eligibility
wb = openpyxl.load_workbook('data/日本补货建议-Asin-20260630.xlsx', data_only=True)
ws = wb[wb.sheetnames[0]]
col_i = {}
for r in range(2, ws.max_row + 1):
    sku = str(ws.cell(r,10).value or '').strip()
    val = str(ws.cell(r,9).value or '').strip()
    if sku: col_i[sku] = val

def get_tag(sku):
    if sku in col_i: return col_i[sku]
    clean = sku.upper().replace('-JP1','').replace('-JP','')
    if clean in col_i: return col_i[clean]
    base = re.sub(r'[^A-Z0-9]', '', sku.upper())
    base_no = base.replace('JP', '')
    for k, v in col_i.items():
        k_clean = re.sub(r'[^A-Z0-9]', '', k.upper())
        if k_clean == base or k_clean == base_no:
            return v
    return '无'

inventory = {}
with open('data/日本库龄.csv', 'r', encoding='utf-8-sig') as f:
    for row in csv_m.DictReader(f):
        sku = row.get('sku','').strip()
        if not sku: continue
        inventory[sku] = {
            'stock': int(float(row.get('available',0) or 0)),
            'daily': float(row.get('配送商品数量（过去 30 天）',0) or 0) / 30.0,
            'asin': row.get('asin','').strip(),
            'price_jpy': float(row.get('您的价格',0) or 0),
            'sold_30d': int(float(row.get('配送商品数量（过去 30 天）',0) or 0)),
        }

print('=' * 130)
print('  Prime Day 提价保本方案 — 大促后剩余走清货')
print('  公式: 保本价 = (落地成本 + FBA配送费) / 0.85')
print('  Prime专享折扣 20%off → 折扣价 = 保本价 × 0.80')
print('=' * 130)

results = []
for r in range(2, prod_ws.max_row + 1):
    sku = str(prod_ws.cell(r,1).value or '').strip()
    if not sku: continue
    name = str(prod_ws.cell(r,2).value or '')
    price = float(prod_ws.cell(r,4).value or 0)
    cost = float(prod_ws.cell(r,5).value or 0)
    fba = float(prod_ws.cell(r,10).value or 0)

    inv = inventory.get(sku, {})
    stock = inv.get('stock', 0)
    if stock <= 0: continue
    cur_price = inv.get('price_jpy', 0) or price
    vel = inv.get('daily', 0)
    asin = inv.get('asin', '?')
    tag = get_tag(sku)

    # 保本价: revenue × 0.85 - fba - cost = 0
    breakeven = (cost + fba) / 0.85

    # Prime 专享折扣 20% off (免费)
    prime_discount_price = breakeven * 0.80
    # 折扣后利润: prime价 × 0.85 - fba - cost
    prime_net_per_unit = prime_discount_price * 0.85 - fba - cost

    # 如果把保本价设为原价(做参考价), 再挂20% Coupon
    coupon_price = breakeven * 0.80

    # 当前售价 vs 保本价
    gap = breakeven - cur_price

    results.append({
        'sku': sku, 'asin': asin, 'name': name[:40],
        'stock': stock, 'cost': cost, 'fba': fba,
        'cur_price': cur_price, 'vel': vel, 'tag': tag,
        'breakeven': breakeven,
        'prime_discount': prime_discount_price,
        'prime_net': prime_net_per_unit,
        'gap': gap,
    })

# Sort by inventory value desc
results.sort(key=lambda x: x['cost'] * x['stock'], reverse=True)

# Separate by recommendation
need_raise = [r for r in results if r['gap'] > 0]     # 需要提价
already_high = [r for r in results if r['gap'] <= 0]   # 已经高于保本价

print(f'\n### 需要提价 ({len(need_raise)}个) — 当前售价低于保本价 ###')
print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"FBA费":>6} {"保本价":>8} {"当前价":>8} {"提价额":>8} {"Prime20%off":>10} {"折扣后利润":>10} {"日销":>5} {"资格"}')
print(f'  {"-"*125}')
for r in need_raise[:30]:
    tag_str = {'奥特莱斯': 'Outlet', 'BD': 'Deal', '无': ''}.get(r['tag'], r['tag'])
    print(f'  {r["sku"]:<14} {r["stock"]:>5} JP{r["cost"]:>5,.0f} JP{r["fba"]:>4,.0f} JP{r["breakeven"]:>7,.0f} JP{r["cur_price"]:>7,.0f} +JP{abs(r["gap"]):>6,.0f} JP{r["prime_discount"]:>9,.0f} JP{r["prime_net"]:>9,.0f} {r["vel"]:>4.1f}  {tag_str}')

if len(need_raise) > 30:
    print(f'  ... 还有 {len(need_raise)-30} 个产品')

print(f'\n### 已高于保本价 ({len(already_high)}个) — 可以直接报Prime折扣 ###')
print(f'  {"SKU":<14} {"库存":>5} {"成本":>7} {"FBA费":>6} {"保本价":>8} {"当前价":>8} {"Prime20%off":>10} {"折扣后利润":>10} {"日销":>5} {"资格"}')
print(f'  {"-"*115}')
for r in already_high[:15]:
    tag_str = {'奥特莱斯': 'Outlet', 'BD': 'Deal', '无': ''}.get(r['tag'], r['tag'])
    print(f'  {r["sku"]:<14} {r["stock"]:>5} JP{r["cost"]:>5,.0f} JP{r["fba"]:>4,.0f} JP{r["breakeven"]:>7,.0f} JP{r["cur_price"]:>7,.0f} JP{r["prime_discount"]:>9,.0f} JP{r["prime_net"]:>9,.0f} {r["vel"]:>4.1f}  {tag_str}')

# Summary
total_stock = sum(r['stock'] for r in results)
total_value = sum(r['cost'] * r['stock'] for r in results)
print(f'\n{"="*130}')
print(f'  总产品 {len(results)}个 | 总库存 {total_stock}件 | 总成本 JP{total_value:,.0f}')
print(f'  需提价: {len(need_raise)}个 | 已高于保本价: {len(already_high)}个')

# Prime Day execution plan
print(f'\n  ═══════════════════════════════════════════════')
print(f'  执行计划:')
print(f'  ═══════════════════════════════════════════════')
print(f'  1. {len(need_raise)}个产品 提价到保本价（注意: Amazon可能限制单次提价幅度）')
print(f'  2. 报名 Prime 专享折扣 (免费, 最小20% off)')
print(f'  3. 有 Deal 资格的产品 额外报 Lightning Deal')
print(f'  4. Prime Day 后, 剩余库存按 清货计划 执行')
print(f'')
print(f'  ⚠ 注意:')
print(f'  - Amazon 对短期内大幅提价有限制, 建议分多次小幅提')
print(f'  - Prime 专享折扣要求商品评分>=3.5 或 无评分')
print(f'  - 如果提不了价, 按当前价报 Prime折扣 也可以（亏一点但比清货好）')

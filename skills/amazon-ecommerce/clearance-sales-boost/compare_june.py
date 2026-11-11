#!/usr/bin/env python3
"""Compare report estimates vs June actual data"""
import openpyxl, csv as csv_m, sys, io, re
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# June data (USD, MSKU)
wb6 = openpyxl.load_workbook('data/订单利润-ASIN-2026-06-01~2026-06-30-930884301065564160.xlsx', data_only=True)
ws6 = wb6[wb6.sheetnames[0]]
june = {}
for r in range(3, ws6.max_row+1):
    asin = str(ws6.cell(r,1).value or '').strip()
    sku = str(ws6.cell(r,6).value or '').strip()
    if not sku and not asin: continue
    def fv(c):
        v = ws6.cell(r,c).value
        if v is None: return 0
        try: return float(str(v).replace('%','').replace('$','').replace(',',''))
        except: return 0
    june[sku] = {
        'asin': asin, 'units': int(fv(17)), 'revenue': fv(23),
        'profit': fv(13), 'storage': fv(41), 'commission': fv(36),
        'fba': fv(39), 'ad': fv(43)+fv(44),
        'procurement': fv(49), 'freight': fv(51),
    }

# Product + inventory
prod_wb = openpyxl.load_workbook('data/日本产品信息.xlsx', data_only=True)
ws = prod_wb[prod_wb.sheetnames[0]]
products = {}
for r in range(2, ws.max_row+1):
    sku = str(ws.cell(r,1).value or '').strip()
    if sku: products[sku] = str(ws.cell(r,1).value or '').strip()

inventory = {}
with open('data/日本库龄.csv', 'r', encoding='utf-8-sig') as f:
    for row in csv_m.DictReader(f):
        sku = row.get('sku','').strip()
        if sku: inventory[sku] = int(float(row.get('available',0) or 0))

def match_june(j_sku):
    if j_sku in products: return j_sku
    for ps in products:
        base = ps.replace('-JP1','').replace('-JP','')
        if j_sku == base: return ps
    for ps in products:
        if j_sku in ps: return ps
    return None

JPY = 145

ju = 0; js = 0; jp = 0
csv_total_est = 0
over = 0; under = 0

print('SKU            库存  6月销量  6月仓储(USD)  6月利润(USD)  CSV日销  实际日销  偏差')
print('-' * 90)
for j_sku, jd in sorted(june.items(), key=lambda x: -x[1]['units']):
    ps = match_june(j_sku)
    if not ps: continue
    stock = inventory.get(ps, 0)

    csv_daily = 0.0
    with open('data/日本库龄.csv', 'r', encoding='utf-8-sig') as f:
        for row in csv_m.DictReader(f):
            if row.get('sku','').strip() == ps:
                csv_daily = float(row.get('配送商品数量（过去 30 天）',0) or 0) / 30.0
                break

    actual_daily = jd['units'] / 30.0
    csv_est_30d = csv_daily * 30
    delta = jd['units'] - csv_est_30d
    csv_total_est += csv_est_30d
    ju += jd['units']; js += abs(jd['storage']); jp += jd['profit']
    if delta > 1: over += 1
    elif delta < -1: under += 1

    mark = ''
    if delta > 10: mark = ' << 远超预估'
    elif delta < -10: mark = ' >> 远低预估'
    print(f'{ps:<14} {stock:>4} {jd["units"]:>6}  ${abs(jd["storage"]):>9,.0f}  ${jd["profit"]:>10,.0f}  {csv_daily:>6.1f}  {actual_daily:>6.1f}  {delta:+.0f}{mark}')

print(f'\n6月总计: {ju}件  仓储${js:,.0f}(JP{int(js*JPY):,})  利润${jp:,.0f}(JP{int(jp*JPY):,})')
print(f'CSV日销预估30天总量: {csv_total_est:.0f}件  实际: {ju}件  偏差: {ju-csv_total_est:+.0f}')
print(f'高估(实际>预估): {over}个  低估(实际<预估): {under}个')

# May comparison
may_wb = openpyxl.load_workbook('data/日本5月利润统计-MSKU-930861286685556736.xlsx', data_only=True)
may_ws = may_wb[may_wb.sheetnames[0]]
mh = [str(may_ws.cell(2,c).value or '') for c in range(1, may_ws.max_column+1)]
mc = {h: i+1 for i, h in enumerate(mh)}
def mv(r, k):
    v = may_ws.cell(r, mc[k]).value
    if v is None: return 0
    try: return float(str(v).replace('%','').replace(',',''))
    except: return 0
mu = 0; ms = 0; mp = 0
for r in range(3, may_ws.max_row+1):
    mu += int(mv(r, '销量')); ms += abs(mv(r, 'FBA仓储费')); mp += mv(r, '毛利润')

print(f'\n5月: {mu}件  仓储JP{int(ms):,}  利润JP{int(mp):,}')
print(f'6月: {ju}件  仓储JP{int(js*JPY):,}  利润JP{int(jp*JPY):,}')
print(f'环比: 销量 {ju-mu:+d}件  仓储 {int(js*JPY-ms):+,}  利润 {int(jp*JPY-mp):+,}')

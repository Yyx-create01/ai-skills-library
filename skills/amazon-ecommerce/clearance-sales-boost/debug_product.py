"""Debug a specific product's grade assignment"""
import openpyxl, csv as csv_m, sys, io
sys.path.insert(0, '.')
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from product_config import channel_fba_liquidation_recovery

prod_wb = openpyxl.load_workbook('data/日本产品信息.xlsx', data_only=True)
ws = prod_wb[prod_wb.sheetnames[0]]
inv_data={}
with open('data/日本库龄.csv','r',encoding='utf-8-sig') as f:
    for row in csv_m.DictReader(f):
        inv_data[row.get('sku','').strip()] = row

for r in range(2, ws.max_row+1):
    sku = str(ws.cell(r,1).value or '').strip()
    if sku != 'HX1965-JP': continue
    name = str(ws.cell(r,2).value or '')
    pj=float(ws.cell(r,4).value); fj=float(ws.cell(r,10).value)
    wt=float(ws.cell(r,9).value or 0.2)
    L=float(ws.cell(r,6).value);W=float(ws.cell(r,7).value);H=float(ws.cell(r,8).value)
    vol=L*W*H
    row_data = inv_data.get(sku, {})
    stock = int(float(row_data.get('available',0) or 0))
    daily = float(row_data.get('配送商品数量（过去 30 天）',0) or 0)/30
    age365 = int(float(row_data.get('库龄 365 天以上',0) or 0))
    monthly_stg = (vol/1000)*(5.676+16.762)*stock
    liq = channel_fba_liquidation_recovery(pj, stock, False)

    print(f'{sku} {name}')
    print(f'  库存: {stock}件  售价: JP{pj:,.0f}  FBA费: JP{fj:,.0f}  日销: {daily:.2f}')
    print(f'  365+天龄: {age365}件  月仓储: JP{monthly_stg:,.0f}')
    print(f'  FBA清货回收: JP{liq["net_recovery_jpy"]:,.0f}')
    print()

    # Check conditions
    print('=== 分级判断 ===')
    print(f'E级(stock<=5)? {stock<=5} ✗')
    print()

    cp35 = pj*0.65*0.85 - fj
    need35 = (liq['net_recovery_jpy'] + monthly_stg*2) / cp35 if cp35>0 else float('inf')
    pct35 = need35/stock*100 if stock>0 else 999
    print(f'C级条件(试降价):')
    print(f'  35%off回款>0: JP{cp35:,.0f} > 0? {cp35>0}')
    print(f'  需售<25%库存: {pct35:.0f}% < 25%? {pct35<25}')
    print(f'  库存<=50: {stock}<=50? {stock<=50}')
    print(f'  结果: {"C级" if cp35>0 and pct35<25 and stock<=50 else "D级"}')

    cp50 = pj*0.50*0.85 - fj
    need50 = (liq['net_recovery_jpy'] + monthly_stg*2) / cp50 if cp50>0 else float('inf')
    pct50 = need50/stock*100 if stock>0 else 999
    print()
    print(f'C级备选(深度降价):')
    print(f'  50%off回款>0: JP{cp50:,.0f} > 0? {cp50>0}')
    print(f'  需售<40%库存: {pct50:.0f}% < 40%? {pct50<40}')
    print(f'  库存<=30: {stock}<=30? {stock<=30}')
    print(f'  结果: {"C级" if cp50>0 and pct50<40 and stock<=30 else "D级"}')

    print()
    print(f'D级条件(仓储>清货): JP{monthly_stg:,.0f} > JP{abs(liq["net_recovery_jpy"]):,.0f}? {monthly_stg > abs(liq["net_recovery_jpy"])}')

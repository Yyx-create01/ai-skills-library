"""TICONN vs HAISSTRONICA 铲型端子 Listing 横向对比"""
import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# TICONN data from VOC analysis
ticonn = {
    'asin': 'B08BZ972B5',
    'title': 'TICONN 100 Pcs Nylon Spade Quick Disconnect Connectors Kit, Electrical Insulated Terminals, Male and Female Spade Wire Crimp Terminal Assortment Kit',
    'price': '?', 'rating': '3.29', 'reviews': '11,203',
    'bullets': [
        '[PREMIUM QUALITY]: Thick brass ensures strong secure crimping every time',
        '[DURABILITY]: Thick tinned brass resists corrosion to hold wire tight',
        '[COLOR and SIZE]: Red AWG 22-16, Blue AWG 16-14, Yellow AWG 12-10',
        '[WIDE APPLICATIONS]: Perfect for house and automobile applications',
        '[QUALITY COMMITMENT]: We stand behind quality, contact us if not satisfied',
    ]
}

# HAISSTRONICA data from Feishu
hais = {
    'asin': 'B07RT4RSGJ',
    'title': 'Haisstronica 260PCS Heat Shrink Spade Connectors - Quick Disconnect Female & Male Spade Terminals for Watercraft, Electronics & Automotive',
    'price': '$24.99', 'rating': '4.7', 'reviews': '2,353',
    'bsr': '#1,819 (#4 in Spade Terminals)',
    'has_aplus': True, 'images': 8,
    'bullets': [
        'Heat Shrink Spade Connectors: Male & Female Red 100pcs, Blue 100pcs, Yellow 60pcs. AWG22-16, AWG16-14, AWG12-10',
        'Long Lasting Construction: Red copper joints are impact resistant, will not bend and loosen. Work on cars, boats, motorcycles, RC cars or anything requiring waterproof connection',
        '3:1 Heat Shrink Tubing: Premium polyethylene, will not break during crimping. Corrosion resistant, won\'t soften and come apart under heat',
        'Years of Reliable Service: After heating, hot melt glue penetrates and wraps wires for indestructible waterproof connection',
        'Safe to use: Comply with all electrical standards. PVC insulation, flame retardant design ensures safety',
    ]
}

print('='*70)
print('铲型端子 Listing 横向对比: TICONN vs HAISSTRONICA')
print('='*70)

print('\n--- 基础指标 ---')
print(f'{"":20} {"TICONN":30} {"HAISSTRONICA":30}')
print(f'{"ASIN":20} {ticonn["asin"]:30} {hais["asin"]:30}')
print(f'{"评分":20} {ticonn["rating"]+"★":30} {hais["rating"]+"★":30}')
print(f'{"评论数":20} {ticonn["reviews"]:30} {hais["reviews"]:30}')
print(f'{"价格":20} {ticonn["price"]:30} {hais["price"]:30}')
print(f'{"BSR":20} {"N/A":30} {hais["bsr"]:30}')
print(f'{"A+":20} {"无":30} {"有(1页)":30}')
print(f'{"图片数":20} {"?":30} {str(hais["images"]):30}')

print('\n--- 标题结构对比 ---')
print(f'TICONN:       {ticonn["title"][:90]}')
print(f'HAISSTRONICA: {hais["title"][:90]}')
print()
print('差异:')
print('  TICONN: 强调 "Nylon" (非热缩) + "Quick Disconnect" + "Assortment Kit"')
print('  HAISSTRONICA: 强调 "Heat Shrink" + "Quick Disconnect" + 场景词(Watercraft/Electronics/Automotive)')

print('\n--- 五点策略对比 ---')
for i in range(5):
    print(f'\nBullet {i+1}:')
    print(f'  TIC: {ticonn["bullets"][i][:120]}')
    print(f'  HAI: {hais["bullets"][i][:120]}')

print('\n--- 关键词策略差异 ---')
ticonn_words = set()
hais_words = set()
for b in ticonn['bullets']:
    for w in b.lower().replace('[','').replace(']','').replace(',','').split():
        if len(w)>3: ticonn_words.add(w)
for b in hais['bullets']:
    for w in b.lower().replace('[','').replace(']','').replace(',','').split():
        if len(w)>3: hais_words.add(w)

hais_only = hais_words - ticonn_words
ticonn_only = ticonn_words - hais_words
print(f'HAISSTRONICA 独有词: {sorted(hais_only)[:15]}')
print(f'TICONN 独有词: {sorted(ticonn_only)[:15]}')

print('\n--- VOC 对齐分析 ---')
print('基于 TICONN 367条VOC分析的关键发现:')
print('  1. TICONN用户抱怨 thin(30次) — HAISSTRONICA Bullet2明确写 "red copper joints, impact resistant"')
print('  2. TICONN用户抱怨不是热缩 — HAISSTRONICA标题就写 "Heat Shrink", Bullet3详述3:1热缩管')
print('  3. TICONN用户抱怨拔不开 — 两者都写Quick Disconnect, 但HAISSTRONICA Bullet2说 "will not bend and loosen"')
print('  4. TICONN用户抱怨 rust(9次) — HAISSTRONICA Bullet3说 "corrosion resistant"')
print('  5. TICONN用户场景集中在汽车DIY — HAISSTRONICA标题覆盖 "Watercraft, Electronics & Automotive"')
print()
print('结论: HAISSTRONICA的五点策略直接回应了TICONN VOC中暴露的核心痛点。')
print('TICONN如果有热缩版, 可以借鉴HAISSTRONICA的五点结构。')

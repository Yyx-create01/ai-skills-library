#!/usr/bin/env python3
"""
Autonomous ASIN Analysis v2 - Minimizes manual confirmation by leveraging
ALL available signals: Amazon's own classification, campaign context,
seed ASIN performance, multi-campaign patterns, and conversion data.
"""
import csv
import json
import sys
import io
from collections import defaultdict

from product_config import PRODUCT, DATA_ASIN_CSV
from fetch_asin_metadata import get_asin_metadata

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Aliases for convenience — all competitor detection now driven by PRODUCT config
STOP_LOSS = PRODUCT['stop_loss']
ACOS_RED = PRODUCT['margin']
ACOS_YELLOW = ACOS_RED * 1.5  # 1.5x margin as yellow line
BASE_PRICE = PRODUCT['price']
PRICE_DEVIATION = 0.40

# Dynamic keyword sets from PRODUCT config
PRODUCT_KEYWORDS = [kw.lower() for kw in PRODUCT['product_keywords']]
CATEGORY_KEYWORDS = [kw.lower() for kw in PRODUCT['category_keywords']]
ALWAYS_NEGATE_WORDS = [kw.lower() for kw in PRODUCT['always_negate_words']]
ACCESSORY_WORDS = [kw.lower() for kw in PRODUCT['accessory_words']]
SPEC_INDICATORS = [kw.lower() for kw in PRODUCT['spec_indicators']]
USE_SCENARIOS = [kw.lower() for kw in PRODUCT['use_scenarios']]
TARGET_CATEGORIES = [kw.lower() for kw in PRODUCT['target_categories']]


def load_competitor_whitelist():
    try:
        with open('competitor_whitelist.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
        return (set(data.get('direct_competitors', [])),
                set(data.get('complementary_products', [])))
    except (FileNotFoundError, json.JSONDecodeError):
        return set(), set()


def evaluate_competitor_4d(title, price, bullets, category_path):
    """4-dimension competitor evaluation.

    Dimensions:
      1. 功能替代性: Can this ASIN functionally replace our product?
      2. 价格区间: Within ±30% price range → competing for same budget.
      3. 使用场景: Same target user / same problem?
      4. 类目节点: Same or adjacent Amazon category?

    Returns (score: int 0-6, dimension_details: dict, short_title: str)
      Score 5-6: 直接竞品   Score 3-4: 疑似竞品   Score 0-2: 非竞品
    """
    title_lower = title.lower()
    bullets_text = ' '.join(bullets).lower() if bullets else ''
    title_words = title.split()
    short_title = ' '.join(title_words[:10])
    details = {}

    # --- Dimension 1: 功能替代性 (0-3 points) ---
    # Core product: heat shrink wire connectors (butt, ring, spade, fork terminals)
    # Signals: connector types mentioned, heat shrink/waterproof, kit/assortment
    func_score = 0
    func_signals = []

    # 1a. Connector type words in title (butt, ring, spade, fork, terminal, connector, crimp)
    connector_words = ['butt', 'ring', 'spade', 'fork', 'terminal', 'connector', 'crimp', 'splice', 'lug']
    matched_connectors = [w for w in connector_words if w in title_lower]
    if len(matched_connectors) >= 2:
        func_score += 1
        func_signals.append(f'含{len(matched_connectors)}种端子词: {", ".join(matched_connectors[:4])}')
    elif len(matched_connectors) == 1:
        func_score += 0.5
        func_signals.append(f'含1种端子词: {matched_connectors[0]}')

    # 1b. Protection/sealing method (heat shrink, waterproof, insulated)
    protection_words = ['heat shrink', 'waterproof', 'insulated', 'shrink', 'seal', 'marine grade']
    has_protection = any(w in title_lower for w in protection_words)
    if has_protection:
        func_score += 1
        func_signals.append('含防护特征(热缩/防水/绝缘)')

    # 1c. Kit/assortment/variety pack (our product is a multi-piece kit)
    kit_words = ['kit', 'set', 'assortment', 'variety', 'piece', 'pcs', 'pack']
    is_kit = any(w in title_lower for w in kit_words)
    if is_kit:
        func_score += 0.5
        func_signals.append('含套件/混装特征')

    # 1d. Non-connector product check (tools, raw materials, unrelated)
    tool_words = ['crimping tool', 'crimper', 'wire stripper', 'cutter', 'plier',
                  'hammer crimper', 'hydraulic crimper', 'lug crimper']
    has_tool = any(w in title_lower for w in tool_words)
    raw_material = any(w in title_lower for w in ['bare copper', 'copper tubing', 'solder wire', 'flux'])
    is_only_tool = has_tool and len(matched_connectors) == 0
    is_only_material = raw_material and len(matched_connectors) == 0

    if is_only_tool:
        func_score = max(0, func_score - 2)
        func_signals.append('🚫 纯工具类产品')
    if is_only_material:
        func_score = max(0, func_score - 2)
        func_signals.append('🚫 纯材料类产品')

    details['功能替代性'] = f'{func_score}/3 ({"; ".join(func_signals)})' if func_signals else f'{func_score}/3'

    # --- Dimension 2: 价格区间 (0-1 point) ---
    price_score = 0
    price_range_low = BASE_PRICE * 0.70
    price_range_high = BASE_PRICE * 1.30
    if price is not None and price_range_low <= price <= price_range_high:
        price_score = 1
        details['价格区间'] = f'1/1 (${price:.2f}在${price_range_low:.0f}-${price_range_high:.0f}范围内)'
    elif price is not None:
        details['价格区间'] = f'0/1 (${price:.2f}偏离${BASE_PRICE:.0f}±30%)'
    else:
        details['价格区间'] = '0/1 (价格不可获取)'

    # --- Dimension 3: 使用场景 (0-1 point) ---
    scenario_score = 0
    matched_scenarios = [s for s in USE_SCENARIOS if s in title_lower or s in bullets_text]
    if matched_scenarios:
        scenario_score = 1
        details['使用场景'] = f'1/1 (标题/五点匹配: {", ".join(matched_scenarios[:3])})'
    else:
        details['使用场景'] = '0/1 (标题/五点未匹配目标场景)'

    # --- Dimension 4: 类目节点 (0-1 point) ---
    category_score = 0
    if category_path:
        cat_lower = category_path.lower()
        # Check if in same target category or adjacent connector/terminal categories
        target_match = any(p in cat_lower for p in TARGET_CATEGORIES)
        adjacent_match = any(kw in cat_lower for kw in CATEGORY_KEYWORDS[:6])  # terminal, connector, crimp, etc.
        if target_match:
            category_score = 1
            details['类目节点'] = '1/1 (相同目标类目)'
        elif adjacent_match:
            category_score = 0.5
            details['类目节点'] = '0.5/1 (相邻类目)'
        else:
            details['类目节点'] = '0/1 (类目不匹配)'
    else:
        details['类目节点'] = '0/1 (无类目数据)'

    total_score = func_score + price_score + scenario_score + category_score
    return round(total_score, 1), details, short_title


def apply_competitor_verification(asin, total_spend, total_orders, total_sales,
                                  total_clicks, num_ad_groups, campaign_signals,
                                  has_tonglei=False):
    """Fetch product metadata and apply Layer 3/4 when data signals warrant it.
    Trigger: spend >= STOP_LOSS OR orders > 0. Conversion proves relevance.
    Returns (label, recommendation, reasoning, category, confidence) or None."""
    # Trigger: spend crosses stop-loss OR has any conversions
    if total_spend < STOP_LOSS and total_orders == 0:
        return None  # Low spend, no orders — not enough signal to justify fetch

    # Compute ACoS and CPA for disposition decisions
    acos = (total_spend / total_sales) if total_sales > 0 else float('inf')
    cpa = (total_spend / total_orders) if total_orders > 0 else float('inf')
    profit_per_order = PRODUCT['price'] * PRODUCT['margin']  # $18.76
    spend_ratio = total_spend / STOP_LOSS if STOP_LOSS > 0 else float('inf')  # multiples of stop loss

    # Load whitelist
    direct_competitors, complementary = load_competitor_whitelist()

    # Layer 1: Whitelist check
    if asin in direct_competitors:
        return ('✅ 保留', '白名单直接竞品，保留投放',
                f'ASIN {asin} 在白名单中，确认为直接竞品。',
                '直接竞品（白名单）', campaign_signals, 'HIGH')
    if asin in complementary:
        return ('✅ 保留', '白名单互补品，保留投放',
                f'ASIN {asin} 在白名单中，确认为互补产品。',
                '互补品（白名单）', campaign_signals, 'HIGH')

    # Fetch product metadata
    metadata = get_asin_metadata(asin)
    if not metadata or metadata.get('fetch_failed'):
        return ('👀 观察', '产品页获取失败，暂观察',
                f'ASIN {asin} 花费${total_spend:.2f}触发验证但无法获取产品页数据。',
                '验证失败', campaign_signals, 'LOW')

    title = metadata.get('title', '')
    title_lower = title.lower()
    category_path = metadata.get('category_path', '')
    price = metadata.get('price')
    bullets = metadata.get('bullet_points', [])

    if not title:
        return ('👀 观察', '产品页解析失败，暂观察',
                f'ASIN {asin} 产品页获取成功但无法解析标题。',
                '验证失败', campaign_signals, 'LOW')

    # 4-Dimension competitor evaluation
    score, details, short_title = evaluate_competitor_4d(title, price, bullets, category_path)

    # Build category display: score + dimension breakdown
    dim_summary = ' | '.join(f'{k}: {v}' for k, v in details.items())
    category_display = f'竞品评分 {score}/6\n{short_title}...'
    reasoning_detail = (f'ASIN {asin} 花费${total_spend:.2f}({spend_ratio:.1f}x止损)，{total_orders}单'
                       f'，ACoS={acos*100:.1f}%，CPA=${cpa:.2f}，标题: "{title[:80]}"。{dim_summary}。')

    # Decision matrix based on 4D score
    if score >= 5:
        # Strong competitor — ACoS + CPA + spend determine action
        if total_orders > 0:
            cpa_ok = cpa <= profit_per_order  # each sale is profitable
            spend_ok = spend_ratio <= 3       # not wildly overspending
            if acos <= ACOS_RED and cpa_ok and spend_ok:
                return ('✅ 保留', '直接竞品，ACoS+CPA+花费健康',
                        f'{reasoning_detail} 判定: 直接竞品，ACoS={acos*100:.1f}%健康，CPA=${cpa:.2f}≤毛利${profit_per_order:.2f}，花费{spend_ratio:.1f}x止损，保留投放。',
                        f'直接竞品 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            elif acos <= ACOS_RED and cpa_ok and not spend_ok:
                return ('👀 降价观察', '直接竞品，花费过高',
                        f'{reasoning_detail} 判定: 直接竞品ACoS+CPA健康但花费{spend_ratio:.1f}x止损线过高，建议降bid控制花费。',
                        f'直接竞品 花费过高 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            elif acos <= ACOS_RED and not cpa_ok:
                return ('👀 降价观察', '直接竞品，ACoS健康但CPA超标',
                        f'{reasoning_detail} 判定: 直接竞品ACoS={acos*100:.1f}%健康但CPA=${cpa:.2f}>毛利${profit_per_order:.2f}，每单都在亏，降bid。',
                        f'直接竞品 CPA超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            elif acos <= ACOS_YELLOW:
                return ('👀 降价观察', '直接竞品，ACoS偏高，降bid',
                        f'{reasoning_detail} 判定: 直接竞品，ACoS={acos*100:.1f}%偏高/CPA=${cpa:.2f}，降bid即可。',
                        f'直接竞品 ACoS偏高 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            else:
                return ('👀 降价观察', '直接竞品，ACoS严重超标',
                        f'{reasoning_detail} 判定: 直接竞品但ACoS={acos*100:.1f}%严重超标/CPA=${cpa:.2f}，大幅降bid。',
                        f'直接竞品 ACoS严重超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'MEDIUM')
        else:
            # Strong competitor, no orders — if we can't convert after significant spend, cut loss
            if total_spend >= STOP_LOSS:
                return ('🔴 建议精准否定', '直接竞品但零转化超止损线',
                        f'{reasoning_detail} 判定: 直接竞品但{total_orders}单零转化，花费${total_spend:.2f}超止损线${STOP_LOSS:.2f}，产品力/价格劣势明显，建议精准否定止损。',
                        f'直接竞品 零转化 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')

    elif score >= 3:
        # Suspected competitor — CPA-primary decision
        if total_orders > 0:
            cpa_ok = cpa <= profit_per_order
            if cpa_ok:
                # CPA ≤ profit: each sale profitable, keep regardless of ACoS
                return ('✅ 保留', '疑似竞品，CPA健康(≤毛利)',
                        f'{reasoning_detail} 判定: 疑似竞品，CPA=${cpa:.2f}≤毛利${profit_per_order:.2f}，每单都赚钱，保留投放。',
                        f'疑似竞品 CPA健康 (评分{score}/6)\n{short_title}...', campaign_signals, 'MEDIUM')
            elif acos > ACOS_YELLOW:
                # CPA > profit AND ACoS远超红线 → negate
                return ('🔴 建议精准否定', '疑似竞品，CPA+ACoS双超标',
                        f'{reasoning_detail} 判定: 疑似竞品，CPA=${cpa:.2f}>毛利${profit_per_order:.2f}且ACoS={acos*100:.1f}%远超黄线{ACOS_YELLOW*100:.0f}%，建议精准否定止损。',
                        f'疑似竞品 CPA+ACoS双超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            else:
                # CPA > profit but ACoS between RED-YELLOW → bid down
                return ('👀 降价观察', '疑似竞品，CPA超标但ACoS可接受',
                        f'{reasoning_detail} 判定: 疑似竞品，CPA=${cpa:.2f}>毛利${profit_per_order:.2f}但ACoS={acos*100:.1f}%未超黄线，建议降bid观察。',
                        f'疑似竞品 CPA超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'MEDIUM')
        else:
            # total_orders == 0 and total_spend >= STOP_LOSS (guaranteed by entry guard)
            return ('🔴 建议精准否定', '疑似竞品但零转化超止损线',
                    f'{reasoning_detail} 判定: 疑似竞品但{total_orders}单零转化，花费${total_spend:.2f}超止损线${STOP_LOSS:.2f}，建议精准否定止损。',
                    f'疑似竞品 零转化 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')

    else:
        # Score 0-2: Non-competitor — same CPA-primary logic
        if total_orders > 0:
            cpa_ok = cpa <= profit_per_order
            if cpa_ok:
                # CPA ≤ profit: keep the cross-sale
                return ('✅ 保留', '非竞品交叉销售，CPA健康(≤毛利)',
                        f'{reasoning_detail} 判定: 非竞品，CPA=${cpa:.2f}≤毛利${profit_per_order:.2f}，交叉销售每单都赚钱，保留投放。',
                        f'非竞品 交叉销售 CPA健康 (评分{score}/6)\n{short_title}...', campaign_signals, 'MEDIUM')
            elif acos > ACOS_YELLOW:
                # CPA > profit AND ACoS远超红线 → negate
                return ('🔴 建议精准否定', '非竞品交叉销售，CPA+ACoS双超标',
                        f'{reasoning_detail} 判定: 非竞品，CPA=${cpa:.2f}>毛利${profit_per_order:.2f}且ACoS={acos*100:.1f}%远超黄线{ACOS_YELLOW*100:.0f}%，建议精准否定止损。',
                        f'非竞品 CPA+ACoS双超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')
            else:
                # CPA > profit but ACoS between RED-YELLOW → bid down
                return ('👀 降价观察', '非竞品交叉销售，CPA超标但ACoS可接受',
                        f'{reasoning_detail} 判定: 非竞品，CPA=${cpa:.2f}>毛利${profit_per_order:.2f}但ACoS={acos*100:.1f}%未超黄线，建议降bid观察。',
                        f'非竞品 交叉销售 CPA超标 (评分{score}/6)\n{short_title}...', campaign_signals, 'MEDIUM')
        else:
            # total_orders == 0 and total_spend >= STOP_LOSS (guaranteed by entry guard)
            return ('🔴 建议精准否定', f'非竞品 (竞品评分{score}/6)',
                    f'{reasoning_detail} 判定: 确认为非竞品，建议精准否定。',
                    f'非竞品 (评分{score}/6)\n{short_title}...', campaign_signals, 'HIGH')

def load_full_context():
    """Load all available data for cross-referencing."""
    # Load ASIN CSV to get full context
    asin_rows = []
    with open(DATA_ASIN_CSV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            asin_rows.append(row)

    # Build lookup: ASIN -> list of appearances
    asin_appearances = defaultdict(list)
    for row in asin_rows:
        asin = row.get('用户搜索词', '').strip().upper()
        if asin:
            try:
                asin_appearances[asin].append({
                    'campaign': row.get('广告活动', ''),
                    'ad_group': row.get('广告组', ''),
                    'targeting': row.get('投放', ''),
                    'clicks': int(row.get('点击', 0)),
                    'spend': float(row.get('花费', 0)),
                    'orders': int(row.get('广告订单', 0)),
                    'sales': float(row.get('广告销售额', 0)),
                })
            except (ValueError, TypeError):
                pass

    # Build set of converting ASINs (used as seed for 商品-扩展)
    converting_asins = set()
    for asin, appearances in asin_appearances.items():
        total_orders = sum(a['orders'] for a in appearances)
        if total_orders > 0:
            converting_asins.add(asin)

    # Extract seed ASINs from 商品-扩展 targeting
    seed_asin_performance = {}
    for row in asin_rows:
        targeting = row.get('投放', '')
        if '商品-扩展' in targeting or '扩展' in targeting:
            # Extract the seed ASIN
            import re
            match = re.search(r'"([A-Z0-9]{10})"', targeting)
            if match:
                seed = match.group(1)
                if seed not in seed_asin_performance:
                    seed_asin_performance[seed] = {
                        'has_conversions': seed in converting_asins,
                        'appearances': len(asin_appearances.get(seed, [])),
                    }

    own_brand_asins = load_own_brand_asins()

    return {
        'asin_appearances': asin_appearances,
        'converting_asins': converting_asins,
        'seed_asin_performance': seed_asin_performance,
        'own_brand_asins': own_brand_asins,
    }


def load_own_brand_asins():
    """Load own-brand ASINs from the authorized brand ASIN library.
    Returns dict: {ASIN: product_name}"""
    try:
        with open('own_brand_asins.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            asins = data.get('asins', {})
            if isinstance(asins, dict):
                return asins
            elif isinstance(asins, list):
                return {a: '' for a in asins}
            return {}
    except (FileNotFoundError, json.JSONDecodeError):
        print("WARNING: own_brand_asins.json not found or invalid. No own-brand ASINs loaded.")
        return {}


def extract_campaign_signals(campaign, ad_group):
    """Extract product category signals from campaign/ad group names."""
    signals = []
    combined = (campaign + ' ' + ad_group).lower()

    # Product category signals
    if any(w in combined for w in ['铜鼻', 'copper', 'lug', 'terminal', 'crimp']):
        signals.append('广告活动名含端子/铜鼻品类词 → 该广告活动定向的ASIN大概率同品类')

    # Intent signals
    if any(w in combined for w in ['出单', 'convert', '竞品', 'competitor']):
        signals.append('广告活动名暗示定向出单/竞品ASIN')

    # Broad/exploratory campaigns
    if any(w in combined for w in ['广泛', 'broad', '自动', 'auto']):
        signals.append('广泛匹配/自动广告 → 可能出现不相关匹配')

    return signals


def classify_asin_autonomous(asin, appearances, context):
    """
    Autonomous ASIN classification using all available signals.
    Returns: (label, recommendation, reasoning, confidence)
    """
    # Aggregate across all appearances
    total_spend = sum(a['spend'] for a in appearances)
    total_clicks = sum(a['clicks'] for a in appearances)
    total_orders = sum(a['orders'] for a in appearances)
    total_sales = sum(a['sales'] for a in appearances)
    num_campaigns = len(set(a['campaign'] for a in appearances))
    num_ad_groups = len(appearances)

    # Collect targeting types
    targeting_types = set()
    all_campaigns = set()
    campaign_signals = []
    seed_asins = set()
    has_tonglei = False

    import re
    for a in appearances:
        tgt = a['targeting']
        targeting_types.add(tgt[:20])
        all_campaigns.add(a['campaign'])
        campaign_signals.extend(extract_campaign_signals(a['campaign'], a['ad_group']))

        if '同类商品' in tgt:
            has_tonglei = True
        # Extract seed ASIN
        match = re.search(r'"([A-Z0-9]{10})"', tgt)
        if match and ('扩展' in tgt):
            seed_asins.add(match.group(1))

    acos = (total_spend / total_sales) if total_sales > 0 else None

    # Deduplicate signals
    campaign_signals = list(dict.fromkeys(campaign_signals))

    # ============================================================
    # AUTONOMOUS CLASSIFICATION RULES
    # ============================================================

    # RULE 0: Own-brand ASIN detection
    # Own-brand products in competitor targeting = brand cannibalization.
    # Only flag when BOTH ACoS AND CPA are bad; CPA ≤ profit means each sale is profitable.
    own_brand_dict = context.get('own_brand_asins', {})
    if asin in own_brand_dict:
        product_name = own_brand_dict[asin]
        name_str = f'（{product_name}）' if product_name else ''
        cpa = (total_spend / total_orders) if total_orders > 0 else float('inf')
        profit_per_order = PRODUCT['price'] * PRODUCT['margin']

        if total_orders > 0:
            cpa_ok = cpa <= profit_per_order
            if acos is not None and acos <= ACOS_YELLOW:
                # ACoS within yellow line — cross-sell is acceptable, no action needed
                return (
                    '🏷️ 自有品牌',
                    '自有品牌交叉销售，ACoS可接受，保留投放。',
                    f'该ASIN {asin}{name_str} 为本品牌产品，有{total_orders}单转化，ACoS={acos*100:.1f}%。属品牌内交叉购买，保留投放无需操作。',
                    f'自有品牌交叉销售{name_str}',
                    campaign_signals,
                    'HIGH'
                )
            elif cpa_ok:
                # ACoS > yellow but CPA ≤ profit — each sale still makes money
                return (
                    '🏷️ 自有品牌',
                    f'自有品牌交叉销售，ACoS偏高但CPA健康(CPA${cpa:.2f}≤毛利${profit_per_order:.2f})，保留投放。',
                    f'该ASIN {asin}{name_str} 为本品牌产品，有{total_orders}单转化，ACoS={acos*100:.1f}%超过黄线但CPA=${cpa:.2f}仍在毛利${profit_per_order:.2f}以内，每单仍盈利，保留投放。',
                    f'自有品牌交叉销售 CPA健康{name_str}（ACoS={acos*100:.1f}%）',
                    campaign_signals,
                    'MEDIUM'
                )
            else:
                # ACoS > yellow AND CPA > profit — truly losing money
                return (
                    '🟡 自有品牌（ACoS超标）',
                    '自有品牌ACoS+CPA双超标，建议阶段性否定止损。',
                    f'该ASIN {asin}{name_str} 为本品牌产品，有{total_orders}单但ACoS={acos*100:.1f}%超黄线且CPA=${cpa:.2f}>毛利${profit_per_order:.2f}，品牌内竞争严重亏损，建议阶段性否定。',
                    f'自有品牌产品{name_str}（ACoS={acos*100:.1f}%, CPA=${cpa:.2f}）',
                    campaign_signals,
                    'MEDIUM'
                )
        else:
            # Zero orders on own-brand = pure brand cannibalization waste
            if total_spend >= STOP_LOSS:
                return (
                    '🟡 自有品牌（建议移除）',
                    f'自有品牌零转化，花费${total_spend:.2f}超止损线${STOP_LOSS:.2f}，建议否定或移出竞品投放。',
                    f'该ASIN {asin}{name_str} 为本品牌产品，花费${total_spend:.2f}（止损线${STOP_LOSS:.2f}）零转化。品牌内竞争纯浪费——用户在竞品广告点进自有品牌但不购买，说明该ASIN在此位置无效，建议精准否定。',
                    f'自有品牌产品{name_str}（花费${total_spend:.2f}零转化）',
                    campaign_signals,
                    'HIGH'
                )
            else:
                return (
                    '🏷️ 自有品牌（观察）',
                    f'自有品牌产品，花费${total_spend:.2f}未达止损线${STOP_LOSS:.2f}，继续观察。',
                    f'该ASIN {asin}{name_str} 为本品牌产品，花费${total_spend:.2f}（止损线${STOP_LOSS:.2f}）零转化，数据不足暂观察。',
                    f'自有品牌产品{name_str}（数据不足）',
                    campaign_signals,
                    'HIGH'
                )
    # PRODUCT-PAGE VERIFICATION: spend >= STOP_LOSS OR has orders.
    # No assumption that orders = competitor.
    verification_result = apply_competitor_verification(
        asin, total_spend, total_orders, total_sales,
        total_clicks, num_ad_groups, campaign_signals,
        has_tonglei)
    if verification_result is not None:
        return verification_result

    # Data insufficient for verification — observe and accumulate
    return (
        '👀 观察',
        '数据不足，继续积累',
        f'花费${total_spend:.2f}未触发验证条件，继续观察积累数据。',
        '数据不足',
        campaign_signals,
        'HIGH'
    )


def main():
    context = load_full_context()

    print("=" * 100)
    print("ASIN 全自主分析 v2 — 利用全部可用信号，最小化人工确认")
    print("=" * 100)

    # Analyze all ASINs that have significant spend
    all_analyzed = []
    summary = defaultdict(lambda: {'count': 0, 'spend': 0.0, 'asins': []})

    for asin, appearances in context['asin_appearances'].items():
        total_spend = sum(a['spend'] for a in appearances)
        total_orders = sum(a['orders'] for a in appearances)

        # Skip irrelevant ones (very low spend, already negated, etc.)
        if total_spend < 1.0:
            continue

        # Skip ASINs that appear in negated state
        # (We check the CSV separately)


        label, rec, reason, category, signals, confidence = classify_asin_autonomous(asin, appearances, context)

        result = {
            'asin': asin,
            'total_spend': total_spend,
            'total_clicks': sum(a['clicks'] for a in appearances),
            'total_orders': total_orders,
            'total_sales': sum(a['sales'] for a in appearances),
            'num_ad_groups': len(appearances),
            'targeting_types': list(set(a['targeting'][:30] for a in appearances)),
            'campaigns': list(set(a['campaign'] for a in appearances)),
            'label': label,
            'recommendation': rec,
            'reasoning': reason,
            'category': category,
            'signals': signals,
            'confidence': confidence,
        }

        all_analyzed.append(result)
        summary[label]['count'] += 1
        summary[label]['spend'] += total_spend
        summary[label]['asins'].append(asin)

        # Print summary
    print(f"\n分析 {len(all_analyzed)} 个有花费的 ASIN\n")
    # Aggregate own-brand entries
    own_brand_count = 0
    own_brand_spend = 0.0
    for label, s in list(summary.items()):
        if '自有品牌' in label:
            own_brand_count += s['count']
            own_brand_spend += s['spend']
    for label in ['🔴 建议精准否定', '👀 观察', '👀 降价观察', '✅ 保留',
                      '🟡 自有品牌（ACoS超标）', '🟡 自有品牌（建议移除）']:
        if label in summary:
            s = summary[label]
            manual_flag = ' ← 唯一需人工确认' if '手动确认' in label else ''
            print(f"  {label}: {s['count']}个, ${s['spend']:.2f}{manual_flag}")
    if own_brand_count > 0:
        actionable_own = sum(s['count'] for l, s in summary.items()
                            if '自有品牌' in l and l not in ('🏷️ 自有品牌', '🏷️ 自有品牌（观察）'))
        print(f"  🏷️ 自有品牌（各类）: {own_brand_count}个, ${own_brand_spend:.2f} "
              f"— {actionable_own}个需操作 (ACoS超标/零转化超止损线)")
    # Print detailed results
    print(f"\n{'='*100}")
    print("详细分析（按花费排序，仅显示高优先级项）：")
    print(f"{'ASIN':<14} {'花费':>7} {'订单':>4} {'广告组':>5} {'判定':<20} {'置信度':>6} {'核心信号'}")
    print(f"{'-'*100}")

    priority_items = [r for r in all_analyzed
                      if r['label'] not in ('👀 观察', '✅ 保留', '🏷️ 自有品牌', '🏷️ 自有品牌（观察）')]
    for r in sorted(priority_items, key=lambda x: x['total_spend'], reverse=True):
        asin = r['asin']
        signals_summary = r['signals'][0][:55] if r['signals'] else '无特殊信号'
        print(f"{asin:<14} ${r['total_spend']:>6.2f} {r['total_orders']:>4} {r['num_ad_groups']:>5} {r['label']:<20} {r['confidence']:<6} {signals_summary}")

    print(f"\n需要人工确认的 ASIN: {summary.get('🟡 建议手动确认', {}).get('count', 0)} 个")

    # Show the decision tree for key ASINs
    print(f"\n{'='*100}")
    print("关键 ASIN 决策路径：")
    for r in sorted(priority_items, key=lambda x: x['total_spend'], reverse=True):
        print(f"\n  [{r['asin']}] ${r['total_spend']:.2f} | {r['total_orders']}单 | {r['num_ad_groups']}个广告组")
        print(f"    投放类型: {' | '.join(r['targeting_types'][:3])}")
        print(f"    广告活动: {' | '.join(r['campaigns'][:3])}")
        for s in r['signals']:
            print(f"    → {s}")
        print(f"    判定: {r['label']} (置信度: {r['confidence']})")
        print(f"    理由: {r['reasoning']}")

    # Save
    output = {
        'analysis_method': '全自主分析 v2 — 利用Amazon分类+广告活动上下文+种子ASIN表现+多组验证',
        'total_analyzed': len(all_analyzed),
        'needs_manual_confirmation': summary.get('🟡 建议手动确认', {}).get('count', 0),
        'summary': {
            label: {'count': s['count'], 'total_spend': round(s['spend'], 2), 'asins': s['asins']}
            for label, s in summary.items()
        },
        'results': all_analyzed,
    }

    with open('output/asin_deep_analysis.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存到 output/asin_deep_analysis.json")
    print("完成。")


if __name__ == '__main__':
    main()

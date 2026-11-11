#!/usr/bin/env python3
"""
AI Semantic Filtering for Amazon SP Negative Keyword Optimization
Applies 6-dimension heuristic rules to classify flagged search terms.
"""
import csv
import json
import re
import sys
import io
from collections import defaultdict
from product_config import PRODUCT, DATA_KW_CSV, DATA_ASIN_CSV

# Fix Windows GBK encoding issues
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# Calibrated thresholds (from product_config)
STOP_LOSS = PRODUCT['stop_loss']  # P × M
ACOS_RED = PRODUCT['margin']    # M
ACOS_YELLOW = PRODUCT['margin'] * 1.5  # M × 1.5

def _get_negate_words():
    """Return negate words from config (may be empty — patterns handle the rest)."""
    return list(PRODUCT.get("always_negate_words", []))


# ============================================================
# CORE PRODUCT PHRASES (永不否定) — 动态从 product_config 生成
# ============================================================
CORE_PHRASES = list(PRODUCT['product_keywords'])

# ============================================================
# BRAND PROTECTION
# ============================================================
BRAND_NAME = PRODUCT['brand']
BRAND_VARIANTS = PRODUCT['brand_variants']

# ============================================================
# DIMENSION 1: CATEGORY MISMATCH (完全不相关品类)
# ============================================================
CATEGORY_MISMATCH_PATTERNS = [
    # Plumbing / water pipe
    r'water\s*pipe', r'plumbing', r'copper\s*pipe\s*fitting', r'shower',
    r'kitchen\s*sink', r'faucet', r'drain', r'toilet', r'bathtub',
    # Jewelry / accessories
    r'bracelet', r'necklace', r'jewelry', r'earring', r'ring\s*box',
    # Furniture / home decor
    r'furniture', r'curtain', r'carpet', r'mattress', r'sofa', r'pillow',
    # Clothing
    r'shirt', r'pant', r'dress', r'shoe', r'sandal', r'jacket', r'hoodie',
    # Food / kitchen
    r'cookware', r'bake', r'food', r'coffee', r'tea\s*pot', r'blender',
    # Pet supplies
    r'dog\s*collar', r'cat\s*food', r'pet\s*bowl', r'leash',
    # Sports / fitness
    r'dumbbell', r'treadmill', r'yoga\s*mat', r'basketball',
    # Beauty / cosmetics
    r'makeup', r'cosmetic', r'lipstick', r'skincare', r'shampoo',
    # Toys / games
    r'lego', r'barbie', r'puzzle', r'board\s*game',
    # Medical
    r'stethoscope', r'blood\s*pressure', r'syringe', r'pill\s*box',
    # Office supplies
    r'printer', r'paper\s*clip', r'stapler', r'envelope',
    # Other irrelevant
    r'christmas', r'halloween', r'decor\b', r'fidget',
    r'keychain', r'wallet', r'umbrella', r'sunglass',
]

# ============================================================
# DIMENSION 3: PRODUCT TYPE / ATTRIBUTE MISMATCH
# ============================================================
PRODUCT_TYPE_MISMATCH = PRODUCT.get('product_type_mismatch_patterns', [])

# ============================================================
# DIMENSION 3: ATTRIBUTE MISMATCH (属性不匹配)
# ============================================================
ATTRIBUTE_MISMATCH = PRODUCT.get('attribute_mismatch_patterns', [])

# ============================================================
# DIMENSION 5: NO PURCHASE INTENT (无购买意图)
# ============================================================
NO_PURCHASE_INTENT = [
    r'\bhow\s+to\b', r'\btutorial\b', r'\bdiy\b(?!.*\bkit\b)', r'\bguide\b',
    r'\bdiagram\b', r'\bschematic\b', r'\bwiring\s+diagram\b',
    r'\bmanual\b', r'\bdatasheet\b', r'\binstruction\b',
    r'\brepair\b', r'\bfix\b', r'\breplace\b(?!.*terminal)',
    r'\bwhat\s+is\b', r'\bdefinition\b',
    r'\bvideo\b', r'\byoutube\b', r'\bphoto\b', r'\bimage\b',
    r'\bunboxing\b', r'\breview\s+video\b',
    r'\bused\b', r'\bsecond\s+hand\b', r'\brefurbished\b',
    r'\bfree\b(?!\s+shipping)', r'\bfree\s+sample\b', r'\bgiveaway\b',
    r'\bcheapest\b', r'\bclearance\b', r'\bliquidation\b',
    r'\bwholesale\b', r'\bbulk\s+\d{3,}', r'\bcoupon\b',
    r'\bdiscount\s+code\b', r'\bpromo\s+code\b',
    r'\bpart\s*number\b', r'\bcross\s*reference\b',
    r'\bsize\s*chart\b', r'\bspecification\b',
    r'\bcareer\b', r'\bjobs\b', r'\bhiring\b',
]

# ============================================================
# DIMENSION 2: AUDIENCE MISMATCH (人群错位)
# ============================================================
AUDIENCE_MISMATCH = [
    r'\bjewelry\s*making\b', r'\bcraft\b(?!.*\bindustrial\b)', r'\bart\s+project\b',
    r'\bscience\s*fair\b', r'\bclassroom\b', r'\bSTEM\b', r'\bschool\b(?!.*\btrade\b)',
    r'\bkids?\b', r'\bchild\b', r'\btoddler\b', r'\bbaby\b',
    r'\bteacher\b', r'\bstudent\b', r'\beducational\b',
    r'\bkitchen\b', r'\bcooking\b', r'\brecipe\b',
    r'\bnurse\b', r'\bdoctor\b', r'\bdentist\b', r'\bhospital\b',
]

# ============================================================
# DIMENSION 4: BRAND/MODEL INCOMPATIBILITY
# ============================================================
BRAND_INCOMPATIBILITY = [
    r'\biPhone\b', r'\biPad\b', r'\bMacBook\b', r'\bSamsung\s*Galaxy\b',
    r'\bDell\b', r'\bHP\b(?!.*\bhorsepower\b)', r'\bLenovo\b',
    r'\bPlayStation\b', r'\bXbox\b', r'\bNintendo\b',
    r'\bDeWalt\b(?!.*\blug\b)', r'\bMilwaukee\b(?!.*\bterminal\b)',
    r'\bMakita\b', r'\bBosch\b', r'\bRyobi\b',
    r'\bToyota\s+OEM\b', r'\bHonda\s+OEM\b', r'\bFord\s+OEM\b',
]

# ============================================================
# COMPLEMENTARY / AMBIGUOUS (需要更仔细判断)
# ============================================================
COMPLEMENTARY_PRODUCTS = PRODUCT.get('complementary_product_patterns', [])

AMAZON_SERP_CHECK_NEEDED = PRODUCT.get('serp_check_patterns', [])

# ============================================================
# HELPER FUNCTIONS
# ============================================================
def contains_any(text, patterns):
    """Check if text matches any of the regex patterns."""
    text_lower = text.lower().strip()
    for pat in patterns:
        if re.search(pat, text_lower):
            return True
    return False

# Words ending in 's' that are NOT plurals — must not be de-suffixed
_NON_PLURAL_S_WORDS = {
    'brass', 'bus', 'gas', 'plus', 'across', 'press', 'dress', 'glass',
    'mass', 'pass', 'boss', 'loss', 'cross', 'class', 'less', 'mess',
    'stress', 'access', 'brass', 'canvas', 'compass', 'excess', 'focus',
    'lens', 'radius', 'series', 'status', 'versus', 'virus',
}


def _normalize_for_match(text):
    """Normalize text for robust matching: lowercase, strip trailing 's' from plurals.
    Excludes known non-plural words ending in 's' (brass, bus, gas, etc.)."""
    words = text.lower().strip().split()
    result = []
    for w in words:
        if (w.endswith('s') and len(w) > 3
                and w not in _NON_PLURAL_S_WORDS
                and not w.endswith('ss')):   # double-s words like brass, pass
            result.append(w[:-1])
        else:
            result.append(w)
    return ' '.join(result)


def contains_core_phrase(text):
    """Check if text matches a core product phrase (singular/plural tolerant, bidirectional)."""
    text_norm = _normalize_for_match(text)
    for phrase in CORE_PHRASES:
        phrase_norm = _normalize_for_match(phrase)
        # Bidirectional: search contains core phrase OR core phrase contains search
        # (e.g., "heat shrink butt" ⊂ "heat shrink butt connector")
        if phrase_norm in text_norm or text_norm in phrase_norm:
            return True
    return False

def contains_brand(text):
    """Check if text contains the brand name."""
    text_lower = text.lower().strip()
    for variant in BRAND_VARIANTS:
        if variant in text_lower:
            return True
    return False

def match_patterns(text, patterns):
    """Return list of matching patterns for a text.
    Only matches at word boundaries to prevent substring false matches
    (e.g., 'ring connector' should NOT match inside 'wiring connectors')."""
    text_lower = text.lower().strip()
    matches = []
    for pat in patterns:
        m = re.search(pat, text_lower)
        if m:
            matched = m.group(0)
            start, end = m.start(), m.end()
            # Ensure match is at word boundaries (unless pattern already handles this)
            # A match that splits a word (e.g., 'ring' inside 'wiring') is invalid
            if start > 0 and text_lower[start-1].isalpha():
                continue  # match starts inside a word
            if end < len(text_lower) and text_lower[end].isalpha():
                continue  # match ends inside a word
            # Guard: 'insulated' must not match non-insulated/uninsulated (which IS our product)
            if matched == 'insulated':
                if re.search(r'(?:non[-\s]insulated|uninsulated)', text_lower):
                    continue  # Term is about non-insulated products → NOT a mismatch
            # Guard: 'solderless' alone doesn't indicate mismatch (crimp = our product)
            if matched == 'solderless':
                if not re.search(r'solder\s', text_lower):
                    continue  # "solderless" without standalone "solder" is fine
            matches.append(matched)
    return matches

def judge_precise_negation(search_term, row, phrase_negate_roots=None):
    """
    判断一个搜索词是否应该精准否定。

    规则：
      一个搜索词需要精准否定，当且仅当：
      1. 没有被现有词组否定覆盖
      2. 不属于核心保护词根
      3. 存在明确拦截理由
      4. 不适合扩大成词组否定

    明确拦截理由：
      A. 语义明显不相关 (品类/产品类型/属性/品牌不匹配)
      B. 组合意图明显错误 (无购买意图/人群错位)
      C. 量化浪费达标，且不是核心保护词
      D. 包含高风险误导词，但无法安全提炼为词组否定

    Returns: (should_precise_negate: bool, reason: str, label: str)
    """
    st = search_term.lower().strip()
    phrase_negate_roots = phrase_negate_roots or set()

    # --- Rule 1: 已被词组否定覆盖 ---
    for phr_root in phrase_negate_roots:
        if phr_root.lower() in st:
            return (False, '已被词组否定覆盖', '词组否定')

    # --- Rule 2: 核心保护 ---
    if contains_core_phrase(st) or contains_brand(st):
        return (False, '核心保护词根，永不否定', '✅ 保留')

    # --- Rule 3: 明确拦截理由 ---

    # A. 语义明显不相关
    cat_mismatch = match_patterns(st, CATEGORY_MISMATCH_PATTERNS)
    if cat_mismatch:
        return (True, '品类不匹配: ' + ', '.join(cat_mismatch[:2]), '🔴 紧急否定')

    type_mismatch = match_patterns(st, PRODUCT_TYPE_MISMATCH)
    if type_mismatch:
        return (True, '类型不匹配: ' + ', '.join(type_mismatch[:2]), '🟡 建议否定')

    attr_mismatch = match_patterns(st, ATTRIBUTE_MISMATCH)
    if attr_mismatch:
        return (True, '属性不匹配: ' + ', '.join(attr_mismatch[:2]), '🟡 建议否定')

    brand_incomp = match_patterns(st, BRAND_INCOMPATIBILITY)
    if brand_incomp:
        return (True, '[A-品牌不兼容] ' + ', '.join(brand_incomp[:2]), '🔴 紧急否定')

    # B. 组合意图明显错误
    no_intent = match_patterns(st, NO_PURCHASE_INTENT)
    if no_intent:
        _product_signals = [
            r'ring\s*terminal', r'fork\s*terminal', r'spade\s*terminal',
            r'terminal\s*kit', r'connector\s*kit', r'crimp\s*terminal',
            r'terminal\s*assort', r'terminal\s*set',
        ]
        if not any(re.search(p, st) for p in _product_signals):
            return (True, '[B-无购买意图] ' + ', '.join(no_intent[:2]), '🔴 紧急否定')

    audience_mismatch = match_patterns(st, AUDIENCE_MISMATCH)
    if audience_mismatch:
        return (True, '[B-人群错位] ' + ', '.join(audience_mismatch[:2]), '🟡 建议否定')

    # C. 量化浪费达标
    try:
        spend = float(row.get('花费', 0))
        orders = int(float(row.get('广告订单', 0)))
        clicks = int(float(row.get('点击', 0)))
        sales = float(row.get('广告销售额', 0))
    except (ValueError, TypeError):
        spend, orders, clicks, sales = 0, 0, 0, 0

    if orders == 0 and spend >= STOP_LOSS:
        return (True, '[C-零转化止损] 花费${:.2f}≥${:.2f}'.format(spend, STOP_LOSS), '🔴 紧急否定')
    if orders == 0 and clicks >= 20:
        return (True, '[C-高点击零转化] {}次点击≥20'.format(clicks), '🔴 紧急否定')
    if orders > 0 and spend > 0 and sales > 0:
        acos = spend / sales
        if acos > ACOS_RED and spend >= STOP_LOSS:
            return (True, '[C-ACoS超标] ACoS({:.1%})>红线+花费≥止损线'.format(acos),
                    '🟡 建议否定')

    # D. 高风险误导词（无法安全词组否）
    comp_match = match_patterns(st, COMPLEMENTARY_PRODUCTS)
    if comp_match:
        if re.search(r'(crimper|crimping\s*tool|wire\s*stripper|cutter|heat\s*gun)', st):
            return (True, '工具/互补品: ' + ', '.join(comp_match[:2]), '🟡 建议否定')

    always_negate = _get_negate_words()
    for neg_word in always_negate:
        if neg_word in st:
            return (True, '命中否定词: ' + neg_word, '🟡 建议否定')

    # --- 未命中任何规则 ---
    return (False, '未命中拦截理由', '👀 观察')


# ============================================================
# RULE SCREENING
# ============================================================
def rule_screening(row):
    """
    Apply rule-based screening to determine initial flag.
    Returns: (label, reason)
    """
    try:
        clicks = int(row.get('点击', 0))
        spend = float(row.get('花费', 0))
        orders = int(row.get('广告订单', 0))
        sales = float(row.get('广告销售额', 0))
    except (ValueError, TypeError):
        return '👀 观察', '数据解析失败'

    search_term = row.get('用户搜索词', '').strip()
    acos = spend / sales if sales > 0 else float('inf')

    # Core phrase protection (tiered: never negate, but flag when conversion is poor)
    if contains_core_phrase(search_term):
        # Check if the term also contains an always-negate word
        # Data-driven decision: check actual performance before flagging
        st = search_term.lower().strip()
        always_negate = _get_negate_words()
        for neg_word in always_negate:
            matched = False
            if ' ' in neg_word:
                if neg_word in st:
                    matched = True
            else:
                if re.search(r'\b' + re.escape(neg_word) + r'\b', st):
                    matched = True
            if matched:
                # Has orders + healthy ACoS → protect, data says it works
                if orders > 0 and sales > 0 and acos <= ACOS_YELLOW:
                    return '✅ 保留', f'核心词+否定词"{neg_word}"但有{orders}单转化且ACoS={acos*100:.1f}%，数据保留'
                # High waste, no orders → flag for AI review
                if orders == 0 and spend >= STOP_LOSS:
                    return '🟡 需否定/观察(边界)', f'核心词+否定词"{neg_word}"共存，零转化高花费，待AI复核'
                # Low spend or has orders but bad ACoS → just observe
                return '🟡 需否定/观察(边界)', f'核心词+否定词"{neg_word}"共存，待AI语义+数据复核'
        # Pure core term — protect
        if orders == 0 and spend >= STOP_LOSS:
            return '🛡️ 核心词（承接差）', f'核心品类词但零转化且花费${spend:.2f}≥止损线，不否定但需优化Listing承接'
        if orders == 0 and clicks >= 15:
            return '🛡️ 核心词（承接差）', f'核心品类词但{clicks}次点击零转化，不否定但需优化Listing承接'
        return '✅ 保留', '核心词保护'

    # Product signal words — if a term contains these, it's likely about our product category.
    # High ACoS on relevant keywords = conversion problem, not targeting problem → don't negate.
    PRODUCT_SIGNALS = set()
    for kw in PRODUCT.get('product_keywords', []):
        PRODUCT_SIGNALS.update(_normalize_for_match(kw).split())
    for kw in PRODUCT.get('category_keywords', []):
        # Split multi-word entries so each word becomes a signal
        PRODUCT_SIGNALS.update(_normalize_for_match(kw).split())

    def contains_product_signal(st):
        """Check if search term contains strong product category signals."""
        st_norm = _normalize_for_match(st)
        st_words = set(st_norm.split())
        # A term is 'product-relevant' if it shares ≥1 word with product signals.
        # Signal words are specific (connector, terminal, crimp, butt, spade...),
        # so a single match already indicates the search is about our product category.
        overlap = st_words & PRODUCT_SIGNALS
        return len(overlap) >= 1

    # Rule 1: Zero orders + spend >= STOP_LOSS -> 🔴 (but require ≥3 clicks — 1-2 clicks is noise)
    if orders == 0 and spend >= STOP_LOSS:
        if clicks < 3:
            return '👀 观察', f'零转化花费≥止损线(${spend:.2f}≥${STOP_LOSS:.2f})但仅{clicks}次点击，数据不足先观察'
        return '🔴 需否定', f'零转化且花费≥止损线(${spend:.2f} ≥ ${STOP_LOSS:.2f})，{clicks}次点击'

    # Rule 2: Zero orders + spend < STOP_LOSS + clicks >= 20 -> 🔴
    if orders == 0 and spend < STOP_LOSS and clicks >= 20:
        return '🔴 需否定', f'零转化+高点击({clicks}次≥20)'

    # Rule 3: Has orders but losing money — multi-dimensional
    # Key distinction: is the keyword relevant or not?
    #   - Relevant + high ACoS → conversion problem → 🟡 bid adjustment, don't negate
    #   - Irrelevant + high ACoS → targeting problem → 🔴 negate
    if orders > 0 and acos > ACOS_RED and spend >= STOP_LOSS:
        profit_per_order = PRODUCT['price'] * PRODUCT['margin']
        cpa = spend / orders
        is_relevant = contains_product_signal(search_term)

        # 3a: ACoS over YELLOW (M×1.5) — severe
        if acos > ACOS_YELLOW:
            if is_relevant:
                return '🟡 需否定/观察(ACoS警戒)', f'词相关但ACoS严重超标({acos:.1%}>黄线{ACOS_YELLOW:.0%}), {orders}单/CPA${cpa:.0f}，建议降出价'
            return '🔴 需否定(擦边词)', f'ACoS严重超标({acos:.1%}>黄线{ACOS_YELLOW:.0%})+词不相关, {orders}单/花费${spend:.0f}'
        # 3b: CPA > 1.5× profit per order — each sale bleeds hard
        if cpa > profit_per_order * 1.5:
            if is_relevant:
                return '🟡 需否定/观察(ACoS警戒)', f'词相关但CPA(${cpa:.0f})>毛利(${profit_per_order:.0f}), {orders}单，建议降出价'
            return '🔴 需否定(擦边词)', f'CPA(${cpa:.0f})远超毛利(${profit_per_order:.0f})+词不相关, {orders}单/花费${spend:.0f}'
        # 3c: High spend but very few orders — unreliable signal
        if orders <= 2 and spend >= STOP_LOSS * 2:
            if is_relevant:
                return '🟡 需否定/观察(ACoS警戒)', f'词相关但仅{orders}单/花费${spend:.0f}偏高/ACoS{acos:.1%}，建议降出价'
            return '🔴 需否定(擦边词)', f'仅{orders}单/花费${spend:.0f}偏高/ACoS{acos:.1%}+词不相关'
        # 3d: Converting actively (>2 orders), ACoS in red zone — bid down, don't negate
        return '🟡 需否定/观察(ACoS警戒)', f'ACoS({acos:.1%})超标但{orders}单转化中，建议降出价'

    # Rule 4: Zero orders + spend in [STOP_LOSS*0.5, STOP_LOSS) + clicks >= 3 -> 🟡
    if orders == 0 and spend >= STOP_LOSS * 0.5 and spend < STOP_LOSS and clicks >= 3:
        return '🟡 需否定/观察(边界)', f'零转化+花费逼近止损线(${spend:.2f})，{clicks}次点击'

    # Rule 5: Has orders + ACoS between RED and YELLOW -> 🟡
    if orders > 0 and acos >= ACOS_RED and acos < ACOS_YELLOW:
        return '🟡 需否定/观察(ACoS警戒)', f'ACoS({acos:.1%})在红黄线之间'

    # Rule 5b: Has orders + ACoS > YELLOW + spend < STOP_LOSS -> 🟡
    # Low absolute spend but efficiency is terrible — flag for observation
    if orders > 0 and acos > ACOS_YELLOW and spend < STOP_LOSS:
        return '🟡 需否定/观察(ACoS警戒)', f'ACoS严重超标({acos:.1%}>黄线{ACOS_YELLOW:.0%})但花费低(${spend:.2f}<止损线)'

    # Rule 6: Zero orders + spend < STOP_LOSS + clicks < 10 -> 👀
    if orders == 0 and spend < STOP_LOSS and clicks < 10:
        return '👀 观察', f'零转化+低花费+低点击({clicks}次<10)'

    # Rule 7: Has orders + ACoS < RED -> ✅
    if orders > 0 and acos < ACOS_RED:
        return '✅ 保留', f'盈利(ACoS={acos:.1%}<红线{ACOS_RED:.0%})'

    # Default
    return '👀 观察', '其他'


# ============================================================
# PATTERN-BASED RELEVANCE CHECK (regex, not AI — see SKILL.md for true AI judgment)
# ============================================================
def pattern_relevance_check(search_term, row):
    """
    Apply 6-dimension heuristic rules to classify the search term.
    Returns: (final_label, reasoning, dimensions_assessed)
    """
    st = search_term.lower().strip()
    dims = {}

    # --- Pre-checks ---
    # Brand protection
    if contains_brand(st):
        return '✅ 保留', '己方品牌词保护', {'品牌保护': '✅'}

    # Core phrase - check for always-negate override before protecting
    if contains_core_phrase(st):
        always_negate = _get_negate_words()
        for neg_word in always_negate:
            matched = False
            if ' ' in neg_word:
                if neg_word in st:
                    matched = True
            else:
                if re.search(r'\b' + re.escape(neg_word) + r'\b', st):
                    matched = True
            if matched:
                # Core phrase + negation word: check actual performance data
                try:
                    orders = int(float(row.get('orders', row.get('广告订单', 0))))
                    spend = float(row.get('spend', row.get('花费', 0)))
                    sales = float(row.get('sales', row.get('广告销售额', 0)))
                except (ValueError, TypeError):
                    orders = spend = sales = 0
                if orders > 0 and sales > 0:
                    acos = spend / sales
                    if acos <= ACOS_YELLOW:
                        dims['否定词库'] = f'核心词+否定词"{neg_word}"但ACoS健康({acos*100:.1f}%)'
                        return '✅ 保留', f'核心词含否定词"{neg_word}"但有{orders}单转化且ACoS={acos*100:.1f}%，数据验证保留', dims
                if spend >= STOP_LOSS:
                    dims['否定词库'] = f'核心词+否定词"{neg_word}"，花费${spend:.2f}≥止损线'
                    return '👀 观察', f'核心词含否定词"{neg_word}"且花费${spend:.2f}≥止损线，建议人工判断', dims
                dims['否定词库'] = f'核心词+否定词"{neg_word}"共存，花费低'
                return '✅ 保留', f'核心词含否定词"{neg_word}"但花费低(${spend:.2f})，暂保留观察', dims
        return '✅ 保留', '核心品类词保护', {'核心词': '✅'}

    # --- Dimension 1: Category Match ---
    cat_mismatches = match_patterns(st, CATEGORY_MISMATCH_PATTERNS)
    if cat_mismatches:
        dims['品类匹配'] = f'❌ 不匹配: {", ".join(cat_mismatches)}'
        return '🔴 紧急否定', f'品类完全不相关: {", ".join(cat_mismatches)}', dims
    dims['品类匹配'] = '✅ 通过'

    # --- Dimension 5: Purchase Intent (check early - if no intent, negate) ---
    no_intent_matches = match_patterns(st, NO_PURCHASE_INTENT)
    if no_intent_matches:
        # Guard: if term contains strong product signals, diy/guide/tutorial
        # are marketing language, not actual no-purchase-intent
        strong_product_signals = [
            r'ring\s*terminal', r'fork\s*terminal', r'spade\s*terminal',
            r'terminal\s*kit', r'wire\s*connector\s*kit', r'crimp\s*terminal',
            r'terminal\s*assort', r'terminal\s*set', r'connector\s*kit',
        ]
        has_product_signal = any(re.search(p, st) for p in strong_product_signals)
        if not has_product_signal:
            dims['购买意图'] = f'❌ 无购买意图: {", ".join(no_intent_matches)}'
            return '🔴 紧急否定', f'无购买意图: {", ".join(no_intent_matches)}', dims
    dims['购买意图'] = '✅ 通过'

    # --- Dimension 2: Audience Match ---
    audience_mismatches = match_patterns(st, AUDIENCE_MISMATCH)
    if audience_mismatches:
        dims['人群匹配'] = f'❌ 人群错位: {", ".join(audience_mismatches)}'
        return '🟡 建议否定', f'人群/场景不匹配: {", ".join(audience_mismatches)}', dims
    dims['人群匹配'] = '✅ 通过'

    # --- Dimension 4: Brand/Model Compatibility ---
    brand_incomp = match_patterns(st, BRAND_INCOMPATIBILITY)
    if brand_incomp:
        dims['品牌兼容'] = f'❌ 不兼容: {", ".join(brand_incomp)}'
        return '🔴 紧急否定', f'品牌/型号不兼容: {", ".join(brand_incomp)}', dims
    dims['品牌兼容'] = '✅ 通过'

    # --- Dimension 3: Product Type / Attribute Match ---
    type_mismatches = match_patterns(st, PRODUCT_TYPE_MISMATCH)
    attr_mismatches = match_patterns(st, ATTRIBUTE_MISMATCH)

    if type_mismatches:
        dims['产品类型'] = f'❌ 类型不匹配: {", ".join(type_mismatches)}'
        return '🟡 建议否定', f'产品类型不匹配: {", ".join(type_mismatches)}', dims

    if attr_mismatches:
        dims['属性匹配'] = f'❌ 属性不匹配: {", ".join(attr_mismatches)}'
        return '🟡 建议否定', f'产品属性不匹配: {", ".join(attr_mismatches)}', dims

    dims['产品类型/属性'] = '✅ 通过'

    # --- Check complementary products ---
    comp_matches = match_patterns(st, COMPLEMENTARY_PRODUCTS)
    if comp_matches:
        dims['互补品'] = f'⚠️ 疑似互补品: {", ".join(comp_matches)}'
        # If it's a tool (crimper), suggest negate
        if re.search(r'(crimper|crimping\s*tool|wire\s*stripper|cutter)', st):
            return '🟡 建议否定', f'工具类搜索词(非产品): {", ".join(comp_matches)}', dims
        return '👀 观察', f'疑似互补品，建议观察: {", ".join(comp_matches)}', dims

    # --- Check always_negate_words from product_config ---
    always_negate = _get_negate_words()
    for neg_word in always_negate:
        # Try as substring first (handles multi-word phrases)
        if neg_word in st:
            dims['否定词库'] = f'❌ 命中否定词: {neg_word}'
            return '🟡 建议否定', f'命中产品否定词库: {neg_word}', dims
    # Also try each word in always_negate as regex (for boundary matching)
    for neg_word in always_negate:
        if ' ' in neg_word:
            # Multi-word phrase — already checked above with substring
            continue
        if re.search(r'\b' + re.escape(neg_word) + r'\b', st):
            dims['否定词库'] = f'❌ 命中否定词: {neg_word}'
            return '🟡 建议否定', f'命中产品否定词库: {neg_word}', dims

    # --- Check ambiguous terms that need SERP verification ---
    serp_needed = match_patterns(st, AMAZON_SERP_CHECK_NEEDED)
    if serp_needed:
        dims['SERP建议'] = f'⚠️ 建议Amazon SERP验证: {", ".join(serp_needed)}'

    # --- Final assessment ---
    # If the term contains lug/terminal/connector related words, it's likely relevant
    lug_related = bool(re.search(r'\b(?:lug|lugs|terminal|terminals|connector|connectors|crimp|eyelet)\b', st))
    wire_related = bool(re.search(r'\b(?:wire|wires|cable|cables|copper|battery)\b', st))
    electrical_related = bool(re.search(r'\b(?:electrical|electric|power|amp|gauge|awg)\b', st))

    if lug_related and (wire_related or electrical_related):
        # Likely relevant
        dims['综合判断'] = '✅ 包含端子+电气相关词，判断为相关'
        return '✅ 保留', '语义判断为相关品类', dims

    if lug_related:
        # Contains lug/terminal but no electrical context - ambiguous
        dims['综合判断'] = '👀 含端子词但缺电气上下文'
        return '👀 观察', '含端子类词但上下文不足，建议观察', dims

    if wire_related or electrical_related:
        # Electrical but no lug/terminal - maybe relevant
        dims['综合判断'] = '👀 电气相关但缺端子词'
        return '👀 观察', '电气相关但缺明确端子意图，建议观察', dims

    # Generic or unclear
    dims['综合判断'] = '⚠️ 语义模糊，建议观察或人工判断'
    return '👀 观察', '语义模糊，建议观察或人工判断', dims


# ============================================================
# AGGREGATION: merge same search term across campaigns
# ============================================================
def aggregate_by_search_term(rows):
    """Merge rows with the same search term across campaigns/ad groups.

    For each unique search term, sum clicks/spend/sales/orders/impressions,
    recalculate derived metrics, and track which campaigns contributed.
    Returns a list of dicts — one per unique search term.
    """
    from collections import OrderedDict

    groups = OrderedDict()  # preserve first-seen order
    for row in rows:
        st = row.get('用户搜索词', '').strip()
        if not st:
            continue
        # Normalize key: lowercase, strip whitespace
        key = st.lower()

        if key not in groups:
            groups[key] = {
                'search_term': st,  # keep original casing from first occurrence
                'campaigns': [],
                'ad_groups': [],
                'match_types': [],
                'impressions': 0,
                'clicks': 0,
                'spend': 0.0,
                'sales': 0.0,
                'orders': 0,
                'raw_rows': [],  # keep original rows for reference
            }

        g = groups[key]
        try:
            g['impressions'] += int(float(row.get('曝光量', 0)))
        except (ValueError, TypeError):
            pass
        try:
            g['clicks'] += int(float(row.get('点击', 0)))
        except (ValueError, TypeError):
            pass
        try:
            g['spend'] += float(row.get('花费', 0))
        except (ValueError, TypeError):
            pass
        try:
            g['sales'] += float(row.get('广告销售额', 0))
        except (ValueError, TypeError):
            pass
        try:
            g['orders'] += int(float(row.get('广告订单', 0)))
        except (ValueError, TypeError):
            pass

        campaign = row.get('广告活动', '').strip()
        if campaign and campaign not in g['campaigns']:
            g['campaigns'].append(campaign)

        ad_group = row.get('广告组', '').strip()
        if ad_group and ad_group not in g['ad_groups']:
            g['ad_groups'].append(ad_group)

        mt = row.get('匹配方式', '').strip()
        if mt and mt not in g['match_types']:
            g['match_types'].append(mt)

        g['raw_rows'].append(row)

    # Build aggregated result rows
    aggregated = []
    for key, g in groups.items():
        clicks = g['clicks']
        spend = g['spend']
        sales = g['sales']
        orders = g['orders']
        impressions = g['impressions']

        # Recalculate derived metrics
        ctr = (clicks / impressions * 100) if impressions > 0 else 0
        cpc = (spend / clicks) if clicks > 0 else 0
        acos = (spend / sales * 100) if sales > 0 else 0
        cvr = (orders / clicks * 100) if clicks > 0 else 0
        cpa = (spend / orders) if orders > 0 else 0

        # Pick representative campaign/ad_group (most frequent or first)
        rep_row = g['raw_rows'][0] if g['raw_rows'] else {}

        agg_row = {
            '用户搜索词': g['search_term'],
            '广告活动': ' | '.join(g['campaigns']),
            '广告组': ' | '.join(g['ad_groups']),
            '匹配方式': ' | '.join(g['match_types']),
            '曝光量': str(impressions),
            '点击': str(clicks),
            'CTR': f'{ctr:.2f}%',
            'CPC': f'{cpc:.2f}',
            '花费': str(spend),
            '广告销售额': str(sales),
            'ACoS': f'{acos:.2f}%',
            '广告订单': str(orders),
            'CVR': f'{cvr:.2f}%',
            'CPA': f'{cpa:.2f}',
            # Preserve from first row for negation reference
            '投放是否否定': rep_row.get('投放是否否定', ''),
            '用户搜索词是否否定': rep_row.get('用户搜索词是否否定', ''),
            '投放': rep_row.get('投放', ''),
            '广告组合': rep_row.get('广告组合', ''),
            # Metadata
            '_campaign_count': len(g['campaigns']),
            '_ad_group_count': len(g['ad_groups']),
            '_raw_row_count': len(g['raw_rows']),
        }
        aggregated.append(agg_row)

    return aggregated


# ============================================================
# MAIN
# ============================================================
def _short_reason(r):
    """Return a descriptive reason combining data + pattern-match judgment."""
    ai_reason = r.get('ai_reason', '')
    rule_reason = r.get('rule_reason', '')
    try:
        spend = float(r.get('spend', 0))
        clicks = int(float(r.get('clicks', 0)))
        orders = int(float(r.get('orders', 0)))
    except (ValueError, TypeError):
        spend = 0; clicks = 0; orders = 0

    data_part = ''
    if orders == 0 and spend > 0:
        data_part = f'花${spend:.2f}零转化({clicks}点击)'
    elif orders > 0 and spend > 0:
        acos = (spend / float(r.get('sales', 1)) * 100)
        data_part = f'花${spend:.2f}出{orders}单(ACoS {acos:.0f}%)'

    # Extract pattern-match judgment — check AI reason first,
    # including when hidden inside ... (AI原判: ...)
    pattern_judgment = ''
    if ai_reason:
        # Try to find AI original judgment inside wrapper
        import re as _re
        m = _re.search(r'AI原判:\s*(.+?)\)', ai_reason)
        if m:
            pattern_judgment = m.group(1).strip()
        elif '规则初筛强制' not in ai_reason and 'AI原判' not in ai_reason:
            pattern_judgment = ai_reason.split('|')[-1].strip()

    # Only return the judgment — data is visible in table columns
    # Skip if it's just a label (🔴/🟡/👀/✅), not useful
    if pattern_judgment and not pattern_judgment.startswith(('🔴', '🟡', '👀', '✅', '🛡')):
        return pattern_judgment
    # Fallback: the rule reason without numeric detail
    if '零转化且花费≥止损线' in rule_reason:
        return '零转化超止损线'
    if '零转化+高点击' in rule_reason:
        return '高点击零转化'
    if 'ACoS' in rule_reason or 'ACOS' in rule_reason:
        return 'ACoS超标亏本'
    if '核心品类词' in rule_reason:
        return '核心词承接差'
    return rule_reason[:40]


def main():
    csv_path = sys.argv[1] if len(sys.argv) > 1 else DATA_KW_CSV

    rows = []
    with open(csv_path, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"Total raw rows: {len(rows)}")

    # Step 0: Aggregate same search terms across campaigns
    aggregated = aggregate_by_search_term(rows)
    print(f"Unique search terms after aggregation: {len(aggregated)}")

    # Step 1: Rule screening on AGGREGATED data
    results = []
    flagged = []

    for ag_row in aggregated:
        search_term = ag_row.get('用户搜索词', '').strip()
        if not search_term:
            continue

        # Skip already negated
        if ag_row.get('用户搜索词是否否定', '').strip() in ('精准否定', '词组否定') or ag_row.get('投放是否否定', '').strip() in ('精准否定', '词组否定'):
            continue

        rule_label, rule_reason = rule_screening(ag_row)
        results.append({
            'search_term': search_term,
            'campaign': ag_row.get('广告活动', ''),
            'ad_group': ag_row.get('广告组', ''),
            'match_type': ag_row.get('匹配方式', ''),
            'clicks': ag_row.get('点击', '0'),
            'spend': ag_row.get('花费', '0'),
            'orders': ag_row.get('广告订单', '0'),
            'sales': ag_row.get('广告销售额', '0'),
            'acos': ag_row.get('ACoS', ''),
            'rule_label': rule_label,
            'rule_reason': rule_reason,
            'ai_label': None,
            'ai_reason': None,
            '_campaign_count': ag_row.get('_campaign_count', 1),
            '_merged_from': ag_row.get('_raw_row_count', 1),
        })

        if rule_label not in ('✅ 保留', '👀 观察', '🛡️ 核心词（承接差）'):
            flagged.append(results[-1])

    # Count rule screening results
    rule_counts = defaultdict(int)
    for r in results:
        rule_counts[r['rule_label']] += 1

    print("\n=== Rule Screening Results ===")
    for label, count in sorted(rule_counts.items()):
        print(f"  {label}: {count}条")
    print(f"\nFlagged for AI filtering: {len(flagged)}条")

    # Step 2: AI semantic filtering on flagged items
    print("\n=== AI Semantic Filtering Results ===")
    ai_counts = defaultdict(int)

    for item in flagged:
        st = item['search_term']
        ai_label, ai_reason, dims = pattern_relevance_check(st, item)

        # Rule screening 🔴 is a hard-data floor — AI cannot downgrade
        # Terms flagged by spend/orders thresholds must stay actionable
        if '🔴' in item['rule_label'] and '🔴' not in ai_label:
            ai_label = item['rule_label']
            ai_reason = f'{item["rule_reason"]} (AI原判: {ai_label})'

        item['ai_label'] = ai_label
        item['ai_reason'] = ai_reason
        item['dimensions'] = dims
        ai_counts[ai_label] += 1

    for label, count in sorted(ai_counts.items()):
        print(f"  {label}: {count}条")

    # Print detailed results
    print("\n=== Detailed Results ===")
    print(f"{'搜索词':<50} {'规则':<20} {'AI判断':<16} {'AI理由'}")
    print("-" * 130)

    for item in flagged:
        st = item['search_term'][:48]
        rule = item['rule_label'][:18]
        ai = item['ai_label'][:14]
        reason = item['ai_reason'][:50]
        print(f"{st:<50} {rule:<20} {ai:<16} {reason}")

    # Step 2.5: Semantic sweep of observation pool
    # Low-data keywords that haven't hit quantitative thresholds may still be
    # clearly irrelevant — use the unified judge_precise_negation function
    observe_pool = [r for r in results if r['rule_label'] == '👀 观察']
    observe_upgraded = 0
    if observe_pool:
        print(f"\n=== Observation Pool Semantic Sweep ({len(observe_pool)} items) ===")
        for item in observe_pool:
            st = item['search_term']

            should_negate, reason, label = judge_precise_negation(st, item)

            if should_negate:
                item['ai_label'] = label
                item['ai_reason'] = reason
                item['semantic_upgrade'] = True
                observe_upgraded += 1
                print(f"  ⬆ {st[:55]:<55} → {label} | {reason}")

        if observe_upgraded == 0:
            print(f"  无明确不相关词，{len(observe_pool)}条均保留观察")
        else:
            print(f"\n  观察池语义扫描: {observe_upgraded}条升级, {len(observe_pool) - observe_upgraded}条保持观察")

    # Step 2.6: Click-no-order irrelevant keywords module
    # Keywords with clicks > 0, orders = 0, and semantically flagged as irrelevant
    # These are actively wasting click budget on clearly mismatched search terms
    click_no_order_irrelevant = []
    for r in results:
        st = r['search_term'].strip()
        ai_label = r.get('ai_label') or r['rule_label']
        try:
            clicks = int(float(r.get('clicks', 0)))
            orders = int(float(r.get('orders', 0)))
            spend = float(r.get('spend', 0))
        except (ValueError, TypeError):
            continue

        # Criteria: has clicks, zero orders, AI/rule says negate
        if clicks > 0 and orders == 0 and ('🔴' in ai_label or '🟡' in ai_label):
            click_no_order_irrelevant.append({
                'search_term': st,
                'clicks': clicks,
                'spend': round(spend, 2),
                'label': ai_label,
                'reason': r.get('ai_reason', r.get('rule_reason', '')),
                'campaign': r.get('campaign', ''),
                'ad_group': r.get('ad_group', ''),
                'match_type': r.get('match_type', ''),
            })

    click_no_order_irrelevant.sort(key=lambda x: x['spend'], reverse=True)

    if click_no_order_irrelevant:
        total_waste = sum(r['spend'] for r in click_no_order_irrelevant)
        total_clicks = sum(r['clicks'] for r in click_no_order_irrelevant)
        print(f"\n=== 💸 点击不出单 + 语义不相关 ({len(click_no_order_irrelevant)}条, "
              f"浪费\${total_waste:.2f}, {total_clicks}次点击) ===")
        print(f"{'搜索词':<55} {'点击':>4} {'花费':>7} {'判断':<14}")
        print("-" * 82)
        for r in click_no_order_irrelevant:
            print(f"{r['search_term'][:53]:<55} {r['clicks']:>4} \${r['spend']:>6.2f} {r['label']:<14}")

    # Step 3: Save detailed results as JSON for later use
    output = {
        'config': {
            'stop_loss': STOP_LOSS,
            'acos_red': ACOS_RED,
            'acos_yellow': ACOS_YELLOW,
            'product': PRODUCT['name'],
        },
        'aggregation': {
            'raw_rows': len(rows),
            'unique_search_terms': len(aggregated),
            'merged_terms': sum(1 for a in aggregated if a.get('_raw_row_count', 1) > 1),
        },
        'rule_screening_summary': dict(rule_counts),
        'ai_filtering_summary': dict(ai_counts),
        'observation_sweep_upgraded': observe_upgraded,
        'click_no_order_irrelevant': click_no_order_irrelevant,
        'flagged_items': [{k: v for k, v in item.items() if k != 'dimensions'} for item in flagged],
        'all_results_summary': [
            {'search_term': r['search_term'][:80], 'rule_label': r['rule_label'],
             'ai_label': r.get('ai_label', r['rule_label']),
             'clicks': r['clicks'], 'spend': r['spend'],
             'orders': r['orders'], 'sales': r['sales'],
             '_merged_from': r.get('_merged_from', 1),
             '_campaign_count': r.get('_campaign_count', 1),
             'reason': _short_reason(r)}
            for r in results
        ],
    }

    with open('output/ai_filter_results.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"\nDetailed results saved to output/ai_filter_results.json")

    # Print summary by final label
    print("\n=== Final Classification Summary ===")
    final_counts = defaultdict(int)
    for r in results:
        final_label = r.get('ai_label') or r['rule_label']
        # Normalize 🔴 and 🟡 sub-labels for summary display
        if '🔴' in final_label:
            final_label = '🔴 需否定 (含擦边词)'
        elif '🟡' in final_label:
            final_label = '🟡 需观察/警戒'
        final_counts[final_label] += 1

    for label in ['🔴 需否定 (含擦边词)', '🟡 需观察/警戒', '👀 观察', '🛡️ 核心词（承接差）', '✅ 保留']:
        count = final_counts.get(label, 0)
        if count:
            print(f"  {label}: {count}条")

    print("\nDone.")


if __name__ == '__main__':
    main()

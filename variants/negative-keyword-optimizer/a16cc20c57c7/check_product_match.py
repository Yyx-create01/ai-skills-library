#!/usr/bin/env python3
"""
Product match detector — samples new data to check if it matches current config.
Returns confidence score. Low score = likely different product → trigger Phase 0.
"""
import csv
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, 'product_config.py')
STATE_PATH = os.path.join(SCRIPT_DIR, 'output', 'product_state.json')

# This gets imported dynamically to avoid circular import issues
def get_product():
    """Read product config directly from the Python file."""
    product = {}
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        content = f.read()
    # Extract PRODUCT dict values with simple regex
    for key in ['brand', 'name', 'name_cn']:
        m = re.search(rf'"{key}":\s*"([^"]*)"', content)
        if m:
            product[key] = m.group(1)
    return product


def sample_search_terms(csv_path, n=100):
    """Read the first N search terms from a CSV file."""
    terms = []
    try:
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                term = row.get('用户搜索词', '').strip()
                if term and len(term) > 2:
                    terms.append(term.lower())
                    if len(terms) >= n:
                        break
    except Exception:
        pass
    return terms


def load_keywords():
    """Extract product_keywords and category_keywords from product_config.py."""
    keywords = []
    with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract list items from product_keywords and category_keywords
    in_section = False
    for line in content.split('\n'):
        stripped = line.strip()
        if stripped.startswith('"product_keywords"') or stripped.startswith('"category_keywords"'):
            in_section = True
            continue
        if in_section and stripped.startswith(']'):
            in_section = False
            continue
        if in_section:
            m = re.findall(r'"([^"]*)"', stripped)
            keywords.extend(m)

    return list(set(keywords))  # deduplicate


def check_match():
    """Main: check if current data matches current product config."""
    # Find the keyword CSV file (same logic as product_config.py)
    data_dir = os.path.join(SCRIPT_DIR, 'data')
    kw_files = sorted(
        [f for f in os.listdir(data_dir) if '搜索词-按词-' in f and f.endswith('.csv')],
        key=lambda f: os.path.getmtime(os.path.join(data_dir, f)),
        reverse=True
    )

    if not kw_files:
        return {'score': -1, 'reason': '无数据文件'}

    csv_path = os.path.join(data_dir, kw_files[0])
    file_mtime = os.path.getmtime(csv_path)
    file_name = kw_files[0]

    product = get_product()
    brand = product.get('brand', '')

    # Load previous state
    prev_state = {}
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, 'r', encoding='utf-8') as f:
            prev_state = json.load(f)

    prev_filename = prev_state.get('filename', '')
    prev_mtime = prev_state.get('mtime', 0)
    prev_brand = prev_state.get('brand', '')

    # Signal 1: Brand in filename
    brand_in_filename = brand.lower() in file_name.lower()

    # Signal 2: File hasn't changed (same filename + same mtime)
    # But mtime might differ slightly, so use file size as additional signal
    file_size = os.path.getsize(csv_path)
    prev_size = prev_state.get('size', 0)
    file_unchanged = (prev_filename == file_name and abs(file_mtime - prev_mtime) < 5 and file_size == prev_size)

    # Signal 3: Brand in config matches brand in filename
    brand_match = (prev_brand == brand and brand_in_filename)

    # Signal 4: Content fingerprint — sample terms and check keyword overlap
    terms = sample_search_terms(csv_path)
    keywords = load_keywords()

    if terms and keywords:
        matches = 0
        matched_terms = []
        for term in terms[:50]:  # Check first 50 terms
            for kw in keywords:
                if kw.lower() in term:
                    matches += 1
                    matched_terms.append(term[:50])
                    break
        content_score = matches / min(len(terms[:50]), 50) * 100
    else:
        content_score = 0
        matched_terms = []

    # Decision logic
    if file_unchanged:
        verdict = 'unchanged'
        confidence = 100
        reason = f'数据文件未变化 ({file_name})'
    elif brand_match and content_score >= 15:
        verdict = 'same_product'
        confidence = content_score
        reason = f'品牌匹配+内容匹配度 {content_score:.0f}% (关键词命中 {len(matched_terms)}/50)'
    elif brand_match and content_score < 15:
        verdict = 'uncertain_brand_match'
        confidence = 50
        reason = f'品牌匹配但内容匹配度仅 {content_score:.0f}% — 可能是同品牌不同产品线'
    elif not brand_match and content_score >= 25:
        verdict = 'brand_mismatch_but_content_matches'
        confidence = 60
        reason = f'品牌名不匹配但内容匹配度 {content_score:.0f}% — 可能是品牌名变更'
    elif content_score < 5 and not brand_match:
        verdict = 'likely_different_product'
        confidence = content_score
        reason = f'高置信度产品变更: 品牌名不匹配 + 内容匹配度仅 {content_score:.0f}%'
    else:
        verdict = 'uncertain'
        confidence = 30
        reason = f'信号不足: 品牌匹配={brand_match}, 内容匹配度={content_score:.0f}%'

    # Save state for next run
    new_state = {
        'filename': file_name,
        'mtime': file_mtime,
        'size': file_size,
        'brand': brand,
        'verdict': verdict,
        'content_score': round(content_score, 1),
        'sample_matches': matched_terms[:5],
    }
    with open(STATE_PATH, 'w', encoding='utf-8') as f:
        json.dump(new_state, f, ensure_ascii=False, indent=2)

    return {
        'verdict': verdict,
        'confidence': round(confidence, 1),
        'content_score': round(content_score, 1),
        'brand_in_filename': brand_in_filename,
        'file_unchanged': file_unchanged,
        'prev_product': prev_state.get('brand', '') + ' ' + product.get('name', ''),
        'current_product': brand + ' ' + product.get('name', ''),
        'reason': reason,
        'should_ask_user': verdict in ('likely_different_product', 'uncertain', 'uncertain_brand_match'),
        'sample_terms': terms[:5],
    }


if __name__ == '__main__':
    result = check_match()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print()
    if result['should_ask_user']:
        print('DECISION: 需要询问用户确认产品')
    else:
        print('DECISION: 自动跳过Phase 0，直接运行流水线')

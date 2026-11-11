#!/usr/bin/env python3
"""Product configuration — shared by all modules.
Update this file when switching products. All competitor detection adapts automatically.
"""

import glob
import os
import re
from datetime import datetime

# --- Auto-detect data files from data/ directory ---
_data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')

_kw_files = sorted(glob.glob(os.path.join(_data_dir, '*搜索词-按词-*.csv')))
_asin_files = sorted(glob.glob(os.path.join(_data_dir, '*搜索词-按ASIN-*.csv')))

DATA_KW_CSV = _kw_files[-1] if _kw_files else None
DATA_ASIN_CSV = _asin_files[-1] if _asin_files else None

# --- Parse date range from filename ---
_date_range_str = ''
_data_period_days = 90
if DATA_KW_CSV:
    _basename = os.path.basename(DATA_KW_CSV)
    _m = re.search(r'(\d{4})-(\d{4})', _basename)
    if _m:
        _now = datetime.now()
        _y = str(_now.year)
        _start = f'{_y}-{_m.group(1)[:2]}-{_m.group(1)[2:]}'
        _end = f'{_y}-{_m.group(2)[:2]}-{_m.group(2)[2:]}'
        try:
            _d1 = datetime.strptime(_start, '%Y-%m-%d')
            _d2 = datetime.strptime(_end, '%Y-%m-%d')
            _data_period_days = (_d2 - _d1).days
        except ValueError:
            pass
        _date_range_str = f'{_start} 至 {_end} ({_data_period_days}天)'

DATA_DATE_RANGE = _date_range_str
DATA_PERIOD_DAYS = _data_period_days

PRODUCT = {
    # --- Basic ---
    "brand": "haisstronica",
    "brand_variants": ["haisstronica", "hais tronica", "haistronica"],
    "competitor_brands": [],
    "name": "Nylon Spade Connector Kit (Male+Female, 120/220/420 PCS)",
    "name_cn": "尼龙铲型盒装端子（公母对插，蓝/红/黄三色）",
    "price": 15.99,           # 订单加权均价
    "margin": 0.212,          # 加权毛利率 21.2%
    "stop_loss": 3.38,        # 加权利润 ≈ $3.38
    "acos_red": "21.20%",
    "acos_yellow": "31.80%",
    "stage": "老品 (保利润)",
    "strategy": "后置否定 (保利润)",
    "goal": "保利润",

    # --- Product Keywords ---
    # 本品 = 尼龙绝缘铲型端子：公母对插，含铲型公头+母头
    # 蓝(16-14AWG)、红(22-16AWG)、黄(12-10AWG)，盒装
    "product_keywords": [
        "nylon spade connectors",
        "male female spade connectors",
        "insulated spade terminals",
        "nylon insulated connectors",
        "spade connector kit",
        "male female wire connectors",
    ],
    "category_keywords": [
        "spade connector", "spade terminal", "fork terminal",
        "male female connector", "quick disconnect connector",
        "wire connector", "crimp connector", "electrical connector",
        "terminal connector", "nylon connector",
        "automotive connector", "car wire connector",
        "blade connector", "flat blade connector",
    ],
    "always_negate_words": [
        # Auto-populated from product_type_mismatch_patterns at runtime.
        # Add only simple keywords here if needed for rule_screening fallback.
    ],
    "accessory_words": [
        "heat shrink tubing", "heat gun",
        "zip tie", "cable organizer", "wire loom",
        "electrical tape", "crimp tool",
    ],
    "spec_indicators": [
        "12-10", "16-14", "22-16", "awg", "gauge",
        "#8", "#10", "1/4", "5/16", "3/8",
        "blue", "red", "yellow",
    ],
    "use_scenarios": [
        "automotive", "auto", "car", "truck", "marine", "boat", "trailer",
        "home appliance", "refrigerator", "washer", "dryer",
        "industrial", "control panel", "relay", "plc", "motor",
        "lighting", "led", "lamp", "diy", "electrical repair", "wiring",
        "stereo", "speaker", "audio", "radio",
    ],
    "target_categories": [
        "nylon spade connector kit",
        "wire connector kit",
    ],

    # --- AI Filter Pattern Libraries (product-specific) ---
    # 本品 = 尼龙绝缘铲型端子（公母对插）
    # 匹配：尼龙/绝缘 + 铲型/叉型 + 公母对插
    # 不匹配：热缩端子、对接端子、铜鼻、环形端子、工具

    "product_type_mismatch_patterns": [
        # 对接/热缩端子（本品为尼龙铲型）
        r'butt\s*connector',           # 对接端子
        r'butt\s*splice',              # 对接接头
        r'heat\s*shrink\s*butt',       # 热缩对接
        r'heat\s*shrink\s*connector',  # 热缩连接器
        r'solder\s*seal',              # 焊锡密封
        # 环形端子（非本品）
        r'ring\s*terminal',            # 环形端子
        r'ring\s*connector',           # 环形连接器
        # 子弹头
        r'bullet\s*connector',         # 子弹头端子
        # 铜鼻/lug
        r'copper\s*lug',               # 铜鼻
        r'battery\s*lug',              # 电池铜鼻
        r'cable\s*lug',                # 电缆铜鼻
        r'aluminum\s+lug',
        r'ring\s*lug',                 # 环形铜鼻
        r'copper\s*tube\s*terminal',
        r'tubular\s*terminal',
        # 不同端子类型
        r'ferrule',                    # 管形端子
        r'bootlace',
        r'cord\s*end',
        r'wire\s*nut',                 # 接线帽
        r'twist.on',
        r'wago',
        r'lever\s*nut',
        r'flag\s*terminal',
        r'blade\s*terminal',           # 注意：blade可能被误判为铲型，需小心
        r'pin\s*terminal',
        r'pin\s*connector',
        # 工具
        r'crimping\s*tool',
        r'wire\s*crimper',
        r'lug\s*crimper',
        r'wire\s*stripper',
        r'cable\s*cutter',
        r'hydraulic\s*crimper',
        r'hammer\s*crimper',
        # 端子台/配电
        r'bus\s*bar',
        r'power\s*distribution\s*block',
        r'terminal\s*block',
        r'junction\s*box',
        r'battery\s*distribution',
        # PCB/电子
        r'breadboard',
        r'jumper\s*wire',
        r'dupont',
        r'header\s*pin',
        r'PCB\s*connector',
        r'circuit\s*board',
        r'interconnect',
        # 音频/视频/数据
        r'RCA\s*connector', r'XLR', r'audio\s*connector',
        r'speakon', r'banana\s*plug', r'HDMI',
        r'USB\s*connector', r'RJ45', r'ethernet',
        r'coaxial', r'F\s*connector', r'BNC',
        # 太阳能
        r'MC4', r'solar\s*connector\s*plug',
        # Deutsch
        r'deutsch\s*connector', r'weather\s*pack\s*connector',
        # 接地
        r'ground\s*rod', r'ground\s*bar', r'ground\s*clamp', r'ground\s*strap',
        # 线缆保护
        r'wire\s*protector', r'cable\s*protector',
        r'wire\s*loom', r'cable\s*sleeve', r'wire\s*wrap',
        r'split\s*loom', r'grommet', r'cable\s*gland', r'strain\s*relief',
        # 电池配件
        r'battery\s*switch', r'battery\s*disconnect',
        r'battery\s*isolator', r'battery\s*monitor',
        r'battery\s*charger', r'battery\s*tester',
        r'\bfuse\s*block\b', r'\bfuse\s*holder\b', r'\binline\s*fuse\b',
        r'circuit\s*breaker\b', r'ANL\s*fuse\b',
        # 公制大规格（铜鼻用）
        r'\b8mm\b', r'\b10mm\b', r'\b12mm\b', r'\b16mm\b',
        r'\b25mm\b', r'\b35mm\b', r'\b50mm\b', r'\b70mm\b', r'\b95mm\b',
        r'mm\s*stud', r'mm\s*hole', r'metric\s+lug',
    ],
    "attribute_mismatch_patterns": [
        # 裸端子/非绝缘（本品为尼龙绝缘）
        r'non.insulated',
        r'uninsulated',
        r'bare\s*copper',
        # 热缩（本品为尼龙绝缘，非热缩）
        r'heat\s*shrink',
        r'adhesive\s*lined',
        # 焊接式
        r'solder\s*connector',
        r'solder\s*seal',
        r'weld\s*on',
        # 防水（本品非防水）
        r'waterproof\s*connector',
        # 不同材质
        r'plastic\s+terminal',
        r'PVC\s+connector',
        r'zinc\s+terminal',
        r'brass\s+terminal',
        r'stainless\s+steel',
        r'aluminum\s+lug',
        r'aluminum\s+terminal',
        r'screw\s*type\s*terminal',
    ],
    "complementary_product_patterns": [
        r'heat\s*shrink\s*tubing\b(?!.*\b(?:lug|terminal|connector|spade|fork)\b)',
        r'heat\s*gun\b',
        r'wire\s*crimper\b', r'crimping\s*tool\b',
        r'hydraulic\s*crimper\b', r'hammer\s*crimper\b',
        r'battery\s*switch\b', r'battery\s*disconnect\b',
        r'battery\s*isolator\b', r'battery\s*monitor\b',
        r'battery\s*charger\b', r'battery\s*tester\b',
        r'\bfuse\s*block\b', r'\bfuse\s*holder\b', r'\binline\s*fuse\b',
        r'circuit\s*breaker\b',
        r'zip\s*tie\b',
        r'electrical\s*tape\b',
    ],
    "serp_check_patterns": [
        r'electrical\s*connector',
        r'wire\s*connector',
        r'terminal\s*connector',
        r'cable\s*connector',
        r'spade\s*connector',
        r'auto\s*connector',
    ],
}

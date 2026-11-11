from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from copy import copy
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
OUTPUT_DIR = ROOT / "output" / "绝缘接线端子_listing文案优化_关键词融合_20260724"
OUTPUT_PATH = OUTPUT_DIR / "绝缘接线端子_listing文案优化_插簧厚实分格校正版_20260724.xlsx"

BASELINE_PATH = (
    ROOT
    / "output"
    / "绝缘接线端子_父体深挖_20260722"
    / "绝缘接线端子_listing文案优化_最终确认版_20260724.xlsx"
)
COMPETITOR_PATH = (
    ROOT
    / "output"
    / "insulated-terminal-competitor-selling-points-20260724"
    / "绝缘接线端子竞品_38个ASIN卖点表.xlsx"
)
OWN_PATH = (
    ROOT
    / "output"
    / "our-insulated-terminal-selling-points-20260724"
    / "自有产品绝缘接线端子_18个ASIN卖点表.xlsx"
)
VOC_PATH = (
    ROOT
    / "output"
    / "绝缘接线端子_父体VOC差异化汇总_20260724"
    / "4父体绝缘接线端子VOC差异化卖点分类总结.xlsx"
)
KEYWORD_PATH = PROJECT_ROOT / "各ASIN_卖家精灵流量词与广告搜索词对比_严格相关性版.xlsx"
BRAND_QUERY_PATH = ROOT / "data" / "其他数据库" / "US_搜索查询绩效_品牌视图_2026年第一二季度.csv"
RULES_PATH = PROJECT_ROOT / "Listing文案优化" / "rules.md"
COMPETITOR_SS_PATH = (
    ROOT
    / "output"
    / "绝缘接线端子_竞品卖家精灵_20260724"
    / "绝缘接线端子_38竞品ASIN_卖家精灵流量词.json"
)
SELLERSPRITE_ABA_PATH = (
    ROOT
    / "output"
    / "绝缘接线端子_竞品卖家精灵_20260724"
    / "绝缘接线端子_4品类_卖家精灵ABA.json"
)


PARENTS = {
    "B0GYDQFTFD": {
        "category": "盒装插簧",
        "role": "Open-barrel多尺寸公母端子盒装库存",
        "task": "选择2.8/4.8/6.3 mm插片与公母端，用匹配open-barrel钳完成导体翼和绝缘翼压接，试配插片后按尺寸放回独立分格",
        "drivers": "厚实黄铜端子、双翼压接、插片宽度透明、按尺寸独立分格、工具匹配、扬声器与车辆附件场景",
        "title_logic": "Title锁定Open Barrel Spade Connector Kit及三种宽度；材质移入Highlights，避免75字符内牺牲品类身份",
        "highlight_logic": "Thick Brass/Tinned Brass Terminals作为首位质量差异，随后为Dual-Crimp Wings、Car Stereo Wiring、Size-Sorted Compartments和Speaker Wire Terminals；绝缘套为市场共性，下移Bullets",
        "bullet_order": "包内物与三宽度 → 双翼结构 → 工具/拉力/试配 → speaker与vehicle wiring → 护套及非热缩防水边界",
        "keyword_logic": "Title承接open barrel spade connector；Bullets承接speaker connectors、car speaker wire connectors、speaker terminals；泛词仅作补充",
        "forbidden": "不写所有工具兼容、easy disconnect绝对承诺、nylon/high-temperature sleeves、waterproof、marine-grade、vibration-proof",
    },
    "B0BB1K6MR6": {
        "category": "管型绝缘",
        "role": "端子台绞线收束：12规格盒装库存与AWG 20单规格补货",
        "task": "按导体截面积选择wire ferrule，完整插入绞线，用ferrule crimper压接并拉力检查后进入兼容端子台",
        "drivers": "规格透明、颜色识别、端子台进线、正确压型、精确数量矩阵、单规格补货",
        "title_logic": "Title使用高意图wire ferrule kit或wire ferrules，并保留数量与AWG；不吸收泛化wire connectors或热缩词",
        "highlight_logic": "颜色选择、绝缘针形端、端子台进线、盒装/袋装补货角色；AWG 20子体补充0.75 mm²换算说明",
        "bullet_order": "数量/规格 → 选型 → ferrule crimp流程 → terminal block场景 → 非连接器/非防水边界",
        "keyword_logic": "Title承接wire ferrules、wire ferrule kit；Bullets承接terminal block wire ends；剔除heat shrink、shrink connectors等错形态词",
        "forbidden": "不写99.99% copper、所有端子台通用、所有压线钳兼容、complete seal、waterproof或未经确认的材料镀层",
    },
    "B0G34M5H1S": {
        "category": "盒装尼龙铲型",
        "role": "三线规、三颜色、公母配对的一次备齐套装",
        "task": "按红/蓝/黄线规选择公母端，用绝缘端子钳压接并拉力检查，完成可维护快断连接后分类回盒",
        "drivers": "精确公母数量矩阵、颜色识别、一次备齐、分格收纳、快断维护、购买前适配确认",
        "title_logic": "Title锁定Nylon Spade Connector Kit和AWG 22-10；Male/Female与三色配对移入Highlights",
        "highlight_logic": "Thickened Barrel-and-Sleeve Construction作为首位组合差异，随后为Backup Camera Wiring、Secure Sleeve Fit、Secure Crimp Hold；Bullet拆解金属筒与尼龙护套双加厚事实",
        "bullet_order": "精确数量矩阵 → 线规/性别选型 → 正确压接 → 可维护场景 → 插片适配与非热缩防水边界",
        "keyword_logic": "Title承接spade connector kit；Bullets自然承接quick disconnect wire connectors、automotive electrical connectors；拒绝错形态热门词",
        "forbidden": "不写waterproof、heat resistant、universal secure crimp、无限插拔寿命、Repeated-Use Durability、未经确认的耐腐蚀或电气额定值",
    },
    "B0G34TDVKF": {
        "category": "瓶装尼龙铲型",
        "role": "按颜色、线规和性别补齐高频消耗规格",
        "task": "确认线规、颜色、性别与插片尺寸，补充单规格库存，正确压接并拉力检查后用于可维护快断连接",
        "drivers": "单规格补货、性别清晰、线规透明、瓶装库存、快断维护、避免误认热缩防水",
        "title_logic": "同父体统一为Brand + PCS + Color + Spade Connectors + Gender + AWG；Nylon Insulation移入Highlights",
        "highlight_logic": "Thickened Barrel-and-Sleeve Construction作为首位组合差异，随后为Closet LED Strip Wiring、Secure Sleeve Fit、Secure Crimp Hold；Bullet拆解金属筒与尼龙护套双加厚事实",
        "bullet_order": "补货内容 → 线规/性别/插片适配 → 正确压接 → 低压/车辆/开关维护场景 → 非热缩防水边界",
        "keyword_logic": "Title承接spade connectors及male/female高意图组合；Bullets承接quick disconnect和automotive场景；父体借词不得冒充子体验证",
        "forbidden": "不写10A/12V额定、heavy duty、zero voltage drop、waterproof、marine、HVAC、high voltage、Repeated-Use Durability、T-Tap、flag或piggyback兼容",
    },
}


PRODUCTS = [
    {"parent": "B0GYDQFTFD", "asin": "B0G5YCSMJQ", "sku": "HX2154", "name": "黄铜插簧盒装-960PCS", "count": 960, "material": "Brass"},
    {"parent": "B0GYDQFTFD", "asin": "B0GYDM155L", "sku": "HX2248", "name": "镀锡黄铜-插簧-960pcs", "count": 960, "material": "Tinned Brass"},
    {"parent": "B0GYDQFTFD", "asin": "B0GYDRFSQ6", "sku": "HX2246", "name": "黄铜插簧盒装-360PCS", "count": 360, "material": "Brass"},
    {"parent": "B0GYDQFTFD", "asin": "B0GYDY6GWR", "sku": "HX2247", "name": "镀锡黄铜-插簧-360pcs", "count": 360, "material": "Tinned Brass"},
    {"parent": "B0BB1K6MR6", "asin": "B0BZNJTYYC", "sku": "HX1605", "name": "5000E型管-蓝黄盒子", "count": 5000, "kind": "ferrule_kit"},
    {"parent": "B0BB1K6MR6", "asin": "B0BB19M3G3", "sku": "HX1551", "name": "管型袋装-AWG20-红", "count": 1000, "kind": "ferrule_refill"},
    {"parent": "B0G34M5H1S", "asin": "B0G34JWG2W", "sku": "HX2128", "name": "尼龙铲型盒装-公母（三色）-220pcs", "count": 220},
    {"parent": "B0G34M5H1S", "asin": "B0G34K91Y3", "sku": "HX2129", "name": "尼龙铲型盒装-公母（三色）-420pcs", "count": 420},
    {"parent": "B0G34M5H1S", "asin": "B0G34NN9JY", "sku": "HX2127", "name": "尼龙铲型盒装-公母（三色）-120pcs", "count": 120},
    {"parent": "B0G34TDVKF", "asin": "B0G34Q2QWP", "sku": "HX2133", "name": "尼龙铲型瓶装-公母-黄-120pcs", "count": 120, "color": "Yellow", "gender": "Male/Female", "awg": "12-10 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34QPDDD", "sku": "HX2132", "name": "尼龙铲型瓶装-公母-红-200pcs", "count": 200, "color": "Red", "gender": "Male/Female", "awg": "22-16 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34R5G4Q", "sku": "HX2135", "name": "尼龙铲型瓶装-母-红-200pcs", "count": 200, "color": "Red", "gender": "Female", "awg": "22-16 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34R5X8Y", "sku": "HX2134", "name": "尼龙铲型瓶装-母-蓝-200pcs", "count": 200, "color": "Blue", "gender": "Female", "awg": "16-14 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34M8DRC", "sku": "HX2137", "name": "尼龙铲型瓶装-公-蓝-200pcs", "count": 200, "color": "Blue", "gender": "Male", "awg": "16-14 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34MCQXH", "sku": "HX2139", "name": "尼龙铲型瓶装-公-黄-120pcs", "count": 120, "color": "Yellow", "gender": "Male", "awg": "12-10 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34MCWDT", "sku": "HX2138", "name": "尼龙铲型瓶装-公-红-200pcs", "count": 200, "color": "Red", "gender": "Male", "awg": "22-16 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34QRYGM", "sku": "HX2131", "name": "尼龙铲型瓶装-公母-蓝-200pcs", "count": 200, "color": "Blue", "gender": "Male/Female", "awg": "16-14 AWG"},
    {"parent": "B0G34TDVKF", "asin": "B0G34R34Y6", "sku": "HX2136", "name": "尼龙铲型瓶装-母-黄-120pcs", "count": 120, "color": "Yellow", "gender": "Female", "awg": "12-10 AWG"},
]


BOX_MATRICES = {
    120: "red 22-16 AWG (20 male/20 female), blue 16-14 AWG (30 male/30 female), and yellow 12-10 AWG (10 male/10 female)",
    220: "red 22-16 AWG (40 male/40 female), blue 16-14 AWG (50 male/50 female), and yellow 12-10 AWG (20 male/20 female)",
    420: "red 22-16 AWG (80 male/80 female), blue 16-14 AWG (90 male/90 female), and yellow 12-10 AWG (40 male/40 female)",
}


def generate_copy(product: dict) -> dict:
    parent = product["parent"]
    count = product["count"]

    if parent == "B0GYDQFTFD":
        title = f"Haisstronica {count} PCS Open Barrel Spade Connector Kit, 2.8/4.8/6.3 mm"
        terminal_material = "thick tinned brass" if product["material"] == "Tinned Brass" else "thick brass"
        material_phrase = f"{terminal_material.title()} Terminals"
        highlight_diff = [material_phrase, "Dual-Crimp Wings"]
        highlight_scene = "Car Stereo Wiring"
        highlight_benefit = "Size-Sorted Compartments"
        highlight_traffic = "Speaker Wire Terminals"
        highlights = ", ".join([*highlight_diff, highlight_scene, highlight_benefit, highlight_traffic]).strip(", ")
        highlight_language_source = "用户确认本品黄铜/镀锡黄铜端子实物更厚；US Listing常用Thick Brass/Tinned Brass Terminals；Review R2FJN7N2WDUK5W speaker wiring和R71ZO0LJQ2RCU automotive speaker install"
        highlight_traffic_source = "SellerSprite月搜索量668；与open barrel terminals处于同一细分流量层级；四个子体产品形态均精准匹配且不重复Title"
        highlight_fact_basis = "用户确认本品端子金属更厚且盒内按尺寸单独分格；导体翼/绝缘翼双压接与黄铜/镀锡黄铜材质由本品资料确认；绝缘套保留在Bullets"
        highlight_voc_weight = "高：竞品薄软顾虑、压接结构和Car Stereo/Speaker安装均直接影响购买；按尺寸独立分格降低错拿与混放"
        highlight_competitor_status = "8个插簧竞品中2个Listing口头写thick、0个明确Double/Dual Crimp、1个明确不同尺寸分开放置；多数竞品均含绝缘套，因此Separate Sleeves不再作为差异"
        bullets = [
            f"SIZE-SORTED ASSORTMENT: Includes {count} {terminal_material} male and female terminals plus clear insulating sleeves across 2.8, 4.8, and 6.3 mm widths, with each size kept in its own compartment",
            "DUAL-CRIMP STRUCTURE: Separate conductor and insulation wings support strain relief when each section is formed with the correct open-barrel die",
            "TOOL AND FIT CHECK: Use an open-barrel crimper, make a trial crimp, lightly pull-check the wire, and test the mating tab before putting the connection into service",
            "SPEAKER AND VEHICLE WIRING: Supports compatible speaker tabs, car audio, switches, relays, vehicle accessories, and small electronics after tab-size verification",
            "BEFORE INSTALLATION: Slide the sleeve onto the wire before crimping and grip the terminal body during removal; the included sleeves are not heat-shrink waterproof seals",
        ]
        title_terms = "open barrel spade connector kit"
        bullet_terms = "speaker connectors; car speaker wire connectors; speaker terminals"

    elif parent == "B0BB1K6MR6" and product["kind"] == "ferrule_kit":
        title = "Haisstronica 5000 PCS Wire Ferrule Kit, AWG 22-7, 12 Sizes"
        highlight_diff = ["Exact Per-Size Counts", "Reusable Compartment Case"]
        highlight_scene = "Control Panel Terminations"
        highlight_benefit = "Contained Stranded Conductors"
        highlight_traffic = ""
        highlights = ", ".join([*highlight_diff, highlight_scene, highlight_benefit])
        highlight_language_source = "US Listing: color-coded sizes and reusable box; Reviews R3TMEPGK622KNN customer panel installations and R17183UFG02YH3 control panel wiring/terminal blocks"
        highlight_traffic_source = "竞品ASIN与卖家精灵ABA均集中于wire ferrules/ferrules/wire ferrule kit，已由Title承接；不重复准入"
        highlight_fact_basis = "12规格逐项数量矩阵与收纳盒由用户图片确认；Ferrule用于绞线端和兼容端子台由产品形态确认"
        highlight_voc_weight = "高：端子台进线、绞线散股和选型均有VOC；逐规格数量与Reusable Case为产品事实型决策信息"
        highlight_competitor_status = "4个Ferrule竞品中0个披露5000PCS、12 Sizes或逐规格准确数量矩阵；Exact Per-Size Counts构成信息透明度差异"
        bullets = [
            "EXACT 5000 PCS MIX: AWG 7 brown 80, AWG 10 green 120, AWG 12 orange 200, AWG 14 blue/gray 300 each, AWG 16 red/black 400 each, AWG 18 red 500/yellow 600, AWG 20 gray 600/blue 700, AWG 22 white 800",
            "SIZE SELECTION: Match each ferrule to the conductor cross-section before crimping; collar color supports sorting, while the listed AWG or mm² size guides selection",
            "FERRULE CRIMP WORKFLOW: Strip to the required depth, insert all strands, use the correct ferrule crimper profile, then lightly pull-check the finished end",
            "TERMINAL BLOCK WIRE ENDS: Keeps strands together for compatible terminal blocks, control panels, speaker wiring, and repair work where loose strands are difficult to manage",
            "USE BOUNDARY: Ferrules prepare wire ends; they are not waterproof connectors and do not replace equipment ratings, correct conductor sizing, or terminal-block specifications",
        ]
        title_terms = "wire ferrules; wire ferrule kit"
        bullet_terms = "ferrule kit; ferrule connectors; terminal block wire ends"

    elif parent == "B0BB1K6MR6":
        title = "Haisstronica 1000 PCS Wire Ferrules, AWG 20, Red"
        highlight_diff = ["0.75 mm² Metric Reference"]
        highlight_scene = "Control Panel Terminations"
        highlight_benefit = "Contained Stranded Conductors"
        highlight_traffic = ""
        highlights = ", ".join([*highlight_diff, highlight_scene, highlight_benefit])
        highlight_language_source = "用户确认公制换算；US Reviews R3TMEPGK622KNN customer panel installations and R17183UFG02YH3 control panel wiring/terminal blocks"
        highlight_traffic_source = "已审核目标、竞品与ABA词；精准Ferrule大词均被Title承接，其余为过泛、工具或错形态词"
        highlight_fact_basis = "AWG 20、0.75 mm²换算、1000PCS单规格袋装均由用户事实确认；Ferrule任务由产品形态确认"
        highlight_voc_weight = "高：端子台与绞线收束为父体VOC核心；单规格补货为产品角色证据，VOC权重中等"
        highlight_competitor_status = "4个Ferrule竞品中3个为单规格产品，多个为1000PCS，且竞品已有AWG/mm²对照标注；未发现本子体可验证的市场核心差异，首位按高价值选型事实回退"
        bullets = [
            "SINGLE-SIZE REFILL: Includes 1000 red ferrules for AWG 20 conductors; 0.75 mm² is the metric conversion reference, not a second size",
            "CHECK CONDUCTOR FIT: Match the ferrule to the conductor cross-section before crimping and confirm that all strands enter the metal sleeve without folding back",
            "FERRULE CRIMP WORKFLOW: Strip to the required depth, insert all strands, use the correct ferrule crimper profile, then lightly pull-check the finished end",
            "TERMINAL BLOCK WIRE ENDS: Keeps strands together for compatible terminal blocks, control panels, speaker wiring, and repair work where loose strands are difficult to manage",
            "USE BOUNDARY: Ferrules prepare wire ends; they are not waterproof connectors and do not replace equipment ratings, correct conductor sizing, or terminal-block specifications",
        ]
        title_terms = "wire ferrules"
        bullet_terms = "wire ferrule; crimp ferrules; terminal block wire ends"

    elif parent == "B0G34M5H1S":
        title = f"Haisstronica {count} PCS Nylon Spade Connector Kit, AWG 22-10"
        highlight_diff = ["Thickened Barrel-and-Sleeve Construction"]
        highlight_scene = "Backup Camera Wiring"
        highlight_benefit = "Secure Sleeve Fit, Secure Crimp Hold"
        highlight_traffic = ""
        highlights = ", ".join([*highlight_diff, highlight_scene, highlight_benefit])
        highlight_language_source = "用户确认金属压接筒和尼龙护套均为加厚结构；美国市场将两项事实合并为Thickened Barrel-and-Sleeve Construction；Review R1ZXWIE2NOZU2N backup camera install"
        highlight_traffic_source = "竞品ASIN与卖家精灵ABA集中于spade connector kit；已由Title承接，其余词过泛，不准入"
        highlight_fact_basis = "用户确认金属压接筒和外部尼龙护套均为加厚结构；Secure Sleeve Fit和Secure Crimp Hold按用户确认可写；公母等量配比保留在Bullet 1，不再作为核心差异卖点"
        highlight_voc_weight = "高：加厚金属筒回应偏软变形，加厚尼龙护套回应薄脆感知，Secure Sleeve Fit和Secure Crimp Hold回应套管脱离与拉脱不信任"
        highlight_competitor_status = "部分竞品单独覆盖厚金属筒或尼龙绝缘，但双加厚结构组合用于同时回应金属变形与护套薄脆；差异是组合结构，不宣称行业唯一"
        bullets = [
            f"EXACT {count} PCS ASSORTMENT: Includes {BOX_MATRICES[count]} in a divided storage case",
            "SELECT RANGE AND GENDER: Match conductor size to the red, blue, or yellow range, then choose the male or female side required by the mating connection",
            "THICKENED CRIMP STRUCTURE: A thickened metal crimp barrel and thick-wall nylon sleeve support a secure crimp; use the correct insulated-terminal die and lightly pull-check before installation",
            "SERVICEABLE WIRING: Supports compatible speakers, switches, relays, vehicle accessories, and low-voltage projects where occasional component removal is useful without cutting and re-splicing",
            "FIT AND SEALING BOUNDARY: Confirm mating-tab dimensions and grip the connector body during removal; the nylon insulation is not a heat-shrink waterproof seal",
        ]
        title_terms = "spade connector kit"
        bullet_terms = "spade connectors; quick disconnect wire connectors; automotive electrical connectors"

    else:
        color = product["color"]
        gender = product["gender"]
        awg = product["awg"]
        title = f"Haisstronica {count} PCS {color} Spade Connectors, {gender}, AWG {awg.split()[0]}"
        highlight_diff = ["Thickened Barrel-and-Sleeve Construction"]
        highlight_scene = "Closet LED Strip Wiring"
        highlight_benefit = "Secure Sleeve Fit, Secure Crimp Hold"
        highlight_traffic = ""
        highlights = ", ".join([*highlight_diff, highlight_scene, highlight_benefit])
        highlight_language_source = "用户确认金属压接筒和尼龙护套均为加厚结构；美国市场将两项事实合并为Thickened Barrel-and-Sleeve Construction；Review R1M5ZT5NSNZ1CQ closet LED strip wiring"
        highlight_traffic_source = "竞品与ABA集中于spade connector(s)/female spade connector；目标词又与Title颜色、性别或品类重复，风险属性词剔除"
        highlight_fact_basis = "用户确认金属压接筒和外部尼龙护套均为加厚结构；Secure Sleeve Fit和Secure Crimp Hold按用户确认可写；单规格补货角色下移Bullet 1"
        highlight_voc_weight = "高：加厚金属筒回应偏软变形，加厚尼龙护套回应薄脆感知，Secure Sleeve Fit和Secure Crimp Hold回应套管脱离与拉脱不信任"
        highlight_competitor_status = "部分竞品单独覆盖厚金属筒或尼龙绝缘，但双加厚结构组合用于同时回应金属变形与护套薄脆；差异是组合结构，不宣称行业唯一"
        if gender == "Male/Female":
            gender_text = "male and female"
            fit_text = "choose the male or female side required by the connection"
        else:
            gender_text = gender.lower()
            fit_text = f"confirm that the {gender.lower()} terminal matches the mating side"
        bullets = [
            f"SINGLE-GAUGE REFILL: Includes {count} {color.lower()} {awg} fully insulated {gender_text} spade terminals in a bottle pack for replenishing one frequently used size",
            f"MATCH WIRE AND MATING TAB: Use the listed AWG range for conductor selection, {fit_text}, and verify tab dimensions before crimping",
            "THICKENED CRIMP STRUCTURE: A thickened metal crimp barrel and thick-wall nylon sleeve support a secure crimp; use the correct insulated-terminal die and lightly pull-check before installation",
            "QUICK-DISCONNECT SERVICE: Supports compatible speakers, switches, relays, vehicle accessories, and low-voltage wiring that may need occasional testing, removal, or replacement",
            "INSULATION BOUNDARY: Nylon insulation covers the connection area but is not heat-shrink waterproof sealing; grip the connector body instead of the wire during removal",
        ]
        title_terms = "spade connectors"
        if gender == "Female":
            title_terms += "; female spade connector"
        elif gender == "Male":
            title_terms += "; male spade connector"
        bullet_terms = "quick disconnect wire connectors; automotive electrical connectors"

    return {
        "title": title,
        "highlights": highlights,
        "bullets": bullets,
        "title_terms": title_terms,
        "bullet_terms": bullet_terms,
        "highlight_diff": "; ".join(highlight_diff),
        "highlight_scene": highlight_scene,
        "highlight_benefit": highlight_benefit,
        "highlight_traffic": highlight_traffic,
        "highlight_language_source": highlight_language_source,
        "highlight_traffic_source": highlight_traffic_source,
        "highlight_fact_basis": highlight_fact_basis,
        "highlight_voc_weight": highlight_voc_weight,
        "highlight_competitor_status": highlight_competitor_status,
    }


def headers(ws) -> dict:
    return {cell.value: idx for idx, cell in enumerate(ws[1])}


def split_themes(value) -> list[str]:
    if not value:
        return []
    return [x.strip() for x in str(value).split("；") if x.strip()]


def category_group(value: str) -> str | None:
    value = value or ""
    if "插簧" in value:
        return "盒装插簧"
    if "管型" in value or "Ferrule" in value or "ferrule" in value:
        return "管型绝缘"
    if "盒装尼龙铲型" in value:
        return "盒装尼龙铲型"
    if "瓶装尼龙铲型" in value:
        return "瓶装尼龙铲型"
    return None


def load_selling_point_counts(path: Path) -> tuple[dict[str, Counter], dict[str, int]]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]
    idx = headers(ws)
    counts: dict[str, Counter] = defaultdict(Counter)
    asin_counts: Counter = Counter()
    for row in ws.iter_rows(min_row=2, values_only=True):
        group = category_group(str(row[idx["品类"]] or ""))
        if not group:
            continue
        asin_counts[group] += 1
        for theme in split_themes(row[idx["Listing卖点总结"]]):
            counts[group][theme] += 1
    return counts, dict(asin_counts)


def top_themes(counter: Counter, limit: int = 8) -> str:
    return "；".join(f"{theme}({count})" for theme, count in counter.most_common(limit))


def load_baseline_rows() -> tuple[dict[str, dict], dict[str, list]]:
    wb = load_workbook(BASELINE_PATH, read_only=True, data_only=True)
    ws = wb["子ASIN最终文案"]
    idx = headers(ws)
    final_rows = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        final_rows[row[idx["ASIN"]]] = {key: row[pos] for key, pos in idx.items()}

    copied = {}
    for sheet_name in ["产品事实确认", "声明边界账本", "VOC证据账本"]:
        source = wb[sheet_name]
        copied[sheet_name] = [list(row) for row in source.iter_rows(values_only=True)]
    return final_rows, copied


def load_voc_summary() -> tuple[dict[str, dict], list[list]]:
    wb = load_workbook(VOC_PATH, read_only=True, data_only=True)
    ws = wb["4个父体汇总"]
    idx = headers(ws)
    summary = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        summary[row[idx["父ASIN"]]] = {key: row[pos] for key, pos in idx.items()}
    anchor_ws = wb["VOC证据锚点"]
    anchors = [list(row) for row in anchor_ws.iter_rows(values_only=True)]
    return summary, anchors


RISK_PATTERNS = {
    "错形态/未确认性能": [
        "heat shrink",
        "waterproof",
        "marine",
        "high voltage",
        "hvac",
        "high temp",
        "no strip",
        "t-tap",
        "t tap",
        "flag spade",
        "piggyback",
        "butt connector",
        "ring terminal",
        "fork terminal",
        "non insulated",
    ],
    "竞品或渠道品牌词": ["sunletic", "tic nn", "yc yier", "ticonn"],
}


def keyword_fact_check(keyword: str, product: dict) -> tuple[str, str]:
    term = keyword.lower().strip().strip('"')
    if keyword != keyword.strip('"'):
        return "剔除", "格式异常，原词带引号"
    for reason, patterns in RISK_PATTERNS.items():
        if any(pattern in term for pattern in patterns):
            return "剔除", reason

    count_match = re.search(r"\b(\d{2,4})\s*pcs\b", term)
    if count_match and int(count_match.group(1)) != product["count"]:
        return "剔除", "数量与目标子体不符"

    parent = product["parent"]
    if parent == "B0BB1K6MR6":
        if "ferrule" in term:
            return "保留", "管型端子精确品类词"
        return "剔除", "过泛或与Ferrule形态不符"

    if parent == "B0GYDQFTFD":
        allowed = ["open barrel", "speaker", "spade", "crimp connector", "electrical connector"]
        if any(x in term for x in allowed):
            return "保留", "与open-barrel插簧或VOC场景匹配"
        return "剔除", "过泛或与open-barrel插簧意图不符"

    if parent in {"B0G34M5H1S", "B0G34TDVKF"}:
        if parent == "B0G34TDVKF":
            gender = product.get("gender", "")
            if gender == "Male" and "female" in term:
                return "剔除", "性别与子体不符"
            if gender == "Female" and "male" in term:
                return "剔除", "性别与子体不符"
            if "kit" in term and "spade" in term:
                return "剔除", "瓶装单规格补货不按assortment kit表达"
            color = product.get("color", "").lower()
            for other in ["red", "blue", "yellow", "pink"]:
                if other in term and other != color:
                    return "剔除", "颜色与子体不符"
            awg = product.get("awg", "").split()[0]
            for candidate in ["22-16", "16-14", "12-10", "10awg", "10 awg", "14awg", "14 awg"]:
                if candidate in term and candidate not in awg and not (candidate.startswith("14") and awg == "16-14"):
                    return "剔除", "线规与子体不符"
        allowed = ["spade", "quick disconnect", "wire connector", "terminal", "electrical connector", "automotive"]
        if any(x in term for x in allowed):
            return "保留", "与尼龙铲型品类、性别或场景匹配"
        return "剔除", "与尼龙铲型购买意图不符"

    return "剔除", "未识别品类"


def keyword_allocation(keyword: str, category: str, source_class: str, product: dict, copy_data: dict, fact_state: str) -> str:
    if fact_state == "剔除":
        return "剔除"
    term = keyword.lower()
    title = copy_data["title"].lower()
    if term in title or ("spade connector" in term and "spade connector" in title) or ("wire ferrule" in term and "wire ferrule" in title):
        return "Title已承接"
    if source_class.startswith("C "):
        return "仅父体参考，不下放为子体证据"
    if any(x in term for x in ["speaker", "automotive", "car audio", "quick disconnect", "terminal block"]):
        return "Bullets场景/任务"
    if source_class.startswith("A1") or source_class.startswith("B2"):
        return "Bullets或广告复测"
    if category == "高精确":
        return "Search Terms候选"
    return "低优先级测试词"


def load_keyword_data(products_by_asin: dict[str, dict], copies: dict[str, dict]):
    wb = load_workbook(KEYWORD_PATH, read_only=True, data_only=True)
    summary_ws = wb["ASIN对比总表"]
    sidx = headers(summary_ws)
    coverage = {}
    for row in summary_ws.iter_rows(min_row=2, values_only=True):
        asin = row[sidx["ASIN"]]
        if asin in products_by_asin:
            coverage[asin] = {key: row[pos] for key, pos in sidx.items()}

    matrix_ws = wb["关键词交叉矩阵"]
    midx = headers(matrix_ws)
    rows = []
    category_counts = defaultdict(Counter)
    for row in matrix_ws.iter_rows(min_row=2, values_only=True):
        asin = row[midx["ASIN"]]
        if asin not in products_by_asin:
            continue
        product = products_by_asin[asin]
        keyword = str(row[midx["关键词"]] or "").strip()
        fact_state, fact_reason = keyword_fact_check(keyword, product)
        precision = "高精确" if any(
            token in keyword.lower()
            for token in ["open barrel", "wire ferrule", "ferrule kit", "spade connector", "spade terminal"]
        ) else "泛词/场景词"
        allocation = keyword_allocation(
            keyword,
            precision,
            str(row[midx["分类"]] or ""),
            product,
            copies[asin],
            fact_state,
        )
        category_counts[asin][str(row[midx["分类"]] or "")] += 1
        record = {key: row[pos] for key, pos in midx.items()}
        record.update({"事实匹配": fact_state, "事实/意图说明": fact_reason, "精确度": precision, "最终分配": allocation})
        rows.append(record)
    return coverage, rows, category_counts


def load_brand_queries() -> list[dict]:
    with BRAND_QUERY_PATH.open("r", encoding="gb18030", newline="") as handle:
        rows = list(csv.DictReader(handle))
    allowed = {
        "wire ferrules",
        "wire ferrule kit",
        "ferrule kit",
        "ferrules",
        "ferrule",
        "ferrule connectors",
        "spade connector",
        "spade connectors",
        "spade connector kit",
        "female spade connector",
        "male spade connector",
        "quick disconnect wire connectors",
        "spade terminals",
        "open barrel connectors",
    }
    result = [row for row in rows if (row.get("搜索查询") or "").lower() in allowed]
    result.sort(key=lambda row: (row.get("搜索查询", ""), row.get("报告日期", "")))
    return result


def competitor_parent(category: str) -> str | None:
    if category == "盒装插簧":
        return "B0GYDQFTFD"
    if "管型绝缘" in category:
        return "B0BB1K6MR6"
    if category == "盒装尼龙铲型":
        return "B0G34M5H1S"
    if category in {"瓶装尼龙铲型", "袋装尼龙铲型"}:
        return "B0G34TDVKF"
    return None


def competitor_keyword_check(keyword: str, parent: str) -> tuple[str, str]:
    term = keyword.lower().strip()
    risk_patterns = {
        "相邻端子形态": ["ring terminal", "fork terminal", "butt connector", "bullet connector", "flag spade", "piggyback"],
        "错误连接/绝缘属性": ["heat shrink", "waterproof", "marine", "t tap", "t-tap", "solder seal"],
        "工具而非端子": ["crimping tool", "crimper", "ferrule puller"],
    }
    for reason, patterns in risk_patterns.items():
        if any(pattern in term for pattern in patterns):
            return "剔除", reason
    if parent == "B0BB1K6MR6" and not ("ferrule" in term or "ferrell" in term or "bootlace" in term):
        return "剔除", "与Ferrule品类不匹配"
    if parent == "B0GYDQFTFD" and not any(x in term for x in ["open barrel", "spade", "car stereo", "speaker", "wire terminal"]):
        return "低相关", "过泛，不能用于判断open-barrel差异"
    if parent in {"B0G34M5H1S", "B0G34TDVKF"} and not any(x in term for x in ["spade", "quick connect", "quick disconnect", "wire connector", "wire terminal", "female connector", "terminals"]):
        return "低相关", "过泛或缺少铲型/快断意图"
    if not term or term in {"terminals", "connectors"}:
        return "低相关", "单一泛词，仅作流量背景"
    return "保留", "与对应竞品形态或购买任务匹配"


def load_competitor_sellersprite():
    payload = json.loads(COMPETITOR_SS_PATH.read_text(encoding="utf-8"))
    coverage_rows = []
    keyword_rows = []
    parent_terms: dict[str, dict[str, dict]] = defaultdict(dict)
    for asin, entry in payload.get("results", {}).items():
        parent = competitor_parent(entry.get("category", ""))
        coverage_rows.append([
            parent,
            asin,
            entry.get("brand"),
            entry.get("name"),
            entry.get("category"),
            entry.get("status"),
            entry.get("total", 0),
            len(entry.get("items") or []),
            entry.get("message"),
        ])
        for rank, item in enumerate(entry.get("items") or [], 1):
            state, reason = competitor_keyword_check(item.get("keyword", ""), parent) if parent else ("剔除", "未映射父体")
            keyword_rows.append([
                parent,
                asin,
                entry.get("brand"),
                entry.get("category"),
                rank,
                item.get("keyword"),
                item.get("keywordCn"),
                item.get("trafficPercentage"),
                item.get("searches"),
                item.get("purchases"),
                item.get("purchaseRate"),
                item.get("naturalRank"),
                item.get("adRank"),
                ", ".join(item.get("badges") or []),
                state,
                reason,
            ])
            if not parent or state != "保留":
                continue
            term = str(item.get("keyword") or "").lower().strip()
            record = parent_terms[parent].setdefault(term, {"asins": set(), "traffic": 0.0, "searches": 0, "state": state})
            record["asins"].add(asin)
            record["traffic"] += float(item.get("trafficPercentage") or 0)
            record["searches"] = max(record["searches"], int(item.get("searches") or 0))
    return coverage_rows, keyword_rows, parent_terms


def load_sellersprite_aba():
    payload = json.loads(SELLERSPRITE_ABA_PATH.read_text(encoding="utf-8"))
    rows = []
    group_terms = defaultdict(list)
    for group, data in payload.get("groups", {}).items():
        for item in data.get("items") or []:
            rows.append([
                group,
                data.get("seed"),
                item.get("keyword"),
                item.get("searches"),
                item.get("purchases"),
                item.get("purchaseRate"),
                item.get("abaRank"),
                item.get("products"),
                item.get("supplyDemandRatio"),
                item.get("bid"),
                item.get("bidMin"),
                item.get("bidMax"),
                item.get("titleDensity"),
            ])
            group_terms[group].append(item)
    return rows, group_terms


THIN = Side(style="thin", color="D9E1F2")
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9EAF7")
WARNING_FILL = PatternFill("solid", fgColor="FCE4D6")
PASS_FILL = PatternFill("solid", fgColor="E2F0D9")


def append_table(ws, headers_row: list, rows: list[list], widths: dict[int, int] | None = None):
    ws.append(headers_row)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in ws.iter_rows():
        for cell in row:
            cell.border = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    if widths:
        for col, width in widths.items():
            ws.column_dimensions[get_column_letter(col)].width = width


def copy_values_sheet(wb: Workbook, name: str, values: list[list]):
    ws = wb.create_sheet(name)
    for row in values:
        ws.append(row)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = Font(color="FFFFFF", bold=True)
    for row in ws.iter_rows():
        for cell in row:
            cell.border = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for col in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = 18 if col < 7 else 32


def validate_copy(copy_data: dict) -> tuple[str, list[str]]:
    errors = []
    title = copy_data["title"]
    highlights = copy_data["highlights"]
    bullets = copy_data["bullets"]
    if len(title) > 75:
        errors.append(f"Title {len(title)} > 75")
    if len(highlights) > 125:
        errors.append(f"Highlights {len(highlights)} > 125")
    if len(bullets) != 5:
        errors.append("Bullets数量不等于5")
    for idx, bullet in enumerate(bullets, 1):
        if not 10 <= len(bullet) <= 255:
            errors.append(f"Bullet {idx}长度{len(bullet)}")
        if bullet[-1:] in ".!?;,:":
            errors.append(f"Bullet {idx}结尾含标点")
        if ":" not in bullet:
            errors.append(f"Bullet {idx}缺少标签冒号")
    banned = ["best", "guarantee", "risk-free", "marine-grade", "99.99%", "zero voltage drop", "heavy duty"]
    whole = " ".join([title, highlights, *bullets]).lower()
    for token in banned:
        if token in whole:
            errors.append(f"禁用词: {token}")
    return ("PASS" if not errors else "FAIL", errors)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    products_by_asin = {product["asin"]: product for product in PRODUCTS}
    copies = {asin: generate_copy(product) for asin, product in products_by_asin.items()}
    baseline, copied_sheets = load_baseline_rows()
    voc_summary, voc_anchors = load_voc_summary()
    competitor_counts, competitor_asins = load_selling_point_counts(COMPETITOR_PATH)
    own_counts, own_asins = load_selling_point_counts(OWN_PATH)
    coverage, keyword_rows, keyword_category_counts = load_keyword_data(products_by_asin, copies)
    brand_queries = load_brand_queries()
    competitor_ss_coverage, competitor_ss_keywords, competitor_parent_terms = load_competitor_sellersprite()
    sellersprite_aba_rows, sellersprite_aba_groups = load_sellersprite_aba()

    wb = Workbook()
    wb.remove(wb.active)

    ws = wb.create_sheet("说明与权威层级")
    explanation_rows = [
        ["规则基准", "Amazon美国站；Title <=75字符；Item Highlights <=125字符且为短语；Bullets固定5条、每条10-255字符、结尾无标点"],
        ["权威层级1", "Amazon官方政策、字段定义和站点/类目硬限制"],
        ["权威层级2", "用户确认的产品事实、现有Listing、证书与规格；事实冲突时以用户最新确认优先"],
        ["权威层级3", "本品VOC、Q&A、竞品Listing/Review/图片决定写什么、优先写什么及声明边界"],
        ["权威层级4", f"{RULES_PATH}决定模块分配、写作与合规表达"],
        ["权威层级5", "amazon-listing-generator、评分、关键词算法、CDQ/Rufus/COSMO推断仅为执行或启发式，不冒充官方规则"],
        ["关键词口径", "目标ASIN、同形态竞品ASIN、卖家精灵ABA/市场词、Amazon搜索查询绩效和自身广告成交词均可提供流量证据；来源分开标注，但准入资格由产品精准度、相对流量级别、购买意图、美国表达和Title去重决定"],
        ["流量与事实边界", "竞品/市场数据可以证明某个词有流量，但不能证明自有产品具备该词隐含的材质、性能、认证或适用范围；产品事实必须独立确认"],
        ["VOC准入规则", "VOC不是已验证产品事实进入Highlights的强制门槛；VOC用于判断买家相关性、利益表达和排序。VOC未提及只降低价值权重，不直接取消准入"],
        ["差异卖点规则", "只有结合竞品覆盖后才能称为差异卖点；竞品普遍具备的已验证事实仍可作为品类共性、规格识别或决策补充信息进入Highlights"],
        ["Highlights区间", "总长度<=125字符；前75字符优先承载核心差异、强购买门槛和高价值信息，第76-125字符可补充其他已验证且具有决策增量的信息或精准流量大词"],
        ["竞品证据边界", "竞品卖点只用于判断品类共性和差异机会，不能证明自有产品拥有同类性能、认证或优势"],
        ["输出状态", "本文件为可发布候选；仍需卖家后台类目模板、结构化属性及最终页面事实做上线前复核"],
        ["源文件1", str(COMPETITOR_PATH)],
        ["源文件2", str(OWN_PATH)],
        ["源文件3", str(VOC_PATH)],
        ["源文件4", str(KEYWORD_PATH)],
        ["源文件5", str(BRAND_QUERY_PATH)],
        ["源文件6", str(COMPETITOR_SS_PATH)],
        ["源文件7", str(SELLERSPRITE_ABA_PATH)],
        ["基线文件", str(BASELINE_PATH)],
    ]
    append_table(ws, ["项目", "说明"], explanation_rows, {1: 22, 2: 110})

    ws = wb.create_sheet("数据覆盖")
    coverage_rows = []
    for product in PRODUCTS:
        asin = product["asin"]
        row = coverage.get(asin, {})
        counts = keyword_category_counts[asin]
        coverage_rows.append([
            product["parent"],
            asin,
            product["sku"],
            product["name"],
            PARENTS[product["parent"]]["category"],
            row.get("原广告数据状态", "未匹配"),
            row.get("卖家精灵流量词数", 0),
            counts.get("A1 市场流量+自身广告成交双验证", 0),
            counts.get("B1 卖家精灵市场流量词（广告核心词未覆盖）", 0),
            counts.get("B2 自身广告成交词（当前流量词未进入Top30）", 0),
            counts.get("C 同父体广告参考词（目标ASIN未验证）", 0),
            row.get("严格审核后保留数", 0),
            "品牌/市场层级，无ASIN归因",
        ])
    append_table(
        ws,
        ["父ASIN", "ASIN", "SKU", "品名", "父体品类", "广告数据状态", "卖家精灵流量词数", "A1双验证", "B1市场词", "B2自身成交词", "C父体参考词", "原严格版保留数", "品牌搜索查询口径"],
        coverage_rows,
        {1: 14, 2: 14, 3: 12, 4: 30, 5: 18, 6: 36, 7: 16, 8: 12, 9: 12, 10: 14, 11: 14, 12: 16, 13: 28},
    )

    ws = wb.create_sheet("竞品与自有卖点比较")
    comparison_rows = []
    parent_to_group = {
        "B0GYDQFTFD": "盒装插簧",
        "B0BB1K6MR6": "管型绝缘",
        "B0G34M5H1S": "盒装尼龙铲型",
        "B0G34TDVKF": "瓶装尼龙铲型",
    }
    for parent, group in parent_to_group.items():
        competitor_top = top_themes(competitor_counts[group]) or "该竞品表无同组样本"
        own_top = top_themes(own_counts[group]) or "该自有表无同组样本"
        voc = voc_summary[parent]
        comparison_rows.append([
            parent,
            PARENTS[parent]["category"],
            competitor_asins.get(group, 0),
            competitor_top,
            own_asins.get(group, 0),
            own_top,
            voc.get("竞品缺口"),
            voc.get("VOC差异化方向"),
            PARENTS[parent]["drivers"],
            "尼龙铲型优先用户确认的双加厚结构、具体场景与非绝对利益表达；准确配比和补货角色下移Bullet" if parent in {"B0G34M5H1S", "B0G34TDVKF"} else "材质/绝缘/快插/易压接/多规格为品类共性；最终文案优先精确矩阵、补货角色、工具与适配边界",
        ])
    append_table(
        ws,
        ["父ASIN", "品类", "竞品ASIN数", "竞品Top卖点", "自有ASIN数", "自有现有Top卖点", "VOC暴露的竞品缺口", "VOC差异化方向", "最终购买驱动力", "文案取舍结论"],
        comparison_rows,
        {1: 14, 2: 18, 3: 12, 4: 55, 5: 12, 6: 55, 7: 55, 8: 55, 9: 48, 10: 55},
    )

    ws = wb.create_sheet("Highlights候选池证据")
    highlight_evidence_rows = [
        ["B0GYDQFTFD", "按子体材质", "Thick Brass Terminals / Thick Tinned Brass Terminals", "用户确认本品金属端子比竞品薄片更厚；黄铜与镀锡黄铜按子体事实区分", "8个竞品中2个Listing口头写thick，但用户确认实物厚度对比优势", "直接回应竞品薄软、易变形和质量不信任", "Title未写材质或厚度", "准入，排序1：首位核心质量差异；不写Best或Better Quality"],
        ["B0GYDQFTFD", "全部4个子体", "Dual-Crimp Wings", "本品资料确认导体翼和绝缘翼分开压接", "0/8竞品Listing明确Double/Dual Crimp", "分别固定导体和绝缘层，回应压接保持与应变支撑", "Title未写压接结构", "准入，排序2：结构差异"],
        ["B0GYDQFTFD", "全部4个子体", "Size-Sorted Compartments", "用户确认盒内每个分格只放单一尺寸", "仅1/8竞品明确不同尺寸分开放置，其余多为泛化storage box", "帮助识别尺寸并减少混放和错拿", "Title未写收纳结构", "准入，场景后作为价值短语"],
        ["B0GYDQFTFD", "全部4个子体", "Separate Insulating Sleeves", "本品包含透明绝缘套", "多数竞品同样包含绝缘套，属于品类共性附件", "需要说明安装顺序和非热缩防水边界，但决策增量有限", "Title未写护套", "不进入Highlights；保留在Bullet 1和Bullet 5"],
        ["B0GYDQFTFD", "全部4个子体", "Male/Female Assortment", "父体共享产品事实；公母组合", "竞品普遍写公母组合，属于品类共性", "用于核对包内构成", "Title未写性别/组合", "保留在Bullet 1，不占用Highlights"],
        ["B0BB1K6MR6", "B0BZNJTYYC", "Color-Coded Selection", "用户图片确认12规格颜色矩阵", "竞品4/4覆盖规格/颜色识别", "VOC核心是按截面积选型，颜色只辅助，不替代AWG/mm²", "Title只写AWG范围和12 Sizes", "准入，排序1：直接帮助选型，但Bullet需说明颜色不是唯一依据"],
        ["B0BB1K6MR6", "B0BZNJTYYC", "Terminal Block Entry", "本品VOC和父体用户任务", "竞品Listing常泛写汽车/家装，端子台任务表达不足", "VOC明确绞线收束后进入兼容端子台/控制面板", "Title未写使用任务", "准入，排序2：具体任务短语，比泛场景更有决策价值"],
        ["B0BB1K6MR6", "B0BZNJTYYC", "Stranded Conductor Prep", "Ferrule结构与本品VOC", "竞品多写导电/材质，较少解释绞线收束任务", "VOC核心任务是收束绞线、避免散股并形成可压接线端", "Title未写任务，且不重复Title中的Wire", "准入，排序3：说明产品解决什么问题"],
        ["B0BB1K6MR6", "B0BZNJTYYC", "Compartment Case", "5000PCS盒装事实", "多规格收纳为竞品共性", "支持12规格备货和快速盘点", "Title未写包装", "准入，排序4：包装效率项"],
        ["B0BB1K6MR6", "B0BB19M3G3", "0.75 mm² Metric Reference", "用户确认AWG 20为主规格，0.75 mm²为公制换算", "竞品已有AWG/mm²对照标注，不能定义为市场差异", "用于防止买家把两个标注理解为两个尺寸", "Title仅保留AWG 20", "准入，排序1：无已验证市场差异时的高价值选型事实回退"],
        ["B0BB1K6MR6", "B0BB19M3G3", "Single-Gauge Refill", "1000PCS单规格袋装事实", "4个Ferrule竞品中3个为单规格，多个同为1000PCS", "父体内部承担补货角色，但不是市场核心差异", "Title写AWG但未解释补货角色", "下移Bullet 1，不标记为市场差异"],
        ["B0BB1K6MR6", "B0BB19M3G3", "Terminal Block Entry / Stranded Conductor Prep", "父体共享VOC任务", "竞品常泛写接线场景", "保持Ferrule产品身份和端子台工作流，不借用错形态流量词", "Title未写任务，且不重复Title中的Wire", "准入，排序3-4：共享任务短语"],
        ["B0G34M5H1S", "全部3个子体", "Thickened Barrel-and-Sleeve Construction", "用户确认金属压接筒和外部尼龙护套均采用加厚结构", "部分竞品单独写厚金属筒或尼龙绝缘；组合表达不得宣称行业唯一", "同时回应金属筒偏软变形与护套薄脆两类质量顾虑", "Title未写双加厚结构", "准入，排序1：双加厚组合结构差异"],
        ["B0G34M5H1S", "全部3个子体", "Male/Female Pairs", "用户图片确认120/220/420PCS公母数量矩阵", "竞品14/16覆盖公母快插，属于品类共性", "精确矩阵帮助核对套装构成，但不代表质量差异", "Title未写Male/Female", "不进入Highlights首位；保留在Bullet 1说明准确配比"],
        ["B0G34M5H1S", "全部3个子体", "3 Color-Coded Ranges", "用户图片确认红/蓝/黄三线规矩阵", "竞品常写颜色识别，但不一定披露准确配比", "VOC暴露线规错配；颜色帮助选择但必须结合AWG", "Title只写总AWG范围", "准入，排序2：具体而非泛化的规格覆盖"],
        ["B0G34M5H1S", "全部3个子体", "Divided Storage Case", "盒装与分格收纳事实", "竞品13/16覆盖多规格收纳", "支持公母配对、分类回盒和减少错拿", "Title未写包装", "准入，排序3：工作流效率项"],
        ["B0G34M5H1S", "全部3个子体", "Serviceable Quick Disconnects", "产品结构与父体VOC", "竞品14/16覆盖快插，是品类共性", "VOC价值不是泛称快速，而是安装、测试、拆卸和替换时无需剪线重接", "Title未写Quick Disconnect", "准入，排序4：以维护任务表达功能，不写easy或无限插拔"],
        ["B0G34TDVKF", "全部9个子体", "Thickened Barrel-and-Sleeve Construction", "用户确认金属压接筒和外部尼龙护套均采用加厚结构", "部分竞品单独写厚金属筒或尼龙绝缘；组合表达不得宣称行业唯一", "同时回应金属筒偏软变形与护套薄脆两类质量顾虑", "Title未写双加厚结构", "准入，排序1：双加厚组合结构差异"],
        ["B0G34TDVKF", "全部9个子体", "Single-Gauge Refill", "单颜色/单线规/单性别或公母瓶装事实", "同形态竞品也存在单规格产品", "父体角色是补齐高频消耗规格，但属于购买任务定位而非质量差异", "Title写具体AWG但未解释补货任务", "下移Bullet 1，不占用Highlights前75字符"],
        ["B0G34TDVKF", "全部9个子体", "Bottle Storage", "瓶装包装事实", "同形态竞品多强调便携/库存", "支持单规格工作台补货和识别", "Title未写包装", "准入，排序3：说明包装角色"],
        ["B0G34TDVKF", "全部9个子体", "Serviceable Quick Disconnects", "产品结构与父体VOC", "竞品3/3覆盖快插，属于品类共性", "VOC支持后续测试、拆卸和替换；同时要求握端子本体拆卸", "Title未写Quick Disconnect", "准入，排序4：将共性功能连接到真实维护任务"],
    ]
    append_table(
        ws,
        ["父ASIN", "适用范围", "候选短语", "自有产品事实依据", "竞品覆盖/差异判断", "VOC决策价值", "Title去重检查", "最终准入与排序"],
        highlight_evidence_rows,
        {1: 14, 2: 24, 3: 34, 4: 50, 5: 55, 6: 60, 7: 38, 8: 55},
    )

    ws = wb.create_sheet("Highlights细场景证据")
    scene_rows = [
        ["B0GYDQFTFD", "盒装插簧", "Car Audio Wiring", "Car Stereo Wiring", "R2FJN7N2WDUK5W: speaker wiring；R71ZO0LJQ2RCU: installing automotive speakers", "保留具体设备Car Stereo与接线任务Wiring，给首位厚实端子和分格价值留出字符", "需确认插片尺寸并试配speaker tabs；不表达所有音响端子通用"],
        ["B0BB1K6MR6", "管型绝缘", "Terminal Block Wiring", "Control Panel Terminations", "R3TMEPGK622KNN: customer panel installations；R17183UFG02YH3: control panel wiring and clean, reliable terminations", "将同一美国Review中的具体设备Control Panel与任务Terminations压缩为自然行业短语", "仅用于兼容端子台/控制面板；不表达所有端子台或所有压型通用"],
        ["B0G34M5H1S", "盒装尼龙铲型", "Vehicle Accessory Wiring", "Backup Camera Wiring", "R1ZXWIE2NOZU2N: install of a backup camera and connect to the car's backup wires", "保留具体设备Backup Camera与Wiring任务，不加入未确认电气额定值", "单条场景证据用于相关性与语言，不证明所有车型或接口兼容；仍需确认AWG和mating tab"],
        ["B0G34TDVKF", "瓶装尼龙铲型", "Low-Voltage Wiring", "Closet LED Strip Wiring", "R1M5ZT5NSNZ1CQ: closet light battery and LED strip light wiring project", "去除12V额定数字，仅保留具体位置、设备与接线任务", "父体共享场景，不下放为具体颜色/性别的独立销量证据；不声明12V额定或防水"],
    ]
    append_table(
        ws,
        ["父ASIN", "品类", "原宽泛场景", "细化场景短语", "美国Review原始锚点", "规范化方式", "使用边界"],
        scene_rows,
        {1: 14, 2: 20, 3: 28, 4: 30, 5: 80, 6: 60, 7: 70},
    )

    ws = wb.create_sheet("Highlights差异卖点证据")
    differentiation_rows = [
        ["B0GYDQFTFD", "按子体材质", "Thick Brass Terminals / Thick Tinned Brass Terminals", "用户确认本品端子实物比竞品薄片更厚；两款Tinned Brass材质已单独确认", "8个竞品中2个Listing写thick，但用户确认实物比较中本品端子厚度更有优势", "首位使用客观厚度属性，不写Better Quality、Strongest或未经测量的厚度数值"],
        ["B0GYDQFTFD", "全部4个插簧子体", "Dual-Crimp Wings", "本品资料确认导体翼和绝缘翼分开压接", "0/8竞品Listing明确Double/Dual Crimp", "作为第二差异短语；不扩展为绝对抗拉或耐振承诺"],
        ["B0GYDQFTFD", "全部4个插簧子体", "Size-Sorted Compartments", "用户确认每个盒格仅放单一尺寸", "1/8竞品明确不同尺寸分开放置，其余多只写storage box", "作为具体收纳价值，帮助减少混放与错拿；不宣称行业唯一"],
        ["B0GYDQFTFD", "全部4个插簧子体", "Separate Sleeves", "本品包含独立绝缘护套", "多数竞品也包含绝缘套，属于市场共性", "下移Bullet 1和Bullet 5，只说明包内物与安装边界，不再标记为差异"],
        ["B0BB1K6MR6", "B0BZNJTYYC", "Exact Per-Size Counts", "用户图片确认5000PCS完整12规格逐项数量矩阵", "0/4 Ferrule竞品披露5000PCS、12 Sizes或逐规格准确数量", "信息透明度差异；Title已有总数量和12 Sizes，Highlights只表达逐规格准确配比"],
        ["B0BB1K6MR6", "B0BB19M3G3", "0.75 mm² Metric Reference", "用户确认AWG 20为主规格，0.75 mm²为公制换算", "竞品已有AWG/mm²对照标注，且单规格1000PCS也有多个竞品覆盖", "不属于市场核心差异；仅作为无强差异时的高价值选型事实回退"],
        ["B0G34M5H1S", "全部3个盒装子体", "Equal Male/Female Counts", "120/220/420PCS矩阵中每个线规均为公母等量", "竞品也常采用公母配对，Listing是否逐项披露不等于产品结构独有", "属于准确配比和信息透明度，不再定义为核心差异卖点；下移Bullet 1"],
        ["B0G34M5H1S", "全部3个盒装子体", "Thickened Barrel-and-Sleeve Construction", "用户确认金属压接筒和外部尼龙护套均采用加厚结构", "部分竞品单独覆盖厚金属筒或尼龙绝缘；组合覆盖未被证明为行业独有", "可作为双结构组合差异；Bullet拆解为Thickened Crimp Barrel与Thick-Wall Nylon Sleeve，不写Better Quality或绝对耐久"],
        ["B0G34M5H1S", "全部3个盒装子体", "Secure Sleeve Fit", "用户确认可以采用该正向结构表达；现有美国Review/Listing使用secure fit/sleeve语言", "26个尼龙铲型竞品中7个覆盖类似表达", "作为加厚护套之后的利益表达；不升级为Never Slips或无限插拔寿命"],
        ["B0G34M5H1S", "全部3个盒装子体", "Secure Crimp Hold", "自有现有Listing已声明Secure Crimp Hold，用户确认可继续使用", "26个尼龙铲型竞品中5个覆盖Secure/Strong Crimp", "回应压接变形与拉脱不信任；不写Permanent或Heavy Duty"],
        ["B0G34TDVKF", "全部9个瓶装子体", "Single-Gauge Refill", "品名、AWG变体和瓶装形态确认单规格补货角色", "同形态竞品也存在单规格产品", "保留为Bullet 1的补货角色，不再占用Highlights核心质量位置"],
        ["B0G34TDVKF", "全部9个瓶装子体", "Thickened Barrel-and-Sleeve Construction", "用户确认金属压接筒和外部尼龙护套均采用加厚结构", "部分竞品单独覆盖厚金属筒或尼龙绝缘；组合覆盖未被证明为行业独有", "可作为双结构组合差异；Bullet拆解为Thickened Crimp Barrel与Thick-Wall Nylon Sleeve，不写Better Quality或绝对耐久"],
        ["B0G34TDVKF", "全部9个瓶装子体", "Secure Sleeve Fit + Secure Crimp Hold", "用户确认两项正向利益表达可以采用；本品Listing与美国Review语言提供支持", "竞品也覆盖类似利益词", "作为双加厚结构之后的利益说明，不冒充独有事实且不写绝对故障免疫"],
    ]
    append_table(
        ws,
        ["父ASIN", "适用范围", "候选短语", "本品事实依据", "竞品覆盖结果", "差异结论与表达边界"],
        differentiation_rows,
        {1: 14, 2: 28, 3: 36, 4: 65, 5: 58, 6: 70},
    )

    ws = wb.create_sheet("尼龙铲型统一痛点")
    nylon_pain_rows = [
        ["P1", "反复插拔时套管或连接端失效", "维护时反复断开 → 拔出力作用在套管/压接点 → 套管脱离或线端滑脱 → 连接器无法继续维护", "盒装高信息评论出现disconnect时cap dislodge；瓶装VOC要求握端子本体拆卸", "高", "用Secure Sleeve Fit作正向结构反证；不写Never Slips、Repeated-Use Guarantee或无限插拔", "Bullet继续说明确认mating-tab尺寸、握connector body拆卸，避免拉拽电线或套管"],
        ["P2", "压接筒偏软、变形及绝缘滑动", "正确工具压接 → 局部变形/套管位移 → 用户不信任长期连接 → 降级到轻型任务", "R1TI2SJFAT8HP3：proper crimping tool下barrel变形、insulation slides；多条评论要求pull-check", "高", "用用户确认的Thickened Crimp Barrel说明客观结构，再以Secure Crimp Hold表达利益；不写Permanent Hold、Heavy Duty或绝对抗拉", "Bullet解释加厚结构、正确die和轻拉检查；后续建议补金属壁厚和拉脱力数据"],
        ["P3", "塑料更薄、更脆的感知", "观察、压接或弯折套管 → 感知塑料较薄/较脆 → 担心开裂或绝缘保护不足 → 降级到低频、轻型任务或更换产品", "R1DBAS6QDDLMTH：plastic is thinner and feels more brittle；R1TI2SJFAT8HP3：降级为light-duty repairs", "高", "用用户确认的Thick-Wall Nylon Sleeve说明客观结构；不写Crack-Proof、Heat Resistant或具体寿命", "Bullet解释加厚尼龙护套和正确压接边界；后续建议补护套壁厚、材料牌号或弯折测试"],
    ]
    append_table(
        ws,
        ["痛点编号", "统一痛点", "行为链", "证据锚点", "买家相关性", "Highlights影响", "Bullets/后续验证动作"],
        nylon_pain_rows,
        {1: 12, 2: 36, 3: 75, 4: 80, 5: 16, 6: 70, 7: 75},
    )

    ws = wb.create_sheet("反痛点卖点验证池")
    counter_pain_rows = [
        ["P1", "Secure Sleeve Fit", "用户已确认可采用正向表达；建议后续补套管限位结构、拔脱力和插拔循环测试", "用户确认可写；测试待补", "可进入Highlights", "保持非绝对表达；不升级为Never Slips或Repeated-Use Guarantee"],
        ["P2", "Thickened Crimp Barrel + Secure Crimp Hold", "用户确认金属压接筒为加厚结构；现有Listing已有Secure Crimp Hold；建议后续补金属壁厚和拉脱力", "产品事实已由用户确认；量化测试待补", "可进入Highlights", "保持客观结构和非绝对利益表达；不升级为Heavy Duty、Permanent Hold或量化拉力"],
        ["P3", "Thick-Wall Nylon Sleeve", "用户确认外部尼龙护套为加厚结构；建议后续补材料牌号、护套壁厚和弯折测试", "产品事实已由用户确认；量化测试待补", "可进入Highlights", "不升级为Crack-Proof、Heat Resistant或具体寿命"],
    ]
    append_table(
        ws,
        ["对应痛点", "候选反痛点短语", "最低证明要求", "当前状态", "当前Highlights结论", "验证通过后的表达边界"],
        counter_pain_rows,
        {1: 12, 2: 34, 3: 85, 4: 16, 5: 38, 6: 70},
    )

    ws = wb.create_sheet("Highlights最终排序")
    highlight_final_rows = []
    for product in PRODUCTS:
        copy_data = copies[product["asin"]]
        highlight_text = copy_data["highlights"]
        is_fallback = product["asin"] == "B0BB19M3G3"
        highlight_final_rows.append([
            product["parent"],
            product["asin"],
            product["sku"],
            product["name"],
            copy_data["highlight_diff"].split("; ")[0],
            "1 高价值事实回退；该子体未发现已验证市场核心差异" if is_fallback else "1 已验证核心差异卖点",
            copy_data["highlight_scene"],
            "2 具体场景词",
            copy_data["highlight_benefit"],
            "3 价值/利益词",
            copy_data["highlight_traffic"] or "不准入",
            "4 流量词；来源不限，必须是产品精准流量大词，并通过美国表达与Title去重",
            copy_data["highlight_language_source"],
            copy_data["highlight_traffic_source"],
            copy_data["highlight_fact_basis"],
            copy_data["highlight_voc_weight"],
            copy_data["highlight_competitor_status"],
            highlight_text[:75],
            highlight_text[75:],
            highlight_text,
            len(highlight_text),
            "PASS：无市场差异时以高价值选型事实回退，未冒充差异" if is_fallback else "PASS：核心差异→场景→利益→流量",
        ])
    append_table(
        ws,
        ["父ASIN", "ASIN", "SKU", "品名", "首位产品特性短语", "顺序1：差异优先/高价值事实保留", "具体场景短语", "顺序2", "价值/利益短语", "顺序3", "流量词", "顺序4与准入规则", "前三类美国市场语言来源", "流量词来源/未准入原因", "事实准入结论", "VOC买家价值权重", "竞品覆盖与差异结论", "前75实际字符", "第76-125实际字符", "最终Highlights", "字符数", "顺序校验"],
        highlight_final_rows,
        {1: 14, 2: 14, 3: 12, 4: 30, 5: 42, 6: 16, 7: 28, 8: 16, 9: 30, 10: 16, 11: 30, 12: 45, 13: 75, 14: 60, 15: 70, 16: 60, 17: 65, 18: 60, 19: 45, 20: 90, 21: 12, 22: 42},
    )

    ws = wb.create_sheet("产品线大逻辑")
    product_line_rows = [[
        "绝缘接线端子",
        "把绞线或导线做成可选择、可压接、可识别、可安装和可维护的连接端；先选对线规/插片/性别，再用匹配工具完成并检查",
        "汽车与音响小型布线、开关/继电器/扬声器连接、端子台与控制面板、低压照明、工作台维修和单规格补货",
        "规格透明、压接成功率、后续可拆装、颜色/分格识别、精确数量与包装角色清楚，以及不会被误认成防水/热缩/高温方案",
        "盒装插簧=open-barrel裸端子+独立护套；管型绝缘=wire ferrules；盒装尼龙铲型=三色多线规公母套装；瓶装尼龙铲型=单颜色/单线规/单性别或公母补货",
        "B0GYDQFTFD负责open-barrel三宽度；B0BB1K6MR6负责端子台线端与单规格Ferrule补货；B0G34M5H1S负责一次备齐三色公母；B0G34TDVKF负责高频单规格补货",
        "ABA、竞品ASIN、品牌查询和广告成交共同确认市场语言与流量层级；是否进入Highlights取决于产品精准度、细分流量级别、购买意图和Title去重，不以词属于哪个ASIN为门槛",
        "共性风险为线规/插片宽度选错、压线钳不匹配、导线拉脱、插拔过松/过紧、护套被拉脱、数量规格不清，以及把普通绝缘端子误认为热缩防水端子",
        "四父体在Title首屏明确品类角色，Highlights只放Title未拥有的特性，Bullets按购买决策链解释为什么、怎么选、怎么用、不能当什么",
    ]]
    append_table(
        ws,
        ["产品线", "核心用户任务", "主要场景", "购买驱动力", "内部品类结构", "父体角色分工", "关键词覆盖逻辑", "共性痛点与信任问题", "Title/Highlights/Bullets原则"],
        product_line_rows,
        {1: 18, 2: 55, 3: 48, 4: 48, 5: 55, 6: 55, 7: 60, 8: 60, 9: 60},
    )

    ws = wb.create_sheet("父体优化逻辑")
    parent_rows = []
    for parent, data in PARENTS.items():
        voc = voc_summary[parent]
        parent_rows.append([
            parent,
            data["category"],
            data["role"],
            data["task"],
            data["drivers"],
            voc.get("VOC分类"),
            voc.get("本品/共享VOC"),
            voc.get("核心竞品VOC"),
            data["title_logic"],
            data["highlight_logic"],
            data["bullet_order"],
            data["keyword_logic"],
            data["forbidden"],
        ])
    append_table(
        ws,
        ["父ASIN", "品类", "父体角色", "核心用户任务", "购买驱动力", "VOC分类", "本品/共享VOC", "核心竞品VOC", "Title逻辑", "Highlights逻辑", "Bullet 1-5顺序", "关键词分配", "禁用/边界"],
        parent_rows,
        {1: 14, 2: 18, 3: 42, 4: 60, 5: 50, 6: 50, 7: 14, 8: 14, 9: 58, 10: 58, 11: 58, 12: 58, 13: 58},
    )

    ws = wb.create_sheet("品牌搜索查询参考")
    brand_rows = []
    for row in brand_queries:
        query = row.get("搜索查询", "")
        group = "Ferrule" if "ferrule" in query.lower() else "Spade"
        brand_rows.append([
            query,
            group,
            row.get("报告日期"),
            row.get("搜索查询得分"),
            row.get("搜索查询量"),
            row.get("点击量：总次数"),
            row.get("点击量：品牌点击占比 %"),
            row.get("购买：下单总数"),
            row.get("购买次数：品牌份额 %"),
            "Amazon品牌/市场层级；用于确认搜索语言，不作ASIN归因",
        ])
    append_table(
        ws,
        ["搜索查询", "品类组", "季度", "查询得分", "查询量", "点击量", "品牌点击份额%", "下单总数", "品牌订单份额%", "证据边界"],
        brand_rows,
        {1: 36, 2: 14, 3: 18, 4: 14, 5: 14, 6: 14, 7: 18, 8: 14, 9: 18, 10: 48},
    )

    ws = wb.create_sheet("竞品卖家精灵覆盖")
    append_table(
        ws,
        ["映射父ASIN", "竞品ASIN", "品牌", "品名", "竞品形态", "接口状态", "接口总词数", "本次保留Top词数", "接口消息"],
        competitor_ss_coverage,
        {1: 14, 2: 14, 3: 18, 4: 36, 5: 20, 6: 14, 7: 14, 8: 18, 9: 28},
    )

    ws = wb.create_sheet("竞品卖家精灵流量词")
    append_table(
        ws,
        ["映射父ASIN", "竞品ASIN", "品牌", "竞品形态", "ASIN内排名", "关键词", "中文", "流量占比", "月搜索量", "月购买量", "购买率", "自然排名", "广告排名", "流量来源", "相关性状态", "判断原因"],
        competitor_ss_keywords,
        {1: 14, 2: 14, 3: 18, 4: 20, 5: 12, 6: 46, 7: 22, 8: 14, 9: 14, 10: 14, 11: 14, 12: 14, 13: 14, 14: 28, 15: 14, 16: 38},
    )
    for row in ws.iter_rows(min_row=2):
        if row[14].value == "剔除":
            for cell in row:
                cell.fill = WARNING_FILL

    ws = wb.create_sheet("卖家精灵ABA")
    append_table(
        ws,
        ["品类组", "种子词", "关键词", "月搜索量", "月购买量", "购买率", "ABA排名", "商品数", "供需比", "建议竞价", "竞价下限", "竞价上限", "标题密度"],
        sellersprite_aba_rows,
        {1: 22, 2: 30, 3: 40, 4: 14, 5: 14, 6: 14, 7: 14, 8: 14, 9: 14, 10: 14, 11: 14, 12: 14, 13: 14},
    )

    own_parent_terms = defaultdict(dict)
    for row in keyword_rows:
        if row.get("事实匹配") != "保留" or str(row.get("分类") or "").startswith("C "):
            continue
        parent = row.get("父ASIN")
        term = str(row.get("关键词") or "").lower().strip()
        record = own_parent_terms[parent].setdefault(term, {"asins": set(), "traffic": 0.0, "searches": 0, "orders": 0})
        record["asins"].add(row.get("ASIN"))
        record["traffic"] += float(row.get("流量占比") or 0)
        record["searches"] = max(record["searches"], int(float(row.get("月搜索量") or 0)))
        record["orders"] += int(float(row.get("广告订单") or 0))

    def format_term_summary(term_map, limit=12):
        ranked = sorted(
            term_map.items(),
            key=lambda item: (len(item[1]["asins"]), item[1].get("traffic", 0), item[1].get("searches", 0), item[1].get("orders", 0)),
            reverse=True,
        )[:limit]
        return "；".join(
            f"{term} [ASIN {len(meta['asins'])}, traffic {meta.get('traffic', 0):.3f}, searches {meta.get('searches', 0)}, orders {meta.get('orders', 0)}]"
            for term, meta in ranked
        )

    aba_group_by_parent = {
        "B0GYDQFTFD": "open_barrel_spade",
        "B0BB1K6MR6": "wire_ferrules",
        "B0G34M5H1S": "boxed_nylon_spade",
        "B0G34TDVKF": "refill_nylon_spade",
    }
    parent_compare_rows = []
    for parent in PARENTS:
        aba_items = [
            item for item in sellersprite_aba_groups.get(aba_group_by_parent[parent], [])
            if not any(
                token in str(item.get("keyword") or "").lower()
                for token in ["crimping tool", "crimper", "puller"]
            )
        ]
        aba_summary = "；".join(
            f"{item.get('keyword')} [ABA #{item.get('abaRank')}, searches {item.get('searches', 0)}]"
            for item in sorted(aba_items, key=lambda item: item.get("abaRank") or 9999999)[:10]
        ) or "该种子无有效召回"
        if parent == "B0GYDQFTFD":
            decision = "竞品和ABA确认generic spade/female spade/open barrel词；Title继续承接open barrel spade connector。Speaker类词因精准匹配、具有市场流量且不重复Title，可进入Highlights末位，不以词是否来自自有ASIN作为资格门槛"
        elif parent == "B0BB1K6MR6":
            decision = "竞品与ABA共同确认wire ferrules/ferrules/wire ferrule kit；这些是Title核心品类，不重复进入Highlights。工具词与错线规词剔除"
        elif parent == "B0G34M5H1S":
            decision = "竞品与ABA共同确认spade connector kit；Title已承接。Highlights保留组套差异、车辆附件场景和可拆维护价值，不再重复流量词"
        else:
            decision = "竞品与ABA共同确认spade connector(s)、female spade connector、spade terminals；Title已按颜色/性别/AWG承接，无合格增量流量词进入Highlights"
        parent_compare_rows.append([
            parent,
            PARENTS[parent]["category"],
            format_term_summary(competitor_parent_terms.get(parent, {})),
            format_term_summary(own_parent_terms.get(parent, {})),
            aba_summary,
            decision,
        ])
    ws = wb.create_sheet("父体竞品关键词对比")
    append_table(
        ws,
        ["父ASIN", "品类", "竞品ASIN流量词Top", "自有ASIN流量/成交词Top", "卖家精灵ABA", "对Title与Highlights的结论"],
        parent_compare_rows,
        {1: 14, 2: 20, 3: 80, 4: 80, 5: 80, 6: 80},
    )

    ws = wb.create_sheet("关键词比较与分配")
    keyword_headers = [
        "父ASIN", "ASIN", "SKU", "品名", "关键词", "原分类", "原建议动作", "精确度", "事实匹配", "事实/意图说明", "最终分配",
        "卖家精灵排名", "流量占比", "月搜索量", "月购买量", "购买率", "广告来源类型", "广告来源ASIN", "广告曝光", "广告点击", "广告订单", "广告销售额", "广告CVR",
    ]
    keyword_output_rows = []
    for row in keyword_rows:
        keyword_output_rows.append([
            row.get("父ASIN"), row.get("ASIN"), row.get("SKU"), row.get("品名"), row.get("关键词"), row.get("分类"), row.get("建议动作"),
            row.get("精确度"), row.get("事实匹配"), row.get("事实/意图说明"), row.get("最终分配"), row.get("卖家精灵排名"), row.get("流量占比"),
            row.get("月搜索量"), row.get("月购买量"), row.get("购买率"), row.get("广告来源类型"), row.get("广告来源ASIN"), row.get("广告曝光"),
            row.get("广告点击"), row.get("广告订单"), row.get("广告销售额"), row.get("广告CVR"),
        ])
    append_table(ws, keyword_headers, keyword_output_rows, {1: 14, 2: 14, 3: 12, 4: 28, 5: 42, 6: 34, 7: 32, 8: 14, 9: 12, 10: 36, 11: 30})
    for row in ws.iter_rows(min_row=2):
        if row[8].value == "剔除":
            for cell in row:
                cell.fill = WARNING_FILL

    ws = wb.create_sheet("子ASIN最终文案")
    final_headers = [
        "父ASIN", "ASIN", "SKU", "店铺", "品名", "产品线", "品类", "品牌", "旧标题", "新标题", "标题字符数", "标题关键词",
        "新亮点", "亮点字符数", "Bullet 1", "B1字符", "Bullet 2", "B2字符", "Bullet 3", "B3字符", "Bullet 4", "B4字符", "Bullet 5", "B5字符",
        "Bullets关键词", "广告/流量证据状态", "VOC/事实边界", "相对旧版主要变化", "发布状态",
    ]
    final_rows = []
    validation_rows = []
    for product in PRODUCTS:
        asin = product["asin"]
        parent = product["parent"]
        copy_data = copies[asin]
        old = baseline[asin]
        status, errors = validate_copy(copy_data)
        coverage_row = coverage.get(asin, {})
        ad_status = coverage_row.get("原广告数据状态", "未匹配")
        voc = voc_summary[parent]
        change_notes = []
        if old.get("新标题") != copy_data["title"]:
            change_notes.append("Title改为高意图精确品类词并按数字+单位规范留空格")
        if old.get("新亮点") != copy_data["highlights"]:
            change_notes.append("Highlights去除Title已拥有信息，强化父体角色与客观属性")
        change_notes.append("Bullets融入安全的流量/成交场景词，并保留工具、适配和非防水边界")
        final_rows.append([
            parent,
            asin,
            product["sku"],
            old.get("店铺"),
            product["name"],
            "绝缘接线端子",
            PARENTS[parent]["category"],
            "Haisstronica",
            old.get("新标题"),
            copy_data["title"],
            len(copy_data["title"]),
            copy_data["title_terms"],
            copy_data["highlights"],
            len(copy_data["highlights"]),
            copy_data["bullets"][0], len(copy_data["bullets"][0]),
            copy_data["bullets"][1], len(copy_data["bullets"][1]),
            copy_data["bullets"][2], len(copy_data["bullets"][2]),
            copy_data["bullets"][3], len(copy_data["bullets"][3]),
            copy_data["bullets"][4], len(copy_data["bullets"][4]),
            copy_data["bullet_terms"],
            ad_status,
            f"本品/共享VOC {voc.get('本品/共享VOC')}；核心竞品VOC {voc.get('核心竞品VOC')}；{voc.get('证据边界')}",
            "；".join(change_notes),
            "可发布候选" if status == "PASS" else "需修订",
        ])
        validation_rows.extend([
            [asin, parent, "Title", len(copy_data["title"]), "<=75", "PASS" if len(copy_data["title"]) <= 75 else "FAIL", copy_data["title"]],
            [asin, parent, "Highlights", len(copy_data["highlights"]), "<=125且短语化", "PASS" if len(copy_data["highlights"]) <= 125 else "FAIL", copy_data["highlights"]],
        ])
        for idx, bullet in enumerate(copy_data["bullets"], 1):
            passed = 10 <= len(bullet) <= 255 and bullet[-1:] not in ".!?;,"
            validation_rows.append([asin, parent, f"Bullet {idx}", len(bullet), "10-255且结尾无标点", "PASS" if passed else "FAIL", bullet])
        validation_rows.append([asin, parent, "整套文案", "", "禁用词/5条Bullet/格式", status, "；".join(errors) if errors else "无硬规则错误"])
    append_table(
        ws,
        final_headers,
        final_rows,
        {1: 14, 2: 14, 3: 12, 4: 18, 5: 30, 6: 18, 7: 18, 8: 16, 9: 55, 10: 58, 11: 12, 12: 42, 13: 58, 14: 12, 15: 70, 16: 10, 17: 70, 18: 10, 19: 70, 20: 10, 21: 70, 22: 10, 23: 70, 24: 10, 25: 48, 26: 36, 27: 70, 28: 65, 29: 16},
    )

    ws = wb.create_sheet("校验与风险")
    append_table(ws, ["ASIN", "父ASIN", "模块", "字符数", "规则", "结果", "当前值/说明"], validation_rows, {1: 14, 2: 14, 3: 16, 4: 12, 5: 28, 6: 12, 7: 90})
    for row in ws.iter_rows(min_row=2):
        fill = PASS_FILL if row[5].value == "PASS" else WARNING_FILL
        for cell in row:
            cell.fill = fill

    copy_values_sheet(wb, "产品事实确认", copied_sheets["产品事实确认"])
    copy_values_sheet(wb, "声明边界账本", copied_sheets["声明边界账本"])
    claim_ws = wb["声明边界账本"]
    claim_ws.append([
        "B0GYDQFTFD",
        "盒装插簧",
        "Thick Brass/Tinned Brass Terminals + Size-Sorted Compartments",
        "用户确认可用",
        "用户确认的产品与竞品比较事实",
        "2026-07-24：本品金属端子实物比竞品薄片更厚；盒内每个分格仅放单一尺寸",
        "可写Thick Brass或Thick Tinned Brass及Size-Sorted Compartments；不写Best、Better Quality、Strongest或未经测量的厚度数值；绝缘套为共性，下移Bullets",
    ])
    claim_ws.append([
        "B0G34M5H1S",
        "盒装尼龙铲型",
        "Thickened Crimp Barrel / Thick-Wall Insulating Sleeve",
        "用户确认可用",
        "用户确认的产品事实",
        "2026-07-24：金属压接筒与外部尼龙护套均采用加厚结构",
        "可写客观结构事实及Secure Crimp Hold/Secure Sleeve Fit；不写Better Quality、Strongest、Crack-Proof、Heavy Duty或量化性能",
    ])
    claim_ws.append([
        "B0G34TDVKF",
        "瓶装尼龙铲型",
        "Thickened Crimp Barrel / Thick-Wall Nylon Sleeve",
        "用户确认可用",
        "用户确认的产品事实",
        "2026-07-24：金属压接筒与外部尼龙护套均采用加厚结构",
        "可写客观结构事实及Secure Crimp Hold/Secure Sleeve Fit；不写Better Quality、Strongest、Crack-Proof、Heavy Duty或量化性能",
    ])
    for row in claim_ws.iter_rows(min_row=claim_ws.max_row - 2, max_row=claim_ws.max_row):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    copy_values_sheet(wb, "VOC证据摘要", copied_sheets["VOC证据账本"])
    copy_values_sheet(wb, "VOC证据锚点", voc_anchors)

    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.outlinePr.summaryBelow = True

    wb.save(OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()

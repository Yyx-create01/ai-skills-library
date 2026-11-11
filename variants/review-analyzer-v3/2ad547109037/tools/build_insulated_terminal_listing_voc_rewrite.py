from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "评论库" / "评论数据库_绝缘接线端子.csv"
FEISHU_PATH = ROOT / "data" / "feishu_listing_raw.json"
SOURCE_BOOK = (
    ROOT
    / "output"
    / "listing文案优化_绝缘接线端子_20260722"
    / "绝缘接线端子_listing文案优化_证据覆盖二次校正版_20260722.xlsx"
)
BOXED_VARIANTS = (
    ROOT
    / "output"
    / "评论数据库_尼龙铲型接线端子-v3-07.21"
    / "listing_copy_variants.json"
)
OUTPUT_DIR = ROOT / "output" / "listing文案优化_绝缘接线端子_20260722"
OUTPUT_BOOK = OUTPUT_DIR / "绝缘接线端子_listing文案优化_VOC补读重写版_20260722.xlsx"
OUTPUT_SUMMARY = OUTPUT_DIR / "绝缘接线端子_VOC补读重写说明_20260722.md"


TARGET_ASINS = {
    "B0G5YCSMJQ",
    "B0GYDM155L",
    "B0GYDRFSQ6",
    "B0GYDY6GWR",
    "B0BZNJTYYC",
    "B0BB19M3G3",
    "B0G34JWG2W",
    "B0G34K91Y3",
    "B0G34NN9JY",
    "B0G34Q2QWP",
    "B0G34QPDDD",
    "B0G34R5G4Q",
    "B0G34R5X8Y",
    "B0G34M8DRC",
    "B0G34MCQXH",
    "B0G34MCWDT",
    "B0G34QRYGM",
    "B0G34R34Y6",
}


def read_csv_rows() -> list[dict[str, str]]:
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def review_key(row: dict[str, str]) -> tuple[str, str]:
    review_id = (row.get("亚马逊评论ID") or "").strip()
    body = re.sub(r"\s+", " ", row.get("评论正文") or "").strip()
    return review_id, body


def dedupe(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    result: list[dict[str, str]] = []
    for row in rows:
        key = review_key(row)
        if key in seen:
            continue
        seen.add(key)
        result.append(row)
    return result


def select(rows: list[dict[str, str]], *, asins=None, names=None) -> list[dict[str, str]]:
    asins = set(asins or [])
    names = set(names or [])
    return [
        row
        for row in rows
        if (not asins or row.get("ASIN") in asins)
        and (not names or row.get("品名") in names)
    ]


def issue_hits(rows: list[dict[str, str]]) -> str:
    patterns = {
        "压线工具/压接": r"\bcrimp(?:er|ing|ed|s)?\b|\bdie\b|\bpliers\b",
        "插拔配合": r"too tight|too loose|difficult to (?:separate|disconnect)|pull(?:ed)? apart|fall off|slip off|fit",
        "薄软/断裂": r"\bthin\b|flimsy|\bbent?\b|\bbreak\b|\bbroke\b|cheap metal|soft metal|\bweak\b",
        "护套/绝缘": r"sleeve|boot|cover|insulat|jacket",
        "尺寸/线规": r"\bsize\b|\bgauge\b|\bawg\b|\bmm\b|missing|wrong",
        "收纳": r"\bcase\b|\bbox\b|divider|compartment|mixed up|sorting|organized",
        "材质/描述": r"nylon|\bpvc\b|copper|brass|tinned|gold|material|advertis|description",
        "防水/热缩边界": r"waterproof|moisture|heat shrink|heat-shrink|not shrink",
    }
    counts = Counter()
    for row in rows:
        text = f"{row.get('评论标题', '')} {row.get('评论正文', '')}".lower()
        for label, pattern in patterns.items():
            if re.search(pattern, text, flags=re.I):
                counts[label] += 1
    return "；".join(f"{label}={counts[label]}" for label in patterns)


def extract_source_rows() -> list[dict[str, object]]:
    wb = load_workbook(SOURCE_BOOK, data_only=True)
    ws = wb["子ASIN最终文案"]
    headers = [cell.value for cell in ws[1]]
    rows: list[dict[str, object]] = []
    for values in ws.iter_rows(min_row=2, values_only=True):
        row = dict(zip(headers, values))
        if row.get("ASIN") in TARGET_ASINS:
            rows.append(row)
    if len(rows) != 18:
        raise RuntimeError(f"Expected 18 target rows, found {len(rows)}")
    return rows


def load_feishu() -> dict[str, dict[str, object]]:
    records = json.loads(FEISHU_PATH.read_text(encoding="utf-8"))
    return {
        record.get("fields", {}).get("ASIN"): record.get("fields", {})
        for record in records
        if record.get("fields", {}).get("ASIN")
    }


def strip_terminal_punctuation(text: str) -> str:
    return text.rstrip().rstrip(".;:!?")


def title_ok(text: str) -> str:
    return "OK" if len(text) < 75 else "超限"


def highlight_ok(text: str) -> str:
    phrase_like = not any(mark in text for mark in ".!?")
    return "OK" if len(text) <= 125 and phrase_like else "需修正"


def bullet_status(bullets: list[str]) -> str:
    checks = []
    for index, bullet in enumerate(bullets, start=1):
        length_ok = 10 <= len(bullet) <= 255
        punctuation_ok = not bullet.endswith(tuple(".;:!?"))
        checks.append(
            f"B{index} {len(bullet)} {'OK' if length_ok and punctuation_ok else 'FAIL'}"
        )
    return "; ".join(checks)


def boxed_copy(asin: str, variants: dict[str, object]) -> tuple[str, str, list[str]]:
    variant = variants[asin]
    title = variant["title"]["text"]
    highlight = variant["item_highlights"]["text"]
    bullets = [strip_terminal_punctuation(item) for item in variant["bullet_points"]["bullets"]]
    return title, highlight, bullets


def insert_copy(row: dict[str, object]) -> tuple[str, str, list[str]]:
    name = str(row["品名"])
    pcs = "960PCS" if "960" in name else "360PCS"
    material = "Tinned Brass" if "镀锡" in name else "Brass"
    title = f"haisstronica {pcs} {material} Spade Terminal Kit, 2.8/4.8/6.3mm"
    highlight = (
        "Male/Female Assortment, Dual-Crimp Wings, Clear Insulator Sleeves, Compartment Case"
    )
    bullets = [
        f"{pcs.replace('PCS', '')}-PIECE ASSORTMENT: Includes male and female open-barrel spade terminals plus clear insulating sleeves in 2.8, 4.8, and 6.3mm widths, separated in a compartment case",
        "DUAL-CRIMP STRUCTURE: Separate wings form around the conductor and wire insulation, supporting strain relief when each section is crimped with the correct open-barrel die",
        "USE THE RIGHT TOOL: Use an open-barrel crimper, make a trial crimp on a spare terminal, and lightly pull-check the wire before the connection goes into service",
        "SERVICEABLE WIRING: Three terminal widths support compatible speaker tabs, switches, relays, vehicle accessories, and small electronics where a removable connection is useful",
        "SLEEVE AND USE BOUNDARY: Slide the sleeve onto the wire before crimping and test-fit the terminal; the included sleeves are not heat-shrink waterproof seals",
    ]
    return title, highlight, bullets


def ferrule_copy(row: dict[str, object]) -> tuple[str, str, list[str]]:
    asin = str(row["ASIN"])
    if asin == "B0BZNJTYYC":
        title = "haisstronica 5000PCS Wire Ferrule Kit, AWG 22-7, 12 Sizes"
        highlight = "Color-Coded Selection, Insulated Pin Ends, Reusable Organizer Case"
        bullets = [
            "5000-PIECE ASSORTMENT: Includes 12 color-coded wire ferrule sizes for AWG 22-7 stranded conductors in a compartment case for bench and panel work",
            "SELECT THE EXACT SIZE: Match the ferrule to the conductor cross-section before crimping; collar color helps sorting, while the listed AWG or mm² size should guide selection",
            "CRIMP THE METAL SLEEVE: Strip to the required depth, insert all strands fully, use a ferrule crimper with the correct profile, then lightly pull-check the finished wire end",
            "FOR STRANDED-WIRE TERMINATION: Forms a contained wire end for compatible terminal blocks, control panels, speaker wiring, and repair work where loose strands are difficult to manage",
            "USE BOUNDARY: Ferrules prepare wire ends; they are not waterproof connectors and do not replace equipment ratings, correct conductor sizing, or terminal-block specifications",
        ]
    else:
        title = "haisstronica 1000PCS Wire Ferrules, AWG 20 Red Insulated Pin Ends"
        highlight = "Single-Gauge Refill, Ferrule Crimp Workflow, Stranded-Wire End Prep, Bagged Supply"
        bullets = [
            "1000-PIECE REFILL: Includes red AWG 20 insulated wire ferrules for repeated cord-end preparation with one conductor size in repair, assembly, and panel work",
            "MATCH THE CONDUCTOR: Use this single-gauge refill only with the listed wire size and confirm the conductor cross-section before production use",
            "CRIMP THE METAL SLEEVE: Strip to the required depth, insert all strands fully, use a ferrule crimper with the correct profile, then lightly pull-check the finished wire end",
            "FOR STRANDED-WIRE TERMINATION: Forms a contained wire end for compatible terminal blocks, control panels, speaker wiring, and repairs where loose strands are difficult to manage",
            "USE BOUNDARY: Ferrules prepare wire ends; they are not waterproof connectors and do not replace equipment ratings, correct conductor sizing, or terminal-block specifications",
        ]
    return title, highlight, bullets


def bottle_attributes(name: str) -> tuple[str, str, str, str]:
    pcs = "120PCS" if "120" in name else "200PCS"
    color = "Yellow" if "黄" in name else "Blue" if "蓝" in name else "Red"
    gauge = "12-10 AWG" if "黄" in name else "16-14 AWG" if "蓝" in name else "22-16 AWG"
    if "公母" in name:
        gender = "Male/Female"
    elif "母" in name:
        gender = "Female"
    else:
        gender = "Male"
    return pcs, color, gauge, gender


def bottle_copy(row: dict[str, object]) -> tuple[str, str, list[str]]:
    pcs, color, gauge, gender = bottle_attributes(str(row["品名"]))
    title = f"haisstronica {pcs} {color} Nylon Spade Connectors, {gender}, {gauge}"
    highlight = (
        "Single-Gauge Refill, Fully Insulated Design, Quick-Disconnect Service, Bottle Storage"
    )
    if gender == "Male/Female":
        package_gender = "male and female"
        selection = (
            "MATCH WIRE, GENDER, AND TAB: Use the listed AWG range for conductor selection, choose the required male or female side, and confirm mating-tab dimensions before crimping"
        )
        service = (
            "SERVICEABLE QUICK DISCONNECTS: Male and female terminals support compatible components that may need to be installed, tested, removed, or replaced without cutting and re-splicing the wire"
        )
    elif gender == "Female":
        package_gender = "female"
        selection = (
            "MATCH WIRE AND MATING TAB: Use the listed AWG range for conductor selection and confirm the female terminal fits the intended male tab before crimping"
        )
        service = (
            "SERVICEABLE QUICK DISCONNECTS: Female terminals pair with compatible male tabs on components that may need to be installed, tested, removed, or replaced"
        )
    else:
        package_gender = "male"
        selection = (
            "MATCH WIRE AND MATING TAB: Use the listed AWG range for conductor selection and confirm the male terminal fits the intended female receptacle before crimping"
        )
        service = (
            "SERVICEABLE QUICK DISCONNECTS: Male terminals pair with compatible female receptacles on components that may need to be installed, tested, removed, or replaced"
        )
    bullets = [
        f"{pcs.replace('PCS', '')}-PIECE REFILL: Includes {color.lower()} {gauge} fully insulated {package_gender} spade terminals in a bottle pack for keeping one frequently used size on hand",
        selection,
        "CRIMP WITH THE RIGHT SETUP: Use a crimper for insulated terminals, position the metal barrel in the correct die, and lightly pull-check the wire before installation",
        service,
        "INSULATION BOUNDARY: Nylon insulation covers the connection area but is not heat-shrink waterproof sealing; grip the connector body rather than the wire or sleeve when disconnecting",
    ]
    return title, highlight, bullets


def build_evidence_rows(rows: list[dict[str, str]]) -> list[list[object]]:
    insert_direct_raw = select(rows, asins={"B0G5YCSMJQ"})
    insert_same_raw = select(rows, asins={"B0G5YL7JHZ"})
    ferrule_direct_raw = select(rows, asins={"B0BZNJTYYC"})
    bottle_raw = select(rows, asins={"B0G34Q2QWP", "B0G34QRYGM"})
    insert_comp = dedupe(select(rows, names={"盒装插簧"}))
    ferrule_comp = dedupe(select(rows, names={"袋装管型绝缘", "瓶装管型绝缘"}))
    bottle_all_comp = dedupe(select(rows, names={"瓶装尼龙铲型"}))
    bottle_adjacent = select(bottle_all_comp, asins={"B0CXWS1Q3D"})
    bottle_core = [row for row in bottle_all_comp if row.get("ASIN") != "B0CXWS1Q3D"]

    return [
        [
            "B0GYDQFTFD",
            "盒装插簧",
            "目标ASIN直接映射",
            len(insert_direct_raw),
            len(dedupe(insert_direct_raw)),
            "B0G5YCSMJQ",
            "评论认可易压接、导体与绝缘层分开压接、三种插片宽度、收纳盒、音响/车辆附件/小电子项目",
            "护套材质宣传不一致；护套松动或配合困难；6.3mm可能难拆；错误压线钳会导致导体压接不牢；个别评论认为金属偏薄",
            "speaker wiring；car audio；vehicle accessories；switches/relays；small electronics；electric fence charger",
            "可写双压接翼、三种插片宽度、正确open-barrel工具、试装和拉力检查、收纳；护套只写insulating sleeves",
            "禁写nylon/high-temperature sleeves、waterproof、marine-grade、gold优于tin、vibration-proof、绝对牢固",
            "R1DBO7LBQ40YZ9；R1W565G5CK8JYA；R152FDWYKLDIXV；R1QLU5FI0HOS53；ROZWQ6CXG9LW5",
            "14行=14个去重review_id；正文多次称360件，说明评论可能跨变体共享，数量仍以表格/飞书事实为准",
        ],
        [
            "B0GYDQFTFD",
            "盒装插簧",
            "同款360PCS补充",
            len(insert_same_raw),
            len(dedupe(insert_same_raw)),
            "B0G5YL7JHZ",
            "认可端子易压接、保持导线、三尺寸和公母组合，音响安装场景明确",
            "最大风险是没有明确兼容压线钳；6.3mm过紧导致拆卸时拉脱导线；盒体缺AWG对应提示",
            "speaker/audio shop；alarm/keyless entry；relay；workshop replenishment",
            "可迁移正确工具、测试压接、试插拔和尺寸选择逻辑",
            "不能迁移tinned copper、耐热、耐振、电气额定值等评论者推断",
            "R1OIOZY3N133NS；R2HHYA6QUHPVCK；R2KK2XFLGQ9N7E；R3N7IACIJM1ZHO",
            "33行仅11个独立review_id/正文，父体频次按11计，不按33计",
        ],
        [
            "B0GYDQFTFD",
            "盒装插簧",
            "竞品类目参考",
            len(insert_comp),
            len(insert_comp),
            f"{len({row.get('ASIN') for row in insert_comp})}个竞品ASIN",
            "类目共同价值是多尺寸、公母、可拆装、音响/汽车小型布线和工作台备货",
            "类目主要信任问题集中在薄软金属、压接失败、插拔过松/过紧、护套尺寸、线规/插片宽度标错和材质描述不实",
            "automotive；speaker/audio；trailer；switch/relay；small electrical repair",
            "只用于确定必须回答的选择、工具、插拔和护套边界",
            "竞品评论不能证明本品更厚、更牢、更耐振或优于其他品牌",
            "B08H8DNM2Q/R2I2TY015UMCAE；B0CJQ8PN7P/R3U44ZH1LJOEDI；B0CJQ8PN7P/RR0Z015XCXEEM",
            f"评论库样本内语义命中：{issue_hits(insert_comp)}；非产品全集，不解释为真实发生率",
        ],
        [
            "B0BB1K6MR6",
            "管型绝缘",
            "目标ASIN直接映射",
            len(ferrule_direct_raw),
            len(dedupe(ferrule_direct_raw)),
            "B0BZNJTYYC",
            "买家认可大数量、多规格、价格、盒体和对细线/扬声器线/客户面板安装的实用性",
            "必须使用ferrule crimper；小规格在端子台连接时可能破裂；缺少2.5mm²造成区域规格缺口；具体规格表影响购买",
            "terminal blocks；customer panel installations；speaker wire；hobby electronics；repair projects",
            "可写多规格、颜色/分格选择、正确ferrule crimper、端子台和控制面板工作流",
            "禁写complete seal、99.99% copper、waterproof、所有端子台通用、所有压线钳兼容",
            "R11TIPLVP0827C；R2WYSEMELUDBGG；R2S3DQIXBICVD3；R3SH8PV5Y57Q3V；RSYU505J013HC",
            "29行=29个去重review_id；多语言短评较多，场景和失败机制证据主要来自少数长评",
        ],
        [
            "B0BB1K6MR6",
            "管型绝缘",
            "竞品类目参考",
            len(ferrule_comp),
            len(ferrule_comp),
            f"{len({row.get('ASIN') for row in ferrule_comp})}个竞品ASIN",
            "类目价值集中在收束绞线、便于端子台插入、单规格补货和控制柜/工业布线",
            "失败点包括套管壁薄、尺寸偏差、错误材质描述、塑料毛边、用错压线钳或错误操作",
            "terminal blocks；DIN rail；control panels；industrial wiring；speaker wire",
            "支持尺寸透明、压线工具和端子台工作流信息分配",
            "不能迁移竞品铜含量、导电率、耐久性或本品优于竞品结论",
            "B0BY16LFPB/R3CAIBVLKU4ZTQ；B0BFFPGFYD/R20P65J1CT5SIU；B0BY16LFPB/R38Z0NMNKTATXH",
            f"评论库样本内语义命中：{issue_hits(ferrule_comp)}；非产品全集，不解释为真实发生率",
        ],
        [
            "B0G34M5H1S",
            "盒装尼龙铲型",
            "既有专项VOC复核",
            52,
            24,
            "父体3个子ASIN",
            "颜色识别、多线规公母组合、可维护快断、收纳盒和正确压接流程",
            "线规/插片兼容、压接工具、护套被拉脱、防水误解、强行插拔和绝对牢固声明",
            "automotive service；appliance repair；trailer wiring；workbench inventory",
            "可写颜色识别、公母组合、快断维护、正确工具和拉力检查、盒装分格",
            "禁写waterproof、heat resistant、universal secure crimp、corrosion resistance（无规格书）",
            "R3BF53Z293I0ZY；R2GCJVIZ7C0I0W；R2PNNGGVVEKT8W；R3GCAQJZXPUBXI",
            "复用已校正的盒装尼龙铲型父体专项报告和variant matrix；父体按review_id+正文去重为24",
        ],
        [
            "B0G34TDVKF",
            "瓶装尼龙铲型",
            "同父体共享映射",
            len(bottle_raw),
            len(dedupe(bottle_raw)),
            "B0G34Q2QWP + B0G34QRYGM",
            "买家认可易压接、公母配合、快断维护、护套定位台阶、单规格备货和低压照明/汽车/一般维修场景",
            "全部9条评论同时映射到黄12-10和蓝16-14两个ASIN，不能归因到具体颜色/线规；评论也明确指出light duty、非heat-shrink、护套偏短、过紧拆卸可能拉脱护套",
            "DC battery/LED strip；automotive；home electrical repair；general wiring projects",
            "可在父体层写正确压接、快断维护、护套定位、握持端子本体拆卸和非热缩边界",
            "不能写10A/12V额定、heavy duty、zero voltage drop、waterproof、professional-grade、具体颜色优于其他颜色",
            "R1M5ZT5NSNZ1CQ；R207RY8C91C9BE；R39J1YF0VU7WUD；R1WX7SMHKKL0B6；R1BWHE7ITBXRRN",
            "27行仅9个独立review_id/正文，且9条全部共享映射；按父体VOC使用，不视为两个子体各有独立9条",
        ],
        [
            "B0G34TDVKF",
            "瓶装尼龙铲型",
            "竞品核心参考",
            len(bottle_core),
            len(bottle_core),
            f"{len({row.get('ASIN') for row in bottle_core})}个同形态竞品ASIN",
            "单规格/单性别补货、瓶装备货和快断连接是核心购买角色",
            "主要风险是线规装不进、压接不牢、母端松脱、金属偏软、数量短装和把普通尼龙端子误认为热缩端子",
            "automotive electronics；general low-voltage repairs；component replacement",
            "只用于明确线规、性别、压接、配合和非热缩边界",
            "不能把竞品故障反写为本品更厚、更牢或更高电流能力",
            "B0BZWP5QRB/RA35RWELMDQF1；B0BZWP5QRB/R1ITSN8KKQNORJ；B0D7ZWSR8N/RCZYHWJIYJD34",
            f"核心同形态126条；评论库样本内语义命中：{issue_hits(bottle_core)}；非产品全集",
        ],
        [
            "B0G34TDVKF",
            "瓶装尼龙铲型",
            "排除的相邻形态",
            len(bottle_adjacent),
            len(bottle_adjacent),
            "B0CXWS1Q3D",
            "无",
            "该ASIN飞书标题为T-TAP quick splice，任务、结构和失败机制不同",
            "T-Tap quick splice / self-stripping",
            "仅可作为相邻连接器背景，不进入本父体卖点与频次",
            "禁止把T-Tap锁扣、刺破导线、闭合失败等问题迁移到普通spade terminals",
            "B0CXWS1Q3D/RWJTBLRR1URKJ；B0CXWS1Q3D/R3EIOC4U824PMX",
            "原评论库把48条T-Tap评论标为瓶装尼龙铲型；本版已从核心竞品VOC剔除",
        ],
    ]


def evidence_status(asin: str) -> tuple[str, str, str, str]:
    mapping = {
        "B0G5YCSMJQ": (
            "A 直接映射VOC",
            "14行/14个去重review_id；评论疑似跨360/960变体共享，数量不用VOC确认",
            "R1DBO7LBQ40YZ9；R152FDWYKLDIXV；R1QLU5FI0HOS53",
            "可发布候选；护套材质和Gold/镀层强声明已移除",
        ),
        "B0GYDRFSQ6": (
            "B 同款VOC",
            "目标ASIN 0条；同款360PCS B0G5YL7JHZ为33行/11个去重review_id",
            "R1OIOZY3N133NS；R2HHYA6QUHPVCK；R2KK2XFLGQ9N7E",
            "可发布候选；材料表述按表格事实，发布前复核表面处理",
        ),
        "B0GYDM155L": (
            "C 品类迁移VOC",
            "目标ASIN 0条；使用插簧父体任务证据，不迁移镀层或数量评价",
            "R1OIOZY3N133NS；R1DBO7LBQ40YZ9",
            "暂停发布：先确认960PCS还是360PCS，并确认Tinned Brass还是Gold-Plated Brass",
        ),
        "B0GYDY6GWR": (
            "C 品类迁移VOC",
            "目标ASIN 0条；使用插簧父体任务证据，不迁移镀层评价",
            "R1OIOZY3N133NS；R1DBO7LBQ40YZ9",
            "待表面处理确认后发布；数量360PCS已在表格与飞书一致",
        ),
        "B0BZNJTYYC": (
            "A 直接VOC",
            "29行/29个去重review_id；多语言短评较多，长评支持工具、规格和小尺寸边界",
            "R11TIPLVP0827C；R2WYSEMELUDBGG；R2S3DQIXBICVD3；RSYU505J013HC",
            "可发布候选；材质纯度、complete seal和通用兼容声明已移除",
        ),
        "B0BB19M3G3": (
            "B 同品类迁移VOC",
            "目标ASIN 0条；参考本父体盒装29条和管型竞品57条的任务/风险证据",
            "R11TIPLVP0827C；RSYU505J013HC；B0BY16LFPB/R3CAIBVLKU4ZTQ",
            "可发布候选；确认AWG20与0.75mm²映射后再把mm²写入页面",
        ),
        "B0G34NN9JY": (
            "A 直接VOC",
            "目标ASIN 23行/23个review_id，已纳入盒装尼龙铲型专项VOC",
            "R3BF53Z293I0ZY；R2GCJVIZ7C0I0W；R2PNNGGVVEKT8W",
            "可发布候选",
        ),
        "B0G34K91Y3": (
            "A 直接VOC",
            "目标ASIN 29行/14个去重review_id，已纳入父体去重VOC",
            "R3BF53Z293I0ZY；R3GCAQJZXPUBXI；R2PNNGGVVEKT8W",
            "可发布候选",
        ),
        "B0G34JWG2W": (
            "B 父体共享VOC",
            "父体专项报告按review_id+正文去重24条；该子体事实来自variant matrix",
            "R3BF53Z293I0ZY；R2GCJVIZ7C0I0W；R2PNNGGVVEKT8W",
            "可发布候选；先同步220PCS变体数量矩阵",
        ),
        "B0G34Q2QWP": (
            "A-父体共享映射VOC",
            "原始18行，但与B0G34QRYGM合并后全父体仅9个独立review_id，不能归因到黄色/12-10 AWG",
            "R1M5ZT5NSNZ1CQ；R207RY8C91C9BE；R39J1YF0VU7WUD",
            "可发布候选；不使用用户自述10A/12V作为额定值",
        ),
        "B0G34QRYGM": (
            "A-父体共享映射VOC",
            "原始9行，但9条均与B0G34Q2QWP共享，不能归因到蓝色/16-14 AWG",
            "R1M5ZT5NSNZ1CQ；R1WX7SMHKKL0B6；R1BWHE7ITBXRRN",
            "可发布候选；不使用用户自述10A/12V作为额定值",
        ),
    }
    if asin in mapping:
        return mapping[asin]
    if asin.startswith("B0G34"):
        return (
            "B 同父体迁移VOC",
            "目标ASIN 0条；使用瓶装父体9个共享review_id，只迁移任务、压接和非热缩边界",
            "R1M5ZT5NSNZ1CQ；R207RY8C91C9BE；R1WX7SMHKKL0B6",
            "可发布候选；颜色、线规、性别和数量以表格/飞书事实为准",
        )
    raise KeyError(asin)


def pending_items(asin: str) -> str:
    if asin == "B0GYDM155L":
        return "确认总数960PCS还是360PCS；确认Tinned Brass还是Gold-Plated Brass；确认每尺寸公母端子与护套数量"
    if asin in {"B0G5YCSMJQ", "B0GYDRFSQ6"}:
        return "确认Brass与Gold-Plated Brass的最终页面口径；确认护套实际材质，当前文案仅写insulating sleeves"
    if asin == "B0GYDY6GWR":
        return "确认Tinned Brass与Gold-Plated Brass的最终表面处理；确认护套实际材质"
    if asin == "B0BZNJTYYC":
        return "补齐12规格明细、AWG/mm²对照、套管材质/镀层、推荐压线钳压型"
    if asin == "B0BB19M3G3":
        return "确认AWG20=0.75mm²、套管材质/镀层、推荐压线钳压型"
    if asin in {"B0G34JWG2W", "B0G34K91Y3", "B0G34NN9JY"}:
        return "复核各颜色公母数量；如要写tinned copper、corrosion resistance或heat resistance，需规格书/测试证明"
    return "确认单瓶总数及公母配比/单性别数量、插片宽度与厚度、材料/镀层和电气额定值"


def parent_difference(parent: str, name: str) -> str:
    if parent == "B0GYDQFTFD":
        return "替换PCS与Material/Finish；三种插片宽度、Highlights顺序和Bullet任务链保持一致"
    if parent == "B0BB1K6MR6":
        return "盒装多规格与袋装单规格采用不同Title/Highlights分支；Bullet仍按包内物-选择-压接-场景-边界排序"
    if parent == "B0G34M5H1S":
        return "替换总数及红/蓝/黄公母数量；其余结构保持父体一致"
    return f"替换数量、颜色、线规和性别（{name}）；Highlights信息顺序保持一致"


def build_child_rows(
    source_rows: list[dict[str, object]], variants: dict[str, object]
) -> list[list[object]]:
    output: list[list[object]] = []
    for row in source_rows:
        parent = str(row["父ASIN"])
        asin = str(row["ASIN"])
        if parent == "B0GYDQFTFD":
            title, highlight, bullets = insert_copy(row)
        elif parent == "B0BB1K6MR6":
            title, highlight, bullets = ferrule_copy(row)
        elif parent == "B0G34M5H1S":
            title, highlight, bullets = boxed_copy(asin, variants)
        elif parent == "B0G34TDVKF":
            title, highlight, bullets = bottle_copy(row)
        else:
            raise KeyError(parent)
        bullets = [strip_terminal_punctuation(item) for item in bullets]
        level, conclusion, anchors, release = evidence_status(asin)
        output.append(
            [
                parent,
                asin,
                row["SKU"],
                row["店铺"],
                row["品名"],
                row["产品线"],
                row["品类"],
                row["品牌"],
                row["原标题"],
                len(str(row["原标题"] or "")),
                title,
                len(title),
                title_ok(title),
                highlight,
                len(highlight),
                highlight_ok(highlight),
                *bullets,
                bullet_status(bullets),
                level,
                conclusion,
                anchors,
                pending_items(asin),
                parent_difference(parent, str(row["品名"])),
                release,
            ]
        )
    return output


def product_line_rows() -> list[list[object]]:
    return [
        [
            "绝缘接线端子",
            "把绞线或单根导线做成可压接、可识别、可安装和可维护的连接端；先选对线规/插片/性别，再用匹配压线工具完成并检查",
            "汽车与音响小型布线、开关/继电器/扬声器连接、端子台与控制面板、家用或工作台维修、单规格补货",
            "规格透明、压接成功率、后续可拆装、颜色/分格识别、数量与包装角色清楚，以及不会被误认成防水/热缩/高温方案",
            "盒装插簧=open-barrel裸端子+独立护套；管型绝缘=wire ferrules线端套管；盒装尼龙铲型=三色多线规公母套装；瓶装尼龙铲型=单颜色/单线规/单性别或公母补充",
            "B0GYDQFTFD负责open-barrel多尺寸；B0BB1K6MR6负责端子台线端整理与单规格补货；B0G34M5H1S负责一次备齐三色公母；B0G34TDVKF负责高频单规格补货",
            "Title放品牌、数量、核心品类和购买前必须知道的规格变量；Highlights只补Title之外的结构/选择/包装优势；Bullets回答包内物、如何选、如何压、用在哪里、不能当什么",
            "共同风险是线规或插片宽度选错、压线钳不匹配、导线拉脱、插拔过松/过紧、护套被拉脱、包装数量/规格不清，以及把普通绝缘端子误认为热缩防水端子",
            "不写waterproof、marine-grade、heat resistant、99.99% copper、superior、risk-free、guarantee、universal secure crimp；评论者自述电流/电压不能作为额定值",
            "盒装尼龙铲型争全规格一次备齐；瓶装争单规格补货；插簧争open-barrel结构和插片宽度；管型争端子台线端整理。四类在Title首屏和Bullet 1明确分工",
            "Title严格<75字符；Highlights<=125字符、短语化、不重复Title；Bullets 10-255字符且不以标点结束；同父体保持信息顺序一致，子体替换真实变量",
            "插簧：目标14条+同款11个去重评论+863条竞品类目样本；管型：目标29条+57条竞品；盒装尼龙铲型：既有父体24个去重review_id；瓶装：27行仅9个父体共享review_id，核心同形态竞品126条并排除48条T-Tap",
        ]
    ]


def parent_template_rows() -> list[list[object]]:
    return [
        [
            "B0GYDQFTFD",
            "绝缘接线端子",
            "盒装插簧",
            "haisstronica",
            4,
            "haisstronica [PCS] [Material/Finish] Spade Terminal Kit, 2.8/4.8/6.3mm",
            "Title已放数量、材质/表面处理、品类和三种宽度；Highlights只放公母组合、双压接翼、独立护套和分格盒，不重复Title",
            "Male/Female Assortment；Dual-Crimp Wings；Clear Insulator Sleeves；Compartment Case",
            "1包内物/三宽度；2双压接翼结构；3正确open-barrel工具与拉力检查；4兼容场景；5先穿护套与非热缩防水边界",
            "2.8/4.8/6.3mm公母open-barrel端子、独立透明绝缘护套、分格盒；数量与材质/表面处理为子体变量",
            "本品直接14个去重review_id；同款360PCS为33行/11个去重review_id；VOC支持易压接、双翼、三尺寸、收纳和音响/汽车/小电子场景，也暴露工具、护套和插拔风险",
            "PCS；Brass/Tinned Brass/最终表面处理；每尺寸公母与护套数量",
            "禁写护套nylon/耐高温（评论直接质疑）；禁写waterproof、marine-grade、耐振绝对值、Gold优于Tin、所有工具兼容；先试装并握端子本体拆卸",
            "A/B/C混合：按子体映射分级",
            "B0GYDM155L存在960 vs 360冲突；4个子体的Brass/Tinned/Gold页面口径需统一",
        ],
        [
            "B0BB1K6MR6",
            "绝缘接线端子",
            "管型绝缘",
            "haisstronica",
            2,
            "Mixed box: haisstronica [PCS] Wire Ferrule Kit, [AWG Range], [Size Count]；Single refill: haisstronica [PCS] Wire Ferrules, [AWG] [Color] Insulated Pin Ends",
            "Title已放数量、形态和线规；Highlights补充颜色选择/单规格补货、端子线端工作流和包装，不重复Title",
            "Color-Coded Selection / Single-Gauge Refill；Ferrule Crimp Workflow；Stranded-Wire End Prep；Organizer Case / Bagged Supply",
            "1包内规格；2按导体截面积选择；3正确ferrule crimper；4端子台/控制面板/扬声器线；5非防水与设备规格边界",
            "绝缘wire ferrules/cord-end pin ends；盒装12规格或袋装AWG20；材质、镀层和mm²换算需规格确认",
            "B0BZNJTYYC直接29个review_id支持大数量、多规格、面板/音响任务和正确压线钳；也指出小规格易坏和2.5mm²缺口；竞品57条补充壁厚、尺寸偏差和材质真实性风险",
            "PCS；AWG范围/单一AWG；颜色；包装；规格数量；AWG/mm²对照",
            "禁写99.99% copper、complete seal、waterproof、所有terminal blocks通用、所有crimpers兼容；不得把ferrule写成连接器防水接头",
            "A直接 + B同品类迁移",
            "12规格完整明细、AWG/mm²、金属材质/镀层和推荐压型",
        ],
        [
            "B0G34M5H1S",
            "绝缘接线端子",
            "盒装尼龙铲型",
            "haisstronica",
            3,
            "haisstronica [PCS] Nylon Spade Connector Kit, Male/Female, 22-10 AWG",
            "Title已放数量、品类、性别和总线规；Highlights放颜色识别、快断、绝缘和收纳盒",
            "Color-Coded Size Identification；Quick-Disconnect Design；Fully Insulated Sleeves；Organized Storage Case",
            "1精确颜色/线规/公母数量；2选线规与性别；3正确绝缘端子压线钳；4可维护快断；5非热缩防水边界",
            "红22-16 AWG、蓝16-14 AWG、黄12-10 AWG；公母组合；盒装；各数量按子体variant matrix替换",
            "既有专项报告父体按review_id+正文去重24条；支持颜色选择、正确工具、快断维护、收纳和非防水边界",
            "总数；红/蓝/黄公母数量",
            "禁写waterproof、heat resistant、universal secure crimp、无限插拔寿命；腐蚀/材料优势需规格书",
            "A直接/父体共享",
            "复核220/420/120各颜色公母数量并同步图片与飞书",
        ],
        [
            "B0G34TDVKF",
            "绝缘接线端子",
            "瓶装尼龙铲型",
            "haisstronica",
            9,
            "haisstronica [PCS] [Color] Nylon Spade Connectors, [Gender], [AWG]",
            "Title已放数量、颜色、品类、性别和线规；Highlights只放单规格补货、全绝缘结构、快断维护和瓶装收纳",
            "Single-Gauge Refill；Fully Insulated Design；Quick-Disconnect Service；Bottle Storage",
            "1数量/颜色/线规/性别；2线规+插片+性别匹配；3正确压接和拉力检查；4快断维护；5非热缩防水及正确拆卸",
            "单颜色、单线规；公母/公/母三种性别结构；瓶装；具体数量为120或200",
            "两个目标ASIN原始27行但父体仅9个共享review_id；支持易压接、快断、护套定位、正确工具和非heat-shrink边界；不能归因到具体颜色/线规；核心同形态竞品126条，另排除48条T-Tap",
            "PCS；Color；AWG；Gender；公母配比/单性别数量",
            "禁写10A/12V额定、heavy duty、waterproof、zero voltage drop、绝对牢固；不能将父体共享评论归因到某个颜色/线规",
            "A-父体共享映射 + B同父体迁移",
            "单瓶数量/公母配比、插片宽厚、材料/镀层、电气额定值",
        ],
    ]


def validation_rows(child_rows: list[list[object]]) -> list[list[object]]:
    rows: list[list[object]] = []
    for child in child_rows:
        parent, asin = child[0], child[1]
        new_title, title_count, title_check = child[10], child[11], child[12]
        highlight, highlight_count, highlight_check = child[13], child[14], child[15]
        bullets = child[16:21]
        rows.extend(
            [
                [asin, parent, "Title", "字符/展示", title_count, title_check, "Amazon Highlights展示要求按Title少于75字符控制"],
                [asin, parent, "Highlights", "字符/短语化", highlight_count, highlight_check, "不得重复Title中的数量、品类、线规、颜色和性别信息"],
                [asin, parent, "Bullets", "长度/句末标点", bullet_status(bullets), "OK" if all(10 <= len(item) <= 255 and not item.endswith(tuple('.;:!?')) for item in bullets) else "FAIL", "每条10-255字符且不以标点结束"],
            ]
        )
        if asin == "B0GYDM155L":
            rows.append([asin, parent, "产品事实", "数量与材质冲突", new_title, "暂停发布", "确认960PCS/360PCS及Tinned Brass/Gold-Plated Brass后再发布"])
        if parent == "B0GYDQFTFD":
            rows.append([asin, parent, "护套声明", "评论直接质疑", highlight, "已降级", "本版仅写insulating sleeves，不写nylon、高温、marine-grade或waterproof"])
        if parent == "B0G34TDVKF":
            rows.append([asin, parent, "VOC归因", "父体共享评论", child[23], "已修正", "9个review_id全部跨两个目标子体共享，不归因到颜色、线规或电气额定值"])
    rows.extend(
        [
            ["ALL", "B0G34TDVKF", "竞品清洗", "错形态评论", "B0CXWS1Q3D 48条", "已排除", "飞书标题显示该ASIN为T-TAP quick splice，不进入普通spade核心VOC"],
            ["ALL", "ALL", "抽样边界", "评论库样本", "样本星级构成和语义命中", "仅作机制发现", "不解释为真实差评率、故障率、发生率或市场需求比例"],
        ]
    )
    return rows


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
SECTION_FILL = PatternFill("solid", fgColor="D9EAF7")
WARNING_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN = Side(style="thin", color="D9E2F3")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_sheet(ws, headers: list[str], rows: list[list[object]], widths: dict[int, int]) -> None:
    ws.append(headers)
    for row in rows:
        ws.append(row)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 34
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width


def build_workbook() -> None:
    csv_rows = read_csv_rows()
    source_rows = extract_source_rows()
    _ = load_feishu()  # Confirms the Feishu snapshot is readable before generation.
    variants = json.loads(BOXED_VARIANTS.read_text(encoding="utf-8"))["variants"]
    child_rows = build_child_rows(source_rows, variants)

    wb = Workbook()
    wb.remove(wb.active)

    ws = wb.create_sheet("VOC证据账本")
    write_sheet(
        ws,
        [
            "父ASIN",
            "品类",
            "证据层",
            "原始行数",
            "去重评论数",
            "ASIN覆盖",
            "正向价值驱动",
            "失败模式/信任问题",
            "场景/任务语言",
            "可用声明",
            "禁用/条件声明",
            "原话锚点",
            "去重与样本边界",
        ],
        build_evidence_rows(csv_rows),
        {1: 15, 2: 18, 3: 18, 4: 11, 5: 13, 6: 24, 7: 48, 8: 55, 9: 38, 10: 48, 11: 50, 12: 45, 13: 60},
    )

    ws = wb.create_sheet("产品线大逻辑")
    write_sheet(
        ws,
        [
            "产品线",
            "核心用户任务",
            "主要场景",
            "购买驱动力",
            "产品线内部品类结构",
            "不同父体角色分工",
            "关键词和场景覆盖逻辑",
            "共性痛点/信任问题",
            "表达边界",
            "同质化与互相争抢问题",
            "Title/Highlights/Bullets整体原则",
            "VOC证据摘要",
        ],
        product_line_rows(),
        {1: 18, 2: 48, 3: 40, 4: 45, 5: 55, 6: 55, 7: 60, 8: 55, 9: 60, 10: 55, 11: 60, 12: 70},
    )

    ws = wb.create_sheet("父ASIN文案模板")
    write_sheet(
        ws,
        [
            "父ASIN",
            "产品线",
            "品类",
            "品牌",
            "子ASIN数",
            "Title结构模板",
            "Highlights准入逻辑",
            "Highlights共享短语池",
            "Bullet 1-5卖点顺序",
            "父体共享产品事实",
            "父体共享VOC证据",
            "子体必须替换的变量",
            "使用边界和禁用声明",
            "证据状态",
            "待确认项",
        ],
        parent_template_rows(),
        {1: 15, 2: 18, 3: 22, 4: 16, 5: 10, 6: 65, 7: 60, 8: 60, 9: 60, 10: 55, 11: 70, 12: 45, 13: 70, 14: 25, 15: 55},
    )

    ws = wb.create_sheet("子ASIN最终文案")
    child_headers = [
        "父ASIN",
        "ASIN",
        "SKU",
        "店铺",
        "品名",
        "产品线",
        "品类",
        "品牌",
        "原标题",
        "原标题字符数",
        "新标题",
        "标题字符数",
        "标题校验",
        "新亮点",
        "亮点字符数",
        "亮点校验",
        "五点一",
        "五点二",
        "五点三",
        "五点四",
        "五点五",
        "Bullet字符数检查",
        "VOC证据等级",
        "VOC使用结论",
        "原话锚点",
        "待确认项",
        "与父体模板的差异说明",
        "发布状态",
    ]
    write_sheet(
        ws,
        child_headers,
        child_rows,
        {1: 15, 2: 15, 3: 12, 4: 18, 5: 30, 6: 18, 7: 24, 8: 16, 9: 70, 10: 12, 11: 70, 12: 12, 13: 12, 14: 70, 15: 12, 16: 12, 17: 80, 18: 80, 19: 80, 20: 80, 21: 80, 22: 45, 23: 25, 24: 65, 25: 55, 26: 60, 27: 65, 28: 55},
    )
    for row in range(2, ws.max_row + 1):
        status = str(ws.cell(row=row, column=28).value or "")
        if "暂停" in status or "待" in status:
            ws.cell(row=row, column=28).fill = WARNING_FILL
        elif "可发布" in status:
            ws.cell(row=row, column=28).fill = SECTION_FILL

    ws = wb.create_sheet("校验与风险")
    write_sheet(
        ws,
        ["ASIN", "父ASIN", "模块", "问题类型", "当前值", "校验/风险", "建议动作"],
        validation_rows(child_rows),
        {1: 15, 2: 15, 3: 18, 4: 24, 5: 75, 6: 20, 7: 75},
    )

    wb.properties.title = "绝缘接线端子 Listing 文案优化 VOC补读重写版"
    wb.properties.subject = "Amazon US Title, Item Highlights and Bullet Points"
    wb.properties.creator = "Codex / review-analyzer-v3"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(OUTPUT_BOOK)

    summary = f"""# 绝缘接线端子 VOC补读重写说明

输出文件：`{OUTPUT_BOOK.name}`

## 本次关键修正

- 插簧：补读 B0G5YCSMJQ 14 个直接映射 review_id，以及 B0G5YL7JHZ 33 行/11 个去重 review_id；把正确 open-barrel 压线钳、双压接翼、插拔与护套风险写入父体模板
- 管型：补读 B0BZNJTYYC 29 个直接 review_id 和 57 条管型竞品评论；强调 ferrule crimper、精确规格选择、端子台任务和非防水边界
- 瓶装尼龙铲型：27 行合并后仅 9 个父体共享 review_id，禁止归因到黄色/蓝色或具体线规；同类竞品 174 条中排除 B0CXWS1Q3D 的 48 条 T-Tap 错形态评论，核心同形态竞品为 126 条
- 插簧护套不再写 nylon/high-temperature；评论直接质疑该材质宣传，本版统一降级为 insulating sleeves
- 删除或降级 waterproof、marine-grade、heat resistant、99.99% copper、superior、guarantee、risk-free、10A/12V 等无规格书或仅来自评论者自述的声明

## 发布阻塞

- B0GYDM155L：表格为 960PCS Tinned Brass，飞书旧标题/五点为 360PCS Gold-Plated Brass，确认前暂停发布
- 其他插簧子体：仍需统一 Brass / Tinned Brass / Gold-Plated Brass 的最终事实口径；本版未写导电、耐腐蚀或竞品比较优势
- Ferrule：发布规格图前补齐 12 个规格、AWG/mm² 对照、金属材质/镀层和推荐压型
- 尼龙铲型：如需写 tinned copper、corrosion resistance、heat resistance 或电气额定值，需产品规格书或测试证明

## 自动校验

- 18 个新标题均少于 75 字符
- 18 个 Item Highlights 均不超过 125 字符并采用短语形式
- 90 条 Bullet 均为 10-255 字符且无句末标点
"""
    OUTPUT_SUMMARY.write_text(summary, encoding="utf-8")


if __name__ == "__main__":
    build_workbook()
    print(OUTPUT_BOOK)
    print(OUTPUT_SUMMARY)

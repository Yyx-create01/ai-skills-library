from __future__ import annotations

import csv
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "评论库" / "评论数据库_绝缘接线端子.csv"
NYLON_TAGGED = (
    ROOT
    / "output"
    / "评论数据库_尼龙铲型接线端子-v3-07.21"
    / "评论采集及打标数据_评论数据库_尼龙铲型.csv"
)
FERRULE_TAGGED = (
    ROOT
    / "output"
    / "父体深挖_管型绝缘_20260722"
    / "评论采集及打标数据_管型绝缘_父体深挖.csv"
)
INSERT_SAMPLE_TAGGED = (
    ROOT
    / "output"
    / "父体深挖_盒装插簧_20260722"
    / "评论采集及打标数据_盒装插簧_父体深挖.csv"
)
INSERT_CHECKPOINT_DIR = (
    ROOT
    / "output"
    / "父体深挖_盒装插簧_剩余全量_20260722"
    / "tagging_checkpoints"
)
INSERT_FINAL_TAGGED = (
    ROOT
    / "output"
    / "父体深挖_盒装插簧_最终补齐_20260722"
    / "评论采集及打标数据_盒装插簧_父体深挖_.csv"
)
SOURCE_BOOK = (
    ROOT
    / "output"
    / "listing文案优化_绝缘接线端子_20260722"
    / "绝缘接线端子_listing文案优化_VOC补读重写版_20260722.xlsx"
)
OUTPUT_DIR = ROOT / "output" / "绝缘接线端子_父体深挖_20260722"
OUTPUT_BOOK = OUTPUT_DIR / "绝缘接线端子_listing文案优化_父体深挖重审版_20260722.xlsx"
OUTPUT_SUMMARY = OUTPUT_DIR / "绝缘接线端子_四父体VOC深挖汇总_20260722.md"


PARENTS = {
    "B0GYDQFTFD": {
        "name": "盒装插簧",
        "raw_filter": lambda row: row.get("ASIN") in {"B0G5YCSMJQ", "B0G5YL7JHZ"}
        or row.get("品名") == "盒装插簧",
        "direct_asins": {"B0G5YCSMJQ"},
        "same_asins": {"B0G5YL7JHZ"},
        "thesis": "买家购买的不是一盒金属片，而是能够选对插片宽度、用正确open-barrel压线钳形成双压接，并在维修时可控拆装的连接流程",
        "default_task": "完成可压接、可绝缘、可维护的插片连接",
        "role_note": "本品直接14条；同款360PCS原始33行/11个去重review_id；竞品863条",
    },
    "B0BB1K6MR6": {
        "name": "管型绝缘",
        "raw_filter": lambda row: row.get("ASIN") == "B0BZNJTYYC"
        or row.get("品名") in {"袋装管型绝缘", "瓶装管型绝缘"},
        "direct_asins": {"B0BZNJTYYC"},
        "same_asins": set(),
        "thesis": "Ferrule的价值是把绞线收束成可进入端子台的稳定线端；任务成败取决于截面积选择、套管壁与正确ferrule crimper，而不是泛泛的导电率宣传",
        "default_task": "收束绞线并压接成可安装的线端",
        "role_note": "本品B0BZNJTYYC 29条；B0BB19M3G3无直接评论；竞品57条",
    },
    "B0G34TDVKF": {
        "name": "瓶装尼龙铲型",
        "raw_filter": lambda row: row.get("ASIN")
        in {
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
        or row.get("品名") == "瓶装尼龙铲型",
        "direct_asins": {"B0G34Q2QWP", "B0G34QRYGM"},
        "same_asins": set(),
        "thesis": "瓶装父体的角色是单颜色、单线规、单性别或公母补货；核心价值是快速补齐常用端子并保留快断维护能力，边界是轻载感知、非热缩防水和跨变体评论不可下放",
        "default_task": "完成绝缘快断连接并便于后续维护",
        "role_note": "目标原始27行合并为9个父体共享review_id；竞品174条，其中48条T-Tap排除出核心比较",
    },
}


BOXED_PARENT_REPORT = (
    ROOT
    / "output"
    / "评论数据库_尼龙铲型接线端子-v3-07.21"
    / "最终报告_盒装尼龙铲型VOC.html"
)


PRIMARY_OVERRIDES = {
    # Boxed insert: direct and same-product reviews were individually checked.
    "RP4N88RKVC8ZS": "压接/保持正向",
    "R1DBO7LBQ40YZ9": "绝缘套/护套问题",
    "R3SXH9KGYHEJY7": "压接/保持正向",
    "R152FDWYKLDIXV": "描述/材质不一致",
    "R1QLU5FI0HOS53": "绝缘套/护套问题",
    "R1W565G5CK8JYA": "规格组合/备货价值",
    "R1AI51VQ14DJMD": "金属薄软/断裂",
    "R30DLK06OHG1Z": "规格组合/备货价值",
    "RURBK1F6N7IW0": "尺寸/线规/规格错配",
    "R2JVBTD8FSAPM": "防水/热缩边界",
    "ROZWQ6CXG9LW5": "插拔/配合问题",
    "RJ5LMWNB77133": "规格组合/备货价值",
    "R1GINXDAXAIQLM": "尺寸/线规/规格错配",
    "R3W1NU8IOXOG0M": "规格组合/备货价值",
    "R1CGB7X7YZASN8": "一般正向/符合预期",
    "R1GCCTA8L1HRVE": "插拔/配合问题",
    "R1OIOZY3N133NS": "工具/说明不足",
    "R24DNQT9GSX36Z": "压接/保持正向",
    "R26N7329N6PI35": "规格组合/备货价值",
    "R2FJN7N2WDUK5W": "一般正向/符合预期",
    "R2H7I0PECTJH3V": "压接/保持正向",
    "R2HHYA6QUHPVCK": "工具/说明不足",
    "R2KK2XFLGQ9N7E": "压接/保持正向",
    "R3N7IACIJM1ZHO": "规格组合/备货价值",
    "R3O2EMUQ8E2I6Z": "插拔/维护正向",
    # Ferrule: the long, decision-relevant direct reviews were individually checked.
    "R11TIPLVP0827C": "工具/说明不足",
    "R2S3DQIXBICVD3": "尺寸/线规/规格错配",
    "R2WYSEMELUDBGG": "金属薄软/断裂",
    "R3SH8PV5Y57Q3V": "做工/耐用正向",
    "R3TMEPGK622KNN": "一般正向/符合预期",
    "RSYU505J013HC": "工具/说明不足",
    # Bottle nylon spade: all nine parent-shared review IDs were individually checked.
    "R1BWHE7ITBXRRN": "插拔/配合问题",
    "R1HFYP1VZ5P167": "压接/保持正向",
    "R1M5ZT5NSNZ1CQ": "防水/热缩边界",
    "R1WX7SMHKKL0B6": "压接/保持正向",
    "R207RY8C91C9BE": "金属薄软/断裂",
    "R35QEGWNA8CZUI": "信息不足",
    "R39J1YF0VU7WUD": "金属薄软/断裂",
    "R3SSRG0VTUE7TA": "插拔/维护正向",
    "RO4QSZP2U7895": "规格组合/备货价值",
}


def clean(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    if text.lower() == "nan":
        return ""
    return text.strip()


def normalize_body(value: Any) -> str:
    return re.sub(r"\s+", " ", clean(value))


def key_from_row(row: dict[str, Any]) -> tuple[str, str]:
    review_id = clean(row.get("亚马逊评论ID") or row.get("review_id"))
    body = normalize_body(row.get("评论正文") or row.get("body"))
    return review_id, body


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def checkpoint_rows(path: Path) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for file in sorted(path.glob("batch_*.json")):
        payload = json.loads(file.read_text(encoding="utf-8"))
        for result in payload.get("results", []):
            original = dict(result.get("_original_data") or {})
            original["亚马逊评论ID"] = result.get("review_id", original.get("亚马逊评论ID", ""))
            original["评论标题"] = result.get("title", original.get("评论标题", ""))
            original["评论正文"] = result.get("body", original.get("评论正文", ""))
            original["星级数值"] = result.get("rating", original.get("星级数值", ""))
            original["ASIN"] = result.get("asin", original.get("ASIN", ""))
            original["品名"] = result.get("product_name", original.get("品名", ""))
            for tag, value in (result.get("tags") or {}).items():
                original[tag] = value
            for field, value in (result.get("behavior_evidence") or {}).items():
                original[f"行为证据_{field}"] = value
            output.append(original)
    return output


def behavior_score(row: dict[str, Any]) -> int:
    fields = [
        "行为证据_scene_name",
        "行为证据_action",
        "行为证据_task",
        "行为证据_result",
        "行为证据_why_chain",
        "行为证据_evidence_quote",
        "行为证据_confidence",
    ]
    return sum(bool(clean(row.get(field))) and clean(row.get(field)).lower() != "none" for field in fields)


def build_tag_map() -> dict[tuple[str, str], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rows.extend(read_csv(INSERT_SAMPLE_TAGGED))
    rows.extend(checkpoint_rows(INSERT_CHECKPOINT_DIR))
    rows.extend(read_csv(INSERT_FINAL_TAGGED))
    rows.extend(read_csv(FERRULE_TAGGED))
    rows.extend(read_csv(NYLON_TAGGED))
    mapping: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = key_from_row(row)
        current = mapping.get(key)
        if current is None or behavior_score(row) > behavior_score(current):
            mapping[key] = row
    return mapping


def star_value(row: dict[str, Any]) -> int:
    raw = clean(row.get("星级数值") or row.get("星级"))
    match = re.search(r"[1-5]", raw)
    return int(match.group()) if match else 0


def helpful_value(row: dict[str, Any]) -> int:
    raw = clean(row.get("Helpful数"))
    try:
        return int(float(raw))
    except ValueError:
        return 0


def source_role(parent: str, row: dict[str, Any], mapped_asins: set[str]) -> str:
    asin = clean(row.get("ASIN"))
    config = PARENTS[parent]
    if parent == "B0G34TDVKF" and mapped_asins & config["direct_asins"]:
        return "本品父体共享映射"
    if asin in config["direct_asins"]:
        return "本品直接"
    if asin in config["same_asins"]:
        return "同款/同任务补充"
    if parent == "B0G34TDVKF" and asin == "B0CXWS1Q3D":
        return "相邻形态排除-TTap"
    return "竞品核心"


def primary_issue(row: dict[str, Any]) -> str:
    review_id = clean(row.get("亚马逊评论ID") or row.get("review_id"))
    if review_id in PRIMARY_OVERRIDES:
        return PRIMARY_OVERRIDES[review_id]
    text = " ".join(
        [
            clean(row.get("评论标题")),
            clean(row.get("评论正文")),
            clean(row.get("任务_任务完成度")),
            clean(row.get("质量_材质")),
            clean(row.get("质量_做工")),
            clean(row.get("体验_易用性")),
        ]
    ).lower()
    rating = star_value(row)
    rules = [
        ("描述/材质不一致", r"false advertising|misrepresent|not nylon.*advertis|description states|not as described|wrong material|advertis.*but"),
        ("安全/电气后果", r"fire|short circuit|intermittent short|over voltage|overvoltage|melt|smoke|burn"),
        ("压接保持失败", r"won.?t hold|will not hold|wire.*pull(?:ed)? out|pull(?:ed)? the wire out|fall off.*wire|crimp.*(?:fail|loose|not tight|doesn.?t)|not.*solid connection"),
        ("插拔/配合问题", r"too tight|too loose|difficult to (?:separate|disconnect)|impossible to (?:separate|remove)|won.?t stay on|fall off.*male|slip off|does not fit|would not fit|mate.*(?:fail|loose)|fit.*loose"),
        ("金属薄软/断裂", r"\bthin\b|flimsy|\bweak\b|soft metal|bends? easily|\bbent\b|\bbreaks?\b|\bbroke\b|crack(?:ed|s)?|walls?.*thin|light duty"),
        ("绝缘套/护套问题", r"(?:sleeve|boot|cover|jacket|insulation).*(?:short|loose|thin|flimsy|small|large|fall|slide|problem|won.?t|doesn.?t|not fit)|(?:short|loose|thin|flimsy|small|large|fall|slide|problem).*(?:sleeve|boot|cover|jacket|insulation)|plastic.*(?:flimsy|break|loose)"),
        ("尺寸/线规/规格错配", r"wrong size|size.*(?:off|wrong|missing)|gauge.*(?:wrong|not|fit)|awg.*(?:wrong|not|fit)|2\.5mm|will not accept|won.?t accept|too small|too large|oversized|undersized"),
        ("数量/包装/收纳问题", r"missing|short by|wrong count|half.*container|case.*(?:broke|crack)|box.*(?:broke|crack)|spill|mixed up|divider"),
        ("工具/说明不足", r"right crimping tool|proper crimping tool|correct crimp|specialized crimp|listing doesn.?t say|need.*crimper|crimper.*not|die.*not"),
        ("防水/热缩边界", r"not heat.?shrink|not shrink|not waterproof|no.*waterproof|waterproof.*not|moisture protection"),
    ]
    for label, pattern in rules:
        if re.search(pattern, text):
            return label
    if len(normalize_body(row.get("评论正文"))) < 12:
        return "信息不足"
    if rating and rating <= 3:
        return "其他任务未满足"
    positive_rules = [
        ("压接/保持正向", r"crimp(?:s|ed|ing)? (?:well|easily|great)|hold(?:s|ing)? (?:well|tight|secure)|secure connection|solid connection"),
        ("规格组合/备货价值", r"assortment|variety|selection|sizes|stocked|on hand|plenty|quantity"),
        ("做工/耐用正向", r"well made|good quality|high quality|durable|sturdy|solid|quality is good"),
        ("收纳/识别正向", r"organized|storage case|case keeps|compartment|color.?coded|keeps.*separated"),
        ("插拔/维护正向", r"quick disconnect|connect and disconnect|removable|pull apart nicely|mate well|fit together well"),
        ("价格/价值正向", r"good value|great value|price|inexpensive|cheap price|preis|value for the money"),
    ]
    for label, pattern in positive_rules:
        if re.search(pattern, text):
            return label
    return "一般正向/符合预期" if rating >= 4 else "信息不足"


def positive_drivers(row: dict[str, Any]) -> str:
    text = f"{clean(row.get('评论标题'))} {clean(row.get('评论正文'))}".lower()
    labels = []
    patterns = [
        ("易压接", r"crimp(?:s|ed|ing)? (?:well|easily|great)|easy to crimp"),
        ("保持牢固", r"hold(?:s|ing)? (?:well|tight|secure)|secure connection|solid connection"),
        ("规格/数量", r"assortment|variety|selection|sizes|quantity|plenty"),
        ("收纳", r"organized|storage case|compartment|keeps.*separated"),
        ("可拆维护", r"quick disconnect|connect and disconnect|removable|pull apart nicely"),
        ("做工/耐用", r"well made|good quality|high quality|durable|sturdy"),
        ("价格价值", r"good value|great value|value for the money|price|preis"),
    ]
    for label, pattern in patterns:
        if re.search(pattern, text):
            labels.append(label)
    return "；".join(labels)


def normalized_scene(row: dict[str, Any]) -> str:
    source = " ".join(
        [
            clean(row.get("行为证据_scene_name")),
            clean(row.get("场景_使用场景")),
            clean(row.get("评论正文")),
        ]
    ).lower()
    rules = [
        ("端子台/控制面板", r"terminal block|control panel|customer panel|din rail|控制|端子台|panel installation"),
        ("汽车/音响/车辆附件", r"automotive|car |vehicle|truck|trailer|speaker|audio|stereo|relay|fuel pump|汽车|音响"),
        ("低压照明/DC项目", r"12v|low voltage|led strip|battery|closet light|低压|灯带|电池"),
        ("电子原型/小型设备", r"electronics|prototype|3d.?print|control board|switch|motor|hobby|电子|原型"),
        ("维修/工作台备货", r"repair|workshop|work bench|toolbox|on hand|stock|维修|工作台|备货"),
        ("船舶/户外", r"marine|boat|ship|outdoor|船|户外"),
        ("一般电气布线", r"wiring|electrical|wire connection|接线|布线"),
    ]
    for label, pattern in rules:
        if re.search(pattern, source):
            return label
    return "场景信息不足"


def pick_behavior(row: dict[str, Any], field: str, default: str = "信息不足") -> str:
    candidates = [
        clean(row.get(f"行为证据_{field}")),
        clean(row.get("任务_核心任务")) if field == "task" else "",
        clean(row.get("任务_任务完成度")) if field == "result" else "",
    ]
    for value in candidates:
        if value and value.lower() not in {"none", "nan", "待验证"}:
            return value
    return default


def build_records(raw_rows: list[dict[str, str]], tag_map: dict[tuple[str, str], dict[str, Any]]) -> list[dict[str, Any]]:
    all_records: list[dict[str, Any]] = []
    for parent, config in PARENTS.items():
        selected = [row for row in raw_rows if config["raw_filter"](row)]
        grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
        for row in selected:
            grouped[key_from_row(row)].append(row)
        for key, group in grouped.items():
            base = dict(group[0])
            tagged = tag_map.get(key, {})
            merged = dict(base)
            merged.update({k: v for k, v in tagged.items() if clean(v)})
            mapped_asins = {clean(item.get("ASIN")) for item in group if clean(item.get("ASIN"))}
            role = source_role(parent, merged, mapped_asins)
            issue = primary_issue(merged)
            task = pick_behavior(merged, "task", config["default_task"])
            result = pick_behavior(merged, "result")
            root = pick_behavior(merged, "why_chain")
            confidence = clean(merged.get("行为证据_confidence")) or "none"
            all_records.append(
                {
                    "父ASIN": parent,
                    "品类": config["name"],
                    "证据角色": role,
                    "ASIN": clean(merged.get("ASIN")),
                    "共享映射ASIN": ",".join(sorted(mapped_asins)),
                    "review_id": key[0],
                    "星级": star_value(merged),
                    "评论标题": clean(merged.get("评论标题")),
                    "评论正文": normalize_body(merged.get("评论正文")),
                    "主场景": normalized_scene(merged),
                    "核心任务": task,
                    "行为/动作": pick_behavior(merged, "action"),
                    "结果": result,
                    "主问题": issue,
                    "根因链": root,
                    "正向价值": positive_drivers(merged),
                    "行为证据置信度": confidence,
                    "原始行数": len(group),
                    "Helpful数": max(helpful_value(item) for item in group),
                    "Vine评论": clean(merged.get("Vine评论")),
                    "标签状态": (
                        "AI语义标签+行为链"
                        if tagged and behavior_score(merged)
                        else "AI语义标签，无完整行为链"
                        if tagged
                        else "信息不足/未结构化"
                    ),
                    "证据边界": evidence_boundary(parent, role, issue),
                }
            )
    return all_records


def evidence_boundary(parent: str, role: str, issue: str) -> str:
    if role == "竞品核心":
        return "仅用于类目顾虑、失败机制和买家语言；不能证明本品具备相反优势"
    if role.startswith("相邻形态排除"):
        return "连接器形态不同，不进入本父体卖点或主问题频次"
    if role == "本品父体共享映射":
        return "只用于父体任务与边界；不能归因到具体颜色、线规、数量或性别子体"
    if issue == "信息不足":
        return "保留在样本分母，不用于卖点或失败机制推断"
    if role == "同款/同任务补充":
        return "可迁移任务、工具和操作边界；材料、数量与表面处理仍需产品事实"
    return "可用于本品父体VOC；硬参数仍需飞书/规格书/实物验证"


def scope_stats(parent: str, records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> dict[str, Any]:
    config = PARENTS[parent]
    raw_selected = [row for row in raw_rows if config["raw_filter"](row)]
    parent_records = [record for record in records if record["父ASIN"] == parent]
    ai_tagged = [record for record in parent_records if record["标签状态"] != "信息不足/未结构化"]
    behavior_tagged = [record for record in parent_records if record["标签状态"] == "AI语义标签+行为链"]
    direct = [record for record in parent_records if record["证据角色"] in {"本品直接", "本品父体共享映射"}]
    competitor = [record for record in parent_records if record["证据角色"] == "竞品核心"]
    excluded = [record for record in parent_records if record["证据角色"].startswith("相邻形态排除")]
    behavior_fields = ["主场景", "核心任务", "结果", "根因链"]
    coverage = {}
    for field in behavior_fields:
        coverage[field] = sum(record[field] != "信息不足" and record[field] != "场景信息不足" for record in parent_records)
    return {
        "raw_rows": len(raw_selected),
        "unique_reviews": len(parent_records),
        "ai_tagged": len(ai_tagged),
        "behavior_tagged": len(behavior_tagged),
        "information_insufficient": len(parent_records) - len(ai_tagged),
        "direct_unique": len(direct),
        "competitor_core": len(competitor),
        "excluded_adjacent": len(excluded),
        "coverage": coverage,
    }


CLAIM_LEDGER = {
    "B0GYDQFTFD": [
        ("双压接翼分别作用于导体与绝缘层", "可用", "本品直接+同款VOC", "R1DBO7LBQ40YZ9；R2HHYA6QUHPVCK", "需正确open-barrel压线钳，不承诺任何工具均可"),
        ("三种插片宽度和公母组合", "可用", "产品事实+VOC", "R1GINXDAXAIQLM；R3N7IACIJM1ZHO", "线规与插片宽度是两个选择维度，需分别确认"),
        ("易于拆装", "条件使用", "结果分歧", "R1DBO7LBQ40YZ9；R1GCCTA8L1HRVE；ROZWQ6CXG9LW5", "不同尺寸松紧差异明显；写试配和握端子本体拆卸，不写easy disconnect"),
        ("尼龙耐高温护套", "禁用", "本品直接反证", "R152FDWYKLDIXV", "护套材质被评论质疑为PVC；未验证前只写insulating sleeves"),
        ("防水/船用/耐振", "禁用", "无规格证明", "R2JVBTD8FSAPM；竞品类目风险", "普通护套不是密封热缩结构；不得反向宣称耐振"),
        ("Brass/Tinned Brass/Gold-Plated", "待确认", "表格与飞书冲突", "产品事实冲突", "按子体确认材料和表面处理，B0GYDM155L同时存在数量冲突"),
    ],
    "B0BB1K6MR6": [
        ("多规格大数量适合工作台/面板备货", "可用", "本品直接VOC", "R1L8LFR4KBTT6N；R1YR3GCYU3N1WL；R3TMEPGK622KNN", "不把价格短评解释为真实市场价格优势"),
        ("需使用ferrule crimper", "可用", "本品直接+竞品", "R11TIPLVP0827C；RSYU505J013HC", "推荐具体压型前仍需实物测试"),
        ("适用于端子台/控制面板", "可用", "直接任务证据", "R2WYSEMELUDBGG；R3TMEPGK622KNN", "只写compatible terminal blocks，不承诺所有端子台通用"),
        ("小规格牢固耐用", "条件使用", "本品负向边界", "R2WYSEMELUDBGG", "小规格连接端子台时有破裂反馈；应强调选型和避免强插"),
        ("99.99% Tinned Copper/强导电", "禁用或待规格书", "旧Listing声明", "无评论可验证纯度", "材料纯度、镀层和电气性能需规格书或测试"),
        ("complete seal/waterproof", "禁用", "结构不支持", "竞品/品类边界", "Ferrule是线端处理件，不是密封连接器"),
    ],
    "B0G34TDVKF": [
        ("单规格/单性别补货", "可用", "表格+飞书事实", "9个子体变量", "具体数量、公母配比和单性别数量需逐子体确认"),
        ("正确压接后形成可维护快断连接", "可用", "父体共享VOC", "R3SSRG0VTUE7TA；R1M5ZT5NSNZ1CQ", "父体任务可迁移；不承诺每种尺寸相同插拔力"),
        ("护套定位台阶/内部限位", "条件使用", "父体共享映射", "R1WX7SMHKKL0B6", "只确认评论映射父体，不足以证明全部公/母单性别子体均具备相同结构"),
        ("轻载/低压使用感知", "边界信息", "父体共享VOC", "R207RY8C91C9BE；R39J1YF0VU7WUD", "可提醒核对电路要求，不能把评论者10A/12V写成官方额定"),
        ("非热缩防水", "可用边界", "父体共享+竞品", "R1M5ZT5NSNZ1CQ；RA35RWELMDQF1", "明确普通尼龙绝缘不等于heat-shrink waterproof sealing"),
        ("Tinned copper/zero voltage drop/heavy vibration", "禁用或待验证", "单条评论者推断", "R1BWHE7ITBXRRN", "需规格书和测试；不能从父体共享评论下放到具体子体"),
    ],
    "B0G34M5H1S": [
        ("颜色识别和三线规公母组合", "可用", "专项VOC+variant matrix", "既有父体24个去重review_id", "颜色只代表所列线规，不证明插片宽厚兼容"),
        ("正确压线钳和拉力检查", "可用", "专项VOC", "R3BF53Z293I0ZY；R2GCJVIZ7C0I0W", "不承诺所有压线钳兼容"),
        ("快断维护", "可用", "专项VOC", "R3GCAQJZXPUBXI", "不承诺无限插拔寿命"),
        ("waterproof/heat resistant/universal secure crimp", "禁用", "专项报告边界", "R2PNNGGVVEKT8W", "普通尼龙绝缘不是密封热缩结构"),
    ],
}


def counter_rows(records: list[dict[str, Any]]) -> list[list[Any]]:
    output = []
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[(record["父ASIN"], record["证据角色"])].append(record)
    for (parent, role), group in sorted(groups.items()):
        counts = Counter(record["主问题"] for record in group)
        for issue, count in counts.most_common():
            output.append(
                [
                    parent,
                    PARENTS[parent]["name"],
                    role,
                    issue,
                    count,
                    len(group),
                    round(count / len(group), 4),
                    "评论库样本内结构；不解释为真实发生率",
                ]
            )
    return output


def scene_rows(records: list[dict[str, Any]]) -> list[list[Any]]:
    output = []
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        if record["证据角色"].startswith("相邻形态排除"):
            continue
        groups[(record["父ASIN"], record["证据角色"], record["主场景"])].append(record)
    for (parent, role, scene), group in sorted(groups.items()):
        tasks = Counter(record["核心任务"] for record in group if record["核心任务"] != "信息不足")
        issues = Counter(record["主问题"] for record in group)
        anchors = [record["review_id"] for record in sorted(group, key=lambda x: (-x["Helpful数"], x["review_id"]))[:5]]
        output.append(
            [
                parent,
                PARENTS[parent]["name"],
                role,
                scene,
                len(group),
                "；".join(item for item, _ in tasks.most_common(3)) or "信息不足",
                "；".join(f"{item}={count}" for item, count in issues.most_common(3)),
                "；".join(anchors),
            ]
        )
    return output


def coverage_rows(records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> list[list[Any]]:
    output = []
    report_paths = {
        "B0GYDQFTFD": OUTPUT_DIR / "盒装插簧" / "父体VOC深挖报告_盒装插簧.html",
        "B0BB1K6MR6": OUTPUT_DIR / "管型绝缘" / "父体VOC深挖报告_管型绝缘.html",
        "B0G34TDVKF": OUTPUT_DIR / "瓶装尼龙铲型" / "父体VOC深挖报告_瓶装尼龙铲型.html",
    }
    for parent in PARENTS:
        stats = scope_stats(parent, records, raw_rows)
        output.append(
            [
                parent,
                PARENTS[parent]["name"],
                stats["raw_rows"],
                stats["unique_reviews"],
                stats["ai_tagged"],
                stats["behavior_tagged"],
                stats["information_insufficient"],
                stats["direct_unique"],
                stats["competitor_core"],
                stats["excluded_adjacent"],
                stats["coverage"]["主场景"],
                stats["coverage"]["核心任务"],
                stats["coverage"]["结果"],
                stats["coverage"]["根因链"],
                PARENTS[parent]["role_note"],
                str(report_paths[parent]),
                "完成：逐评论账本+AI语义标签+行为链覆盖+主问题唯一归类+声明边界",
            ]
        )
    output.append(
        [
            "B0G34M5H1S",
            "盒装尼龙铲型",
            38,
            24,
            24,
            24,
            0,
            24,
            "见既有专项报告",
            0,
            "见既有专项报告",
            "见既有专项报告",
            "见既有专项报告",
            "见既有专项报告",
            "父体review_id+正文去重24条；已有variant matrix和声明边界",
            str(BOXED_PARENT_REPORT),
            "完成：复用2026-07-22校正版专项报告",
        ]
    )
    return output


def claim_rows() -> list[list[Any]]:
    output = []
    for parent, claims in CLAIM_LEDGER.items():
        name = "盒装尼龙铲型" if parent == "B0G34M5H1S" else PARENTS[parent]["name"]
        for claim, status, evidence, refs, boundary in claims:
            output.append([parent, name, claim, status, evidence, refs, boundary])
    return output


def representative(records: list[dict[str, Any]], role: str, negative: bool, limit: int = 8) -> list[dict[str, Any]]:
    positive_labels = {
        "压接/保持正向",
        "规格组合/备货价值",
        "做工/耐用正向",
        "收纳/识别正向",
        "插拔/维护正向",
        "价格/价值正向",
        "一般正向/符合预期",
    }
    selected = [
        record
        for record in records
        if record["证据角色"] == role
        and ((record["主问题"] not in positive_labels) if negative else (record["主问题"] in positive_labels))
        and record["主问题"] != "信息不足"
    ]
    selected.sort(key=lambda item: (item["星级"] if negative else -item["星级"], -item["Helpful数"], item["review_id"]))
    return selected[:limit]


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        values = [clean(value).replace("|", "\\|").replace("\n", " ") for value in row]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def report_markdown(parent: str, records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> str:
    config = PARENTS[parent]
    parent_records = [record for record in records if record["父ASIN"] == parent]
    core = [record for record in parent_records if not record["证据角色"].startswith("相邻形态排除")]
    stats = scope_stats(parent, records, raw_rows)
    issue_by_role: dict[str, Counter] = defaultdict(Counter)
    scene_by_role: dict[str, Counter] = defaultdict(Counter)
    for record in core:
        issue_by_role[record["证据角色"]][record["主问题"]] += 1
        scene_by_role[record["证据角色"]][record["主场景"]] += 1

    roles = sorted(issue_by_role)
    issue_rows = []
    for role in roles:
        denominator = sum(issue_by_role[role].values())
        for issue, count in issue_by_role[role].most_common(10):
            issue_rows.append([role, issue, count, denominator, f"{count / denominator:.1%}"])
    scene_table = []
    for role in roles:
        denominator = sum(scene_by_role[role].values())
        for scene, count in scene_by_role[role].most_common(8):
            scene_table.append([role, scene, count, denominator, f"{count / denominator:.1%}"])

    negative_rows = []
    positive_rows = []
    for role in roles:
        for record in representative(core, role, True, 5):
            negative_rows.append([role, record["ASIN"], record["星级"], record["review_id"], record["主问题"], record["评论正文"][:260]])
        for record in representative(core, role, False, 4):
            positive_rows.append([role, record["ASIN"], record["星级"], record["review_id"], record["主问题"], record["评论正文"][:240]])

    claim_table = [[claim, status, evidence, refs, boundary] for claim, status, evidence, refs, boundary in CLAIM_LEDGER[parent]]
    task_chain = {
        "B0GYDQFTFD": "确认导线与插片宽度 → 选择公/母端 → 先穿护套 → 用open-barrel die分别压导体和绝缘层 → 拉力检查 → 试插拔 → 安装",
        "B0BB1K6MR6": "确认导体截面积 → 选择ferrule规格 → 剥线并完整插入绞线 → 用ferrule crimper压接金属套 → 拉力检查 → 插入兼容端子台",
        "B0G34TDVKF": "确认线规/颜色/性别与插片尺寸 → 选择单规格补货 → 用绝缘端子压线钳压接 → 拉力检查 → 对插 → 握端子本体拆卸",
    }[parent]
    return f"""# {config['name']}父体 VOC 深挖报告

> 这份报告不是把评论词频换个图表，而是回答：买家在什么任务中使用、哪里会失败、为什么失败，以及哪些结论可以进入当前Listing。

## 〇、第一屏判断

**核心判断：** {config['thesis']}

**用户任务链：** {task_chain}

**最重要的表达原则：** 先解决选择和操作失败，再谈泛化质量；竞品问题只用于识别顾虑，不能反写成本品优势。

## 一、覆盖率账本

{md_table(['原始行', '父体去重评论', 'AI语义标签', '行为链覆盖', '信息不足', '本品/共享', '核心竞品', '排除相邻形态'], [[stats['raw_rows'], stats['unique_reviews'], stats['ai_tagged'], stats['behavior_tagged'], stats['information_insufficient'], stats['direct_unique'], stats['competitor_core'], stats['excluded_adjacent']]])}

- 场景字段覆盖：{stats['coverage']['主场景']}/{stats['unique_reviews']}
- 任务字段覆盖：{stats['coverage']['核心任务']}/{stats['unique_reviews']}
- 结果字段覆盖：{stats['coverage']['结果']}/{stats['unique_reviews']}
- 根因链覆盖：{stats['coverage']['根因链']}/{stats['unique_reviews']}
- 抽样边界：评论库样本不是产品评论全集，星级构成、主问题占比和ASIN差异仅用于样本内结构与失败机制，不解释为真实故障率或市场发生率

## 二、用户任务与场景

{md_table(['证据角色', '主场景', '评论数', '角色分母', '样本内占比'], scene_table)}

## 三、正向价值驱动

{md_table(['证据角色', 'ASIN', '星级', 'review_id', '主价值', '原话'], positive_rows)}

## 四、低中星与失败模式

{md_table(['证据角色', '主问题', '评论数', '角色分母', '样本内占比'], issue_rows)}

## 五、失败根因链

1. **选择链**：线规、导体截面积、插片宽度、性别或端子台规格没有被同时确认，导致装不进、配合错误或压接不完整
2. **工具链**：压线钳类型或压型不匹配，导体和绝缘层未在正确位置成形，导致拉脱、松动或只能靠焊接补救
3. **结构链**：金属壁厚、弹性、护套尺寸或小规格强度不足，导致过松、过紧、变形、破裂或护套滑移
4. **表达链**：页面把普通绝缘误写成热缩、防水、高温、通用或强电气性能，买家在使用后才发现边界

## 六、典型负向原话锚点

{md_table(['证据角色', 'ASIN', '星级', 'review_id', '主问题', '原话'], negative_rows)}

## 七、竞品交叉判断

- 竞品评论用于确认类目共同顾虑：尺寸透明、正确工具、压接保持、插拔配合、材料真实性和包装完整性
- 本品评论中出现同一问题时，才能称为本品待修；只在竞品出现的问题只能转化为页面预防性回答或实物验证项
- 竞品ASIN样本量不同，不能用样本内评论数证明市场份额或某品牌真实差评率

## 八、声明边界账本

{md_table(['候选声明', '状态', '证据层', 'review_id/来源', '边界'], claim_table)}

## 九、Listing信息分配

- **Title**：只放品牌、数量、品类和购买前必须知道的规格变量
- **Item Highlights**：只放Title之外、父体可共享且证据充分的结构或购买便利，不承接未证实材料和电气性能
- **Bullet 1**：包内物和子体变量
- **Bullet 2**：如何选择规格/性别/插片或端子台
- **Bullet 3**：正确工具、压接动作和拉力检查
- **Bullet 4**：评论直接出现的任务场景和维护价值
- **Bullet 5**：防水、热缩、高温、通用性、电气额定和拆卸边界

## 十、父子体证据边界

- 父体共享评论可以支持共同任务、选择流程和操作边界
- 正文未确认具体变体时，禁止把评论归因到某个颜色、线规、数量、材料或性别子体
- 子体硬事实来自产品表格、飞书和规格书；评论只能验证使用感知，不能替代规格证明

## 十一、逐评论证据账本

完整账本已输出到同目录CSV，并写入Listing重审工作簿的“逐评论VOC账本”Sheet。每条评论只分配一个主问题；信息不足评论保留在分母。
"""


def html_table(headers: list[str], rows: list[list[Any]]) -> str:
    head = "".join(f"<th>{html.escape(clean(item))}</th>" for item in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(clean(item))}</td>" for item in row) + "</tr>"
        for row in rows
    )
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def report_html(parent: str, records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> str:
    config = PARENTS[parent]
    parent_records = [record for record in records if record["父ASIN"] == parent]
    core = [record for record in parent_records if not record["证据角色"].startswith("相邻形态排除")]
    stats = scope_stats(parent, records, raw_rows)
    issues = Counter(record["主问题"] for record in core)
    scenes = Counter(record["主场景"] for record in core)
    issue_rows = [[issue, count, len(core), f"{count/len(core):.1%}"] for issue, count in issues.most_common()]
    scene_table = [[scene, count, len(core), f"{count/len(core):.1%}"] for scene, count in scenes.most_common()]
    claim_table = [[claim, status, evidence, refs, boundary] for claim, status, evidence, refs, boundary in CLAIM_LEDGER[parent]]
    anchors = representative(core, "本品直接", True, 5) + representative(core, "本品父体共享映射", True, 5) + representative(core, "同款/同任务补充", True, 5) + representative(core, "竞品核心", True, 8)
    anchor_rows = [[item["证据角色"], item["ASIN"], item["星级"], item["review_id"], item["主问题"], item["评论正文"][:320]] for item in anchors]
    return f"""<!doctype html>
<html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{html.escape(config['name'])}父体VOC深挖</title>
<style>
body{{font-family:Segoe UI,Microsoft YaHei,sans-serif;margin:0;background:#f5f7fa;color:#17212b;line-height:1.55}}
main{{max-width:1240px;margin:auto;padding:28px}} h1{{font-size:30px;margin:0 0 8px}} h2{{margin-top:32px;border-bottom:2px solid #1f4e78;padding-bottom:8px}}
.thesis{{background:#fff7dd;border-left:5px solid #d6a200;padding:16px;margin:18px 0}} .metrics{{display:grid;grid-template-columns:repeat(6,minmax(110px,1fr));gap:10px}}
.metric{{background:white;border:1px solid #dce3ea;padding:14px;border-radius:6px}} .metric b{{display:block;font-size:23px;color:#1f4e78}}
.table-wrap{{overflow:auto;background:white;border:1px solid #dce3ea}} table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{border:1px solid #dce3ea;padding:8px;vertical-align:top;text-align:left}} th{{background:#1f4e78;color:white;position:sticky;top:0}}
.note{{background:#eaf3f8;padding:13px;border-left:4px solid #4b86a8}} details{{background:white;border:1px solid #dce3ea;padding:12px;margin:10px 0}}
@media(max-width:800px){{main{{padding:14px}}.metrics{{grid-template-columns:repeat(2,1fr)}}}}
</style></head><body><main>
<h1>{html.escape(config['name'])}父体 VOC 深挖报告</h1>
<p>父ASIN：{parent}｜用途：Amazon US Listing optimization｜证据时间：2026-07-22</p>
<div class='thesis'><b>核心判断</b><br>{html.escape(config['thesis'])}</div>
<div class='metrics'>
<div class='metric'><b>{stats['raw_rows']}</b>原始行</div><div class='metric'><b>{stats['unique_reviews']}</b>去重评论</div><div class='metric'><b>{stats['ai_tagged']}</b>AI语义标签</div><div class='metric'><b>{stats['behavior_tagged']}</b>行为链覆盖</div><div class='metric'><b>{stats['direct_unique']}</b>本品/共享</div><div class='metric'><b>{stats['competitor_core']}</b>核心竞品</div>
</div>
<h2>样本边界</h2><div class='note'>评论库不是产品评论全集，样本占比仅用于发现行为机制与表达缺口，不解释为真实差评率、故障率或市场发生率。信息不足评论仍保留在分母。</div>
<h2>主问题结构</h2>{html_table(['主问题','评论数','核心样本分母','样本内占比'], issue_rows)}
<h2>场景结构</h2>{html_table(['主场景','评论数','核心样本分母','样本内占比'], scene_table)}
<h2>声明边界</h2>{html_table(['候选声明','状态','证据层','来源','边界'], claim_table)}
<h2>原话锚点</h2>{html_table(['证据角色','ASIN','星级','review_id','主问题','原话'], anchor_rows)}
<h2>Listing决策</h2><ul><li>Title只放硬事实和购买前必要变量</li><li>Highlights只放Title之外、父体共享且证据充分的短语</li><li>Bullets按包内物、选择、压接、场景、边界排序</li><li>竞品VOC不能转化为“本品更好”的比较声明</li></ul>
<details><summary>逐评论账本说明</summary><p>完整CSV与重审工作簿包含每条评论的ASIN、review_id、原文、主场景、任务、结果、主问题、根因链、证据角色和使用边界。</p></details>
</main></body></html>"""


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    headers = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
WARNING_FILL = PatternFill("solid", fgColor="FFF2CC")
OK_FILL = PatternFill("solid", fgColor="E2F0D9")
THIN = Side(style="thin", color="D9E2F3")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def write_sheet(ws, headers: list[str], rows: list[list[Any]], widths: dict[int, int]) -> None:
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
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
    for column, width in widths.items():
        ws.column_dimensions[get_column_letter(column)].width = width


def update_listing_workbook(records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> None:
    wb = load_workbook(SOURCE_BOOK)
    for title in ["父体深挖覆盖", "逐评论VOC账本", "父体主问题结构", "场景任务矩阵", "声明边界账本"]:
        if title in wb.sheetnames:
            del wb[title]

    ws = wb.create_sheet("父体深挖覆盖", 0)
    write_sheet(
        ws,
        ["父ASIN", "品类", "原始行数", "去重评论", "AI语义标签", "行为链覆盖", "信息不足", "本品/共享VOC", "核心竞品VOC", "排除相邻形态", "场景覆盖", "任务覆盖", "结果覆盖", "根因覆盖", "证据边界摘要", "报告路径", "完成状态"],
        coverage_rows(records, raw_rows),
        {1: 15, 2: 20, 3: 11, 4: 11, 5: 12, 6: 12, 7: 11, 8: 14, 9: 14, 10: 14, 11: 12, 12: 12, 13: 12, 14: 12, 15: 65, 16: 90, 17: 45},
    )
    for row in range(2, ws.max_row + 1):
        ws.cell(row, 17).fill = OK_FILL

    ws = wb.create_sheet("逐评论VOC账本", 1)
    ledger_headers = list(records[0].keys())
    ledger_rows = [[record.get(header, "") for header in ledger_headers] for record in records]
    write_sheet(
        ws,
        ledger_headers,
        ledger_rows,
        {1: 15, 2: 20, 3: 22, 4: 15, 5: 28, 6: 18, 7: 8, 8: 32, 9: 80, 10: 24, 11: 55, 12: 55, 13: 55, 14: 25, 15: 60, 16: 30, 17: 12, 18: 12, 19: 12, 20: 22, 21: 65},
    )
    for row in range(2, ws.max_row + 1):
        if str(ws.cell(row, 3).value).startswith("相邻形态排除"):
            ws.cell(row, 3).fill = WARNING_FILL
        if ws.cell(row, 20).value in {"信息不足/未结构化", "AI语义标签，无完整行为链"}:
            ws.cell(row, 20).fill = WARNING_FILL

    ws = wb.create_sheet("父体主问题结构", 2)
    write_sheet(
        ws,
        ["父ASIN", "品类", "证据角色", "主问题", "评论数", "角色分母", "样本内占比", "统计边界"],
        counter_rows(records),
        {1: 15, 2: 20, 3: 24, 4: 28, 5: 11, 6: 11, 7: 14, 8: 50},
    )

    ws = wb.create_sheet("场景任务矩阵", 3)
    write_sheet(
        ws,
        ["父ASIN", "品类", "证据角色", "主场景", "评论数", "主要任务", "主要问题", "review_id锚点"],
        scene_rows(records),
        {1: 15, 2: 20, 3: 24, 4: 26, 5: 11, 6: 70, 7: 55, 8: 55},
    )

    ws = wb.create_sheet("声明边界账本", 4)
    write_sheet(
        ws,
        ["父ASIN", "品类", "候选声明", "状态", "证据层", "review_id/来源", "使用边界/待验证项"],
        claim_rows(),
        {1: 15, 2: 20, 3: 55, 4: 16, 5: 28, 6: 48, 7: 70},
    )
    for row in range(2, ws.max_row + 1):
        status = clean(ws.cell(row, 4).value)
        ws.cell(row, 4).fill = OK_FILL if status == "可用" else WARNING_FILL

    child_ws = wb["子ASIN最终文案"]
    deep_status_col = child_ws.max_column + 1
    report_col = deep_status_col + 1
    child_ws.cell(1, deep_status_col, "父体深挖状态")
    child_ws.cell(1, report_col, "父体深挖报告")
    report_paths = {
        "B0GYDQFTFD": OUTPUT_DIR / "盒装插簧" / "父体VOC深挖报告_盒装插簧.html",
        "B0BB1K6MR6": OUTPUT_DIR / "管型绝缘" / "父体VOC深挖报告_管型绝缘.html",
        "B0G34TDVKF": OUTPUT_DIR / "瓶装尼龙铲型" / "父体VOC深挖报告_瓶装尼龙铲型.html",
        "B0G34M5H1S": BOXED_PARENT_REPORT,
    }
    status_text = {
        "B0GYDQFTFD": "完成：888条父体去重评论全量入账；882条AI语义标签，661条含行为链，6条信息不足",
        "B0BB1K6MR6": "完成：86条父体去重评论全量入账；84条AI语义标签，55条含行为链，2条信息不足",
        "B0G34TDVKF": "完成：183条父体去重评论全量入账；181条AI语义标签，133条含行为链；T-Tap 48条单列排除",
        "B0G34M5H1S": "完成：复用24个去重review_id的盒装尼龙铲型专项报告",
    }
    for row in range(2, child_ws.max_row + 1):
        parent = clean(child_ws.cell(row, 1).value)
        child_ws.cell(row, deep_status_col, status_text[parent])
        child_ws.cell(row, report_col, str(report_paths[parent]))
        child_ws.cell(row, deep_status_col).fill = OK_FILL
        child_ws.cell(row, deep_status_col).alignment = Alignment(vertical="top", wrap_text=True)
        child_ws.cell(row, report_col).alignment = Alignment(vertical="top", wrap_text=True)
        child_ws.cell(row, deep_status_col).border = BORDER
        child_ws.cell(row, report_col).border = BORDER
    for cell in child_ws[1]:
        cell.fill = HEADER_FILL
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    child_ws.column_dimensions[get_column_letter(deep_status_col)].width = 48
    child_ws.column_dimensions[get_column_letter(report_col)].width = 90

    logic_ws = wb["产品线大逻辑"]
    logic_ws.cell(2, 12, "插簧888条父体去重评论全量入账；管型86条全量入账；盒装尼龙铲型既有24个去重review_id专项报告；瓶装183条父体去重评论入账，其中48条T-Tap错形态单列排除。所有比例仅为评论库样本内结构")

    parent_ws = wb["父ASIN文案模板"]
    parent_headers = [cell.value for cell in parent_ws[1]]
    status_index = parent_headers.index("证据状态") + 1
    evidence_index = parent_headers.index("父体共享VOC证据") + 1
    deep_text = {
        "B0GYDQFTFD": "父体深挖完成：888条去重评论；本品/同款25条，竞品863条；882条AI语义标签，661条含行为链，6条信息不足",
        "B0BB1K6MR6": "父体深挖完成：86条去重评论；本品29条，竞品57条；84条AI语义标签，55条含行为链，2条信息不足",
        "B0G34TDVKF": "父体深挖完成：183条去重评论；181条AI语义标签，133条含行为链；本品父体共享9条，竞品174条；48条T-Tap排除，核心同形态竞品126条",
        "B0G34M5H1S": "父体深挖完成：复用父体24个去重review_id专项报告和variant matrix",
    }
    for row in range(2, parent_ws.max_row + 1):
        parent = clean(parent_ws.cell(row, 1).value)
        parent_ws.cell(row, status_index, deep_text[parent])
        current = clean(parent_ws.cell(row, evidence_index).value)
        parent_ws.cell(row, evidence_index, f"{deep_text[parent]}；{current}")

    wb.save(OUTPUT_BOOK)


def build_summary(records: list[dict[str, Any]], raw_rows: list[dict[str, str]]) -> str:
    lines = ["# 绝缘接线端子四父体 VOC 深挖汇总", ""]
    for parent in PARENTS:
        stats = scope_stats(parent, records, raw_rows)
        lines.extend(
            [
                f"## {parent}｜{PARENTS[parent]['name']}",
                "",
                f"- 原始行：{stats['raw_rows']}；父体去重评论：{stats['unique_reviews']}",
                f"- AI语义标签：{stats['ai_tagged']}；行为链覆盖：{stats['behavior_tagged']}；信息不足：{stats['information_insufficient']}",
                f"- 本品/共享VOC：{stats['direct_unique']}；核心竞品：{stats['competitor_core']}；排除相邻形态：{stats['excluded_adjacent']}",
                f"- 核心判断：{PARENTS[parent]['thesis']}",
                "",
            ]
        )
    lines.extend(
        [
            "## B0G34M5H1S｜盒装尼龙铲型",
            "",
            "- 复用既有校正版专项报告：父体24个去重review_id，已包含变体矩阵、场景任务、失败链和声明边界",
            "",
            "## Listing重审结论",
            "",
            "- 当前18个子ASIN的保守文案结构基本符合深挖结论，未重新加入材料纯度、防水、高温、耐腐蚀或电气额定等强声明",
            "- 插簧保留正确open-barrel工具、双压接翼、试配和非热缩边界；不承诺easy disconnect",
            "- 管型保留精确规格选择、ferrule crimper、端子台任务和非防水边界",
            "- 瓶装保留单规格补货、正确压接、快断维护和非热缩边界；父体共享评论不下放为颜色/线规/额定值证据",
            "- B0GYDM155L仍因960/360PCS及Tinned Brass/Gold-Plated Brass冲突暂停发布",
            "",
            f"重审工作簿：`{OUTPUT_BOOK.name}`",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_rows = read_csv(RAW_CSV)
    tag_map = build_tag_map()
    records = build_records(raw_rows, tag_map)

    for parent, config in PARENTS.items():
        parent_records = [record for record in records if record["父ASIN"] == parent]
        folder = OUTPUT_DIR / config["name"]
        folder.mkdir(parents=True, exist_ok=True)
        write_csv(folder / f"逐评论VOC证据账本_{config['name']}.csv", parent_records)
        md = report_markdown(parent, records, raw_rows)
        (folder / f"父体VOC深挖报告_{config['name']}.md").write_text(md, encoding="utf-8")
        (folder / f"父体VOC深挖报告_{config['name']}.html").write_text(report_html(parent, records, raw_rows), encoding="utf-8")
        summary = {
            "parent_asin": parent,
            "category": config["name"],
            "scope": scope_stats(parent, records, raw_rows),
            "primary_issue_structure": {
                role: dict(Counter(item["主问题"] for item in parent_records if item["证据角色"] == role))
                for role in sorted({item["证据角色"] for item in parent_records})
            },
            "claim_ledger": [
                {"claim": claim, "status": status, "evidence": evidence, "refs": refs, "boundary": boundary}
                for claim, status, evidence, refs, boundary in CLAIM_LEDGER[parent]
            ],
        }
        (folder / f"父体VOC深挖摘要_{config['name']}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    update_listing_workbook(records, raw_rows)
    OUTPUT_SUMMARY.write_text(build_summary(records, raw_rows), encoding="utf-8")
    print(OUTPUT_BOOK)
    print(OUTPUT_SUMMARY)
    print(f"ledger_records={len(records)}")


if __name__ == "__main__":
    main()

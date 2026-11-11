"""Build a per-review competitor VOC evidence ledger with a dedicated semantic pass."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from src.review_analyzer import _call_claude_cli


OUR_ASINS = {"B0G34NN9JY", "B0G34JWG2W", "B0G34K91Y3"}

ENUMS = {
    "evidence_status": {"direct", "partial", "insufficient"},
    "information_type": {
        "behavior_result", "decision_constraint", "value_validation",
        "opinion_only", "minimal",
    },
    "main_scene": {
        "automotive_wiring", "trailer_rv", "marine_outdoor", "appliance_hvac",
        "audio_electronics", "workshop_general", "industrial_equipment",
        "battery_power", "inventory_stock", "product_evaluation",
        "other_specific", "unstated",
    },
    "main_task": {
        "select_terminal", "crimp_wire", "mate_connection", "disconnect_service",
        "fit_wire_gauge", "create_reliable_connection", "protect_insulate",
        "organize_inventory", "replenish_spec", "verify_count",
        "withstand_environment", "evaluate_product", "other", "unstated",
    },
    "task_outcome": {"complete", "partial", "failed", "not_stated"},
    "signal_polarity": {"positive", "mixed", "negative", "neutral"},
    "failure_stage": {
        "selection", "wire_preparation", "crimping", "inspection", "mating",
        "in_use", "disconnection", "storage", "receiving", "none", "other",
    },
    "primary_issue": {
        "crimp_retention", "metal_deformation", "sleeve_retention", "mating_fit",
        "gauge_fit", "assortment_mix", "waterproof_boundary", "packaging_count",
        "durability_heat", "tool_compatibility", "insulation_fit",
        "electrical_rating", "instruction_selection", "no_failure", "other",
        "housing_breakage", "insufficient",
    },
    "root_cause_confidence": {"observed", "hypothesis", "insufficient"},
    "value_driver": {
        "assortment_availability", "secure_connection", "easy_operation",
        "removable_service", "organization_identification", "price_quantity",
        "gauge_color_selection", "material_visibility", "environmental_fit",
        "no_clear_value", "other",
    },
}

LABELS = {
    "main_scene": {
        "automotive_wiring": "汽车/卡车布线维修",
        "trailer_rv": "拖车/RV布线",
        "marine_outdoor": "船舶/户外潮湿环境",
        "appliance_hvac": "家电/HVAC设备维修",
        "audio_electronics": "音响/电子设备接线",
        "workshop_general": "工作台/通用DIY接线",
        "industrial_equipment": "工业/设备维护",
        "battery_power": "电池/电源系统",
        "inventory_stock": "工具箱备货/耗材库存",
        "product_evaluation": "商品检查/尚未实际使用",
        "other_specific": "其他明确场景",
        "unstated": "未说明场景",
    },
    "main_task": {
        "select_terminal": "选择正确端子",
        "crimp_wire": "把端子压接到导线",
        "mate_connection": "完成公母端插合",
        "disconnect_service": "断开并维护连接",
        "fit_wire_gauge": "匹配线规与端子",
        "create_reliable_connection": "建立可靠电气连接",
        "protect_insulate": "绝缘或环境保护",
        "organize_inventory": "分类收纳与保持库存",
        "replenish_spec": "补充耗尽规格",
        "verify_count": "核对数量与装箱",
        "withstand_environment": "承受温度、腐蚀或振动",
        "evaluate_product": "检查产品是否符合描述",
        "other": "其他明确任务",
        "unstated": "未说明任务",
    },
    "primary_issue": {
        "crimp_retention": "压接后拉脱或夹持不足",
        "metal_deformation": "金属偏软、偏薄或压接变形",
        "sleeve_retention": "尼龙套管滑动或脱离",
        "mating_fit": "公母端插合过紧、过松或不匹配",
        "gauge_fit": "标称线规与实际装配不匹配",
        "assortment_mix": "规格、颜色或公母配比不适合任务",
        "waterproof_boundary": "绝缘、防腐与防水边界混淆",
        "packaging_count": "缺件、错数、混仓或收纳问题",
        "durability_heat": "过热、腐蚀或长期耐久失败",
        "tool_compatibility": "压线钳或钳口兼容问题",
        "insulation_fit": "绝缘套尺寸、覆盖或可视性问题",
        "electrical_rating": "电流、电压或电气边界问题",
        "instruction_selection": "选型或操作说明不足",
        "housing_breakage": "塑料外壳或绝缘层开裂、破损",
        "no_failure": "未描述失败",
        "other": "其他明确问题",
        "insufficient": "信息不足",
    },
    "value_driver": {
        "assortment_availability": "多规格常备价值",
        "secure_connection": "连接牢固",
        "easy_operation": "操作简单",
        "removable_service": "可拆卸维护",
        "organization_identification": "收纳与识别效率",
        "price_quantity": "价格与数量价值",
        "gauge_color_selection": "颜色与线规选择",
        "material_visibility": "材料与压接可视性",
        "environmental_fit": "环境适配",
        "no_clear_value": "未说明明确价值",
        "other": "其他明确价值",
    },
}

CANONICAL_ROOT_CHAINS = {
    "crimp_retention": "端子、导线、剥线与钳口窗口不匹配 → 压接未形成稳定夹持 → 导线拉脱或连接失效",
    "metal_deformation": "材料、壁厚、公差或压接压力窗口不稳定 → 金属筒变形/回弹 → 用户无法获得可重复连接",
    "sleeve_retention": "套管与金属端保持不足或断开受力错误 → 套管滑动/脱离 → 绝缘和维护价值受损",
    "mating_fit": "公母端尺寸或弹片张力不稳定 → 插拔力偏离 → 松脱、损坏或维护困难",
    "gauge_fit": "标称线规、导体结构与金属筒内径不一致 → 无法插入或夹持不足 → 停工或返工",
    "assortment_mix": "固定混合比例与任务消耗结构不一致 → 某规格先耗尽、其他规格积压 → 补购成本上升",
    "waterproof_boundary": "尼龙绝缘/Marine表达与密封防水边界不清 → 用户选错连接器家族 → 环境可靠性不确定",
    "packaging_count": "计数、分仓或运输控制不足 → 实物与预期不一致 → 项目缺件或整理成本上升",
    "durability_heat": "接触、电气、材料或环境适配不足 → 温升/腐蚀/振动松脱 → 长期连接失效",
    "tool_compatibility": "工具钳型或钳口与端子几何不匹配 → 压接形态异常 → 夹持不足或端子损伤",
    "insulation_fit": "绝缘套尺寸或覆盖与导线/端子不匹配 → 插入、观察或保护受阻 → 操作不确定",
    "electrical_rating": "产品电气边界与实际负载/线规要求不一致或表达不清 → 选型不确定 → 存在温升或安全顾虑",
    "instruction_selection": "页面未把线规、工具和操作边界讲清 → 用户依靠试错完成任务 → 返工或错误使用",
    "housing_breakage": "塑料外壳或绝缘材料强度/韧性不足 → 压接或插合受力时开裂 → 绝缘保护和连接任务失败",
    "no_failure": "评论未描述失败；只用于验证用户取得的任务进展。",
    "other": "存在明确行为与结果，但尚不能归入稳定问题家族。",
    "insufficient": "评论信息不足，不能建立行为或根因链。",
}

ISSUE_PATTERNS = [
    ("packaging_count", r"short by|wrong count|wrong quantity|missing (?:piece|connector|terminal)|缺件|少了|数量|混仓|container.{0,20}(?:short|broken)|case.{0,20}(?:broken|crack)"),
    ("assortment_mix", r"not enough.{0,35}(?:size|gauge|red|blue|yellow|male|female)|too many.{0,35}(?:size|gauge|red|blue|yellow|male|female)|wish.{0,45}more|more (?:larger|smaller|red|blue|yellow|male|female)|less (?:larger|smaller|red|blue|yellow)|ratio|配比|公母数量"),
    ("crimp_retention", r"pull(?:ed|s)? out|slid? off (?:the )?wire|won'?t crimp|can(?:not|'t) crimp|failed? (?:the )?pull|crimp.{0,45}(?:loose|fail|hold)|wire.{0,35}(?:loose|pull out)|poor connection|拉脱|压不住|夹持不足|导线脱|连接不良"),
    ("housing_breakage", r"(?:plastic housing|insulation|insulator|plastic sleeve).{0,35}(?:break|broke|split|crack|brittle|tear)|(?:break|broke|split|crack).{0,25}(?:when|during).{0,15}crimp|塑料.{0,20}(?:开裂|破裂|断裂|脆)|绝缘层.{0,20}(?:开裂|撕裂|破损)"),
    ("sleeve_retention", r"(?:nylon|plastic|insulat(?:or|ion)|sleeve|cover|housing).{0,40}(?:slide|slid|come off|came off|pull(?:ed)? off|separat|detach)|terminal pulling out of the insulation|inside metal.{0,25}(?:removed|comes out)|套管.{0,20}(?:滑|脱|分离)|外壳.{0,20}脱落|金属.{0,20}(?:从绝缘|被带出)"),
    ("metal_deformation", r"(?:metal|barrel|connector).{0,35}(?:too thin|very thin|soft|flimsy)|not enough metal|deform|bend.{0,25}crimp|金属.{0,20}(?:薄|软|变形)|压接.{0,20}变形"),
    ("mating_fit", r"too tight|too loose|hard to (?:remove|disconnect|mate|connect)|won'?t (?:fit|mate|connect)|doesn'?t (?:fit|mate)|poor fit|won'?t come apart|would not come apart|stuck together|locking force|grip male|pull away from their mates|插不进|太紧|太松|难以断开|咬合过紧|锁定力不足|公母.{0,20}不匹配"),
    ("gauge_fit", r"(?:awg|gauge|wire size|线规|线径).{0,45}(?:won'?t fit|doesn'?t fit|too small|too large|wrong|misleading|inaccurate|不匹配|太大|太小)|wire.{0,30}(?:won'?t fit|doesn'?t fit|too small|too large)"),
    ("tool_compatibility", r"(?:crimper|crimping tool|die|钳口|压线钳|压接钳).{0,45}(?:not fit|doesn'?t fit|won'?t|wrong|mismatch|不匹配|不兼容|困难)|right tools|creative to crimp|crimp accessible|压接区域不可达"),
    ("waterproof_boundary", r"not waterproof|isn'?t waterproof|not water resistant|wish.{0,25}(?:waterproof|heat shrink)|no heat shrink|doesn'?t seal|水.{0,20}(?:进入|失效)|并不防水|不是防水|没有热缩|无法密封"),
    ("durability_heat", r"overheat|melt|burn|corrod|oxidiz|rust|fail(?:ed)? after|over time|vibration.{0,25}(?:fail|loose)|过热|熔化|烧|腐蚀|氧化|长期.{0,20}失效"),
    ("electrical_rating", r"(?:voltage|current|amp|400v|600v|电压|电流|安培).{0,50}(?:limit|rated|rating|capacity|different|不足|限制|额定)"),
    ("insulation_fit", r"(?:insulation|insulator|nylon cover|绝缘|尼龙套).{0,35}(?:too small|too large|thin|short|fit|coverage|看不清|不合|太薄|太短)"),
    ("instruction_selection", r"(?:instruction|directions|guide|chart|说明|指南|选型).{0,35}(?:missing|unclear|wrong|none|不清|错误|缺少)"),
]

ISSUE_STAGE = {
    "packaging_count": "receiving", "assortment_mix": "selection",
    "crimp_retention": "inspection", "sleeve_retention": "disconnection",
    "metal_deformation": "crimping", "mating_fit": "mating",
    "gauge_fit": "selection", "tool_compatibility": "crimping",
    "waterproof_boundary": "selection", "durability_heat": "in_use",
    "electrical_rating": "selection", "insulation_fit": "crimping",
    "instruction_selection": "selection", "housing_breakage": "crimping", "no_failure": "none",
    "other": "other", "insufficient": "none",
}

COHORT_LABELS = {
    "core_boxed_mixed": "核心直接竞品：盒装多规格公母",
    "adjacent_pack_or_spec": "邻近结构：单规格/单色/瓶装/袋装",
    "uncertain": "形态待确认",
}

BEHAVIOR_RESPONSE_RULES = [
    ("restart_rework", "返工或重新开始项目", r"start completely over|redo|rework|返工|重新开始|重新接线"),
    ("switch_product", "换品牌或改用其他连接方案", r"had to use different connectors|using different connectors|switched to|went with another|replaced.{0,30}with|换品牌|改用其他|更换方案"),
    ("discard_abandon", "丢弃剩余产品或停止使用", r"throw|trash|discard|never get used|stopped using|丢弃|扔掉|停止使用|弃用"),
    ("damage_wiring", "线束、导线或设备受损", r"ruined my wiring|damaged.{0,25}(?:wire|harness|equipment)|wire shear|线束.{0,20}(?:损坏|毁)|导线.{0,20}(?:损坏|剪断)|设备受损"),
    ("modify_with_tool", "用钳子、螺丝刀或额外工序改造", r"screwdriver|pliers|locking pliers|ferrule|fold.{0,20}wire|用钳|螺丝刀|套管|对折"),
    ("add_material", "额外使用胶水、胶带、热缩或焊接", r"(?:used|applied|put|added|had to use|ended up.{0,20}using).{0,35}(?:super glue|electrical tape|heat shrink|solder|silicone grease)|(?:胶水|胶带|热缩|焊接).{0,20}(?:补救|固定|处理)|额外使用.{0,20}(?:胶|热缩|焊)"),
    ("return_refund", "退货、退款或重新购买", r"refund|return(?:ed|ing)?|exchange|had to buy another|buy another kit just|退货|退款|换货|被迫再买"),
    ("delay_extra_purchase", "项目延误或临时补购", r"delay|overnight|hardware store|ran out|补购|停工|延误|五金店"),
    ("downgrade_use", "降级到轻型、临时或低风险用途", r"light duty|temporary|emergency|only use.{0,20}(?:small|light)|轻型|临时|应急|降级"),
]

SUCCESS_CONDITION_RULES = [
    ("matched_tool", "使用匹配的压线钳/钳口", r"proper (?:ratcheting )?(?:die )?crimp|right tool|quality crimper|correct crimper|匹配.{0,15}(?:钳口|压线钳)|正确工具"),
    ("correct_gauge", "线规、颜色与端子规格匹配", r"correct wire size|proper connector color|color cod|awg|gauge|线规|线径|颜色.{0,15}匹配"),
    ("pull_check", "压接后通过拉拔或夹持检查", r"pull test|pull.{0,20}(?:firm|secure|hold)|doesn'?t pull out|轻拉|拉力测试|拉不脱"),
    ("secure_mating", "公母端插合牢固且仍可维护", r"tight and secure|snug fit|snap and connect|separate.{0,30}without|插合牢固|连接牢固|仍可断开"),
    ("organized_selection", "收纳、标签和颜色编码降低选错", r"organized case|labeled case|storage case|easy to identify|color cod|收纳|标签|颜色编码|易识别"),
    ("available_assortment", "常用规格和公母端随手可用", r"assortment|variety|common sizes|male and female|have on hand|多规格|公母组合|常备"),
]


def compact(value: object, limit: int = 900) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def spec_signal_interpretation(row: dict) -> dict | None:
    body = row.get("body") or ""
    lower = body.casefold()
    signal_type = ""
    summary_cn = ""
    meaning_cn = ""
    quote = ""
    if "double up the quantity of female" in lower and "reduce the male" in lower:
        signal_type = "公母端消耗偏向"
        summary_cn = "该用户实际更常用母端，希望增加母端数量并减少较少使用的公端。"
        meaning_cn = "支持记录公母端真实消耗；不能据单条评论确定通用公母比例。"
        quote = "Wish they would double up the quantity of female connectors and reduce the male connectors which are not used so often."
    elif "blue male comes with 40" in lower:
        signal_type = "公母装箱不对等"
        summary_cn = "蓝、红、黄三档均为母端多于公端，用户认为无法把全部母端成对使用，并预期需要再买一盒补公端。"
        meaning_cn = "证明不对等装箱会产生补购和浪费感知；不等于市场普遍要求50/50。"
        quote = "blue male comes with 40 but female is 60, red male 40 and female 60, yellow male is 20 and female 40."
    elif "all i got was females" in lower and "came with males" in lower:
        signal_type = "单性别产品边界"
        summary_cn = "用户按图片理解为公母组合，收到纯母端后希望同时包含公端，以形成完整工具箱库存。"
        meaning_cn = "首先说明图片和装箱性别必须透明；是否开发公母混合装需另行验证。"
        quote = "all I got was females. I really wish this that came with males"
    elif "female connectors only" in lower and "both male and female" in lower:
        signal_type = "单性别产品边界"
        summary_cn = "纯母端本身可正常使用，但用户必须调用已有公端才能完成连接，因此更希望一包同时提供公母端。"
        meaning_cn = "支持明确单性别边界和验证公母组合任务，不证明最佳数量。"
        quote = "it contains FEMALE CONNECTORS ONLY, something I wish I had noticed (my bad since it was clearly labeled). I wanted a set with both male and female."
    elif "1/2 blue and 1/2 red" in lower:
        signal_type = "颜色/线规配比"
        summary_cn = "拖车遥控单元项目用户希望蓝色与红色各占一半，说明其任务消耗结构不同于当前固定比例。"
        meaning_cn = "单个项目偏好，只能作为配比测试样本，不能直接改成全市场1:1。"
        quote = "If I had one wish, it would be to have 1/2 blue and 1/2 red."
    elif "more larger, and less smaller" in lower:
        signal_type = "大小规格配比"
        summary_cn = "该用户希望增加大规格、减少小规格，同时认为黄色端子对10AWG适配勉强。"
        meaning_cn = "把大规格需求与线规适配一起验证；与需要更多小规格的评论方向相反。"
        quote = "Wish there were more larger, and less smaller"
    elif "ran out" in lower:
        signal_type = "耗尽后补货"
        if "no delay wiring my radio" in lower:
            summary_cn = "收音机接线过程中端子意外耗尽，用户次日补货后继续施工。"
            quote = "Unexpectedly ran out got on line and got them next day. No delay wiring my radio"
        else:
            summary_cn = "用户用完库存后再次批量下单，存在明确的耗尽后补货行为。"
            quote = "Ran out so I ordered these"
        meaning_cn = "证明存在补货任务，但没有说明具体耗尽的线规、公母端和补货数量。"
    elif "too many for me to use" in lower:
        signal_type = "小包装需求"
        summary_cn = "个人用户认为包装数量超过其可使用量，存在较小包装的任务信号。"
        meaning_cn = "与高频用户要求500/1000件大包装方向相反，说明包装层级应按使用频率验证。"
        quote = "There are just too many for me to use"
    elif "500 or 1000" in lower and "single afternoon" in lower:
        signal_type = "大包装需求"
        summary_cn = "工业电气用户称一个下午可用完一盒，希望提供500或1000件装。"
        meaning_cn = "证明高频专业任务可能需要大包装；不能据此推导普通DIY用户也需要相同数量。"
        quote = "I wished the manufacturer would make a set of 500 or 1000 of these. These connectors are just what I'm need for the industrial work I do...I can use a box of these in a single afternoon!"
    elif "speaker wire" in lower and "isn’t it" in lower:
        signal_type = "更小线规需求"
        summary_cn = "用户用于音箱线或街机内部布线时发现端子过大，需要更小线规的连接器。"
        meaning_cn = "支持验证更小线规产品缺口，不支持改变现有红蓝黄盒装比例。"
        quote = "If your looking to crimp speaker wire or arcade stick wiring this isn’t it."
    if not signal_type:
        return None
    return {
        "review_id": row["review_id"], "asin": row["asin"], "brand": row["brand"],
        "rating": row["rating"], "signal_type": signal_type,
        "summary_cn": summary_cn, "decision_meaning_cn": meaning_cn,
        "quote": quote,
    }


def cohort_for(product_name: str, listing_title: str = "") -> str:
    name = product_name or ""
    title = (listing_title or "").casefold()
    if title:
        has_female = bool(re.search(r"\bfemale\b", title))
        has_male = bool(re.search(r"\bmale\b", title))
        female_only = has_female and not has_male
        special_shape = any(token in title for token in ("flag spade", "right angle", "t tap", "t-tap", "solder seal"))
        if female_only or special_shape:
            return "adjacent_pack_or_spec"
        if has_male and has_female and any(token in title for token in ("22-10", "22 – 10", "three", "3 sizes", "assortment")):
            return "core_boxed_mixed"
    if any(token in name for token in ("单色", "瓶装", "袋装", "单规格", "纯公", "纯母")):
        return "adjacent_pack_or_spec"
    if "盒装" in name:
        return "core_boxed_mixed"
    return "uncertain"


def load_listing_titles(output_dir: Path) -> dict[str, str]:
    titles = {}
    feishu_path = output_dir / "feishu_report_evidence.json"
    if feishu_path.exists():
        try:
            payload = json.loads(feishu_path.read_text(encoding="utf-8"))
            for item in payload.get("our_listings", []) + payload.get("competitor_listings", []):
                if item.get("asin") and item.get("title"):
                    titles[item["asin"]] = item["title"]
        except (OSError, json.JSONDecodeError):
            pass
    amazon_path = output_dir / "amazon_visual_evidence.json"
    if amazon_path.exists():
        try:
            payload = json.loads(amazon_path.read_text(encoding="utf-8"))
            for item in payload.get("records", []):
                if item.get("asin") and item.get("title"):
                    titles[item["asin"]] = item["title"]
        except (OSError, json.JSONDecodeError):
            pass
    return titles


def behavior_pattern_summary(
    rows: list[dict], rules: list[tuple[str, str, str]], denominator: int | None = None,
) -> list[dict]:
    output = []
    for pattern_id, label, pattern in rules:
        matched = []
        for row in rows:
            text = " ".join(str(row.get(field) or "") for field in (
                "body", "action", "result", "consequence", "alternative_action", "root_cause_chain",
            ))
            if re.search(pattern, text, re.I):
                matched.append(row)
        output.append({
            "id": pattern_id,
            "label": label,
            "count": len(matched),
            "share_all_pct": round(len(matched) / (denominator or len(rows)) * 100, 1) if rows else 0,
            "review_ids": [row["review_id"] for row in matched],
            "examples": representative(matched, 4),
        })
    return sorted(output, key=lambda item: item["count"], reverse=True)


def load_reviews(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        raw_rows = list(csv.DictReader(handle))
    rows = []
    seen = set()
    for row in raw_rows:
        if row.get("ASIN") in OUR_ASINS:
            continue
        body = (row.get("评论正文") or "").strip()
        review_id = (row.get("亚马逊评论ID") or "").strip()
        key = (review_id, body)
        if not review_id or not body or key in seen:
            continue
        seen.add(key)
        existing_behavior = {
            "person": row.get("行为证据_person") or "",
            "moment": row.get("行为证据_moment") or "",
            "environment": row.get("行为证据_environment") or "",
            "constraint": row.get("行为证据_constraint") or "",
            "action": row.get("行为证据_action") or "",
            "task": row.get("行为证据_task") or "",
            "result": row.get("行为证据_result") or "",
            "why_chain": row.get("行为证据_why_chain") or "",
            "evidence_quote": row.get("行为证据_evidence_quote") or "",
            "scene_name": row.get("行为证据_scene_name") or "",
        }
        existing_tags = {
            key: row.get(key) or "" for key in (
                "场景_使用场景", "任务_核心任务", "任务_任务完成度",
                "功能_满意度", "功能_具体功能", "体验_易用性",
                "质量_做工", "质量_耐用性", "质量_材质", "服务_包装质量",
            )
        }
        rows.append({
            "review_id": review_id,
            "asin": row.get("ASIN") or "UNKNOWN",
            "brand": row.get("品牌") or "未知",
            "product_name": row.get("品名") or "",
            "rating": float(row.get("星级数值") or 0),
            "title": compact(row.get("评论标题"), 220),
            "body": compact(body, 1800),
            "date": row.get("评论日期") or "",
            "existing_behavior_confidence": row.get("行为证据_confidence") or "none",
            "existing_behavior": existing_behavior,
            "existing_tags": existing_tags,
        })
    return rows


def combined_existing(row: dict) -> str:
    behavior = row["existing_behavior"]
    tags = row["existing_tags"]
    return " ".join([
        row["title"], row["body"], *behavior.values(), *tags.values(),
    ]).casefold()


def normalize_scene(row: dict) -> str:
    text = combined_existing(row)
    patterns = [
        ("trailer_rv", r"trailer|travel trailer|camper|motorhome|\brv\b|拖车|房车"),
        ("marine_outdoor", r"boat|marine|ship|outdoor|dock|船|海事|户外|潮湿"),
        ("automotive_wiring", r"automotive|car\b|truck|vehicle|motorcycle|汽车|卡车|车辆|摩托"),
        ("appliance_hvac", r"hvac|appliance|furnace|blower|washer|dryer|refrigerator|air conditioner|空调|家电|暖通|鼓风机"),
        ("audio_electronics", r"speaker|stereo|audio|amplifier|electronics|音响|扬声器|电子设备"),
        ("battery_power", r"battery|solar|generator|power supply|inverter|电池|太阳能|发电机|电源"),
        ("industrial_equipment", r"industrial|machine|equipment|tractor|factory|工业|机器|设备|拖拉机"),
        ("inventory_stock", r"toolbox|stock|inventory|have on hand|enough terminals|备货|库存|工具箱|补货"),
        ("product_evaluation", r"haven'?t (?:used|received)|not used yet|just received|尚未使用|还没用|检查商品"),
    ]
    for scene_id, pattern in patterns:
        if re.search(pattern, text, re.I):
            return scene_id
    scene_text = f"{row['existing_behavior'].get('scene_name', '')} {row['existing_tags'].get('场景_使用场景', '')}".strip()
    if scene_text and scene_text not in {"未提及", "未提及具体任务", "开车", "家用", "户外"}:
        if re.search(r"workbench|diy|repair|接线|压接|维修|布线", text, re.I):
            return "workshop_general"
        return "other_specific"
    return "unstated"


def normalize_task(row: dict) -> str:
    text = combined_existing(row)
    patterns = [
        ("verify_count", r"count|quantity|missing|short by|数量|缺件|少了"),
        ("replenish_spec", r"replenish|restock|ran out|not enough|have enough|补货|耗尽|库存不足"),
        ("disconnect_service", r"disconnect|remove and replace|reconnect|拆卸|断开|重新连接|维护"),
        ("mate_connection", r"mate|snap together|connect to each other|插合|对插|公母连接"),
        ("fit_wire_gauge", r"wire size|wire gauge|awg|gauge fit|线规|线径|适配导线"),
        ("crimp_wire", r"crimp|压接|压线"),
        ("protect_insulate", r"insulat|heat shrink|waterproof|seal|绝缘|热缩|防水|密封"),
        ("organize_inventory", r"organize|storage case|compartment|toolbox|分类|收纳|库存"),
        ("withstand_environment", r"overheat|temperature|corrosion|vibration|marine|温度|过热|腐蚀|振动"),
        ("select_terminal", r"select|choose|identify|color coded|选择|选型|识别"),
        ("create_reliable_connection", r"connection|wiring|terminal|接线|连接|导通"),
        ("evaluate_product", r"quality|as described|expected|商品|质量|符合描述"),
    ]
    for task_id, pattern in patterns:
        if re.search(pattern, text, re.I):
            return task_id
    if row["existing_behavior"].get("task") or row["existing_tags"].get("任务_核心任务"):
        return "other"
    return "unstated"


def normalize_outcome(row: dict) -> str:
    tagged = row["existing_tags"].get("任务_任务完成度")
    if tagged == "完全满足":
        return "complete"
    if tagged == "部分满足":
        return "partial"
    if tagged == "未满足":
        return "failed"
    result = row["existing_behavior"].get("result", "").casefold()
    if re.search(r"未能|无法|失败|did not|could not|couldn'?t|failed", result, re.I):
        return "failed"
    if re.search(r"但|需要|勉强|workaround|creative|partially", result, re.I):
        return "partial"
    if re.search(r"成功|完成|牢固|正常|worked|connected|resolved", result, re.I):
        return "complete"
    return "not_stated"


def normalize_issue(row: dict, evidence_status: str, outcome: str) -> str:
    text = combined_existing(row)
    for issue_id, pattern in ISSUE_PATTERNS:
        if re.search(pattern, text, re.I):
            return issue_id
    satisfaction = row["existing_tags"].get("功能_满意度")
    negative_tags = {
        row["existing_tags"].get("质量_做工"),
        row["existing_tags"].get("质量_耐用性"),
        row["existing_tags"].get("质量_材质"),
    }
    if outcome in {"failed", "partial"} or satisfaction == "低于预期" or negative_tags & {"粗糙", "差", "易坏"}:
        return "other" if evidence_status != "insufficient" else "insufficient"
    if evidence_status != "insufficient" and (
        outcome == "complete"
        or satisfaction in {"符合预期", "超出预期", "超过预期"}
        or row["existing_behavior"].get("action")
        or row["existing_behavior"].get("result")
    ):
        return "no_failure"
    return "insufficient"


def normalize_value(row: dict, issue_id: str) -> str:
    text = combined_existing(row)
    patterns = [
        ("organization_identification", r"storage case|organized|compartment|color cod|easy to identify|收纳|分类|识别"),
        ("assortment_availability", r"assortment|variety|common sizes|different sizes|male and female|多规格|公母|常备"),
        ("price_quantity", r"good value|great value|worth|price|economical|lot for the money|超值|价格|数量价值"),
        ("removable_service", r"disconnect|removable|reconnect|replace without cutting|可拆|断开|维护"),
        ("secure_connection", r"secure|tight connection|snug|hold firm|牢固|夹持"),
        ("easy_operation", r"easy to|simple|easily|操作简单|容易使用"),
        ("gauge_color_selection", r"color coded|gauge|awg|颜色|线规|线径"),
        ("material_visibility", r"translucent|see the wire|visual inspection|透明|可视"),
        ("environmental_fit", r"marine|outdoor|corrosion|heat|船舶|户外|腐蚀|耐热"),
    ]
    for value_id, pattern in patterns:
        if re.search(pattern, text, re.I):
            return value_id
    if issue_id == "no_failure" and row["existing_behavior"].get("result"):
        return "other"
    return "no_clear_value"


def seed_entry(row: dict) -> dict:
    behavior = row["existing_behavior"]
    confidence = row["existing_behavior_confidence"]
    status = confidence if confidence in {"direct", "partial"} else "insufficient"
    outcome = normalize_outcome(row)
    issue_id = normalize_issue(row, status, outcome)
    satisfaction = row["existing_tags"].get("功能_满意度")
    if outcome == "failed" or satisfaction == "低于预期":
        polarity = "negative"
    elif outcome == "partial":
        polarity = "mixed"
    elif outcome == "complete" or satisfaction in {"符合预期", "超出预期", "超过预期"}:
        polarity = "positive"
    else:
        polarity = "neutral"
    if behavior.get("action") or behavior.get("result"):
        info_type = "behavior_result"
    elif behavior.get("constraint"):
        info_type = "decision_constraint"
    elif status != "insufficient":
        info_type = "value_validation"
    else:
        info_type = "minimal" if len(row["body"]) < 35 else "opinion_only"
    why_chain = compact(behavior.get("why_chain"), 700)
    root_confidence = "insufficient"
    if why_chain:
        root_confidence = "hypothesis" if "待验证" in why_chain else "observed"
    spec_signal = ""
    if re.search(r"not enough|too many|wish.{0,40}more|short by|ran out|used .{0,20}%|more (?:red|blue|yellow|male|female|larger|smaller)|less (?:red|blue|yellow|larger|smaller)|配比|耗尽|补购", row["body"], re.I):
        spec_signal = compact(row["body"], 520)
    item = {
        **{key: row[key] for key in ("review_id", "asin", "brand", "product_name", "rating", "title", "body", "date")},
        "evidence_status": status,
        "information_type": info_type,
        "person": compact(behavior.get("person"), 700),
        "moment": compact(behavior.get("moment"), 700),
        "environment": compact(behavior.get("environment"), 700),
        "constraint": compact(behavior.get("constraint"), 700),
        "action": compact(behavior.get("action"), 700),
        "main_scene": normalize_scene(row),
        "main_task": normalize_task(row),
        "task_outcome": outcome,
        "result": compact(behavior.get("result"), 700),
        "consequence": "",
        "alternative_action": "",
        "signal_polarity": polarity,
        "failure_stage": ISSUE_STAGE[issue_id],
        "primary_issue": issue_id,
        "secondary_issues": [],
        "observed_mechanism": "",
        "root_cause_chain": why_chain,
        "root_cause_confidence": root_confidence,
        "value_driver": normalize_value(row, issue_id),
        "spec_consumption_signal": spec_signal,
        "evidence_quote": compact(behavior.get("evidence_quote"), 700),
        "validation_notes": ["reused_existing_semantic_pass"],
    }
    quote = item["evidence_quote"]
    if quote and quote.casefold() not in f"{row['title']} {row['body']}".casefold():
        item["evidence_quote"] = ""
        item["validation_notes"].append("quote_not_exact_substring")
    return item


def refine_other_issue(item: dict) -> dict:
    if item.get("primary_issue") != "other":
        return item
    text = " ".join(str(item.get(field) or "") for field in (
        "body", "constraint", "action", "result", "consequence",
        "observed_mechanism", "root_cause_chain",
    ))
    for issue_id, pattern in ISSUE_PATTERNS:
        if re.search(pattern, text, re.I):
            updated = dict(item)
            updated["primary_issue"] = issue_id
            updated["failure_stage"] = ISSUE_STAGE[issue_id]
            notes = list(updated.get("validation_notes") or [])
            notes.append("post_normalized_from_other")
            updated["validation_notes"] = notes
            return updated
    return item


def extracted_or_seed(row: dict, extracted: dict[str, dict]) -> dict:
    item = extracted.get(row["review_id"])
    if not item:
        return refine_other_issue(seed_entry(row))
    notes = item.get("validation_notes") or []
    if any("Error:" in note or "missing review ids" in note for note in notes):
        seeded = seed_entry(row)
        seeded["validation_notes"].append("priority_pass_failed_reused_existing")
        return refine_other_issue(seeded)
    return refine_other_issue(item)


def needs_priority_pass(row: dict) -> bool:
    confidence = row["existing_behavior_confidence"]
    body_length = len(row["body"])
    core_count = sum(bool(row["existing_behavior"].get(key)) for key in ("action", "task", "result", "why_chain"))
    spec_or_count = bool(re.search(
        r"wish|not enough|too many|more (?:red|blue|yellow|male|female|larger|smaller)|less (?:red|blue|yellow|larger|smaller)|short by|wrong count|missing",
        row["body"], re.I,
    ))
    return (
        confidence == "none" and (body_length >= 50 or (row["rating"] <= 3 and body_length >= 18))
    ) or (
        confidence in {"direct", "partial"} and row["rating"] <= 3 and body_length >= 40 and core_count < 2
    ) or spec_or_count


def prompt_for(batch: list[dict]) -> str:
    payload = [{
        "review_id": row["review_id"],
        "asin": row["asin"],
        "product_name": row["product_name"],
        "rating": row["rating"],
        "title": row["title"],
        "body": row["body"],
    } for row in batch]
    return f"""你是Amazon VOC行为研究员。逐条阅读以下尼龙铲型/快插接线端子竞品评论，建立可审计的用户行为证据账本。

目标不是情感分类，而是回答：谁在什么时刻和环境下，受什么约束，做了什么，想完成什么任务，实际得到什么结果，造成什么后果，为什么会这样。

严格规则：
1. 每条评论必须返回一条结果，review_id原样保留。
2. 只能使用评论原文可见信息；禁止根据星级补造场景、行为或根因。
3. “good/cheap/quality/easy”等观点不能单独算行为问题。只有动作、任务、结果、边界或明确购买判断时才提取。
4. evidence_quote必须是原文连续短句；无合适原句时留空。
5. 每条评论只能有一个main_scene、一个main_task、一个primary_issue，保证频次可加总。secondary_issues最多2个。
6. 评论明确发生的直接机制可标root_cause_confidence=observed；工程原因不确定时必须标hypothesis并写“待验证”；信息不足为insufficient。
7. 没有失败时primary_issue=no_failure；信息太少时primary_issue=insufficient。不要为了填满字段而猜测。
8. 场景存在不等于组套需求；规格偏好必须来自实际消耗、缺件、补购或明确配比行为。

枚举：
- evidence_status: direct | partial | insufficient
- information_type: behavior_result | decision_constraint | value_validation | opinion_only | minimal
- main_scene: automotive_wiring | trailer_rv | marine_outdoor | appliance_hvac | audio_electronics | workshop_general | industrial_equipment | battery_power | inventory_stock | product_evaluation | other_specific | unstated
- main_task: select_terminal | crimp_wire | mate_connection | disconnect_service | fit_wire_gauge | create_reliable_connection | protect_insulate | organize_inventory | replenish_spec | verify_count | withstand_environment | evaluate_product | other | unstated
- task_outcome: complete | partial | failed | not_stated
- signal_polarity: positive | mixed | negative | neutral
- failure_stage: selection | wire_preparation | crimping | inspection | mating | in_use | disconnection | storage | receiving | none | other
- primary_issue/secondary_issues: crimp_retention | metal_deformation | sleeve_retention | mating_fit | gauge_fit | assortment_mix | waterproof_boundary | packaging_count | durability_heat | tool_compatibility | insulation_fit | electrical_rating | instruction_selection | housing_breakage | no_failure | other | insufficient
- root_cause_confidence: observed | hypothesis | insufficient
- value_driver: assortment_availability | secure_connection | easy_operation | removable_service | organization_identification | price_quantity | gauge_color_selection | material_visibility | environmental_fit | no_clear_value | other

输出纯JSON数组，每条对象必须包含：
review_id, evidence_status, information_type, person, moment, environment, constraint, action, main_scene, main_task, task_outcome, result, consequence, alternative_action, signal_polarity, failure_stage, primary_issue, secondary_issues, observed_mechanism, root_cause_chain, root_cause_confidence, value_driver, spec_consumption_signal, evidence_quote。

空文本字段使用空字符串，secondary_issues使用数组。root_cause_chain只写该评论支持的链路，不写通用品类结论。

评论数据：
{json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}
"""


def parse_response(text: str) -> list[dict]:
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*(\[.*\])\s*```", cleaned, re.S | re.I)
    if match:
        cleaned = match.group(1)
    elif not cleaned.startswith("["):
        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start >= 0 and end > start:
            cleaned = cleaned[start:end + 1]
    data = json.loads(cleaned)
    if not isinstance(data, list):
        raise ValueError("VOC response must be a JSON array")
    return data


def fallback_entry(row: dict, error: str) -> dict:
    return {
        **{key: row[key] for key in ("review_id", "asin", "brand", "product_name", "rating", "title", "body", "date")},
        "evidence_status": "insufficient",
        "information_type": "minimal",
        "person": "", "moment": "", "environment": "", "constraint": "",
        "action": "", "main_scene": "unstated", "main_task": "unstated",
        "task_outcome": "not_stated", "result": "", "consequence": "",
        "alternative_action": "", "signal_polarity": "neutral",
        "failure_stage": "none", "primary_issue": "insufficient",
        "secondary_issues": [], "observed_mechanism": "", "root_cause_chain": "",
        "root_cause_confidence": "insufficient", "value_driver": "no_clear_value",
        "spec_consumption_signal": "", "evidence_quote": "",
        "validation_notes": [error],
    }


def normalize_entry(row: dict, item: dict) -> dict:
    notes = []
    output = {
        **{key: row[key] for key in ("review_id", "asin", "brand", "product_name", "rating", "title", "body", "date")},
    }
    for field, allowed in ENUMS.items():
        value = str(item.get(field) or "").strip()
        if value not in allowed:
            defaults = {
                "evidence_status": "insufficient", "information_type": "minimal",
                "main_scene": "unstated", "main_task": "unstated",
                "task_outcome": "not_stated", "signal_polarity": "neutral",
                "failure_stage": "none", "primary_issue": "insufficient",
                "root_cause_confidence": "insufficient", "value_driver": "no_clear_value",
            }
            notes.append(f"invalid_{field}:{value}")
            value = defaults[field]
        output[field] = value
    secondary = item.get("secondary_issues") or []
    if not isinstance(secondary, list):
        secondary = []
        notes.append("invalid_secondary_issues")
    output["secondary_issues"] = [
        value for value in secondary[:2]
        if value in ENUMS["primary_issue"] and value != output["primary_issue"]
    ]
    for field in (
        "person", "moment", "environment", "constraint", "action", "result",
        "consequence", "alternative_action", "observed_mechanism",
        "root_cause_chain", "spec_consumption_signal", "evidence_quote",
    ):
        output[field] = compact(item.get(field), 700)
    quote = output["evidence_quote"]
    source = f"{row['title']} {row['body']}"
    if quote and quote.casefold() not in source.casefold():
        output["evidence_quote"] = ""
        notes.append("quote_not_exact_substring")
    output["validation_notes"] = notes
    return output


def checkpoint_name(batch_index: int, batch: list[dict]) -> str:
    digest = hashlib.sha1("|".join(row["review_id"] for row in batch).encode()).hexdigest()[:10]
    return f"batch_{batch_index + 1:04d}_{digest}.json"


def load_cached_results(checkpoint_dir: Path) -> dict[str, dict]:
    cached = {}
    for path in checkpoint_dir.glob("batch_*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for item in payload.get("results") or []:
            review_id = str(item.get("review_id") or "")
            if review_id:
                cached[review_id] = item
    return cached


def process_batch(batch_index: int, batch: list[dict], checkpoint_dir: Path) -> tuple[int, list[dict]]:
    path = checkpoint_dir / checkpoint_name(batch_index, batch)
    if path.exists():
        payload = json.loads(path.read_text(encoding="utf-8"))
        results = payload.get("results") or []
        if [item.get("review_id") for item in results] == [row["review_id"] for row in batch]:
            return batch_index, results
    expected = {row["review_id"]: row for row in batch}
    last_error = "unknown"
    for _ in range(3):
        try:
            response = parse_response(_call_claude_cli(prompt_for(batch), max_retries=1))
            response_map = {str(item.get("review_id") or ""): item for item in response}
            missing = [review_id for review_id in expected if review_id not in response_map]
            if missing:
                raise ValueError(f"missing review ids: {missing[:5]}")
            results = [normalize_entry(row, response_map[row["review_id"]]) for row in batch]
            path.write_text(json.dumps({"batch_index": batch_index, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
            return batch_index, results
        except Exception as exc:  # retries are intentionally isolated by batch
            last_error = f"{type(exc).__name__}: {exc}"
    results = [fallback_entry(row, last_error) for row in batch]
    path.write_text(json.dumps({"batch_index": batch_index, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return batch_index, results


def representative(items: list[dict], limit: int = 6) -> list[dict]:
    ranked = sorted(
        items,
        key=lambda item: (
            0 if item["evidence_status"] == "direct" else 1,
            item["rating"],
            -len(item.get("evidence_quote") or item.get("body") or ""),
        ),
    )
    return [{
        "review_id": item["review_id"], "asin": item["asin"], "brand": item["brand"],
        "rating": item["rating"], "quote": item.get("evidence_quote") or compact(item["body"], 520),
        "action": item.get("action"), "result": item.get("result"),
        "consequence": item.get("consequence"), "root_cause_chain": item.get("root_cause_chain"),
    } for item in ranked[:limit]]


def build_summary(rows: list[dict]) -> dict:
    total = len(rows)
    status_counts = Counter(row["evidence_status"] for row in rows)
    informative = [row for row in rows if row["evidence_status"] != "insufficient"]
    identified_scene = [row for row in rows if row["main_scene"] != "unstated"]
    identified_task = [row for row in rows if row["main_task"] != "unstated"]

    def grouped(field: str, source: list[dict] | None = None) -> list[dict]:
        source = source if source is not None else rows
        groups = defaultdict(list)
        for row in source:
            groups[row[field]].append(row)
        return [{
            "id": key,
            "label": LABELS.get(field, {}).get(key, key),
            "count": len(items),
            "share_all_pct": round(len(items) / total * 100, 1) if total else 0,
            "share_identified_pct": round(len(items) / len(source) * 100, 1) if source else 0,
            "review_ids": [item["review_id"] for item in items],
            "examples": representative(items, 4),
        } for key, items in sorted(groups.items(), key=lambda pair: len(pair[1]), reverse=True)]

    issues = defaultdict(list)
    for row in rows:
        issues[row["primary_issue"]].append(row)
    issue_summary = []
    for issue_id, items in sorted(issues.items(), key=lambda pair: len(pair[1]), reverse=True):
        consequences = Counter(item["consequence"] for item in items if item.get("consequence"))
        scenes = Counter(item["main_scene"] for item in items if item["main_scene"] != "unstated")
        issue_summary.append({
            "issue_id": issue_id,
            "label": LABELS["primary_issue"].get(issue_id, issue_id),
            "count": len(items),
            "share_all_pct": round(len(items) / total * 100, 1) if total else 0,
            "direct_count": sum(item["evidence_status"] == "direct" for item in items),
            "failed_task_count": sum(item["task_outcome"] == "failed" for item in items),
            "canonical_root_chain": CANONICAL_ROOT_CHAINS[issue_id],
            "top_scenes": [{"id": key, "label": LABELS["main_scene"].get(key, key), "count": count} for key, count in scenes.most_common(4)],
            "consequence_examples": [text for text, _ in consequences.most_common(5)],
            "review_ids": [item["review_id"] for item in items],
            "examples": representative(items),
        })

    values = defaultdict(list)
    for row in rows:
        values[row["value_driver"]].append(row)
    value_summary = [{
        "value_id": key, "label": LABELS["value_driver"].get(key, key),
        "count": len(items), "share_all_pct": round(len(items) / total * 100, 1),
        "completed_task_count": sum(item["task_outcome"] == "complete" for item in items),
        "review_ids": [item["review_id"] for item in items],
        "examples": representative(items, 4),
    } for key, items in sorted(values.items(), key=lambda pair: len(pair[1]), reverse=True)]

    by_asin = defaultdict(list)
    for row in rows:
        by_asin[row["asin"]].append(row)
    category_issue_share = {key: len(items) / total for key, items in issues.items()}
    asin_summary = []
    for asin, items in sorted(by_asin.items(), key=lambda pair: len(pair[1]), reverse=True):
        product_name = Counter(item["product_name"] for item in items).most_common(1)[0][0]
        asin_issues = Counter(item["primary_issue"] for item in items if item["primary_issue"] not in {"no_failure", "insufficient"})
        issue_rows = []
        for issue_id, count in asin_issues.most_common(5):
            local_share = count / len(items)
            category_share = category_issue_share.get(issue_id, 0)
            issue_rows.append({
                "issue_id": issue_id, "label": LABELS["primary_issue"].get(issue_id, issue_id),
                "count": count, "share_pct": round(local_share * 100, 1),
                "category_share_pct": round(category_share * 100, 1),
                "lift": round(local_share / category_share, 2) if category_share else 0,
            })
        asin_summary.append({
            "asin": asin,
            "brand": Counter(item["brand"] for item in items).most_common(1)[0][0],
            "product_name": product_name,
            "cohort_id": cohort_for(product_name, items[0].get("listing_title", "")),
            "cohort_label": COHORT_LABELS[cohort_for(product_name, items[0].get("listing_title", ""))],
            "listing_title": items[0].get("listing_title", ""),
            "shape_conflict": bool(
                items[0].get("listing_title")
                and cohort_for(product_name) != cohort_for(product_name, items[0].get("listing_title", ""))
            ),
            "review_count": len(items),
            "average_rating": round(sum(item["rating"] for item in items) / len(items), 2),
            "evidence_coverage_pct": round(sum(item["evidence_status"] != "insufficient" for item in items) / len(items) * 100, 1),
            "failed_task_count": sum(item["task_outcome"] == "failed" for item in items),
            "partial_task_count": sum(item["task_outcome"] == "partial" for item in items),
            "top_issues": issue_rows,
            "top_scenes": Counter(item["main_scene"] for item in items if item["main_scene"] != "unstated").most_common(4),
            "top_tasks": Counter(item["main_task"] for item in items if item["main_task"] != "unstated").most_common(4),
            "top_values": Counter(item["value_driver"] for item in items if item["value_driver"] != "no_clear_value").most_common(4),
        })

    scene_issue = []
    for scene in sorted({row["main_scene"] for row in identified_scene}):
        scene_rows = [row for row in identified_scene if row["main_scene"] == scene]
        counts = Counter(row["primary_issue"] for row in scene_rows if row["primary_issue"] not in {"no_failure", "insufficient"})
        scene_issue.append({
            "scene_id": scene, "scene_label": LABELS["main_scene"].get(scene, scene),
            "scene_count": len(scene_rows),
            "issues": [{
                "issue_id": issue_id, "label": LABELS["primary_issue"].get(issue_id, issue_id),
                "count": count, "within_scene_pct": round(count / len(scene_rows) * 100, 1),
            } for issue_id, count in counts.most_common()],
        })

    spec_signals = []
    for row in rows:
        interpretation = spec_signal_interpretation(row)
        if interpretation:
            spec_signals.append(interpretation)
    spec_type_counts = Counter(item["signal_type"] for item in spec_signals)

    cohort_groups = defaultdict(list)
    for row in rows:
        cohort_groups[cohort_for(row["product_name"], row.get("listing_title", ""))].append(row)
    cohort_summary = []
    for cohort_id, cohort_rows in sorted(cohort_groups.items(), key=lambda pair: len(pair[1]), reverse=True):
        cohort_issues = Counter(
            row["primary_issue"] for row in cohort_rows
            if row["primary_issue"] not in {"no_failure", "insufficient", "other"}
        )
        cohort_summary.append({
            "cohort_id": cohort_id,
            "label": COHORT_LABELS[cohort_id],
            "review_count": len(cohort_rows),
            "asin_count": len({row["asin"] for row in cohort_rows}),
            "evidence_coverage_pct": round(
                sum(row["evidence_status"] != "insufficient" for row in cohort_rows) / len(cohort_rows) * 100, 1
            ),
            "top_issues": [{
                "issue_id": issue_id,
                "label": LABELS["primary_issue"].get(issue_id, issue_id),
                "count": count,
                "within_cohort_pct": round(count / len(cohort_rows) * 100, 1),
            } for issue_id, count in cohort_issues.most_common(8)],
        })

    core_rows = cohort_groups.get("core_boxed_mixed", [])
    core_issue_counts = Counter(
        row["primary_issue"] for row in core_rows
        if row["primary_issue"] not in {"no_failure", "insufficient", "other"}
    )
    core_issue_summary = [{
        "issue_id": issue_id,
        "label": LABELS["primary_issue"].get(issue_id, issue_id),
        "count": count,
        "share_core_pct": round(count / len(core_rows) * 100, 1) if core_rows else 0,
        "review_ids": [row["review_id"] for row in core_rows if row["primary_issue"] == issue_id],
        "examples": representative([row for row in core_rows if row["primary_issue"] == issue_id], 4),
    } for issue_id, count in core_issue_counts.most_common()]

    def rows_matching(pattern: str) -> list[dict]:
        return [row for row in rows if re.search(pattern, row.get("body") or "", re.I)]

    spec_by_type = defaultdict(list)
    for item in spec_signals:
        spec_by_type[item["signal_type"]].append(item)
    mating_tight = rows_matching(r"too tight|hard to disconnect|won'?t come apart|would not come apart|stuck together|difficult to disconnect|咬合过紧|无法断开")
    mating_loose = rows_matching(r"too loose|locking force isn'?t strong enough|pull away from their mates|would not adequately grip|太松|锁定力不足|夹不住公端")
    contradiction_map = [
        {
            "topic": "包装数量",
            "side_a": {"label": "个人用户认为数量过多", "count": len(spec_by_type["小包装需求"]), "review_ids": [item["review_id"] for item in spec_by_type["小包装需求"]]},
            "side_b": {"label": "高频用户希望500/1000件装", "count": len(spec_by_type["大包装需求"]), "review_ids": [item["review_id"] for item in spec_by_type["大包装需求"]]},
            "decision": "设置包装层级候选，不能用一个数量覆盖DIY与工业任务。",
        },
        {
            "topic": "公母比例",
            "side_a": {"label": "希望增加母端、减少公端", "count": len(spec_by_type["公母端消耗偏向"]), "review_ids": [item["review_id"] for item in spec_by_type["公母端消耗偏向"]]},
            "side_b": {"label": "纯母端或母多公少导致缺公端", "count": len(spec_by_type["单性别产品边界"]) + len(spec_by_type["公母装箱不对等"]), "review_ids": [item["review_id"] for item in spec_by_type["单性别产品边界"] + spec_by_type["公母装箱不对等"]]},
            "decision": "通用混合装暂不改变50/50；先按任务记录公母端消耗。",
        },
        {
            "topic": "线规结构",
            "side_a": {"label": "希望更多大规格、更少小规格", "count": len(spec_by_type["大小规格配比"]), "review_ids": [item["review_id"] for item in spec_by_type["大小规格配比"]]},
            "side_b": {"label": "音箱/电子任务需要更小线规", "count": len(spec_by_type["更小线规需求"]), "review_ids": [item["review_id"] for item in spec_by_type["更小线规需求"]]},
            "decision": "不同线规需求来自不同任务，不批准统一新比例。",
        },
        {
            "topic": "压接结果",
            "side_a": {"label": "明确验证连接牢固", "count": sum(row["value_driver"] == "secure_connection" for row in rows), "review_ids": [row["review_id"] for row in rows if row["value_driver"] == "secure_connection"]},
            "side_b": {"label": "压接后拉脱或夹持不足", "count": sum(row["primary_issue"] == "crimp_retention" for row in rows), "review_ids": [row["review_id"] for row in rows if row["primary_issue"] == "crimp_retention"]},
            "decision": "成功依赖端子、线规、剥线和钳口窗口；页面必须讲条件，产品必须做兼容矩阵。",
        },
        {
            "topic": "公母插合",
            "side_a": {"label": "过紧、卡死或难以断开", "count": len(mating_tight), "review_ids": [row["review_id"] for row in mating_tight]},
            "side_b": {"label": "过松或锁定力不足", "count": len(mating_loose), "review_ids": [row["review_id"] for row in mating_loose]},
            "decision": "问题不是单纯追求更紧，而是控制插入力、拔出力和循环后保持力窗口。",
        },
    ]

    failure_rows = [
        row for row in rows
        if row["primary_issue"] not in {"no_failure", "insufficient"}
        or row["task_outcome"] in {"failed", "partial"}
        or row["signal_polarity"] in {"negative", "mixed"}
    ]
    success_rows = [
        row for row in rows
        if row["task_outcome"] == "complete"
        or (row["primary_issue"] == "no_failure" and row["signal_polarity"] == "positive")
    ]
    failure_response_summary = behavior_pattern_summary(failure_rows, BEHAVIOR_RESPONSE_RULES, total)
    success_condition_summary = behavior_pattern_summary(success_rows, SUCCESS_CONDITION_RULES, total)

    return {
        "methodology": {
            "competitor_reviews_after_parent_dedupe": total,
            "corpus_design": "star_stratified_sample_not_product_census",
            "frequency_boundary": (
                "Counts and shares describe only the supplied star-stratified review sample. "
                "They identify mechanisms and evidence coverage, not product-level incidence, defect rate, or market prevalence."
            ),
            "rating_boundary": (
                "Sample average rating and low-star share are not product metrics. "
                "Use Feishu Listing rating and review_count for the product-level snapshot."
            ),
            "per_review_semantic_pass": True,
            "primary_issue_counting": "Each review has exactly one primary issue; secondary issues are not included in headline frequency.",
            "evidence_boundary": "Insufficient reviews remain in the denominator and are never filled by rating-based inference.",
        },
        "coverage": {
            "direct": status_counts["direct"], "partial": status_counts["partial"],
            "insufficient": status_counts["insufficient"],
            "informative_pct": round(len(informative) / total * 100, 1) if total else 0,
            "scene_identified": len(identified_scene),
            "scene_coverage_pct": round(len(identified_scene) / total * 100, 1) if total else 0,
            "task_identified": len(identified_task),
            "task_coverage_pct": round(len(identified_task) / total * 100, 1) if total else 0,
        },
        "scene_summary": grouped("main_scene", identified_scene),
        "task_summary": grouped("main_task", identified_task),
        "issue_summary": issue_summary,
        "value_summary": value_summary,
        "asin_summary": asin_summary,
        "scene_issue_matrix": scene_issue,
        "cohort_summary": cohort_summary,
        "core_issue_summary": core_issue_summary,
        "contradiction_map": contradiction_map,
        "failure_response_summary": failure_response_summary,
        "success_condition_summary": success_condition_summary,
        "spec_signal_summary": [
            {"signal_type": signal_type, "count": count}
            for signal_type, count in spec_type_counts.most_common()
        ],
        "spec_consumption_signals": spec_signals,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "review_id", "asin", "brand", "product_name", "listing_title", "rating", "date", "title", "body",
        "evidence_status", "information_type", "person", "moment", "environment",
        "constraint", "action", "main_scene", "main_task", "task_outcome", "result",
        "consequence", "alternative_action", "signal_polarity", "failure_stage",
        "primary_issue", "secondary_issues", "observed_mechanism", "root_cause_chain",
        "root_cause_confidence", "value_driver", "spec_consumption_signal",
        "evidence_quote", "validation_notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            item = dict(row)
            item["secondary_issues"] = json.dumps(item.get("secondary_issues") or [], ensure_ascii=False)
            item["validation_notes"] = json.dumps(item.get("validation_notes") or [], ensure_ascii=False)
            writer.writerow({field: item.get(field, "") for field in fields})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--mode", choices=("priority", "all", "seed-only"), default="priority")
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 25:
        raise ValueError("batch-size must be between 1 and 25")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_dir = output_dir / "competitor_voc_checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    reviews = load_reviews(Path(args.csv))
    listing_titles = load_listing_titles(output_dir)
    for row in reviews:
        row["listing_title"] = listing_titles.get(row["asin"], "")
    if args.limit:
        reviews = reviews[:args.limit]
    if args.mode == "all":
        extraction_reviews = reviews
    elif args.mode == "priority":
        extraction_reviews = [row for row in reviews if needs_priority_pass(row)]
    else:
        extraction_reviews = []
    cached_results = load_cached_results(checkpoint_dir)
    extraction_reviews = [row for row in extraction_reviews if row["review_id"] not in cached_results]
    batches = [
        extraction_reviews[index:index + args.batch_size]
        for index in range(0, len(extraction_reviews), args.batch_size)
    ]
    logging.getLogger("src.review_analyzer").setLevel(logging.WARNING)
    print(
        f"[VOC] reviews={len(reviews)} extraction_reviews={len(extraction_reviews)} "
        f"cached_reviews={len(cached_results)} "
        f"mode={args.mode} batches={len(batches)} workers={args.workers}",
        flush=True,
    )
    results_by_batch = {}
    if batches:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(process_batch, index, batch, checkpoint_dir): index
                for index, batch in enumerate(batches)
            }
            completed = 0
            for future in as_completed(futures):
                batch_index, results = future.result()
                results_by_batch[batch_index] = results
                completed += 1
                print(f"[VOC] completed {completed}/{len(batches)} batch={batch_index + 1}", flush=True)
    extracted = dict(cached_results)
    for index in range(len(batches)):
        for item in results_by_batch[index]:
            extracted[item["review_id"]] = item
    ledger = [extracted_or_seed(row, extracted) for row in reviews]
    for item, row in zip(ledger, reviews):
        item["listing_title"] = row.get("listing_title", "")
    (output_dir / "competitor_voc_ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(output_dir / "competitor_voc_ledger.csv", ledger)
    summary = build_summary(ledger)
    (output_dir / "competitor_voc_deep_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"ledger_rows": len(ledger), "coverage": summary["coverage"]}, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()

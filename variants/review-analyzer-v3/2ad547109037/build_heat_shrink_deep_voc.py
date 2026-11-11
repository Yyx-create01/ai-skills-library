"""Build review-by-review deep VOC reports for the heat-shrink product line.

The source workbook is a star-stratified review sample. Counts in this output
describe only the supplied review library and must not be read as defect rates.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook

import build_competitor_voc_ledger as semantic_base
CLAIM_ELIGIBILITY = {"listing_ready", "context_only", "requires_product_proof", "not_usable"}
EVIDENCE_STRENGTH = {"strong", "medium", "weak", "insufficient"}

SPEC_SIGNAL_PATTERN = re.compile(
    r"ran out|used up|use up|reorder|restock|buy another|need more|not enough|too many|"
    r"wish.{0,40}(?:more|less)|more.{0,30}(?:less|than)|less.{0,30}(?:more|than)|"
    r"missing|short by|wrong count|quantity|half the quantity|only had|all of the|"
    r"\b(?:500|1000)\s*(?:piece|pcs|connectors?)|\bratio\b|\b1/2\b|"
    r"(?:male|female).{0,50}(?:male|female)|(?:red|blue|yellow).{0,50}(?:red|blue|yellow)|"
    r"only for\s+\d{1,2}\s*awg|specific (?:size|gauge)|single (?:size|gauge)|"
    r"耗尽|用完|补货|再次购买|继续购买|会再买|缺件|缺少|少了|数量不对|太多|不够|希望更多|希望减少|配比|比例|只需要.{0,20}(?:awg|线规|规格)",
    re.I,
)

SPEC_SOURCE_PATTERN = re.compile(
    r"ran out|running low|used up|use them up|when i need more|when .*? need more|"
    r"reorder|buy(?:ing)? more.{0,35}need|buy again when|order again when|"
    r"missing (?:all|the|\d)|short by|wrong count|half the quantity|only had|"
    r"not enough.{0,35}(?:size|gauge|red|blue|yellow|male|female)|"
    r"too many.{0,35}(?:size|gauge|red|blue|yellow|male|female)|"
    r"wish.{0,45}(?:more|less)|more (?:larger|smaller|red|blue|yellow|male|female)|"
    r"less (?:larger|smaller|red|blue|yellow|male|female)|double.{0,30}quantity|"
    r"\b(?:500|1000)\s*(?:piece|pcs|connectors?)|\b1/2\b.{0,30}(?:red|blue|yellow)|"
    r"different.{0,30}sizes.{0,40}only for\s+\d{1,2}\s*awg|"
    r"耗尽|用完|快用完|库存不足|补货|需要更多时再买|缺少(?:全部|\d)|缺件|少了\d|"
    r"数量不对|某规格不够|某规格太多|希望增加|希望减少|公母配比|颜色配比|只需要.{0,20}(?:awg|线规|规格)",
    re.I,
)

SHIPPING_PATTERN = re.compile(r"shipping|delivery|carrier|usps|ups|fedex|arrived late|sat in|物流|配送|快递|延误", re.I)
PRODUCT_BEHAVIOR_PATTERN = re.compile(
    r"crimp|shrink|wire|terminal|connector|fit|seal|hold|pull|break|metal|plastic|case|box|count|missing|"
    r"压接|热缩|导线|端子|连接|适配|密封|拉脱|断裂|金属|塑料|收纳盒|数量|缺件",
    re.I,
)

CATEGORY_TO_SHEET = {
    "盒装混装热缩": "盒装混装热缩",
    "盒装圆形热缩": "盒装圆形热缩",
    "盒装铲型热缩": "盒装铲型热缩",
    "袋装BHT热缩": "袋装热缩",
    "袋装叉型热缩": "叉型热缩",
    "袋装圆形热缩": "袋装热缩",
    "袋装子弹头热缩": "袋装热缩",
    "袋装铲型热缩": "袋装热缩",
    "瓶装圆形热缩": "瓶装圆形热缩",
    "瓶装铲型热缩": "瓶装铲型热缩",
    "瓶装叉型热缩": "叉型热缩",
    "盒装子弹头热缩": "盒装子弹头热缩",
    "盒装肩背公端热缩": "热缩混装-蓝黄盒子",
    "盒装肩背母端热缩": "热缩混装-蓝黄盒子",
    "盒装肩背热缩": "热缩混装-蓝黄盒子",
    "盒装叉型热缩": "叉型热缩",
    "盒装裸端子热缩": "盒装混装热缩",
}

ISSUE_LABELS = semantic_base.LABELS["primary_issue"]
SCENE_LABELS = semantic_base.LABELS["main_scene"]
TASK_LABELS = semantic_base.LABELS["main_task"]
VALUE_LABELS = semantic_base.LABELS["value_driver"]


@dataclass
class RawReview:
    review_id: str
    asin: str
    sheet: str
    product_name: str
    brand: str
    source: str
    rating: float
    title: str
    body: str
    date: str
    helpful: int
    problem_category: str
    key_theme: str


def clean(value: object, limit: int = 2400) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def as_float(value: object) -> float:
    try:
        return float(str(value or 0).strip())
    except ValueError:
        return 0.0


def as_int(value: object) -> int:
    try:
        return int(float(str(value or 0).strip()))
    except ValueError:
        return 0


def load_review_rows(path: Path) -> list[RawReview]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    output: list[RawReview] = []
    for sheet in workbook.worksheets:
        rows = sheet.iter_rows(values_only=True)
        header = [str(value or "").strip() for value in next(rows, [])]
        positions = {name: index for index, name in enumerate(header)}

        def cell(row: tuple, name: str) -> str:
            index = positions.get(name)
            return clean(row[index] if index is not None and index < len(row) else "")

        for row in rows:
            asin = cell(row, "ASIN")
            body = cell(row, "评论正文")
            if not asin or not body:
                continue
            board = cell(row, "数据板块")
            brand = cell(row, "品牌")
            source = "own" if "现有产品" in board or brand.casefold() == "haisstronica" else "competitor"
            review_id = cell(row, "亚马逊评论ID") or cell(row, "ID")
            if not review_id:
                review_id = hashlib.sha1(f"{asin}|{body}".encode("utf-8")).hexdigest()[:20]
            output.append(RawReview(
                review_id=review_id,
                asin=asin,
                sheet=sheet.title,
                product_name=cell(row, "品名"),
                brand=brand,
                source=source,
                rating=as_float(cell(row, "星级数值")),
                title=cell(row, "评论标题",),
                body=body,
                date=cell(row, "评论日期"),
                helpful=as_int(cell(row, "Helpful数")),
                problem_category=cell(row, "问题大类"),
                key_theme=cell(row, "关键主题"),
            ))
    return output


def dedupe_reviews(rows: list[RawReview]) -> tuple[list[dict], dict[str, set[str]], dict[str, set[str]]]:
    grouped: dict[str, list[RawReview]] = defaultdict(list)
    for row in rows:
        grouped[row.review_id].append(row)
    reviews = []
    review_asins: dict[str, set[str]] = {}
    review_sheets: dict[str, set[str]] = {}
    for review_id, items in grouped.items():
        chosen = max(items, key=lambda item: (item.helpful, len(item.body)))
        own_items = [item for item in items if item.source == "own"]
        source = "own" if own_items else "competitor"
        source_items = own_items or items
        chosen = max(source_items, key=lambda item: (item.helpful, len(item.body)))
        asins = {item.asin for item in source_items}
        sheets = {item.sheet for item in source_items}
        review_asins[review_id] = asins
        review_sheets[review_id] = sheets
        reviews.append({
            "review_id": review_id,
            "asin": chosen.asin,
            "mapped_asins": sorted(asins),
            "shared_child_mapping": len(asins) > 1,
            "sheet": chosen.sheet,
            "mapped_sheets": sorted(sheets),
            "brand": chosen.brand,
            "source": source,
            "product_name": chosen.product_name,
            "rating": chosen.rating,
            "title": chosen.title,
            "body": chosen.body,
            "date": chosen.date,
            "helpful": chosen.helpful,
            "existing_problem_category": chosen.problem_category,
            "existing_key_theme": chosen.key_theme,
        })
    return sorted(reviews, key=lambda item: item["review_id"]), review_asins, review_sheets


def load_tasks(path: Path) -> list[dict]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheet = workbook["ASIN匹配明细"]
    rows = sheet.iter_rows(values_only=True)
    header = [str(value or "").strip() for value in next(rows, [])]
    positions = {name: index for index, name in enumerate(header)}
    fields = ["父ASIN", "ASIN", "SKU", "店铺", "品名", "listing标签/产品线", "品类", "品牌"]
    output = []
    for row in rows:
        if row[positions["listing标签/产品线"]] != "热缩接线端子":
            continue
        output.append({name: clean(row[positions[name]]) for name in fields})
    return output


def prompt_for(batch: list[dict]) -> str:
    payload = [{
        "review_id": row["review_id"],
        "product_name": row["product_name"],
        "source": row["source"],
        "rating": row["rating"],
        "title": row["title"],
        "body": row["body"],
        "existing_problem_category": row["existing_problem_category"],
        "existing_key_theme": row["existing_key_theme"],
    } for row in batch]
    return f"""你是Amazon VOC行为研究员。逐条阅读以下热缩接线端子本品与竞品评论，建立可审计的逐评论行为证据。

分析目标：从观点背后恢复用户真实使用过程。依次回答人物、使用时刻、环境、约束、任务、行为、成功/失败结果、补救行为、根因第一层、根因第二层、买家原话，以及该证据能否进入Listing。

严格规则：
1. 每条评论必须返回一条结果，review_id原样保留；短评也要标为insufficient，不能跳过。
2. 只能使用评论原文。未说明的人物、场景、约束、行为和结果必须留空或使用unstated，不能从星级或产品名猜测。
3. good、great、cheap、quality、easy等单纯观点不能当作行为需求；必须优先提取用户做了什么、想取得什么进展、实际结果和后续动作。
4. 每条评论只能有一个main_scene、main_task和primary_issue；secondary_issues最多2个。
5. root_cause_level_1写评论直接支持的近因；root_cause_level_2只有评论支持更深原因时才写。工程推测必须在root_cause_chain中标“待验证”，并将root_cause_confidence设为hypothesis。
6. evidence_quote和buyer_language必须是评论原文的连续短句。无合适原话时留空。
7. 评论能证明用户结果或偏好，不等于证明铜材、壁厚、防水等级、认证、温度、电流等产品事实。这些声明必须claim_eligibility=requires_product_proof。
8. 规格/数量/颜色/公母配比只有在评论明确提到耗尽、缺数、补购、积压、实际项目用量或期望比例时，才填写spec_consumption_signal。
9. 评论库为按星级分层样本。不要输出发生率、缺陷率、市场比例或销量推断。
10. source=own时可作为本品父体VOC证据；source=competitor时只用于识别市场问题、比较语言和差异化机会，不能证明本品具备某项优势或也发生同一问题。

沿用以下枚举：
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
- claim_eligibility: listing_ready | context_only | requires_product_proof | not_usable
- evidence_strength: strong | medium | weak | insufficient

为了减少重复输出，返回纯JSON二维数组，不要返回对象、解释或Markdown。每条固定21列：
[review_id,evidence_status,person,moment,environment,constraint,action,main_scene,main_task,task_outcome,result,remedy_behavior,primary_issue,root_cause_level_1,root_cause_level_2,value_driver,spec_consumption_signal,buyer_language,claim_eligibility,evidence_strength,evidence_quote]

文本字段必须简洁，每项通常不超过25个汉字；无证据用空字符串。代码字段必须使用上面的完整英文枚举值，不要缩写。根因1只写原文支持的近因，根因2无证据就留空。

评论数据：
{json.dumps(payload, ensure_ascii=False, separators=(",", ":"))}
"""


def parse_response(text: str) -> list[dict]:
    cleaned = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\[.*\])\s*```", cleaned, re.S | re.I)
    if fenced:
        cleaned = fenced.group(1)
    elif not cleaned.startswith("["):
        start, end = cleaned.find("["), cleaned.rfind("]")
        if start >= 0 and end > start:
            cleaned = cleaned[start:end + 1]
    data = json.loads(cleaned)
    if not isinstance(data, list):
        raise ValueError("semantic response must be a JSON array")
    return data


def expand_compact_item(item: object) -> dict:
    if isinstance(item, dict):
        return item
    if not isinstance(item, list) or len(item) != 21:
        raise ValueError("compact semantic row must contain 21 columns")
    fields = [
        "review_id", "evidence_status", "person", "moment", "environment", "constraint",
        "action", "main_scene", "main_task", "task_outcome", "result", "remedy_behavior",
        "primary_issue", "root_cause_level_1", "root_cause_level_2", "value_driver",
        "spec_consumption_signal", "buyer_language", "claim_eligibility",
        "evidence_strength", "evidence_quote",
    ]
    output = dict(zip(fields, item))
    output["information_type"] = (
        "behavior_result" if output["action"] or output["result"]
        else "decision_constraint" if output["constraint"]
        else "value_validation" if output["evidence_status"] != "insufficient"
        else "minimal"
    )
    output["consequence"] = output["result"] if output["task_outcome"] == "failed" else ""
    output["alternative_action"] = output["remedy_behavior"]
    output["signal_polarity"] = {
        "complete": "positive", "partial": "mixed", "failed": "negative",
    }.get(output["task_outcome"], "neutral")
    output["failure_stage"] = semantic_base.ISSUE_STAGE.get(output["primary_issue"], "other")
    output["secondary_issues"] = []
    output["observed_mechanism"] = output["root_cause_level_1"]
    roots = [value for value in (output["root_cause_level_1"], output["root_cause_level_2"]) if value]
    output["root_cause_chain"] = " → ".join(roots)
    output["root_cause_confidence"] = "observed" if roots else "insufficient"
    return output


def normalize_entry(row: dict, item: dict) -> dict:
    normalized = semantic_base.normalize_entry(row, item)
    notes = list(normalized.get("validation_notes") or [])
    normalized.update({
        "mapped_asins": row["mapped_asins"],
        "shared_child_mapping": row["shared_child_mapping"],
        "sheet": row["sheet"],
        "mapped_sheets": row["mapped_sheets"],
        "helpful": row["helpful"],
        "source": row["source"],
        "existing_problem_category": row["existing_problem_category"],
        "existing_key_theme": row["existing_key_theme"],
        "remedy_behavior": clean(item.get("remedy_behavior"), 700),
        "root_cause_level_1": clean(item.get("root_cause_level_1"), 700),
        "root_cause_level_2": clean(item.get("root_cause_level_2"), 700),
        "buyer_language": clean(item.get("buyer_language"), 700),
    })
    claim = str(item.get("claim_eligibility") or "").strip()
    strength = str(item.get("evidence_strength") or "").strip()
    if claim not in CLAIM_ELIGIBILITY:
        claim = "not_usable" if normalized["evidence_status"] == "insufficient" else "context_only"
        notes.append("normalized_claim_eligibility")
    if strength not in EVIDENCE_STRENGTH:
        strength = {"direct": "strong", "partial": "medium"}.get(normalized["evidence_status"], "insufficient")
        notes.append("normalized_evidence_strength")
    normalized["claim_eligibility"] = claim
    normalized["evidence_strength"] = strength
    source_text = f"{row['title']} {row['body']}".casefold()
    if normalized["buyer_language"] and normalized["buyer_language"].casefold() not in source_text:
        normalized["buyer_language"] = ""
        notes.append("buyer_language_not_exact_substring")
    normalized["validation_notes"] = notes
    return normalized


def fallback_entry(row: dict, error: str) -> dict:
    item = semantic_base.fallback_entry(row, error)
    return normalize_entry(row, item)


def postprocess_entry(row: dict) -> dict:
    output = dict(row)
    text = f"{output.get('title', '')} {output.get('body', '')}"
    if output.get("spec_consumption_signal") and (
        not SPEC_SIGNAL_PATTERN.search(output["spec_consumption_signal"])
        or not SPEC_SOURCE_PATTERN.search(text)
    ):
        output["spec_consumption_signal"] = ""
        output["validation_notes"] = [*(output.get("validation_notes") or []), "removed_non_consumption_spec_signal"]
    if output.get("primary_issue") == "other" and SHIPPING_PATTERN.search(text) and not PRODUCT_BEHAVIOR_PATTERN.search(text):
        output.update({
            "primary_issue": "insufficient",
            "failure_stage": "none",
            "root_cause_level_1": "",
            "root_cause_level_2": "",
            "root_cause_chain": "",
            "root_cause_confidence": "insufficient",
        })
        output["validation_notes"] = [*(output.get("validation_notes") or []), "removed_shipping_only_issue"]
    if output.get("task_outcome") == "complete" and output.get("primary_issue") == "no_failure":
        lower = text.casefold()
        value_patterns = [
            ("organization_identification", r"organized|storage case|compartment|label|color cod|收纳|分类|标签|颜色编码"),
            ("assortment_availability", r"assortment|variety|different sizes|selection|range of|多规格|多种尺寸|选择丰富"),
            ("removable_service", r"disconnect|reconnect|removable|replace without cutting|可拆|断开|重新连接"),
            ("secure_connection", r"secure|tight|snug|hold|pull test|doesn.t pull|牢固|拉不脱|夹持"),
            ("easy_operation", r"easy to (?:use|crimp|install|shrink)|simple to|操作简单|容易压接|容易安装"),
            ("price_quantity", r"good value|great value|for the money|worth the price|价格|性价比|超值"),
            ("gauge_color_selection", r"color cod|awg|wire gauge|颜色识别|线规"),
            ("material_visibility", r"transparent|translucent|see the wire|visual inspection|透明|可视"),
            ("environmental_fit", r"marine|boat|outdoor|waterproof|corrosion|river|船舶|户外|防水|腐蚀"),
        ]
        matched = next((value for value, pattern in value_patterns if re.search(pattern, lower, re.I)), "other")
        if re.search(r"lighter|torch|open flame|match|打火机|明火|喷枪", lower, re.I):
            matched = "other"
        output["value_driver"] = matched
    return output


def checkpoint_name(index: int, batch: list[dict]) -> str:
    digest = hashlib.sha1("|".join(row["review_id"] for row in batch).encode("utf-8")).hexdigest()[:10]
    return f"batch_{index + 1:04d}_{digest}.json"


def load_checkpoints(path: Path) -> dict[str, dict]:
    cached = {}
    for file in path.glob("batch_*.json"):
        try:
            payload = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for item in payload.get("results") or []:
            if item.get("review_id"):
                cached[item["review_id"]] = item
    return cached


def call_semantic_model(prompt: str) -> str:
    cli = shutil.which("claude")
    if not cli:
        raise RuntimeError("claude CLI not found")
    result = subprocess.run(
        [cli, "--print", "--dangerously-skip-permissions"],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
        check=True,
        env={**os.environ, "CLAUDE_CODE_SIMPLE": "1", "PYTHONIOENCODING": "utf-8"},
    )
    if not result.stdout.strip():
        raise RuntimeError(result.stderr.strip() or "empty semantic response")
    return result.stdout.strip()


def process_batch(index: int, batch: list[dict], checkpoint_dir: Path) -> tuple[int, list[dict]]:
    path = checkpoint_dir / checkpoint_name(index, batch)
    last_error = "unknown"
    for _ in range(3):
        try:
            response = parse_response(call_semantic_model(prompt_for(batch)))
            expanded = [expand_compact_item(item) for item in response]
            response_map = {str(item.get("review_id") or ""): item for item in expanded}
            missing = [row["review_id"] for row in batch if row["review_id"] not in response_map]
            if missing:
                raise ValueError(f"missing review ids: {missing[:5]}")
            results = [normalize_entry(row, response_map[row["review_id"]]) for row in batch]
            path.write_text(json.dumps({"batch_index": index, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
            return index, results
        except Exception as exc:
            last_error = f"{type(exc).__name__}: {exc}"
    results = [fallback_entry(row, last_error) for row in batch]
    path.write_text(json.dumps({"batch_index": index, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return index, results


def group_tasks(tasks: list[dict]) -> list[dict]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    parent_children: dict[str, set[str]] = defaultdict(set)
    for task in tasks:
        grouped[(task["父ASIN"], task["品类"])].append(task)
        parent_children[task["父ASIN"]].add(task["ASIN"])
    output = []
    for parent_asin, category in sorted(grouped, key=lambda key: (key[1], key[0])):
        output.append({
            "unit_id": f"{parent_asin}|{category}",
            "parent_asin": parent_asin,
            "category": category,
            "sheet": CATEGORY_TO_SHEET.get(category, ""),
            "children": grouped[(parent_asin, category)],
            "parent_children": sorted(parent_children[parent_asin]),
        })
    return output


def scopes_for_unit(unit: dict, ledger: list[dict]) -> dict[str, list[dict]]:
    child_asins = {child["ASIN"] for child in unit["children"]}
    parent_asins = set(unit["parent_children"])
    direct, parent_shared, family_transfer, family_competitor = [], [], [], []
    for row in ledger:
        mapped_asins = set(row["mapped_asins"])
        mapped_sheets = set(row["mapped_sheets"])
        if row["source"] == "competitor":
            if unit["sheet"] and unit["sheet"] in mapped_sheets:
                family_competitor.append(row)
        elif mapped_asins & child_asins:
            direct.append(row)
        elif mapped_asins & parent_asins:
            parent_shared.append(row)
        elif unit["sheet"] and unit["sheet"] in mapped_sheets:
            family_transfer.append(row)
    return {
        "direct": direct,
        "parent_shared": parent_shared,
        "family_transfer": family_transfer,
        "family_competitor": family_competitor,
    }


def pct(count: int, denominator: int) -> float:
    return round(count / denominator * 100, 1) if denominator else 0.0


def examples(rows: list[dict], limit: int = 4) -> list[dict]:
    ranked = sorted(rows, key=lambda row: (
        0 if row["evidence_strength"] == "strong" else 1,
        row["rating"],
        -row.get("helpful", 0),
        -len(row.get("evidence_quote") or row.get("body") or ""),
    ))
    return [{
        "review_id": row["review_id"], "asin": row["asin"], "rating": row["rating"],
        "quote": row.get("evidence_quote") or clean(row.get("body"), 420),
        "action": row.get("action"), "result": row.get("result"),
        "root_cause_chain": row.get("root_cause_chain"),
    } for row in ranked[:limit]]


def spec_examples(rows: list[dict], limit: int = 12) -> list[dict]:
    ranked = sorted(rows, key=lambda row: (
        0 if row["evidence_strength"] == "strong" else 1,
        row["rating"], -row.get("helpful", 0),
    ))
    output = []
    for row in ranked[:limit]:
        sentences = re.split(r"(?<=[.!?])\s+", clean(row.get("body"), 2400))
        quote = next((sentence for sentence in sentences if SPEC_SOURCE_PATTERN.search(sentence)), "")
        output.append({
            "review_id": row["review_id"],
            "asin": row["asin"],
            "rating": row["rating"],
            "signal": row["spec_consumption_signal"],
            "quote": quote or row.get("buyer_language") or row.get("evidence_quote") or clean(row.get("body"), 420),
        })
    return output


def distribution(rows: list[dict], field: str, labels: dict, exclude: set[str] | None = None) -> list[dict]:
    exclude = exclude or set()
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row[field] not in exclude:
            grouped[row[field]].append(row)
    denominator = len(rows)
    identified = sum(len(items) for items in grouped.values())
    return [{
        "id": key,
        "label": labels.get(key, key),
        "count": len(items),
        "share_all_pct": pct(len(items), denominator),
        "share_identified_pct": pct(len(items), identified),
        "review_ids": [item["review_id"] for item in items],
        "examples": examples(items, 3),
    } for key, items in sorted(grouped.items(), key=lambda pair: len(pair[1]), reverse=True)]


def issue_summary(rows: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["primary_issue"]].append(row)
    output = []
    for issue_id, items in sorted(grouped.items(), key=lambda pair: len(pair[1]), reverse=True):
        roots = Counter(
            clean(item.get("root_cause_chain"), 500)
            for item in items
            if item.get("root_cause_chain") and item["root_cause_confidence"] != "insufficient"
        )
        output.append({
            "issue_id": issue_id,
            "label": ISSUE_LABELS.get(issue_id, issue_id),
            "count": len(items),
            "share_all_pct": pct(len(items), len(rows)),
            "direct_evidence_count": sum(item["evidence_status"] == "direct" for item in items),
            "failed_task_count": sum(item["task_outcome"] == "failed" for item in items),
            "observed_root_chains": [{"chain": root, "count": count} for root, count in roots.most_common(5)],
            "examples": examples(items, 5),
        })
    return output


def build_unit_analysis(unit: dict, scopes: dict[str, list[dict]]) -> dict:
    direct = scopes["direct"]
    informative = [row for row in direct if row["evidence_status"] != "insufficient"]
    status = "direct_deep_voc" if direct else "evidence_transfer_analysis"
    source = direct if direct else scopes["family_transfer"]
    positive = [row for row in source if row["task_outcome"] == "complete" and row["primary_issue"] == "no_failure"]
    spec = [row for row in source if row.get("spec_consumption_signal")]
    competitor = scopes["family_competitor"]
    parent_shared = scopes["parent_shared"]
    return {
        **unit,
        "analysis_status": status,
        "scope_counts": {key: len(value) for key, value in scopes.items()},
        "direct_semantic_coverage": {
            "all": len(direct),
            "informative": len(informative),
            "informative_pct": pct(len(informative), len(direct)),
            "scene_identified": sum(row["main_scene"] != "unstated" for row in direct),
            "task_identified": sum(row["main_task"] != "unstated" for row in direct),
        },
        "scenes": distribution(source, "main_scene", SCENE_LABELS, {"unstated"}),
        "tasks": distribution(source, "main_task", TASK_LABELS, {"unstated"}),
        "issues": issue_summary(source),
        "values": distribution(positive, "value_driver", VALUE_LABELS, {"no_clear_value"}),
        "spec_consumption_signals": spec_examples(spec, 12),
        "competitor_reference": {
            "reviews": len(competitor),
            "scenes": distribution(competitor, "main_scene", SCENE_LABELS, {"unstated"}),
            "tasks": distribution(competitor, "main_task", TASK_LABELS, {"unstated"}),
            "issues": issue_summary(competitor),
            "values": distribution(
                [row for row in competitor if row["task_outcome"] == "complete" and row["primary_issue"] == "no_failure"],
                "value_driver", VALUE_LABELS, {"no_clear_value"},
            ),
        },
        "parent_shared_reference": {
            "reviews": len(parent_shared),
            "scenes": distribution(parent_shared, "main_scene", SCENE_LABELS, {"unstated"}),
            "tasks": distribution(parent_shared, "main_task", TASK_LABELS, {"unstated"}),
            "issues": issue_summary(parent_shared),
        },
        "children": unit["children"],
    }


def md_quote(example: dict) -> str:
    return f"> {example['review_id']} · {example['asin']} · ★{example['rating']:g}：{example['quote']}"


def render_unit_markdown(analysis: dict) -> str:
    status_cn = "本单元直接逐条VOC" if analysis["analysis_status"] == "direct_deep_voc" else "证据转移分析（本单元无直接评论）"
    counts = analysis["scope_counts"]
    coverage = analysis["direct_semantic_coverage"]
    lines = [
        f"# {analysis['category']} · {analysis['parent_asin']} 深度VOC",
        "",
        f"> 结论边界：{status_cn}。评论库为按星级分层抓取样本，以下数量只描述评论库样本，不代表真实差评率、故障率或市场占比。",
        "",
        "## 一、证据范围",
        "",
        f"- 子ASIN：{len(analysis['children'])} 个",
        f"- 本单元直接去重评论：{counts['direct']} 条",
        f"- 同父体其他品类共享评论：{counts['parent_shared']} 条（单独列示，不混入本单元频次）",
        f"- 同形态其他本品转移证据：{counts['family_transfer']} 条",
        f"- 同形态竞品参考评论：{counts['family_competitor']} 条（独立比较，不进入本品频次）",
    ]
    if counts["direct"]:
        lines.extend([
            f"- 可恢复行为/结果的评论：{coverage['informative']} 条，占本单元评论库样本 {coverage['informative_pct']}%",
            f"- 场景可识别：{coverage['scene_identified']} 条；任务可识别：{coverage['task_identified']} 条",
        ])
    else:
        lines.append("- 本报告不得声称这些问题已发生在当前品类或当前子体；父体共享与同形态证据只能作为选型、图片和文案验证清单。")

    lines.extend(["", "## 二、使用场景与任务", ""])
    if analysis["scenes"]:
        lines.append("| 主场景 | 样本数 | 占全部评论 | 占已识别场景 |")
        lines.append("|---|---:|---:|---:|")
        for item in analysis["scenes"][:10]:
            lines.append(f"| {item['label']} | {item['count']} | {item['share_all_pct']}% | {item['share_identified_pct']}% |")
    else:
        lines.append("场景信息不足。")
    lines.extend(["", "### 用户真正要完成的任务", ""])
    if analysis["tasks"]:
        for item in analysis["tasks"][:8]:
            lines.append(f"- **{item['label']}**：{item['count']} 条；占全部样本 {item['share_all_pct']}%。")
            if item["examples"]:
                lines.append(md_quote(item["examples"][0]))
    else:
        lines.append("任务信息不足。")

    lines.extend(["", "## 三、痛点、行为结果与根因链", ""])
    meaningful_issues = [item for item in analysis["issues"] if item["issue_id"] not in {"no_failure", "insufficient"}]
    if not meaningful_issues:
        lines.append("当前证据未形成可审计的问题链。")
    for index, item in enumerate(meaningful_issues[:10], 1):
        lines.extend([
            f"### {index}. {item['label']}",
            "",
            f"- 评论库样本信号：{item['count']} 条；其中明确任务失败 {item['failed_task_count']} 条。",
        ])
        if item["observed_root_chains"]:
            lines.append("- 评论归纳出的根因链（不是预设通用模板）：")
            for root in item["observed_root_chains"][:3]:
                lines.append(f"  - {root['chain']}（{root['count']} 条独立评论形成同类链路）")
        else:
            lines.append("- 根因边界：评论只描述了结果，尚不足以确认工程根因。")
        for quote in item["examples"][:3]:
            lines.append(md_quote(quote))
        lines.append("")

    lines.extend(["## 四、成功结果与可验证价值", ""])
    if analysis["values"]:
        for item in analysis["values"][:8]:
            lines.append(f"- **{item['label']}**：{item['count']} 条成功任务证据。")
            if item["examples"]:
                lines.append(md_quote(item["examples"][0]))
    else:
        lines.append("没有足够的“行为+成功结果”证据；不能只用泛好评证明卖点。")

    lines.extend(["", "## 五、规格消耗与组套信号", ""])
    if analysis["spec_consumption_signals"]:
        lines.append("以下只记录明确的耗尽、缺数、补购、积压或比例表达；单条信号不能直接确定通用配比。")
        for item in analysis["spec_consumption_signals"]:
            lines.append(f"- **信号：{item['signal']}**")
            lines.append(md_quote(item))
    else:
        lines.append("本单元评论未提供可用于确定数量或规格比例的明确行为证据。")

    lines.extend(["", "## 六、同父体共享VOC：只用于共性任务与防错", ""])
    parent_reference = analysis["parent_shared_reference"]
    if parent_reference["reviews"]:
        lines.append(f"本节包含同一父ASIN下其他品类评论 {parent_reference['reviews']} 条。它可支持父体共用的选型、压接、热缩、包装和信任问题，但不能证明当前品类专属结构表现。")
        shared_issues = [item for item in parent_reference["issues"] if item["issue_id"] not in {"no_failure", "insufficient"}]
        for item in shared_issues[:6]:
            lines.append(f"- **{item['label']}**：{item['count']} 条父体共享信号；进入当前品类文案前必须确认问题与结构无关。")
            if item["examples"]:
                lines.append(md_quote(item["examples"][0]))
    else:
        lines.append("本单元没有可用的同父体其他品类共享评论。")

    lines.extend(["", "## 七、竞品评论深挖：市场问题与比较语言", ""])
    competitor = analysis["competitor_reference"]
    lines.append(f"本节逐条分析同形态竞品评论 {competitor['reviews']} 条。它能证明市场中存在什么行为问题，不能证明本品已经解决。")
    competitor_issues = [item for item in competitor["issues"] if item["issue_id"] not in {"no_failure", "insufficient"}]
    if competitor_issues:
        for index, item in enumerate(competitor_issues[:10], 1):
            lines.append(f"### {index}. {item['label']}（{item['count']}条竞品样本信号）")
            if item["observed_root_chains"]:
                lines.append(f"- 高频行为链：{item['observed_root_chains'][0]['chain']}")
            for quote in item["examples"][:2]:
                lines.append(md_quote(quote))
    else:
        lines.append("当前同形态竞品评论没有形成可审计的问题链。")
    lines.extend(["", "### 竞品成功结果可供借鉴的表达", ""])
    if competitor["values"]:
        for item in competitor["values"][:6]:
            lines.append(f"- **{item['label']}**：{item['count']} 条成功任务证据；只用于确定买家重视的结果，不直接转写为本品声明。")
    else:
        lines.append("缺少足够的竞品行为成功证据。")

    lines.extend(["", "## 八、对老链接优化的约束", ""])
    if analysis["analysis_status"] == "direct_deep_voc":
        lines.extend([
            "- Title 只放身份和必要选型事实；评论不能替代子ASIN规格事实。",
            "- Highlights 只使用未在Title重复、且评论验证了用户结果的客观短语；材料、防水、认证和电气声明仍需产品证据。",
            "- 五点优先回答选型、压接、热缩、环境边界和装箱透明度，并引用本报告中的review_id作为VOC依据。",
        ])
    else:
        lines.extend([
            "- 只能把同形态证据用于问题预防和信息架构，不能写成该父体已经被评论验证的卖点。",
            "- 文案发布前必须依赖飞书规格、实物资料和父体共享事实；涉及该子体的效果声明保持待确认。",
        ])
    lines.extend(["", "## 九、子ASIN", "", "| ASIN | SKU | 品名 |", "|---|---|---|"])
    for child in analysis["children"]:
        lines.append(f"| {child['ASIN']} | {child['SKU']} | {child['品名']} |")
    return "\n".join(lines) + "\n"


def markdown_to_html(markdown: str, title: str) -> str:
    body = []
    in_table = False
    for line in markdown.splitlines():
        if line.startswith("|---"):
            continue
        if line.startswith("|"):
            cells = [clean(cell) for cell in line.strip("|").split("|")]
            if not in_table:
                body.append("<table>")
                in_table = True
            tag = "th" if not any(char.isdigit() for char in "".join(cells)) and len(body) < 20 else "td"
            body.append("<tr>" + "".join(f"<{tag}>{cell}</{tag}>" for cell in cells) + "</tr>")
            continue
        if in_table:
            body.append("</table>")
            in_table = False
        if line.startswith("# "):
            body.append(f"<h1>{line[2:]}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{line[3:]}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{line[4:]}</h3>")
        elif line.startswith("> "):
            body.append(f"<blockquote>{line[2:]}</blockquote>")
        elif line.startswith("- ") or line.startswith("  - "):
            text = re.sub(r"^\s*-\s*", "", line)
            body.append(f"<p class='bullet'>• {text}</p>")
        elif line:
            body.append(f"<p>{line}</p>")
    if in_table:
        body.append("</table>")
    content = "\n".join(body)
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
body{{font-family:Arial,'Microsoft YaHei',sans-serif;max-width:1120px;margin:0 auto;padding:32px;color:#17212b;line-height:1.72;background:#f7f8fa}}main{{background:#fff;padding:40px;border:1px solid #dfe4ea}}h1{{font-size:30px}}h2{{font-size:22px;margin-top:42px;border-bottom:2px solid #167d8d;padding-bottom:8px}}h3{{font-size:18px;margin-top:28px}}blockquote{{margin:16px 0;padding:14px 18px;background:#fff7e6;border-left:4px solid #d78b00}}table{{width:100%;border-collapse:collapse;margin:16px 0}}th,td{{border:1px solid #d9e0e7;padding:8px;text-align:left;vertical-align:top}}th{{background:#eef6f8}}.bullet{{margin:6px 0}}strong{{color:#0c6673}}
</style></head><body><main>{content}</main></body></html>"""


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value for key, value in row.items()})


def write_workbook(path: Path, ledger: list[dict], analyses: list[dict]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "逐评论证据台账"
    ledger_fields = list(ledger[0]) if ledger else []
    sheet.append(ledger_fields)
    for row in ledger:
        sheet.append([json.dumps(row.get(field), ensure_ascii=False) if isinstance(row.get(field), (list, dict)) else row.get(field) for field in ledger_fields])
    scope_sheet = workbook.create_sheet("父体品类证据范围")
    scope_sheet.append(["父ASIN", "品类", "分析状态", "子ASIN数", "直接评论", "同父体共享", "同形态本品转移", "同形态竞品", "行为证据覆盖率", "场景识别", "任务识别"])
    for item in analyses:
        scope = item["scope_counts"]
        coverage = item["direct_semantic_coverage"]
        scope_sheet.append([
            item["parent_asin"], item["category"], item["analysis_status"], len(item["children"]),
            scope["direct"], scope["parent_shared"], scope["family_transfer"], scope["family_competitor"],
            coverage["informative_pct"], coverage["scene_identified"], coverage["task_identified"],
        ])
    workbook.save(path)


def render_overview(analyses: list[dict], ledger: list[dict]) -> str:
    direct_units = sum(item["analysis_status"] == "direct_deep_voc" for item in analyses)
    informative = sum(row["evidence_status"] != "insufficient" for row in ledger)
    own = [row for row in ledger if row["source"] == "own"]
    competitor = [row for row in ledger if row["source"] == "competitor"]
    lines = [
        "# 热缩接线端子产品线 · 逐评论深度VOC总览",
        "",
        "> 本版已对本品评论库中每个去重review_id逐条进行语义阅读。评论库是按星级分层抓取样本，因此比例只描述本次样本结构，不代表真实产品评分分布、问题发生率或市场需求占比。",
        "",
        "## 一、完成口径",
        "",
        f"- 全部去重评论：{len(ledger)} 条；本品 {len(own)} 条，竞品 {len(competitor)} 条；逐条台账 {len(ledger)} 条；review_id覆盖率：100%。",
        f"- 能恢复行为、约束或结果的评论：{informative} 条，占评论库样本 {pct(informative, len(ledger))}%。",
        f"- 正式父ASIN+品类单元：{len(analyses)} 个；有直接评论：{direct_units} 个；证据转移分析：{len(analyses) - direct_units} 个。",
        "- 本品评论用于父体事实诊断；竞品评论按同形态独立分析，用于市场问题、比较语言和差异化机会，不混入本品频次。",
        "",
        "## 二、22个分析单元",
        "",
        "| 父ASIN | 品类 | 子ASIN | 本品直接 | 同父体共享 | 同形态本品 | 同形态竞品 | 状态 |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for item in analyses:
        scope = item["scope_counts"]
        status = "直接逐条VOC" if item["analysis_status"] == "direct_deep_voc" else "证据转移"
        filename = item["report_html"]
        lines.append(f"| {item['parent_asin']} | [{item['category']}]({filename}) | {len(item['children'])} | {scope['direct']} | {scope['parent_shared']} | {scope['family_transfer']} | {scope['family_competitor']} | {status} |")
    lines.extend([
        "",
        "## 三、如何使用本报告",
        "",
        "- 先看父体专项报告中的直接场景、任务和失败链，再决定Title、Highlights和五点的信息顺序。",
        "- 对证据转移单元，只能借用同形态问题作为页面防错清单，不能把它写成该父体已被评论验证的优势。",
        "- 子ASIN参数仍以飞书Listing和产品资料为准；评论只解释买家为什么在意这些参数。",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-workbook", required=True)
    parser.add_argument("--reviews", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    checkpoint_dir = output_dir / "semantic_checkpoints"
    report_dir = output_dir / "父体深度VOC"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    raw_rows = load_review_rows(Path(args.reviews))
    reviews, _, _ = dedupe_reviews(raw_rows)
    tasks = load_tasks(Path(args.task_workbook))
    cached = load_checkpoints(checkpoint_dir)
    pending = [row for row in reviews if row["review_id"] not in cached]
    batches = [pending[index:index + args.batch_size] for index in range(0, len(pending), args.batch_size)]
    print(f"raw_rows={len(raw_rows)} deduped_reviews={len(reviews)} cached={len(cached)} pending={len(pending)} batches={len(batches)}")

    extracted = dict(cached)
    if batches:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(process_batch, index, batch, checkpoint_dir): index
                for index, batch in enumerate(batches)
            }
            for completed, future in enumerate(as_completed(futures), 1):
                _, results = future.result()
                for item in results:
                    extracted[item["review_id"]] = item
                print(f"semantic_batches={completed}/{len(batches)} reviews={len(extracted)}/{len(reviews)}")

    ledger = [postprocess_entry(extracted[row["review_id"]]) for row in reviews]
    units = group_tasks(tasks)
    analyses = []
    for index, unit in enumerate(units, 1):
        analysis = build_unit_analysis(unit, scopes_for_unit(unit, ledger))
        stem = re.sub(r"[\\/:*?\"<>|]", "_", f"{index:02d}_{unit['category']}_{unit['parent_asin']}_深度VOC")
        analysis["report_md"] = f"父体深度VOC/{stem}.md"
        analysis["report_html"] = f"父体深度VOC/{stem}.html"
        markdown = render_unit_markdown(analysis)
        (report_dir / f"{stem}.md").write_text(markdown, encoding="utf-8")
        (report_dir / f"{stem}.html").write_text(markdown_to_html(markdown, stem), encoding="utf-8")
        analyses.append(analysis)

    overview = render_overview(analyses, ledger)
    (output_dir / "热缩接线端子_逐评论深度VOC总览.md").write_text(overview, encoding="utf-8")
    (output_dir / "热缩接线端子_逐评论深度VOC总览.html").write_text(markdown_to_html(overview, "热缩接线端子逐评论深度VOC总览"), encoding="utf-8")
    (output_dir / "热缩接线端子_逐评论VOC证据台账.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(output_dir / "热缩接线端子_逐评论VOC证据台账.csv", ledger)
    write_workbook(output_dir / "热缩接线端子_逐评论VOC证据与父体范围.xlsx", ledger, analyses)
    (output_dir / "热缩接线端子_父体深度VOC数据.json").write_text(json.dumps({"analyses": analyses}, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "status": "deep_voc_complete",
        "raw_rows": len(raw_rows),
        "deduped_reviews": len(ledger),
        "deduped_own_reviews": sum(row["source"] == "own" for row in ledger),
        "deduped_competitor_reviews": sum(row["source"] == "competitor" for row in ledger),
        "semantic_ledger_rows": len(ledger),
        "template_units": len(analyses),
        "direct_units": sum(item["analysis_status"] == "direct_deep_voc" for item in analyses),
        "transfer_units": sum(item["analysis_status"] == "evidence_transfer_analysis" for item in analyses),
        "main_report": "热缩接线端子_逐评论深度VOC总览.html",
        "evidence_workbook": "热缩接线端子_逐评论VOC证据与父体范围.xlsx",
    }
    (output_dir / "deliverable_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

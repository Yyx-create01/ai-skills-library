from copy import copy
from pathlib import Path
import shutil

from openpyxl import load_workbook


SOURCE = Path(
    r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\output"
    r"\热缩接线端子_Listing文案优化_20260724_Highlights逐父体确认版_圆形父体_HX1257确认"
    r"\热缩接线端子_Listing文案总表_Highlights逐父体确认版_HX1257确认.xlsx"
)
OUTPUT_DIR = Path(
    r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\output"
    r"\热缩接线端子_Listing文案优化_20260724_Highlights逐父体确认版_特殊SKU正式写入"
)
OUTPUT = OUTPUT_DIR / "热缩接线端子_Listing文案总表_Highlights逐父体确认版_特殊SKU正式写入.xlsx"


TARGETS = {
    "HX1541": {
        "asin": "B0B8HVYFXL",
        "category": "盒装肩背式",
        "highlight": (
            "3-Way Quick-Disconnect Branching, Main and Branch Leads at One Connection, "
            "Multi-Gauge Assortment, Piggyback Wire Connectors"
        ),
        "first_phrase": "3-Way Quick-Disconnect Branching",
        "first_type": "product_function_differentiator",
        "evidence_state": "product_function_differentiator|supported_category_sample",
        "basis": "本品结构与图片确认；同形态竞品Listing 0/11；父体VOC仅用于说明快拆维护价值",
        "classes": "differentiated_selling_point；specific_task；configuration_advantage；product_identity_phrase",
        "language_source": (
            "3-Way Quick-Disconnect Branching <- own US listing and product image；"
            "Main and Branch Leads at One Connection <- confirmed product structure；"
            "Multi-Gauge Assortment <- confirmed 22-10 AWG mixed contents；"
            "Piggyback Wire Connectors <- SellerSprite product-language phrase"
        ),
        "source_text": (
            "piggyback spade connectors easily split and connect 3 ways；"
            "main lead plus branch lead at one connection；"
            "AWG22-16 80PCS, AWG16-14 70PCS, AWG12-10 50PCS；"
            "piggyback wire connectors"
        ),
        "normalization": (
            "product function rewritten as standard US quick-disconnect terminology；"
            "connection geometry stated as an objective task phrase；"
            "contents compressed to Multi-Gauge Assortment；capitalization only"
        ),
        "us_status": (
            "source_anchored_us_product_phrase；standard_us_wiring_task_phrase；"
            "standard_us_assortment_phrase；seller_sprite_attested_product_phrase"
        ),
        "refs": (
            "own_matrix:B0B8HVYFXL；product_image:B0B8HVYFXL；"
            "voc_parent:B09N6P4XKR|盒装铲型热缩；keyword:piggyback wire connectors"
        ),
        "tail_status": "no_strict_incremental_traffic_term; product-identity phrase retained",
        "traffic": None,
        "traffic_rank": None,
        "traffic_evidence": "未作为严格流量词计入；Piggyback Wire Connectors仅作为卖家精灵验证的产品语言",
        "ss_rank": None,
        "ss_share": None,
        "ss_source": None,
        "confirmation_boundary": (
            "产品结构和200PCS多线规配比为本品事实；无子体直接评论，快拆维护价值继承铲型父体VOC；"
            "Piggyback Wire Connectors不记作严格ABA流量词"
        ),
    },
    "HX1540": {
        "asin": "B0B8HZ2R3D",
        "category": "瓶装肩背式",
        "highlight": (
            "3-Way Quick-Disconnect Branching, Main and Branch Leads at One Connection, "
            "12-10 AWG Refill, Piggyback Wire Connectors"
        ),
        "first_phrase": "3-Way Quick-Disconnect Branching",
        "first_type": "product_function_differentiator",
        "evidence_state": "product_function_differentiator|supported_category_sample",
        "basis": "产品方确认120PCS黄色瓶装肩背式；本品结构确认；同形态竞品Listing 0/7",
        "classes": "differentiated_selling_point；specific_task；configuration_advantage；product_identity_phrase",
        "language_source": (
            "3-Way Quick-Disconnect Branching <- own US listing and confirmed product structure；"
            "Main and Branch Leads at One Connection <- confirmed product structure；"
            "12-10 AWG Refill <- confirmed child specification and pack role；"
            "Piggyback Wire Connectors <- parent SellerSprite product-language phrase"
        ),
        "source_text": (
            "Easily split and connect 3 ways；main lead plus branch lead at one connection；"
            "120PCS Yellow 12-10 AWG bottle pack；piggyback wire connectors"
        ),
        "normalization": (
            "product function rewritten as standard US quick-disconnect terminology；"
            "connection geometry stated as an objective task phrase；"
            "child range plus refill role retained；capitalization only"
        ),
        "us_status": (
            "source_anchored_us_product_phrase；standard_us_wiring_task_phrase；"
            "standard_us_replenishment_phrase；seller_sprite_attested_product_phrase"
        ),
        "refs": (
            "product_owner_confirmation:HX1540；own_matrix:B0B8HZ2R3D；"
            "voc_parent:B09N6P4XKR|瓶装肩背式；keyword:piggyback wire connectors"
        ),
        "tail_status": "no_strict_incremental_traffic_term; product-identity phrase retained",
        "traffic": None,
        "traffic_rank": None,
        "traffic_evidence": "未作为严格流量词计入；Piggyback Wire Connectors仅作为父体卖家精灵验证的产品语言",
        "ss_rank": None,
        "ss_share": None,
        "ss_source": None,
        "confirmation_boundary": (
            "产品方确认HX1540为120PCS黄色12-10 AWG瓶装肩背式，不采用飞书冲突的普通公母铲型描述；"
            "无子体直接评论，任务价值为结构解释与父体VOC转移"
        ),
    },
    "HX1590": {
        "asin": "B0BMDQBQDV",
        "category": "盒装铲型热缩-蓝黄",
        "highlight": (
            "Reinforced Case, Removable Refillable Bins, Quick Disconnects for Frequent "
            "Connections, Keeps Sizes Sorted, Wire Connectors"
        ),
        "first_phrase": "Reinforced Case",
        "first_type": "package_structure_differentiator",
        "evidence_state": "package_structure_differentiator|supported_category_sample",
        "basis": "加固箱、可拆补充料盒和防串格为产品事实；同形态竞品Listing 0/11",
        "classes": (
            "differentiated_selling_point；differentiated_selling_point；specific_task；"
            "value_benefit；traffic_term"
        ),
        "language_source": (
            "Reinforced Case <- confirmed product fact and own US listing；"
            "Removable Refillable Bins <- confirmed product fact and own US listing；"
            "Quick Disconnects for Frequent Connections <- parent VOC and US review language；"
            "Keeps Sizes Sorted <- package structure benefit；"
            "Wire Connectors <- parent-family SellerSprite core traffic keyword"
        ),
        "source_text": (
            "reinforced blue-yellow toolbox；removable bins can be refilled and reused；"
            "connections that need to be disconnected from time to time；"
            "lid and bins keep sizes from mixing；wire connectors"
        ),
        "normalization": (
            "confirmed package facts normalized to standard US product phrases；"
            "review behavior compressed to a natural US task phrase；"
            "package outcome stated without comparative claim；capitalization only"
        ),
        "us_status": (
            "source_anchored_us_product_phrase；source_anchored_us_product_phrase；"
            "source_anchored_us_task_phrase；standard_us_benefit_phrase；"
            "real_us_search_query_frontend_readable"
        ),
        "refs": (
            "own_matrix:B0BMDQBQDV；product_owner_confirmation:blue-yellow case；"
            "voc_parent:B09N6P4XKR|盒装铲型热缩；"
            "keyword:wire connectors,source:parent_family_seller_sprite_pool"
        ),
        "tail_status": "retained_parent_family_verified_traffic_term",
        "traffic": "Wire Connectors",
        "traffic_rank": 7975,
        "traffic_evidence": "parent-family SellerSprite core traffic keyword",
        "ss_rank": 1,
        "ss_share": 1.045944,
        "ss_source": "B07RT4RSGJ, B09DXY9JTK, B0BMDQBQDV, B0D1JYN6TL, B0D1K6L6TL",
        "confirmation_boundary": (
            "加固箱、可拆补充料盒及防串格为本品事实；快拆任务继承盒装铲型父体VOC；"
            "Wire Connectors具有父体卖家精灵与ABA证据"
        ),
    },
}


def headers(ws):
    return {cell.value: cell.column for cell in ws[1] if cell.value is not None}


def copy_row_style(ws, source_row, target_row):
    for col in range(1, ws.max_column + 1):
        src = ws.cell(source_row, col)
        dst = ws.cell(target_row, col)
        if src.has_style:
            dst._style = copy(src._style)
        if src.number_format:
            dst.number_format = src.number_format
        if src.alignment:
            dst.alignment = copy(src.alignment)
        if src.protection:
            dst.protection = copy(src.protection)


def set_by_header(ws, row, values):
    h = headers(ws)
    for key, value in values.items():
        if key in h:
            ws.cell(row, h[key], value)


def update_children(wb):
    ws = wb["113个子ASIN最终文案"]
    h = headers(ws)
    changed = []
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku not in TARGETS:
            continue
        data = TARGETS[sku]
        highlight = data["highlight"]
        set_by_header(
            ws,
            row,
            {
                "Item Highlights": highlight,
                "Highlights字符": len(highlight),
                "ASIN首位差异卖点": data["first_phrase"],
                "首位卖点类型": data["first_type"],
                "首位卖点证据状态": data["evidence_state"],
                "首位卖点差异依据": data["basis"],
                "Highlights短语类别": data["classes"],
                "Highlights语言来源": data["language_source"],
                "Highlights来源原文": data["source_text"],
                "Highlights规范化": data["normalization"],
                "美国表达状态": data["us_status"],
                "Highlights证据引用": data["refs"],
                "关键词尾段状态": data["tail_status"],
                "待确认项": None,
                "规则警告": None,
                "Highlights前75字符": highlight[:75],
                "移动端优先校验": "PASS",
                "Highlights流量词": data["traffic"],
                "流量词ABA排名": data["traffic_rank"],
                "流量词证据类型": data["traffic_evidence"],
                "卖家精灵流量词排名": data["ss_rank"],
                "卖家精灵流量占比": data["ss_share"],
                "卖家精灵来源ASIN": data["ss_source"],
            },
        )
        changed.append((sku, data["asin"], highlight))
    if len(changed) != 3:
        raise RuntimeError(f"Expected 3 target child rows, updated {len(changed)}")
    return changed


def update_parent_templates(wb):
    ws = wb["22个父体模板"]
    h = headers(ws)
    configs = {
        "盒装肩背式": {
            "Highlights逻辑": "先写三路快拆分支结构，再解释主线与支线在同一连接点完成；多线规盒装强调一盒覆盖，末尾产品语言不冒充严格流量词。",
            "已选差异化事实": "3-Way Quick-Disconnect Branching；Main and Branch Leads at One Connection；Multi-Gauge Assortment",
            "已选具体场景": "Main and Branch Leads at One Connection",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
        "瓶装肩背式": {
            "Highlights逻辑": "先写三路快拆分支结构，再解释主线与支线在同一连接点完成；12-10 AWG瓶装定位为单范围补充装，末尾产品语言不冒充严格流量词。",
            "已选差异化事实": "3-Way Quick-Disconnect Branching；Main and Branch Leads at One Connection；12-10 AWG Refill",
            "已选具体场景": "Main and Branch Leads at One Connection",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
        "盒装铲型热缩-蓝黄": {
            "Highlights逻辑": "先写加固箱和可拆补充料盒，再写频繁插拔任务及防串格结果，末尾使用父体卖家精灵与ABA共同验证的Wire Connectors。",
            "已选差异化事实": "Reinforced Case；Removable Refillable Bins；Keeps Sizes Sorted",
            "已选具体场景": "Quick Disconnects for Frequent Connections",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
    }
    updated = 0
    for row in range(2, ws.max_row + 1):
        if ws.cell(row, h["父ASIN"]).value != "B09N6P4XKR":
            continue
        category = ws.cell(row, h["品类"]).value
        if category in configs:
            set_by_header(ws, row, configs[category])
            updated += 1
    if updated != 3:
        raise RuntimeError(f"Expected 3 parent template rows, updated {updated}")


def update_claim_audit(wb):
    ws = wb["Claim审核与待确认"]
    h = headers(ws)
    notes = {
        "HX1541": "Highlights正式确认：200PCS盒装多线规肩背式，采用3-Way Quick-Disconnect Branching结构。",
        "HX1540": "产品方确认HX1540为120PCS黄色12-10 AWG瓶装肩背式；忽略飞书冲突的普通公母铲型描述。",
        "HX1590": "Highlights正式确认：560PCS蓝黄加固箱，采用可拆补充料盒与防串格表达。",
    }
    updated = 0
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku in notes:
            current = ws.cell(row, h["本次处理"]).value or ""
            ws.cell(row, h["本次处理"], (current + "；" + notes[sku]).strip("；"))
            ws.cell(row, h["待确认项"], None)
            ws.cell(row, h["发布状态"], "highlights_confirmed")
            updated += 1
    if updated != 3:
        raise RuntimeError(f"Expected 3 claim rows, updated {updated}")


def update_fusion_audit(wb):
    ws = wb["Highlights三表融合审计"]
    h = headers(ws)
    last_row_for_sku = {}
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku in TARGETS:
            last_row_for_sku[sku] = row
            ws.cell(row, h["最终Highlights"], TARGETS[sku]["highlight"])
            if ws.cell(row, h["候选ID"]).value == "three_way":
                ws.cell(row, h["英文短语"], "3-Way Quick-Disconnect Branching")
                ws.cell(row, h["本品来源"], "confirmed product structure and own US listing: split and connect 3 ways")
                ws.cell(row, h["判断依据"], TARGETS[sku]["basis"])

    additions = {
        "HX1541": [
            ("main_branch_leads", "Main and Branch Leads at One Connection", 138, "specific_task"),
            ("multi_gauge_assortment", "Multi-Gauge Assortment", 126, "configuration_advantage"),
            ("piggyback_wire_connectors", "Piggyback Wire Connectors", 82, "product_identity_phrase"),
        ],
        "HX1540": [
            ("main_branch_leads", "Main and Branch Leads at One Connection", 138, "specific_task"),
            ("awg_refill", "12-10 AWG Refill", 126, "configuration_advantage"),
            ("piggyback_wire_connectors", "Piggyback Wire Connectors", 82, "product_identity_phrase"),
        ],
        "HX1590": [
            ("frequent_connections", "Quick Disconnects for Frequent Connections", 136, "specific_task"),
            ("keeps_sizes_sorted", "Keeps Sizes Sorted", 132, "value_benefit"),
            ("wire_connectors", "Wire Connectors", 88, "traffic_term"),
        ],
    }
    for sku, phrases in additions.items():
        data = TARGETS[sku]
        template_row = last_row_for_sku[sku]
        existing = {
            ws.cell(row, h["候选ID"]).value
            for row in range(2, ws.max_row + 1)
            if ws.cell(row, h["SKU"]).value == sku
        }
        for candidate_id, phrase, score, phrase_type in phrases:
            if candidate_id in existing:
                continue
            new_row = ws.max_row + 1
            copy_row_style(ws, template_row, new_row)
            values = {
                "父ASIN": "B09N6P4XKR",
                "ASIN": data["asin"],
                "SKU": sku,
                "品名": ws.cell(template_row, h["品名"]).value,
                "品类": data["category"],
                "候选ID": candidate_id,
                "英文短语": phrase,
                "候选得分": score,
                "是否入选": True,
                "本品来源": data["source_text"],
                "VOC分类": "V7 结构或组套增量；V4 快拆维护与插合可靠；V6 收纳识别与补充复用",
                "VOC匹配": True,
                "竞品低覆盖差异准入": phrase_type != "traffic_term",
                "差异证据强度": data["evidence_state"],
                "VOC匹配代码": "V4 / V7" if sku != "HX1590" else "V4 / V5 / V6",
                "竞品映射品类": "盒装铲型热缩" if sku != "HX1540" else "瓶装铲型热缩",
                "竞品池": 11 if sku != "HX1540" else 7,
                "竞品命中": 0,
                "竞品覆盖率": 0,
                "竞品示例": None,
                "差异证据状态": data["evidence_state"],
                "判断依据": data["basis"],
                "最终Highlights": data["highlight"],
            }
            set_by_header(ws, new_row, values)


def update_difference_matrix(wb):
    ws = wb["Highlights差异化矩阵"]
    h = headers(ws)

    # Align the blue-yellow package rows with the product facts already used in the final audit.
    for row in range(2, ws.max_row + 1):
        if ws.cell(row, h["父ASIN"]).value != "B09N6P4XKR":
            continue
        category = ws.cell(row, h["品类"]).value
        feature = ws.cell(row, h["特性ID"]).value
        if category == "盒装铲型热缩-蓝黄" and feature in {"removable_bins", "refillable_case", "separated_compartments"}:
            ws.cell(row, h["本品全部子体确认"], True)
            ws.cell(row, h["已确认子体数"], 1)
            ws.cell(row, h["事实来源"], "product_owner_confirmation_and_own_listing")
            ws.cell(row, h["差异化状态"], "verified_package_structure")
            ws.cell(row, h["是否入选"], feature in {"removable_bins", "refillable_case"})
            ws.cell(row, h["差异卖点准入"], True)
            ws.cell(row, h["具体场景候选"], "Quick Disconnects for Frequent Connections")
            ws.cell(row, h["关键词尾段状态"], "Wire Connectors retained")

    additions = [
        (
            "瓶装肩背式", "three_way_branching", "三路快拆分支", "3-Way Quick-Disconnect Branching",
            "product_owner_confirmation_and_own_listing", 7, "verified_function_differentiator",
            "Main and Branch Leads at One Connection", "产品结构直接确认；无子体直接评论"
        ),
        (
            "盒装肩背式", "three_way_branching", "三路快拆分支", "3-Way Quick-Disconnect Branching",
            "product_owner_confirmation_and_own_listing", 11, "verified_function_differentiator",
            "Main and Branch Leads at One Connection", "产品结构直接确认；无子体直接评论"
        ),
        (
            "盒装铲型热缩-蓝黄", "reinforced_case", "加固蓝黄工具箱", "Reinforced Case",
            "product_owner_confirmation_and_own_listing", 11, "verified_package_structure",
            "Quick Disconnects for Frequent Connections", "包装结构为本品事实；场景继承父体VOC"
        ),
    ]
    existing = {
        (ws.cell(row, h["品类"]).value, ws.cell(row, h["特性ID"]).value)
        for row in range(2, ws.max_row + 1)
        if ws.cell(row, h["父ASIN"]).value == "B09N6P4XKR"
    }
    template_row = ws.max_row
    for category, fid, cn, phrase, fact_source, pool, status, scene, boundary in additions:
        if (category, fid) in existing:
            continue
        new_row = ws.max_row + 1
        copy_row_style(ws, template_row, new_row)
        set_by_header(
            ws,
            new_row,
            {
                "父ASIN": "B09N6P4XKR",
                "品类": category,
                "特性ID": fid,
                "候选特性": cn,
                "英文短语": phrase,
                "本品全部子体确认": True,
                "已确认子体数": 1,
                "子体总数": 1,
                "事实来源": fact_source,
                "视觉证据": "confirmed product image / own listing",
                "竞品Listing匹配数": 0,
                "竞品池数": pool,
                "竞品覆盖率": 0,
                "竞品示例": None,
                "差异化状态": status,
                "是否入选": True,
                "美国表达来源": "own US listing and standard US electrical terminology",
                "来源原文": "split and connect 3 ways" if "shoulder" in fid else "reinforced storage case",
                "规范化方式": "standard US product phrase",
                "差异卖点准入": True,
                "具体场景候选": scene,
                "场景Review ID": None,
                "场景来源原文": None,
                "关键词尾段状态": "evaluated_at_child_asin_level",
                "判断边界": boundary,
            },
        )


def append_confirmation_ledger(wb):
    ws = wb["逐父体确认记录"]
    existing = {
        (row[1].value, row[2].value)
        for row in ws.iter_rows(min_row=2)
        if row[1].value and row[2].value
    }
    template_row = ws.max_row
    for sku in ["HX1541", "HX1540", "HX1590"]:
        data = TARGETS[sku]
        category = f"{data['category']}-{sku}"
        if ("B09N6P4XKR", category) in existing:
            continue
        row = ws.max_row + 1
        copy_row_style(ws, template_row, row)
        values = [
            "2026-07-24",
            "B09N6P4XKR",
            category,
            1,
            data["highlight"],
            len(data["highlight"]),
            data["highlight"][:75],
            data["confirmation_boundary"],
        ]
        for col, value in enumerate(values, start=1):
            ws.cell(row, col, value)


def verify(source_signatures):
    wb = load_workbook(OUTPUT, read_only=True, data_only=True)
    ws = wb["113个子ASIN最终文案"]
    h = headers(ws)
    found = {}
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku in TARGETS:
            found[sku] = {
                "highlight": ws.cell(row, h["Item Highlights"]).value,
                "length": ws.cell(row, h["Highlights字符"]).value,
                "title": ws.cell(row, h["Title"]).value,
                "bullets": tuple(ws.cell(row, h[f"Bullet {i}"]).value for i in range(1, 6)),
            }
    if set(found) != set(TARGETS):
        raise RuntimeError(f"Verification missing targets: {set(TARGETS) - set(found)}")
    for sku, data in TARGETS.items():
        if found[sku]["highlight"] != data["highlight"]:
            raise RuntimeError(f"Highlight mismatch for {sku}")
        if found[sku]["length"] != len(data["highlight"]) or len(data["highlight"]) > 125:
            raise RuntimeError(f"Length validation failed for {sku}")
        if (found[sku]["title"], found[sku]["bullets"]) != source_signatures[sku]:
            raise RuntimeError(f"Title/Bullets changed unexpectedly for {sku}")
    return found


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE, OUTPUT)
    wb = load_workbook(OUTPUT)

    child_ws = wb["113个子ASIN最终文案"]
    h = headers(child_ws)
    source_signatures = {}
    for row in range(2, child_ws.max_row + 1):
        sku = child_ws.cell(row, h["SKU"]).value
        if sku in TARGETS:
            source_signatures[sku] = (
                child_ws.cell(row, h["Title"]).value,
                tuple(child_ws.cell(row, h[f"Bullet {i}"]).value for i in range(1, 6)),
            )

    update_children(wb)
    update_parent_templates(wb)
    update_claim_audit(wb)
    update_fusion_audit(wb)
    update_difference_matrix(wb)
    append_confirmation_ledger(wb)
    wb.save(OUTPUT)

    verified = verify(source_signatures)
    print(f"Saved: {OUTPUT}")
    for sku in ["HX1540", "HX1541", "HX1590"]:
        print(f"{sku}: {verified[sku]['length']} chars | {verified[sku]['highlight']}")
    print("Title and Bullet 1-5 unchanged for all three target SKUs.")


if __name__ == "__main__":
    main()

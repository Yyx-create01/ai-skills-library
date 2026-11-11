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
    r"\热缩接线端子_Listing文案优化_20260724_Highlights逐父体确认版_瓶装圆形确认"
)
OUTPUT = OUTPUT_DIR / "热缩接线端子_Listing文案总表_Highlights逐父体确认版_瓶装圆形确认.xlsx"


def target(highlight, first, first_type, state, basis, classes, source, refs,
           traffic=None, aba=None, traffic_state=None, ss_rank=None, ss_share=None,
           ss_source=None):
    return {
        "highlight": highlight,
        "first": first,
        "first_type": first_type,
        "state": state,
        "basis": basis,
        "classes": classes,
        "source": source,
        "refs": refs,
        "traffic": traffic,
        "aba": aba,
        "traffic_state": traffic_state,
        "ss_rank": ss_rank,
        "ss_share": ss_share,
        "ss_source": ss_source,
    }


TARGETS = {}

# B0CQWXBX24: bottle spade, separated by actual buying task.
pair_highlight = (
    "Translucent Tubing for Crimp Checks, Auxiliary Light and Switch Wiring, "
    "Quick Disconnects for Repairs, Speaker Connectors"
)
for sku in ["HX1049", "HX1050", "HX1051"]:
    TARGETS[sku] = target(
        pair_highlight,
        "Translucent Tubing for Crimp Checks",
        "low_competitor_coverage_feature",
        "verified_product_feature|direct_parent_voc",
        "透明套管为本品事实；当前匹配竞品Listing低覆盖；灯具与开关维修任务由父体直接VOC支持",
        "differentiated_selling_point；specific_scenario；value_benefit；traffic_term",
        "own US listing and confirmed product fact；parent US reviews；parent SellerSprite traffic pool",
        "voc:B0CQWXBX24|light replacement/switch wiring；keyword:speaker connectors",
        "Speaker Connectors", 175299, "parent-family SellerSprite core traffic keyword",
    )

female_highlight = (
    "Female Refills for Existing Male Tabs, Switch, Relay and Fuse Block Wiring, "
    "No Leftover Male Terminals, Speaker Connectors"
)
for sku in ["HX1093", "HX1096", "HX1102"]:
    TARGETS[sku] = target(
        female_highlight,
        "Female Refills for Existing Male Tabs",
        "child_configuration_purchase_value",
        "direct_voc_consumption_asymmetry",
        "多条本品评论直接说明母端消耗更快、公母混装会剩余公端；设备已有公插片",
        "differentiated_selling_point；specific_scenario；value_benefit；traffic_term",
        "direct US reviews and standard US spade-terminal terminology；parent SellerSprite traffic pool",
        "R2NLZXYN4EMO8N；R25BWYI3VN4CBJ；R3D3MFGYWXVH2T；R2YHI0L8BA16XJ",
        "Speaker Connectors", 175299, "parent-family SellerSprite core traffic keyword",
    )

male_highlight = (
    "Quick Disconnects for Frequent Connections, Auxiliary Light and Switch Wiring, "
    "Brazed-Seam Crimp Barrels, Speaker Connectors"
)
for sku in ["HX1092", "HX1095", "HX1101"]:
    TARGETS[sku] = target(
        male_highlight,
        "Quick Disconnects for Frequent Connections",
        "primary_task_value",
        "parent_voc_transfer_no_male_consumption_claim",
        "公端无足够专属消耗VOC；按正常铲型快拆任务表达，不推断公端补货不对称",
        "value_benefit；specific_scenario；differentiated_selling_point；traffic_term",
        "parent US reviews；confirmed brazed-seam structure；parent SellerSprite traffic pool",
        "voc:B0CQWXBX24|auxiliary light/switch wiring；product_owner_confirmation:brazed-seam",
        "Speaker Connectors", 175299, "parent-family SellerSprite core traffic keyword",
    )

# Bottle piggyback red child that was previously omitted.
TARGETS["HX1539"] = target(
    "3-Way Quick-Disconnect Branching, Speaker and Switch Wiring, Main and Branch Leads at One Connection, Translucent Tubing",
    "3-Way Quick-Disconnect Branching",
    "product_function_differentiator",
    "confirmed_product_structure|parent_voc_transfer",
    "肩背式结构和透明套管为产品事实；Speaker/Switch为父体任务转移，不声称子体评论频次",
    "differentiated_selling_point；specific_scenario；value_benefit；differentiated_selling_point",
    "own US listing and confirmed product structure；parent US reviews",
    "own:B0B8HWWCKC；voc_parent:B0CQWXBX24|瓶装铲型热缩",
)

# Formally confirmed special children.
TARGETS["HX1541"] = target(
    "3-Way Quick-Disconnect Branching, Main and Branch Leads at One Connection, Multi-Gauge Assortment, Piggyback Wire Connectors",
    "3-Way Quick-Disconnect Branching",
    "product_function_differentiator",
    "confirmed_product_structure|parent_voc_transfer",
    "200PCS盒装多线规肩背式结构确认；同形态竞品Listing 0/11；无子体直接评论",
    "differentiated_selling_point；value_benefit；configuration_advantage；product_identity_phrase",
    "own US listing, product image and confirmed contents；SellerSprite product language",
    "own:B0B8HVYFXL；voc_parent:B09N6P4XKR|盒装铲型热缩",
    traffic_state="Piggyback Wire Connectors retained as product language; no strict incremental ABA traffic term",
)
TARGETS["HX1540"] = target(
    "3-Way Quick-Disconnect Branching, Main and Branch Leads at One Connection, 12-10 AWG Refill, Piggyback Wire Connectors",
    "3-Way Quick-Disconnect Branching",
    "product_function_differentiator",
    "product_owner_confirmed_structure|parent_voc_transfer",
    "产品方确认120PCS黄色12-10 AWG瓶装肩背式；忽略飞书普通公母铲型冲突描述",
    "differentiated_selling_point；value_benefit；configuration_advantage；product_identity_phrase",
    "product-owner confirmation and own US listing；SellerSprite product language",
    "product_owner_confirmation:HX1540；own:B0B8HZ2R3D",
    traffic_state="Piggyback Wire Connectors retained as product language; no strict incremental ABA traffic term",
)
TARGETS["HX1590"] = target(
    "Reinforced Case, Removable Refillable Bins, Quick Disconnects for Frequent Connections, Keeps Sizes Sorted, Wire Connectors",
    "Reinforced Case",
    "package_structure_differentiator",
    "confirmed_package_structure|parent_voc_transfer",
    "加固箱、可拆补充料盒和防串格为产品事实；快拆任务继承盒装铲型父体VOC",
    "differentiated_selling_point；differentiated_selling_point；specific_scenario；value_benefit；traffic_term",
    "confirmed product facts and own US listing；parent US reviews；parent SellerSprite traffic pool",
    "own:B0BMDQBQDV；voc_parent:B09N6P4XKR|盒装铲型热缩；keyword:wire connectors",
    "Wire Connectors", 7975, "parent-family SellerSprite core traffic keyword", 1, 1.045944,
    "B07RT4RSGJ, B09DXY9JTK, B0BMDQBQDV, B0D1JYN6TL, B0D1K6L6TL",
)

# B0CRP8F68N: bottle ring. Red/blue are 0.7 mm; yellow is 1.0 mm.
ring_specs = {
    "HX1143": "0.7", "HX1142": "0.7", "HX1136": "0.7", "HX1137": "0.7",
    "HX1139": "0.7", "HX1138": "0.7", "HX1145": "0.7", "HX1144": "0.7",
    "HX2119": "0.7", "HX2120": "0.7",
    "HX1148": "1.0", "HX1147": "1.0", "HX1150": "1.0", "HX1149": "1.0",
    "HX2121": "1.0",
}
ring_3_8 = {"HX1139", "HX1145", "HX1150"}
for sku, thickness in ring_specs.items():
    if sku in ring_3_8:
        scene = "Golf Cart and Mower Batteries"
    else:
        scene = "Engine Harness and Battery Wiring"
    highlight = (
        f"{thickness} mm Ring Tongues, {scene}, Brazed-Seam Barrels, "
        "Adhesive-Lined Seal, Heat Shrink Wire Connectors"
    )
    TARGETS[sku] = target(
        highlight,
        f"{thickness} mm Ring Tongues",
        "objective_specification_detail",
        "confirmed_product_spec|direct_parent_voc",
        "厚度和Brazed-Seam为本品事实；场景来自父体直接VOC；不使用Heavy Duty或更厚比较声明",
        "differentiated_selling_point；specific_scenario；differentiated_selling_point；value_benefit；product_traffic_phrase",
        "own US listing and confirmed product specification；direct parent US reviews；SellerSprite and own-ad keyword data",
        "voc:B0CRP8F68N|engine harness/battery/BMS；product_owner_confirmation:thickness+brazed-seam；keyword:heat shrink wire connectors",
        "Heat Shrink Wire Connectors", None,
        "SellerSprite parent traffic plus own advertising orders; exact ABA rank not recorded",
    )


def headers(ws):
    return {cell.value: cell.column for cell in ws[1] if cell.value is not None}


def set_values(ws, row, values):
    h = headers(ws)
    for name, value in values.items():
        if name in h:
            ws.cell(row, h[name], value)


def copy_style(ws, source_row, target_row):
    for col in range(1, ws.max_column + 1):
        src = ws.cell(source_row, col)
        dst = ws.cell(target_row, col)
        if src.has_style:
            dst._style = copy(src._style)
        dst.alignment = copy(src.alignment)
        dst.protection = copy(src.protection)
        dst.number_format = src.number_format


def update_children(wb):
    ws = wb["113个子ASIN最终文案"]
    h = headers(ws)
    signatures = {}
    updated = []
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku not in TARGETS:
            continue
        data = TARGETS[sku]
        signatures[sku] = (
            ws.cell(row, h["Title"]).value,
            tuple(ws.cell(row, h[f"Bullet {i}"]).value for i in range(1, 6)),
        )
        highlight = data["highlight"]
        if len(highlight) > 125:
            raise RuntimeError(f"Highlight exceeds 125 chars: {sku} {len(highlight)}")
        set_values(ws, row, {
            "Item Highlights": highlight,
            "Highlights字符": len(highlight),
            "ASIN首位差异卖点": data["first"],
            "首位卖点类型": data["first_type"],
            "首位卖点证据状态": data["state"],
            "首位卖点差异依据": data["basis"],
            "Highlights短语类别": data["classes"],
            "Highlights语言来源": data["source"],
            "Highlights来源原文": data["basis"],
            "Highlights规范化": "confirmed facts and review tasks normalized to concise US-market noun phrases",
            "美国表达状态": "source_anchored_or_standard_us_market_phrasing",
            "Highlights证据引用": data["refs"],
            "关键词尾段状态": data["traffic_state"] or "retained_with_disclosed_evidence_boundary",
            "待确认项": None,
            "规则警告": None,
            "Highlights前75字符": highlight[:75],
            "移动端优先校验": "PASS",
            "Highlights流量词": data["traffic"],
            "流量词ABA排名": data["aba"],
            "流量词证据类型": data["traffic_state"],
            "卖家精灵流量词排名": data["ss_rank"],
            "卖家精灵流量占比": data["ss_share"],
            "卖家精灵来源ASIN": data["ss_source"],
        })
        updated.append(sku)
    if set(updated) != set(TARGETS):
        raise RuntimeError(f"Missing target rows: {set(TARGETS) - set(updated)}")
    return signatures


def update_parent_templates(wb):
    ws = wb["22个父体模板"]
    h = headers(ws)
    configs = {
        ("B0CQWXBX24", "瓶装铲型热缩"): {
            "Highlights逻辑": "公母配对写透明套管与维修快拆；母端写Existing Male Tabs及消耗不对称；公端按普通铲型任务写，不推断公端补货动机。",
            "已选差异化事实": "Translucent Tubing for Crimp Checks；Female Refills for Existing Male Tabs；Brazed-Seam Crimp Barrels",
            "已选具体场景": "Auxiliary Light and Switch Wiring；Switch, Relay and Fuse Block Wiring",
            "场景证据状态": "available_with_gender_role_boundary",
        },
        ("B0CQWXBX24", "瓶装肩背式"): {
            "Highlights逻辑": "肩背式优先解释三路快拆分支和主线/支线任务；HX1539使用Speaker and Switch Wiring，透明套管后置。",
            "已选差异化事实": "3-Way Quick-Disconnect Branching；Main and Branch Leads at One Connection；HX1539: Translucent Tubing",
            "已选具体场景": "Speaker and Switch Wiring",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
        ("B0CRP8F68N", "瓶装圆形热缩"): {
            "Highlights逻辑": "先写0.7/1.0 mm Ring Tongues，再写发动机线束/电池任务；3/8子体使用Golf Cart and Mower Batteries；Brazed-Seam与胶层密封后置，末尾使用Heat Shrink Wire Connectors并披露ABA缺口。",
            "已选差异化事实": "0.7 mm Ring Tongues；1.0 mm Ring Tongues；Brazed-Seam Barrels",
            "已选具体场景": "Engine Harness and Battery Wiring；3/8: Golf Cart and Mower Batteries",
            "场景证据状态": "available_with_explicit_3_8_review",
        },
        ("B09N6P4XKR", "瓶装肩背式"): {
            "Highlights逻辑": "三路快拆分支结构＋主线/支线任务＋12-10 AWG补充角色；Piggyback Wire Connectors只作为产品语言，不冒充严格ABA流量词。",
            "已选差异化事实": "3-Way Quick-Disconnect Branching；Main and Branch Leads at One Connection；12-10 AWG Refill",
            "已选具体场景": "Main and Branch Leads at One Connection",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
        ("B09N6P4XKR", "盒装肩背式"): {
            "Highlights逻辑": "三路快拆分支结构＋主线/支线任务＋多线规组合；Piggyback Wire Connectors只作为产品语言，不冒充严格ABA流量词。",
            "已选差异化事实": "3-Way Quick-Disconnect Branching；Main and Branch Leads at One Connection；Multi-Gauge Assortment",
            "已选具体场景": "Main and Branch Leads at One Connection",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
        ("B09N6P4XKR", "盒装铲型热缩-蓝黄"): {
            "Highlights逻辑": "先写加固箱和可拆补充料盒，再写频繁插拔任务及防串格结果，末尾使用父体双证据Wire Connectors。",
            "已选差异化事实": "Reinforced Case；Removable Refillable Bins；Keeps Sizes Sorted",
            "已选具体场景": "Quick Disconnects for Frequent Connections",
            "场景证据状态": "product_fact_with_parent_voc_transfer",
        },
    }
    count = 0
    for row in range(2, ws.max_row + 1):
        key = (ws.cell(row, h["父ASIN"]).value, ws.cell(row, h["品类"]).value)
        if key in configs:
            set_values(ws, row, configs[key])
            count += 1
    if count != len(configs):
        raise RuntimeError(f"Parent template update count {count}, expected {len(configs)}")


def sync_fusion_audit(wb):
    ws = wb["Highlights三表融合审计"]
    h = headers(ws)
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku in TARGETS:
            ws.cell(row, h["最终Highlights"], TARGETS[sku]["highlight"])
            if ws.cell(row, h["候选ID"]).value == "three_way":
                ws.cell(row, h["英文短语"], "3-Way Quick-Disconnect Branching")


def update_claims(wb):
    ws = wb["Claim审核与待确认"]
    h = headers(ws)
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku not in TARGETS:
            continue
        current = ws.cell(row, h["本次处理"]).value or ""
        note = "Highlights已按逐父体确认结果正式写入；Title与Bullet 1-5保持不变。"
        ws.cell(row, h["本次处理"], (current + "；" + note).strip("；"))
        ws.cell(row, h["待确认项"], None)
        ws.cell(row, h["发布状态"], "highlights_confirmed")


def append_ledger(wb):
    ws = wb["逐父体确认记录"]
    template_row = ws.max_row
    entries = [
        ("B0CQWXBX24", "瓶装铲型热缩-公母配对", 3, pair_highlight, "公母配对用于新建可拆卸线路；透明套管为本品事实。"),
        ("B0CQWXBX24", "瓶装铲型热缩-母端补充", 3, female_highlight, "母端消耗不对称由本品直接VOC支持；不解释为市场发生率。"),
        ("B0CQWXBX24", "瓶装铲型热缩-公端", 3, male_highlight, "无公端专属消耗VOC，按普通铲型任务表达。"),
        ("B0CQWXBX24", "瓶装肩背式-HX1539", 1, TARGETS["HX1539"]["highlight"], "产品结构直接确认；场景继承父体VOC。"),
        ("B09N6P4XKR", "盒装肩背式-HX1541", 1, TARGETS["HX1541"]["highlight"], "多线规盒装结构确认；无子体直接评论。"),
        ("B09N6P4XKR", "瓶装肩背式-HX1540", 1, TARGETS["HX1540"]["highlight"], "产品方确认120PCS黄色12-10 AWG瓶装肩背式。"),
        ("B09N6P4XKR", "盒装铲型热缩-蓝黄-HX1590", 1, TARGETS["HX1590"]["highlight"], "加固箱、可拆补充料盒和防串格为产品事实。"),
        ("B0CRP8F68N", "瓶装圆形热缩-0.7mm通用", 8, TARGETS["HX1143"]["highlight"], "排除3/8子体；厚度为事实，场景为父体直接VOC。"),
        ("B0CRP8F68N", "瓶装圆形热缩-1.0mm通用", 4, TARGETS["HX1148"]["highlight"], "排除3/8子体；厚度为事实，场景为父体直接VOC。"),
        ("B0CRP8F68N", "瓶装圆形热缩-3/8-0.7mm", 2, TARGETS["HX1139"]["highlight"], "3/8用于Golf Cart和Mower batteries有评论明确说明。"),
        ("B0CRP8F68N", "瓶装圆形热缩-3/8-1.0mm", 1, TARGETS["HX1150"]["highlight"], "3/8用于Golf Cart和Mower batteries有评论明确说明。"),
    ]
    existing = {(r[1].value, r[2].value) for r in ws.iter_rows(min_row=2) if r[1].value and r[2].value}
    for parent, category, count, highlight, boundary in entries:
        if (parent, category) in existing:
            continue
        row = ws.max_row + 1
        copy_style(ws, template_row, row)
        values = ["2026-07-24", parent, category, count, highlight, len(highlight), highlight[:75], boundary]
        for col, value in enumerate(values, 1):
            ws.cell(row, col, value)


def verify(signatures):
    wb = load_workbook(OUTPUT, read_only=True, data_only=True)
    ws = wb["113个子ASIN最终文案"]
    h = headers(ws)
    found = {}
    for row in range(2, ws.max_row + 1):
        sku = ws.cell(row, h["SKU"]).value
        if sku in TARGETS:
            found[sku] = (
                ws.cell(row, h["Item Highlights"]).value,
                ws.cell(row, h["Highlights字符"]).value,
                ws.cell(row, h["Title"]).value,
                tuple(ws.cell(row, h[f"Bullet {i}"]).value for i in range(1, 6)),
            )
    if set(found) != set(TARGETS):
        raise RuntimeError(f"Verification missing: {set(TARGETS) - set(found)}")
    for sku, data in TARGETS.items():
        highlight, length, title, bullets = found[sku]
        if highlight != data["highlight"] or length != len(highlight) or length > 125:
            raise RuntimeError(f"Highlight verification failed: {sku}")
        if (title, bullets) != signatures[sku]:
            raise RuntimeError(f"Title/Bullets changed unexpectedly: {sku}")
    return found


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE, OUTPUT)
    wb = load_workbook(OUTPUT)
    signatures = update_children(wb)
    update_parent_templates(wb)
    sync_fusion_audit(wb)
    update_claims(wb)
    append_ledger(wb)
    wb.save(OUTPUT)
    found = verify(signatures)
    print(f"Saved: {OUTPUT}")
    print(f"Confirmed Highlights updated: {len(found)} ASINs")
    print("Title and Bullet 1-5 unchanged for all updated ASINs.")
    for sku in ["HX1539", "HX1540", "HX1541", "HX1590", "HX1049", "HX1093", "HX1092", "HX1139", "HX1150"]:
        print(f"{sku}: {found[sku][1]} | {found[sku][0]}")


if __name__ == "__main__":
    main()

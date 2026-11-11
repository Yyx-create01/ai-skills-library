import argparse
import html
import json
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill


CATEGORIES = {
    "I1": ("规格适配与选型防错", "用户需要同时核对线规、截面积、插片宽度、公母端和设备接口，避免压得上却装不上"),
    "I2": ("压接结构与抗拉脱", "用户需要导体和绝缘层被正确夹持，压接后通过拉力检查并在使用中不滑脱"),
    "I3": ("快拆维护与插合控制", "用户需要后续拆装和维修，同时避免公母端过紧、过松、变形或拉脱护套"),
    "I4": ("组套覆盖与补货效率", "用户需要一次备齐常用规格，或只补充已经耗尽的线规、颜色和性别"),
    "I5": ("收纳识别与作业效率", "用户需要快速找到正确规格、保持公母配对并减少错拿、混仓和重复盘点"),
    "I6": ("工具匹配与操作流程", "任务成败依赖正确压线钳、钳口、试压、拉力检查和安装顺序，而不是端子单独完成"),
    "I7": ("材料护套真实性与机械耐久", "用户会检查金属薄软、护套材质、尺寸偏差和反复插拔后的结构损伤"),
    "I8": ("使用边界与错误预期管理", "普通绝缘端子、插簧和Ferrule不是热缩防水连接器，也不能从评论推导电气额定或绝对性能"),
    "I9": ("绞线收束与端子台进线", "Ferrule的独立任务是把绞线收束成稳定线端，使其能够整齐进入兼容端子台或控制面板"),
}


PARENTS = {
    "B0GYDQFTFD": {
        "category": "盒装插簧",
        "codes": ["I2", "I1", "I3", "I6", "I4", "I8"],
        "behavior_chain": "选择2.8/4.8/6.3mm插片与公母端 → 先穿护套 → 用open-barrel钳分别压导体翼和绝缘翼 → 拉力检查 → 试插拔 → 安装",
        "direction": "卖点核心不是一盒金属片，而是三种插片宽度、公母组合和双翼压接共同组成的可维护连接流程",
        "response": "三种插片宽度；Male/Female组合；Dual-Crimp Wings；独立绝缘护套；分格盒",
        "competitor_gap": "竞品评论集中暴露金属薄软、错误工具导致压接失败、护套难装以及插拔松紧不稳定",
        "boundary": "不能写easy disconnect、所有工具兼容、护套尼龙耐高温、waterproof或绝对耐振；不同尺寸必须先试配",
        "evidence_note": "本品直接14条；同款补充11个去重review_id；核心竞品863条",
    },
    "B0BB1K6MR6": {
        "category": "管型绝缘",
        "codes": ["I9", "I1", "I6", "I4", "I7", "I8"],
        "behavior_chain": "确认导体截面积 → 选择Ferrule规格 → 剥线并完整插入绞线 → 用ferrule crimper压接 → 拉力检查 → 插入兼容端子台",
        "direction": "差异化应围绕绞线收束后的稳定进线、截面积选择和端子台工作流，而不是铜纯度或泛化导电率",
        "response": "12规格/5000PCS矩阵；Color-Coded Selection；单AWG补充装；Ferrule Crimp Workflow",
        "competitor_gap": "竞品暴露套管壁薄、尺寸偏差、小规格破裂和材料描述不透明；本品VOC同时指出2.5mm²缺口和正确工具需求",
        "boundary": "不能写所有端子台通用、所有压线钳兼容、99.99%铜、complete seal或waterproof；推荐压型仍需实测",
        "evidence_note": "本品直接29条；核心竞品57条；B0BB19M3G3无直接评论",
    },
    "B0G34TDVKF": {
        "category": "瓶装尼龙铲型",
        "codes": ["I4", "I3", "I2", "I1", "I6", "I8", "I7"],
        "behavior_chain": "确认线规、颜色、性别和插片尺寸 → 选择单规格补货 → 正确压接并拉力检查 → 对插 → 握端子本体拆卸",
        "direction": "父体角色是补齐已经耗尽的单线规、单颜色和单性别端子，同时保留可维护快断连接",
        "response": "Single-Gauge Refill；公/母/公母三种结构；全绝缘护套；瓶装库存；Quick-Disconnect Service",
        "competitor_gap": "同形态竞品主要问题是线规装不进、压接不牢、母端松脱、金属偏软、短装和被误认为热缩防水",
        "boundary": "9条本品评论为父体共享映射，不能下放到具体颜色或线规；不能写10A/12V额定、heavy duty、zero voltage drop或waterproof",
        "evidence_note": "父体共享9个去重review_id；核心同形态竞品126条；48条T-Tap已排除",
    },
    "B0G34M5H1S": {
        "category": "盒装尼龙铲型",
        "codes": ["I4", "I5", "I3", "I2", "I1", "I6", "I8"],
        "behavior_chain": "按红/蓝/黄线规选择 → 取对应公母端 → 使用绝缘端子压线钳 → 拉力检查 → 试插拔 → 分类回盒",
        "direction": "差异化应是三线规公母配对库存和可维护快断流程，而不是笼统的尼龙材质或颜色编码",
        "response": "120/220/420PCS公母数量矩阵；三色线规识别；Male/Female配对；分格收纳盒",
        "competitor_gap": "VOC暴露线规/插片兼容、工具错误、护套被拉脱、防水误解和强行插拔；准确配比和操作边界比泛性能声明更重要",
        "boundary": "不能写waterproof、heat resistant、universal secure crimp、无限插拔寿命或未经规格书确认的耐腐蚀优势",
        "evidence_note": "父体24个去重review_id；三个子ASIN数量与公母矩阵已由图片确认",
    },
}


def clean(value):
    return " ".join(str(value or "").split())


def sheet_rows(workbook, name):
    sheet = workbook[name]
    headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
    return [dict(zip(headers, values)) for values in sheet.iter_rows(min_row=2, values_only=True)]


def build_html(rows, category_counts, path):
    parts = [
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>",
        "<title>4父体绝缘接线端子VOC差异化卖点分类总结</title>",
        "<style>body{font-family:Arial,'Microsoft YaHei',sans-serif;margin:32px;color:#182026;line-height:1.55}"
        "h1,h2{color:#123b4a}table{border-collapse:collapse;width:100%;margin:16px 0 28px}"
        "th,td{border:1px solid #c8d4d9;padding:8px;vertical-align:top}th{background:#155e75;color:white}"
        ".note{background:#fff7dd;border-left:4px solid #d89b24;padding:12px}</style></head><body>",
        "<h1>4父体绝缘接线端子VOC差异化卖点分类总结</h1>",
        "<div class='note'>VOC证明用户任务、失败机制和购买价值，不自动证明产品相对竞品独有。产品事实和竞品差异仍需规格、图片或测试过门。</div>",
        "<h2>分类总览</h2><table><tr><th>分类</th><th>定义</th><th>涉及父体</th></tr>",
    ]
    for code, (name, definition) in CATEGORIES.items():
        parts.append(f"<tr><td>{code} {html.escape(name)}</td><td>{html.escape(definition)}</td><td>{category_counts.get(code, 0)}</td></tr>")
    parts.append("</table><h2>4个父体</h2><table><tr><th>父ASIN</th><th>品类</th><th>VOC分类</th><th>行为链</th><th>差异化方向</th><th>产品回应</th><th>竞品缺口</th><th>边界</th></tr>")
    for row in rows:
        parts.append(
            "<tr>"
            f"<td>{row['父ASIN']}</td><td>{html.escape(row['品类'])}</td><td>{html.escape(row['VOC分类'])}</td>"
            f"<td>{html.escape(row['用户行为链'])}</td><td>{html.escape(row['VOC差异化方向'])}</td>"
            f"<td>{html.escape(row['产品回应候选'])}</td><td>{html.escape(row['竞品缺口'])}</td><td>{html.escape(row['证据边界'])}</td>"
            "</tr>"
        )
    parts.append("</table></body></html>")
    path.write_text("".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-workbook", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    source = load_workbook(args.source_workbook, read_only=True, data_only=True)
    coverage = {row["父ASIN"]: row for row in sheet_rows(source, "父体深挖覆盖")}
    scenes = defaultdict(list)
    for row in sheet_rows(source, "场景任务矩阵"):
        if row.get("证据角色") in {"本品直接", "同款/同任务补充", "本品父体共享映射"}:
            scenes[row["父ASIN"]].append(row)
    claims = defaultdict(list)
    for row in sheet_rows(source, "声明边界账本"):
        claims[row["父ASIN"]].append(row)
    ledgers = sheet_rows(source, "逐评论VOC账本")

    category_counts = Counter()
    rows = []
    anchor_rows = []
    for parent, config in PARENTS.items():
        category_counts.update(config["codes"])
        parent_scenes = sorted(scenes[parent], key=lambda row: -(int(row.get("评论数") or 0)))
        scene_text = "；".join(
            f"{row.get('主场景')}({row.get('评论数')})"
            for row in parent_scenes[:5]
        ) or "见专项报告"
        task_text = "；".join(
            clean(row.get("主要任务")) for row in parent_scenes[:4] if clean(row.get("主要任务"))
        ) or "见专项报告"
        issue_text = "；".join(
            clean(row.get("主要问题")) for row in parent_scenes[:4] if clean(row.get("主要问题"))
        ) or "见专项报告"
        claim_text = "；".join(
            f"{clean(row.get('候选声明'))}[{clean(row.get('状态'))}]"
            for row in claims[parent]
        )
        cover = coverage[parent]
        row = {
            "父ASIN": parent,
            "品类": config["category"],
            "本品/共享VOC": cover.get("本品/共享VOC"),
            "核心竞品VOC": cover.get("核心竞品VOC"),
            "VOC分类": "；".join(f"{code} {CATEGORIES[code][0]}" for code in config["codes"]),
            "用户行为链": config["behavior_chain"],
            "VOC差异化方向": config["direction"],
            "产品回应候选": config["response"],
            "竞品缺口": config["competitor_gap"],
            "主要场景": scene_text,
            "主要任务": task_text,
            "主要问题": issue_text,
            "声明状态": claim_text,
            "证据边界": config["boundary"],
            "证据说明": config["evidence_note"],
            "报告路径": cover.get("报告路径"),
        }
        rows.append(row)

        candidates = [
            item for item in ledgers
            if item.get("父ASIN") == parent
            and item.get("证据角色") in {"本品直接", "同款/同任务补充", "本品父体共享映射"}
            and clean(item.get("评论正文"))
        ]
        candidates.sort(key=lambda item: (item.get("主问题") in {"信息不足", "一般正向/符合预期"}, -int(item.get("Helpful数") or 0)))
        seen = set()
        for item in candidates:
            review_id = clean(item.get("review_id"))
            if not review_id or review_id in seen:
                continue
            seen.add(review_id)
            anchor_rows.append({
                "父ASIN": parent,
                "品类": config["category"],
                "证据角色": item.get("证据角色"),
                "review_id": review_id,
                "ASIN": item.get("ASIN"),
                "星级": item.get("星级"),
                "评论正文": item.get("评论正文"),
                "主场景": item.get("主场景"),
                "核心任务": item.get("核心任务"),
                "行为/动作": item.get("行为/动作"),
                "结果": item.get("结果"),
                "主问题": item.get("主问题"),
                "根因链": item.get("根因链"),
                "正向价值": item.get("正向价值"),
            })
            if len(seen) >= 8:
                break

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    overview = workbook.active
    overview.title = "分类总览"
    overview.append(["分类代码", "分类名称", "VOC定义", "涉及父体数"])
    for code, (name, definition) in CATEGORIES.items():
        overview.append([code, name, definition, category_counts.get(code, 0)])
    overview.append([])
    overview.append(["口径", "说明"])
    overview.append(["VOC差异化方向", "评论证明用户为什么在意，不自动证明本品相对竞品独有"])
    overview.append(["父体证据", "父体共享评论只支持共性任务，不可强归因到具体子ASIN规格"])

    summary = workbook.create_sheet("4个父体汇总")
    headers = list(rows[0])
    summary.append(headers)
    for row in rows:
        summary.append([row[header] for header in headers])

    anchors = workbook.create_sheet("VOC证据锚点")
    anchor_headers = list(anchor_rows[0])
    anchors.append(anchor_headers)
    for row in anchor_rows:
        anchors.append([row.get(header) for header in anchor_headers])

    fill = PatternFill("solid", fgColor="155E75")
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.fill = fill
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for column in sheet.columns:
            letter = column[0].column_letter
            width = min(max(len(clean(cell.value)) for cell in column) + 2, 50)
            sheet.column_dimensions[letter].width = max(width, 12)

    xlsx_path = output_dir / "4父体绝缘接线端子VOC差异化卖点分类总结.xlsx"
    workbook.save(xlsx_path)
    build_html(rows, category_counts, output_dir / "4父体绝缘接线端子VOC差异化卖点分类总结.html")
    print(json.dumps({
        "parent_units": len(rows),
        "anchor_rows": len(anchor_rows),
        "category_counts": category_counts,
        "workbook": str(xlsx_path),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

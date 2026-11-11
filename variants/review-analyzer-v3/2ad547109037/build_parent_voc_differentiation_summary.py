import argparse
import html
import json
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


CATEGORIES = {
    "V1": ("密封完整性与环境耐久", "用户要在潮湿、船舶、拖车、户外或振动环境中保持连接不进水、不松动、不退化"),
    "V2": ("压接牢固与抗拉脱", "用户需要压接后导线不滑脱，并能通过拉拽、振动和长期使用"),
    "V3": ("适配防错与规格透明", "用户需要线规、孔径、叉口、公母端及钳口匹配，避免买错或装不上"),
    "V4": ("快拆维护与插合可靠", "用户需要反复插拔、检修或更换，同时避免公母端过紧、过松或热缩后失去快拆能力"),
    "V5": ("多规格覆盖与库存效率", "用户需要一次备齐常用规格，或单独补充高消耗规格，减少停工和重复采购"),
    "V6": ("收纳识别与补充复用", "用户需要快速找到规格、避免串格和错数，并在耗尽后继续使用收纳系统"),
    "V7": ("结构或组套增量", "用户购买的不是普通端子，而是三路分接、增加端子类型、焊锡连接或其他任务能力"),
    "V8": ("材料与机械耐久", "用户关注金属厚度、抗弯折、绝缘覆盖和振动下的疲劳断裂"),
}


PARENT_DIRECTIONS = {
    "B09N733YGP|瓶装叉型热缩": {
        "primary": ["V3", "V8"],
        "direction": "把叉口尺寸、线规和金属厚度讲清楚，突出单一规格补充时的选型确定性",
        "response": "套管规格标识、准确叉口/螺柱尺寸、单规格瓶装补充",
        "boundary": "本单元无直接评论；VOC来自同父体盒装叉型。不能直接声称本瓶装更厚或更耐振动",
    },
    "B0CRP8F68N|瓶装圆形热缩": {
        "primary": ["V1", "V3", "V2"],
        "direction": "可观察压接是否完成，并在电池、发动机线束及潮湿设备中形成牢固密封；同时降低孔径买错风险",
        "response": "透明/半透明热缩后的压接检查、胶层密封、明确眼环内径和螺柱适配",
        "boundary": "VOC能证明用户重视可视检查和长期密封；实际尺寸、套管长度及厚度仍需逐子体实测",
    },
    "B09N6P4XKR|瓶装肩背式": {
        "primary": ["V7", "V4", "V8"],
        "direction": "在有限接点上增加分支，同时保持可插拔维护和端子机械强度",
        "response": "三路分接结构、明确插片尺寸、热缩后保留正确插合区域",
        "boundary": "三路功能来自产品结构；VOC为铲型父体共享证据，尚无肩背式直接评论验证三路任务",
    },
    "B0CQWXBX24|瓶装肩背式": {
        "primary": ["V7", "V4", "V3"],
        "direction": "用肩背式结构完成分接，并减少公母端形状或尺寸不匹配造成的返工",
        "response": "三路分接、插片形状/宽度透明、配套端插合边界",
        "boundary": "无肩背式直接VOC；只能把铲型评论用于说明插合和适配为何重要",
    },
    "B0CQWXBX24|瓶装铲型热缩": {
        "primary": ["V4", "V2", "V3"],
        "direction": "面向需要检修的船舶、车辆和音响布线，提供能反复插拔且不拉脱的连接",
        "response": "公母端插合稳定、正确钳口压接、连接区域可视检查",
        "boundary": "VOC直接证明快拆、插合和抗拉脱需求；是否优于竞品仍需同尺寸插拔力和拉脱力测试",
    },
    "B09N733YGP|盒装叉型热缩": {
        "primary": ["V3", "V8", "V6"],
        "direction": "让用户按叉口、线规和连接点快速选型，避免所有叉口看似一样或小规格金属过薄",
        "response": "明确叉口尺寸、套管规格标识、分格收纳及准确数量",
        "boundary": "直接VOC样本较少；评论更多暴露规格与厚度风险，尚未证明现有产品已经解决",
    },
    "B09GFLYFYW|盒装圆形热缩": {
        "primary": ["V5", "V6", "V3", "V2"],
        "direction": "一次备齐常用线规和螺柱尺寸，并在作业时快速找到正确环形端子",
        "response": "多螺柱尺寸组合、按规格分格、准确尺寸图、牢固压接和密封",
        "boundary": "VOC证明多规格常备与收纳价值；厚度、宽度或配比优势必须逐实物比较后才能宣传",
    },
    "B09GFLYFYW|盒装圆形热缩-蓝黄": {
        "primary": ["V6", "V5", "V3"],
        "direction": "把高用量规格集中补充，并继续复用原有收纳盒，减少重复购买低用量规格",
        "response": "可补充复用收纳盒、按线规/孔径补货、清晰配比表",
        "boundary": "VOC来自同父体圆形盒装；复用收纳盒是产品事实，具体消耗比例不能由分层评论推算",
    },
    "B0C6PLQCPD|盒装子弹头": {
        "primary": ["V4", "V6", "V3", "V2"],
        "direction": "为车辆和工作台接线提供可拆卸维护，同时保证公母端坐合、压接和收纳稳定",
        "response": "公母配对、插合尺寸透明、可拆分格、拉拽检查说明",
        "boundary": "VOC直接证明可拆卸维护价值，也暴露热缩后接口粘死风险；必须明确加热边界",
    },
    "B0C6PLQCPD|盒装子弹头-蓝黄": {
        "primary": ["V4", "V5", "V6"],
        "direction": "针对高频维修和库存补充，提供更多公母端并保持可拆卸维护",
        "response": "高数量补充、配对比例透明、收纳与加热边界",
        "boundary": "本单元无直接评论，需求依据来自同父体子弹头盒装，不能单独计算发生率",
    },
    "B0BZNK59P3|盒装混装热缩": {
        "primary": ["V7", "V5", "V6", "V3"],
        "direction": "在一个盒中覆盖更多接线结构，尤其增加Bullet类型，减少临时缺一种端子的中断",
        "response": "Ring/Fork/Spade/Bullet/Butt五类覆盖、清晰BOM、按类型和线规分格",
        "boundary": "VOC为同形态本品转移；Bullet增量是配置差异，实际配比是否合理仍需订单和补货验证",
    },
    "B0CGLMXVVX|盒装混装热缩": {
        "primary": ["V5", "V6", "V3", "V2"],
        "direction": "作为通用维修库存覆盖Ring/Fork/Spade/Butt，同时降低缺件、错数和规格配比不适合任务的问题",
        "response": "四类常用端子组合、准确装箱、规格索引、避免串格",
        "boundary": "VOC直接证明常备价值，但四类组合是品类常见配置，不能仅凭评论称为独有差异",
    },
    "B0D8BG67G8|盒装混装热缩-蓝黄": {
        "primary": ["V7", "V6", "V5"],
        "direction": "把压接端子、Bullet和Solder Seal放入同一任务系统，并用可拆小盒提高取用和补充效率",
        "response": "Solder Seal增量类型、可拆取规格盒、按单一线规配置的场景化组套",
        "boundary": "VOC直接证明多类型覆盖和收纳价值；Solder Seal及可拆盒已形成较强配置差异，仍需逐SKU确认BOM",
    },
    "B09N6P4XKR|盒装肩背式": {
        "primary": ["V7", "V4", "V6"],
        "direction": "一次备齐三种线规的三路分接端子，用于空间有限且需要增加支路的维修",
        "response": "三路分接、分规格收纳、插片尺寸和热缩区域说明",
        "boundary": "产品结构支持该方向，但VOC来自铲型父体共享，三路分接任务仍需直接用户验证",
    },
    "B09GFLYFYW|盒装裸端子": {
        "primary": ["V2", "V3", "V7"],
        "direction": "面向需要自行决定绝缘方式的用户，保持导线对中并完成稳定压接",
        "response": "内置导线分隔、Ring/Fork组合、明确后续绝缘责任",
        "boundary": "内置分隔来自原Listing；当前VOC为圆形热缩父体转移，不能证明裸端子用户已感知该优势",
    },
    "B09N6P4XKR|盒装铲型热缩": {
        "primary": ["V4", "V2", "V5", "V3"],
        "direction": "一次备齐公母快拆端，用于车辆、船舶和工作台中需要反复检修的连接",
        "response": "公母配对、多线规覆盖、正确钳口与插片尺寸、压接后拉拽检查",
        "boundary": "VOC直接且样本较大；卖点核心应是可维护连接质量，而不是泛化Waterproof或Brazed-Seam",
    },
    "B09N6P4XKR|盒装铲型热缩-蓝黄": {
        "primary": ["V4", "V5", "V6"],
        "direction": "高数量补充公母快拆端，减少常用规格耗尽并保持分类库存",
        "response": "高数量公母配对、规格配比透明、补货与收纳逻辑",
        "boundary": "本单元使用同父体VOC；数量更多不自动等于更合理，仍需配比消耗数据验证",
    },
    "B0B2JMZXSY|袋装BHT": {
        "primary": ["V1", "V2", "V3"],
        "direction": "在船舶、车辆和户外线路中完成两根导线的密封拼接，并能检查胶层和压接结果",
        "response": "连续胶层、正确插入深度、透明套管检查、单线规补充",
        "boundary": "VOC直接证明环境密封需求，也暴露胶层未覆盖和拉脱风险；IP67必须带正确安装条件",
    },
    "B0B2JMZXSY|袋装叉型热缩": {
        "primary": ["V3", "V1", "V5"],
        "direction": "补充已经耗尽的叉型规格，并确保叉口、线规和密封边界匹配具体接线点",
        "response": "单规格补货、叉口尺寸透明、规格标识、胶层连续性",
        "boundary": "VOC直接样本有限；单规格补货价值成立，但防水与耐久需要实物测试",
    },
    "B0B2JMZXSY|袋装圆形热缩": {
        "primary": ["V1", "V2", "V3", "V5"],
        "direction": "在船舶、拖车、景观照明及电池连接中形成可观察、可验证的长期密封连接",
        "response": "加热后可见胶流、环形端孔径透明、长绝缘覆盖、单规格补货",
        "boundary": "VOC直接证据最强；可宣传用户可感知结果，但不能把个别飓风或一年使用经历写成普遍寿命承诺",
    },
    "B0B2JMZXSY|袋装子弹头": {
        "primary": ["V4", "V5", "V3"],
        "direction": "为可拆卸连接补充单一线规的公母Bullet端，并避免热缩区域影响插拔",
        "response": "配对和插合尺寸说明、单规格补充、加热边界",
        "boundary": "无子弹头直接VOC；快拆价值来自同父体及子弹头盒装，必须标记为转移证据",
    },
    "B0B2JMZXSY|袋装铲型热缩": {
        "primary": ["V4", "V2", "V1", "V5"],
        "direction": "补充特定公母端和线规，用于潮湿环境中可维护且不拉脱的连接",
        "response": "单规格/单性别补货、插合尺寸、压接拉拽检查、胶层密封",
        "boundary": "VOC有直接证据；是否优于竞品取决于插拔力、拉脱力和密封连续性的比较测试",
    },
}


def clean(value):
    return " ".join(str(value or "").split())


def effective_analysis(analysis):
    if analysis.get("analysis_status") == "direct_deep_voc":
        return analysis, "直接VOC"
    parent = analysis.get("parent_shared_reference") or {}
    if parent.get("reviews"):
        return parent, "同父体证据转移"
    if analysis.get("scope_counts", {}).get("family_transfer"):
        return analysis, "同形态本品证据转移"
    return analysis, "证据不足"


def top_labels(source, key, limit=4, exclude=()):
    return [
        f"{item.get('label', '')}({item.get('count', 0)})"
        for item in source.get(key, [])
        if item.get("id") not in exclude and item.get("issue_id") not in exclude
    ][:limit]


def collect_anchors(source, limit=5):
    anchors = []
    seen = set()
    collections = []
    issues = [item for item in source.get("issues", []) if item.get("issue_id") not in {"insufficient", "no_failure"}]
    collections.extend(issues)
    collections.extend(source.get("tasks", [])[:4])
    collections.extend(source.get("scenes", [])[:4])
    collections.extend(source.get("values", [])[:3])
    for group in collections:
        for example in group.get("examples", []):
            review_id = clean(example.get("review_id"))
            quote = clean(example.get("quote"))
            if not review_id or not quote or review_id in seen:
                continue
            seen.add(review_id)
            anchors.append({
                "review_id": review_id,
                "asin": clean(example.get("asin")),
                "rating": example.get("rating", ""),
                "quote": quote,
                "action": clean(example.get("action")),
                "result": clean(example.get("result")),
                "root_cause": clean(example.get("root_cause_chain")),
            })
            if len(anchors) >= limit:
                return anchors
    return anchors


def render_html(rows, category_counts, output):
    parts = [
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>",
        "<title>热缩接线端子 22父体VOC差异化卖点分类汇总</title>",
        "<style>body{font-family:Arial,'Microsoft YaHei',sans-serif;margin:32px;color:#182026;line-height:1.55}"
        "h1,h2{color:#123b4a}table{border-collapse:collapse;width:100%;margin:16px 0 28px}"
        "th,td{border:1px solid #c8d4d9;padding:8px;vertical-align:top}th{background:#155e75;color:white}"
        ".note{background:#fff7dd;border-left:4px solid #d89b24;padding:12px}.direct{color:#137333;font-weight:bold}"
        ".transfer{color:#9a6700;font-weight:bold}</style></head><body>",
        "<h1>热缩接线端子 22父体VOC差异化卖点分类汇总</h1>",
        "<div class='note'>本表汇总的是VOC证明的用户任务、痛点和价值方向，不等同于已经验证的竞品差异。产品事实、竞品比较和实物测试仍需单独过门。</div>",
        "<h2>分类总览</h2><table><tr><th>分类</th><th>定义</th><th>涉及父体单元</th></tr>",
    ]
    for code, (name, definition) in CATEGORIES.items():
        parts.append(f"<tr><td>{code} {html.escape(name)}</td><td>{html.escape(definition)}</td><td>{category_counts.get(code, 0)}</td></tr>")
    parts.append("</table><h2>22个父体单元</h2><table><tr><th>父ASIN</th><th>品类</th><th>证据</th><th>分类</th><th>VOC差异化方向</th><th>产品回应候选</th><th>边界</th><th>场景/任务/问题</th></tr>")
    for row in rows:
        cls = "direct" if row["evidence_type"] == "直接VOC" else "transfer"
        parts.append(
            "<tr>"
            f"<td>{html.escape(row['parent_asin'])}</td><td>{html.escape(row['category'])}</td>"
            f"<td class='{cls}'>{html.escape(row['evidence_type'])}<br>直接{row['direct_reviews']}条</td>"
            f"<td>{html.escape(row['category_labels'])}</td><td>{html.escape(row['direction'])}</td>"
            f"<td>{html.escape(row['response'])}</td><td>{html.escape(row['boundary'])}</td>"
            f"<td>场景：{html.escape(row['top_scenes'])}<br>任务：{html.escape(row['top_tasks'])}<br>问题：{html.escape(row['top_issues'])}</td>"
            "</tr>"
        )
    parts.append("</table></body></html>")
    output.write_text("".join(parts), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voc-data", required=True)
    parser.add_argument("--listing-data", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    voc = json.loads(Path(args.voc_data).read_text(encoding="utf-8"))["analyses"]
    listing = json.loads(Path(args.listing_data).read_text(encoding="utf-8"))
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    listing_by_unit = defaultdict(list)
    for item in listing["listings"]:
        listing_by_unit[f"{item['父ASIN']}|{item['品类']}"].append(item)

    rows = []
    anchor_rows = []
    category_counts = Counter()
    for analysis in voc:
        unit_id = analysis["unit_id"]
        direction = PARENT_DIRECTIONS[unit_id]
        source, evidence_type = effective_analysis(analysis)
        codes = direction["primary"]
        category_counts.update(codes)
        current_phrases = sorted({
            evidence.get("phrase", "")
            for item in listing_by_unit.get(unit_id, [])
            for evidence in item.get("highlight_evidence", [])
            if evidence.get("phrase_class") == "differentiated_selling_point" and evidence.get("phrase")
        })
        scopes = analysis.get("scope_counts", {})
        anchors = collect_anchors(source)
        row = {
            "unit_id": unit_id,
            "parent_asin": analysis["parent_asin"],
            "category": analysis["category"],
            "evidence_type": evidence_type,
            "direct_reviews": scopes.get("direct", 0),
            "parent_shared_reviews": scopes.get("parent_shared", 0),
            "family_transfer_reviews": scopes.get("family_transfer", 0),
            "competitor_reviews": scopes.get("family_competitor", 0),
            "category_codes": " / ".join(codes),
            "category_labels": "；".join(f"{code} {CATEGORIES[code][0]}" for code in codes),
            "direction": direction["direction"],
            "response": direction["response"],
            "boundary": direction["boundary"],
            "current_differentiator_phrases": "；".join(current_phrases) or "暂无已验证英文差异短语",
            "top_scenes": "；".join(top_labels(source, "scenes")) or "信息不足",
            "top_tasks": "；".join(top_labels(source, "tasks")) or "信息不足",
            "top_values": "；".join(top_labels(source, "values")) or "信息不足",
            "top_issues": "；".join(top_labels(source, "issues", exclude=("insufficient", "no_failure"))) or "信息不足",
            "anchor_ids": "；".join(anchor["review_id"] for anchor in anchors) or "无",
        }
        rows.append(row)
        for anchor in anchors:
            anchor_rows.append({
                "父ASIN": analysis["parent_asin"],
                "品类": analysis["category"],
                "证据类型": evidence_type,
                **anchor,
            })

    workbook = Workbook()
    overview = workbook.active
    overview.title = "分类总览"
    overview.append(["分类代码", "分类名称", "VOC定义", "涉及父体单元数"])
    for code, (name, definition) in CATEGORIES.items():
        overview.append([code, name, definition, category_counts.get(code, 0)])
    overview.append([])
    overview.append(["口径", "说明"])
    overview.append(["VOC差异化方向", "评论证明用户为什么在意，不自动证明产品相对竞品独有"])
    overview.append(["直接VOC", "该父体品类存在本品直接评论"])
    overview.append(["证据转移", "只支持需求方向，不支持该父体发生率或已验证卖点"])

    summary = workbook.create_sheet("22个父体汇总")
    headers = [
        "父ASIN", "品类", "证据类型", "直接评论", "同父体共享", "同形态转移", "竞品评论",
        "VOC分类", "VOC差异化方向", "产品回应候选", "当前英文差异短语", "Top场景", "Top任务",
        "Top价值", "Top问题", "证据边界", "Review ID锚点",
    ]
    summary.append(headers)
    for row in rows:
        summary.append([
            row["parent_asin"], row["category"], row["evidence_type"], row["direct_reviews"],
            row["parent_shared_reviews"], row["family_transfer_reviews"], row["competitor_reviews"],
            row["category_labels"], row["direction"], row["response"], row["current_differentiator_phrases"],
            row["top_scenes"], row["top_tasks"], row["top_values"], row["top_issues"], row["boundary"], row["anchor_ids"],
        ])

    anchors_sheet = workbook.create_sheet("VOC证据锚点")
    anchor_headers = ["父ASIN", "品类", "证据类型", "review_id", "asin", "rating", "quote", "action", "result", "root_cause"]
    anchors_sheet.append(anchor_headers)
    for anchor in anchor_rows:
        anchors_sheet.append([anchor.get(key, "") for key in anchor_headers])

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
            width = min(max(len(clean(cell.value)) for cell in column) + 2, 48)
            sheet.column_dimensions[letter].width = max(width, 12)

    xlsx_path = output_dir / "热缩接线端子_22父体VOC差异化卖点分类汇总.xlsx"
    workbook.save(xlsx_path)

    md = [
        "# 热缩接线端子 22父体VOC差异化卖点分类汇总",
        "",
        "> 本表汇总VOC证明的任务、痛点和价值方向，不等同于已经验证的竞品差异。",
        "",
        "| 父ASIN | 品类 | 证据 | VOC分类 | 差异化方向 | 产品回应候选 | 边界 |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        values = [
            row["parent_asin"], row["category"], row["evidence_type"], row["category_labels"],
            row["direction"], row["response"], row["boundary"],
        ]
        md.append("| " + " | ".join(value.replace("|", "/") for value in values) + " |")
    md_path = output_dir / "热缩接线端子_22父体VOC差异化卖点分类汇总.md"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    render_html(rows, category_counts, output_dir / "热缩接线端子_22父体VOC差异化卖点分类汇总.html")

    print(json.dumps({
        "parent_units": len(rows),
        "direct_units": sum(row["evidence_type"] == "直接VOC" for row in rows),
        "transfer_units": sum(row["evidence_type"] != "直接VOC" for row in rows),
        "anchor_rows": len(anchor_rows),
        "category_counts": category_counts,
        "workbook": str(xlsx_path),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

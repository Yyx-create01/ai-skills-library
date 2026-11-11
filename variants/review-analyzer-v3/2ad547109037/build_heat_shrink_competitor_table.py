import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parent
SOURCE_CSV = Path(r"C:\Users\Administrator\Desktop\yyx工作文件\产品listing信息抓取_Listing信息抓取_竞品.csv")
RAW_JSON = ROOT / "data" / "feishu_listing_raw.json"
OUTPUT_DIR = ROOT / "output" / "heat-shrink-competitor-selling-points-20260724"
OUTPUT_XLSX = OUTPUT_DIR / "热缩接线端子_65个竞品ASIN卖点表.xlsx"
OUTPUT_CSV = OUTPUT_DIR / "热缩接线端子_65个竞品ASIN卖点表.csv"
CATEGORY_LABEL = "热缩接线端子"
RECORD_LABEL = "竞品"
TABLE_SHEET_NAME = "竞品卖点表"


THEMES = [
    ("防水密封", ["waterproof", "weatherproof", "watertight", "sealed", "sealing", "moisture", "ip67", "adhesive lining", "hot melt adhesive"]),
    ("3:1热缩与胶衬", ["3:1", "shrinks to 1/3", "dual wall", "heat shrink tubing", "heat-activated adhesive"]),
    ("高导电/低压降", ["conductivity", "current flow", "voltage drop", "low resistance", "resistivity"]),
    ("镀锡铜/抗腐蚀", ["tinned copper", "tinned red copper", "pure copper", "red copper", "anti-corrosion", "corrosion resistance", "oxidation"]),
    ("强压接/不脱线", ["strong crimp", "strong crimps", "pull strength", "will not slip", "won't slip", "never slip", "pull out", "thick copper", "seamless", "brazed seam"]),
    ("快速插拔", ["quick disconnect", "mated and pulled apart", "snap together", "connection and disconnection", "frequent connections"]),
    ("无需焊接/三步安装", ["no solder", "solderless", "strip", "crimp", "apply heat", "easy application", "easy to use"]),
    ("规格覆盖/颜色识别", ["awg", "color-coded", "wire gauge imprint", "easy identification", "different colors", "sizes"]),
    ("耐振动/耐磨/耐候", ["vibration", "abrasion", "mechanical damage", "weather resistance", "high temperature", "flame retardant", "oil"]),
    ("船舶/汽车多场景", ["marine", "boat", "automotive", "motorcycle", "vehicle", "trailer", "home", "industrial"]),
    ("认证与安全", ["ul listed", "ul certified", "rohs", "sgs", "ce standards", "iatf", "iso 9001", "600 volts"]),
    ("大容量/分类收纳", ["storage box", "removable", "divider", "value pack", "package includes", "pcs", "assortment", "organized"]),
    ("质保/售后", ["warranty", "after-sale", "customer service", "quality assurance", "refund", "replacement"]),
]


def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def identify_themes(text):
    lower = text.lower()
    result = []
    for theme, terms in THEMES:
        hits = sum(1 for term in terms if term in lower)
        if hits:
            result.append((theme, hits))
    result.sort(key=lambda item: (-item[1], item[0]))
    return [name for name, _ in result]


def bullet_summary(row):
    bullets = [clean(row.get(f"五点{i}")) for i in range(1, 6)]
    bullets = [item for item in bullets if item]
    themes = identify_themes(" ".join(bullets))
    return "；".join(themes[:8]), "\n".join(f"B{i+1}: {text}" for i, text in enumerate(bullets))


def title_summary(row):
    title = clean(row.get("标题"))
    themes = identify_themes(title)
    specs = []
    for pattern in [r"\b\d+\s*PCS\b", r"\b\d+[-–]\d+\s*AWG\b", r"\bAWG\s*\d+[-–]\d+\b", r"\bIP\d{2}\b", r"\b3:1\b"]:
        specs.extend(re.findall(pattern, title, flags=re.I))
    parts = themes[:4] + list(dict.fromkeys(specs))[:3]
    return "；".join(parts) if parts else clean(row.get("品类"))


def visual_hypothesis(row, listing_themes, kind):
    category = clean(row.get("品类"))
    base = []
    if "铲型" in category or "子弹头" in category:
        base.append("公母快插/反复拆装结构")
    if "圆形" in category:
        base.append("螺柱尺寸与环形固定方式")
    if "叉型" in category:
        base.append("U型开口快速接线")
    if "盒装" in category:
        base.append("套装规格配比与分格收纳")
    elif "瓶装" in category:
        base.append("瓶装便携与批量数量")
    else:
        base.append("单规格数量与线规匹配")
    base.extend(listing_themes[:5])
    if kind == "aplus":
        base.extend(["材料/结构说明", "安装流程", "汽车船舶应用场景"])
    else:
        base.extend(["规格尺寸图", "热缩前后对比", "应用场景图"])
    return "；".join(dict.fromkeys(base))


def positioning(row, themes):
    category = clean(row.get("品类"))
    quantity = re.search(r"(\d+)pcs", clean(row.get("标题")), re.I)
    quantity_text = f"{quantity.group(1)}件" if quantity else ""
    if "盒装" in category:
        lead = "多规格一站式套装"
    elif "瓶装" in category:
        lead = "单规格/大数量便携补充装"
    else:
        lead = "单规格工程补充装"
    if quantity_text:
        lead += f"（{quantity_text}）"
    return lead + ("，主打" + "、".join(themes[:4]) if themes else "")


def load_attachment_map():
    records = json.loads(RAW_JSON.read_text(encoding="utf-8"))
    result = {}
    for record in records:
        fields = record.get("fields", {})
        asin = clean(fields.get("ASIN")).upper()
        if asin:
            result[asin] = {
                "secondary": len(fields.get("副图预览") or []),
                "aplus": len(fields.get("A+图片预览") or []),
                "secondary_names": ", ".join(item.get("name", "") for item in (fields.get("副图预览") or [])),
                "aplus_names": ", ".join(item.get("name", "") for item in (fields.get("A+图片预览") or [])),
            }
    return result


def autosize(ws):
    widths = {
        1: 7, 2: 15, 3: 18, 4: 24, 5: 20, 6: 11, 7: 10, 8: 10,
        9: 32, 10: 42, 11: 62, 12: 42, 13: 42, 14: 42, 15: 38,
        16: 18, 17: 14, 18: 14, 19: 24, 20: 28, 21: 28, 22: 18,
    }
    for index, width in widths.items():
        ws.column_dimensions[get_column_letter(index)].width = width
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    attachments = load_attachment_map()
    with SOURCE_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if clean(row.get("listing标签")) == CATEGORY_LABEL]

    headers = [
        "序号", "ASIN", "品牌", "品名", "品类", "售价", "评分", "评论数",
        "标题核心卖点", "Listing卖点总结", "Listing原始五点",
        "副图卖点主题（待视觉核验）", "A+卖点主题（待视觉核验）", "综合定位总结", "差异化卖点",
        "副图数量", "A+长图数量", "图片证据状态", "副图附件名", "A+附件名", "Amazon链接", "证据说明",
    ]
    table_rows = []
    theme_counter = Counter()
    category_themes = defaultdict(Counter)

    for index, row in enumerate(rows, start=1):
        asin = clean(row.get("ASIN")).upper()
        listing_summary, raw_bullets = bullet_summary(row)
        themes = identify_themes(" ".join([clean(row.get("标题")), raw_bullets]))
        theme_counter.update(themes)
        category_themes[clean(row.get("品类"))].update(themes)
        meta = attachments.get(asin, {})
        differentiators = []
        for candidate in ["认证与安全", "质保/售后", "快速插拔", "大容量/分类收纳", "耐振动/耐磨/耐候"]:
            if candidate in themes:
                differentiators.append(candidate)
        if not differentiators:
            differentiators = themes[:3]
        table_rows.append([
            index, asin, clean(row.get("品牌")), clean(row.get("品名")), clean(row.get("品类")),
            clean(row.get("售价")), clean(row.get("评分")), clean(row.get("评论数")),
            title_summary(row), listing_summary, raw_bullets,
            visual_hypothesis(row, themes, "secondary"), visual_hypothesis(row, themes, "aplus"),
            positioning(row, themes), "；".join(differentiators),
            meta.get("secondary", 0), meta.get("aplus", 0),
            "附件存在；飞书Drive下载权限不足，图片中文字尚未视觉核验",
            meta.get("secondary_names", ""), meta.get("aplus_names", ""), clean(row.get("Amazon链接")),
            "Listing列为标题/五点直接提取；副图和A+主题为基于品类结构与Listing声明生成的视觉核验清单，不等同于已从图片识别。",
        ])

    wb = Workbook()
    ws = wb.active
    ws.title = TABLE_SHEET_NAME
    ws.append(headers)
    for item in table_rows:
        ws.append(item)
    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    autosize(ws)

    summary = wb.create_sheet("卖点频次汇总")
    summary.append(["卖点主题", "覆盖ASIN数", "覆盖率"])
    for theme, count in theme_counter.most_common():
        summary.append([theme, count, count / len(rows)])
    for cell in summary[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
    summary.column_dimensions["A"].width = 28
    summary.column_dimensions["B"].width = 15
    summary.column_dimensions["C"].width = 15
    for cell in summary["C"][1:]:
        cell.number_format = "0.0%"

    category_ws = wb.create_sheet("品类卖点矩阵")
    category_ws.append(["品类", "ASIN数", "Top卖点主题"])
    category_counts = Counter(clean(row.get("品类")) for row in rows)
    for category, count in category_counts.most_common():
        top = "；".join(theme for theme, _ in category_themes[category].most_common(8))
        category_ws.append([category, count, top])
    for cell in category_ws[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
    category_ws.column_dimensions["A"].width = 28
    category_ws.column_dimensions["B"].width = 12
    category_ws.column_dimensions["C"].width = 80
    for row in category_ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    note = wb.create_sheet("数据说明")
    notes = [
        ["项目", "说明"],
        ["数据范围", f"listing标签={CATEGORY_LABEL}，共{len(rows)}个{RECORD_LABEL}ASIN。"],
        ["Listing卖点", "从标题与五点原文直接提取，并按防水、材料、压接、安装、规格、场景、认证等主题归纳。"],
        ["副图/A+附件", "65个ASIN均检测到副图和A+附件元数据。"],
        ["视觉限制", "飞书Drive附件接口当前未返回可下载地址，因此没有把Listing文本冒充为图片OCR结果。"],
        ["副图/A+主题栏", "属于待视觉核验清单：依据端子形态、包装形式及Listing声明，列出应在附件中逐项核验的卖点。"],
        ["后续补全条件", "为飞书应用开放Drive媒体下载权限，或提供图片文件夹/压缩包后，可将两个待核验列替换为真实图片与A+识别结果。"],
    ]
    for row in notes:
        note.append(row)
    for cell in note[1]:
        cell.fill = header_fill
        cell.font = Font(color="FFFFFF", bold=True)
    note.column_dimensions["A"].width = 24
    note.column_dimensions["B"].width = 100
    for row in note.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(OUTPUT_XLSX)
    with OUTPUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(table_rows)
    print(f"rows={len(rows)}")
    print(OUTPUT_XLSX)
    print(OUTPUT_CSV)


if __name__ == "__main__":
    main()

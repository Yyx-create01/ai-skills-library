from __future__ import annotations

import shutil
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
SOURCE_BOOK = (
    ROOT
    / "output"
    / "绝缘接线端子_父体深挖_20260722"
    / "绝缘接线端子_listing文案优化_父体深挖重审版_20260722.xlsx"
)
OUTPUT_DIR = ROOT / "output" / "绝缘接线端子_父体深挖_20260722"
OUTPUT_BOOK = OUTPUT_DIR / "绝缘接线端子_listing文案优化_产品事实确认版_20260723.xlsx"
OUTPUT_SUMMARY = OUTPUT_DIR / "绝缘接线端子_产品事实确认说明_20260723.md"
EVIDENCE_DIR = OUTPUT_DIR / "产品事实图片证据_20260723"

SOURCE_FERRULE_IMAGE = Path(
    r"C:\Users\ADMINI~1\AppData\Local\Temp\codex-clipboard-4a8d0c05-a038-4be1-a0bc-393a72e08320.png"
)
SOURCE_SPADE_IMAGE = Path(
    r"C:\Users\ADMINI~1\AppData\Local\Temp\codex-clipboard-71f7ed2b-3c33-4500-9b9d-3376511ba323.png"
)
FERRULE_IMAGE = EVIDENCE_DIR / "B0BZNJTYYC_5000PCS_12规格矩阵.png"
SPADE_IMAGE = EVIDENCE_DIR / "B0G34M5H1S_盒装尼龙铲型公母数量矩阵.png"


FERRULE_MATRIX = [
    ("AWG 7", "Brown", 80, 0.82, 0.47),
    ("AWG 10", "Green", 120, 0.78, 0.47),
    ("AWG 12", "Orange", 200, 0.70, 0.35),
    ("AWG 14", "Blue", 300, 0.66, 0.39),
    ("AWG 14", "Gray", 300, 0.59, 0.31),
    ("AWG 16", "Red", 400, 0.66, 0.39),
    ("AWG 16", "Black", 400, 0.59, 0.31),
    ("AWG 18", "Red", 500, 0.66, 0.39),
    ("AWG 18", "Yellow", 600, 0.59, 0.31),
    ("AWG 20", "Gray", 600, 0.62, 0.39),
    ("AWG 20", "Blue", 700, 0.55, 0.31),
    ("AWG 22", "White", 800, 0.55, 0.31),
]


BOXED_SPADE_MATRIX = {
    "B0G34NN9JY": {
        "total": 120,
        "female_total": 60,
        "male_total": 60,
        "Blue 16-14 AWG": (30, 30),
        "Red 22-16 AWG": (20, 20),
        "Yellow 12-10 AWG": (10, 10),
    },
    "B0G34JWG2W": {
        "total": 220,
        "female_total": 110,
        "male_total": 110,
        "Blue 16-14 AWG": (50, 50),
        "Red 22-16 AWG": (40, 40),
        "Yellow 12-10 AWG": (20, 20),
    },
    "B0G34K91Y3": {
        "total": 420,
        "female_total": 210,
        "male_total": 210,
        "Blue 16-14 AWG": (90, 90),
        "Red 22-16 AWG": (80, 80),
        "Yellow 12-10 AWG": (40, 40),
    },
}


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
OK_FILL = PatternFill("solid", fgColor="E2F0D9")
WARNING_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN = Side(style="thin", color="D9E2F3")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def clean(value) -> str:
    return "" if value is None else str(value).strip()


def headers(ws) -> dict[str, int]:
    return {clean(cell.value): index for index, cell in enumerate(ws[1], start=1)}


def copy_evidence_images() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_FERRULE_IMAGE, FERRULE_IMAGE)
    shutil.copy2(SOURCE_SPADE_IMAGE, SPADE_IMAGE)


def update_child_copy(wb) -> None:
    ws = wb["子ASIN最终文案"]
    h = headers(ws)
    exact_mix = (
        "EXACT 5000PCS MIX: AWG 7 brown 80, AWG 10 green 120, AWG 12 orange 200, "
        "AWG 14 blue/gray 300 each, AWG 16 red/black 400 each, AWG 18 red 500/yellow 600, "
        "AWG 20 gray 600/blue 700, AWG 22 white 800"
    )
    for row in range(2, ws.max_row + 1):
        asin = clean(ws.cell(row, h["ASIN"]).value)
        if asin == "B0BZNJTYYC":
            ws.cell(row, h["五点一"], exact_mix)
            ws.cell(row, h["待确认项"], "12规格及数量矩阵已由用户图片确认；仍待确认套管金属材质/镀层及推荐压线钳压型")
            ws.cell(row, h["发布状态"], "可发布候选；5000PCS完整规格与数量矩阵已确认")
            ws.cell(row, h["VOC使用结论"], clean(ws.cell(row, h["VOC使用结论"]).value) + "；产品事实层新增用户确认的5000PCS规格图片")
        elif asin == "B0BB19M3G3":
            ws.cell(row, h["新标题"], "haisstronica 1000PCS Wire Ferrules, AWG 20 / 0.75mm², Red")
            ws.cell(row, h["标题字符数"], len(clean(ws.cell(row, h["新标题"]).value)))
            ws.cell(row, h["标题校验"], "OK")
            ws.cell(row, h["五点一"], "1000-PIECE REFILL: Includes red AWG 20 / 0.75mm² insulated wire ferrules for repeated cord-end preparation in repair, assembly, and panel work")
            ws.cell(row, h["五点二"], "MATCH THE CONDUCTOR: Use this single-gauge refill with AWG 20 / 0.75mm² wire and confirm the conductor cross-section before production use")
            ws.cell(row, h["待确认项"], "AWG20 / 0.75mm²口径已由用户确认；仍待确认套管金属材质/镀层及推荐压线钳压型")
            ws.cell(row, h["发布状态"], "可发布候选；AWG20 / 0.75mm²规格口径已确认")
            ws.cell(row, h["VOC使用结论"], clean(ws.cell(row, h["VOC使用结论"]).value) + "；产品事实层由用户确认AWG20对应页面公制口径0.75mm²")
        elif asin in BOXED_SPADE_MATRIX:
            matrix = BOXED_SPADE_MATRIX[asin]
            detail = (
                f"数量矩阵已确认：Female {matrix['female_total']} / Male {matrix['male_total']}；"
                f"Blue 16-14 AWG {matrix['Blue 16-14 AWG'][0]}F/{matrix['Blue 16-14 AWG'][1]}M；"
                f"Red 22-16 AWG {matrix['Red 22-16 AWG'][0]}F/{matrix['Red 22-16 AWG'][1]}M；"
                f"Yellow 12-10 AWG {matrix['Yellow 12-10 AWG'][0]}F/{matrix['Yellow 12-10 AWG'][1]}M"
            )
            ws.cell(row, h["待确认项"], detail + "；如需写tinned copper、corrosion resistance或heat resistance，仍需规格书/测试证明")
            ws.cell(row, h["发布状态"], "可发布候选；盒装公母及三线规数量矩阵已确认")
            ws.cell(row, h["VOC使用结论"], clean(ws.cell(row, h["VOC使用结论"]).value) + "；产品事实层新增用户确认的盒装公母数量矩阵")

        if asin in {"B0BZNJTYYC", "B0BB19M3G3"} | set(BOXED_SPADE_MATRIX):
            bullets = [clean(ws.cell(row, h[f"五点{x}"]).value) for x in "一二三四五"]
            ws.cell(
                row,
                h["Bullet字符数检查"],
                "; ".join(
                    f"B{index} {len(text)} {'OK' if 10 <= len(text) <= 255 and text[-1] not in '.;:!?' else 'FAIL'}"
                    for index, text in enumerate(bullets, start=1)
                ),
            )


def update_parent_template(wb) -> None:
    ws = wb["父ASIN文案模板"]
    h = headers(ws)
    ferrule_matrix_text = (
        "5000PCS盒装已确认：AWG7 80；AWG10 120；AWG12 200；AWG14蓝/灰各300；"
        "AWG16红/黑各400；AWG18红500/黄600；AWG20灰600/蓝700；AWG22白800。"
        "袋装子体已确认AWG20 / 0.75mm²"
    )
    boxed_matrix_text = (
        "120PCS=60F/60M（蓝30/30、红20/20、黄10/10）；"
        "220PCS=110F/110M（蓝50/50、红40/40、黄20/20）；"
        "420PCS=210F/210M（蓝90/90、红80/80、黄40/40）"
    )
    for row in range(2, ws.max_row + 1):
        parent = clean(ws.cell(row, h["父ASIN"]).value)
        if parent == "B0BB1K6MR6":
            ws.cell(row, h["Title结构模板"], "Mixed box: haisstronica [PCS] Wire Ferrule Kit, [AWG Range], [Type Count]；Single refill: haisstronica [PCS] Wire Ferrules, [AWG / mm²], [Color]")
            ws.cell(row, h["父体共享产品事实"], ferrule_matrix_text)
            ws.cell(row, h["子体必须替换的变量"], "PCS；AWG范围或AWG/mm²；颜色；包装；盒装规格和数量矩阵")
            ws.cell(row, h["证据状态"], clean(ws.cell(row, h["证据状态"]).value) + "；产品规格矩阵已由用户图片确认")
            ws.cell(row, h["待确认项"], "套管金属材质/镀层和推荐压线钳压型")
        elif parent == "B0G34M5H1S":
            ws.cell(row, h["父体共享产品事实"], boxed_matrix_text)
            ws.cell(row, h["证据状态"], clean(ws.cell(row, h["证据状态"]).value) + "；120/220/420PCS公母数量矩阵已由用户图片确认")
            ws.cell(row, h["待确认项"], "数量矩阵已确认；仅材料、耐腐蚀、耐热等强声明仍需规格书或测试证明")


def add_confirmed_fact_sheet(wb) -> None:
    if "产品事实确认" in wb.sheetnames:
        del wb["产品事实确认"]
    ws = wb.create_sheet("产品事实确认", 0)
    headers_row = ["父ASIN", "ASIN", "产品", "规格/颜色", "数量", "Female", "Male", "总长(in)", "金属管长(in)", "确认结论", "证据文件"]
    ws.append(headers_row)
    for awg, color, qty, total_len, metal_len in FERRULE_MATRIX:
        ws.append(["B0BB1K6MR6", "B0BZNJTYYC", "5000PCS Wire Ferrule Kit", f"{awg} {color}", qty, "", "", total_len, metal_len, "用户图片确认", str(FERRULE_IMAGE)])
    ws.append(["B0BB1K6MR6", "B0BB19M3G3", "AWG20 Red Wire Ferrules", "AWG 20 / 0.75mm²", 1000, "", "", "", "", "用户明确确认0.75mm²为页面公制口径", "用户文字确认"])
    for asin, matrix in BOXED_SPADE_MATRIX.items():
        for spec in ["Blue 16-14 AWG", "Red 22-16 AWG", "Yellow 12-10 AWG"]:
            female, male = matrix[spec]
            ws.append(["B0G34M5H1S", asin, f"{matrix['total']}PCS Boxed Nylon Spade Kit", spec, female + male, female, male, "", "", "用户图片确认", str(SPADE_IMAGE)])

    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
    widths = {1: 15, 2: 15, 3: 32, 4: 25, 5: 12, 6: 12, 7: 12, 8: 14, 9: 16, 10: 35, 11: 90}
    for column, width in widths.items():
        ws.column_dimensions[get_column_letter(column)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:K{ws.max_row}"

    image_start = ws.max_row + 3
    ws.cell(image_start, 1, "原始图片证据：B0BZNJTYYC 5000PCS规格矩阵")
    ws.cell(image_start, 1).font = Font(bold=True, color="1F4E78")
    ferrule_img = ExcelImage(str(FERRULE_IMAGE))
    ferrule_img.width = 650
    ferrule_img.height = 650
    ws.add_image(ferrule_img, f"A{image_start + 1}")

    second_start = image_start + 36
    ws.cell(second_start, 1, "原始图片证据：盒装尼龙铲型公母数量矩阵")
    ws.cell(second_start, 1).font = Font(bold=True, color="1F4E78")
    spade_img = ExcelImage(str(SPADE_IMAGE))
    spade_img.width = 671
    spade_img.height = 439
    ws.add_image(spade_img, f"A{second_start + 1}")


def update_claim_ledger(wb) -> None:
    ws = wb["声明边界账本"]
    h = headers(ws)
    confirmed_rows = [
        ["B0BB1K6MR6", "管型绝缘", "B0BZNJTYYC 5000PCS完整12规格与数量矩阵", "已确认", "用户产品规格图片", "产品事实确认Sheet及原图", "可写入Bullet和规格图；材料/镀层仍独立待确认"],
        ["B0BB1K6MR6", "管型绝缘", "B0BB19M3G3 AWG20 / 0.75mm²", "已确认", "用户明确确认", "用户文字确认", "可写入Title和Bullet；按用户确认的产品页面口径使用"],
        ["B0G34M5H1S", "盒装尼龙铲型", "120/220/420PCS公母及三线规数量矩阵", "已确认", "用户产品数量图片", "产品事实确认Sheet及原图", "可写入各子体Bullet 1；不证明材料、耐腐蚀或耐热"],
    ]
    for values in confirmed_rows:
        ws.append(values)
        row = ws.max_row
        for cell in ws[row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(row, h["状态"]).fill = OK_FILL
    ws.auto_filter.ref = ws.dimensions


def update_risk_sheet(wb) -> None:
    ws = wb["校验与风险"]
    rows = [
        ["B0BZNJTYYC", "B0BB1K6MR6", "产品事实", "5000PCS规格矩阵", "12项合计5000PCS", "已由用户图片确认", "已写入Bullet 1和产品事实确认Sheet"],
        ["B0BB19M3G3", "B0BB1K6MR6", "产品事实", "AWG/mm²口径", "AWG20 / 0.75mm²", "已由用户明确确认", "已写入Title和Bullet 1-2"],
        ["B0G34NN9JY", "B0G34M5H1S", "产品事实", "120PCS数量矩阵", "60F/60M", "已由用户图片确认", "现有Bullet数量与图片一致"],
        ["B0G34JWG2W", "B0G34M5H1S", "产品事实", "220PCS数量矩阵", "110F/110M", "已由用户图片确认", "现有Bullet数量与图片一致"],
        ["B0G34K91Y3", "B0G34M5H1S", "产品事实", "420PCS数量矩阵", "210F/210M", "已由用户图片确认", "现有Bullet数量与图片一致"],
    ]
    for values in rows:
        ws.append(values)
        for cell in ws[ws.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(ws.max_row, 6).fill = OK_FILL
    ws.auto_filter.ref = ws.dimensions


def validate(wb) -> None:
    ws = wb["子ASIN最终文案"]
    h = headers(ws)
    failures = []
    for row in range(2, ws.max_row + 1):
        title = clean(ws.cell(row, h["新标题"]).value)
        highlight = clean(ws.cell(row, h["新亮点"]).value)
        bullets = [clean(ws.cell(row, h[f"五点{x}"]).value) for x in "一二三四五"]
        if not (
            len(title) < 75
            and len(highlight) <= 125
            and not any(mark in highlight for mark in ".!?")
            and all(10 <= len(text) <= 255 and text[-1] not in ".;:!?" for text in bullets)
        ):
            failures.append(clean(ws.cell(row, h["ASIN"]).value))
    if failures:
        raise RuntimeError(f"Copy validation failed: {failures}")


def main() -> None:
    copy_evidence_images()
    wb = load_workbook(SOURCE_BOOK)
    update_child_copy(wb)
    update_parent_template(wb)
    add_confirmed_fact_sheet(wb)
    update_claim_ledger(wb)
    update_risk_sheet(wb)
    validate(wb)
    wb.save(OUTPUT_BOOK)

    summary = f"""# 绝缘接线端子产品事实确认说明

## 已确认事实

- B0BB19M3G3：规格口径确认为 `AWG 20 / 0.75mm²`
- B0BZNJTYYC：12项规格与数量矩阵已确认，合计5000PCS
- B0G34NN9JY：120PCS = 60 Female + 60 Male
- B0G34JWG2W：220PCS = 110 Female + 110 Male
- B0G34K91Y3：420PCS = 210 Female + 210 Male

## 文案更新

- B0BZNJTYYC Bullet 1 已替换为完整5000PCS数量矩阵
- B0BB19M3G3 Title与Bullet 1-2已加入AWG20 / 0.75mm²
- 三个盒装尼龙铲型子体原有数量与图片一致，已移除数量待确认状态
- 材料、镀层、corrosion resistance、heat resistance和电气额定值仍未由本次图片证明，继续保持保守表达

最终文件：`{OUTPUT_BOOK.name}`
图片证据目录：`{EVIDENCE_DIR}`
"""
    OUTPUT_SUMMARY.write_text(summary, encoding="utf-8")
    print(OUTPUT_BOOK)
    print(OUTPUT_SUMMARY)


if __name__ == "__main__":
    main()

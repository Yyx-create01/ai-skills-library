from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, PatternFill, Side


ROOT = Path(__file__).resolve().parents[1]
SOURCE_BOOK = (
    ROOT
    / "output"
    / "绝缘接线端子_父体深挖_20260722"
    / "绝缘接线端子_listing文案优化_产品事实确认版_20260723.xlsx"
)
OUTPUT_DIR = ROOT / "output" / "绝缘接线端子_父体深挖_20260722"
OUTPUT_BOOK = OUTPUT_DIR / "绝缘接线端子_listing文案优化_最终确认版_20260724.xlsx"
OUTPUT_SUMMARY = OUTPUT_DIR / "绝缘接线端子_最终确认说明_20260724.md"


OK_FILL = PatternFill("solid", fgColor="E2F0D9")
THIN = Side(style="thin", color="D9E2F3")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


CONFIRMED = {
    "B0GYDM155L": {
        "pcs": "960PCS",
        "material": "Tinned Brass",
        "title": "haisstronica 960PCS Tinned Brass Spade Terminal Kit, 2.8/4.8/6.3mm",
    },
    "B0GYDY6GWR": {
        "pcs": "360PCS",
        "material": "Tinned Brass",
        "title": "haisstronica 360PCS Tinned Brass Spade Terminal Kit, 2.8/4.8/6.3mm",
    },
}


def clean(value) -> str:
    return "" if value is None else str(value).strip()


def headers(ws) -> dict[str, int]:
    return {clean(cell.value): index for index, cell in enumerate(ws[1], start=1)}


def update_children(wb) -> None:
    ws = wb["子ASIN最终文案"]
    h = headers(ws)
    for row in range(2, ws.max_row + 1):
        asin = clean(ws.cell(row, h["ASIN"]).value)
        if asin not in CONFIRMED:
            continue
        fact = CONFIRMED[asin]
        ws.cell(row, h["新标题"], fact["title"])
        ws.cell(row, h["标题字符数"], len(fact["title"]))
        ws.cell(row, h["标题校验"], "OK")
        ws.cell(
            row,
            h["待确认项"],
            f"{fact['pcs']}和{fact['material']}已由用户确认；护套实际材质及每尺寸公母/护套数量仅在页面需披露时继续确认",
        )
        ws.cell(row, h["发布状态"], f"可发布候选；{fact['pcs']} {fact['material']}已确认")
        ws.cell(
            row,
            h["VOC使用结论"],
            clean(ws.cell(row, h["VOC使用结论"]).value)
            + f"；产品事实层由用户确认{asin}为{fact['pcs']} {fact['material']}",
        )
        ws.cell(row, h["发布状态"]).fill = OK_FILL


def update_parent(wb) -> None:
    ws = wb["父ASIN文案模板"]
    h = headers(ws)
    confirmed_text = (
        "四个子体事实口径：B0G5YCSMJQ=960PCS Brass；B0GYDRFSQ6=360PCS Brass；"
        "B0GYDM155L=960PCS Tinned Brass；B0GYDY6GWR=360PCS Tinned Brass"
    )
    for row in range(2, ws.max_row + 1):
        if clean(ws.cell(row, h["父ASIN"]).value) != "B0GYDQFTFD":
            continue
        ws.cell(row, h["父体共享产品事实"], confirmed_text + "；共同包含2.8/4.8/6.3mm公母open-barrel端子、独立透明绝缘护套和分格盒")
        ws.cell(row, h["子体必须替换的变量"], "PCS；Brass或Tinned Brass；每尺寸公母与护套数量（如需披露）")
        ws.cell(row, h["证据状态"], clean(ws.cell(row, h["证据状态"]).value) + "；两个Tinned Brass子体数量和材质已由用户确认")
        ws.cell(row, h["待确认项"], "B0GYDM155L与B0GYDY6GWR数量/材质已确认；护套实际材质仍未确认，Gold-Plated旧口径不再使用")


def append_product_facts(wb) -> None:
    ws = wb["产品事实确认"]
    rows = [
        ["B0GYDQFTFD", "B0GYDM155L", "Open Barrel Spade Terminal Kit", "960PCS Tinned Brass", 960, "", "", "", "", "用户明确确认", "用户文字确认 2026-07-24"],
        ["B0GYDQFTFD", "B0GYDY6GWR", "Open Barrel Spade Terminal Kit", "360PCS Tinned Brass", 360, "", "", "", "", "用户明确确认", "用户文字确认 2026-07-24"],
    ]
    for values in rows:
        ws.append(values)
        for cell in ws[ws.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
            cell.fill = OK_FILL
    ws.auto_filter.ref = f"A1:K{ws.max_row}"


def append_claims(wb) -> None:
    ws = wb["声明边界账本"]
    rows = [
        ["B0GYDQFTFD", "盒装插簧", "B0GYDM155L 960PCS Tinned Brass", "已确认", "用户产品事实确认", "用户文字确认 2026-07-24", "可用于Title和包内物描述；不自动证明导电率、耐腐蚀或镀层厚度"],
        ["B0GYDQFTFD", "盒装插簧", "B0GYDY6GWR 360PCS Tinned Brass", "已确认", "用户产品事实确认", "用户文字确认 2026-07-24", "可用于Title和包内物描述；不自动证明导电率、耐腐蚀或镀层厚度"],
    ]
    for values in rows:
        ws.append(values)
        for cell in ws[ws.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        ws.cell(ws.max_row, 4).fill = OK_FILL
    ws.auto_filter.ref = ws.dimensions


def append_risks(wb) -> None:
    ws = wb["校验与风险"]
    rows = [
        ["B0GYDM155L", "B0GYDQFTFD", "产品事实", "数量与材质冲突解除", "960PCS Tinned Brass", "已由用户确认", "解除暂停发布状态"],
        ["B0GYDY6GWR", "B0GYDQFTFD", "产品事实", "表面处理冲突解除", "360PCS Tinned Brass", "已由用户确认", "解除待确认状态"],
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
    non_candidates = []
    for row in range(2, ws.max_row + 1):
        asin = clean(ws.cell(row, h["ASIN"]).value)
        title = clean(ws.cell(row, h["新标题"]).value)
        highlight = clean(ws.cell(row, h["新亮点"]).value)
        bullets = [clean(ws.cell(row, h[f"五点{x}"]).value) for x in "一二三四五"]
        if not (
            len(title) < 75
            and len(highlight) <= 125
            and not any(mark in highlight for mark in ".!?")
            and all(10 <= len(text) <= 255 and text[-1] not in ".;:!?" for text in bullets)
        ):
            failures.append(asin)
        if "可发布候选" not in clean(ws.cell(row, h["发布状态"]).value):
            non_candidates.append(asin)
    if failures or non_candidates:
        raise RuntimeError(f"Validation failed: copy={failures}, status={non_candidates}")


def main() -> None:
    wb = load_workbook(SOURCE_BOOK)
    update_children(wb)
    update_parent(wb)
    append_product_facts(wb)
    append_claims(wb)
    append_risks(wb)
    validate(wb)
    wb.save(OUTPUT_BOOK)

    OUTPUT_SUMMARY.write_text(
        f"""# 绝缘接线端子最终确认说明

- B0GYDM155L：确认 `960PCS Tinned Brass`
- B0GYDY6GWR：确认 `360PCS Tinned Brass`
- 两个子体的暂停/待确认状态已解除
- 18个子ASIN目前均为可发布候选
- Title、Highlights和90条Bullet合规校验全部通过
- Tinned Brass事实不自动证明导电率、耐腐蚀、镀层厚度或电气额定值，相关强声明仍未写入Listing

最终文件：`{OUTPUT_BOOK.name}`
""",
        encoding="utf-8",
    )
    print(OUTPUT_BOOK)
    print(OUTPUT_SUMMARY)


if __name__ == "__main__":
    main()

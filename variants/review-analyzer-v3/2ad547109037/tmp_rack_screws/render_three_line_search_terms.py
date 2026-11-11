import json
import re
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3")
CONFIGS = [
    (
        "热缩接线端子",
        ROOT / "output" / "热缩接线端子_SearchTerms优化_20260731_完整短语校正版" / "热缩接线端子_SearchTerms表_完整短语校正版.xlsx",
    ),
    (
        "绝缘接线端子",
        ROOT / "output" / "绝缘接线端子_SearchTerms优化_20260731_完整短语校正版" / "绝缘接线端子_SearchTerms表_完整短语校正版.xlsx",
    ),
    (
        "接线工具套装",
        ROOT / "output" / "接线工具套装_SearchTerms优化_20260731_完整短语校正版" / "接线工具套装_SearchTerms表_完整短语校正版.xlsx",
    ),
]
OUTPUT = ROOT / "tmp_rack_screws" / "previews_three_line_search_terms_complete_phrase"
CATALOG = json.loads((ROOT / "tmp_rack_screws" / "three_line_search_catalog.json").read_text(encoding="utf-8"))
GENERATED = json.loads((ROOT / "tmp_rack_screws" / "three_line_search_terms_generated.json").read_text(encoding="utf-8"))
CATALOG_BY_ASIN = {item["asin"]: item for item in CATALOG}
GENERATED_BY_ASIN = {item["asin"]: item for item in GENERATED}
TARGETS = [
    ("Search Terms", "A1:S14", "01_SearchTerms.png"),
    ("卖家精灵API流量词明细", "A1:V20", "02_API明细.png"),
    ("规则与汇总", "A1:F23", "03_规则与汇总.png"),
]


def font(size=11, bold=False):
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size=size)


def color_value(color, fallback):
    value = str(getattr(color, "rgb", "") or "")
    return f"#{value[-6:]}" if len(value) >= 6 and value[-6:].isalnum() else fallback


def wrap(draw, value, font_obj, width, max_lines):
    text = str(value or "")
    lines, current = [], ""
    for char in text:
        if char == "\n":
            lines.append(current)
            current = ""
            if len(lines) >= max_lines:
                break
            continue
        candidate = current + char
        if draw.textlength(candidate, font=font_obj) <= max(12, width - 12):
            current = candidate
        else:
            lines.append(current)
            current = char
            if len(lines) >= max_lines:
                break
    if len(lines) < max_lines:
        lines.append(current)
    if len(lines) == max_lines and len("".join(lines)) < len(text):
        lines[-1] = (lines[-1][:-1] if len(lines[-1]) > 1 else "") + "…"
    return lines or [""]


def render(ws, cell_range, output_path):
    min_col, min_row, max_col, max_row = range_boundaries(cell_range)
    widths = []
    for col in range(min_col, max_col + 1):
        excel_width = ws.column_dimensions[get_column_letter(col)].width or 12
        widths.append(max(72, min(340, int(excel_width * 7))))
    heights = []
    for row in range(min_row, max_row + 1):
        height = ws.row_dimensions[row].height or (30 if row <= 4 else 72)
        heights.append(max(24, min(230, int(height * 1.2))))

    x, y = [0], [0]
    for width in widths:
        x.append(x[-1] + width)
    for height in heights:
        y.append(y[-1] + height)
    image = Image.new("RGB", (x[-1], y[-1]), "#FFFFFF")
    draw = ImageDraw.Draw(image)

    merged_children = set()
    merged_roots = {}
    for merged in ws.merged_cells.ranges:
        if merged.max_row < min_row or merged.min_row > max_row or merged.max_col < min_col or merged.min_col > max_col:
            continue
        merged_roots[(merged.min_row, merged.min_col)] = merged
        for row in range(merged.min_row, merged.max_row + 1):
            for col in range(merged.min_col, merged.max_col + 1):
                if (row, col) != (merged.min_row, merged.min_col):
                    merged_children.add((row, col))

    for row in range(min_row, max_row + 1):
        for col in range(min_col, max_col + 1):
            if (row, col) in merged_children:
                continue
            x0, y0 = x[col - min_col], y[row - min_row]
            merged = merged_roots.get((row, col))
            end_col = min(max_col, merged.max_col) if merged else col
            end_row = min(max_row, merged.max_row) if merged else row
            x1, y1 = x[end_col - min_col + 1], y[end_row - min_row + 1]
            cell = ws.cell(row, col)
            fill = color_value(cell.fill.fgColor, "#FFFFFF") if cell.fill.fill_type else "#FFFFFF"
            draw.rectangle((x0, y0, x1, y1), fill=fill, outline="#D6DEE5", width=1)
            is_header = row in (1, 4, 8, 19)
            font_obj = font(14 if row == 1 else 9, bold=is_header or bool(cell.font.bold))
            text_color = color_value(cell.font.color, "#243746") if cell.font.color else "#243746"
            line_height = 19 if row == 1 else 14
            max_lines = max(1, (y1 - y0 - 8) // line_height)
            for index, line in enumerate(wrap(draw, cell.value, font_obj, x1 - x0, max_lines)):
                draw.text((x0 + 6, y0 + 4 + index * line_height), line, font=font_obj, fill=text_color)
    image.save(output_path)
    return image


def normalize_phrase(value):
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def contains_whole_phrase(module_text, phrase):
    module = normalize_phrase(module_text)
    candidate = normalize_phrase(phrase)
    return bool(module and candidate and f" {candidate} " in f" {module} ")


def verify_workbook(line, wb, expected_rows):
    ws = wb["Search Terms"]
    headers = [cell.value for cell in ws[4]]
    indexes = {header: index + 1 for index, header in enumerate(headers)}
    rows = [row for row in range(5, ws.max_row + 1) if ws.cell(row, indexes["ASIN"]).value]
    exact_duplicates = []
    stripped_phrases = []
    frontend_covered = []
    over_limit = []
    banned = []
    failed_status = []
    for row in rows:
        asin = str(ws.cell(row, indexes["ASIN"]).value or "")
        final_text = str(ws.cell(row, indexes["最终Search Terms"]).value or "").strip()
        bytes_used = int(ws.cell(row, indexes["ASCII字符/字节"]).value or 0)
        status = str(ws.cell(row, indexes["校验"]).value or "")
        phrases = GENERATED_BY_ASIN.get(asin, {}).get("usedPhrases", [])
        normalized = [normalize_phrase(phrase) for phrase in phrases if normalize_phrase(phrase)]
        if len(normalized) != len(set(normalized)):
            exact_duplicates.append(asin)
        if final_text != " ".join(phrases):
            stripped_phrases.append(asin)
        source = CATALOG_BY_ASIN.get(asin, {})
        modules = [source.get("title", ""), source.get("highlights", ""), *source.get("bullets", []), source.get("description", "")]
        covered = [phrase for phrase in phrases if any(contains_whole_phrase(module, phrase) for module in modules)]
        if covered:
            frontend_covered.append({"asin": asin, "phrases": covered})
        if bytes_used > 249 or bytes_used != len(final_text.encode("utf-8")):
            over_limit.append(asin)
        if re.search(r"haisstronica|amazon|molex|wirefy|nilight|sopoby|wago|kuject|b0[a-z0-9]{8,}", final_text, re.I):
            banned.append(asin)
        if not status.startswith("PASS"):
            failed_status.append(asin)
    formula_errors = []
    for ws_item in wb.worksheets:
        for row in ws_item.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and re.search(r"#REF!|#DIV/0!|#VALUE!|#NAME\?|#N/A", cell.value):
                    formula_errors.append(f"{ws_item.title}!{cell.coordinate}")
    return {
        "line": line,
        "rows": len(rows),
        "expectedRows": expected_rows,
        "exactDuplicatePhraseRows": exact_duplicates,
        "strippedPhraseRows": stripped_phrases,
        "frontendCoveredPhraseRows": frontend_covered,
        "overLimitOrByteMismatchRows": over_limit,
        "bannedRows": banned,
        "failedStatusRows": failed_status,
        "formulaErrors": formula_errors,
    }


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    contacts = []
    summaries = []
    expected = {"热缩接线端子": 113, "绝缘接线端子": 18, "接线工具套装": 5}
    for line, workbook_path in CONFIGS:
        line_dir = OUTPUT / line
        line_dir.mkdir(parents=True, exist_ok=True)
        wb = load_workbook(workbook_path, data_only=False, read_only=False)
        summaries.append(verify_workbook(line, wb, expected[line]))
        rendered = []
        for sheet_name, cell_range, filename in TARGETS:
            image = render(wb[sheet_name], cell_range, line_dir / filename)
            thumb = image.copy()
            thumb.thumbnail((920, 430))
            rendered.append((sheet_name, thumb))
        contact = Image.new("RGB", (960, 3 * 480), "#EDF3F6")
        draw = ImageDraw.Draw(contact)
        for index, (sheet_name, thumb) in enumerate(rendered):
            y = index * 480
            draw.text((12, y + 8), f"{line} - {sheet_name}", font=font(15, bold=True), fill="#17324D")
            contact.paste(thumb, (12, y + 38))
        contact_path = line_dir / "contact.png"
        contact.save(contact_path)
        contacts.append(contact_path)
    print(json.dumps({"summaries": summaries, "previews": [str(path) for path in contacts]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

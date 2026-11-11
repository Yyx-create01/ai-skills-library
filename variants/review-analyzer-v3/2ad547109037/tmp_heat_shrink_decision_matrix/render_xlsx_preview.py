import os
import sys
import textwrap

from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from PIL import Image, ImageDraw, ImageFont


WORKBOOK = r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\output\热缩接线端子_22父体买家决策价值证据矩阵_20260727\22父体热缩接线端子买家决策价值与Highlights排序证据矩阵.xlsx"
PREVIEW_DIR = r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\tmp_heat_shrink_decision_matrix\previews"


def color_value(color, fallback):
    value = getattr(color, "rgb", None)
    if value and len(value) >= 6:
        return "#" + value[-6:]
    return fallback


def font(size, bold=False):
    path = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    return ImageFont.truetype(path, size=size)


def wrap_lines(draw, value, font_obj, width):
    text = str(value or "")
    if not text:
        return [""]
    result = []
    for paragraph in text.splitlines() or [text]:
        current = ""
        for char in paragraph:
            candidate = current + char
            if draw.textlength(candidate, font=font_obj) <= max(12, width - 12):
                current = candidate
            else:
                if current:
                    result.append(current)
                current = char
        result.append(current)
    return result


def main():
    sheet_name, cell_range, output_name = sys.argv[1:4]
    wb = load_workbook(WORKBOOK, data_only=False, read_only=False)
    ws = wb[sheet_name]
    min_col, min_row, max_col, max_row = range_boundaries(cell_range)

    widths = []
    for col in range(min_col, max_col + 1):
        letter = get_column_letter(col)
        excel_width = ws.column_dimensions[letter].width or 12
        widths.append(max(70, min(330, int(excel_width * 7))))

    scratch = Image.new("RGB", (20, 20), "white")
    scratch_draw = ImageDraw.Draw(scratch)
    body_font = font(11)
    row_heights = []
    for row in range(min_row, max_row + 1):
        explicit = ws.row_dimensions[row].height
        base = int((explicit or 22) * 1.35)
        if row >= 5:
            needed = base
            for offset, col in enumerate(range(min_col, max_col + 1)):
                lines = wrap_lines(scratch_draw, ws.cell(row, col).value, body_font, widths[offset])
                needed = max(needed, min(130, 10 + len(lines) * 17))
            base = needed
        row_heights.append(max(18, base))

    x_positions = [0]
    for width in widths:
        x_positions.append(x_positions[-1] + width)
    y_positions = [0]
    for height in row_heights:
        y_positions.append(y_positions[-1] + height)

    image = Image.new("RGB", (x_positions[-1], y_positions[-1]), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    merge_top_left = {}
    merged_children = set()
    for merged in ws.merged_cells.ranges:
        if merged.max_row < min_row or merged.min_row > max_row or merged.max_col < min_col or merged.min_col > max_col:
            continue
        key = (merged.min_row, merged.min_col)
        merge_top_left[key] = merged
        for row in range(merged.min_row, merged.max_row + 1):
            for col in range(merged.min_col, merged.max_col + 1):
                if (row, col) != key:
                    merged_children.add((row, col))

    for row in range(min_row, max_row + 1):
        y0 = y_positions[row - min_row]
        y1 = y_positions[row - min_row + 1]
        for col in range(min_col, max_col + 1):
            if (row, col) in merged_children:
                continue
            x0 = x_positions[col - min_col]
            merged = merge_top_left.get((row, col))
            x1 = x_positions[min(max_col, merged.max_col) - min_col + 1] if merged else x_positions[col - min_col + 1]
            cell = ws.cell(row, col)
            fill = color_value(cell.fill.fgColor, "#FFFFFF") if cell.fill.fill_type else "#FFFFFF"
            draw.rectangle((x0, y0, x1, y1), fill=fill, outline="#D6DEE5", width=1)
            is_title = row == 1
            is_header = row == 4
            font_obj = font(16 if is_title else 11, bold=is_title or is_header or bool(cell.font.bold))
            text_color = color_value(cell.font.color, "#243B53") if cell.font.color else "#243B53"
            lines = wrap_lines(draw, cell.value, font_obj, x1 - x0)
            line_height = 22 if is_title else 17
            for index, line in enumerate(lines[: max(1, (y1 - y0 - 8) // line_height)]):
                draw.text((x0 + 6, y0 + 5 + index * line_height), line, font=font_obj, fill=text_color)

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    output = os.path.join(PREVIEW_DIR, output_name)
    image.save(output)
    print(output)


if __name__ == "__main__":
    main()

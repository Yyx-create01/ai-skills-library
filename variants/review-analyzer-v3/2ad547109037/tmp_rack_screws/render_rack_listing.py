from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from PIL import Image, ImageDraw, ImageFont


WORKBOOK = Path(r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\output\机柜螺丝_B0G41ZRVTQ_Listing文案优化_20260730_SellerSpriteAPI版\机柜螺丝_B0G41ZRVTQ_Listing文案优化_SellerSpriteAPI版.xlsx")
OUTPUT_DIR = Path(r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\tmp_rack_screws\previews_sellersprite_api")
TARGETS = [
    ("父体优化逻辑", "A1:F9", "01_父体优化逻辑.png"),
    ("12个子ASIN最终文案", "A1:M10", "02_子ASIN标题亮点.png"),
    ("12个子ASIN最终文案", "N1:AD10", "03_子ASIN五点描述.png"),
    ("VOC与竞品证据", "A1:J12", "04_VOC竞品证据.png"),
    ("Q&A与决策矩阵", "A1:H15", "05_QA决策矩阵.png"),
    ("Claim与关键词边界", "A1:G12", "06_Claim关键词边界.png"),
    ("Search Terms", "A1:P16", "07_SearchTerms主表.png"),
    ("Search Terms", "A19:P34", "08_SearchTerms证据.png"),
    ("卖家精灵API流量词明细", "A1:T40", "09_卖家精灵API流量词明细.png"),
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
        widths.append(max(75, min(320, int(excel_width * 7))))
    heights = []
    for row in range(min_row, max_row + 1):
        height = ws.row_dimensions[row].height or (30 if row <= 4 else 70)
        heights.append(max(24, min(220, int(height * 1.2))))

    x = [0]
    y = [0]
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
            is_header = row in (1, 4)
            font_obj = font(14 if row == 1 else 10, bold=is_header or bool(cell.font.bold))
            text_color = color_value(cell.font.color, "#243746") if cell.font.color else "#243746"
            max_lines = max(1, (y1 - y0 - 8) // (20 if row == 1 else 15))
            for index, line in enumerate(wrap(draw, cell.value, font_obj, x1 - x0, max_lines)):
                draw.text((x0 + 6, y0 + 4 + index * (20 if row == 1 else 15)), line, font=font_obj, fill=text_color)
    image.save(output_path)
    return image


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(WORKBOOK, data_only=False, read_only=False)
    thumbs = []
    for sheet_name, cell_range, filename in TARGETS:
        image = render(wb[sheet_name], cell_range, OUTPUT_DIR / filename)
        thumb = image.copy()
        thumb.thumbnail((720, 360))
        thumbs.append((sheet_name, thumb))

    rows = (len(thumbs) + 1) // 2
    contact = Image.new("RGB", (1480, rows * 410), "#EDF3F6")
    draw = ImageDraw.Draw(contact)
    title_font = font(15, bold=True)
    for index, (name, thumb) in enumerate(thumbs):
        x = (index % 2) * 740
        y = (index // 2) * 410
        draw.text((x + 10, y + 8), name, font=title_font, fill="#17324D")
        contact.paste(thumb, (x + 10, y + 34))
    contact.save(OUTPUT_DIR / "all_sheets_contact.png")
    print(OUTPUT_DIR / "all_sheets_contact.png")


if __name__ == "__main__":
    main()

import os
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFont


WORKBOOK = Path(r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\output\热缩接线端子_listing文案优化_买家决策矩阵最终版_20260727\热缩接线端子_Listing文案总表_买家决策矩阵最终版.xlsx")
OUTPUT_DIR = Path(r"C:\Users\Administrator\Desktop\项目文件\review-analyzer-v3\tmp_heat_shrink_buyer_first\previews")


def load_font(size=12, bold=False):
    filename = "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / filename), size=size)


def rgb(color, fallback):
    value = getattr(color, "rgb", None)
    value = str(value) if value is not None else ""
    return f"#{value[-6:]}" if len(value) >= 6 and value[-6:].isalnum() else fallback


def wrap(draw, value, font, width, max_lines=6):
    text = str(value or "")
    if not text:
        return [""]
    lines = []
    for paragraph in text.splitlines() or [text]:
        current = ""
        for char in paragraph:
            candidate = current + char
            if draw.textlength(candidate, font=font) <= max(12, width - 12):
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = char
                if len(lines) >= max_lines:
                    break
        if len(lines) < max_lines:
            lines.append(current)
        if len(lines) >= max_lines:
            break
    if len(lines) == max_lines and text:
        lines[-1] = lines[-1][:-1] + "…" if len(lines[-1]) > 1 else "…"
    return lines


def render_sheet(ws, output_path):
    max_row = min(ws.max_row, 14)
    max_col = min(ws.max_column, 12)
    widths = []
    for col in range(1, max_col + 1):
        excel_width = ws.column_dimensions[get_column_letter(col)].width or 12
        widths.append(max(80, min(300, int(excel_width * 7))))

    row_heights = []
    for row in range(1, max_row + 1):
        height = ws.row_dimensions[row].height or (30 if row == 1 else 54)
        row_heights.append(max(24, min(110, int(height * 1.25))))

    x_positions = [0]
    y_positions = [0]
    for width in widths:
        x_positions.append(x_positions[-1] + width)
    for height in row_heights:
        y_positions.append(y_positions[-1] + height)

    image = Image.new("RGB", (x_positions[-1], y_positions[-1] + 34), "#FFFFFF")
    draw = ImageDraw.Draw(image)
    title_font = load_font(15, bold=True)
    body_font = load_font(10)
    header_font = load_font(10, bold=True)
    draw.rectangle((0, 0, image.width, 34), fill="#17324D")
    draw.text((10, 7), ws.title, font=title_font, fill="#FFFFFF")

    y_offset = 34
    for row in range(1, max_row + 1):
        for col in range(1, max_col + 1):
            x0 = x_positions[col - 1]
            x1 = x_positions[col]
            y0 = y_offset + y_positions[row - 1]
            y1 = y_offset + y_positions[row]
            cell = ws.cell(row, col)
            fill = rgb(cell.fill.fgColor, "#FFFFFF") if cell.fill.fill_type else "#FFFFFF"
            draw.rectangle((x0, y0, x1, y1), fill=fill, outline="#D6DEE5", width=1)
            font = header_font if row == 1 or cell.font.bold else body_font
            color = rgb(cell.font.color, "#243746") if cell.font.color else "#243746"
            lines = wrap(draw, cell.value, font, x1 - x0, max_lines=max(1, (y1 - y0 - 8) // 15))
            for index, line in enumerate(lines):
                draw.text((x0 + 6, y0 + 4 + index * 15), line, font=font, fill=color)

    image.save(output_path)
    return image


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    wb = load_workbook(WORKBOOK, data_only=False, read_only=False)
    rendered = []
    for index, ws in enumerate(wb.worksheets, start=1):
        path = OUTPUT_DIR / f"{index:02d}_{ws.title}.png"
        image = render_sheet(ws, path)
        thumb = image.copy()
        thumb.thumbnail((720, 340))
        rendered.append((ws.title, thumb))

    tile_width, tile_height = 740, 380
    cols = 2
    rows = (len(rendered) + cols - 1) // cols
    contact = Image.new("RGB", (cols * tile_width, rows * tile_height), "#EEF3F6")
    draw = ImageDraw.Draw(contact)
    label_font = load_font(15, bold=True)
    for index, (name, thumb) in enumerate(rendered):
        x = (index % cols) * tile_width
        y = (index // cols) * tile_height
        draw.text((x + 10, y + 8), name, font=label_font, fill="#17324D")
        contact.paste(thumb, (x + 10, y + 34))
    contact_path = OUTPUT_DIR / "all_sheets_contact.png"
    contact.save(contact_path)
    print(contact_path)


if __name__ == "__main__":
    main()

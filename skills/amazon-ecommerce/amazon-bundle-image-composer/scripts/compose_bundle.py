#!/usr/bin/env python3
"""
compose_bundle.py — Amazon Bundle 主图批量合成
================================================
- 边缘连通去白底
- 五类产品形状自动分类 → 智能选择布局 + 遮挡
- 支持手动覆盖布局/遮挡 per bundle
- 整组自动放大至 88% 画面

用法:
    python compose_bundle.py
    python compose_bundle.py --layout stacked --overlap light
"""

import sys, re, math
from pathlib import Path
from collections import defaultdict

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from PIL import Image, ImageFilter, ImageDraw

try:
    RESAMPLE_LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    RESAMPLE_LANCZOS = Image.LANCZOS


# ============================================================
# 配置
# ============================================================
CANVAS_SIZE        = 2000
BACKGROUND_COLOR   = (255, 255, 255, 255)

REMOVE_WHITE_BG    = True
BG_THRESHOLD       = 245
FEATHER            = 1

USE_SHADOW         = True
SHADOW_WIDTH       = 0.72
SHADOW_HEIGHT      = 0.06
SHADOW_Y           = 0.94
SHADOW_BLUR        = 34
SHADOW_OPACITY     = 20

TARGET_OCCUPANCY   = 0.88
SCALE_MODE         = "equal_slot"
PAIR_SIZE_WEIGHTS  = None
ITEM_VISUAL_SIZES  = None

# 布局：auto / side_by_side / stacked
LAYOUT_MODE        = "auto"
LAYOUT_OVERRIDE    = {}   # e.g. {"5": "stacked"}

# 遮挡：auto / none / light / medium
OVERLAP_MODE       = "auto"
OVERLAP_OVERRIDE   = {}   # e.g. {"5": "none"}
OVERLAP_SETTINGS   = {"none": 0.0, "light": 0.08, "medium": 0.14}

NO_OVERLAP_GAP       = 50
GRID_CELL_PADDING     = 1.0    # 格内边距 (0.95=留5%呼吸, 1.0=顶满)
MAIN_PRODUCT_Y_SHIFT  = 0      # 3张布局主产品默认垂直偏移
MAIN_Y_SHIFT_OVERRIDE = {"2": 80}  # 按bundle单独设置，e.g. {"2": 60, "5": -30}
DESIGN_AREA_W        = 1800
DESIGN_AREA_H      = 1800

# 端子盒 + 单把横向工具专用布局
# 自动识别 box_like + long_horizontal；盒子在上后方，工具横跨下方前景。
BOX_TOOL_AUTO_LAYOUT = True
BOX_TOOL_BOX_HEIGHT  = 1400
BOX_TOOL_TOOL_SPAN   = 1800
BOX_TOOL_BOX_CENTER  = (1000, 850)
BOX_TOOL_TOOL_CENTER = (1000, 1500)

# 文件名缩放范围：1.2_s70.jpg → scale=0.70
MIN_FILENAME_SCALE = 0.20
MAX_FILENAME_SCALE = 1.00

INPUT_DIR          = Path("img_input")
OUTPUT_DIR         = Path("img_output")
OUTPUT_QUALITY     = 95
SUPPORTED_EXTS     = {".jpg", ".jpeg", ".png", ".webp"}


# ============================================================
# 白底处理
# ============================================================

def remove_border_white_background(img: Image.Image,
                                   threshold: int = BG_THRESHOLD,
                                   feather: int = FEATHER) -> Image.Image:
    img = img.convert("RGBA")
    w, h = img.size
    pixels = list(img.getdata())

    cand = Image.new("L", (w, h), 255)
    cd = []
    for r, g, b, a in pixels:
        if a == 0:              cd.append(0)
        elif r >= threshold and g >= threshold and b >= threshold: cd.append(0)
        else:                   cd.append(255)
    cand.putdata(cd)

    FILL = 128
    for x in range(w):
        if cand.getpixel((x, 0)) == 0:
            ImageDraw.floodfill(cand, (x, 0), FILL, thresh=0)
        if cand.getpixel((x, h - 1)) == 0:
            ImageDraw.floodfill(cand, (x, h - 1), FILL, thresh=0)
    for y in range(h):
        if cand.getpixel((0, y)) == 0:
            ImageDraw.floodfill(cand, (0, y), FILL, thresh=0)
        if cand.getpixel((w - 1, y)) == 0:
            ImageDraw.floodfill(cand, (w - 1, y), FILL, thresh=0)

    marker = list(cand.getdata())
    na = [0 if marker[i] == FILL else pixels[i][3] for i in range(len(pixels))]
    alpha = Image.new("L", (w, h))
    alpha.putdata(na)
    if feather > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(feather))
    img.putalpha(alpha)
    return img


def trim_transparent_border(img: Image.Image) -> Image.Image:
    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def load_product_image(image_path: Path) -> Image.Image:
    img = Image.open(image_path).convert("RGBA")
    if REMOVE_WHITE_BG:
        img = remove_border_white_background(img)
    return trim_transparent_border(img)


# ============================================================
# 产品形状分类
# ============================================================

def classify_product_shape(img: Image.Image) -> str:
    r = img.width / img.height
    if r >= 1.8:       return "long_horizontal"
    if r <= 0.55:      return "long_vertical"
    if 0.75 <= r <= 1.35: return "box_like"
    if r > 1.35:       return "horizontal"
    return "vertical"


def get_area_ratio(img1: Image.Image, img2: Image.Image) -> float:
    a1 = img1.width * img1.height
    a2 = img2.width * img2.height
    return max(a1, a2) / max(1, min(a1, a2))


# ============================================================
# 智能决策：遮挡 + 布局
# ============================================================

def decide_overlap_style(img1: Image.Image, img2: Image.Image,
                         bundle_id: str = None) -> str:
    if bundle_id and bundle_id in OVERLAP_OVERRIDE:
        return OVERLAP_OVERRIDE[bundle_id]
    if OVERLAP_MODE in {"none", "light", "medium"}:
        return OVERLAP_MODE

    s1, s2 = classify_product_shape(img1), classify_product_shape(img2)
    ar = get_area_ratio(img1, img2)

    longs = {"long_horizontal", "long_vertical"}
    boxes = {"box_like"}

    if ar >= 2.8:                    return "none"
    if s1 in boxes and s2 in boxes:  return "none"
    if s1 in longs and s2 in longs:  return "medium"

    if (s1 in longs and s2 in boxes) or (s2 in longs and s1 in boxes):
        return "light"

    h = {"long_horizontal", "horizontal"}
    if s1 in h and s2 in h:          return "light"
    v = {"long_vertical", "vertical"}
    if s1 in v and s2 in v:          return "none"

    return "light"


def _layout_scale(img1: Image.Image, img2: Image.Image,
                  layout: str, overlap: float) -> float:
    """估算某布局下产品能放多大。"""
    if layout == "side_by_side":
        cw = img1.width + img2.width - min(img1.width, img2.width) * overlap
        ch = max(img1.height, img2.height)
    else:
        cw = max(img1.width, img2.width)
        ch = img1.height + img2.height - min(img1.height, img2.height) * overlap
    return min(DESIGN_AREA_W / cw, DESIGN_AREA_H / ch)


def decide_layout(img1: Image.Image, img2: Image.Image,
                  overlap: float = 0.0,
                  bundle_id: str = None) -> str:
    if bundle_id and bundle_id in LAYOUT_OVERRIDE:
        return LAYOUT_OVERRIDE[bundle_id]
    if LAYOUT_MODE in {"side_by_side", "stacked"}:
        return LAYOUT_MODE

    s1, s2 = classify_product_shape(img1), classify_product_shape(img2)
    h = {"long_horizontal", "horizontal"}
    v = {"long_vertical", "vertical"}

    if s1 in h and s2 in h:   return "stacked"
    if s1 in v and s2 in v:   return "side_by_side"
    if s1 == "box_like" and s2 == "box_like": return "side_by_side"

    ss = _layout_scale(img1, img2, "side_by_side", overlap)
    st = _layout_scale(img1, img2, "stacked", overlap)
    return "stacked" if st > ss else "side_by_side"


# ============================================================
# 多产品网格布局 (3-4 张)
# ============================================================

def _grid_for(n: int) -> tuple:
    """根据产品数量返回 (rows, cols)。"""
    if n <= 0:       return 0, 0
    if n == 1:       return 1, 1
    if n == 2:       return 1, 2
    if n == 3:       return 1, 3
    if n == 4:       return 2, 2
    if n <= 6:       return 2, 3
    if n <= 9:       return 3, 3
    cols = int(math.ceil(math.sqrt(n)))
    rows = int(math.ceil(n / cols))
    return rows, cols


def layout_products_grid(products: list) -> list:
    """
    为 N 张产品图计算网格布局位置。
    返回 [{"img": Image, "x": int, "y": int, "w": int, "h": int}, ...]
    """
    n = len(products)
    rows, cols = _grid_for(n)

    gap = NO_OVERLAP_GAP
    area_w = DESIGN_AREA_W
    area_h = DESIGN_AREA_H

    cell_w = (area_w - (cols - 1) * gap) // cols
    cell_h = (area_h - (rows - 1) * gap) // rows

    grid_w = cell_w * cols + gap * (cols - 1)
    grid_h = cell_h * rows + gap * (rows - 1)
    grid_x = (CANVAS_SIZE - grid_w) // 2
    grid_y = (CANVAS_SIZE - grid_h) // 2

    positions = []
    for i, img in enumerate(products):
        r, c = i // cols, i % cols

        cx = grid_x + c * (cell_w + gap) + cell_w // 2
        cy = grid_y + r * (cell_h + gap) + cell_h // 2

        pw, ph = img.size
        scale = min(cell_w / pw, cell_h / ph) * GRID_CELL_PADDING
        nw, nh = int(pw * scale), int(ph * scale)

        positions.append({
            "img": img,
            "x": cx - nw // 2,
            "y": cy - nh // 2,
            "w": nw,
            "h": nh,
        })
    return positions


def layout_3_products_asymmetric(products: list, bundle_id: str = None) -> list:
    """
    3 张产品：主产品占左边 58%，两个配角右边上下堆叠。
    充分利用正方形画布，减少留白。

    ┌──────────────┐
    │        │  2  │
    │   1    ├─────┤
    │        │  3  │
    └──────────────┘
    """
    gap = NO_OVERLAP_GAP
    area_w = DESIGN_AREA_W
    area_h = DESIGN_AREA_H

    left_ratio = 0.58
    left_w = int(area_w * left_ratio)
    right_w = area_w - left_w - gap
    right_each_h = (area_h - gap) // 2
    left_h = area_h

    grid_w = area_w
    grid_h = area_h
    grid_x = (CANVAS_SIZE - grid_w) // 2
    grid_y = (CANVAS_SIZE - grid_h) // 2

    # Product 1: left side, full height (with optional vertical shift)
    y_shift = MAIN_PRODUCT_Y_SHIFT
    if bundle_id and bundle_id in MAIN_Y_SHIFT_OVERRIDE:
        y_shift = MAIN_Y_SHIFT_OVERRIDE[bundle_id]
    img1 = products[0]
    pw1, ph1 = img1.size
    scale1 = min(left_w / pw1, left_h / ph1) * GRID_CELL_PADDING
    nw1, nh1 = int(pw1 * scale1), int(ph1 * scale1)
    cx1 = grid_x + left_w // 2
    cy1 = grid_y + left_h // 2 + y_shift

    # Product 2: right top
    img2 = products[1]
    pw2, ph2 = img2.size
    scale2 = min(right_w / pw2, right_each_h / ph2) * GRID_CELL_PADDING
    nw2, nh2 = int(pw2 * scale2), int(ph2 * scale2)
    cx2 = grid_x + left_w + gap + right_w // 2
    cy2 = grid_y + right_each_h // 2

    # Product 3: right bottom
    img3 = products[2]
    pw3, ph3 = img3.size
    scale3 = min(right_w / pw3, right_each_h / ph3) * GRID_CELL_PADDING
    nw3, nh3 = int(pw3 * scale3), int(ph3 * scale3)
    cx3 = grid_x + left_w + gap + right_w // 2
    cy3 = grid_y + right_each_h + gap + right_each_h // 2

    return [
        {"img": img1, "x": cx1 - nw1 // 2, "y": cy1 - nh1 // 2, "w": nw1, "h": nh1},
        {"img": img2, "x": cx2 - nw2 // 2, "y": cy2 - nh2 // 2, "w": nw2, "h": nh2},
        {"img": img3, "x": cx3 - nw3 // 2, "y": cy3 - nh3 // 2, "w": nw3, "h": nh3},
    ]


# ============================================================
# 缩放
# ============================================================

def resize_by_scale(img: Image.Image, scale: float) -> Image.Image:
    nw = max(1, int(img.width * scale))
    nh = max(1, int(img.height * scale))
    return img.resize((nw, nh), RESAMPLE_LANCZOS)


def apply_filename_scale(img1: Image.Image, img2: Image.Image,
                        scale1: float = 1.0, scale2: float = 1.0) -> tuple:
    """按文件名中的 _sXX 后缀做真实尺寸校正。"""
    if scale1 != 1.0:
        img1 = resize_by_scale(img1, scale1)
    if scale2 != 1.0:
        img2 = resize_by_scale(img2, scale2)
    return img1, img2


def scale_images_for_layout(img1: Image.Image, img2: Image.Image,
                            layout: str, overlap: float) -> tuple:
    if SCALE_MODE == "common_scale":
        if layout == "side_by_side":
            cw = img1.width + img2.width - min(img1.width, img2.width) * overlap
            ch = max(img1.height, img2.height)
        else:
            cw = max(img1.width, img2.width)
            ch = img1.height + img2.height - min(img1.height, img2.height) * overlap
        s = min(DESIGN_AREA_W / cw, DESIGN_AREA_H / ch)
        return resize_by_scale(img1, s), resize_by_scale(img2, s)

    # equal_slot
    if layout == "side_by_side":
        sw = DESIGN_AREA_W / (2 - overlap) if overlap > 0 else (DESIGN_AREA_W - NO_OVERLAP_GAP) / 2
        sh = DESIGN_AREA_H
    else:
        sw = DESIGN_AREA_W
        sh = DESIGN_AREA_H / (2 - overlap) if overlap > 0 else (DESIGN_AREA_H - NO_OVERLAP_GAP) / 2

    s1 = min(sw / img1.width, sh / img1.height)
    s2 = min(sw / img2.width, sh / img2.height)
    return resize_by_scale(img1, s1), resize_by_scale(img2, s2)


def normalize_pair_visual_size(img1: Image.Image, img2: Image.Image,
                               weight1: float, weight2: float) -> tuple:
    """Normalize perceived product area while preserving each source aspect ratio.

    ``weight`` is a linear package-size factor. Equal weights produce equal visible
    areas; a 1.12 weight produces roughly 25% more visible area than a 1.00 item.
    Only shrinking is performed so the pair always remains inside its fitted slots.
    """
    if weight1 <= 0 or weight2 <= 0:
        raise ValueError("Pair size weights must be positive")

    area1 = max(1, img1.width * img1.height)
    area2 = max(1, img2.width * img2.height)
    normalized1 = area1 / (weight1 * weight1)
    normalized2 = area2 / (weight2 * weight2)
    target = min(normalized1, normalized2)

    scale1 = min(1.0, math.sqrt((target * weight1 * weight1) / area1))
    scale2 = min(1.0, math.sqrt((target * weight2 * weight2) / area2))
    return resize_by_scale(img1, scale1), resize_by_scale(img2, scale2)


# ============================================================
# 阴影 + 贴图
# ============================================================

def add_contact_shadow(canvas: Image.Image,
                       img: Image.Image,
                       x: int, y: int):
    sl = Image.new("RGBA", canvas.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(sl)
    iw, ih = img.size
    sw = int(iw * SHADOW_WIDTH); sh = int(ih * SHADOW_HEIGHT)
    cx = x + iw // 2; cy = y + int(ih * SHADOW_Y)
    bbox = (cx - sw // 2, cy - sh // 2, cx + sw // 2, cy + sh // 2)
    draw.ellipse(bbox, fill=(0, 0, 0, SHADOW_OPACITY))
    sl = sl.filter(ImageFilter.GaussianBlur(SHADOW_BLUR))
    canvas.alpha_composite(sl)


def paste_pair_to_layer(layer: Image.Image,
                        img1: Image.Image, img2: Image.Image,
                        layout: str, overlap: float):
    if layout == "side_by_side":
        gap = -int(min(img1.width, img2.width) * overlap) if overlap > 0 else NO_OVERLAP_GAP
        gw = img1.width + img2.width + gap
        gh = max(img1.height, img2.height)
        x1 = (CANVAS_SIZE - gw) // 2
        x2 = x1 + img1.width + gap
        y_top = (CANVAS_SIZE - gh) // 2
        y1 = y_top + gh - img1.height
        y2 = y_top + gh - img2.height
    else:
        gap = -int(min(img1.height, img2.height) * overlap) if overlap > 0 else NO_OVERLAP_GAP
        gw = max(img1.width, img2.width)
        gh = img1.height + img2.height + gap
        y1 = (CANVAS_SIZE - gh) // 2
        y2 = y1 + img1.height + gap
        x1 = (CANVAS_SIZE - gw) // 2 + (gw - img1.width) // 2
        x2 = (CANVAS_SIZE - gw) // 2 + (gw - img2.width) // 2

    if USE_SHADOW:
        add_contact_shadow(layer, img1, x1, y1)
        add_contact_shadow(layer, img2, x2, y2)

    layer.alpha_composite(img1, (x1, y1))
    layer.alpha_composite(img2, (x2, y2))


# ============================================================
# 整组放大
# ============================================================

def get_alpha_bbox(layer: Image.Image, threshold: int = 12) -> tuple:
    alpha = layer.getchannel("A")
    mask = alpha.point(lambda p: 255 if p > threshold else 0)
    return mask.getbbox()


def fit_bundle_layer_to_canvas(bundle: Image.Image,
                               occupancy: float = TARGET_OCCUPANCY
                               ) -> Image.Image:
    final = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), BACKGROUND_COLOR)
    bbox = get_alpha_bbox(bundle)
    if not bbox:
        return final

    cropped = bundle.crop(bbox)
    cw, ch = cropped.size
    tw = int(CANVAS_SIZE * occupancy)
    th = int(CANVAS_SIZE * occupancy)
    s = min(tw / cw, th / ch)
    nw = max(1, int(cw * s)); nh = max(1, int(ch * s))
    resized = cropped.resize((nw, nh), RESAMPLE_LANCZOS)
    x = (CANVAS_SIZE - nw) // 2; y = (CANVAS_SIZE - nh) // 2
    final.alpha_composite(resized, (x, y))
    return final


# ============================================================
# 多产品网格合成 (3-4 张)
# ============================================================

def create_bundle_image_grid(image_paths: list, output_path: Path,
                              bundle_id: str, scales: dict):
    """
    为 3-4 张产品图使用网格布局合成 bundle 主图。
    scales = {"1": 1.0, "2": 0.70, ...}
    _sXX 在网格缩放后再叠加，实现产品间的相对大小差异。
    """
    # Load all products at full size
    products = []
    for img_path in image_paths:
        products.append(load_product_image(img_path))

    # Compute layout: 3 products → asymmetric, 4 products → 2×2 grid
    n = len(products)
    if n == 3:
        positions = layout_3_products_asymmetric(products, bundle_id)
        rows, cols = 2, 2  # for display only
    else:
        positions = layout_products_grid(products)
        rows, cols = _grid_for(n)

    # Apply _sXX filename scale AFTER grid sizing, and re-center in cell
    for i, p in enumerate(positions):
        iid = str(i + 1)
        s = scales.get(iid, 1.0)
        if s != 1.0:
            ow, oh = p["w"], p["h"]
            nw = max(1, int(ow * s))
            nh = max(1, int(oh * s))
            p["x"] += (ow - nw) // 2
            p["y"] += (oh - nh) // 2
            p["w"] = nw
            p["h"] = nh

    shapes = [classify_product_shape(p["img"]) for p in positions]
    print(f"   Shapes: {'/'.join(shapes)} | Layout: grid {rows}×{cols}")
    for i, p in enumerate(positions):
        scale_note = f" (s{int(scales.get(str(i+1), 1.0)*100)}%)" if scales.get(str(i+1), 1.0) != 1.0 else ""
        print(f"   Product {i+1}: {p['w']}×{p['h']}{scale_note}")

    bundle = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), (255, 255, 255, 0))
    for p in positions:
        img_resized = p["img"].resize((p["w"], p["h"]), RESAMPLE_LANCZOS)
        if USE_SHADOW:
            add_contact_shadow(bundle, img_resized, p["x"], p["y"])
        bundle.alpha_composite(img_resized, (p["x"], p["y"]))

    final = fit_bundle_layer_to_canvas(bundle)
    result = final.convert("RGB")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(str(output_path), format="JPEG", quality=OUTPUT_QUALITY, subsampling=0)
    print(f"   [OK] {output_path.name} ({result.size[0]}x{result.size[1]}, "
          f"{output_path.stat().st_size // 1024} KB)")


# ============================================================
# 单张合成
# ============================================================

def is_box_tool_pair(img1: Image.Image, img2: Image.Image,
                     bundle_id: str = None) -> bool:
    """判断是否应使用端子盒 + 横向工具专用构图。"""
    if not BOX_TOOL_AUTO_LAYOUT or LAYOUT_MODE != "auto":
        return False
    if bundle_id and bundle_id in LAYOUT_OVERRIDE:
        return False
    shapes = {classify_product_shape(img1), classify_product_shape(img2)}
    return shapes == {"box_like", "long_horizontal"}


def create_box_tool_image(box: Image.Image, tool: Image.Image,
                          output_path: Path,
                          box_scale: float = 1.0,
                          tool_scale: float = 1.0,
                          box_size_weight: float = 1.0):
    """端子盒置于上后方，单把工具横向覆盖在下方前景。"""
    box = resize_by_scale(box, BOX_TOOL_BOX_HEIGHT / box.height)
    tool = resize_by_scale(tool, BOX_TOOL_TOOL_SPAN / tool.width)
    final_box_scale = box_scale * box_size_weight
    if final_box_scale != 1.0:
        box = resize_by_scale(box, final_box_scale)
    if tool_scale != 1.0:
        tool = resize_by_scale(tool, tool_scale)

    bundle = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), (255, 255, 255, 0))
    bx = BOX_TOOL_BOX_CENTER[0] - box.width // 2
    by = BOX_TOOL_BOX_CENTER[1] - box.height // 2
    tx = BOX_TOOL_TOOL_CENTER[0] - tool.width // 2
    ty = BOX_TOOL_TOOL_CENTER[1] - tool.height // 2

    bundle.alpha_composite(box, (bx, by))
    bundle.alpha_composite(tool, (tx, ty))

    final = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), BACKGROUND_COLOR)
    final.alpha_composite(bundle)
    result = final.convert("RGB")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(str(output_path), format="JPEG", quality=OUTPUT_QUALITY, subsampling=0)
    print("   Layout: box_tool_custom | Box: upper/back | Tool: lower/front")
    print(f"   Scaled: box {box.width}x{box.height} / tool {tool.width}x{tool.height}")
    print(f"   [OK] {output_path.name} ({result.size[0]}x{result.size[1]}, "
          f"{output_path.stat().st_size // 1024} KB)")

def create_bundle_image(img1_path: Path, img2_path: Path,
                        output_path: Path, bundle_id: str,
                        scale1: float = 1.0, scale2: float = 1.0,
                        pair_size_weights: tuple | None = None):
    img1 = load_product_image(img1_path)
    img2 = load_product_image(img2_path)

    if is_box_tool_pair(img1, img2, bundle_id):
        shape1 = classify_product_shape(img1)
        if shape1 == "box_like":
            box_weight = ITEM_VISUAL_SIZES[0] if ITEM_VISUAL_SIZES else 1.0
            create_box_tool_image(
                img1, img2, output_path, scale1, scale2,
                box_size_weight=box_weight)
        else:
            box_weight = ITEM_VISUAL_SIZES[1] if ITEM_VISUAL_SIZES else 1.0
            create_box_tool_image(
                img2, img1, output_path, scale2, scale1,
                box_size_weight=box_weight)
        return

    overlap_style = decide_overlap_style(img1, img2, bundle_id)
    overlap = OVERLAP_SETTINGS[overlap_style]
    layout = decide_layout(img1, img2, overlap, bundle_id)

    img1_s, img2_s = scale_images_for_layout(img1, img2, layout, overlap)
    if pair_size_weights:
        img1_s, img2_s = normalize_pair_visual_size(
            img1_s, img2_s, pair_size_weights[0], pair_size_weights[1])
    img1_s, img2_s = apply_filename_scale(img1_s, img2_s, scale1, scale2)

    print(f"   Shapes: {classify_product_shape(img1)}/{classify_product_shape(img2)} "
          f"| Layout: {layout} | Overlap: {overlap_style} ({int(overlap*100)}%)")
    print(f"   Scaled: {img1_s.size[0]}x{img1_s.size[1]} / "
          f"{img2_s.size[0]}x{img2_s.size[1]}")

    bundle = Image.new("RGBA", (CANVAS_SIZE, CANVAS_SIZE), (255, 255, 255, 0))
    paste_pair_to_layer(bundle, img1_s, img2_s, layout, overlap)

    final = fit_bundle_layer_to_canvas(bundle)
    result = final.convert("RGB")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(str(output_path), format="JPEG", quality=OUTPUT_QUALITY, subsampling=0)
    print(f"   [OK] {output_path.name} ({result.size[0]}x{result.size[1]}, "
          f"{output_path.stat().st_size // 1024} KB)")


# ============================================================
# 配对 + 批量
# ============================================================

def parse_bundle_filename(fp: Path) -> tuple:
    """1.1.jpg → (1, 1, 1.0) / 1.3_s70.jpg → (1, 3, 0.70) / multi-product support"""
    m = re.match(r"^(\d+)\.([1-9]\d*)(?:_s(\d{2,3}))?$", fp.stem)
    if not m:
        return None, None, None
    s = int(m.group(3)) / 100 if m.group(3) else 1.0
    s = max(MIN_FILENAME_SCALE, min(MAX_FILENAME_SCALE, s))
    return m.group(1), m.group(2), s


def collect_bundle_groups(input_dir: Path) -> dict:
    groups = defaultdict(dict)
    for fp in sorted(input_dir.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in SUPPORTED_EXTS:
            continue
        bid, iid, scale = parse_bundle_filename(fp)
        if bid is None: continue
        groups[bid][iid] = {"path": fp, "scale": scale}
    return groups


def batch_generate(input_dir: Path, output_dir: Path):
    if not input_dir.exists():
        print(f"[ERROR] {input_dir}/ not found"); return
    groups = collect_bundle_groups(input_dir)
    if not groups:
        print("[ERROR] No matching files (need N.1.jpg + N.2.jpg [+ N.3.jpg + N.4.jpg], ...)"); return

    print(f"\n[Composer] Amazon Bundle")
    print(f"   Canvas: {CANVAS_SIZE}x{CANVAS_SIZE} | "
          f"Occupancy: {int(TARGET_OCCUPANCY*100)}% | "
          f"Layout: {LAYOUT_MODE} | Overlap: {OVERLAP_MODE}")
    print(f"   Bundles: {len(groups)}")

    ok = skip = 0
    for bid in sorted(groups, key=lambda x: int(x)):
        items = groups[bid]
        n = len(items)

        if n < 2:
            print(f"   [SKIP] {bid}: only {n} product(s), need at least 2"); skip += 1; continue
        if n > 4:
            print(f"   [SKIP] {bid}: {n} products, max 4 supported"); skip += 1; continue

        print(f"\n{'=' * 50}")

        # Sort by item index (1, 2, 3, 4)
        sorted_items = sorted(items.items(), key=lambda x: int(x[0]))
        paths = [item["path"] for _, item in sorted_items]
        scale_map = {iid: item["scale"] for iid, item in sorted_items}

        names = " + ".join(p.name for p in paths)
        print(f"[Bundle {bid}] {names}")

        try:
            if n == 2:
                create_bundle_image(
                    paths[0], paths[1],
                    output_dir / f"{bid}.jpg", bid,
                    scale1=scale_map.get("1", 1.0),
                    scale2=scale_map.get("2", 1.0),
                    pair_size_weights=PAIR_SIZE_WEIGHTS)
            else:
                create_bundle_image_grid(
                    paths, output_dir / f"{bid}.jpg", bid, scale_map)
            ok += 1
        except Exception as e:
            print(f"   [ERROR] {e}"); skip += 1
    print(f"\n[DONE] {ok} generated, {skip} skipped")
    print(f"       Output: {output_dir.resolve()}\n")


# ============================================================
# CLI
# ============================================================

def main():
    import argparse
    global BG_THRESHOLD, FEATHER, USE_SHADOW, SCALE_MODE
    global REMOVE_WHITE_BG, TARGET_OCCUPANCY, LAYOUT_MODE, OVERLAP_MODE
    global PAIR_SIZE_WEIGHTS
    global ITEM_VISUAL_SIZES

    _t = BG_THRESHOLD; _f = FEATHER; _o = TARGET_OCCUPANCY

    p = argparse.ArgumentParser(description="Amazon Bundle Composer")
    p.add_argument("--input", default=str(INPUT_DIR))
    p.add_argument("--output", default=str(OUTPUT_DIR))
    p.add_argument("--threshold", type=int, default=_t)
    p.add_argument("--feather", type=int, default=_f)
    p.add_argument("--occupancy", type=float, default=_o)
    p.add_argument("--layout", choices=["auto","side_by_side","stacked"],
                   default=LAYOUT_MODE)
    p.add_argument("--overlap", choices=["auto","none","light","medium"],
                   default=OVERLAP_MODE)
    p.add_argument("--no-shadow", action="store_true")
    p.add_argument("--no-remove-bg", action="store_true")
    p.add_argument("--scale-mode", choices=["equal_slot","common_scale"],
                   default=SCALE_MODE)
    p.add_argument(
        "--pair-size-weights",
        help="Two positive linear package-size weights, e.g. 1.0,1.0 or 1.0,1.12",
    )
    p.add_argument(
        "--item-visual-sizes",
        help="Two positive per-item visual-size factors; used by mixed layouts such as box + tool",
    )
    args = p.parse_args()

    BG_THRESHOLD     = args.threshold
    FEATHER          = args.feather
    TARGET_OCCUPANCY = args.occupancy
    LAYOUT_MODE      = args.layout
    OVERLAP_MODE     = args.overlap
    if args.no_shadow:     USE_SHADOW     = False
    if args.no_remove_bg:  REMOVE_WHITE_BG = False
    SCALE_MODE        = args.scale_mode
    if args.pair_size_weights:
        parts = [part.strip() for part in args.pair_size_weights.split(",")]
        if len(parts) != 2:
            p.error("--pair-size-weights requires exactly two comma-separated values")
        try:
            weights = tuple(float(part) for part in parts)
        except ValueError:
            p.error("--pair-size-weights values must be numbers")
        if any(weight <= 0 for weight in weights):
            p.error("--pair-size-weights values must be positive")
        PAIR_SIZE_WEIGHTS = weights
    if args.item_visual_sizes:
        parts = [part.strip() for part in args.item_visual_sizes.split(",")]
        if len(parts) != 2:
            p.error("--item-visual-sizes requires exactly two comma-separated values")
        try:
            sizes = tuple(float(part) for part in parts)
        except ValueError:
            p.error("--item-visual-sizes values must be numbers")
        if any(size <= 0 for size in sizes):
            p.error("--item-visual-sizes values must be positive")
        ITEM_VISUAL_SIZES = sizes

    batch_generate(Path(args.input), Path(args.output))


if __name__ == "__main__":
    main()

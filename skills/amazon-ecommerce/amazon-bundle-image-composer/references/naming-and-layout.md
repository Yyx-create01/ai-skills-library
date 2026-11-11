# Naming and layout reference

## Input naming

Group products by the number before the dot:

```text
img_input/
  1.1.jpg
  1.2.jpg
  2.1.png
  2.2.png
  3.1.jpg
  3.2.jpg
  3.3.jpg
```

- `1.1 + 1.2` generates `1.jpg`.
- `2.1 + 2.2` generates `2.jpg`.
- Each group supports 2–4 products.
- Supported extensions: JPG, JPEG, PNG, and WEBP.

## Relative product size

Append `_sXX` to reduce a product after automatic layout sizing:

```text
4.1.jpg
4.2_s60.jpg
```

This renders product 2 at 60% of its normal layout size. Valid script scaling is clamped to 20–100%.

## Automatic output

The composer writes `N.jpg` to the selected output directory. Images are 2000×2000, white-background, high-quality JPG files.

## Special terminal-kit plus tool rule

When a pair is classified as one `box_like` product and one `long_horizontal` product, automatic mode uses `box_tool_custom`:

- terminal/connector box: upper center, back layer;
- tool: enlarged horizontally, lower foreground;
- product pixels and packaging text remain unchanged.

This routing is bypassed only when the caller explicitly forces a generic layout with `--layout` or defines a bundle-specific layout override in the script.

## Useful options

```powershell
python compose_bundle.py --input img_input --output img_output
python compose_bundle.py --occupancy 0.91
python compose_bundle.py --threshold 240
python compose_bundle.py --layout side_by_side
python compose_bundle.py --layout stacked
python compose_bundle.py --overlap none
python compose_bundle.py --no-shadow
```

- Lower `--threshold` for more aggressive white-background removal.
- Higher `--threshold` to protect light-colored product regions.
- Use forced layout only when the user explicitly requests it or automatic composition is visibly wrong.

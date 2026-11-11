# Bundle packaging scale rules

Use the Feishu lookup product-name fields (`主产品品名` and `副产品-品名1`) as the primary packaging identity source. Preserve the corresponding value as `internal_name` for each manifest product. Amazon source-image pixel dimensions, crop, whitespace, label colors, and camera angle are not evidence of real package size.

## Deterministic name rules

Apply these rules in order:

1. If `internal_name` contains the exact Chinese text `蓝黄`, classify it as `blue_yellow_box` with `visual_size: 1.0`, regardless of PCS count
2. Otherwise, if `internal_name` contains `盒装`, classify it as `ordinary_plastic_box` and parse the `NNNPCS` count case-insensitively
3. For an ordinary box: count ≤120 → `0.8`; count 121-400 → `1.0`; count >400 → `1.12`
4. If a name contains `盒装` but has no parseable PCS count, stop for review rather than guessing
5. Do not classify a product from blue/yellow insert cards, printed labels, or graphics in the Amazon image

When explicit `package_family` or `visual_size` values are also present in the manifest, they must agree with the name-derived values; a conflict is an error.

## Known packaging families

| Package family | Rule | Manifest values |
|---|---|---|
| Blue-yellow box | All blue-yellow boxes use the same physical box size | `package_family: blue_yellow_box`, `visual_size: 1.0` |
| Ordinary plastic box, 120PCS or fewer | These use the same small plastic box | `package_family: ordinary_plastic_box`, `visual_size: 0.8` |
| Ordinary plastic box, 121-400PCS | These use the standard plastic box | `package_family: ordinary_plastic_box`, `visual_size: 1.0` |
| Ordinary plastic box, more than 400PCS | This is a slightly larger plastic box | `package_family: ordinary_plastic_box`, `visual_size: 1.12` |

The coefficients are linear display-size relationships supplied by the user and apply only when the Bundle compares terminal boxes. Relative to the standard `1.0` box, `0.8` renders at 80% linear size and `1.12` renders at about 112% linear size while preserving the source aspect ratio. A terminal box paired with a tool ignores these coefficients and uses the fixed box-tool composition. Change the `1.12` maintained default when measured dimensions become available.

## Verified current products

| ASIN | Internal product | Package family | Visual size |
|---|---|---|---:|
| `B0D1JYN6TL` | HX1830, 100PCS spade assortment | `ordinary_plastic_box` | `0.8` |
| `B07RT4RSGJ` | HX1052, 260PCS spade assortment | `ordinary_plastic_box` | `1.0` |
| `B08HK1Q4F6` | HX1129, 260PCS ring assortment | `ordinary_plastic_box` | `1.0` |
| `B07Q3JJRY8` | HX1045, 330PCS butt assortment | `ordinary_plastic_box` | `1.0` |
| `B08JGFGQXL` | HX1060, 520PCS terminal assortment | `ordinary_plastic_box` | `1.12` |

## Manifest example

```json
{
  "asin": "B000000000",
  "image_path": "source/B000000000.jpg",
  "internal_name": "示例盒装-100pcs",
  "scale": 1.0
}
```

The script derives `package_family: ordinary_plastic_box` and `visual_size: 0.8` from this name. `scale` remains a final manual art-direction correction and should normally stay at `1.0`.

## Validation

- Same-family products with equal `visual_size` must have equal visible product area within 5% after layout.
- A `0.8` package should render at approximately 80% of the linear visual size of a `1.0` package, subject to canvas fit.
- A `1.12` package should render at approximately 1.12 times the linear visual size of a `1.0` package, subject to canvas fit.
- Never stretch width and height independently.
- Do not normalize unrelated products such as a terminal box and a crimping tool.
- For an ordinary plastic terminal box paired with a tool, ignore all packaging `visual_size` coefficients and per-product `scale` values. Render both products at the dedicated box-tool layout's maintained fixed sizes; do not compare the box against the `0.8`, `1.0`, or `1.12` scale table.
- The maintained box-tool composition uses a box height of 1400 px and a tool span of 1800 px on the 2000×2000 canvas, matching the user-approved reference composition. The large foreground tool, rather than a smaller box, creates the intended visual hierarchy.
- An ordinary-plastic-box-and-tool pair must use the composer's `auto` layout and `auto` overlap. This activates the dedicated composition with the box upper/back and the tool lower/front.
- Detect tool-side products from the Feishu internal name, including `工具`, `电缆剪`, `压线钳`, `压接钳`, `剥线钳`, and `剪线钳`. Force the dedicated composition even when the Amazon main image contains multiple tools or its cropped silhouette is not long-horizontal.
- For a tall multi-tool main image, preserve the full product group and cap its displayed height at 1550 px instead of forcing the 1800 px width and clipping the tools. Bottom-align that group in the foreground while retaining the box in the upper/back position.
- A `blue_yellow_box` terminal assortment paired with a tool or multi-tool kit is a separate layout family: always place the blue-yellow box on the left and the complete tool-side main image on the right, use `side_by_side` with `none` overlap, and do not use the ordinary-box upper/back plus tool lower/front composition.

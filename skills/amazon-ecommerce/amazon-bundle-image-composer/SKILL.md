---
name: amazon-bundle-image-composer
description: Batch-compose Amazon Bundle main images from grouped white-background product photos. Trigger for requests such as 生成bundle图片、Bundle主图、组合产品图、端子加工具合成，or when product images are placed in input/img_input for compositing. Use deterministic compositing to preserve packaging text; do not use as the primary workflow for lifestyle scenes or generative product redesign.
---

# Amazon Bundle Image Composer

Create 2000×2000 white-background JPG Bundle images while preserving the original products, packaging, labels, colors, and printed text.

## Workflow

1. Locate the user's product images. Prefer `img_input/`; if the user says `input/` and it does not exist, check `img_input/` before reporting a missing folder.
2. Group files using the `N.M` naming convention. Read [references/naming-and-layout.md](references/naming-and-layout.md) when filenames, scaling, or layout behavior needs explanation.
3. Run the bundled deterministic composer from the user's project/workspace directory:

   ```powershell
   python <skill-directory>\scripts\compose_bundle.py --input <input-directory> --output <output-directory>
   ```

   Use absolute paths when the skill directory or workspace is uncertain. The script requires Pillow. If `PIL` is unavailable, report the missing dependency instead of silently switching to generative image creation.
4. Treat a user's request to regenerate images from newly placed inputs as authorization to update the corresponding numbered outputs (`N.jpg`). Preserve unrelated output files.
5. Inspect every generated image. Verify output count, 2000×2000 dimensions, safe white margins, complete products, readable packaging, and no obvious background-removal damage.
6. Report the saved output paths and identify any skipped or questionable group.

## Layout rules

- Two box-like products: place side by side.
- Two horizontal products: normally stack vertically.
- Three products: use the asymmetric main-product layout.
- Four products: use a 2×2 grid.
- A box-like terminal/connector kit plus one long horizontal tool: always use the special `box_tool_custom` layout—box centered in the upper/back layer and tool enlarged across the lower/front layer. This rule takes precedence over generic stacked layout when automatic layout is enabled.
- Respect `_sXX` filename scaling for real-world relative size adjustments.

## Invariants

- Preserve all original product and packaging text; never invent, rewrite, translate, or repair labels during ordinary Bundle composition.
- Use a pure white background, no promotional badge, no added copy, and no watermark unless the user explicitly requests them.
- Do not substitute AI-generated product replicas for the supplied product photos.
- Keep products fully inside the canvas and avoid excessive overlap that hides bundle contents.

## Verification

Use an image viewer for visual QA and a Pillow-based dimension/bounding-box check when available. A successful command alone is not sufficient verification.

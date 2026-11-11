---
name: amazon-bundle-automation
description: Read 2-5-ASIN bundle rows from the configured Feishu Base, collect each product's Amazon title, structured highlights, bullets, and main image, compose a compliant bundle main image, generate an evidence-grounded Bundle title, Item Highlights, and five bullets, then write them to the project's Bundle fields. Use for this 飞书多维表格驱动的 Bundle 主图与文案生成；do not use for unrelated listing work or high-volume crawling.
---

# Amazon Bundle Automation

Turn each pending Feishu Base row into a traceable bundle listing package. Use the existing deterministic `compose_bundle.py` in this workspace for the final image; do not redraw or creatively alter products.

## Required references

- Read [references/feishu-schema.md](references/feishu-schema.md) before reading or writing Base records.
- Read [references/amazon-collection.md](references/amazon-collection.md) before opening Amazon pages or downloading images.
- Read [references/copy-rules.md](references/copy-rules.md) before drafting the title and five bullets.
- Read [references/packaging-scale.md](references/packaging-scale.md) before creating the image manifest for boxed products.

## Workflow

1. Confirm the Base field mapping from the user's Base URL or the defaults in `feishu-schema.md`. Pass the URL with `--base-link` or `FEISHU_BASE_LINK`; keep app credentials in environment variables only.
2. Fetch rows with `scripts/feishu_bitable.py list`, using the bound view and all five ASIN fields: `主产品ASIN` and `副产品-ASIN1` through `副产品-ASIN4`. Keep only rows whose `Bundle-标题` is empty unless the user requests regeneration. Default to at most 10 rows per run.
3. Require 2-5 valid ASIN entries from the non-empty ASIN fields. Repeated ASINs are allowed and mean that the Bundle includes multiple units of the same product; preserve every field occurrence as a separate ordered manifest product and never deduplicate it. Use the corresponding `主产品品名` and `副产品-品名1` through `副产品-品名4`, plus `Bundle-SKU` and `Bundle-品名`, as row-supplied bundle identity facts, not as a substitute for Amazon evidence. Preserve every Feishu product name as `internal_name` in the image manifest because packaging family and size are derived from that field.
4. For each ASIN, first use a complete prefetched evidence file supplied by the web job or the persistent local source catalog described in `amazon-collection.md`. The local catalog may contain previously verified Amazon evidence or a SellerSprite MCP response captured on an earlier cache miss. When complete cached evidence exists, do not visit Amazon again. Only use the Browser workflow when no approved local evidence source exists.
5. Save a per-record evidence file containing the product URL, ASIN, source title, structured overview/highlight facts, source bullets, image path, and collection timestamp. Convert those sources into verified information units; exclude promotions, guarantees, rankings, ratings, and unsupported claims. Never infer missing specifications from the image alone.
6. Create a manifest and run `scripts/stage_and_compose.py`. Include each Feishu `internal_name`; the script deterministically infers `package_family` and `visual_size` from `packaging-scale.md`. Explicit values are optional and must agree with the product name or the script stops. Size coefficients apply only when comparing terminal boxes; a terminal-box-and-tool pair ignores the box coefficient and uses its dedicated fixed composition. The script stages the downloaded images, invokes `compose_bundle.py`, and produces a 2000x2000 JPG.
7. Inspect the generated image. It must contain all 2-5 included product entries exactly once, including repeated units when the same ASIN occupies multiple fields, preserve product appearance, use a pure-white background, contain no promotional text/badges/watermarks, and avoid misleading scale or accessories. Re-run with a layout or scale adjustment if needed.
8. Draft one title, one Item Highlights string, and exactly five bullets from the verified information units. The Bundle title must spell the brand exactly as lowercase `haisstronica`. Follow `copy-rules.md`, including its evidence-constrained FABE-lite structure for every bullet. Add `spec_validation` groups for every included product's selection-critical specifications and forbidden phrases for any misleading merged range, then run `scripts/build_result_fields.py`; unsupported claims, missing Title/Item Highlights specification coverage, and unvalidated over-limit copy are not allowed.
9. Write `主图`, `Bundle-标题`, `Bundle-亮点`, and `Bundle-五点1` through `Bundle-五点5` back with `scripts/feishu_bitable.py`. This table has no status/error fields, so keep evidence and row errors in the local work directory. Continue after a row-scoped failure; never replace non-empty outputs unless the user requested regeneration.

## Image handling

- Treat Amazon images as source product assets. The normal path is download -> remove white edge background if needed -> deterministic layout.
- Same-family boxes must follow `packaging-scale.md`. Do not let source resolution, crop, whitespace, or camera angle create an unsupported one-large/one-small relationship.
- Do not use generative image editing to recreate packaging, labels, colors, quantities, or accessories.
- If the public main image is not usable and the user authorizes AI cleanup, use only background extraction or edge cleanup, lock the product as an invariant, compare the result against the source, and retain the original download in the evidence folder.
- Stop and ask the user to handle a CAPTCHA or sign-in blocker. Never bypass Amazon access controls.

## Mutation and retry boundaries

- Listing records is read-only. Uploading images, changing status, or writing copy modifies the user's Base.
- A direct request to process/generate the Base rows authorizes those row-scoped writes. Repeated submissions from this project's web form create a new Base row and must write only that new record; never locate or overwrite an older row with the same ASIN combination. Otherwise show the proposed field mapping and dry-run output before the first write.
- Retry an individual network operation once. Do not loop on CAPTCHA, access-denied, missing ASIN, or field-schema errors.
- For sustained or high-volume collection, recommend an authorized Amazon data API instead of browser collection.

## Commands

```powershell
python scripts/feishu_bitable.py list --base-link "https://xa0j7ax4q5v.feishu.cn/base/PCXGbXwVsahoD8sjnphcUouGneb?table=tblmncs38qzJejjP&view=vewxSfAAmv" --asin-field "主产品ASIN" --asin-field "副产品-ASIN1" --asin-field "副产品-ASIN2" --asin-field "副产品-ASIN3" --asin-field "副产品-ASIN4" --only-empty-field "Bundle-标题" --output pending.json
python scripts/stage_and_compose.py --manifest work/rec_xxx/manifest.json
python scripts/build_result_fields.py --listing-json work/rec_xxx/listing.json --output work/rec_xxx/result-fields.json --report work/rec_xxx/copy-validation.json
python scripts/feishu_bitable.py update --record-id rec_xxx --fields-json work/rec_xxx/result-fields.json
python scripts/feishu_bitable.py upload --record-id rec_xxx --field "主图" --file work/rec_xxx/bundle.jpg
```

Run commands from the skill directory, or pass explicit paths. Use `--dry-run` on update/upload while validating a new Base schema.

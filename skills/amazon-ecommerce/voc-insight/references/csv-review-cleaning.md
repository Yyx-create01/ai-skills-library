# CSV Review Cleaning

Use this reference whenever a VOC run starts from a review CSV, spreadsheet, or exported review database.

The cleaning step is not optional. Do it before persona, scenario, journey, pain, or listing judgment.

## Core Principle

Preserve the raw table first. Do not delete rows before audit.

For each source file:

- keep original row order
- keep original columns
- create a stable `row_id`
- map raw field names to normalized names
- add cleaning/status columns
- verify normalized row count equals raw row count
- record all exclusions or downgrades

If row counts do not match, stop and fix the cleaning pass before reporting conclusions.

## Field Mapping

Map likely source columns into normalized fields:

| Normalized Field | Common Source Names |
| --- | --- |
| `row_id` | ID, 评论ID, review id, generated row number |
| `asin` | ASIN, Asin, 产品ASIN, ASIN(查) |
| `brand` | 品牌, 品牌(查), brand |
| `rating` | 星级, 星级数值, Rating, star |
| `title` | 评论标题, review title, Title |
| `body` | 评论正文, 评论内容, Content, review body |
| `reviewer` | 评论者, userName, reviewer |
| `review_date` | 评论日期, date |
| `verified_purchase` | 是否认证购买, VP, verified purchase |
| `vine` | Vine评论, vine |
| `helpful_count` | Helpful数, helpful |
| `variant` | SKU, variant, size, color |
| `has_image` | 含图片, image flag, 图片附件 |
| `image_url` | 图片链接, imageUrlList |
| `raw_topic_label` | 问题大类, 关键主题, 运营标注, 情感 |

Treat `raw_topic_label`, existing AI labels, and operations labels as hints, not truth. Validate from the review text before using them.

## Required Cleaning Columns

Add these columns to `normalized-review-pool.csv`:

| Field | Meaning |
| --- | --- |
| `raw_row_number` | Original row position. |
| `row_id` | Stable row ID used in all later evidence tables. |
| `category_relevance` | 1/0 or relevant/unrelated for the current product category. |
| `effective_status` | effective, low_info_positive, empty_body, unrelated, logistics, wrong_item, service_only, price_only, duplicate, multi_object, unclear. |
| `noise_reason` | Why the row is excluded or downgraded. |
| `object_scope` | target product, competitor product, other product, multiple products, unclear. |
| `evidence_use` | usable, caveat_only, context_only, exclude. |
| `cleaning_note` | Short reason when judgment is not straightforward. |

## Category Relevance

Use a strict first pass:

- 1 / relevant: directly discusses the current product category or a directly comparable use.
- 0 / unrelated: irrelevant, spam, ad, gibberish, unrelated chat, or only a vague mention.
- Very short generic praise such as `good`, `nice`, `love it`, or `works great` with no task detail should be `low_info_positive`, not evidence for a pain or persona.

Do not remove unrelated or low-information rows silently. Keep them in the normalized file with status labels.

## Effective Status Rules

Use these common statuses:

| Status | Use |
| --- | --- |
| `effective` | Contains a usable task, failure, uncertainty, consequence, or concrete positive baseline. |
| `low_info_positive` | Positive but too short/generic for task analysis. |
| `empty_body` | No usable review body. |
| `unrelated` | Not about the product category or comparable task. |
| `logistics` | Shipping, delivery, packaging damage only, unless it creates product trust failure. |
| `wrong_item` | Wrong product received; do not convert into product-body failure. |
| `service_only` | Only customer service or seller interaction. |
| `price_only` | Only price complaint/praise without task evidence. |
| `duplicate` | Exact or near-duplicate row; keep row, mark duplicate, and point to duplicate source when possible. |
| `multi_object` | Mentions multiple products or bundled objects; split in coding or downgrade if attribution is unclear. |
| `unclear` | Ambiguous meaning, translation issue, or insufficient context. |

High-star caveats remain effective when they reveal a task limit, learning curve, product boundary, or buyer uncertainty.

## Cleaning Audit Output

Create `csv-cleaning-audit.csv` for every formal VOC run.

Recommended fields:

| Field | Meaning |
| --- | --- |
| `source_file` | Input filename. |
| `raw_rows` | Source row count excluding header. |
| `normalized_rows` | Row count after normalization. Must match raw rows unless explicitly explained. |
| `row_count_match` | yes/no. |
| `effective_rows` | Rows used as VOC evidence. |
| `low_info_positive_rows` | Generic positive rows kept as satisfaction baseline only. |
| `excluded_or_downgraded_rows` | Rows not used as full VOC evidence. |
| `missing_required_fields` | Missing important source fields. |
| `field_mapping_note` | Important raw-to-normalized mapping choices. |
| `cleaning_boundary` | What this source can and cannot prove. |

Also record status counts in the evidence ledger.

## Label Extraction Rules

When extracting tags from cleaned reviews:

- first create open labels from real wording
- then merge semantic duplicates
- keep one row per final tag in the codebook
- include definition, include examples, exclude examples, and evidence quote
- avoid duplicate evidence quotes across tags unless only one row supports both
- sort tags by module or journey order when the table is meant to be read operationally

## Fixed Label Statistics

When using a fixed tag/codebook:

- do not add, rename, or merge labels during the statistics pass
- scan every effective row against the fixed labels
- allow one row to hit multiple labels
- calculate hit count and percentage from the stated denominator
- keep sentiment buckets visible when sentiment is used

Any statistic used in a report must trace to row-level hits.

Fixed labels are not a replacement for semantic coding. If fixed labels are produced by keyword, regex, AI classifier, or exported operations tags, they are candidate labels only until semantic QA is complete.

Before using fixed-label statistics in a formal report:

- inspect high-signal rows directly
- confirm each selected row has one primary code
- confirm secondary labels are explicitly supported
- audit rows with 4+ labels
- audit top example rows for every top pain
- downgrade or rerun if false positives change the reading

## Common Mistakes

- deleting irrelevant rows before counting
- treating short praise as evidence of a scenario or persona
- using operations labels as ground truth
- skipping row-count reconciliation
- mixing persona, scenario, journey, need, and pain into one label
- jumping from tag count directly to conclusion without task-failure explanation
- treating regex/script labels as final VOC coding
- calling a CSV run formal before semantic coding QA and tag pollution QA

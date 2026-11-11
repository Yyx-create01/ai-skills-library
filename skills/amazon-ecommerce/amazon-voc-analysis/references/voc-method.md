# VOC Analysis Method (detailed)

Read after `SKILL.md`. Concrete query recipes, lark-cli gotchas, and how to derive each analysis layer. Examples use the grommet VOC table (base `<base-token>`, table `<table-id>`, 1,680 reviews); adapt field names per table.

## 0. lark-cli / lark-base gotchas (verified 2026-06)

- **Strip the proxy warning.** `lark-cli` prints `[WARN] proxy detected…` before JSON. Set `LARK_CLI_NO_PROXY=1` and/or slice from the first `{`. `scripts/voc_query.py` handles this.
- **record-list response is nested & column-ordered.** Rows are at `data.data` as a **list of arrays** in the order of the requested `--field-id` (NOT objects). `record_id_list` is separate. (e.g. `["R…ID", ["★1"], "HAPDEN", ["产品质量缺陷"], "body…", 1]`.)
- **data-query datetime/star FILTERS are unreliable** in this CLI version (empty/garbled). So:
  - **Recency**: do NOT filter by date in data-query. Pull the keyword set with `record-list` (contains filter works) including the date field, and **bucket by date locally in Python** (`voc_query.py recency`).
  - **Star-scoped keyword counts**: same — pull with record-list + local filter, or accept the full-table count with a sentiment caveat.
- **`contains` text filter works** in both record-list `--filter-json '[["评论正文","contains","rust"]]'` and data-query `filters.conditions[].operator="contains"`. Use it for keyword grounding.
- **select-field filter** uses `intersects` with an array: `["问题大类","intersects",["使用体验问题","产品质量缺陷"]]`.
- **checkbox filter**: `["含图片","is",true]`.
- **data-query count** on a field counts non-null rows; use it for distributions and reconcile against a star total (star is usually fully populated).

## 1. Field-map (Phase 0)

`voc_query.py <base> <table> fields`. Map the table's columns to the roles the script needs and override via flags if names differ:

| Role | grommet field | flag |
|---|---|---|
| unique review id | 亚马逊评论ID | `--idfield` |
| review body | 评论正文 | `--bodyfield` |
| review date | 评论日期 | `--datefield` |
| star | 星级 | `--starfield` |
| brand | 品牌 | `--brandfield` |
| ASIN | ASIN | `--asinfield` |
| helpful | Helpful数 | `--helpfulfield` |

Also note optional fields present: verified-purchase, Vine, has-image + image url/attachment, pre-tags (问题大类/关键主题), sentiment.

## 1.5 Tag backfill (Phase 0.5) — when 问题大类 is empty or sparse

For new VOC tables, expect `问题大类 / 关键主题` to be empty. Do not downgrade the report for that reason.
Backfill `问题大类` first, write it to Base, then run the quantitative backbone.

```bash
# export a small pilot first
python3 scripts/voc_query.py B T untagged --limit 20 --out work/untagged-pilot.jsonl

# after AI assigns existing select options only:
# {"field":"问题大类","assignments":{"产品质量缺陷":["rec..."],"正面反馈":["rec..."]}}
python3 scripts/voc_query.py B T apply-tags --plan work/pilot-tags.json     # dry-run
python3 scripts/voc_query.py B T apply-tags --plan work/pilot-tags.json --commit
python3 scripts/voc_query.py B T tagcheck --plan work/pilot-tags.json --limit 20

# then export/apply the remainder in batches
python3 scripts/voc_query.py B T untagged --out work/untagged-rest.jsonl
```

Tagging rules:
- Use only existing `问题大类` select options from `fields`; never invent categories.
- Fill empty cells only. `apply-tags` refuses to overwrite existing human or previous tags.
- Judge body + star together; be negation-aware (`didn't break` is not `产品质量缺陷`).
- ★4-5 with no complaint -> `正面反馈`; mixed review with a real complaint -> defect category wins.
- Unsure -> more specific option if evidence supports it; truly unclassifiable remains untagged and is reported as residue.
- Record provenance in the report and JSON: `tag_source: AI预标 YYYY-MM-DD, pilot/tagcheck N rows`.

After tagging, `group 问题大类` must reconcile with total + remaining-empty. Counts from AI pre-tags are labeled
`[DB全量·AI预标]`; human-maintained tags remain `[DB全量·人工标注]`.

## 2. Quantitative backbone (Phase 1) — the coverage ledger

```bash
voc_query.py B T group 星级          # reconcile: Σ must equal total
voc_query.py B T group 问题大类       # coarse category distribution
voc_query.py B T group 品牌
voc_query.py B T group2 品牌 问题大类  # brand × category defect heatmap
voc_query.py B T group2 ASIN 问题大类  # per-ASIN neg structure
```

**Coverage ledger** to put at the top of the report (the anti-hallucination proof):
- total reviews; by-star with `Σ = total ✓`; by-brand; by-ASIN.
- **gaps**: untagged rows (empty category), under-tagged fine themes → state explicitly.
- sentiment split: 正面(★4-5) / 中(★3) / 负面(★1-2).

Brand/ASIN neg-rate = 1 − 正面/total. Lowest-satisfaction ASINs = best attack targets; cleanest = avoid head-on.

## 3. Keyword grounding (Phase 2)

The pre-tags miss fine pains. Count them over the **full table**:

```bash
for kw in rust align broke "punch through" magnet cheap bent stainless; do
  voc_query.py B T kwcount "$kw"; done
# scenes:
for kw in tarp canvas leather banner outdoor shade boat sail; do
  voc_query.py B T kwcount "$kw"; done
```

Caveats to record: ambiguous tokens (`hard`/`easy`) carry context — only count them as a pain inside negative reviews, or label the ambiguity. Label every keyword metric `[DB全量]`.

## 4. Recency (Phase 3)

```bash
for kw in rust align broke "punch through" magnet; do voc_query.py B T recency "$kw"; done
```

Outputs total / near-12mo% / near-6mo% / brand split. Flag each pain:
- `[仍活跃]` if it persists in the last 6–12 months (esp. on the ASINs you'll fight) → safe to build differentiation on.
- `[疑似已修]` if recent reviews drop it → do NOT anchor differentiation here.

This is the single most important guard against building a product wedge on a pain a competitor's recent relaunch already fixed.

## 5. Qualitative sampling (Phase 4) — id-traced quotes

```bash
# pains: sample negatives by helpful
voc_query.py B T sample 使用体验问题 --values 使用体验问题 产品质量缺陷 配件/数量问题 --limit 40
# drivers: sample positives
voc_query.py B T sample 正面反馈 --limit 22
```

For **image-negatives** (skill3 fuel), pull rows with has-image=true + negative stars, returning the image-url field, e.g.:
```bash
lark-cli base +record-list --base-token B --table-id T --as user \
  --filter-json '{"logic":"and","conditions":[["含图片","is",true],["星级","intersects",["★1","★2"]]]}' \
  --sort-json '[{"field":"Helpful数","desc":true}]' \
  --field-id 亚马逊评论ID --field-id 品牌 --field-id 星级 --field-id 图片链接 --field-id 评论正文 --limit 12 --format json
```

Extraction rules: each pain/driver = `item + brand(s) + 3-5 quotes`, every quote `id|star|brand|text`. Prefer verified-purchase; mark Vine separately. **No quote without an id.**

## 6. Synthesis + derived analysis (Phase 5)

### 6.0 Synthesis layer — lead with this (product thinking)
Before listing pains, frame the report so a PM reads *meaning*, not a count dump:
- **Core thesis**: what is the buyer *actually* buying? Reframe "tool hard to use" into the real job (e.g. "买的是一个不可逆的安装结果"). This single sentence reorients the whole report.
- **Task chain**: split purchase/use into stages; each stage states `判断什么 / 买前看不见什么 / 失败后怎样`. Pains then attach to a stage.
- **2×2 quadrant** (买前能否判断 × 结果是否成功): 成功基线(保留线) / 边界错配(回产品定义或明确边界) / 表达机会(成功条件前置成图像) / **核心风险=主战场**. This decides what goes to **product definition** vs **page evidence**. Note: percentages here are 风险热度, not market share.

### 6.1 Task-failure lens on every pain
- **Pain board**: per theme = severity (freq + helpful + deal-killer?) + scope `[DB全量]/[采样]` + recency flag + universal? + brands_most + aspect + **task / stage / irreversible-consequence / buy-time-invisible?** + quotes + **evidence_boundary** + `maps_to{bundle,listing,image}`. The task-failure lens often surfaces pains the tags under-weight (e.g. 套装缺件/流程不闭环, 尺寸兼容链) — keyword-ground them (`kwcount missing/instructions/washer`) before elevating.
- **Evidence boundary (anti-over-read)**: each pain + each image states what it does NOT prove ("只证该任务失败, 不证材质牌号/不证全部批次"). Never generalize one image/tag to all products.
- **Universal vs brand-specific**: a pain across all major brands = safest claim. Cross with supply-risk → low-risk + universal pains are the headline wedges.
- **Return drivers**: which deal-killers explicitly trigger returns ("passed my return date", "huge lie", "deal killer"). These must be engineer-fixed + pre-empted in main image.
- **Aspect map**: bucket pains/drivers into Amazon "Customers say" aspects (Quality / Durability / Functionality / Ease of use / Value). Predicts what the AI summary will tag on competitor (and your) pages.
- **Buyer questions (Rufus)**: phrase the top objections as the questions a buyer asks Rufus ("Will it rust outdoors? Punch through thick canvas? Hard to squeeze?"); mark high-frequency ones. Copy/A+/QA must answer them semantically.
- **Scenes & task-role personas**: from review language + scene keyword counts → JTBD clusters with id evidence. **Personas = task roles only** (谁在什么任务卡住、损失什么); **refuse to fabricate age/gender** — the review corpus can't support demographics. Tag each role's `evidence_level` (inferred / image-supported).
- **Per-ASIN targeting**: rank target ASINs by review volume × low satisfaction (from `group2 ASIN 问题大类`).
- **Claim gaps**: competitor listing claims (pull competitor bullets via the category skill's asin_detail if available) vs VOC failures → "proof-style" copy fuel.
- **Opportunity sizing**: express each pain as mentions / % of total / % of negatives (label estimate, 风险浓度 not market share).
- **Operations-visual table** (feeds the image skill): per scene → `必须特写 / 要证明的点 / ⚠️不要过度承诺什么 / 资产优先级`. Turn the 2×2 "表达机会" (success conditions hidden in reviews) into must-show evidence.
- **Product-definition table** (feeds the bundle skill / next stage): per verified failure → `产品定义 / 证据(P-ids) / 边界(评论能/不能定什么) / 下一阶段判断`. This converts VOC into product-spec questions without over-claiming structure.

### 6.2 Cleaning audit + degradation note (do in Phase 1, report it)
- **Cleaning audit**: total, star-reconcile (Σ=total ✓), image-row count, distinct ASIN/brand, dedup/empty/CLI-limit note (state honestly — e.g. `countDistinct` unavailable → spot-checked, counts on full N).
- **Degradation note** (lead the report): list missing evidence (Q&A / target-ASIN full listing images / A+ / video / competitor page images) → "页面表达类" conclusions are **direction only**.

## 7. Output framing (Phase 6) — L1 vs L2

- **L1 (lock now, spec-independent)**: pains, drivers, claim-gaps, scenes, personas, brand & ASIN map, return-drivers, buyer-questions, aspect-map. → feeds the bundle skill immediately.
- **L2 (placeholder, fill after PO gives real specs/material/packaging)**: `pending_substantiation` (which strong claims need which evidence) + image_evidence. → feeds listing/image once the order is placed.

Write all three files; keep numbers identical across json/md/html (json is SSOT). See `references/voc_findings_schema.md`.

## 8. Quality checklist before delivery

- [ ] Σ(stars) = total reported, untagged gaps stated.
- [ ] every pain has a recency flag; differentiation only on `[仍活跃]`.
- [ ] every quote has a review-id; spot-check ~5 by id against the table.
- [ ] every metric labeled `[DB全量]` or `[采样]`; ambiguous keywords caveated.
- [ ] small-sample brands flagged; no strong claim on <~70 reviews.
- [ ] strong claims routed to `pending_substantiation`; no absolute terms.
- [ ] report leads with synthesis (degradation note → thesis → task chain → 2×2); ledger sits as the audit layer near the end.
- [ ] every pain has the task-failure lens (task/stage/irreversible/invisible) + an `evidence_boundary`; every image has a `boundary`.
- [ ] personas are task-roles only (no age/gender); each has evidence_level.
- [ ] operations-visual + product-definition tables present; tag-hit % labeled 风险浓度 (not market share).
- [ ] downstream_handoff present for bundle/listing/image.

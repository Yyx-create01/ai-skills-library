---
name: amazon-voc-analysis
description: Use when the user wants Amazon competitor review (VOC) analysis from a Feishu/Lark Base review table — defects, drivers, scenes, personas, brand/ASIN weakness — feeding downstream bundle/listing/image. Trigger on "做VOC分析" / "竞品评论分析" / "VOC报告". Separately, triggers the **pain-point deep-dive** (Phase 7) — mechanism-level per-ASIN breakdown + bilingual review CSV for one pain — on "把P1/P2/P3细化" / "这个痛点到底是哪里的问题".
---

# Amazon VOC Analysis

## Goal

Turn a large pile of Amazon competitor reviews (hundreds–thousands, usually in a Feishu/Lark Base table) into a **traceable, no-hallucination VOC findings report** that downstream skills (bundle / listing / image) consume.

It answers: what do buyers hate (defect themes, weighted, recency-checked), what drives purchase, which competitor/ASIN is weakest where, what scenes & personas exist, where competitors' claims fail, and how each finding feeds product spec, listing copy, and creative — **with every number traceable to a DB query and every quote traceable to a review-id**.

## When To Use

Trigger when the user:
- gives a Feishu/Lark Base review table and asks to analyze the VOC
- asks "what do buyers love/hate", "find the defects/drivers", "competitor review analysis", "VOC报告"
- needs the VOC foundation before bundling / writing listings / making images

## Boundary

- This is the **upstream foundation**. It produces findings + a machine-readable `voc_findings.json`; it does **not** write the listing or make images (those are downstream skills).
- Output is split **L1 (lock now, product-spec-independent)** vs **L2 (placeholder, fill after the PO gives real specs/material/packaging)**.
- Default evidence source: the user's Feishu/Lark Base VOC table via `lark-base` (lark-cli). Never invent review facts.

## The Anti-Hallucination Architecture (non-negotiable — this is the point of the skill)

**Separate "counting" from "reading". Numbers come only from the database; the AI never counts.**

1. **Quantitative backbone — DB aggregation over ALL rows.** Every frequency/share comes from `lark-cli base +data-query` / `+record-list` over the full table, not from the model reading reviews. Use `scripts/voc_query.py` (robust wrapper).
2. **Coverage ledger / reconciliation.** Σ(per-star counts) must equal the total (e.g. 1680). Untagged rows (empty category) are **reported as a gap, never silently dropped**. Every brand/ASIN appears in the matrix even at 0.
3. **Quotes must carry a review-id.** Every verbatim quote carries `review_id + star + brand (+asin)`. A sentence with no id is **rejected** as evidence — the AI may summarize/group, never fabricate a quote or a count.
4. **Bounded sampling for the qualitative layer.** Read a capped, Helpful-sorted sample per theme (e.g. negatives Top40, positives Top22) — never "summarize N-thousand from memory".
5. **Tags are generated first when absent.** Future VOC tables may arrive with empty `问题大类/关键主题`; that is the normal case, not a blocker. Run Phase 0.5 to AI pre-label every untagged row into the existing select taxonomy, write it back to Base with a pilot-first workflow, then use the tags as the DB backbone. If both fields are empty, backfill **both**; only allow sparse `关键主题` when genuinely ambiguous and state the residue. Supplement with **full-table keyword counts** (`kwcount`) and label each metric `[DB全量·AI预标]` / `[DB全量·人工标注]` / `[采样]`.
6. **Recency check.** Pull each key pain's keyword set and bucket by review date locally (`recency`). Flag each pain `[仍活跃]` / `[疑似已修]`. A differentiation built on a pain competitors already fixed is wrong — this catches it.
7. **Verification pass.** Spot-check a sample of AI-attributed quotes against the rows by id before delivery.

## Required input fields (build a field-map first)

Confirm via `voc_query.py <base> <table> fields`. Needed: a **unique review id**, **star**, **review body**, **review date**, **brand**, **ASIN**, **helpful count**. Nice-to-have: verified-purchase, Vine, has-image + image url/attachment, pre-tag category/theme, sentiment. Override default field names per table via the script's `--*field` flags.

## Analysis dimensions

Three layers — the **how-to for each is in `references/voc-method.md` §6**, the field shapes in `references/voc_findings_schema.md`.

- **Synthesis layer (lead the report with this):** core thesis (what is the buyer *actually* buying, e.g. "not a tool, an irreversible install result") · task chain (买前判断→收到核对→…→复购, **阶段数按产品定,常见 6-8 段**) · 2×2 quadrant (买前能否判断 × 结果是否成功 → 成功基线 / 边界错配 / 表达机会 / **核心风险=主战场**). Turns a flat pain list into a PM/product-definition map.
- **Structural (DB queries):** star reconcile · problem-category & key-theme frequency · **brand × defect heatmap** · **per-ASIN** satisfaction · helpful/verified/Vine weighting · **recency** · image-review mining.
- **Derived (AI on bounded id-traced samples):** purchase drivers (+success-conditions) · unmet needs · **task-role personas** (谁在什么任务卡住; 拒编年龄性别) · claim-vs-reality gaps · return drivers · buyer questions (Rufus/COSMO) · aspect map (Customers say) · universal-vs-brand + opportunity sizing · operations-visual table · product-definition table · **VOC 三直觉** (跳出数据的 3 个综合判断, 开会只记这三句).

**Two disciplines that override convenience:**
- **Task-failure lens on every pain** (not just a severity score): record task / stage / irreversible-consequence / buy-time-invisible? / evidence-boundary.
- **Evidence boundary on every quote & image** (anti-over-read): state what it does NOT prove; never generalize one image/tag to all products/batches.

**Persona-scene cards (做图人群画像 — feeds the image skill):** fold personas + scenes + operations-visual into one card per 人群×场景 via the **差评三层读法** (用户说的=症状 → 什么场景 → 真正要的需求). **Read past the symptom** — one "难拧" complaint splits into opposite needs by scene (戴手套单手快开 vs 防孩子打开). VOC only produces the 画像 (scene-restore / job / id-traced pain_now / perfect_picture / boundary); headline/subhead/构图 belong to the image skill. Schema in `references/voc_findings_schema.md`; how facts become copy in `references/expression-method.md`.

## Workflow

Full query recipes + lark-cli gotchas for every phase are in `references/voc-method.md`. The phases:

- **Phase 0 — Inspect & readiness gate.** **第零步（启动必做）：先向用户要数据源坐标** — base token（多维表格 URL 里 `base/` 后那串）、table id（`tbl...`）、身份（`--as user`/`bot`）。同事环境没有默认表，不要臆测；lark-cli 没配好先看 `references/setup-larkcli.md`。Then `voc_query.py <base> <table> fields` → field-map + total. **Verdict PASS / DEGRADED / FAIL:** ① enough rows (<100 total or <40 neg → not final-grade) ② required fields present (no review-id/star = FAIL) ③ brand/ASIN identity coherent ④ tag coverage (问题大类 <80% filled → run **Phase 0.5 first**, NOT a DEGRADED verdict). State the verdict before continuing. **DEGRADED never shrinks the report** — it only caps confidence wording on affected conclusions; cutting sections is a protocol violation. Re-runs: if a `voc_findings.json` exists, show its date + ask before reusing (>45d → re-pull).
- **Phase 0.5 — Tag backfill** (whenever 问题大类 coverage <80%; **untagged tables are NOT a reason to degrade — tag first, then PASS**). Use only the field's **existing select options** (never invent categories). Export untagged → AI assigns one option per row (judge body+star, negation-aware, ★4-5 + real complaint → defect wins) → pilot ~20 dry-run → `--commit` → `tagcheck` → reconcile (Σ=total) → 关键主题 second pass. Fill-empty only; `apply-tags` refuses overwrites. Record `tag_source` provenance. **Full steps + judgment rules: `references/voc-method.md` §1.5.**
- **Phase 1 — Cleaning audit + quantitative backbone.** Star reconcile (Σ=total ✓), image-row count, distinct ASIN/brand, honest limit note; write the **degradation note** (missing Q&A/A+/video/competitor images → "页面表达类" downgraded to direction). Backbone: `group 星级/问题大类/品牌` · `group2 品牌 问题大类` (defect heatmap) · `group2 ASIN 问题大类`. Build the **coverage ledger**; express pain % as **% of total AND % of negatives** (风险浓度, not 购买人群占比).
- **Phase 2 — Keyword grounding.** `kwcount <kw>` over the full table for fine pains the tags miss. Label `[DB全量]`.
- **Phase 3 — Recency.** `recency <kw>` per key pain → near-12mo/6mo % + brand. Flag `[仍活跃]`/`[疑似已修]`; only build differentiation on `[仍活跃]`.
- **Phase 4 — Qualitative sampling.** `sample <category> --limit N` by Helpful → id-traced quotes for pains / drivers / image-negatives. Cap the sample; keep every id.
- **Phase 5 — Synthesis + derived.** Synthesis first (thesis · task chain · 2×2), then the task-failure lens per pain, then the derived layer + `persona_scene_cards` (angles above; how-to in voc-method §6).
- **Phase 6 — Output.** Write the 3 files (below), framed L1/L2. **File layout:** the 3 deliverables at the **top** of `outputs/{segment}/`; all intermediate files in `outputs/{segment}/_work/`; inlined report images in `outputs/{segment}/images/`.
- **Phase 7 — Pain-Point Deep-Dive (on-demand).** Triggered by "把 P1/P2 细化" / "这个痛点到底是哪里的问题". Turns one coarse pain into mechanism-level, per-ASIN, downstream-routed sub-pains + a bilingual audit CSV, enriches the SSOT additively, and writes a cross-pain 战略读出 back into the main report. **Heavy & optional — full 8-step procedure, routing table & QC gates in `references/phase7-deep-dive.md`; runnable reference implementation in `scripts/phase7_report_reference.py`.** Invariants: pre-pull to local JSON first; Σ(subclasses)=pain total; every quote id-traced; SSOT enrichment is additive-only.

## Output (always 3 files under `outputs/{segment}/`)

Render every report with the fixed design system in `references/html-report-template.md` — it is the **single authority** for 状态头 · 💬白话 · 吸顶导航 · clickable ASIN · self-contained base64 HTML. Don't reinvent the layout per run.

- **`voc_findings.json`** — machine-readable SSOT the downstream skills read. Schema: `references/voc_findings_schema.md`.
- **`voc-analysis.md`** — human report. **Lead with the synthesis** (degradation note → thesis → task chain → 2×2), then the weighted pain board (task-failure lens + recency + id-traced quotes + boundary), the **VOC three intuitions** (跳出数据的 3 个综合判断 — 开会只记这三句), drivers (+success-conditions), return/claim/brand/per-ASIN maps, aspect/buyer-questions, task-role personas, operations-visual & product-definition tables, L2 pending-substantiation, and the coverage ledger as the audit layer near the end. End with downstream handoff.
- **`voc-analysis.html`** — self-contained PM Memo, same conclusions, same modules. **HTML must be complete, not compressed** — never delete/merge/collapse the standard modules to shorten the page; the sticky nav exposes every section as its own anchor. (Full module list + 白话 copy live in the template.)

## Downstream contract (all 3 skills read `voc_findings.json`)

| → bundle (产品组套) | → listing (文案) | → image (做图) |
|---|---|---|
| weighted pains → engineerable fixes; universal+low-supply-risk pains = headline wedges; brand/ASIN map → who to attack/avoid; return-drivers = must-fix; drivers = baseline | one bullet per pain; answer buyer-questions; aspect-map → which "Customers say" aspects to win; claim-gaps → proof-style copy; pending_substantiation filled after PO | proof-first visuals using `image_evidence`; main-image benefit order = top pains; scene order = top scenes |

After **Phase 7**, the skills read the richer layer: `pain_themes[].subthemes[]` (mechanism sub-pains pre-routed by `downstream`) + `asin_subclass_matrix` (which link has which sub-pain). When `persona_scene_cards` are present, the image skill reads each card's `perfect_picture` + id-traced `pain_now` as a per-picture brief. How VOC facts become buyer copy: `references/expression-method.md`.

## Core Rules

1. **DB is the source of every number; the AI counts nothing.** Frequencies via `voc_query.py` only.
2. **No quote without a review-id, and quote the sentence, not the review.** Each quote is the specific sentence/clause that supports THIS finding (id + star + brand + verbatim span); don't cite a whole review loosely or reuse one review's unrelated sentence for another finding.
3. **No broadcasting.** Don't copy one ASIN's/brand's VOC onto another; attribute by id.
4. **Reconcile & report gaps.** Σ(stars)=total; untagged rows flagged, not dropped.
5. **Tags ≠ truth.** Supplement incomplete pre-tags with full-table keyword counts; label `[DB全量]`/`[采样]`.
6. **Recency-gate differentiation.** Only build on pains flagged `[仍活跃]`.
7. **Label hypotheses.** Opportunity sizing, sentiment of ambiguous keywords (hard/easy), small-sample brands (<~70 reviews) → label as estimates; don't draw strong conclusions.
8. **L1/L2 discipline.** Don't invent product specs; put spec-dependent claims in `pending_substantiation` for post-PO fill.
9. **Compliance guardrail.** Flag strong claims (rustproof/stainless/heavy-duty/"cuts in one press") as needing substantiation; never output absolute/unverified terms (unbreakable, best, rustproof-forever).
10. **Evidence boundary on everything.** Every quote and image carries what it does NOT prove; never over-generalize a single image/tag to "all products/all batches".
11. **Synthesis first, audit last.** Lead the report with the thesis/task-chain/2×2 (so a PM reads the meaning, not a count dump); keep the coverage ledger as the audit layer near the end.
12. **Honesty on missing evidence.** State the degradation note up front; downgrade "page-expression" conclusions to direction when Q&A/A+/video/competitor-page images are absent; read tag-hit % as 风险浓度, not market share.
13. **Dual+JSON output mandatory.** md + html + voc_findings.json all present and mutually consistent.
14. **HTML preserves report structure.** Never use the HTML renderer to shorten the report by merging sections such as `任务链+2×2`, `品牌+ASIN+产品定义`, or `审计+下游`. Section granularity must match the approved report structure and the stickybar must reveal it.
15. **Status gate in every delivery.** Final reply to the user always carries: **状态** (PASS / DEGRADED / FAIL) · **可信结论** (only evidence-backed) · **降级与风险** · **输出路径** (3 files) · **下一步** (one concrete action). Never present a DEGRADED run as a clean PASS; mirror the status in `voc_findings.json.meta.status` + `meta.next_action`.
16. **Schema fidelity — field names are a contract.** `voc_findings.json` must match `references/voc_findings_schema.md` exactly: `pain_themes[]` carry **both** `theme` and `title` (same value) plus `count/share_total/low_star_count/share_low_star` (DB-aggregated). Lesson: one run emitted `title`+counts, another emitted `theme` without counts — the split broke the downstream bundle decision-table script twice. Extensions are additive, never renames.
17. **Self-contained HTML; md keeps relative image refs; keep `images/`.** Inline every local image into the HTML as a base64 data URI (no relative `<img src` in HTML) so it survives any preview pane. The md keeps normal relative `images/...` references and the `images/` folder is retained as the md's source + regeneration asset — do not delete it.

## 2025-2026 Amazon alignment (why these dimensions matter)

- **Rufus / COSMO** answer buyer questions from reviews+listing → produce `buyer_questions` so copy answers them semantically.
- **"Customers say" AI aspect chips** appear on listings → map pains/drivers to the aspect taxonomy.
- **Returns = ranking + profit lever** (FBA return fee, "Frequently returned item" badge) → isolate `return_drivers`.
- **Claim substantiation enforcement** → `pending_substantiation` + no absolute terms.

## Important Files

| File | Purpose |
|---|---|
| `SKILL.md` | This file — contract, anti-hallucination architecture, phase map, core rules |
| `references/voc-method.md` | Per-phase query recipes, lark-cli gotchas, tag-backfill rules, derived-analysis how-to, QA checklist |
| `references/voc_findings_schema.md` | `voc_findings.json` schema — the downstream contract |
| `references/html-report-template.md` | Fixed HTML design system + 白话 copy — render every report with it |
| `references/phase7-deep-dive.md` | Phase 7 full procedure (sub-taxonomy → classify → cross-tables → bilingual CSV → SSOT enrich → 战略读出回写) |
| `references/expression-method.md` | How downstream listing/image translate VOC facts into buyer copy (FAB/JTBD) — reference only |
| `references/setup-larkcli.md` | One-time lark-cli install + Feishu auth (clean-machine setup) |
| `scripts/voc_query.py` | The one tool you run: lark-cli wrapper (fields/group/group2/kwcount/recency/sample + tagging) |
| `scripts/export_voc_rows.py` | Generic full-table export to local JSON |
| `scripts/phase7_report_reference.py` | Runnable Phase 7 reference implementation (classify → cross-tables → md/html → SSOT) — copy its engine, replace the config |
| `examples/grommet-lever-press/` | Complete worked example (main report + P1/P2/P3 deep-dive) — copy the output shape |

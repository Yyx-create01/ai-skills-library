# Amazon VOC Analysis

`amazon-voc-analysis` turns a large pile of Amazon competitor reviews (hundreds–thousands, usually in a Feishu/Lark Base table) into a **traceable, no-hallucination VOC findings report** that feeds the downstream product-bundle, listing-copy, and image/creative skills.

It is the **upstream foundation** of the workflow:

```
VOC analysis (this skill)  →  产品组套 bundle  →  下单/拿到真实参数  →  listing 文案 + 做图
       │                                                                        ▲
       └────────────── voc_findings.json (single source of truth) ──────────────┘
```

## What makes it trustworthy (anti-hallucination architecture)

**Counting and reading are separated. The AI never counts.**

- All frequencies come from **DB aggregation over every row** (`lark-cli base +data-query` / `+record-list`), via `scripts/voc_query.py`.
- **Coverage ledger**: Σ(per-star) = total; untagged rows reported, never dropped.
- **Every quote carries a review-id**; un-sourced sentences are rejected.
- **Bounded, Helpful-sorted sampling** for the qualitative layer — never "summarize thousands from memory".
- **Recency check** flags whether each pain is still active (so you don't build differentiation on a pain competitors already fixed).
- Tags are a backbone, not the truth — incomplete pre-tags are supplemented with full-table keyword counts.

## Analysis dimensions

Structural: star reconcile · category/theme frequency · **brand & ASIN defect heatmap** · helpful/verified/Vine weighting · **recency** · image-review mining.
Derived: purchase drivers · scenes & personas (JTBD) · **claim-vs-reality gaps** · **return drivers** · **buyer questions (Rufus)** · **"Customers say" aspect map** · universal-vs-brand + opportunity sizing.

## Output (3 files under `outputs/{segment}/`)

- `voc_findings.json` — machine-readable SSOT the 3 downstream skills read (schema in references)
- `voc-analysis.md` — human report (coverage ledger first, then weighted pains/drivers/etc.)
- `voc-analysis.html` — self-contained PM Memo

Output is framed **L1 (lock now, spec-independent → bundle)** vs **L2 (fill after PO real specs → listing/image)**.

## 2025-2026 Amazon alignment

Rufus/COSMO (buyer_questions) · "Customers say" aspect chips (aspect_map) · returns = ranking+profit lever (return_drivers) · claim-substantiation enforcement (pending_substantiation, no absolute terms).

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | Contract, anti-hallucination architecture, workflow, downstream contract |
| `references/voc-method.md` | Query recipes, lark-cli gotchas, derived-analysis how-to, QA checklist |
| `references/voc_findings_schema.md` | `voc_findings.json` schema — the downstream contract |
| `scripts/voc_query.py` | Robust lark-cli wrapper (fields/group/group2/kwcount/recency/sample) |

## Worked example

`outputs/grommet-lever-press/` — full VOC analysis of 1,680 reviews across 8 Lever Press competitors (the real case this skill was abstracted from).

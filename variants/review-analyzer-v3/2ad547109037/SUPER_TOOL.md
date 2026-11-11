---
name: amazon-listing-super-tool
description: >
  End-to-end Amazon listing super tool — orchestrates review-analyzer-v3 (VOC analysis),
  listing-generator (full package generation), and listing-optimizer (copy quality polish)
  into a single 7-phase pipeline. From ASIN/keyword + review CSV → complete, VOC-grounded,
  polished listing package (copy + image brief + A+ plan + QA report + traceability).
  TRIGGER when the user wants: complete listing generation, 超级工具, 全案生成,
  一键出Listing, end-to-end Amazon listing, VOC-driven listing package.
---

# Amazon Listing Super Tool

## Overview

This is the orchestration layer that chains three specialized tools into a single end-to-end pipeline:

| Tool | Role | What It Does Best |
|------|------|-------------------|
| **review-analyzer-v3** | Strategy | VOC deep analysis → image/A+ strategy + buyer language extraction |
| **listing-generator** | Full Package | Market analysis → competitor tiering → 7-module listing generation |
| **listing-optimizer** | Copy Quality | Five iron laws diagnostic → buyer-language copy polish |

**Key principle:** v3's VOC analysis replaces listing-generator's Phase 2.5 Review Deep. This avoids duplicate review processing and ensures copy is grounded in v3's richer 25-dimension analysis rather than the generator's 12-dimension tags.

---

## Data Flow

```
User Input: ASIN/Keyword + reviews.csv
    │
Phase A ── review-analyzer-v3 ──────────────────────────────────────
    │     Input:  reviews.csv
    │     Output: analysis_findings.json, image_strategy_brief.json,
    │             aplus_content_plan.json, tagged_reviews.csv
    │
Phase B ── Bridge ──────────────────────────────────────────────────
    │     Tool:   src/bridge_review_to_contract.py
    │     Input:  analysis_findings.json + tagged_reviews.csv
    │     Output: review_delta_contract.json
    │
Phase C ── listing-generator Phase 1-2 ─────────────────────────────
    │     Input:  ASIN/Keyword
    │     Output: Stage 3 Generation Contract v1, Anchor Card,
    │             Competitor Pool
    │
Phase D ── Contract Merge ──────────────────────────────────────────
    │     Contract v1 + review_delta_contract.json
    │     → Stage 3 Generation Contract v1-Enhanced
    │
Phase E ── listing-generator Phase 3 ───────────────────────────────
    │     Input:  Stage 3 Contract v1-Enhanced
    │     Output: listing_pack.json (7 modules: title, highlights,
    │             bullets×5, image scripts×7, A+, description,
    │             backend search terms)
    │
Phase F ── listing-optimizer ───────────────────────────────────────
    │     Input:  listing_pack.json + v3 VOC insights
    │     Output: optimized copy (5 modules, bilingual analysis)
    │
Phase G ── Final Package Assembly ──────────────────────────────────
          Output: Complete Listing Package
```

---

## Phase A: VOC Deep Analysis

**Trigger:** User provides a review CSV file.

**Steps:**
1. Run `python main.py data/reviews.csv --max-reviews <N>` to execute v3's full pipeline
2. Confirm output files exist:
   - `output/{ASIN}-评论分析项目-{MM.DD}/analysis_findings.json`
   - `output/{ASIN}-评论分析项目-{MM.DD}/image_strategy_brief.json`
   - `output/{ASIN}-评论分析项目-{MM.DD}/aplus_content_plan.json`
   - `output/{ASIN}-评论分析项目-{MM.DD}/评论采集及打标数据_{ASIN}.csv`
3. If user already has pre-tagged data: `python main.py --skip-tagging --tagged-csv <path>`

**Fallback (no reviews):** Skip Phase A and B. listing-generator uses Review Lite (on-page visible data only). Copy will lack VOC grounding.

---

## Phase B: VOC → Review Delta Contract Bridge

**Tool:** `src/bridge_review_to_contract.py`

**Steps:**
1. Run:
   ```bash
   python src/bridge_review_to_contract.py \
     --input output/{ASIN}-*/analysis_findings.json \
     --tagged-csv output/{ASIN}-*/评论采集及打标数据_{ASIN}.csv \
     --output output/{ASIN}-*/review_delta_contract.json
   ```
2. Verify output: check `confidence` field is "high" or "medium"
3. If confidence is "low": flag to user, but proceed — the signals still have directional value

**What this produces:** A Review Delta Contract in listing-generator Phase 2.5 compatible format, containing:
- `signal_summary`: upgraded/downgraded decision factors, purchase triggers, blockers, risk flags, buyer language terms
- `routing_table_updates`: JSON Patch "add" operations for VOC-verified info units
- `module_contract_patches`: targeted module contract modifications
- `affected_modules`: which modules need re-generation, with priority

---

## Phase C: Market Analysis & Competitor Tiering

**Tool:** listing-generator Phase 1-2

**Steps:**
1. Invoke listing-generator with the user's ASIN or keyword
2. Phase 1: Market structure identification → Basic Anchor Card + Candidate Competitor Pool
3. Phase 2: Competitor tiering (P0/P1/P2/Excluded) → Selling point ranking → Differentiation → Buyer decision path → Keyword layering → Information allocator → **Stage 3 Generation Contract v1**

**Output:** Stage 3 Generation Contract v1 (JSON in Claude context or written to file)

**If listing-generator is unavailable:** Use v3's `analysis_findings.json` and `image_strategy_brief.json` to hand-author a minimal Contract. Quality will be lower but pipeline can continue.

---

## Phase D: Contract Merge

**Input:** Stage 3 Generation Contract v1 + review_delta_contract.json

**Merge rules (Claude performs this):**
1. Read both the Contract v1 and the review_delta_contract.json
2. Apply `routing_table_updates` (op=add) → append to Contract's `routing_table`
3. Apply `module_contract_patches` → modify `module_contracts` per JSON Path
4. Apply `pending_pool_updates` where `buyer_validated` → move to `verified_pool`
5. Apply `forbidden_pool_updates` → append to `forbidden_info_pool`
6. **Do NOT delete** any v1 field — Delta is additive only
7. Output: Stage 3 Contract v1-Enhanced

**Conflict resolution:**
- Delta's buyer_language with same content as existing v1 info_unit → keep v1, append Delta (labeled `source: "review_delta"`)
- Delta's purchase_blocker contradicts v1's selling_point → Delta wins (buyer experience > seller claims)
- Delta adds forbidden term already in v1 routing_table → remove from routing_table's frontend module bindings

---

## Phase E: Listing Copy Generation

**Tool:** listing-generator Phase 3

**Steps:**
1. Feed Stage 3 Contract v1-Enhanced to listing-generator Phase 3
2. Phase 3 is contract-driven — no analysis, pure generation:
   - Title (≤75 chars)
   - Item Highlights (≤125 chars)
   - Bullet Points ×5 (≤255 chars each)
   - Image Scripts ×7 (enriched by v3's image_strategy_brief.json)
   - A+ Content (enriched by v3's aplus_content_plan.json)
   - Product Description (HTML + Plain Text)
   - Backend Search Terms (≤250 bytes)
3. Run all 10 validation checks
4. Output: `listing_pack.json` + validation report

**VOC enrichment during generation:**
- Image scripts: v3's image_strategy_brief.json provides VOC-grounded content_goal, visual_composition, copy_candidate for each image — use these to override Phase 3's generic image scripts
- A+ content: v3's aplus_content_plan.json provides strategy selection + module specs — use these as the A+ contract instead of generator's default

---

## Phase F: Copy Quality Polish

**Tool:** listing-optimizer

**Steps:**
1. Extract copy modules from `listing_pack.json`:
   - Title → listing-optimizer 标题
   - Item Highlights → 商品亮点
   - Bullet Points[0-4] → 五点描述
   - Product Description (plain text) → 长描述
   - Backend Search Terms → 后台搜索词
2. Run listing-optimizer Phase 1-4 on each module
3. The optimizer applies its five iron laws:
   - **铁律一:** Buyer perspective — is each module answering the buyer's question?
   - **铁律二:** Read-aloud — does it sound natural?
   - **铁律三:** Information routing — is info on the right module for the buyer's judgment path?
   - **铁律四:** Evidence over conclusions — are adjectives replaced with specs/facts?
   - **铁律五:** Spec binding — does every spec have object + value + unit?
4. Output: optimized copy (English) + diagnostic analysis (Chinese)

**VOC cross-check:** During Phase F, cross-reference optimized copy against v3's analysis_findings.json:
- Did any buyer language get lost during optimization?
- Did any compliance red lines get crossed?
- Did optimization introduce any claims not in the verified_pool?

---

## Phase G: Final Package Assembly

**Deliverables:**

```
{Output_Dir}/
├── 01_title.txt                         # Final title (≤75 chars)
├── 02_item_highlights.txt               # Final item highlights (≤125 chars)
├── 03_bullet_points.md                  # Final 5 bullets
├── 04_product_description.html          # Final HTML description
├── 05_product_description.txt           # Final plain text description
├── 06_backend_search_terms.txt          # Final backend search terms (≤250 bytes)
├── 07_image_strategy_brief.json         # v3: 7-image × 10-field brief
├── 08_aplus_content_plan.json           # v3: A+ strategy + module specs
├── 09_validation_report.md              # Cross-module validation results
├── 10_traceability_table.csv            # Claim → source → evidence score
├── 11_diagnostic_report.md              # Optimizer diagnostic (Chinese)
└── 99_full_listing_pack.json            # Complete machine-readable package
```

---

## Input Modes

| Mode | Input | Pipeline | Output |
|------|-------|----------|--------|
| **Full** | ASIN + reviews.csv | A→B→C→D→E→F→G | Complete package |
| **Copy Only** | ASIN + reviews.csv | A→B→C→D→E→F→G (skip image/A+ in G) | Copy modules only |
| **Strategy Only** | ASIN + reviews.csv | A only | Image brief + A+ plan |
| **Polish Only** | Existing listing text | F only | Optimized copy |
| **No Reviews** | ASIN/Keyword | C→E→F | Listing without VOC grounding |

---

## Degradation Paths

| Failure | Action |
|---------|--------|
| v3 tagging fails (>50% failure) | Phase B Delta confidence = low; flag to user; proceed with reduced VOC signals |
| Bridge script fails | Skip Phases B/D; generator Phase 3 uses Contract v1 without VOC enrichment |
| listing-generator unavailable | Hand-author Contract from v3 analysis_findings; limited to copy modules (no image/A+) |
| listing-optimizer unavailable | Skip Phase F; deliver generator Phase E output as-is |
| No competitor data | Phase C competitor analysis degraded to L1-only |

---

## Quick Start

```bash
# Full pipeline
python main.py data/reviews.csv --max-reviews 200 --creator "Your Name"

# Bridge
python src/bridge_review_to_contract.py \
  --input output/{ASIN}-*/analysis_findings.json \
  --output output/{ASIN}-*/review_delta_contract.json

# Then Claude executes Phases C-G using this SKILL.md
```

## Reference Files

- Contract spec: `references/super_tool_contract.md`
- Bridge script: `src/bridge_review_to_contract.py`
- v3 SKILL: `SKILL.md`
- v3 tag system: `references/tag_system.yaml`
- Generator SPEC: `.claude/skills/listing-generator/SPEC.md`
- Optimizer rules: `.claude/skills/listing-optimizer/rules.md`

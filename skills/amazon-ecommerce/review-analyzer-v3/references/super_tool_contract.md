# Amazon Listing Super Tool — Data Contract

> **Status:** v1.0
> **Last Modified:** 2026-07-06
> **Purpose:** 定义 review-analyzer-v3 / listing-generator / listing-optimizer 三工具间的数据契约和字段映射

---

## 1. Architecture

```
review-analyzer-v3          listing-generator            listing-optimizer
(策略层)                    (全案层)                     (文案层)

analysis_findings.json  →   Stage 3 Generation Contract  →  Optimized Copy
image_strategy_brief.json   (v1)                            (5 modules)
aplus_content_plan.json     + Review Delta Contract
                             = Contract v1-Enhanced
                                     ↓
                            listing_pack.json (7 modules)
```

---

## 2. Field Mapping: v3 → Review Delta Contract

### 2.1 signal_summary mapping

| v3 source (`analysis_findings.json`) | Delta target (`signal_summary`) | Type | Notes |
|------|------|:---:|------|
| `selling_points[]` | `upgraded_decision_factors[]` | string[] | 每个 selling_point 的 title + desc 拼接 |
| `pain_themes[]` | `new_purchase_blockers[]` | string[] | 每个 pain_theme 的 title + desc 拼接 |
| `jtbd[]` | `new_purchase_triggers[]` | string[] | 从 stats.dimensional_stats 提取任务维度 |
| `uncertainty` (from tagged CSV) | `risk_flags[]` | string[] | 五类信号源名称 + mention 频次 |
| — | `downgraded_decision_factors[]` | string[] | v3 无直接对应，留空 |
| — | `new_misuse_risks[]` | string[] | 从 pain_themes 中筛选使用边界类 |

### 2.2 routing_table_updates mapping

| v3 source | Delta target field | Type | Notes |
|------|------|:---:|------|
| `core_thesis` | — | — | 不映射，用于 context |
| `selling_points[].desc` | `content` | string | 买家验证后的卖点描述 |
| `selling_points[].title` | `content` (label) | string | 卖点标签 |
| `dimensional_stats["情感_总体评价"]` | `source_summary.rating_distribution` | object | {★5: n, ★4: n, ...} |
| `coverage_ledger.total` | `review_scope.total_reviews` | number | |
| `coverage_ledger.tagged` | `review_scope.english_reviews_used` | number | 已打标=可用 |

### 2.3 Confidence scoring

v3 的数据可靠性标注映射到 Delta Contract 的 confidence 字段：

| v3 标注 | Delta confidence |
|------|:---:|
| `[全量]` 且 N ≥ 100 | high |
| `[全量]` 且 N 30-99 | medium |
| `[采样, N=X]` | medium |
| `[低信度]` | low |
| `[推断]` | low |

---

## 3. Stage 3 Contract v1 → v1-Enhanced Merge

### 3.1 Merge rules

1. **Additive**: Delta contract 的 `routing_table_updates` (op=add) 追加到 Contract 的 `routing_table`
2. **Patching**: `module_contract_patches` 按 JSON Path 替换/追加到 `module_contracts`
3. **Pool upgrade**: `pending_pool_updates` 中 `buyer_validated` 项迁移到 `verified_pool`
4. **Forbidden**: `forbidden_pool_updates` 追加到 `forbidden_info_pool`
5. **No delete**: Delta contract 不删除 Contract v1 的任何字段，只做增强

### 3.2 Merge conflict resolution

| 冲突类型 | 解决策略 |
|------|------|
| Delta 的 buyer_language info_unit 与 v1 现有 info_unit 内容重复 | v1 保留，Delta 追加（标记 `source: "review_delta"`） |
| Delta 的 purchase_blocker 与 v1 的 selling_point 矛盾 | Delta 优先（buyer 实际体验 > 卖家宣称） |
| Delta 新增 forbidden term 与 v1 routing_table 冲突 | 从 routing_table 移除该 info_unit 的所有前端模块路由 |

---

## 4. Output: listing_pack.json → listing-optimizer Input

generator Phase 3 产出的 `listing_pack.json` 包含 7 个模块的文案。optimizer 只处理其中 5 个文案模块：

| listing_pack.json module | optimizer module | Notes |
|------|------|------|
| `title` | 标题 | ≤75 chars |
| `item_highlights` | 商品亮点 | ≤125 chars |
| `bullet_points[]` | 五点描述 | 5 条独立检查 |
| `product_description.html` | 长描述 | 取 HTML 版本的纯文本 |
| `backend_search_terms` | 后台搜索词 | ≤250 bytes |
| `image_scripts[]` | — | optimizer 不处理图片 |
| `aplus_content` | — | optimizer 不处理 A+ |

---

## 5. Degradation Paths

| 缺失数据 | 降级策略 |
|------|------|
| 无评论 CSV（仅有 ASIN） | Phase A 跳过，Phase C 用 generator Review Lite 替代 |
| 有 CSV 但 v3 打标失败率 > 50% | Phase B 产出的 Delta 置信度降为 low |
| 无竞品数据 | Phase C 竞品分析降级为 L1-only |
| 无图片素材 | Phase E 的 image_scripts 用 v3 的 image_strategy_brief.json 替代 |
| optimizer 无法运行 | Phase F 跳过，直接交付 generator Phase E 产出 |

---

## 6. Bridge Script Interface

```
bridge_review_to_contract.py

Input:
  --input analysis_findings.json  (v3 Phase 4 output)
  --tagged-csv tagged_reviews.csv  (v3 Phase 1 output, optional)
  --output review_delta_contract.json

Output schema:
  {
    "meta": { version, base_contract_id, delta_source, generated_at, review_scope, confidence },
    "signal_summary": { ... },
    "routing_table_updates": [ ... ],
    "module_contract_patches": [ ... ],
    "pending_pool_updates": [ ... ],
    "forbidden_pool_updates": [ ... ]
  }
```

---

## 7. Version Compatibility

| Component | Version | Contract Version |
|------|:---:|:---:|
| review-analyzer-v3 | v3 (current) | analysis_findings.json v3 |
| listing-generator | SPEC v1.0 (frozen 2026-06-15) | Stage 3 Contract v1 |
| listing-optimizer | rules.md baseline 2026-07-27 | — |

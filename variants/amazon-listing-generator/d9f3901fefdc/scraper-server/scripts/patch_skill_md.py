#!/usr/bin/env python3
"""Apply 4 quality fixes to SKILL.md"""
from pathlib import Path

path = Path(r"c:\Users\Administrator\Desktop\项目文件\listing-generator\SKILL.md")
content = path.read_text(encoding="utf-8")

# ═══════════════════════════════════════════════════════════════
# FIX 1: Data source traceability — add _review_sources requirement
# Insert after the risk signals line in Phase 2.5
# ═══════════════════════════════════════════════════════════════
old = """8. 风险信号（quality_:差/易坏 × negative sentiment 交叉 → 严重度分级）
9. 标签完整率（每个维度的 fill_rate）

`*_review_stats.json` 是 Step B 的**唯一数据输入**。"""

new = """8. 风险信号（quality_:差/易坏 × negative sentiment 交叉 → 严重度分级）
9. 标签完整率（每个维度的 fill_rate）
10. **数据溯源** — 必须记录评论来源，在报告中显式展示

`*_review_stats.json` 是 Step B 的**唯一数据输入**。

### 1.3 数据溯源（强制）

每份 Review 分析输出**必须**附带 `_review_sources` 字段，说明数据覆盖范围：

```
_review_sources = {
  total_reviews: 367,              // 分析用评论总数
  asin_breakdown: [                // 每个 ASIN 各贡献多少条
    { asin: "B08BZ8BLJN", count: 82 },
    { asin: "B09QWZ2V2G", count: 75 },
    ...
  ],
  time_range: {                     // 时间范围
    earliest: "2024-03-15",
    latest: "2026-06-20"
  },
  time_bucket_distribution: {       // 时间分层
    recent_12m: 245,
    mid_13_24m: 89,
    older_24m_plus: 33
  },
  data_source: "review-normalizer CSV export" | "review_lite scraper" | "mixed",
  overlap_with_other_sources: ""    // 如与 VOC 报告重叠，说明差异原因
}
```

**报告中必须展示以下行**：
```
数据来源：367 条评论来自 5 个 P0 竞品 ASIN（B08BZ8BLJN: 82条, B09QWZ2V2G: 75条, ...），
时间范围 2024-03-15 ~ 2026-06-20（最近12个月 245 条，占比 67%）。
```

如果存在外部对比数据（如 VOC 报告 487 条），必须解释数字差异：
```
注：本报告分析 367 条评论。同期 VOC 报告使用 487 条（含 P1 竞品），
差异来自竞品范围不同——VOC 额外覆盖了 3 个 P1 竞品共 120 条。
```"""

content = content.replace(old, new)

# ═══════════════════════════════════════════════════════════════
# FIX 2: Pending pool — every item MUST have an explanation
# ═══════════════════════════════════════════════════════════════
old = """### 6. 待验证清单

参数名 / 买家在乎度 / 证据缺口 / 验证建议 / 受影响模块"""

new = """### 6. 待验证清单

**强制格式** — 每一项 must include:

| 字段 | 说明 |
|------|------|
| `item` | 参数名/声明内容 |
| `buyer_care_level` | high / medium / low — 买家有多在乎 |
| `evidence_gap` | **必填** — 为什么证据不足？缺什么？（≥ 20 字） |
| `verification_method` | 建议的验证方式（测试/证书/竞品对比/买家调研） |
| `affected_modules` | 如果验证通过，会影响哪些模块 |
| `why_not_confirmed` | **必填** — 为什么没进 confirmed_pool？（数据不足/矛盾/AI推测/来源可靠性低） |

**报告规则**：
- pending_pool 每一项都必须在报告中展开说明，不可只报总数
- 如果 pending 数量 ≤ 3，逐条列出完整信息
- 如果 pending 数量 ≥ 4，列表格 + 每条至少一行解释
- 报告末尾总结 confirmed/pending/forbidden 占比，判断数据充分性"""

content = content.replace(old, new)

# ═══════════════════════════════════════════════════════════════
# FIX 3: Risk signals — MUST include percentage denominator
# ═══════════════════════════════════════════════════════════════
old = """8. 风险信号（quality_:差/易坏 × negative sentiment 交叉 → 严重度分级）"""

new = """8. 风险信号（quality_:差/易坏 × negative sentiment 交叉 → 严重度分级）

**风险信号输出格式（强制）** — 每个风险信号必须同时包含绝对数和占比：

```
风险: 材质质量差 — 95/367 条 (25.9%)，其中负面情感 42 条 (44.2% of mentions)
      严重度: high | 置信度: high
      根因: [具体描述]
```

- **禁止只写绝对数字**（如"95 条提及"），必须附 `n/total (xx.x%)`
- 分母 = 分析用评论总数（来自 `_review_sources.total_reviews`）
- 如果数据来源包含多个 ASIN，标注 per-ASIN 分布差异"""

content = content.replace(old, new)

# ═══════════════════════════════════════════════════════════════
# FIX 4: VOC cross-reference
# Insert after Step B signal extraction rules table
# ═══════════════════════════════════════════════════════════════
old = """### 2.3 买家语言提取（从打标数据，非原始文本）"""

new = """### 2.3 VOC 报告交叉验证（如有）

如果同一产品存在独立的 **VOC（Voice of Customer）分析报告**（不论生成日期先后），Step B **必须**执行以下交叉比对：

| 比对项 | 操作 |
|--------|------|
| 评论总数差异 | 解释差异原因（竞品范围不同 / 时间窗口不同 / 数据源不同） |
| P0/P1 痛点差异 | VOC 中的 P1-P4 痛点如果在 Review Deep 中未出现，标注为"需要验证"并补入 pending_pool |
| Rufus 买家必答题 | VOC 中的 Rufus 问题如未在 buyer_language 中覆盖，补入 buyer_language_candidates |
| 视觉建议 | VOC 中的视觉钩子（如"磁铁测试"）直接注入 image_scripts 的 visual_notes |
| 材质/功能声明 | VOC 中更具杀伤力的声明措辞（如 "Not Brass, Not Steel, Not Aluminum"）替换 or 补充 existing claims |

**报告规则**：如果至少一份 VOC 报告存在，Phase 2.5 输出必须包含 `_voc_cross_reference` 字段，记录比对结果。

### 2.4 买家语言提取（从打标数据，非原始文本）"""

content = content.replace(old, new)

# Renumber subsequent sections (2.3 → 2.4, 2.4 → 2.5, etc.)
# Only need to fix the 2.4 that we just renamed, plus 2.5
content = content.replace("### 2.4 信号质量评分", "### 2.5 信号质量评分")
content = content.replace("### 2.5 时间分层权重", "### 2.6 时间分层权重")

path.write_text(content, encoding="utf-8")
print("SKILL.md: all 4 fixes applied")

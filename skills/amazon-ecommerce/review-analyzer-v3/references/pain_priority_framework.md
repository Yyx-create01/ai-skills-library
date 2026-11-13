# Frequency × Severity 痛点优先级框架

review-analyzer v3 痛点排序从"纯频次"升级为"频次 × 严重度"双维模型。

## 核心理念

频次回答"多少人受影响"，严重度回答"影响有多深"。两者互不可替代。

- 高频低严重度（30% 说颜色不喜欢）≠ 不重要 — 频次说明市场真实存在
- 低频高严重度（3% 说漏电）≠ AI 幻觉 — 严重度说明风险不可忽视

## 四象限模型

```
                    高 频 次 (≥15%)                    低 频 次 (<15%)
              ┌─────────────────────────┬─────────────────────────┐
              │ 🔴 Critical Mass          │ 🟡 Silent Killer         │
  高 严 重 度  │ 又广又深                    │ 罕见但致命                 │
  (致命/严重)   │ 决策: P0 修产品/改页面         │ 决策: P0 立即调查根因        │
              │ 产品要修 AND 页面要证          │ 频次低不能当不存在           │
              ├─────────────────────────┼─────────────────────────┤
              │ 🟡 Market Signal           │ ⚪ Background Noise       │
  低 严 重 度  │ 广但浅                      │ 又窄又浅                   │
  (一般/轻微)   │ 决策: P1 差异化机会            │ 决策: P3 记录不行动          │
              │ 如竞品也有=品类缺口机会          │ 避免被个例牵着走            │
              └─────────────────────────┴─────────────────────────┘
```

### 各象限决策逻辑

| 象限 | 判定条件 | 决策 | 路由 |
|---|---|---|---|
| 🔴 **Critical Mass** | 频次≥15% AND 严重度≥4 (致命/严重) | P0 立即行动 | 产品要修 AND 页面要证明 |
| 🟡 **Silent Killer** | 频次<15% AND 严重度≥4 (致命/严重) | P0 调查根因 | 先确认是否为系统性缺陷，再路由 |
| 🟡 **Market Signal** | 频次≥15% AND 严重度≤3 (一般/轻微) | P1 差异化 | 页面要表达；如竞品也有=品类缺口 |
| ⚪ **Noise** | 频次<15% AND 严重度≤3 (一般/轻微) | P3 记录 | 记录但不作为决策驱动力 |

### 频次阈值说明

- **15% 阈值** 非硬编码。对于 total_reviews < 100 的产品，阈值可降至 10%
- 频次 = 该痛点提及数 / 全部评论数（不是负面评论数）
- 标注 `[全量]` 或 `[采样, N=X]`

## 严重度评分标准

每个痛点按 5 档打分（不是 4 档感觉词）：

| Score | 标签 | 判定标准 | 典型信号 |
|:-----:|------|---------|---------|
| 5 | 致命 | 导致退货/安全隐患/产品完全不可用 | "returned", "dangerous", "threw away", "退货", "冒烟", "受伤" |
| 4 | 严重 | 核心功能低于预期，用户明确表示不会再买 | "doesn't work for", "regret buying", "waste of money", "后悔", "没法用" |
| 3 | 中等 | 明显影响体验但不阻断使用，用户会抱怨但能忍 | "annoying", "wish it was", "美中不足", "唯一的缺点" |
| 2 | 轻微 | 非核心功能瑕疵，个人偏好问题 | "would be nice if", "prefer", "要是能", "希望改进" |
| 1 | 可忽略 | 极个别提及，无实质影响 | 孤立的审美偏好，一次性的包装磕碰 |

## Priority Score 计算公式

```
severity_score = 1-5 (如上表)
frequency_pct  = 该痛点提及数 / 全部评论数 × 100

# 归一化频次到 1-5 区间（使两个维度权重相等）
freq_normalized = 1 + (frequency_pct / max_frequency_pct_of_all_pains) × 4

priority_score = freq_normalized × severity_score
               = 范围 [1, 25]
```

排序规则：
1. 先按 `priority_score` 降序
2. 同分时，严重度高的排前面（严重度是更强的信号）
3. Silent Killer (频次<15% 但严重度≥4) 不能掉出 Top 5 — 即使 priority_score 不算最高，人工前置

## KANO 需求层级

在 severity 之上叠加需求属性，调整路由方向（不改变 priority_score 本身）：

| Need Tier | 定义 | 判定信号 | 对路由的影响 |
|-----------|------|---------|------------|
| **Basic** | 必须做到，做不到=愤怒/退货 | 安全相关、核心功能、材质无毒、尺寸不虚标 | 出现即 P0，不管频次多低 |
| **Performance** | 越多越好，越少越差 | 续航、耐用度、静音、出水量、响应速度 | 竞品主战场，差异化焦点 |
| **Excitement** | 没期待但被惊艳 | 好评中的惊喜信号：开箱体验、意外赠品 | 低成本高传播的做；不做没有人会抱怨 |

**need_tier 不改变 priority_score，但改变路由**：
- Basic need 痛点 → 路由到"产品要修"，不能只页面证明
- Performance need 痛点 → 路由到"产品要修 OR 页面要证明"，看 threshold
- Excitement need → 不需路由到"修"，只做表达层放大

## 跨 ASIN 模式下的频次解读

Multi-ASIN 模式下，同一痛点在不同 ASIN 上的频次差异本身是信号：

| 模式 | 含义 | 行动 |
|------|------|------|
| 所有 ASIN 都高频 | 品类通病 | 谁先解决谁赢；优先度取决于严重度 |
| 仅我们高频、竞品低频 | 我们的独有弱点 | 防御优先级最高 |
| 竞品高频、我们低频 | 我们的独有优势 | 攻击优先级最高，放大到 A+ |
| 仅 1 个竞品高频 | 该竞品的弱点 | 可针对性攻击，但不证明普遍性 |

## 与现有字段的关系

不删除现有字段，新增以下字段：

```
pain_themes[].severity_score: 1-5 (numeric, replaces/enriches "致命|严重|一般|轻微" label)
pain_themes[].frequency_pct: float (was already implicit in share_total)
pain_themes[].need_tier: "basic" | "performance" | "excitement"
pain_themes[].priority_score: 1.0-25.0
pain_themes[].quadrant: "critical_mass" | "silent_killer" | "market_signal" | "noise"
```

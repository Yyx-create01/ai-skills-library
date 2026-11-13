---
name: zach-03-report-skill-iteration
description: |
  当用户将熟悉报告经验封装成Skill、按样本差异迭代，或核对Brand Analytics热门搜索词的单ASIN份额比与TOP3头部满足度时使用。区分BA/PPC、单位、缺失与跨期口径；当前GitHub相关实现不等于Coze旧版本，不凭比值直接改广告或推绝对CVR。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.03-report-skill-iteration
  cangjie.capability-count: 2
  cangjie.entrypoint-count: 1
---
# Skill：新的一年亚马逊运营最应该掌握的AI技能 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 把当前GitHub BA v3冒充文章Coze当时完整版本，或宣称原引擎已实装验收
- 直接给垄断、广告潜力或收入保证

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先选熟悉报告，把个人步骤显式化。
2. 用真实或脱敏样本试跑，以具体差异迭代。
3. 份额比先辨对象、期间、单位和缺失；单ASIN系数与TOP3满足度分开，当前仓库与文章版本分开。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 把熟悉报告步骤迭代成Skill；按文章方法把熟悉报告步骤迭代成Skill | references/capabilities/report-sop-iteration.md | references/capabilities/ba-share-ratio.md |
| BA转化份额与点击份额比值；按文章方法BA转化份额与点击份额比值 | references/capabilities/ba-share-ratio.md | references/capabilities/report-sop-iteration.md |

**非能力类查询**：
- 书名/作者/章节/整书概览 → references/overview.md
- 术语解释 → references/glossary.md
- 决策规则速查（不需要原文依据时） → references/cheatsheet.md
- 完整意图与关键词索引（本表未覆盖的意图先查这里） → references/capability-index.md

## 加载规则

- 每次任务先读本文件，再按路由表加载 **1** 张能力卡；任务明确跨域时最多加载 2 张。
- 概览/书名类问题不加载能力卡，用「核心原则」与 overview.md 回答。
- 路由表与 capability-index.md 都无法命中的意图，明确告知超出本书范围，不要硬套。

## 边界与判停

- 没有报告样本或目标输出时先列待补输入。
- 点击份额为零、缺失或口径不明时不输出正常比值。

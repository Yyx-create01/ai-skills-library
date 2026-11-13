---
name: zach-search-term-evidence-review
description: |
  核对Amazon Ads搜索词证据、词根样本依据、Listing语义缺口。明确区分文章口径与当前仓库v2七类/term-root-pool规则；只输出可追溯建议与复核，不执行广告变更。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.zach-search-term-evidence-review
  cangjie.capability-count: 2
  cangjie.entrypoint-count: 1
---
# 广告花出去的钱买回了什么？开源一个搜索词报告分析 Skill — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 实际安装/运行原作者全套管线、自动改广告；把Brand Analytics份额报告当PPC报告。

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 基准只使用对应ASIN的30天广告数据。
2. 类别、样本、花费、目标、相对CVR与趋势联合看，单指标不拍板。
3. 品牌不自动否定；缺数据、低样本、趋势混杂送观察或复核。
4. 属性场景词提供语言线索，需与Listing和已确认产品事实对照。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 检查搜索词报告能否支持动作；审查否词/放量建议是否证据不足 | references/capabilities/search-term-evidence.md | references/capabilities/listing-language-gap.md |
| 从搜索词找Listing内容缺口；整理买家场景语言反馈 | references/capabilities/listing-language-gap.md | references/capabilities/search-term-evidence.md |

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

- 先明确来源版本与时间窗口；缺数据不填造阈值。
- 缺Listing或产品事实不声称页面能力。

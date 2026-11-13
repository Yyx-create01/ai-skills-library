---
name: zach-05-feature-demand-triangulation
description: |
  用户已有品类/ASIN和功能，要用评论、关键词、社区交叉复核需求信号、作者阈值、两维档位或五CSV来源链时使用。输出有单位、分母、正反证和缺口的分析；冲突规则不强行定档，不把采集失败当零需求或自动投产。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.05-feature-demand-triangulation
  cangjie.capability-count: 2
  cangjie.entrypoint-count: 1
---
# 继续开源Skill——验证你的选品想法是真需求还是自嗨 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 完整市场进入与盈利预测
- 根据少量支持评论自动决定开模备货

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先固定一个具体功能点，避免把类目可行性当功能需求。
2. 三类信号分别核对，单一维度不直接下结论。
3. 缺数据保留未知，证据记录来源、链接和采集时间。
4. 作者阈值与信心门槛分开，脚本词串/星级只是待语义复核的初标。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 功能需求三信号交叉核查；按文章方法功能需求三信号交叉核查 | references/capabilities/three-signal-feature-check.md | references/capabilities/feature-evidence-provenance.md |
| 功能需求证据包回查检查；按文章方法功能需求证据包回查检查 | references/capabilities/feature-evidence-provenance.md | references/capabilities/three-signal-feature-check.md |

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

- 第三维未验证与采集后无信号分开。
- 作者OR档位或负面例外冲突时保留冲突，不自行设优先。
- Google Trends指数不套Amazon周搜索阈值；来源与单位不清时不计算。

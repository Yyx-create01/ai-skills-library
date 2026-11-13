---
name: zach-business-context-memory-audit
description: |
  当AI建议缺业务历史、需要把来源编为可追溯业务页面草案，或设计固定问题审查召回结果时使用。依据介绍文章与完整《卖家第二大脑》手册，输出本地草案与审计；不部署GBrain、不自动写入或共享敏感记忆。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.zach-business-context-memory-audit
  cangjie.capability-count: 3
  cangjie.entrypoint-count: 1
---
# 全网第一本GBrain实战手册：打造跨境卖家的第二大脑（76页PDF全部开源） — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 部署、调用或修改GBrain服务与权限；未经来源支持批准业务结论。

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 区分当前报表、执行方法、数据连接与业务决策上下文。
2. 把判断条件、原因、结果、关系和时间线整理出来，不能只堆文件。
3. 团队阈值要注明来源和适用范围，不推广作者示例数字。
4. 没有历史或规则证据时列未知，不编造记忆。
5. 来源摘要和正式知识分层；当前结论与时间线并存。
6. 个人与业务归属明确；先低风险样本再评测。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 检查AI建议缺哪些业务上下文；整理决策记忆需求而非原始资料堆 | references/capabilities/context-gap-audit.md | references/capabilities/formal-page-draft.md、references/capabilities/recall-eval-design.md |
| 把来源证据编成可追溯业务页面草案 | references/capabilities/formal-page-draft.md | references/capabilities/context-gap-audit.md、references/capabilities/recall-eval-design.md |
| 设计固定问题并审查记忆召回结果 | references/capabilities/recall-eval-design.md | references/capabilities/context-gap-audit.md、references/capabilities/formal-page-draft.md |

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

- 未确认结论保留draft，未知结果保留Open Threads。
- 缺实际查询回答只给评测设计，未执行不计通过。

---
name: zach-01-amazon-algorithm-notebook
description: |
  当亚马逊运营需要把算法论文整理成NotebookLM知识库、准备Gemini找资料的任务或围绕所给论文提出业务问题时使用。输出资料清单、建库步骤与提问清单；不用于直接断言SP广告提升自然排名，也不保证工具无幻觉或一小时掌握所有算法。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.01-amazon-algorithm-notebook
  cangjie.capability-count: 1
  cangjie.entrypoint-count: 1
---
# 给我一个小时 就能回答你所有亚马逊算法的问题 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 直接制定广告预算或保证自然排名提升
- 虚构未公开的论文清单、提示词或图中证据

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先收集与问题相关的论文，再建库，再问具体运营问题。
2. 知识库回答必须与已提供的资料范围区分，缺材料先列缺口。
3. 作者的工具体验、运营案例与因果证明分开记录。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 把算法论文整理成NotebookLM知识库；准备算法学习的资料和提问清单；用Gemini搜论文后怎么继续学习 | references/capabilities/paper-notebook-question-plan.md | — |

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

- 没有论文内容或可访问来源时，只交付资料获取与问题清单，不编造算法答案。
- 问题需要现网因果证明或超出论文范围时，标明不能从现有材料推出。

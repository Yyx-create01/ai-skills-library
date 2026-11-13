---
name: zach-skill-constraint-spectrum
description: |
  当用户要把亚马逊运营经验写成 Skill、选择步骤型或方法论型约束、为真实失败补 Gotchas，或设计销量异常的取证框架时使用；输出约束表、护栏或诊断计划。不是利润计算器，不证明广告或算法因果。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.zach-skill-constraint-spectrum
  cangjie.capability-count: 3
  cangjie.entrypoint-count: 1
---
# Claude Code 官方的 Skill 分类不适合亚马逊卖家，我重新搞了一套 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 直接核算利润、执行广告投放或修改后台。
- 评价模型或官方分类的普遍优劣。

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 步骤稳定的环节写步骤和检查点，未知原因的环节给框架。
2. 同一Skill按阶段切换约束，固定输入校验与交付格式。
3. 从真实失败提炼可观察的Gotcha，重跑后记录结果。
4. 相关因素只是线索，诊断结论需要证据及反事实检验。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 为运营Skill选择约束类型；把SOP与探索判断组合成Skill | references/capabilities/constraint-design.md | — |
| 给Skill补踩坑规则；把失败转成Gotchas | references/capabilities/gotcha-loop.md | — |
| 给销量下滑建立诊断计划；检查异常归因是否过早 | references/capabilities/diagnostic-framework.md | — |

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

- 缺原任务、预期输出或失败记录时先列缺口。
- 指定数量无法取得时报告实际数与缺口，不伪造。
- 缺诊断证据时只交付假设和取证计划。

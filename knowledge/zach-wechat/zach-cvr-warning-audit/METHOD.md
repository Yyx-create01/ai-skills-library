---
name: zach-cvr-warning-audit
description: |
  准备CVR与SIF日级排名分析输入，解释预警，或复核已给候选阈值的precision/recall/Lift/F1与当前仓库选线门槛。仅做资料审核与统计复算；不宣称Amazon因果阈值，不自动调广告。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.zach-cvr-warning-audit
  cangjie.capability-count: 3
  cangjie.entrypoint-count: 1
---
# 影响自然排名的CVR到底是多少？用 SIF + 业务报告做成开源 Skill 告诉你！ — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 直接修改价格、预算、账户权限或生产系统。
- 将作者特定时期经验、个人案例或未取得附件当成现行官方规则。

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 同ASIN日级资料先对齐；少于21日只交小样本复算/审计，不称稳定阈值。
2. 观察线用于提早关注，危险线用于行动前复核，广告CVR确认线只辅助区分假设。
3. 未取得的来源和未执行的工具步骤必须明确标记，不以作者经验当普遍事实。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 准备CVR阈值分析的两类输入；检查ASIN360与SIF日报是否能交叉分析 | references/capabilities/cvr-input-audit.md | references/capabilities/cvr-warning-interpretation.md、references/capabilities/cvr-candidate-score.md |
| 解释已给定的观察线危险线与广告CVR确认结果；把CVR预警转成待人工复核的检查清单 | references/capabilities/cvr-warning-interpretation.md | references/capabilities/cvr-input-audit.md、references/capabilities/cvr-candidate-score.md |
| 复算CVR候选阈值的预警统计并核对选线 | references/capabilities/cvr-candidate-score.md | references/capabilities/cvr-input-audit.md、references/capabilities/cvr-warning-interpretation.md |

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

- 缺必需输入、SIF覆盖或口径冲突，停止候选结论。
- 样本内择优无独立时间验证，不声称未来效果或因果。

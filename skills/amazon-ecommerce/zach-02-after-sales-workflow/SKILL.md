---
name: zach-02-after-sales-workflow
description: |
  当用户要把售后邮件处理设计成收到邮件、检索产品手册、生成草稿、人工审批、回复并记录的工作流，或检查n8n节点输入输出时使用。交付流程蓝图和排障结果；不代替完整部署、不默认取消审批，也不在未授权时发送客户邮件。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.02-after-sales-workflow
  cangjie.capability-count: 2
  cangjie.entrypoint-count: 1
---
# 跟售后邮件说再见 我用AI自动化解决啦 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 直接部署n8n、Dify或内网穿透
- 绕过人审发送客户邮件或承诺售后人员可被替代

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先画业务流程，再明确工具与节点分工。
2. 质量不确定时，AI只生成草稿，人审通过才进入回复步骤。
3. 先核对Input，再核对Output与字段，记录检查证据。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 带人工审批的售后邮件流程蓝图；按文章方法带人工审批的售后邮件流程蓝图 | references/capabilities/approval-mail-flow.md | references/capabilities/node-io-check.md |
| n8n节点输入输出核查；按文章方法n8n节点输入输出核查 | references/capabilities/node-io-check.md | references/capabilities/approval-mail-flow.md |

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

- 缺产品手册或邮件样本时，不编造产品故障处理话术。
- 没有审批结果时，回复状态保持待审批。
- 节点证据不足时标待查，不凭报错名称猜唯一根因。

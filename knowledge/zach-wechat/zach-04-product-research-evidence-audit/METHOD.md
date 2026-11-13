---
name: zach-04-product-research-evidence-audit
description: |
  用户要核查亚马逊Top100属性依据、选品报告与Excel/JSON对应、当前仓库v2四件套、看板数值映射或已有评分计算时使用。输出证据与差异审计；不自行赋分、预测盈利或替代真实Sorftime采集。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.04-product-research-evidence-audit
  cangjie.capability-count: 2
  cangjie.entrypoint-count: 1
---
# 我决定把烧掉了1000美金Token的选品Skill开源给大家用 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 独立市场进入或投产决定
- 无来源的评分赋值、财务口径与估算
- 自动调用Sorftime、安装或执行上游脚本

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 统一来源和口径，原始记录可追溯。
2. 100条逐一核对，未知属性保留待验证，不能用代表产品替代。
3. 报告统计、Excel证据和HTML展示有明确映射；不通过检查不宣称完成。
4. 区分文章三件套和当前仓库v2四件套；重点核对看板映射及源代码校验盲点。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| Top100属性证据完整性核查；按文章方法Top100属性证据完整性核查 | references/capabilities/top100-attribute-audit.md | references/capabilities/research-delivery-audit.md |
| 选品研究三件套与证据链验收；按文章方法选品研究三件套与证据链验收 | references/capabilities/research-delivery-audit.md | references/capabilities/top100-attribute-audit.md |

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

- 不足100个唯一产品标不完整，属性缺证据保留未知。
- 单位/利润口径/评分边界冲突先列差异，不静默补规则。
- 文件与数据核查层级分列，validate_ok不代替语义验收。

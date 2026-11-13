---
name: zach-16-skill-github-collaboration
description: |
  当团队需要把Skill纳入版本管理、区分commit留底与push共享、检查上传前敏感内容、安排同事clone/pull与样本验证，或整理分支PR审核清单时使用。交付状态与检查计划；不自动清历史、强制覆盖本地修改、保证回退，或执行未授权的发布与权限修改。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.16-skill-github-collaboration
  cangjie.capability-count: 4
  cangjie.entrypoint-count: 1
---
# Skill 从一个人用到团队一起用：亚马逊运营的 GitHub 六项能力 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 完整事故恢复、历史重写与泄露清理程序
- 未经授权上传仓库、创建账号、加协作者、强制覆盖本地改动

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先确认当前状态，区分测试、留底、上传、审核与安装。
2. 当前文件、跟踪状态、历史记录分别检查，私有仓库也需排除密钥和真实报告。
3. 有本地改动或冲突先停下诊断，不把更新当覆盖。
4. PR有修改说明和验证步骤，人审完成才具备合并条件。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 留底与上传状态检查；按文章方法留底与上传状态检查 | references/capabilities/commit-push-check.md | references/capabilities/sensitive-history-check.md、references/capabilities/clone-pull-install-plan.md |
| 上传前敏感内容三层检查；按文章方法上传前敏感内容三层检查 | references/capabilities/sensitive-history-check.md | references/capabilities/commit-push-check.md、references/capabilities/clone-pull-install-plan.md |
| 同事安装与同步检查计划；按文章方法同事安装与同步检查计划 | references/capabilities/clone-pull-install-plan.md | references/capabilities/commit-push-check.md、references/capabilities/sensitive-history-check.md |
| 大改与PR审核交付清单；按文章方法大改与PR审核交付清单 | references/capabilities/branch-pr-review.md | references/capabilities/commit-push-check.md、references/capabilities/sensitive-history-check.md |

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

- 没有仓库状态/目标远端/验证证据时，只列待核查，不宣称已留底或共享。
- 发现可能已提交敏感内容时先报告，不能仅加gitignore就称清净。
- 未审核、未试跑或有冲突时，不称已通过合并/安装验收。

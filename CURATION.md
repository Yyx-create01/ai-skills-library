# 技能库整理报告

> 当前默认工作库已按用户确认精简为 **774 项**；本文件下文的 1,049 项及相关统计是精简前的全领域整理结果。原始归档保持不变。详见 [本轮精简记录](reports/work-focus-pruning.md)。

整理范围：全部领域，只去重及排除明确无效项；不依据使用频率或个人偏好裁剪。

## 同名正式版本复核更正

`meeting-prep` 与 `signal-detector` 各有测试夹具和正式实现。此前默认来源选择误选测试夹具，导致正式索引漏列两个有效候选；现已改为保留正式实现，仅排除明确的测试副本。最终正式索引为 1,049 个名称，119 个含未解析相对链接的入口。
源文件清理仅处理清单中已校验的 61 个测试/示例/中间产物目录，8 处同名正式来源全部保留。原始 32 个排除项应理解为 32 个具体入口包，不能理解为全盘删除同名技能。

## 处理结果

| 项目 | 数量 | 去向 |
| --- | ---: | --- |
| 原始盘点入口 | 2,808 | 原始 inventory.csv，不是当前启用数量 |
| 原始名称分组 | 1,079 | 原始 catalog.json |
| 整理后的候选正式入口 | 1,049 | INDEX.md、curated/manifest.json |
| 测试夹具 | 29 | 从正式目录排除，保留原文件 |
| 重复的安装中间产物 | 1 | 指向正式业绩计划技能 |
| 开发参考示例 | 2 | 参考区 |
| 修复 YAML 的业务技能 | 2 | curated/overrides/，正文和支持文件不改 |
| 同名历史文件包 | 586 | variants/ 原样保留，不加入默认目录 |
| 需人工核对相对链接 | 119 | 仍保留，逐项记录在 manifest.json |

## 哪些确实不应该作为正式技能入口

29 个入口的来源均在测试夹具目录，许多正文直接写着 `Stub for fixture testing`。它们是测试输入，不是正式可用能力。
`__SKILL_NAME__` 是业绩计划技能安装时未替换名称的中间产物：替换名称后，正文与 `artifact-template-amazon-performance-plan` 完全一致，5 份参考说明也一致；正式版本还有工作簿模板和元数据。安装脚本继续保留在原始归档中。

| 排除入口 | 原因 |
| --- | --- |
| [__SKILL_NAME__](<skills/amazon-ecommerce/__skill_name__/SKILL.md>) | 未替换名称的安装中间产物；替换名称后正文与正式技能完全相同，5 份参考资料亦一致 |
| [adversary-tracking](<skills/general/adversary-tracking/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [alpha](<skills/general/alpha/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [beta](<skills/general/beta/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [brain-search](<skills/general/brain-search/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [broken](<skills/general/broken/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [calendar-prep](<skills/general/calendar-prep/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [civic-intelligence](<skills/general/civic-intelligence/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [compliant-callout](<skills/general/compliant-callout/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [compliant-phase](<skills/general/compliant-phase/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [compliant-position](<skills/general/compliant-position/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [content-creation](<skills/general/content-creation/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [context-now](<skills/general/context-now/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [daily-digest](<skills/general/daily-digest/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [email-triage](<skills/general/email-triage/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [executive-assistant](<skills/general/executive-assistant/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [exempt-frontmatter](<skills/general/exempt-frontmatter/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [flight-tracker](<skills/general/flight-tracker/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [gift-advisor](<skills/general/gift-advisor/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [investor-update-ingest](<skills/general/investor-update-ingest/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [meeting-prep](<skills/general/meeting-prep/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [minimal-plugin-skill](<skills/development-automation/minimal-plugin-skill/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [minimal-skill](<skills/development-automation/minimal-skill/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [missing-brain-first](<skills/general/missing-brain-first/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [multi-pattern](<skills/general/multi-pattern/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [negation-prose](<skills/general/negation-prose/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [no-external](<skills/general/no-external/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [query-helper](<skills/general/query-helper/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [signal-detector](<skills/general/signal-detector/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |
| [typo-frontmatter](<skills/general/typo-frontmatter/SKILL.md>) | 仅测试夹具，来源路径位于 fixtures/testdata 或正文明确标为测试桩 |

## 开发参考示例

这两项有学习价值，放在参考区；没有把它们判为损坏或无价值。

- [example-command](<skills/general/example-command/SKILL.md>)：插件开发格式示例，保留为参考资料，不列为正式业务入口。
- [example-skill](<skills/development-automation/example-skill/SKILL.md>)：插件开发格式示例，保留为参考资料，不列为正式业务入口。

## 已修复的业务技能

两项原始 YAML 都因未加引号的 description 含有冒号而解析失败。只在整理副本中给描述加引号，保持指令正文、脚本和参考资源；未改动本机源目录。

- [amazon-listing-intent-auditor](<curated/overrides/amazon-listing-intent-auditor/SKILL.md>)，原始备份：[3.检查listing搜索意图-意图打分](<skills/amazon-ecommerce/3.检查listing搜索意图-意图打分/SKILL.md>)。
- [amazon-listing-monitor](<curated/overrides/amazon-listing-monitor/SKILL.md>)，原始备份：[amazon-listing-monitor](<skills/amazon-ecommerce/amazon-listing-monitor/SKILL.md>)。

## cangjie 当前副本

当前已安装版本元数据为 v2.5.0。最新副本相较初次归档新增了 Python/PyYAML 依赖说明及相关支持文件变更，复制到 [curated/overrides/cangjie-skill](curated/overrides/cangjie-skill/SKILL.md)，默认目录指向此副本。初次归档版本继续保留。

## 为什么仍有一千多个入口

用户选择覆盖全部领域。插件市场缓存、应用内置技能或较少使用的工具不因来源或领域被判为无用；来源也不证明已安装、已启用或经常使用。
本次未找到“不同名称但完整入口语义和支持文件均完全相同”的其他高置信重复。Chrome 与内置浏览器控制有相同正文，但目标环境、触发描述和支持资源不同，故保留两者。
Listing 审计与改写、VOC 洞察与产品定义、不同标题和传播方法也有任务重合，但输入输出或适用场景不同，不能只按关键词相似直接合并。

## 依赖提示与适用限制

相对链接核对是静态线索：可能指向原插件的共享文档、相邻技能，也可能只是教学示例、占位链接或任务输出。因此标为“需核对”，不据此剔除。
整理仅验证入口结构与来源、识别明确测试样例、比较重复内容并保留不同版本；没有逐项执行全部技能，也没有权限和账号覆盖全部平台。有效性与业务价值仍应通过具体任务验证，不能把静态合格宣称为全部可独立运行。
原始盘点 catalog.json、inventory.csv 与 verification.json 对应首次完整归档快照；整理后默认入口和更新说明以 curated/manifest.json 为准。

## 独立入口判断

借用 cangjie 晋级门的五个问题作为后续人工复核标准：是否有独立用户意图、明确输入输出、能否独立运行、是否可复用、能否用任务验证。它们用于区分保留为知识与保留为独立入口；本次未虚构对全部技能的逐项行为评测结果。

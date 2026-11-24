---
name: apollo-skill-pd-review
description: Prime Day前后复盘参考与Notebook。输入：大促日期、前14天/促中同口径搜索词与活动数据；输出：人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段。本项保留部分Notebook与人工方法，不是完整自动分析管线。
metadata:
  upstream_fields:
    version: v1
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# Prime Day前后复盘参考与Notebook

大促日期、前14天/促中同口径搜索词与活动数据 → 人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：pandas、numpy、matplotlib；XLSX另需openpyxl。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
手动编辑 PD_Analysis_2026-06-23.ipynb 的路径与日期后逐格运行
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 包内Notebook仅读ST并日聚合，campaign路径未被使用；没有完整新词/消失词、小时、匹配迁移及出图自动管线。不得称已验证全流程。
- 保留空输出Notebook并补import os；原历史PNG与报告不作为可复用输入上传。日期为示例，须换本次活动，不当真实Prime Day日历。
- 按文章人工比较新增/消失成交词、长尾、匹配与时段；固定19点、2单20%是案例经验。缺源数据不能从历史成品倒推当前结论。

广告动作先读 [统一决策规则](../zach-search-term-report-analyzer/references/decision_rules.md)。目标CPA=同口径订单客单价×目标ACoS；无单累计花费默认1CPA预警、2CPA暂停本轮测试，低样本和核心词不豁免预算上限。暂停不等于永久否定；词组否定先审完整命中范围。原脚本阈值未接入统一引擎，所有动作字段都是待复核草稿，不能直接导入或执行。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

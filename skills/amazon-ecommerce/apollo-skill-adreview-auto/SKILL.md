---
name: apollo-skill-adreview-auto
description: 搜索词与活动报表快速复盘，可参考 Prime Day 日汇总。输入：同窗口Search Term和Campaign CSV，可选匹配与小时字段；输出：战况、词机会、活动/匹配/时段和预算候选Markdown。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    title: 广告复盘自动生成
    version: 1.0.0
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# 搜索词与活动报表快速复盘

指定大促日期和对照窗口，用 Notebook 按日汇总 CTR、CPC、CVR 和 ACoS。促前与促中比较、图表及结论需另行完成。 [复盘 Prime Day 前后表现](references/prime-day/usage.md)

同窗口Search Term和Campaign CSV，可选匹配与小时字段 → 战况、词机会、活动/匹配/时段和预算候选Markdown。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：Python标准库。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python adreview_auto.py --demo
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 多维汇总后重算比率；搜索词明细需先核跨行聚合粒度。缺小时不推时段、跨报表同笔总计不重复相加。
- 原代码花费5、2单/20%和无销售暂停等为粗筛候选，并未执行用户统一CPA政策；运行结果须二次审核，不能直接执行。
- 与报表诊断区别：本项给全局多维复盘，诊断项按规则压成待办；与PD项区别：本项无需节日前后双窗口。

广告动作先读 [统一决策规则](../zach-search-term-report-analyzer/references/decision_rules.md)。目标CPA=同口径订单客单价×目标ACoS；无单累计花费默认1CPA预警、2CPA暂停本轮测试，低样本和核心词不豁免预算上限。暂停不等于永久否定；词组否定先审完整命中范围。原脚本阈值未接入统一引擎，所有动作字段都是待复核草稿，不能直接导入或执行。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

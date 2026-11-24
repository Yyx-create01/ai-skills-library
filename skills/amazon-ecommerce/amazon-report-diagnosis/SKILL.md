---
license: MIT
name: amazon-report-diagnosis
description: 搜索词九规则异常与待办筛查。输入：搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数；输出：排序待办、全部命中、观察池与缺失规则清单。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    title: 报表诊断：3800 行筛出 12 条
    version: 1.0.0
    platforms:
    - linux
    - macos
    - windows
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# 搜索词九规则异常与待办筛查

搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数 → 排序待办、全部命中、观察池与缺失规则清单。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：CSV标准库；XLSX用openpyxl。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python scripts/report_diag.py --demo --outdir out
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 预算浪费/放量/结构九规则；top12是工作量上限，其他命中保留。R5代码只有缺列提示，未实现位置靠后诊断，即使有placement也不称已执行R5。
- R8/R9需对应粒度数据；活动广告位报表不提供搜索词级位次，不能混表拼出虚构词位次。
- AOV倍数、15点击、毛利率近似保本均为作者默认；必须用完整贡献利润和用户CPA规则复审。与Zach搜索词分析区别：本项规则粗筛，无逐词否定范围审核。

广告动作先读 [统一决策规则](../zach-search-term-report-analyzer/references/decision_rules.md)。目标CPA=同口径订单客单价×目标ACoS；无单累计花费默认1CPA预警、2CPA暂停本轮测试，低样本和核心词不豁免预算上限。暂停不等于永久否定；词组否定先审完整命中范围。原脚本阈值未接入统一引擎，所有动作字段都是待复核草稿，不能直接导入或执行。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

---
license: MIT
metadata:
  hermes:
    tags:
    - amazon
    - sponsored-products
    - prompts-report
    - alexa
    - rufus
    - 报表分析
    - 公众号
    - 五把刀
  upstream_fields:
    version: 1.0.0
    author: hermes
    platforms:
    - macos
    - linux
    - windows
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
name: apollo-prompts-report
description: Alexa购物Prompts报表分析。输入：SP Prompts CSV/XLSX，含Prompt details及花费点击销售；输出：体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
---

# Alexa购物Prompts报表分析

SP Prompts CSV/XLSX，含Prompt details及花费点击销售 → 体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：CSV标准库；XLSX用openpyxl；图用matplotlib。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python scripts/analyze_prompts_report.py --self-test
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 先按Prompt聚合重算CTR/ACoS，再比较意图和特征；促销/ASIN/市场变化仍会混淆，文本相关不证明改字能提高匹配或销售。
- 本项分析实际Prompts报告，非旧Rufus聊天/自动提问流程；是否存在、归因窗口和字段以用户当前导出为准。文章出现有点击/有曝光两种口径，不自造报告覆盖范围。
- 组内20条是经验筛查非成熟证明；不要求默认写公众号或模仿作者口吻，文章/飞书发布仅在用户要求时另做。

广告动作先读 [统一决策规则](../zach-search-term-report-analyzer/references/decision_rules.md)。目标CPA=同口径订单客单价×目标ACoS；无单累计花费默认1CPA预警、2CPA暂停本轮测试，低样本和核心词不豁免预算上限。暂停不等于永久否定；词组否定先审完整命中范围。原脚本阈值未接入统一引擎，所有动作字段都是待复核草稿，不能直接导入或执行。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

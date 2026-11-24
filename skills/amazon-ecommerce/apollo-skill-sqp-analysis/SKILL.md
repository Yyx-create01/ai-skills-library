---
name: apollo-skill-sqp-analysis
description: SQP核心词、份额与周漏斗。输入：已整理week/search_query及大盘/品牌各漏斗计数的CSV；输出：核心/机会/失守/进出列清单、Top5和漏斗Markdown。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    title: SQP 品牌搜索与自然流量分析
    version: 1.0.0
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# SQP核心词、份额与周漏斗

已整理week/search_query及大盘/品牌各漏斗计数的CSV → 核心/机会/失守/进出列清单、Top5和漏斗Markdown。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：Python标准库。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python sqp_flow.py --demo
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 文章conv_ratio=大盘Purchase Rate%/品牌曝光份额；sqp_flow.py实际=品牌购买份额/品牌曝光份额，两者不同，报告必须明确采用后者。
- 脚本不支持原生多文件自动拼周、也不分离自然与广告订单。SQP漏斗不是会话路径；不能从整体增长证明自然增量。
- 同一week/query须唯一，先去重聚合，week须可排序且连续；缺计数与0必须人工区分，原脚本部分缺值按0处理。跨周变词池会影响总盘环比。与sqp-brand-analysis并列，按所需口径选择。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

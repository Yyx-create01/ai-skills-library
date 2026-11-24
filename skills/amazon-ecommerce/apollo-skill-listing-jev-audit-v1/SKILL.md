---
license: MIT
name: apollo-skill-listing-jev-audit-v1
description: Listing规则与JEV语义审核。输入：手工Listing JSON或可访问公开ASIN；在线语义层需JEV；输出：12项规则读数、语义置信度、修改优先级与审核JSON。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    title: Listing 自动审核（硬规则 + JEV 判定）
    version: 1.0.0
    platforms:
    - linux
    - macos
    - windows
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# Listing规则与JEV语义审核

手工Listing JSON或可访问公开ASIN；在线语义层需JEV → 12项规则读数、语义置信度、修改优先级与审核JSON。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：离线标准库；抓取httpx、beautifulsoup4；浏览器/JEV另需环境。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python scripts/audit_listing.py --demo --no-jev
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 字符/图片数/属性数的代码检查与冗余/堆砌/宣称语义判断分开，无key不应编造语义分。
- 75字符、7图、8属性及0.6/6.5等含作者经验默认，本轮未核实现行站点类目政策；fail/A/C/D只表示该规则结果，不能直接称官方违规或质量分。
- 缺字段≠实际缺失，抓取失败不判页面不合格；JEV置信度非现实正确率。与通用问答审计相比，本项侧重字段规则与语义冗余。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

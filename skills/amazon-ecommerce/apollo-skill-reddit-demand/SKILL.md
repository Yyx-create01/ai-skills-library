---
name: apollo-skill-reddit-demand
description: Reddit品类讨论采集与统计。输入：品类词与社区列表，或已有本地讨论JSON；输出：社区/评论长尾/词频统计、5张图和数据报告。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    version: v1
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# Reddit品类讨论采集与统计

品类词与社区列表，或已有本地讨论JSON → 社区/评论长尾/词频统计、5张图和数据报告。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：matplotlib、numpy、Pillow；在线搜索ddgs。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python run.py --data demo/synthetic_data.json --out out
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- collect.py用公开归档和搜索；analyze.py只统计词频/社区/评论等，深度张力与机会判断仍由模型结合原文完成。
- 原包demo/data.json为真实公开讨论全文，本维护版不上传该语料、对应成品及绑定它的自检；另附4帖合成fixture和--data离线入口。
- 统计热度≠市场规模，子串词频不等于需求文档数。先核采集范围、去重和评论覆盖；本轮未运行在线采集。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

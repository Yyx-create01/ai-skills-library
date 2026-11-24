---
name: apollo-skill-competitor-lib
description: ASIN与搜索结果竞品库采集。输入：自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分）；输出：保留来源与位次频次的去重竞品库、语义评分分类、Excel。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    version: v1
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# ASIN与搜索结果竞品库采集

自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分） → 保留来源与位次频次的去重竞品库、语义评分分类、Excel。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：httpx、beautifulsoup4、openpyxl；JEV在线。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python run_pipeline.py --help
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 脚本真实输入是ASIN和核心词，非README泛称的后台报表；按BSR/搜索结果建库并抓详情。与competitive-analysis区别：本项产出竞品数据原料。
- 目前代码固定amazon.com且BSR路径有appliances，不能直接泛化所有站点类目。价格无小数≥3位除100的启发式可能把$999误读成9.99，价格和币种必须人工核。
- JEV是同赛道相关性，非竞争威胁/利润评分；未做真实抓取或JEV调用。遇验证码/拒绝访问停止，改用户合法提供快照，不切出口规避限制。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

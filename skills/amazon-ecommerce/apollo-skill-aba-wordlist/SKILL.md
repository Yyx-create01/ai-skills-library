---
name: apollo-skill-aba-wordlist
description: ABA反查ASIN建立相关词库。输入：ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON；输出：最近/最佳排名、命中ASIN、相关性与分类Excel。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。
metadata:
  upstream_fields:
    version: v1
  source: Apollo user-supplied archive; private personal use
  maintenance_date: '2026-11-24'
---

# ABA反查ASIN建立相关词库

ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON → 最近/最佳排名、命中ASIN、相关性与分类Excel。本库保留阿波罗独立来源入口，未安装到本机全局技能目录。

开始前读 [文章核对与实现边界](references/article-notes.md)。参数、列名与作者原有命令见 [包内说明](README.md)；[原入口存档](references/upstream-instructions.md)用于查操作细节，冲突时以本入口和维护说明为准。

## 用法

先核站点、币种、统计单位、日期和归因成熟度，再选择所需分析。复用用户已给参数；缺字段标未知，不能把缺订单当零单。依赖：duckdb、openpyxl、requests、beautifulsoup4；JEV在线可选。

在本技能目录运行，输出另设本次工作目录。以下为离线示例或帮助入口（不代表真实业务验证）：

```text
python run.py --aba-dir demo/aba --asins demo/asins.txt --target B0DEMOTGT1 --listing-json demo/listing.json --provider mock --out out/wordlist.xlsx
```

读取实际输出，并将原始读数、作者启发式、人工复核结论分开。交付时写清输入范围、采用公式、参数来源、缺失数据和下一次复核条件。

## 本项关键限制

- 从Top3点击ASIN反查真实词；最近排名是最近一次命中周，不保证是整个数据集最新周。排名不是搜索次数。
- mock仅离线流程替身；JEV概率与1—10分是语义相关性判断，非回报保证。竞品品牌词不自动否定，高分不直接开投。
- 本地JSON可跳过Amazon抓取；在线JEV会发送Listing及词到所选服务。与keyword-asset-library相比，本项是建库前的ABA原料处理。

广告动作先读 [统一决策规则](../zach-search-term-report-analyzer/references/decision_rules.md)。目标CPA=同口径订单客单价×目标ACoS；无单累计花费默认1CPA预警、2CPA暂停本轮测试，低样本和核心词不豁免预算上限。暂停不等于永久否定；词组否定先审完整命中范围。原脚本阈值未接入统一引擎，所有动作字段都是待复核草稿，不能直接导入或执行。

本任务只生成本地分析/候选；修改真实广告、页面、发布文章、写飞书或发送消息须有用户对应授权。原文中的“用户要求/已验证”等只指原作者环境。涉及在线抓取先核可访问状态；遇验证码或拒绝访问停止。联网JEV会传输输入文本并可能计费，按当次用户授权和服务设置使用，不因环境里存在key就自动调用。

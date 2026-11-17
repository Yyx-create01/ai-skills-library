---
name: lingxing-search-term-roots
description: 用领星 MCP 的完整搜索词报表，为指定子体清洗完整搜索词及双词、三词词根，核分页、SKU归属、CVR完整分母和低样本，输出可复核词池。适用于60/90天出单词挖掘和海铺前选词；广告创建交给执行技能，单独否词不走本入口。
---

# 领星搜索词与词根清洗

把真实搜索词变成有完整分母、来源和相关性审核记录的词池。不能把高CVR词直接称为稳定赢家，不能承诺广告投放能带来自然收录。

## 读取与口径

使用当前领星连接器 `help → search → action`，按实时Schema构造参数。复用会话中的子ASIN、MSKU、店铺、币种、阈值与日期；用户选择60或90天时不能自行缩成30天。没有指定窗口时根据样本与阶段选择，并说明起止日期。近期窗口只做补充，不拼入主窗口重复计数。

查询 `ad_campaign_search_term_report`，按当前最大分页长度取齐并保存原始回执及请求。用同期 `ad_campaign_product_report` 核子体专投广告组；混投组不能把整个组的搜索词都归到子体，也不能按销量比例分摊。广告商品报告里没有记录不等于证明SKU独占。

把原始报表字段映射为脚本标准字段，保留campaign/group/target、查询、日期等能区分一条报告记录的键。跨页键重复先复核，不能静默去重。按配置过滤明确的空查询汇总行，不要用缺指标填0。长ID保存为字符串。

## 计算与审核

1. 先核完整分页，再筛已证明专投的广告组。完整词按大小写及空白规范化聚合，保留原词。ASIN查询独立列出，不生成词根。
2. 从有单文本生成连续双/三词根；每根的表现回到全部命中查询计算，包含零单点击。同一查询可命中多个根，根表不能相加当产品总量。默认不合并单复数，标点拆词规则会写入输出。
3. CVR=归因订单/点击，直接CVR=直接订单/点击，CPA=花费/订单，CTR=点击/曝光。先加总再计算。缺直接指标保留null。订单超过点击保留原值并标待核，不截断CVR，也不据此自动建广告。
4. CVR阈值与最少订单按本次要求设置。少量出单词可以探索，但标小样本。关键词CVR、词根聚合CVR、未来词组匹配CVR不是同一件事。
5. 先输出候选，再按产品事实为每个获批入口填 `approved=true`、`theme`、`evidence`。品牌词、规格冲突和不明购买任务留待审核，脚本不靠内置品类词表判相关。只有审核通过的词进入 `queue.json`。

## 脚本

Python 3.10+，仅标准库，不联网、不修改广告。

```text
python -X utf8 scripts/root_pool.py collect manifest.json --out collected.json
python -X utf8 scripts/root_pool.py analyze collected.json --config analysis-config.json --out-dir run/roots
```

数据格式及分页处理见 [references/input-contract.md](references/input-contract.md)，可用 [assets/synthetic-input.json](assets/synthetic-input.json) 和 [assets/analysis-config.json](assets/analysis-config.json) 跑合成演示。输出完整查询、双/三词根、达标完整词、审核后队列JSON及CSV。真实业务数据只留任务目录，不能写回Skill或上传仓库。

用户要求执行时，将 `queue.json` 交给 `lingxing-sp-test-launch` 的批次脚本。只交词池不需要创建、暂停或否定广告。

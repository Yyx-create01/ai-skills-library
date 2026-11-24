# 搜索词买逛待定意图分层：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：包内README：搜索词意图拆分。合集未列独立文章URL，已读包内README和实现。

原包目录：`search-term-intent-split`；原调用名：`search-term-intent-split`；当前主入口：[zach-search-term-report-analyzer](../../../SKILL.md)。

输入：搜索词CSV/XLSX、品类买/逛词根、品牌与经营参数。

输出：意图标签、命中词根、投放/否定候选/观察清单。

- 买/逛由词形线索而非CVR决定；冲突买优先、未命中待定只是可调规则，需按语言/品类复核。
- 原脚本建议先词组否定、买词超限仍观察、默认客单价止损均与已确认政策不一致；输出全部视为草稿，不直接执行或自动续测。
- 应先用统一规则做累计CPA预算状态，再按逐词不匹配证据及完整命中范围审核否定；只因逛、待定或零单不能永久否词。合集未给独立文章链接。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

兼容修复：测试用tempfile代替写死/tmp路径，不改变意图算法。

# 审查搜索词判断的证据与保守分流

## R — Reading

来源：广告花出去的钱买回了什么？开源一个搜索词报告分析 Skill，02 ASIN基准、分类、多信号、时间窗、置信度。

> 点击量不够的、趋势不一致的、数据窗口不全的，都会被标记为低置信度，放进「观察」或「人工复核」而不是直接给你结论。

## I — Interpretation

每个词先放回同一ASIN的广告背景。
文章审计模式核30天及7/14/30窗口；当前v2模式按下述独立版本规则核对。
文章模式按八类保留不确定；当前v2为七类加needs_listing_check标记，不混用。
同时列点击、花费、ACOS相对目标、CVR相对自身、趋势和词类证据。
窗口不足、样本不足或信号相互冲突时降级，而不是给确定动作。
原文章未给全阈值；仓库补充后的有限规则复核明确标版本和默认来源。

## A1 — Application Example

原文用20美元配件和200美元主机说明不能混用全店基准；品牌低CVR仍不自动列否词。例子无实际投放结果。
合成演练：某品牌词只有7天、8点击0单，用户未给自身基准与目标ACOS；输出低置信度人工复核，不因零单直接否词。

## A2 — Future Trigger

用户要“看这个否词建议靠不靠谱”“数据不全能分析吗”“ASIN基准用哪个”时调用；也可整理动作前证据表。

listing-language-gap处理内容语义反馈；本卡处理广告判断的证据与不确定性。完整广告优化、阈值算法或后台变更需其他已验证流程。

## E — Execution

输入：ASIN、搜索词和指标、7/14/30窗口、同ASIN30天广告CVR、用户给定目标/阈值、品牌身份。
1. 核ASIN、周期和基准来源，不用行业或店铺均值代替。
2. 为词记录八类之一；不确定或推测品牌需标候选及人工复核，不把模式推断当事实。
3. 列多信号证据与缺口，原文没有数值阈值时使用用户明确标准；没有就列待补。
4. 品牌词不自动否定；缺窗口/小样本/趋势混杂降low，送观察或人工复核。满足完整标准的其他动作需后续明确规则，不在此猜。
输出：词/类别/基准来源/窗口/信号/缺口/保守标签/理由。high或放量等不能仅凭一项优点产生。

### 仓库增量规则（2026-11-13）

先明确使用“文章保守审计”还是“当前仓库v2规则复核”。当前v2用选择ASIN后的整份total数据建广告基准（orders/clicks），默认窗口以最大日期为锚；文章30天口径不覆盖它。当前v2类别为brand/competitor/core/attribute/scenario/irrelevant/asin七类，needs_listing_check为独立标记；优先级hard_tag→term_override→root。样本依据term点击≥8，否则root≥12，否则pool。品牌高耗0单（term花费≥15）进manual_review，其他hold_test；ASIN串号与需核Listing项进manual_review。无关词点击≥2或花费≥1才negative_candidate，否则pool。以上金额按源报表币种，仓库示例为美元，跨币种需校准。

常规相关词只有term依据、点击≥12、CVR≥基准×1.2、ACOS≤目标×1.15同时满足才能建议scale_up；趋势mixed降hold_test，root高效不直接逐词放量。缺订单不能算CVR/ACOS。完整有序决策须按本commit架构契约核对，本文不宣称复制完整引擎。输出新增version、basis、confidence、阈值来源、主决策、旁路Listing标记；pending与pool分开披露。

## B — Boundary

文章固定30天基准、八类词，与当前仓库v2整份total基准、七类词不同，不可静默混搭。BA Top Search Terms入口另属市场份额分析，不能当PPC广告搜索词报告。阈值8/12/$15等只是本commit默认，不是平台官方或通用品类规律。 原仓库脚本未运行；基准为0、缺订单、partial numeric parse填0等边界必须复核，不能只看摘要阈值套词。

来源许可与改编范围见随包资源NOTICE.md。

## 配套资源

路径相对于本文件；脚本需先检查运行条件，不因附带而自动执行。

- [resources/repository-supplement.md](../../resources/repository-supplement.md)
- [resources/NOTICE.md](../../resources/NOTICE.md)
- [resources/UPSTREAM-LICENSE.txt](../../resources/UPSTREAM-LICENSE.txt)

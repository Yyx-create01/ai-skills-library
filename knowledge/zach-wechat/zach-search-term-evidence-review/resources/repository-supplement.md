# 仓库补充方法

来源：amazon-skills@db1f7d108eb8c43b6de36c6a3e230ebff107e227；2026-11-13。

当前仓库v2把清洗聚合、AI词根分类、决策渲染分为A/B/C。硬标签优先于单词覆盖，单词覆盖优先于词根分类；term点击≥8用term，未达且root点击≥12用root，否则pool。品牌、竞品、ASIN串号词先于普通效率判断。pool单独披露，不冒充逐词可判。

basis：term/root/pool的统计依据。category：七类语义标签。relevance：本ASIN能否承接high/medium/low。pending：manual_review及非pool observe；pool不计入，仍须披露其词数花费。

文章固定30天基准、八类词，与当前仓库v2整份total基准、七类词不同，不可静默混搭。BA Top Search Terms入口另属市场份额分析，不能当PPC广告搜索词报告。阈值8/12/$15等只是本commit默认，不是平台官方或通用品类规律。

仓库用无屏卡拉OK机演示：with screen属attribute_term+low，不等于完全无关；karaoke rental是偏离购买意图的单词覆盖例。无真实投放效果。

只看词根汇总可能把成员语义差异抹平；必须允许term override。Listing token子串覆盖只是实现启发式，不能证明产品能力。

# 广告首轮活动数量情景测算：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：包内README：广告活动开多少个，目标预算类目三变量。合集未列独立文章URL，已读包内README和实现。

原包目录：`apollo-campaign-count`；原调用名：`apollo-campaign-count`；当前主入口：[hanna-new-product-launch](../../../SKILL.md)。

输入：标品类型或类目词数、词储备、ASIN数、日预算。

输出：关键词/ASIN/自动活动数量区间与结构参数JSON。

- 脚本按组容量取ceil，标品额外给头部2词独立活动；结果不等于一个词一个活动，也不保证每个活动吃够点击。
- 50美元及150/500词是作者经验，预算币种不可直接迁移；半标品当前走标品分支，须人工确认。
- 本地合集未给可核对的独立介绍文章链接，已读README和代码；不补猜链接。与新品架构技能区别：本项仅数量情景测算。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

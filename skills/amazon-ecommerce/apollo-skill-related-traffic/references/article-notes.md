# Listing关联推荐位与内容缺口：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[亚马逊AI推荐流量占比突破30%：关联流量布局正在重塑关键词权重（附AI优化Skills）](https://mp.weixin.qq.com/s/v6tO2FHUFP-dtCEH0o17Hw)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-related-traffic-v1`；原调用名：`apollo-skill-related-traffic`；本库调用名：`apollo-skill-related-traffic`。

输入：产品JSON、人工观测的7类推荐位、广告与品牌设置。

输出：推荐位状态、三层配置检查、场景人群语义线索和建议。

- 脚本不采集实际推荐位，只处理人工输入。已占/7是确认覆盖下限；unknown必须单列，不能据此证明未占。
- 文章30%及关联提升自然权重是作者论点，本轮没有独立验证；自有ASIN配置不保证流量闭环。
- 只考虑真实相关商品、真实使用场景与合资格品牌功能，不把行为养关联解释成刷点击、刷购买或人为操纵信号。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

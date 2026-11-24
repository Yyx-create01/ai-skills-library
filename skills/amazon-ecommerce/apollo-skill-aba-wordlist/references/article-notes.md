# ABA反查ASIN建立相关词库：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills] JEV+ABA秒级别搭建亚马逊词库，本地就能跑！](https://mp.weixin.qq.com/s/GpCamTnp1n38oenGAnUWBA)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-aba-wordlist-v1`；原调用名：`apollo-skill-aba-wordlist`；本库调用名：`apollo-skill-aba-wordlist`。

输入：ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON。

输出：最近/最佳排名、命中ASIN、相关性与分类Excel。

- 从Top3点击ASIN反查真实词；最近排名是最近一次命中周，不保证是整个数据集最新周。排名不是搜索次数。
- mock仅离线流程替身；JEV概率与1—10分是语义相关性判断，非回报保证。竞品品牌词不自动否定，高分不直接开投。
- 本地JSON可跳过Amazon抓取；在线JEV会发送Listing及词到所选服务。与keyword-asset-library相比，本项是建库前的ABA原料处理。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

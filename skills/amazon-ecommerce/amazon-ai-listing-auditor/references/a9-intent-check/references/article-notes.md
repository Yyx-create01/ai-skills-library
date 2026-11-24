# A9六意图与Listing承接检查：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[万字解读] A9算法最新专利: 从搜索到流量操作系统的亚马逊算法之路](https://mp.weixin.qq.com/s/UsItPjG0G3V-gudWLO-ayw)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-a9-conversion-v1`；原调用名：`apollo-skill-a9-conversion`；当前主入口：[amazon-ai-listing-auditor](../../../SKILL.md)。

输入：Listing JSON：标题、五点、后台词、A+模块及真实属性。

输出：意图覆盖矩阵、后台词分类、路径草案和动作清单。

- 脚本用词面和模块标签启发式检查5种意图×3个位置，另列无关风险；不测真实CVR、不还原官方排名算法。
- 60/15/15/10是作者后台词配比建议，非专利权重；前80字符也是作者检查口径。竞品研究词不能直接写进自家后台词。
- 文章讨论查询改写路径；SQP聚合漏斗不能还原单个顾客会话。与amazon-ai-listing-auditor相比，本项更偏确定性词面检查。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

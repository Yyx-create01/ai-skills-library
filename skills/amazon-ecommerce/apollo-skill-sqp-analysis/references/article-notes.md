# SQP核心词、份额与周漏斗：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送小龙虾Skills]万字解读SQP品牌搜索和自然流量分析](https://mp.weixin.qq.com/s/-fQBGRZIcDBylblp7UJxhg)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-sqp-analysis-v1`；原调用名：`apollo-skill-sqp-analysis`；本库调用名：`apollo-skill-sqp-analysis`。

输入：已整理week/search_query及大盘/品牌各漏斗计数的CSV。

输出：核心/机会/失守/进出列清单、Top5和漏斗Markdown。

- 文章conv_ratio=大盘Purchase Rate%/品牌曝光份额；sqp_flow.py实际=品牌购买份额/品牌曝光份额，两者不同，报告必须明确采用后者。
- 脚本不支持原生多文件自动拼周、也不分离自然与广告订单。SQP漏斗不是会话路径；不能从整体增长证明自然增量。
- 同一week/query须唯一，先去重聚合，week须可排序且连续；缺计数与0必须人工区分，原脚本部分缺值按0处理。跨周变词池会影响总盘环比。与sqp-brand-analysis并列，按所需口径选择。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

补充介绍：[附送skills万字拆SQP看懂品牌搜索流量密码](https://mp.weixin.qq.com/s/dZVxPAnwl1-_IgrG6_0V0g)，PACK.json列出的第二篇，2026-11-24已读；为领取/功能短介绍，无新的计算实现。

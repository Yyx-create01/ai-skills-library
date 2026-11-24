# Reddit证据转A+图片方案：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills] 81万字Reddit调研，如何一步步变成亚马逊A+图片？（上）](https://mp.weixin.qq.com/s/Tf7oPTg3De8ACaE8Ez93cQ)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-reddit-aplus-v1`；原调用名：`apollo-skill-reddit-aplus-v1`；本库调用名：`apollo-skill-reddit-aplus-v1`。

输入：已采集帖子/评论JSON、产品事实、反证、品牌brief。

输出：问题面、卖点证据、设计令牌、模块分工、出图提示词和质检清单。

- 五步脚本输出方案与提示词，不含绘图引擎，不自动生成或上传A+成品图。上篇文章主讲前3步，后2步以包内实现为准。
- 去重文档数不是人数或需求规模；12—16条交叉讨论不足证明蓝海，原文回查与反证不能省。
- 产品事实决定可说内容；猫粮例的无鸡、单蛋白、78%和健康表达不能移植到真实产品。默认词表/模块需按品类和实际A+规格改。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

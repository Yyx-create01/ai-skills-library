# Listing规则与JEV语义审核：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[Codex + JEV] 基于亚马逊官方研究，搭建Listing自动审核Skills](https://mp.weixin.qq.com/s/X-uJm9l02c6gjF-oMfMMzQ)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-listing-jev-audit-v1`；原调用名：`apollo-skill-listing-jev-audit-v1`；本库调用名：`apollo-skill-listing-jev-audit-v1`。

输入：手工Listing JSON或可访问公开ASIN；在线语义层需JEV。

输出：12项规则读数、语义置信度、修改优先级与审核JSON。

- 字符/图片数/属性数的代码检查与冗余/堆砌/宣称语义判断分开，无key不应编造语义分。
- 75字符、7图、8属性及0.6/6.5等含作者经验默认，本轮未核实现行站点类目政策；fail/A/C/D只表示该规则结果，不能直接称官方违规或质量分。
- 缺字段≠实际缺失，抓取失败不判页面不合格；JEV置信度非现实正确率。与通用问答审计相比，本项侧重字段规则与语义冗余。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

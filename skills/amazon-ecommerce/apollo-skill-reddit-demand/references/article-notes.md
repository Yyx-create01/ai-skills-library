# Reddit品类讨论采集与统计：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills]亚马逊没告诉你的用户需求，Reddit里全有](https://mp.weixin.qq.com/s/IFGOr4Fs_HPDdmsN2VuO7w)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-reddit-demand-v1`；原调用名：`apollo-skill-reddit-demand`；本库调用名：`apollo-skill-reddit-demand`。

输入：品类词与社区列表，或已有本地讨论JSON。

输出：社区/评论长尾/词频统计、5张图和数据报告。

- collect.py用公开归档和搜索；analyze.py只统计词频/社区/评论等，深度张力与机会判断仍由模型结合原文完成。
- 原包demo/data.json为真实公开讨论全文，本维护版不上传该语料、对应成品及绑定它的自检；另附4帖合成fixture和--data离线入口。
- 统计热度≠市场规模，子串词频不等于需求文档数。先核采集范围、去重和评论覆盖；本轮未运行在线采集。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

维护改动：run.py新增--data读取已有本地JSON；demo切换到合成小样本，未改变统计公式。

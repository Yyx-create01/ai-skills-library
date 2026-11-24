# ASIN与搜索结果竞品库采集：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[Codex Skill] 只花1秒：丢1个ASIN，自动筛出同赛道竞品库](https://mp.weixin.qq.com/s/nQjWjtd2OjkEW25duhwh8Q)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-competitor-lib-v1`；原调用名：`apollo-skill-competitor-lib`；本库调用名：`apollo-skill-competitor-lib`。

输入：自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分）。

输出：保留来源与位次频次的去重竞品库、语义评分分类、Excel。

- 脚本真实输入是ASIN和核心词，非README泛称的后台报表；按BSR/搜索结果建库并抓详情。与competitive-analysis区别：本项产出竞品数据原料。
- 目前代码固定amazon.com且BSR路径有appliances，不能直接泛化所有站点类目。价格无小数≥3位除100的启发式可能把$999误读成9.99，价格和币种必须人工核。
- JEV是同赛道相关性，非竞争威胁/利润评分；未做真实抓取或JEV调用。遇验证码/拒绝访问停止，改用户合法提供快照，不切出口规避限制。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

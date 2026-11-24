# 规则生成标题候选与词位分配：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[送Skills]75字符标题新规后，AI一键生成Listing优化](https://mp.weixin.qq.com/s/hS6vIKHrBIsn1UgRdnCzMQ)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-listing-title-v1`；原调用名：`apollo-skill-listing-title`；当前主入口：[listing-optimizer](../../../SKILL.md)。

输入：真实产品属性JSON、核心词、场景与有依据的卖点。

输出：3个标题方向、字符/禁词检查、Highlights与词位分配。

- 代码是拼接与词面启发式，不调用生成模型；建议需人工审读。标题核心本身过长时仍可能超限。
- MAX_TITLE=75为作者硬编码默认，本轮未验证为现行全站规则；按目标站点类目核实后再使用，不能把扫描命中直接叫违规。
- 与listing-optimizer区别：本项提供可复现规则候选和字符复查，前者承接已有页面诊断重写；与Listing审核项区别：本项负责生成。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

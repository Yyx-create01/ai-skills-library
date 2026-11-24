# ABA季节品方向与机会筛选：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills] ABA挖旺季选品机会：一个方向词拆出20个品类](https://mp.weixin.qq.com/s/jljv1o5eFW1dKaLfel7qLg)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-aba-peak-pick-v1`；原调用名：`apollo-skill-aba-peak-pick`；本库调用名：`apollo-skill-aba-peak-pick`。

输入：连续ABA周报、节日规则包与方向词。

输出：产品实体聚类、周节奏、半衰期、尾周与机会报告MD/XLSX/JSON。

- 用词根、子类守卫、同形词排除分产品，内置圣诞/万圣节/情人节；默认rank≤5000是经验筛查。
- 词条记录数、跨周去重词数、单周词数要分开；历史最大增量不能证明今年进场日期。七要素评分/供给核查需人工补证。
- 与属性加速度区别：本项先决定候选产品方向，属性项细看选定品类内的属性节奏；与zach-product-research相比不包含完整利润与准入决策。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

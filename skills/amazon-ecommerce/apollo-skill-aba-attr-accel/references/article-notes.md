# ABA属性词广度与旺季节奏：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills] 如何使用 ABA 判断旺季起量和属性增长](https://mp.weixin.qq.com/s/CwSDRofNa3O8-KaxjihQdg)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-aba-attr-accel-v1`；原调用名：`apollo-skill-aba-attr-accel`；本库调用名：`apollo-skill-aba-attr-accel`。

输入：连续ABA周报、品类词、属性词根规则JSON。

输出：种子ASIN、关联词、属性周矩阵、一阶差分与节奏报告。

- 先取种子ASIN再反查词，用属性内去重词数形成周序列；跨属性可能重叠，不能求和当市场规模。
- 作者称加速度，代码实际是词数一阶差分；峰值是窗口内事后极值，不是提前预测。gift未命中只说明样本/词表没覆盖。
- 默认睡衣词根需按品类改；词数反映需求表达广度，不代表搜索量、销量或可直接采用的补货量。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

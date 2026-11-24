# ACoS降费分层与调整顺序：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[送小龙虾调价Skills] 三步减少调价控ACoS对订单影响](https://mp.weixin.qq.com/s/4ePdi-I9nZ3rfbhxy-QC5g)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-bid-3step-v1`；原调用名：`apollo-skill-bid-3step`；本库调用名：`apollo-skill-bid-3step`。

输入：同层级投放CSV、目标ACoS、稳定订单及贡献约束。

输出：无单/非核心高ACoS/核心/健康分层及调整影响情景。

- 先检查稳定订单与主力贡献，再排低影响调整；60%核心、15%无单占比、20%影响上限是作者参数，不是本账户已验证约束。
- 脚本线性弹性影响仅情景，不保证销量损失上限；无单流量也可能有归因延迟/辅助作用，不能称砍了不影响订单。
- 核心是渐进调整优先保护，不是无限预算豁免；累计测试触限仍暂停。与AI调价区别：本项选择先调谁，AI项估候选值；真实执行用领星对应技能。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

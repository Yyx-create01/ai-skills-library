# Alexa购物Prompts报表分析：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[Codex Skills] 挖掘 Alexa/Rufus 广告数据报告的价值 - 提示词报告](https://mp.weixin.qq.com/s/xjW2AovPUVmIgxpTnRmnsQ)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-prompts-report-v1`；原调用名：`apollo-skill`；本库调用名：`apollo-prompts-report`。

输入：SP Prompts CSV/XLSX，含Prompt details及花费点击销售。

输出：体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图。

- 先按Prompt聚合重算CTR/ACoS，再比较意图和特征；促销/ASIN/市场变化仍会混淆，文本相关不证明改字能提高匹配或销售。
- 本项分析实际Prompts报告，非旧Rufus聊天/自动提问流程；是否存在、归因窗口和字段以用户当前导出为准。文章出现有点击/有曝光两种口径，不自造报告覆盖范围。
- 组内20条是经验筛查非成熟证明；不要求默认写公众号或模仿作者口吻，文章/飞书发布仅在用户要求时另做。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

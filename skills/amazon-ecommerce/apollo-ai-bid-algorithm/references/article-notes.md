# 多窗口CVR与调价候选测算：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[Codex Skills] 阿波罗开源调价算法: 用 AI 预测转化率，把 ACoS 降下来](https://mp.weixin.qq.com/s/e19ESkLFalTxczkTOSYOog)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-bid-algorithm-v1`；原调用名：`apollo-ai-bid-algorithm`；本库调用名：`apollo-ai-bid-algorithm`。

输入：投放×日CSV，日期/点击/订单/订单客单价price/当前bid及目标ACoS。

输出：CVR收缩估计、建议价CSV、参数摘要JSON。

- 多窗口和贝叶斯收缩估CVR；目标ACoS×CVR×订单AOV得到允许CPC，不能证明等于拍卖bid。脚本把它当bid候选，需另做受控实验。
- price优先于销售/订单回退，须填同口径订单AOV，不能把商品标价直接代入。原代码current_bid取最后输入行，输入须按日期排序并核当前原值。
- 30点击、±15%、0.1—5是作者默认；低样本观察不免除累计CPA预算止损。与三步法区别：本项算逐投放候选，三步法排调整顺序。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

# 转化路径结构与预算假设：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[Codex Skills] 转化路径报告与预算分配：SP/SB/SD/DSP 各分多少](https://mp.weixin.qq.com/s/4VxodyQFajqKcm-IPR3ziA)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-conversion-budget-v1`；原调用名：`amazon-conversion-path-budget`；本库调用名：`amazon-conversion-path-budget`。

输入：Conversion Path CSV/XLSX，路径级汇总、销售订单与可选新客字段。

输出：集中度、首触点、首→次转移、触点层、产品参与和候选假设。

- 一行是窗口内路径汇总，不是一笔订单；参与销售份额可重叠，不能跨广告类型相加。路径数量覆盖与销售份额分母不同。
- 路径非因果，无花费/毛利不能计算增量ROI、预算比例；首→次关系不能直接证明下一笔预算该给谁。
- 长链≠耗时长或复购，需新客/时间证据；30天是作者建议非固定官方窗口。先核归因与观察窗口，再把预算方向转受控实验。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

# 搜索词与活动报表快速复盘：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[亚马逊广告复盘Skills，报表自动生成分析](https://mp.weixin.qq.com/s/vvfK3ANdktq_nZApdwJx2w)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-adreview-auto-v1`；原调用名：`apollo-skill-adreview-auto`；本库调用名：`apollo-skill-adreview-auto`。

输入：同窗口Search Term和Campaign CSV，可选匹配与小时字段。

输出：战况、词机会、活动/匹配/时段和预算候选Markdown。

- 多维汇总后重算比率；搜索词明细需先核跨行聚合粒度。缺小时不推时段、跨报表同笔总计不重复相加。
- 原代码花费5、2单/20%和无销售暂停等为粗筛候选，并未执行用户统一CPA政策；运行结果须二次审核，不能直接执行。
- 与报表诊断区别：本项给全局多维复盘，诊断项按规则压成待办；与PD项区别：本项无需节日前后双窗口。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

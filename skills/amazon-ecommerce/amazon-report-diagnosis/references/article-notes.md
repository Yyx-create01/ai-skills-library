# 搜索词九规则异常与待办筛查：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送Skills] 3800行广告报表，3分钟筛出12条优化动作](https://mp.weixin.qq.com/s/-Cs7ttQ7VjhQk3ECmG-d0Q)。阅读状态：已读对应文章正文。

原包目录：`amazon-report-diagnosis`；原调用名：`amazon-report-diagnosis`；本库调用名：`amazon-report-diagnosis`。

输入：搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数。

输出：排序待办、全部命中、观察池与缺失规则清单。

- 预算浪费/放量/结构九规则；top12是工作量上限，其他命中保留。R5代码只有缺列提示，未实现位置靠后诊断，即使有placement也不称已执行R5。
- R8/R9需对应粒度数据；活动广告位报表不提供搜索词级位次，不能混表拼出虚构词位次。
- AOV倍数、15点击、毛利率近似保本均为作者默认；必须用完整贡献利润和用户CPA规则复审。与Zach搜索词分析区别：本项规则粗筛，无逐词否定范围审核。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

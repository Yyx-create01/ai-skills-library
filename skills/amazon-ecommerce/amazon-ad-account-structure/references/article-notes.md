# 账户探索承接防守结构透视：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[附送 Skills] 广告活动越多，越看不懂账户？三层透视法，解决上千广告复盘难题](https://mp.weixin.qq.com/s/uvV2CxbHkgE32CuQa47cuA)。阅读状态：已读对应文章正文。

原包目录：`amazon-ad-account-structure`；原调用名：`amazon-ad-account-structure`；本库调用名：`amazon-ad-account-structure`。

输入：Targeting/Campaign/Bulk CSV或XLSX、品牌词与名称规则。

输出：三层活动/账户透视、主导层、命名偏离表。

- 按实际花费主导层对照名称标签；Bulk多层先去重，但要确认每个活动都有叶级记录，不能全局丢掉仅有汇总层的活动。
- 原代码所有商品定向归防守，并不代表业务上全是品牌防守；竞品攻打、互补探索须人工改类。
- 60—85%探索只适用作者拓词情景，不是成熟利润型标准；本项诊断结构，不执行调价或预算。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

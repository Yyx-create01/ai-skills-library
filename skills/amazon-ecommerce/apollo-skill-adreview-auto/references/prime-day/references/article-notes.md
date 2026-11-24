# Prime Day前后复盘参考与Notebook：文章与实现核对

核对日期：2026-11-24。来源目录：[Apollo Skill汇总合集](https://p83daeng8g.feishu.cn/wiki/YfXywU4wcibBHTk0DkQcGfUhntb)。

介绍来源：[[送PD复盘Skills]Prime Day战况数据复盘:下一轮广告该怎么投？](https://mp.weixin.qq.com/s/M697q8D7GzhOkL4WBsPW4w)。阅读状态：已读对应文章正文。

原包目录：`apollo-skill-pd-review-v1`；原调用名：`apollo-skill-pd-review`；当前主入口：[apollo-skill-adreview-auto](../../../SKILL.md)。

输入：大促日期、前14天/促中同口径搜索词与活动数据。

输出：人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段。

- 包内Notebook仅读ST并日聚合，campaign路径未被使用；没有完整新词/消失词、小时、匹配迁移及出图自动管线。不得称已验证全流程。
- 保留空输出Notebook并补import os；原历史PNG与报告不作为可复用输入上传。日期为示例，须换本次活动，不当真实Prime Day日历。
- 按文章人工比较新增/消失成交词、长尾、匹配与时段；固定19点、2单20%是案例经验。缺源数据不能从历史成品倒推当前结论。

## 维护与资源

本版重写发现描述和调用边界，原入口另存 references/upstream-instructions.md；额外frontmatter移入metadata，原license/许可声明保留。未逐字转存公众号全文。删除历史运行成品、缓存及非必要原始语料，代码、规则、模板与合成输入按需保留。具体排除列表和ZIP哈希见 UPSTREAM.json；源ZIP留在用户桌面。

静态通过、离线试跑和实际业务验证分别记录于仓库 reports/apollo-import-20261124.md；本轮没有运行真实广告修改、JEV服务或在线采集。

维护改动：Notebook补入缺失import os，未补造不存在的完整大促分析实现。

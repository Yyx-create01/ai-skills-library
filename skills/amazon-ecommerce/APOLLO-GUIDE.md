# 阿波罗22项：功能与介绍文章对照

逐一阅读用户桌面ZIP中的SKILL/README、关键计算实现与对应文章，按本库日常任务组织为维护版。保留原作者入口存档、ZIP SHA256和许可声明。公众号只保留链接及原创核对笔记，未全文搬运。

共有22个本地包；20项有文章链接，其中19项正文可读、曝光份额1项已删除；SQP包另附第二篇可读简文，Reddit→A+补齐下篇，因此合计22个链接、21篇可读正文。活动数量和意图拆分以README为准。合集的ABA抢排名判断没有本地ZIP，未下载或收录。

[分类导航](README.md) · [逐项功能与调用](USE-CASES.md) · [验证报告](../../reports/apollo-import-20261124.md)

| 中文用途 | Skill入口 | 介绍文章 / 状态 | 本轮验证 |
|---|---|---|---|
| A9六意图与Listing承接检查 | [amazon-ai-listing-auditor](amazon-ai-listing-auditor/SKILL.md) · [模块用法](amazon-ai-listing-auditor/references/a9-intent-check/usage.md) · [核对笔记](amazon-ai-listing-auditor/references/a9-intent-check/references/article-notes.md) | [[万字解读] A9算法最新专利: 从搜索到流量操作系统的亚马逊算法之路](https://mp.weixin.qq.com/s/UsItPjG0G3V-gudWLO-ayw) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| ABA反查ASIN建立相关词库 | [apollo-skill-aba-wordlist](apollo-skill-aba-wordlist/SKILL.md) · [核对笔记](apollo-skill-aba-wordlist/references/article-notes.md) | [[附送Skills] JEV+ABA秒级别搭建亚马逊词库，本地就能跑！](https://mp.weixin.qq.com/s/GpCamTnp1n38oenGAnUWBA) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| ABA属性词广度与旺季节奏 | [apollo-skill-aba-attr-accel](apollo-skill-aba-attr-accel/SKILL.md) · [核对笔记](apollo-skill-aba-attr-accel/references/article-notes.md) | [[附送Skills] 如何使用 ABA 判断旺季起量和属性增长](https://mp.weixin.qq.com/s/CwSDRofNa3O8-KaxjihQdg) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| ABA季节品方向与机会筛选 | [apollo-skill-aba-peak-pick](apollo-skill-aba-peak-pick/SKILL.md) · [核对笔记](apollo-skill-aba-peak-pick/references/article-notes.md) | [[附送Skills] ABA挖旺季选品机会：一个方向词拆出20个品类](https://mp.weixin.qq.com/s/jljv1o5eFW1dKaLfel7qLg) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 多窗口CVR与调价候选测算 | [apollo-ai-bid-algorithm](apollo-ai-bid-algorithm/SKILL.md) · [核对笔记](apollo-ai-bid-algorithm/references/article-notes.md) | [[Codex Skills] 阿波罗开源调价算法: 用 AI 预测转化率，把 ACoS 降下来](https://mp.weixin.qq.com/s/e19ESkLFalTxczkTOSYOog) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Listing规则与JEV语义审核 | [apollo-skill-listing-jev-audit-v1](apollo-skill-listing-jev-audit-v1/SKILL.md) · [核对笔记](apollo-skill-listing-jev-audit-v1/references/article-notes.md) | [[Codex + JEV] 基于亚马逊官方研究，搭建Listing自动审核Skills](https://mp.weixin.qq.com/s/X-uJm9l02c6gjF-oMfMMzQ) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Listing关联推荐位与内容缺口 | [apollo-skill-related-traffic](apollo-skill-related-traffic/SKILL.md) · [核对笔记](apollo-skill-related-traffic/references/article-notes.md) | [亚马逊AI推荐流量占比突破30%：关联流量布局正在重塑关键词权重（附AI优化Skills）](https://mp.weixin.qq.com/s/v6tO2FHUFP-dtCEH0o17Hw) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 规则生成标题候选与词位分配 | [listing-optimizer](listing-optimizer/SKILL.md) · [模块用法](listing-optimizer/references/title-candidates/usage.md) · [核对笔记](listing-optimizer/references/title-candidates/references/article-notes.md) | [[送Skills]75字符标题新规后，AI一键生成Listing优化](https://mp.weixin.qq.com/s/hS6vIKHrBIsn1UgRdnCzMQ) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Reddit调研到A+图片方案与验收 | [apollo-skill-reddit-aplus-v1](apollo-skill-reddit-aplus-v1/SKILL.md) · [核对笔记](apollo-skill-reddit-aplus-v1/references/article-notes.md) | [上篇：步骤1—3](https://mp.weixin.qq.com/s/Tf7oPTg3De8ACaE8Ez93cQ) → [下篇：步骤4—5](https://mp.weixin.qq.com/s/NEVwgac8TFBrgsgDK4QqDQ) · [整合说明](apollo-skill-reddit-aplus-v1/references/article-notes.md) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Reddit品类讨论采集与统计 | [站外 VOC 内的 Reddit 工具](offsite-voc-research/references/reddit/usage.md) · [核对笔记](offsite-voc-research/references/reddit/references/article-notes.md) | [[附送Skills]亚马逊没告诉你的用户需求，Reddit里全有](https://mp.weixin.qq.com/s/IFGOr4Fs_HPDdmsN2VuO7w) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| SQP核心词、份额与周漏斗 | [apollo-skill-sqp-analysis](apollo-skill-sqp-analysis/SKILL.md) · [核对笔记](apollo-skill-sqp-analysis/references/article-notes.md) | [[附送小龙虾Skills]万字解读SQP品牌搜索和自然流量分析](https://mp.weixin.qq.com/s/-fQBGRZIcDBylblp7UJxhg) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 搜索词与活动报表快速复盘 | [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md) · [核对笔记](apollo-skill-adreview-auto/references/article-notes.md) | [亚马逊广告复盘Skills，报表自动生成分析](https://mp.weixin.qq.com/s/vvfK3ANdktq_nZApdwJx2w) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Prime Day前后复盘参考与Notebook | [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md) · [模块用法](apollo-skill-adreview-auto/references/prime-day/usage.md) · [核对笔记](apollo-skill-adreview-auto/references/prime-day/references/article-notes.md) | [[送PD复盘Skills]Prime Day战况数据复盘:下一轮广告该怎么投？](https://mp.weixin.qq.com/s/M697q8D7GzhOkL4WBsPW4w) | 部分Notebook日聚合合成数据验证；完整大促管线缺失 |
| 广告首轮活动数量情景测算 | [hanna-new-product-launch](hanna-new-product-launch/SKILL.md) · [模块用法](hanna-new-product-launch/references/campaign-count/usage.md) · [核对笔记](hanna-new-product-launch/references/campaign-count/references/article-notes.md) | 包内README（无独立文章链接） | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 账户探索承接防守结构透视 | [amazon-ad-account-structure](amazon-ad-account-structure/SKILL.md) · [核对笔记](amazon-ad-account-structure/references/article-notes.md) | [[附送 Skills] 广告活动越多，越看不懂账户？三层透视法，解决上千广告复盘难题](https://mp.weixin.qq.com/s/uvV2CxbHkgE32CuQa47cuA) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 搜索词九规则异常与待办筛查 | [amazon-report-diagnosis](amazon-report-diagnosis/SKILL.md) · [核对笔记](amazon-report-diagnosis/references/article-notes.md) | [[附送Skills] 3800行广告报表，3分钟筛出12条优化动作](https://mp.weixin.qq.com/s/-Cs7ttQ7VjhQk3ECmG-d0Q) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| Alexa购物Prompts报表分析 | [apollo-prompts-report](apollo-prompts-report/SKILL.md) · [核对笔记](apollo-prompts-report/references/article-notes.md) | [[Codex Skills] 挖掘 Alexa/Rufus 广告数据报告的价值 - 提示词报告](https://mp.weixin.qq.com/s/xjW2AovPUVmIgxpTnRmnsQ) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 搜索词买逛待定意图分层 | [zach-search-term-report-analyzer](zach-search-term-report-analyzer/SKILL.md) · [模块用法](zach-search-term-report-analyzer/references/search-intent/usage.md) · [核对笔记](zach-search-term-report-analyzer/references/search-intent/references/article-notes.md) | 包内README（无独立文章链接） | 离线作者自检/合成样例试跑；未做真实业务验收 |
| SP搜索词曝光份额体检 | [sp-impression-share-report](sp-impression-share-report/SKILL.md) · [核对笔记](sp-impression-share-report/references/article-notes.md) | [介绍文章已被发布者删除](https://mp.weixin.qq.com/s/25RM_u8R9wa_SnMAwiVEog) · 作者已删除，正文未读 | 离线作者自检/合成样例试跑；未做真实业务验收 |
| ASIN与搜索结果竞品库采集 | [apollo-skill-competitor-lib](apollo-skill-competitor-lib/SKILL.md) · [核对笔记](apollo-skill-competitor-lib/references/article-notes.md) | [[Codex Skill] 只花1秒：丢1个ASIN，自动筛出同赛道竞品库](https://mp.weixin.qq.com/s/nQjWjtd2OjkEW25duhwh8Q) | CLI与合成HTML解析验证；未验证真实采集/JEV |
| ACoS降费分层与调整顺序 | [apollo-skill-bid-3step](apollo-skill-bid-3step/SKILL.md) · [核对笔记](apollo-skill-bid-3step/references/article-notes.md) | [[送小龙虾调价Skills] 三步减少调价控ACoS对订单影响](https://mp.weixin.qq.com/s/4ePdi-I9nZ3rfbhxy-QC5g) | 离线作者自检/合成样例试跑；未做真实业务验收 |
| 转化路径结构与预算假设 | [amazon-conversion-path-budget](amazon-conversion-path-budget/SKILL.md) · [核对笔记](amazon-conversion-path-budget/references/article-notes.md) | [[Codex Skills] 转化路径报告与预算分配：SP/SB/SD/DSP 各分多少](https://mp.weixin.qq.com/s/4VxodyQFajqKcm-IPR3ziA) | 离线作者自检/合成样例试跑；未做真实业务验收 |


## 阿波罗与已有技能怎么选

| 任务 | 选择与区别 |
|---|---|
| ABA词库 / 属性节奏 / 旺季选品 | `apollo-skill-aba-wordlist` 反查ASIN捞词；`apollo-skill-aba-attr-accel` 看选定品类的属性周序列；`apollo-skill-aba-peak-pick` 先分产品方向。长期跨ASIN资产仍用 `keyword-asset-library`。 |
| BA热词 / SQP / SP搜索词 / Prompts / IS / 路径 | 分别是市场Top3份额、品牌搜索漏斗、实际付费词、AI购物提问、广告曝光份额、触点路径六种数据；不能替换输入或混算分母。 |
| 两套SQP | `sqp-brand-analysis` 保留既有周报；Apollo版本输出核心/机会/失守/进出列，代码机会比值为品牌购买份额÷曝光份额，和其文章的大盘Purchase Rate÷曝光份额不同。 |
| Reddit需求 / Reddit→A+ | 前者采集和统计讨论；后者读取已有语料加产品事实，生成卖点、视觉令牌及图片方案。后者不含绘图引擎；真实图需另用绘图工具和验收。 |
| 标题生成 / Listing审核 / 意图覆盖 / 关联位 | 日常改标题进入「listing优化」项目的 [amazon-listing-title](amazon-listing-title/SKILL.md)。需要按阿波罗规则比较候选时，可选用[标题候选脚本](listing-optimizer/references/title-candidates/usage.md)。规则与 JEV 审核用 [apollo-skill-listing-jev-audit-v1](apollo-skill-listing-jev-audit-v1/SKILL.md)。词面意图和页面证据用 [amazon-ai-listing-auditor](amazon-ai-listing-auditor/SKILL.md)。推荐位检查用 [apollo-skill-related-traffic](apollo-skill-related-traffic/SKILL.md)。 |
| 广告综合复盘 / 九规则诊断 / 账户结构 / PD | 综合复盘及 Prime Day 按日汇总参考用 [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md)。按待办优先级筛查用 [amazon-report-diagnosis](amazon-report-diagnosis/SKILL.md)。检查花费结构用 [amazon-ad-account-structure](amazon-ad-account-structure/SKILL.md)。 |
| 三步降费 / AI候选价 / 领星执行 | `apollo-skill-bid-3step` 排先调谁，`apollo-ai-bid-algorithm` 算多窗口CVR与候选值，`lingxing-bid-review` 按当前授权预检执行回查。前两项不是可直接导入的改价指令。 |
| 意图分层 / 逐词否定 | 在 [zach-search-term-report-analyzer](zach-search-term-report-analyzer/SKILL.md) 内选买逛分层。标签只提供线索，否定仍需逐词证据与命中范围复核。 |
| 活动数量 / 新品架构 / SP创建 | 用 [hanna-new-product-launch](hanna-new-product-launch/SKILL.md) 估算活动数量并规划首轮测试。需要实际创建和回查时进入 [lingxing-sp-test-launch](lingxing-sp-test-launch/SKILL.md)。 |
| 竞品建库 / 竞品对比 / 市场进入 | Apollo建库提供ASIN/搜索/BSR原料，`competitive-analysis` 读已有表做对比，`zach-product-research` 做完整市场进入评估。 |

22 个阿波罗来源包中，16 项保留独立入口，5 项作为主 Skill 内的工具，1 项作为复盘参考。广告原脚本未接统一策略引擎，动作字段只能作待复核草稿；用户确认的累计CPA规则优先。


## 先核对的差异

- SQP文章与脚本使用两种不同conv_ratio；不能拿文章含义解释脚本的同名字段。
- AI调价公式给出可承受CPC，脚本把它转为bid候选；真实CPC、bid和位置竞价仍需分开。
- 75字符、7图、8属性、固定点击/金额和探索占比等均需核对站点类目及实际业务；本轮未把它们确认为官方统一标准。
- 原始广告动作阈值未接入本库统一CPA引擎，须复审累计测试上限、归因、词级证据与否定命中范围。
- PD包缺完整自动管线；Reddit→A+只出方案；曝光份额仅反推SP广告曝光池，不是搜索量或增量ROI。
- 收录版未全局安装；在线爬取、JEV、实际图片渲染/业务效果不在本轮验收范围。

# Rufus专用技能清理

日期：2026-11-13。按用户当前使用Alexa for Shopping、停用Rufus专用流程的要求清理。

## 当前分支实际删除

| Skill | 原作用 |
|---|---|
| rufus-listing-probe | Rufus问题设计 |
| rufus-research | Chrome与Rufus对话采集 |
| geo-listing-auditor | 用Rufus回答对照Listing |
| listing-rufus-auditor | Rufus检索和页面结构审计 |
| rufus-listing-answer-auditor | Rufus问题到答案链审计 |

删除5个包、18个文件，并移除正式索引、当前文件包目录、CSV与中文导航中的入口。亚马逊正式入口40→35，全库正式入口714→709，当前物理包1303→1298。最新加入的16个Zach草稿及其来源资料保持不变，其中亚马逊目录11个草稿不计入35项正式统计。

## 保留与边界

- 保留 `amazon-ai-listing-auditor`：原技能已覆盖Alexa for Shopping与通用AI购物内容审计。
- 保留 `amazon-listing-intent-auditor`：六类搜索意图审计不依赖Rufus会话。
- 保留广告、VOC、Listing写作等技能。它们偶尔引用Rufus的历史术语不等于依赖已删除技能；本次不全局替换算法或专利主张。
- 不把旧版浏览器选择器和专利推导改名当成已验证的Alexa实现；本次未建立或验证Alexa自动采集。
- 这是用户工作流程取舍，不把“所有Amazon站点均已替换Rufus”当成已核实事实。
- 5项未安装在当前Codex的skills目录。本次只清理指定GitHub库的工作副本和当前分支，不删除其他项目源目录。
- `inventory.csv`、旧扫描快照与既往验证报告是历史记录，保留原始统计，不作为当前可安装入口。Git历史不重写，可恢复旧版。

## 核验范围

检查删除路径严格位于指定亚马逊目录；核对5项不再出现在当前正式索引与文件包目录；核对35项正式技能、11个草稿、中文功能卡、分类数量和相对链接。保留技能文件与删除前逐SHA256比对；未重跑全库业务任务，也未修改真实Amazon账户。

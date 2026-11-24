# 阿波罗Skill导入与校验（2026-11-24）

新增22项阿波罗维护版，补齐此前4项领星已上传技能的导航。亚马逊目录由36项索引修正为40项既有入口，再增加22项，当前62项；全库正式索引737项。没有删除、合并既有Skill，没有重新下载缺包或全局安装。

## 阅读与来源

- 已逐项阅读22包的SKILL/README，并核对关键计算、输入输出、依赖和脚本调用。
- 20项在合集有文章URL：19项正文已读，曝光份额文章已被发布者删除，未获取正文；2项只有包内介绍。
- SQP PACK.json另列一篇8月2日补充简文，已读；后续补齐Reddit→A+下篇，当前共22个链接、21篇可读正文。[上下篇整合记录](apollo-aplus-articles-20261124.md)。
- ABA抢排名判断/apollo-skill-organic-rank-v1缺少本地ZIP，未导入。
- 原ZIP哈希、包目录/调用名映射和排除文件见[来源索引](apollo-source-index-20261124.json)。每项文章理解笔记见[逐项导航](../skills/amazon-ecommerce/APOLLO-GUIDE.md)。

## 交付版本

保留作者代码/规则/许可及原入口存档，重写本库发现描述和实际使用边界，支持的license/metadata保留，title/version/platforms等移入metadata。Prompts原通用名apollo-skill改为apollo-prompts-report；其他目录按原声明name规范，映射可核对。

原包自用/勿分发说明未移除。同步前API确认目标仓库private=true，沿用用户指定私人备份范围。没有上传公众号全文、Reddit真实讨论原语料、案例历史图表或客户业务表；示例仅用可确认的合成输入与生成器。

## 窄范围修复

- Notebook补缺失import os，仍只声明日聚合片段，不补造完整PD管线。
- Reddit run.py加入--data本地数据入口，demo改4帖/10评合成fixture，移除原语料和绑定原语料的自检。
- 意图拆分测试的/tmp改系统临时目录，算法不变。
- 曝光份额默认输出改当前目录out，--check不写桌面；完整分析强制预检；缺日期/站点显示未知；空组不做卡方，显著性措辞改观察性差异。
- 竞品库补明requirements。

## 校验与限制

使用隔离工作副本、合成输入；Python sockets禁用，清除测试子进程中的API key/token变量，未调用真实Amazon/Reddit/JEV或修改广告。全部22项入口元数据、主入口链接、Python AST和JSON可解析；元数据静态通过不证明业务判断正确。

| Skill | 校验范围 |
|---|---|
| apollo-skill-a9-conversion | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-aba-wordlist | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-aba-attr-accel | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-aba-peak-pick | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-ai-bid-algorithm | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-listing-jev-audit-v1 | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-related-traffic | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-listing-title | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-reddit-aplus-v1 | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-reddit-demand | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-sqp-analysis | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-adreview-auto | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-pd-review | 部分Notebook日聚合合成数据验证；完整大促管线缺失 |
| apollo-campaign-count | 离线作者自检/合成样例试跑；未做真实业务验收 |
| amazon-ad-account-structure | 离线作者自检/合成样例试跑；未做真实业务验收 |
| amazon-report-diagnosis | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-prompts-report | 离线作者自检/合成样例试跑；未做真实业务验收 |
| search-term-intent-split | 离线作者自检/合成样例试跑；未做真实业务验收 |
| sp-impression-share-report | 离线作者自检/合成样例试跑；未做真实业务验收 |
| apollo-skill-competitor-lib | CLI与合成HTML解析验证；未验证真实采集/JEV |
| apollo-skill-bid-3step | 离线作者自检/合成样例试跑；未做真实业务验收 |
| amazon-conversion-path-budget | 离线作者自检/合成样例试跑；未做真实业务验收 |

作者检查：ABA词库26/26、属性18/18（先生成周文件再复查）、旺季108/108、AI调价11项、账户结构29项；报表诊断、意图拆分和Prompts自检通过。其余使用合成demo/字段汇总检查。首次3个路径/输入问题已保留失败记录，并在修复或纠正输入后通过；转化路径最终使用原生Purchases列断言销售600/购买20。竞品仅帮助和合成解析；PD仅日聚合片段。

[机器可读验证记录](apollo-validation-20261124.json)。未做实际JEV语义评估、在线抓取、真实报表全格式适配、公众号/飞书发布、生成图片视觉验收或广告效果测试。

已知业务边界：SQP同名指标公式与文章不同；bid公式是CPC承受力；未知关联位不能当未占；R5位置靠后规则未实现；标题/图片/属性数不是已核实官方统一政策；部分脚本将缺失数字按0，使用前必须验证字段完整；曝光份额小样本/零分母/分位分箱仍需复核，完整试跑成功不保证所有输入均可处理。

广告原代码未接入本库统一CPA引擎。动作字段统一视为草稿，先读用户已确认的决策规则，再处理归因、累计预算、核心保护和逐词否定范围。不能直接按旧固定金额/点击门槛执行。

## 导航一致性

README、USE-CASES、catalog.zh-CN.json、INDEX、manifest与用途CSV同步添加本次入口；category中每项有且仅有一个主分类。catalog补齐已存在文件包记录时，不把其他尚未正式收录的包升级成正式入口。旧日期的报告/计数保留为历史，不重写其结论。

# AI Skills Library

- **[亚马逊运营统一知识库：知识、方法卡、Skill按任务查询](knowledge/amazon-operations/README.md)**


先前导入记录（本轮维护合并见文末）：[8个Zach作者原版Skill安装与验证](reports/zach-original-skills-20261113.md)。公众号提炼的[11项知识资料](reports/zach-cangjie-20261113.md)移入knowledge/，不计为Skill。

面向个人亚马逊业务与相关工作的私有技能库。当前已收录入口 **679 项**，保留电商、办公、设计、数据分析及通用开发。

## 从这里开始

- [阿波罗22个来源包：功能、文章与实现差异](skills/amazon-ecommerce/APOLLO-GUIDE.md) · [导入校验](reports/apollo-import-20261124.md)
- [Reddit→A+上下篇整合：问题、视觉、模块与验收](skills/amazon-ecommerce/apollo-skill-reddit-aplus-v1/references/article-notes.md)
- [作者原版Skill：8项安装、功能与验证情况](reports/zach-original-skills-20261113.md)
- [公众号知识库：11项方法参考](knowledge/README.md)
- [Hanna课程知识精华](knowledge/hanna/README.md) · [GBrain知识检索与核验记录](knowledge/gbrain/README.md)

- [亚马逊技能任务导航：57项功能与调用示例](skills/amazon-ecommerce/README.md)
- [已收录Skill目录](INDEX.md)
- [中文领域和工具用途](reports/domain-guide-zh.md)
- [用途清单CSV（此前快照）](reports/domain-catalog.csv)
- [机器可读收录索引](curated/manifest.json)
- [本轮清理记录](reports/specialized-purge.md)

## 新增亚马逊广告运营技能（2026-11-13）

新增 [Hanna总入口](skills/amazon-ecommerce/hanna-amazon-ads/SKILL.md)及六个独立技能，均归入 `skills/amazon-ecommerce/`。包含15张能力卡、离线测算与动作模板；[来源、测试范围和使用边界](reports/hanna-amazon-ads-2026-11-13.md)。

## 此前清理结果

从774项中新增清理67项专用工具：macOS/iOS开发、Expo/Android测试、游戏开发、NVIDIA专用计算与仿真、嵌入式设备、CircleCI/Temporal专用工作流及Figma的SwiftUI交付。

同时删除上一轮275项的原始归档及不同版本，以及此前排除的测试/示例包；当前分支共删除385个文件包、3,410个文件，不再只隐藏索引。保留的知识库与产品设计同名实现不受影响，8处旧归档链接已修正。

当前正式入口数量以 [manifest](curated/manifest.json) 为准；不同版本与保留文件包在 catalog.json 单独统计，不能当作已安装数量。

## 使用条件

技能是AI工作流程说明，不等于已安装对应软件或接口。部分技能需要原插件、CLI、账号、连接器和数据。静态验证不能代替实际任务验证。

## 删除与历史

本机指定源目录移入Windows回收站；仓库文件通过常规提交删除并同步GitHub当前分支。**旧Git提交历史没有重写**，历史提交与回收站仍可恢复。此前保留全部原始归档的策略已经被用户本轮确认覆盖。

上一轮财富规划技能留下的一处受Windows ACL保护的`.git`历史目录仍在本机，技能入口和工作文件已移除；详细限制见清理记录。

## 来源与许可

来源为个人技能、项目和第三方插件。保留包的来源记录在catalog.json；发现的许可证位于各包的_attribution/。上游许可和使用限制继续有效，本库默认私有。

## Rufus专用流程清理（2026-11-13）

按用户当前以Alexa for Shopping为主的用法，删除5个Rufus专用技能文件包及已收录入口，当时亚马逊收录技能由40项调整为35项。本次另新增7个Zach原版，现为42项；11项公众号资料已移入知识库。保留通用AI购物审计与其他业务技能。[删除范围与核验说明](reports/rufus-skill-retirement-2026-11-13.md)。

本轮另合并5项亚马逊重复入口并恢复两套运行资源。合并后亚马逊Skill34项、全库已收录709项、物理包1,282个；11项公众号知识保持单列。[本轮说明](reports/amazon-skill-consolidation-2026-11-13.md)。

本轮三组亚马逊Skill合并后，当前亚马逊34项、全库709个正式入口、1,282个物理包；Bundle两项保持独立。搜索词采用用户确认的统一CPA预算和逐词证据规则。[合并与验证](reports/amazon-skill-consolidation-round2-2026-11-13.md)。

## 产品开发能力完善（2026-11-18）

新增[产品经济性与首批投资测算](skills/amazon-ecommerce/amazon-product-economics/SKILL.md)、[产品规格、供应商打样与验收](skills/amazon-ecommerce/amazon-product-sample-validation/SKILL.md)，当前亚马逊入口36项、全库711项。保留五套VOC分工，直接复用任一有效证据，不设voc-product-strategist为必经步骤；同时修正竞品报告固定结论与财务口径。[改动与验证范围](reports/product-development-upgrade-20261118.md)。

## 公众号知识更新（2026-11-24）

[Apollo_Melody 三篇运营问答：竞品防守、广告与自然排名、老品恢复](knowledge/apollo-wechat/README.md)。方法、局限与GBrain检索记录见入口；知识资料不增加Skill数量。

## 公众号知识更新（2026-11-24 第二批）

[Apollo七篇：生命周期、否词、广告位、预算及新品诊断](knowledge/apollo-wechat/batches/20261124-batch2/README.md)。按本次输入顺序蒸馏，知识资料不增加Skill数量。


## 2026-11-24 知识统一与旧方法移除

[亚马逊运营统一知识库](knowledge/amazon-operations/README.md)：按经营任务搜索核心卡、知识资料与Skill，来源与验证状态分别保留。按用户要求移除四组53个旧书籍方法，[逐项名称和用途](reports/book-method-retirement-20261124.md)。当前正式入口679项；文件包1,263个。旧文中的阶段数量属于历史记录。

# 亚马逊运营Skill：按任务找入口

当前 **36 项：8 类运营业务＋1 类流程工具**。先找你要完成的任务，再看对应技能需要的资料和交付物。分类不改变技能ID、调用方式或安装路径。

[逐项功能、输入输出与调用示例](USE-CASES.md) · [相似技能怎么选](USE-CASES.md#compare) · [机器可读目录](catalog.zh-CN.json)

## 按业务任务分类

| 分类 | 数量 | 什么时候打开 |
|---|---:|---|
| [选品与产品开发](#selection) | 7 | 决定做什么产品、怎么切入，以及哪些功能值得开发。 |
| [评论分析与买家洞察](#voc) | 4 | 翻译和统计评论、追踪痛点，或把证据转成内容方案。 |
| [关键词资产与搜索数据](#search) | 3 | 维护关键词资产，分别分析BA热门搜索词和SQP品牌搜索漏斗。 |
| [Listing制作、审计与本地化](#listing) | 4 | 从零规划内容、优化现有页面、检查问答和搜索意图，或跨市场改写。 |
| [广告投放与优化](#ads) | 8 | 按广告运营环节选入口，区分报表处理、成本诊断、测试与扩量。 |
| [商品图片、Bundle与站外内容](#creative) | 3 | 将确定的产品与卖点制作成组合主图、组套文案、视频或达人素材。 |
| [经营计划、库存与合规](#planning) | 4 | 安排业绩和活动、比较库存清退方案，并梳理跨境准入与履约风险。 |
| [页面巡检与转化排名预警](#monitoring) | 2 | 检查页面现在是否正常、与过去有何变化，或回测转化与自然排名风险。 |
| [运营流程沉淀工具](#tooling) | 1 | 把已经明确的工作流程编成可复用Skill。 |

## 常见任务快速选择

| 你现在要做什么 | 直接入口 |
|---|---|
| 还没选定产品，先筛方向 | [doubao-product-selection](<doubao-product-selection/SKILL.md>) |
| 已有方向，用Sorftime做市场进入评估 | [zach-product-research](<zach-product-research/SKILL.md>) |
| 把评论逐条打标并做Excel统计 | [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) |
| 从零制作完整Listing内容 | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) |
| 改已有页面或只改标题 | [listing-optimizer](<listing-optimizer/SKILL.md>) |
| 检查页面问答证据与搜索意图 | [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) |
| 分析广告搜索词、否词与测试止损 | [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) |
| 先查ACoS升高的原因 | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) |
| 检查前台购物车、卖家、配送或页面变化 | [amazon-listing-monitor](<amazon-listing-monitor/SKILL.md>) |
| 制定月度销量与广告预算计划 | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) |

BA热门搜索词、SQP品牌搜索漏斗和广告搜索词是三种报表；[先按数据类型选入口](USE-CASES.md#compare)。

<a id="selection"></a>

## 选品与产品开发（7项）

决定做什么产品、怎么切入，以及哪些功能值得开发。

### 方向初筛

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [选品与品类机会筛选](USE-CASES.md#doubao-product-selection) | 还没有确定品类，先比较多个生意方向。 | [doubao-product-selection](<doubao-product-selection/SKILL.md>) | 3–5个候选品类、五维评分、切入建议与风险。 |

### 市场与竞品调研

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [Sorftime市场调研与选品评估](USE-CASES.md#zach-product-research) | 已经选定方向，需要用Sorftime判断市场是否值得进入。 | [zach-product-research](<zach-product-research/SKILL.md>) | 市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。 |
| [竞品调研与对比报告](USE-CASES.md#competitive-analysis) | 已有竞品Excel，想横向比较竞争格局和机会。 | [competitive-analysis](<competitive-analysis/SKILL.md>) | HTML与Excel竞品报告。 |

### 需求验证与产品定义

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [新功能需求验证：评论、搜索与社区](USE-CASES.md#zach-feature-demand-validator) | 想加某个功能，需要先确认消费者是否真的在意。 | [zach-feature-demand-validator](<zach-feature-demand-validator/SKILL.md>) | 需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。 |
| [从评论到产品定位与组套开发](USE-CASES.md#voc-product-strategist) | 有评论证据，想决定产品定位、SKU或组套结构。 | [voc-product-strategist](<voc-product-strategist/SKILL.md>) | 评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。 |

### 经济性、供应商与样品验证

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| 产品经济性与首批投资测算 | 需要算清利润、广告承受力和首批现金占用。 | [amazon-product-economics](amazon-product-economics/SKILL.md) | 三情景JSON/CSV、目标CPA、允许CPC、现金支付节点及缺失项。 |
| 产品规格、供应商打样与验收 | 已有产品方向，需要规格、报价对比、任务测试和小批量评审。 | [amazon-product-sample-validation](amazon-product-sample-validation/SKILL.md) | 规格/BOM、报价对比、样品测试记录、整改及验收条件。 |

这两项直接接收任一现有VOC的有效产物，不要求先经过 `voc-product-strategist`。飞书取证、逐条统计、任务失败洞察、内容方案和定位/SKU决策按任务选择，已有结果优先复用。[交接字段与五套VOC分工](amazon-product-economics/references/project-handoff.md)。

<a id="voc"></a>

## 评论分析与买家洞察（4项）

翻译和统计评论、追踪痛点，或把证据转成内容方案。

### 评论取证与统计

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [飞书竞品评论与痛点溯源](USE-CASES.md#amazon-voc-analysis) | 评论存在飞书，需要追溯具体痛点和对应ASIN。 | [amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>) | 可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。 |
| [评论逐条打标与Excel统计](USE-CASES.md#voc-comment-analysis) | 需要每条评论的翻译、标签和可核对的Excel统计。 | [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) | VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。 |

### 深度洞察与运营方案

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [任务失败与买前疑虑洞察（Beta）](USE-CASES.md#voc-insight) | 想理解买家任务为什么失败，以及买前有哪些疑虑。 | [voc-insight](<voc-insight/SKILL.md>) | 分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。 |
| [VOC到Listing、图片与A+完整方案](USE-CASES.md#review-analyzer-v3) | 需要把评论洞察进一步落成Listing、图片和A+方案。 | [review-analyzer-v3](<review-analyzer-v3/SKILL.md>) | 按资料与任务生成VOC交互HTML、证据台账、动作建议、图片/A+策略及Listing方案；不强制固定章节数。 |

<a id="search"></a>

## 关键词资产与搜索数据（3项）

维护关键词资产，分别分析BA热门搜索词和SQP品牌搜索漏斗。

### 产品线词库

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [产品线关键词资产库](USE-CASES.md#keyword-asset-library) | 多个ASIN需要共用词库、分工词群并找覆盖缺口。 | [keyword-asset-library](<keyword-asset-library/SKILL.md>) | 13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。 |

### 搜索报表

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [BA热门搜索词与ASIN份额分析](USE-CASES.md#zach-search-term-analyzer) | 手里是BA Top Search Terms，想看热词市场和点击/购买份额。 | [zach-search-term-analyzer](<zach-search-term-analyzer/SKILL.md>) | 场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。 |
| [SQP品牌搜索表现周报](USE-CASES.md#sqp-brand-analysis) | 手里是SQP，想看品牌搜索漏斗和周变化。 | [sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>) | Markdown报告、分析CSV和趋势PNG。 |

<a id="ai-shopping"></a>
<a id="listing"></a>

## Listing制作、审计与本地化（4项）

从零规划内容、优化现有页面、检查问答和搜索意图，或跨市场改写。

### 生成与优化

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [从关键词到完整上架内容包](USE-CASES.md#amazon-listing-generator) | 新产品需要从关键词和属性规划完整上架内容。 | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) | 标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。 |
| [已有Listing诊断与重写](USE-CASES.md#listing-optimizer) | 已有Listing需要诊断重写，或只改标题。 | [listing-optimizer](<listing-optimizer/SKILL.md>) | 英文优化文案、中文逐模块诊断和HTML汇总。 |

### 内容审计与本地化

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [Listing问答证据与搜索意图审计](USE-CASES.md#amazon-ai-listing-auditor) | 想查页面是否回答买家问题、覆盖购买意图并有事实支撑。 | [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) | 证据台账、搜索路径、FAQ缺口、页面模块修改及优先级；按需改文案。 |
| [多平台Listing本地化与商品诊断](USE-CASES.md#doubao-listing-localization) | 要把商品内容改写到另一语言、站点或平台。 | [doubao-listing-localization](<doubao-listing-localization/SKILL.md>) | 本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。 |

<a id="ads"></a>

## 广告投放与优化（8项）

按广告运营环节选入口，区分报表处理、成本诊断、测试与扩量。

### 综合诊断总入口

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [Hanna广告运营总入口](USE-CASES.md#hanna-amazon-ads) | 广告问题涉及多个环节，还不确定先查哪里。 | [hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>) | 诊断路径、测算、实验方案和带适用条件的动作清单。 |

### 选词与新品测试

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [广告词库与词根测试池](USE-CASES.md#hanna-keyword-research) | 要建立或扩充广告词库，安排受控词根测试。 | [hanna-keyword-research](<hanna-keyword-research/SKILL.md>) | 去重分层词库、词根表现与测试候选队列。 |
| [新品广告架构与测试节奏](USE-CASES.md#hanna-new-product-launch) | 新品或订单不稳定，需要首轮投放结构和测试节奏。 | [hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>) | 首轮广告结构、预算情景、测试安排与进度检查点。 |

### 报表与成本诊断

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [广告搜索词分析、否词与测试止损](USE-CASES.md#zach-search-term-report-analyzer) | 已有SP/SB/SD搜索词报告，要筛否词、否ASIN和暂停测试候选。 | [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) | 六类报告、否词/否ASIN候选、独立暂停清单、预算与证据明细。 |
| [ACoS升高与花费无单诊断](USE-CASES.md#hanna-acos-diagnosis) | ACoS升高或花费无单，先判断是CPC、CVR、客单价还是流量结构问题。 | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) | 原因拆解、需补证据、核心保护和优先级动作。 |

### 迁移与扩量

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [探索流量转入精细投放](USE-CASES.md#hanna-res-per-migration) | 探索里已有真实赢家，要迁入精细管理并检查源否定。 | [hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>) | 迁移候选、验证步骤、源否定审核及回滚条件。 |
| [稳定老品广告拓量](USE-CASES.md#hanna-growth-plan) | 老品已有稳定贡献，想在保护核心订单的前提下增加流量。 | [hanna-growth-plan](<hanna-growth-plan/SKILL.md>) | 核心保护、探索预算边界、流量扩展与复测计划。 |

### 异常处置

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [断货、促销与转化突变排查](USE-CASES.md#hanna-scenario-triage) | 断货、大促、竞品促销或转化突变，需要先分支排查再处置。 | [hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>) | 异常分支判断、停损安排、恢复条件与复测计划。 |

<a id="bundle"></a>
<a id="creative"></a>

## 商品图片、Bundle与站外内容（3项）

将确定的产品与卖点制作成组合主图、组套文案、视频或达人素材。

### Bundle图片与图文流程

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [白底产品图拼成Bundle主图](USE-CASES.md#amazon-bundle-image-composer) | 已有产品照片，只需要本地拼成真实白底组套图。 | [amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>) | 2000×2000白底JPG组合主图。 |
| [飞书驱动的Bundle图文流程](USE-CASES.md#amazon-bundle-automation) | 组套记录在飞书，希望串联资料、图片与文案流程。 | [amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>) | Bundle主图、标题、Item Highlights、五点与飞书字段更新。 |

### 站外内容制作

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [跨境短视频与达人内容运营](USE-CASES.md#doubao-cross-border-growth-content) | 要做短视频、达人Brief、UGC或多语言内容测试。 | [doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>) | 脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。 |

<a id="support"></a>
<a id="planning"></a>

## 经营计划、库存与合规（4项）

安排业绩和活动、比较库存清退方案，并梳理跨境准入与履约风险。

### 目标与活动计划

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [月度业绩与广告预算计划表](USE-CASES.md#artifact-template-amazon-performance-plan) | 要把月度目标拆成父子体销量、广告预算和阶段计划。 | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) | 可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。 |
| [电商活动完整策划方案](USE-CASES.md#doubao-ecommerce-proposal) | 要围绕大促或节点制作完整活动执行方案。 | [doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>) | 包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。 |

### 库存与跨境风险

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [日本/美国逐SKU清货与弃置测算](USE-CASES.md#amazon-clearance-jp-us) | 要比较清货、增投和弃置，确定逐SKU处理方案。 | [amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>) | 逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。 |
| [跨境合规、税务与物流风险梳理](USE-CASES.md#doubao-ecommerce-compliance-tax-logistics) | 要梳理商品准入、标签、税务、知识产权或清关物流风险。 | [doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>) | 风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。 |

<a id="monitoring"></a>

## 页面巡检与转化排名预警（2项）

检查页面现在是否正常、与过去有何变化，或回测转化与自然排名风险。

### 前台页面状态与变化

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [页面即时巡检与持续变化比较](USE-CASES.md#amazon-listing-monitor) | 要查当前购物车、卖家和配送，或持续比较页面变化。 | [amazon-listing-monitor](<amazon-listing-monitor/SKILL.md>) | 巡检报告、当前可见状态、基线与变化JSON、采集和身份异常。 |

### 转化与自然排名预警

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [业务CVR与SIF自然排名预警](USE-CASES.md#zach-sif-cvr-threshold-analyzer) | 有业务日报和SIF排名缓存，要回测站外放量期间的转化预警。 | [zach-sif-cvr-threshold-analyzer](<zach-sif-cvr-threshold-analyzer/SKILL.md>) | 候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。 |

<a id="tooling"></a>

## 运营流程沉淀工具（1项）

把已经明确的工作流程编成可复用Skill。

### Skill编写与迭代

| 中文用途 | 什么时候用 | Skill入口 | 主要交付 |
|---|---|---|---|
| [把运营流程做成可调用Skill](USE-CASES.md#zach-seller-skill-creator) | 某个重复流程已明确，想把它做成以后可调用的Skill。 | [zach-seller-skill-creator](<zach-seller-skill-creator/SKILL.md>) | Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。 |

## 合并、来源与维护

| 旧入口 | 当前入口 |
|---|---|
| negative-keyword-optimizer | zach-search-term-report-analyzer |
| amazon-listing-intent-auditor | amazon-ai-listing-auditor |
| zach-listing-health-checker | amazon-listing-monitor |

[本轮分类说明](../../reports/amazon-skill-classification-2026-11-13.md) · [合并规则与验证](../../reports/amazon-skill-consolidation-round2-2026-11-13.md)

Hanna、Zach和既有项目保留来源归属；它们不是主分类。11项公众号资料仍在知识库，未计入34项。Skill创建器单列为流程工具，不再混入站外内容或活动素材。

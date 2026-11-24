# 亚马逊运营Skill：按任务找入口

当前 **57 项：8类运营业务＋1类流程工具**。每项列出中文功能、所需资料、交付与边界。原有五项已并入主入口，可按下表查找。

[逐项功能卡](USE-CASES.md) · [阿波罗22项与文章对照](APOLLO-GUIDE.md) · [机器目录](catalog.zh-CN.json) · [导入与验证报告](../../reports/apollo-import-20261124.md)

本次收录22项阿波罗维护版；19项有可读介绍文章（含Reddit上下篇，SQP另有1篇补充简文），1项文章已删除，2项以包内说明为准。缺少本地包“ABA抢排名判断”，未补下载。新收录不等于全局安装或真实业务验收。

| 想做什么 | 从哪里开始 | 保留的资源 |
|---|---|---|
| 修改 Listing 标题 | Codex 项目「listing优化」 | 如需按规则比较多版标题，可选用[标题候选脚本](listing-optimizer/references/title-candidates/usage.md) |
| 检查页面承接了哪些搜索意图 | [amazon-ai-listing-auditor](amazon-ai-listing-auditor/SKILL.md) | [脚本与使用说明](amazon-ai-listing-auditor/references/a9-intent-check/usage.md) |
| 估算新品首轮开几个广告活动 | [hanna-new-product-launch](hanna-new-product-launch/SKILL.md) | [脚本与使用说明](hanna-new-product-launch/references/campaign-count/usage.md) |
| 区分搜索词中的购买和浏览意图 | [zach-search-term-report-analyzer](zach-search-term-report-analyzer/SKILL.md) | [脚本与使用说明](zach-search-term-report-analyzer/references/search-intent/usage.md) |
| 复盘 Prime Day 前后表现 | [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md) | [Notebook 与复盘说明](apollo-skill-adreview-auto/references/prime-day/usage.md) |

| 分类 | 数量 | 用途 |
|---|---:|---|
| [选品与产品开发](#selection) | 9 | 决定做什么产品、怎么切入，以及哪些功能值得开发。 |
| [评论分析与买家洞察](#voc) | 5 | 翻译和统计评论、追踪痛点，或把证据转成内容方案。 |
| [关键词资产与搜索数据](#search) | 6 | 维护关键词资产，分别分析BA热门搜索词和SQP品牌搜索漏斗。 |
| [Listing制作、审计与本地化](#listing) | 6 | 从零规划内容、优化现有页面、检查问答和搜索意图，或跨市场改写。 |
| [广告投放与优化](#ads) | 20 | 按广告运营环节选入口，区分报表处理、成本诊断、测试与扩量。 |
| [商品图片、Bundle与站外内容](#creative) | 4 | 将确定的产品与卖点制作成组合主图、组套文案、视频或达人素材。 |
| [经营计划、库存与合规](#planning) | 4 | 安排业绩和活动、比较库存清退方案，并梳理跨境准入与履约风险。 |
| [页面巡检与转化排名预警](#monitoring) | 2 | 检查页面现在是否正常、与过去有何变化，或回测转化与自然排名风险。 |
| [运营流程沉淀工具](#tooling) | 1 | 把已经明确的工作流程编成可复用Skill。 |

<a id="selection"></a>

## 选品与产品开发（9项）

决定做什么产品、怎么切入，以及哪些功能值得开发。

### 方向初筛

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [选品与品类机会筛选](USE-CASES.md#doubao-product-selection) · [doubao-product-selection](doubao-product-selection/SKILL.md) | 预算、目标平台、货源优势、经验与品类偏好。 | 3–5个候选品类、五维评分、切入建议与风险。 |

### 市场与竞品调研

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Sorftime市场调研与选品评估](USE-CASES.md#zach-product-research) · [zach-product-research](zach-product-research/SKILL.md) | 品类关键词、目标站点、预算与成本假设；Sorftime账号及MCP接口。 | 市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。 |
| [竞品调研与对比报告](USE-CASES.md#competitive-analysis) · [competitive-analysis](competitive-analysis/SKILL.md) | 竞品Excel、产品关键词；评论Excel可选，关键词接口按环境接入。 | HTML与Excel竞品报告。 |

### 需求验证与产品定义

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [新功能需求验证：评论、搜索与社区](USE-CASES.md#zach-feature-demand-validator) · [zach-feature-demand-validator](zach-feature-demand-validator/SKILL.md) | 品类或ASIN、待验证功能、站点；Sorftime数据或可追溯评论证据包及公开搜索资料。 | 需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。 |
| [从评论到产品定位与组套开发](USE-CASES.md#voc-product-strategist) · [voc-product-strategist](voc-product-strategist/SKILL.md) | 任一现有VOC的有效证据、产品任务与范围；原始评论预处理为可选外部项目。 | 评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。 |

### 经济性与首批投资

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [产品经济性与首批投资测算](USE-CASES.md#amazon-product-economics) · [amazon-product-economics](amazon-product-economics/SKILL.md) | 站点、币种、成交收入、逐项成本、广告CVR、报价、MOQ、交期与首批数量；未知单列。 | 三情景经济测算JSON/CSV、现金支付节点、缺口和投资条件。 |

### 供应商与样品验证

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [产品规格、供应商打样与验收](USE-CASES.md#amazon-product-sample-validation) · [amazon-product-sample-validation](amazon-product-sample-validation/SKILL.md) | 产品定义与证据锚点、规格版本、BOM、报价、任务测试协议和实测记录。 | 规格/BOM、报价对比、样品验收JSON/CSV、整改记录与小批量验收条件。 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [ABA季节品方向与机会筛选](USE-CASES.md#apollo-skill-aba-peak-pick) · [apollo-skill-aba-peak-pick](apollo-skill-aba-peak-pick/SKILL.md) | 连续ABA周报、节日规则包与方向词 | 产品实体聚类、周节奏、半衰期、尾周与机会报告MD/XLSX/JSON |
| [ASIN与搜索结果竞品库采集](USE-CASES.md#apollo-skill-competitor-lib) · [apollo-skill-competitor-lib](apollo-skill-competitor-lib/SKILL.md) | 自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分） | 保留来源与位次频次的去重竞品库、语义评分分类、Excel |

<a id="voc"></a>

## 评论分析与买家洞察（5项）

翻译和统计评论、追踪痛点，或把证据转成内容方案。

### 评论取证与统计

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [飞书竞品评论与痛点溯源](USE-CASES.md#amazon-voc-analysis) · [amazon-voc-analysis](amazon-voc-analysis/SKILL.md) | 飞书/Lark多维表格评论库、ASIN与品牌归属；需要对应访问能力。 | 可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。 |
| [评论逐条打标与Excel统计](USE-CASES.md#voc-comment-analysis) · [voc-comment-analysis](voc-comment-analysis/SKILL.md) | 评论表、ASIN及自家/竞品区分；Listing功能对比需Listing数据，缺失时明确标记。 | VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。 |

### 深度洞察与运营方案

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [任务失败与买前疑虑洞察（Beta）](USE-CASES.md#voc-insight) · [voc-insight](voc-insight/SKILL.md) | 评论、问答、图片评论、Listing证据；也可提供待验证任务链或产品假设。 | 分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。 |
| [VOC到Listing、图片与A+完整方案](USE-CASES.md#review-analyzer-v3) · [review-analyzer-v3](review-analyzer-v3/SKILL.md) | 评论库与目标产品范围；完整方案还需竞品Listing、图片、A+、问答等资料及相应接口。 | 按资料与任务生成VOC交互HTML、证据台账、动作建议、图片/A+策略及Listing方案；不强制固定章节数。 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Reddit品类讨论采集与统计](USE-CASES.md#apollo-skill-reddit-demand) · [apollo-skill-reddit-demand](apollo-skill-reddit-demand/SKILL.md) | 品类词与社区列表，或已有本地讨论JSON | 社区/评论长尾/词频统计、5张图和数据报告 |

<a id="search"></a>

## 关键词资产与搜索数据（6项）

维护关键词资产，分别分析BA热门搜索词和SQP品牌搜索漏斗。

### 产品线词库

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [产品线关键词资产库](USE-CASES.md#keyword-asset-library) · [keyword-asset-library](keyword-asset-library/SKILL.md) | 产品表、Listing表、广告推广商品报告、搜索词报告及SellerSprite MCP。 | 13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。 |

### 搜索报表

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [BA热门搜索词与ASIN份额分析](USE-CASES.md#zach-search-term-analyzer) · [zach-search-term-analyzer](zach-search-term-analyzer/SKILL.md) | Brand Analytics Top Search Terms原始CSV、自家ASIN；可选品类词表与阈值。 | 场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。 |
| [SQP品牌搜索表现周报](USE-CASES.md#sqp-brand-analysis) · [sqp-brand-analysis](sqp-brand-analysis/SKILL.md) | Amazon SQP周CSV；至少两周才可做周环比，运行脚本需pandas和matplotlib。 | Markdown报告、分析CSV和趋势PNG。 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [ABA反查ASIN建立相关词库](USE-CASES.md#apollo-skill-aba-wordlist) · [apollo-skill-aba-wordlist](apollo-skill-aba-wordlist/SKILL.md) | ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON | 最近/最佳排名、命中ASIN、相关性与分类Excel |
| [ABA属性词广度与旺季节奏](USE-CASES.md#apollo-skill-aba-attr-accel) · [apollo-skill-aba-attr-accel](apollo-skill-aba-attr-accel/SKILL.md) | 连续ABA周报、品类词、属性词根规则JSON | 种子ASIN、关联词、属性周矩阵、一阶差分与节奏报告 |
| [SQP核心词、份额与周漏斗](USE-CASES.md#apollo-skill-sqp-analysis) · [apollo-skill-sqp-analysis](apollo-skill-sqp-analysis/SKILL.md) | 已整理week/search_query及大盘/品牌各漏斗计数的CSV | 核心/机会/失守/进出列清单、Top5和漏斗Markdown |

<a id="listing"></a>

## Listing制作、审计与本地化（6项）

从零规划内容、优化现有页面、检查问答和搜索意图，或跨市场改写。

### 生成与优化

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [从关键词到完整上架内容包](USE-CASES.md#amazon-listing-generator) · [amazon-listing-generator](amazon-listing-generator/SKILL.md) | 关键词/ASIN、真实产品规格与市场资料；完整流程依赖项目资源和相关数据接口。 | 标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。 |
| [已有Listing诊断与重写](USE-CASES.md#listing-optimizer) · [listing-optimizer](listing-optimizer/SKILL.md) | 已有Listing文本/链接/ASIN，产品事实与目标关键词；竞品数据按需补充。 | 英文优化文案、中文逐模块诊断和HTML汇总。 |

### 内容审计与本地化

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Listing问答证据与搜索意图审计](USE-CASES.md#amazon-ai-listing-auditor) · [amazon-ai-listing-auditor](amazon-ai-listing-auditor/SKILL.md) | 站点、ASIN/URL、页面文字/截图与真实规格，可选评论、Q&A和搜索词。 | 证据台账、搜索路径、FAQ缺口、页面模块修改及优先级；按需改文案。 |
| [多平台Listing本地化与商品诊断](USE-CASES.md#doubao-listing-localization) · [doubao-listing-localization](doubao-listing-localization/SKILL.md) | 目标国家/语言/平台、产品事实、原页面或供应商资料；诊断需Seller Center等可用证据。 | 本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Listing规则与JEV语义审核](USE-CASES.md#apollo-skill-listing-jev-audit-v1) · [apollo-skill-listing-jev-audit-v1](apollo-skill-listing-jev-audit-v1/SKILL.md) | 手工Listing JSON或可访问公开ASIN；在线语义层需JEV | 12项规则读数、语义置信度、修改优先级与审核JSON |
| [Listing关联推荐位与内容缺口](USE-CASES.md#apollo-skill-related-traffic) · [apollo-skill-related-traffic](apollo-skill-related-traffic/SKILL.md) | 产品JSON、人工观测的7类推荐位、广告与品牌设置 | 推荐位状态、三层配置检查、场景人群语义线索和建议 |

<a id="ads"></a>

## 广告投放与优化（20项）

按广告运营环节选入口，区分报表处理、成本诊断、测试与扩量。

### 综合诊断总入口

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Hanna广告运营总入口](USE-CASES.md#hanna-amazon-ads) · [hanna-amazon-ads](hanna-amazon-ads/SKILL.md) | 业务目标、商品阶段、站点、利润与广告/销售报表，按任务提供。 | 诊断路径、测算、实验方案和带适用条件的动作清单。 |

### 选词与新品测试

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [广告词库与词根测试池](USE-CASES.md#hanna-keyword-research) · [hanna-keyword-research](hanna-keyword-research/SKILL.md) | 核心词、产品事实、同赛道ASIN、真实关键词/搜索词数据。 | 去重分层词库、词根表现与测试候选队列。 |
| [新品广告架构与测试节奏](USE-CASES.md#hanna-new-product-launch) · [hanna-new-product-launch](hanna-new-product-launch/SKILL.md) | 新品状态、目标订单口径、售价利润、库存，以及可追溯CVR/CPC或明确情景。 | 首轮广告结构、预算情景、测试安排与进度检查点。 |

### 报表与成本诊断

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [广告搜索词分析、否词与测试止损](USE-CASES.md#zach-search-term-report-analyzer) · [zach-search-term-report-analyzer](zach-search-term-report-analyzer/SKILL.md) | 搜索词报表或轻量词/ASIN表；商品事实、品牌/ASIN、站点币种、目标ACoS、客单价/CPA与归因状态。 | 六类报告、否词/否ASIN候选、独立暂停清单、预算与证据明细。 |
| [ACoS升高与花费无单诊断](USE-CASES.md#hanna-acos-diagnosis) · [hanna-acos-diagnosis](hanna-acos-diagnosis/SKILL.md) | 同口径广告报表、价格/利润、归因周期、商品与核心流量背景。 | 原因拆解、需补证据、核心保护和优先级动作。 |

### 迁移与扩量

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [探索流量转入精细投放](USE-CASES.md#hanna-res-per-migration) · [hanna-res-per-migration](hanna-res-per-migration/SKILL.md) | 词级/ASIN级成熟表现、源RES与目标PER结构、归因与预算背景。 | 迁移候选、验证步骤、源否定审核及回滚条件。 |
| [稳定老品广告拓量](USE-CASES.md#hanna-growth-plan) · [hanna-growth-plan](hanna-growth-plan/SKILL.md) | 成熟产品表现、核心贡献、增长目标、利润/库存和可用探索预算。 | 核心保护、探索预算边界、流量扩展与复测计划。 |

### 异常处置

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [断货、促销与转化突变排查](USE-CASES.md#hanna-scenario-triage) · [hanna-scenario-triage](hanna-scenario-triage/SKILL.md) | 异常发生时间、库存/可售、价格促销、页面变化、广告与转化数据。 | 异常分支判断、停损安排、恢复条件与复测计划。 |

### 领星数据与执行

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [领星搜索词与双三词根挖掘](USE-CASES.md#lingxing-search-term-roots) · [lingxing-search-term-roots](lingxing-search-term-roots/SKILL.md) | 60/90天子体完整搜索词报表 | 清洗后的完整词、双/三词根统计和证据词池 |
| [领星关键词覆盖查漏](USE-CASES.md#lingxing-keyword-coverage) · [lingxing-keyword-coverage](lingxing-keyword-coverage/SKILL.md) | 候选词池、已投配置及实际表现 | 逐词已覆盖/漏投/表现复核与补投队列 |
| [领星SP测试分组创建与回查](USE-CASES.md#lingxing-sp-test-launch) · [lingxing-sp-test-launch](lingxing-sp-test-launch/SKILL.md) | 审核词池、实际子体、分组预算、授权与累计上限 | 批次参数、逐项回执、成功ID及配置回查 |
| [领星竞价调整、恢复与复盘](USE-CASES.md#lingxing-bid-review) · [lingxing-bid-review](lingxing-bid-review/SKILL.md) | 当前bid/配置、历史表现与位置、成本目标及授权 | 逐项调整方案、预检、执行回查和前后期复盘 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [多窗口CVR与调价候选测算](USE-CASES.md#apollo-ai-bid-algorithm) · [apollo-ai-bid-algorithm](apollo-ai-bid-algorithm/SKILL.md) | 投放×日CSV，日期/点击/订单/订单客单价price/当前bid及目标ACoS | CVR收缩估计、建议价CSV、参数摘要JSON |
| [搜索词与活动报表快速复盘](USE-CASES.md#apollo-skill-adreview-auto) · [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md) | 同窗口Search Term和Campaign CSV，可选匹配与小时字段 | 战况、词机会、活动/匹配/时段和预算候选Markdown |
| [账户探索承接防守结构透视](USE-CASES.md#amazon-ad-account-structure) · [amazon-ad-account-structure](amazon-ad-account-structure/SKILL.md) | Targeting/Campaign/Bulk CSV或XLSX、品牌词与名称规则 | 三层活动/账户透视、主导层、命名偏离表 |
| [搜索词九规则异常与待办筛查](USE-CASES.md#amazon-report-diagnosis) · [amazon-report-diagnosis](amazon-report-diagnosis/SKILL.md) | 搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数 | 排序待办、全部命中、观察池与缺失规则清单 |
| [Alexa购物Prompts报表分析](USE-CASES.md#apollo-prompts-report) · [apollo-prompts-report](apollo-prompts-report/SKILL.md) | SP Prompts CSV/XLSX，含Prompt details及花费点击销售 | 体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图 |
| [SP搜索词曝光份额体检](USE-CASES.md#sp-impression-share-report) · [sp-impression-share-report](sp-impression-share-report/SKILL.md) | 同站点同窗口SP搜索词曝光份额CSV，含IS/ISR与表现列 | 词级汇总、份额分档、SP广告曝光池估计与竞争位置读数 |
| [ACoS降费分层与调整顺序](USE-CASES.md#apollo-skill-bid-3step) · [apollo-skill-bid-3step](apollo-skill-bid-3step/SKILL.md) | 同层级投放CSV、目标ACoS、稳定订单及贡献约束 | 无单/非核心高ACoS/核心/健康分层及调整影响情景 |
| [转化路径结构与预算假设](USE-CASES.md#amazon-conversion-path-budget) · [amazon-conversion-path-budget](amazon-conversion-path-budget/SKILL.md) | Conversion Path CSV/XLSX，路径级汇总、销售订单与可选新客字段 | 集中度、首触点、首→次转移、触点层、产品参与和候选假设 |

<a id="creative"></a>

## 商品图片、Bundle与站外内容（4项）

将确定的产品与卖点制作成组合主图、组套文案、视频或达人素材。

### Bundle图片与图文流程

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [白底产品图拼成Bundle主图](USE-CASES.md#amazon-bundle-image-composer) · [amazon-bundle-image-composer](amazon-bundle-image-composer/SKILL.md) | 按分组命名规则准备的产品白底图片、布局需求；运行需Python与Pillow。 | 2000×2000白底JPG组合主图。 |
| [飞书驱动的Bundle图文流程](USE-CASES.md#amazon-bundle-automation) · [amazon-bundle-automation](amazon-bundle-automation/SKILL.md) | 配置好的飞书Base与字段、ASIN组、Amazon页面访问及原项目合成脚本。 | Bundle主图、标题、Item Highlights、五点与飞书字段更新。 |

### 站外内容制作

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [跨境短视频与达人内容运营](USE-CASES.md#doubao-cross-border-growth-content) · [doubao-cross-border-growth-content](doubao-cross-border-growth-content/SKILL.md) | 目标市场/渠道、真实规格卖点、可用素材、授权/优惠信息与内容目标。 | 脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。 |

### 阿波罗方法与工具

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [Reddit调研到A+图片方案与验收](USE-CASES.md#apollo-skill-reddit-aplus-v1) · [apollo-skill-reddit-aplus-v1](apollo-skill-reddit-aplus-v1/SKILL.md) | 已采集帖子/评论JSON、产品事实、反证、品牌brief | 问题面与卖点证据、设计令牌、模块任务表、出图提示词、成品验收清单；已有图片可选基础验色；[上下篇整合](apollo-skill-reddit-aplus-v1/references/article-notes.md) |

<a id="planning"></a>

## 经营计划、库存与合规（4项）

安排业绩和活动、比较库存清退方案，并梳理跨境准入与履约风险。

### 目标与活动计划

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [月度业绩与广告预算计划表](USE-CASES.md#artifact-template-amazon-performance-plan) · [artifact-template-amazon-performance-plan](artifact-template-amazon-performance-plan/SKILL.md) | 目标月份、父子体关系、历史销售/广告/利润、库存与计划工作簿或参考模板。 | 可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。 |
| [电商活动完整策划方案](USE-CASES.md#doubao-ecommerce-proposal) · [doubao-ecommerce-proposal](doubao-ecommerce-proposal/SKILL.md) | 平台、品类、活动节点、目标、预算、库存、价格权限、历史资料与品牌素材。 | 包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。 |

### 库存与跨境风险

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [日本/美国逐SKU清货与弃置测算](USE-CASES.md#amazon-clearance-jp-us) · [amazon-clearance-jp-us](amazon-clearance-jp-us/SKILL.md) | JP/US SKU库存、单件包装尺寸重量、采购头程、售价费用、销量与计划截止日。 | 逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。 |
| [跨境合规、税务与物流风险梳理](USE-CASES.md#doubao-ecommerce-compliance-tax-logistics) · [doubao-ecommerce-compliance-tax-logistics](doubao-ecommerce-compliance-tax-logistics/SKILL.md) | 产品事实、目的国、平台、履约方式；发票、装箱单、报价、认证资料按具体任务提供。 | 风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。 |

<a id="monitoring"></a>

## 页面巡检与转化排名预警（2项）

检查页面现在是否正常、与过去有何变化，或回测转化与自然排名风险。

### 前台页面状态与变化

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [页面即时巡检与持续变化比较](USE-CASES.md#amazon-listing-monitor) · [amazon-listing-monitor](amazon-listing-monitor/SKILL.md) | ASIN、站点、可选卖家与关键词；持续比较另需含真实身份/时间/配送上下文的快照。 | 巡检报告、当前可见状态、基线与变化JSON、采集和身份异常。 |

### 转化与自然排名预警

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [业务CVR与SIF自然排名预警](USE-CASES.md#zach-sif-cvr-threshold-analyzer) · [zach-sif-cvr-threshold-analyzer](zach-sif-cvr-threshold-analyzer/SKILL.md) | 单ASIN日级业务报表、SIF日级关键词缓存；核心词、起投日可选。 | 候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。 |

<a id="tooling"></a>

## 运营流程沉淀工具（1项）

把已经明确的工作流程编成可复用Skill。

### Skill编写与迭代

| 中文用途 / Skill | 需要什么 | 交付什么 |
|---|---|---|
| [把运营流程做成可调用Skill](USE-CASES.md#zach-seller-skill-creator) · [zach-seller-skill-creator](zach-seller-skill-creator/SKILL.md) | 重复性运营流程、业务目标、步骤、方法、触发方式、输出要求与样例。 | Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。 |


## 阿波罗与已有技能怎么选

| 任务 | 选择与区别 |
|---|---|
| ABA词库 / 属性节奏 / 旺季选品 | `apollo-skill-aba-wordlist` 反查ASIN捞词；`apollo-skill-aba-attr-accel` 看选定品类的属性周序列；`apollo-skill-aba-peak-pick` 先分产品方向。长期跨ASIN资产仍用 `keyword-asset-library`。 |
| BA热词 / SQP / SP搜索词 / Prompts / IS / 路径 | 分别是市场Top3份额、品牌搜索漏斗、实际付费词、AI购物提问、广告曝光份额、触点路径六种数据；不能替换输入或混算分母。 |
| 两套SQP | `sqp-brand-analysis` 保留既有周报；Apollo版本输出核心/机会/失守/进出列，代码机会比值为品牌购买份额÷曝光份额，和其文章的大盘Purchase Rate÷曝光份额不同。 |
| Reddit需求 / Reddit→A+ | 前者采集和统计讨论；后者读取已有语料加产品事实，生成卖点、视觉令牌及图片方案。后者不含绘图引擎；真实图需另用绘图工具和验收。 |
| 标题生成 / Listing审核 / 意图覆盖 / 关联位 | 日常改标题进入 Codex 项目「listing优化」。需要按阿波罗规则比较候选时，可选用[标题候选脚本](listing-optimizer/references/title-candidates/usage.md)。规则与 JEV 审核用 [apollo-skill-listing-jev-audit-v1](apollo-skill-listing-jev-audit-v1/SKILL.md)。词面意图和页面证据用 [amazon-ai-listing-auditor](amazon-ai-listing-auditor/SKILL.md)。推荐位检查用 [apollo-skill-related-traffic](apollo-skill-related-traffic/SKILL.md)。 |
| 广告综合复盘 / 九规则诊断 / 账户结构 / PD | 综合复盘及 Prime Day 按日汇总参考用 [apollo-skill-adreview-auto](apollo-skill-adreview-auto/SKILL.md)。按待办优先级筛查用 [amazon-report-diagnosis](amazon-report-diagnosis/SKILL.md)。检查花费结构用 [amazon-ad-account-structure](amazon-ad-account-structure/SKILL.md)。 |
| 三步降费 / AI候选价 / 领星执行 | `apollo-skill-bid-3step` 排先调谁，`apollo-ai-bid-algorithm` 算多窗口CVR与候选值，`lingxing-bid-review` 按当前授权预检执行回查。前两项不是可直接导入的改价指令。 |
| 意图分层 / 逐词否定 | 在 [zach-search-term-report-analyzer](zach-search-term-report-analyzer/SKILL.md) 内选买逛分层。标签只提供线索，否定仍需逐词证据与命中范围复核。 |
| 活动数量 / 新品架构 / SP创建 | 用 [hanna-new-product-launch](hanna-new-product-launch/SKILL.md) 估算活动数量并规划首轮测试。需要实际创建和回查时进入 [lingxing-sp-test-launch](lingxing-sp-test-launch/SKILL.md)。 |
| 竞品建库 / 竞品对比 / 市场进入 | Apollo建库提供ASIN/搜索/BSR原料，`competitive-analysis` 读已有表做对比，`zach-product-research` 做完整市场进入评估。 |

22 个阿波罗来源包中，17 项保留独立入口，4 项作为主 Skill 内的工具，1 项作为复盘参考。广告原脚本未接统一策略引擎，动作字段只能作待复核草稿；用户确认的累计CPA规则优先。


来源许可仍适用。原包限制自用的内容仅作本私有仓库个人备份；未上传公众号全文、真实业务报表、Reddit原语料或历史案例成品。


## 统一运营知识入口（2026-11-24）

[按任务统一检索知识、方法卡和Skill](../../knowledge/amazon-operations/README.md)。GBrain路由实体为 `knowledge/amazon-operations`；64张核心卡仍保留原来源实体。用户停用的53个旧书籍方法不再进入默认检索或调用。

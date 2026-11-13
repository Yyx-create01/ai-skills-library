# 亚马逊与电商技能：中文分类导航

这里共有 **37 个已收录 Skill，按10个运营场景分类**：23个既有项目/工具、7个Hanna课程定制、7个Zach作者原版。

[逐项功能、资料与示例](USE-CASES.md) · [结构化目录](catalog.zh-CN.json) · [Zach原版来源与验证](../../reports/zach-original-skills-20261113.md) · [5项精简与资源恢复](../../reports/amazon-skill-consolidation-2026-11-13.md)

公众号蒸馏的11项资料位于[知识库](../../knowledge/README.md)，不计入Skill。中文名称是用途标签，调用用原Skill ID。

## 按任务查找

| 分类 | 数量 | 用途 |
|---|---:|---|
| [选品、竞品与产品开发](#selection) | 5 | 筛选赛道、对比竞品，并把评论证据转成产品与组套开发候选。 |
| [评论分析与用户洞察（VOC）](#voc) | 4 | 逐条评论打标、统计场景任务、深挖痛点与疑虑，或进一步形成运营物料方案。 |
| [关键词资产与搜索表现](#search) | 3 | 沉淀产品线词库、分析SQP搜索表现，梳理流量路径与多ASIN分工。 |
| [Listing文案与本地化](#listing) | 3 | 从零生成内容、优化已有页面、只改标题，或跨站点/跨平台本地化。 |
| [Alexa for Shopping与AI购物内容审计](#ai-shopping) | 2 | 检查页面能否支持AI购物问答，以及六类搜索意图和购买路径。 |
| [亚马逊广告投放与优化](#ads) | 9 | 处理广告选词、新品测试、赢家迁移、ACoS诊断、老品扩量、异常与否词。 |
| [Bundle组套内容与主图](#bundle) | 2 | 将已确定的组套方案落成白底组合图，或联动飞书完成主图与文案。 |
| [业绩计划与库存清货](#planning) | 2 | 拆月度业绩与广告预算，比较清货渠道、库存持有和弃置的经济结果。 |
| [页面监控与新品准备度](#monitoring) | 3 | 搭建ASIN页面变化监控，或评估新品展示机会的准备缺口。 |
| [活动、站外内容与跨境配套](#support) | 4 | 制作活动方案、短视频/达人内容，并梳理跨境合规、税务与物流事项。 |

## 常见任务先选哪个

| 任务 | 建议入口 |
|---|---|
| 从零生成完整上架方案 | amazon-listing-generator；代码与模板已恢复，研究和文案需要模型及本次资料。 |
| 改已有页面或只改标题 | listing-optimizer；包含买家问题写作、SellerSprite选词与CTR/SEO两版。 |
| 评论逐条Excel / 深挖疑虑 / 图文A+全案 | voc-comment-analysis / voc-insight / review-analyzer-v3。 |
| 多ASIN词群分工与覆盖缺口 | keyword-asset-library；可独立交付矩阵。 |
| 库存清货与渠道对比 | amazon-clearance-jp-us。 |
| 新品页面准备与AI购物内容审计 | amazon-ai-listing-auditor；不预测获标。 |
| Zach原版工具 | 下表按任务选择；保留原安装、依赖与验证状态。 |
| 广告综合排查 | hanna-amazon-ads；明确任务后用对应子技能。 |

<a id="selection"></a>

## 选品、竞品与产品开发（5）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [选品与品类机会筛选](USE-CASES.md#doubao-product-selection) | [doubao-product-selection](<doubao-product-selection/SKILL.md>) | 结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。 | 3–5个候选品类、五维评分、切入建议与风险。 | 既有项目/工具 |
| [竞品调研与对比报告](USE-CASES.md#competitive-analysis) | [competitive-analysis](<competitive-analysis/SKILL.md>) | 解析竞品表，结合关键词和可用评论，比较竞品结构和机会。 | HTML与Excel竞品报告。 | 既有项目/工具 |
| [从评论到产品定位与组套开发](USE-CASES.md#voc-product-strategist) | [voc-product-strategist](<voc-product-strategist/SKILL.md>) | 从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。 | 评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。 | 既有项目/工具 |
| [Sorftime选品调研与完整报告](USE-CASES.md#zach-product-research) | [zach-product-research](<zach-product-research/SKILL.md>) | 市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。 | 市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。 | Zach原版 |
| [评论、搜索与社区交叉验证功能需求](USE-CASES.md#zach-feature-demand-validator) | [zach-feature-demand-validator](<zach-feature-demand-validator/SKILL.md>) | 需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。 | 需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。 | Zach原版 |

<a id="voc"></a>

## 评论分析与用户洞察（VOC）（4）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [飞书竞品评论与痛点溯源](USE-CASES.md#amazon-voc-analysis) | [amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>) | 从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。 | 可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。 | 既有项目/工具 |
| [评论逐条打标与Excel统计](USE-CASES.md#voc-comment-analysis) | [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) | 逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。 | VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。 | 既有项目/工具 |
| [任务失败与买前疑虑洞察（Beta）](USE-CASES.md#voc-insight) | [voc-insight](<voc-insight/SKILL.md>) | 围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。 | 分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。 | 既有项目/工具 |
| [VOC到Listing、图片与A+完整方案](USE-CASES.md#review-analyzer-v3) | [review-analyzer-v3](<review-analyzer-v3/SKILL.md>) | 联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。 | 按资料与任务生成VOC交互HTML、证据台账、动作建议、图片/A+策略及Listing方案；不强制固定章节数。 | 既有项目/工具 |

<a id="search"></a>

## 关键词资产与搜索表现（3）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [产品线关键词资产库](USE-CASES.md#keyword-asset-library) | [keyword-asset-library](<keyword-asset-library/SKILL.md>) | 合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。 支持多ASIN词群分工、覆盖缺口与互补流量矩阵。 | 13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。 | 既有项目/工具 |
| [SQP品牌搜索表现周报](USE-CASES.md#sqp-brand-analysis) | [sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>) | 比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。 | Markdown报告、分析CSV和趋势PNG。 | 既有项目/工具 |
| [BA热门搜索词与自家ASIN份额分析](USE-CASES.md#zach-search-term-analyzer) | [zach-search-term-analyzer](<zach-search-term-analyzer/SKILL.md>) | 场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。 | 场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。 | Zach原版 |

<a id="listing"></a>

## Listing文案与本地化（3）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [从关键词到完整上架内容包](USE-CASES.md#amazon-listing-generator) | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) | 从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。 | 标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。 | 既有项目/工具 |
| [已有Listing诊断与重写](USE-CASES.md#listing-optimizer) | [listing-optimizer](<listing-optimizer/SKILL.md>) | 按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。 也可只改标题，提供CTR/SEO两版，并将买家问题映射到真实证据和模块。 | 英文优化文案、中文逐模块诊断和HTML汇总。 | 既有项目/工具 |
| [多平台Listing本地化与商品诊断](USE-CASES.md#doubao-listing-localization) | [doubao-listing-localization](<doubao-listing-localization/SKILL.md>) | 跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。 | 本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。 | 既有项目/工具 |

<a id="ai-shopping"></a>

## Alexa for Shopping与AI购物内容审计（2）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [Listing通用AI购物可读性体检](USE-CASES.md#amazon-ai-listing-auditor) | [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) | 兼顾SEO、转化和AI问答，检查购物助手是否能准确理解、概括和比较产品。 包含新品页面准备检查，不预测获标资格或概率。 | 页面评分卡、问题诊断、修改建议及FAQ/Q&A内容，按任务可重写文案。 | 既有项目/工具 |
| [六类搜索意图与购买路径审计](USE-CASES.md#amazon-listing-intent-auditor) | [amazon-listing-intent-auditor](<../../curated/overrides/amazon-listing-intent-auditor/SKILL.md>) | 检查规格细化、泛化、等同、替代、互补和无关六类搜索转换，定位页面与流量错位。 | 搜索路径图、意图覆盖诊断、评分与优化路线。 | 既有项目/工具 |

<a id="ads"></a>

## 亚马逊广告投放与优化（9）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [Hanna广告运营总入口](USE-CASES.md#hanna-amazon-ads) | [hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>) | 对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。 | 诊断路径、测算、实验方案和带适用条件的动作清单。 | Hanna课程 |
| [广告词库与词根测试池](USE-CASES.md#hanna-keyword-research) | [hanna-keyword-research](<hanna-keyword-research/SKILL.md>) | 结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。 | 去重分层词库、词根表现与测试候选队列。 | Hanna课程 |
| [新品广告架构与测试节奏](USE-CASES.md#hanna-new-product-launch) | [hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>) | 为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。 | 首轮广告结构、预算情景、测试安排与进度检查点。 | Hanna课程 |
| [探索流量转入精细投放](USE-CASES.md#hanna-res-per-migration) | [hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>) | 把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。 | 迁移候选、验证步骤、源否定审核及回滚条件。 | Hanna课程 |
| [ACoS升高与花费无单诊断](USE-CASES.md#hanna-acos-diagnosis) | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) | 拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。 | 原因拆解、需补证据、核心保护和优先级动作。 | Hanna课程 |
| [稳定老品广告拓量](USE-CASES.md#hanna-growth-plan) | [hanna-growth-plan](<hanna-growth-plan/SKILL.md>) | 在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。 | 核心保护、探索预算边界、流量扩展与复测计划。 | Hanna课程 |
| [断货、促销与转化突变排查](USE-CASES.md#hanna-scenario-triage) | [hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>) | 遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。 | 异常分支判断、停损安排、恢复条件与复测计划。 | Hanna课程 |
| [搜索词与ASIN否定建议](USE-CASES.md#negative-keyword-optimizer) | [negative-keyword-optimizer](<negative-keyword-optimizer/SKILL.md>) | 结合产品相关性、利润和投放阶段分析ST报表，分级筛选否定词与否定商品，做词根复核。 | 分级否词/否ASIN建议、理由、否定类型与层级及保护项。 | 既有项目/工具 |
| [广告搜索词清洗、分类与决策报告](USE-CASES.md#zach-search-term-report-analyzer) | [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) | 词根分类工作簿、明细CSV、否词候选、报告、HTML操作台与运行JSON。 | 词根分类工作簿、明细CSV、否词候选、报告、HTML操作台与运行JSON。 | Zach原版 |

<a id="bundle"></a>

## Bundle组套内容与主图（2）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [白底产品图拼成Bundle主图](USE-CASES.md#amazon-bundle-image-composer) | [amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>) | 用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。 | 2000×2000白底JPG组合主图。 | 既有项目/工具 |
| [飞书驱动的Bundle图文流程](USE-CASES.md#amazon-bundle-automation) | [amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>) | 读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。 | Bundle主图、标题、Item Highlights、五点与飞书字段更新。 | 既有项目/工具 |

<a id="planning"></a>

## 业绩计划与库存清货（2）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [月度业绩与广告预算计划表](USE-CASES.md#artifact-template-amazon-performance-plan) | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) | 把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。 | 可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。 | 既有项目/工具 |
| [日本/美国逐SKU清货与弃置测算](USE-CASES.md#amazon-clearance-jp-us) | [amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>) | 比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。 可统一口径比较Outlet、Coupon等可用渠道。 | 逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。 | 既有项目/工具 |

<a id="monitoring"></a>

## 页面监控与新品准备度（3）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [ASIN页面变化监控系统](USE-CASES.md#amazon-listing-monitor) | [amazon-listing-monitor](<../../curated/overrides/amazon-listing-monitor/SKILL.md>) | 搭建定时采集与基线对比流程，监控标题、价格、五点、可售、卖家、类目、变体等变化。 | 监控脚本/部署配置、变化记录与飞书提醒机制。 | 既有项目/工具 |
| [Listing前台巡检与搜索可见性检查](USE-CASES.md#zach-listing-health-checker) | [zach-listing-health-checker](<zach-listing-health-checker/SKILL.md>) | 前台价格、购物车、卖家、配送、排名等检查结果及关键词可见性报告。 | 前台价格、购物车、卖家、配送、排名等检查结果及关键词可见性报告。 | Zach原版 |
| [业务日报与SIF排名联合测算预警阈值](USE-CASES.md#zach-sif-cvr-threshold-analyzer) | [zach-sif-cvr-threshold-analyzer](<zach-sif-cvr-threshold-analyzer/SKILL.md>) | 候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。 | 候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。 | Zach原版 |

<a id="support"></a>

## 活动、站外内容与跨境配套（4）

| 中文用途 | Skill与入口 | 做什么 | 主要交付 | 来源 |
|---|---|---|---|---|
| [电商活动完整策划方案](USE-CASES.md#doubao-ecommerce-proposal) | [doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>) | 围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。 | 包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。 | 既有项目/工具 |
| [跨境短视频与达人内容运营](USE-CASES.md#doubao-cross-border-growth-content) | [doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>) | 基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。 | 脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。 | 既有项目/工具 |
| [跨境合规、税务与物流风险梳理](USE-CASES.md#doubao-ecommerce-compliance-tax-logistics) | [doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>) | 按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。 | 风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。 | 既有项目/工具 |
| [把卖家工作流程编成可复用Skill](USE-CASES.md#zach-seller-skill-creator) | [zach-seller-skill-creator](<zach-seller-skill-creator/SKILL.md>) | Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。 | Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。 | Zach原版 |

## 使用与维护

本轮精简5个重复入口，独有方法并入保留Skill；两套项目资源已恢复。历史规则、费用和自动分数按本次证据复核。Zach原版文件与许可证保留，公众号知识资料另列。先前删除的Rufus专用流程保持停用，通用Alexa内容审计仍可用。

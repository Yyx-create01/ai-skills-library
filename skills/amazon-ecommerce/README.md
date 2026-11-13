# 亚马逊与电商Skill：按运营任务查找

**42个已收录Skill，按10个运营场景分类**：28个既有项目/工具、7个Hanna课程定制Skill、7个Zach作者原版Skill。来源类别和验证状态分别说明；“已收录”不表示全部已安装或跑通。

[逐项功能、输入输出与示例](USE-CASES.md) · [本次原版安装与依赖](../../reports/zach-original-skills-20261113.md) · [11项公众号知识](../../reports/zach-cangjie-20261113.md) · [结构化目录](catalog.zh-CN.json)

本次安装的7个Zach亚马逊原版Skill可在下一轮对话使用；术语工具另放通用分类。Hanna是有任务流程与模板的自建Skill，来源为课程，不标为第三方原版。

| 运营场景 | 数量 |
|---|---:|
| [选品、竞品与产品开发](#selection) | 5 |
| [评论分析与用户洞察（VOC）](#voc) | 4 |
| [关键词资产与搜索表现](#search) | 4 |
| [Listing文案与本地化](#listing) | 5 |
| [Alexa for Shopping与AI购物内容审计](#ai-shopping) | 2 |
| [亚马逊广告投放与优化](#ads) | 9 |
| [Bundle组套内容与主图](#bundle) | 2 |
| [业绩计划与库存清货](#planning) | 3 |
| [页面监控与新品准备度](#monitoring) | 4 |
| [活动、站外内容与跨境配套](#support) | 4 |

<a id="selection"></a>

## 选品、竞品与产品开发（5）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [选品与品类机会筛选](USE-CASES.md#doubao-product-selection) | [doubao-product-selection](<doubao-product-selection/SKILL.md>) | 结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。 | 既有项目/工具 |
| [竞品调研与对比报告](USE-CASES.md#competitive-analysis) | [competitive-analysis](<competitive-analysis/SKILL.md>) | 解析竞品表，结合关键词和可用评论，比较竞品结构和机会。 | 既有项目/工具 |
| [从评论到产品定位与组套开发](USE-CASES.md#voc-product-strategist) | [voc-product-strategist](<voc-product-strategist/SKILL.md>) | 从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。 | 既有项目/工具 |
| [Sorftime选品调研与完整报告](USE-CASES.md#zach-product-research) | [zach-product-research](<zach-product-research/SKILL.md>) | 市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。 | Zach原版 |
| [评论、搜索与社区交叉验证功能需求](USE-CASES.md#zach-feature-demand-validator) | [zach-feature-demand-validator](<zach-feature-demand-validator/SKILL.md>) | 需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。 | Zach原版 |

<a id="voc"></a>

## 评论分析与用户洞察（VOC）（4）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [飞书竞品评论与痛点溯源](USE-CASES.md#amazon-voc-analysis) | [amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>) | 从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。 | 既有项目/工具 |
| [评论逐条打标与Excel统计](USE-CASES.md#voc-comment-analysis) | [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) | 逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。 | 既有项目/工具 |
| [任务失败与买前疑虑洞察（Beta）](USE-CASES.md#voc-insight) | [voc-insight](<voc-insight/SKILL.md>) | 围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。 | 既有项目/工具 |
| [VOC到Listing、图片与A+完整方案](USE-CASES.md#review-analyzer-v3) | [review-analyzer-v3](<review-analyzer-v3/SKILL.md>) | 联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。 | 既有项目/工具 |

<a id="search"></a>

## 关键词资产与搜索表现（4）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [产品线关键词资产库](USE-CASES.md#keyword-asset-library) | [keyword-asset-library](<keyword-asset-library/SKILL.md>) | 合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。 | 既有项目/工具 |
| [SQP品牌搜索表现周报](USE-CASES.md#sqp-brand-analysis) | [sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>) | 比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。 | 既有项目/工具 |
| [关联流量地图与多ASIN分工](USE-CASES.md#ecommerce-related-traffic-optimizer) | [ecommerce-related-traffic-optimizer](<ecommerce-related-traffic-optimizer/SKILL.md>) | 从搜索意图、替代与互补关系梳理流量路径，结合Listing、广告和同产品线ASIN分工找缺口。 | 既有项目/工具 |
| [BA热门搜索词与自家ASIN份额分析](USE-CASES.md#zach-search-term-analyzer) | [zach-search-term-analyzer](<zach-search-term-analyzer/SKILL.md>) | 场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。 | Zach原版 |

<a id="listing"></a>

## Listing文案与本地化（5）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [从关键词到完整上架内容包](USE-CASES.md#amazon-listing-generator) | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) | 从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。 | 既有项目/工具 |
| [已有Listing诊断与重写](USE-CASES.md#listing-optimizer) | [listing-optimizer](<listing-optimizer/SKILL.md>) | 按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。 | 既有项目/工具 |
| [围绕买家问题写Listing](USE-CASES.md#amazon-listing-writer) | [amazon-listing-writer](<amazon-listing-writer/SKILL.md>) | 把买家问题转成直接答案，再分配到标题、五点、描述和搜索词等模块。 | 既有项目/工具 |
| [标题压缩与关键词重构](USE-CASES.md#amz-title-optimize) | [amz-title-optimize](<amz-title-optimize/SKILL.md>) | 结合卖家精灵关键词数据，选择核心词与属性，重构标题和商品亮点。 | 既有项目/工具 |
| [多平台Listing本地化与商品诊断](USE-CASES.md#doubao-listing-localization) | [doubao-listing-localization](<doubao-listing-localization/SKILL.md>) | 跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。 | 既有项目/工具 |

<a id="ai-shopping"></a>

## Alexa for Shopping与AI购物内容审计（2）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [Listing通用AI购物可读性体检](USE-CASES.md#amazon-ai-listing-auditor) | [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) | 兼顾SEO、转化和AI问答，检查购物助手是否能准确理解、概括和比较产品。 | 既有项目/工具 |
| [六类搜索意图与购买路径审计](USE-CASES.md#amazon-listing-intent-auditor) | [amazon-listing-intent-auditor](<../../curated/overrides/amazon-listing-intent-auditor/SKILL.md>) | 检查规格细化、泛化、等同、替代、互补和无关六类搜索转换，定位页面与流量错位。 | 既有项目/工具 |

<a id="ads"></a>

## 亚马逊广告投放与优化（9）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [Hanna广告运营总入口](USE-CASES.md#hanna-amazon-ads) | [hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>) | 对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。 | Hanna课程定制 |
| [广告词库与词根测试池](USE-CASES.md#hanna-keyword-research) | [hanna-keyword-research](<hanna-keyword-research/SKILL.md>) | 结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。 | Hanna课程定制 |
| [新品广告架构与测试节奏](USE-CASES.md#hanna-new-product-launch) | [hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>) | 为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。 | Hanna课程定制 |
| [探索流量转入精细投放](USE-CASES.md#hanna-res-per-migration) | [hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>) | 把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。 | Hanna课程定制 |
| [ACoS升高与花费无单诊断](USE-CASES.md#hanna-acos-diagnosis) | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) | 拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。 | Hanna课程定制 |
| [稳定老品广告拓量](USE-CASES.md#hanna-growth-plan) | [hanna-growth-plan](<hanna-growth-plan/SKILL.md>) | 在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。 | Hanna课程定制 |
| [断货、促销与转化突变排查](USE-CASES.md#hanna-scenario-triage) | [hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>) | 遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。 | Hanna课程定制 |
| [搜索词与ASIN否定建议](USE-CASES.md#negative-keyword-optimizer) | [negative-keyword-optimizer](<negative-keyword-optimizer/SKILL.md>) | 结合产品相关性、利润和投放阶段分析ST报表，分级筛选否定词与否定商品，做词根复核。 | 既有项目/工具 |
| [广告搜索词清洗、分类与决策报告](USE-CASES.md#zach-search-term-report-analyzer) | [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) | 词根分类工作簿、明细CSV、否词候选、报告、HTML操作台与运行JSON。 | Zach原版 |

<a id="bundle"></a>

## Bundle组套内容与主图（2）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [白底产品图拼成Bundle主图](USE-CASES.md#amazon-bundle-image-composer) | [amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>) | 用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。 | 既有项目/工具 |
| [飞书驱动的Bundle图文流程](USE-CASES.md#amazon-bundle-automation) | [amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>) | 读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。 | 既有项目/工具 |

<a id="planning"></a>

## 业绩计划与库存清货（3）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [月度业绩与广告预算计划表](USE-CASES.md#artifact-template-amazon-performance-plan) | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) | 把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。 | 既有项目/工具 |
| [日本/美国逐SKU清货与弃置测算](USE-CASES.md#amazon-clearance-jp-us) | [amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>) | 比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。 | 既有项目/工具 |
| [清货渠道快速回款对比](USE-CASES.md#clearance-sales-boost) | [clearance-sales-boost](<clearance-sales-boost/SKILL.md>) | 比较Outlet、Coupon加广告、正常销售、FBA清货与移除等通道的回收和损失。 | 既有项目/工具 |

<a id="monitoring"></a>

## 页面监控与新品准备度（4）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [ASIN页面变化监控系统](USE-CASES.md#amazon-listing-monitor) | [amazon-listing-monitor](<../../curated/overrides/amazon-listing-monitor/SKILL.md>) | 搭建定时采集与基线对比流程，监控标题、价格、五点、可售、卖家、类目、变体等变化。 | 既有项目/工具 |
| [新品展示机会准备度检查](USE-CASES.md#notable-arrivals-checker) | [notable-arrivals-checker](<notable-arrivals-checker/SKILL.md>) | 从同类热门产品结构、点击吸引力、转化准备和冷启动动量，检查新品展示机会的准备程度。 | 既有项目/工具 |
| [Listing前台巡检与搜索可见性检查](USE-CASES.md#zach-listing-health-checker) | [zach-listing-health-checker](<zach-listing-health-checker/SKILL.md>) | 前台价格、购物车、卖家、配送、排名等检查结果及关键词可见性报告。 | Zach原版 |
| [业务日报与SIF排名联合测算预警阈值](USE-CASES.md#zach-sif-cvr-threshold-analyzer) | [zach-sif-cvr-threshold-analyzer](<zach-sif-cvr-threshold-analyzer/SKILL.md>) | 候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。 | Zach原版 |

<a id="support"></a>

## 活动、站外内容与跨境配套（4）

| 中文功能 | Skill与入口 | 用途 / 交付 | 来源类别 |
|---|---|---|---|
| [电商活动完整策划方案](USE-CASES.md#doubao-ecommerce-proposal) | [doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>) | 围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。 | 既有项目/工具 |
| [跨境短视频与达人内容运营](USE-CASES.md#doubao-cross-border-growth-content) | [doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>) | 基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。 | 既有项目/工具 |
| [跨境合规、税务与物流风险梳理](USE-CASES.md#doubao-ecommerce-compliance-tax-logistics) | [doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>) | 按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。 | 既有项目/工具 |
| [把卖家工作流程编成可复用Skill](USE-CASES.md#zach-seller-skill-creator) | [zach-seller-skill-creator](<zach-seller-skill-creator/SKILL.md>) | Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。 | Zach原版 |

## 使用与状态

原版文件保留源码及许可证，安装、离线测试和真实平台验证分开记录。不同Skill的阈值、费用与政策假设按任务核实。两项维护入口沿用正式索引路径。

公众号蒸馏资料位于knowledge/，只供参考。Alexa通用审计保留，先前删除的Rufus专用流程保持停用。

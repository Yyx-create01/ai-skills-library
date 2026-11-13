# 亚马逊与电商技能：中文分类导航

新增Zach草稿另见[16个Skill功能说明](../../reports/zach-skill-functions-zh.md)，包含11个亚马逊Skill及5个通用Skill，单列于下述40项之外。

这里共有 **40 个 Skill，按 10 个运营场景分类**。先按要完成的任务找中文名称，再打开技能。所有条目均有功能、输入资料、交付物和调用示例。

[逐项使用说明：40个技能的输入、输出与示例](USE-CASES.md) · [结构化中文目录](catalog.zh-CN.json) · [全库正式索引](../../INDEX.md)

分类用于导航；现有文件夹与技能ID保留，已有安装和引用路径不变。两项维护版位于 `curated/overrides/`，下表链接遵循正式索引。中文名称是阅读标签，实际调用仍用原Skill ID。

## 按任务查找

| 分类 | 数量 | 主要解决什么问题 |
|---|---:|---|
| [选品、竞品与产品开发](#selection) | 3 | 筛选赛道、对比竞品，并把评论证据转成产品与组套开发候选。 |
| [评论分析与用户洞察（VOC）](#voc) | 4 | 逐条评论打标、统计场景任务、深挖痛点与疑虑，或进一步形成运营物料方案。 |
| [关键词资产与搜索表现](#search) | 3 | 沉淀产品线词库、分析SQP搜索表现，梳理流量路径与多ASIN分工。 |
| [Listing文案与本地化](#listing) | 5 | 从零生成内容、优化已有页面、只改标题，或跨站点/跨平台本地化。 |
| [Rufus与AI购物问答审计](#ai-shopping) | 7 | 设计问题、采集Rufus回答，检查搜索意图、可回答性与页面信息结构。 |
| [亚马逊广告投放与优化](#ads) | 8 | 处理广告选词、新品测试、赢家迁移、ACoS诊断、老品扩量、异常与否词。 |
| [Bundle组套内容与主图](#bundle) | 2 | 将已确定的组套方案落成白底组合图，或联动飞书完成主图与文案。 |
| [业绩计划与库存清货](#planning) | 3 | 拆月度业绩与广告预算，比较清货渠道、库存持有和弃置的经济结果。 |
| [页面监控与新品准备度](#monitoring) | 2 | 搭建ASIN页面变化监控，或评估新品展示机会的准备缺口。 |
| [活动、站外内容与跨境配套](#support) | 3 | 制作活动方案、短视频/达人内容，并梳理跨境合规、税务与物流事项。 |

## 常见任务先选哪个

| 你现在想做的事 | 建议入口 |
|---|---|
| 从零生成完整上架内容 | `amazon-listing-generator`；先检查项目依赖。 |
| 改已有页面 / 只改标题 / 跨站本地化 | 分别选 `listing-optimizer` / `amz-title-optimize` / `doubao-listing-localization`。 |
| 评论做逐条Excel / 深挖买家疑虑 / 做图文A+方案 | 分别选 `voc-comment-analysis` / `voc-insight` / `review-analyzer-v3`。 |
| 评论用来决定做什么产品或套装 | `voc-product-strategist`。 |
| 不知道广告问题在哪 | `hanna-amazon-ads`，明确任务后选对应子技能。 |
| 建长期词库 / 首轮广告选词 / 分析SQP变化 | 分别选 `keyword-asset-library` / `hanna-keyword-research` / `sqp-brand-analysis`。 |
| Rufus问题设计 → 实际提问采集 → 用回答审页面 | `rufus-listing-probe` → `rufus-research` → `geo-listing-auditor`。 |
| 月度目标预算 / 截止日前清库存 | 分别选 `artifact-template-amazon-performance-plan` / `amazon-clearance-jp-us`。 |
| 只拼Bundle图 / 飞书驱动图文并回写 | 分别选 `amazon-bundle-image-composer` / `amazon-bundle-automation`。 |

这些建议按交付任务区分，不是效果排名。相似技能的具体差异见[选择说明](USE-CASES.md#choose)。

<a id="selection"></a>

## 选品、竞品与产品开发（3）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [选品与品类机会筛选](USE-CASES.md#doubao-product-selection) | [doubao-product-selection](<doubao-product-selection/SKILL.md>) | 结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。 | 3–5个候选品类、五维评分、切入建议与风险。 |
| [竞品调研与对比报告](USE-CASES.md#competitive-analysis) | [competitive-analysis](<competitive-analysis/SKILL.md>) | 解析竞品表，结合关键词和可用评论，比较竞品结构和机会。 | HTML与Excel竞品报告。 |
| [从评论到产品定位与组套开发](USE-CASES.md#voc-product-strategist) | [voc-product-strategist](<voc-product-strategist/SKILL.md>) | 从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。 | 评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。 |

<a id="voc"></a>

## 评论分析与用户洞察（VOC）（4）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [飞书竞品评论与痛点溯源](USE-CASES.md#amazon-voc-analysis) | [amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>) | 从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。 | 可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。 |
| [评论逐条打标与Excel统计](USE-CASES.md#voc-comment-analysis) | [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) | 逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。 | VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。 |
| [任务失败与买前疑虑洞察（Beta）](USE-CASES.md#voc-insight) | [voc-insight](<voc-insight/SKILL.md>) | 围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。 | 分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。 |
| [VOC到Listing、图片与A+完整方案](USE-CASES.md#review-analyzer-v3) | [review-analyzer-v3](<review-analyzer-v3/SKILL.md>) | 联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。 | 18章交互HTML报告、P0/P1/P2动作、图片策略、A+计划及Listing文案。 |

<a id="search"></a>

## 关键词资产与搜索表现（3）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [产品线关键词资产库](USE-CASES.md#keyword-asset-library) | [keyword-asset-library](<keyword-asset-library/SKILL.md>) | 合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。 | 13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。 |
| [SQP品牌搜索表现周报](USE-CASES.md#sqp-brand-analysis) | [sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>) | 比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。 | Markdown报告、分析CSV和趋势PNG。 |
| [关联流量地图与多ASIN分工](USE-CASES.md#ecommerce-related-traffic-optimizer) | [ecommerce-related-traffic-optimizer](<ecommerce-related-traffic-optimizer/SKILL.md>) | 从搜索意图、替代与互补关系梳理流量路径，结合Listing、广告和同产品线ASIN分工找缺口。 | 关联流量地图、关键词矩阵、页面修改建议、广告结构和分ASIN行动卡。 |

<a id="listing"></a>

## Listing文案与本地化（5）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [从关键词到完整上架内容包](USE-CASES.md#amazon-listing-generator) | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) | 从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。 | 标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。 |
| [已有Listing诊断与重写](USE-CASES.md#listing-optimizer) | [listing-optimizer](<listing-optimizer/SKILL.md>) | 按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。 | 英文优化文案、中文逐模块诊断和HTML汇总。 |
| [围绕买家问题写Listing](USE-CASES.md#amazon-listing-writer) | [amazon-listing-writer](<amazon-listing-writer/SKILL.md>) | 把买家问题转成直接答案，再分配到标题、五点、描述和搜索词等模块。 | 以问答语义组织的Listing文案及模块布局建议。 |
| [标题压缩与关键词重构](USE-CASES.md#amz-title-optimize) | [amz-title-optimize](<amz-title-optimize/SKILL.md>) | 结合卖家精灵关键词数据，选择核心词与属性，重构标题和商品亮点。 | CTR/SEO两个标题版本、Item Highlights、Search Terms建议与关键词分层。 |
| [多平台Listing本地化与商品诊断](USE-CASES.md#doubao-listing-localization) | [doubao-listing-localization](<doubao-listing-localization/SKILL.md>) | 跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。 | 本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。 |

<a id="ai-shopping"></a>

## Rufus与AI购物问答审计（7）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [设计Rufus调研问题](USE-CASES.md#rufus-listing-probe) | [rufus-listing-probe](<rufus-listing-probe/SKILL.md>) | 从搜索词、标题、五点和品类背景设计能发现买家决策信息的问题。 | 最多10个高价值Rufus问题、问题优先级与提问目的。 |
| [与Rufus对话并收集调研证据](USE-CASES.md#rufus-research) | [rufus-research](<rufus-research/SKILL.md>) | 通过已有Chrome浏览器环境向Amazon Rufus提问，整理品类需求和页面优化线索。 | Rufus回答记录、Listing优化与GEO调研报告。 |
| [用Rufus回答检查页面覆盖缺口](USE-CASES.md#geo-listing-auditor) | [geo-listing-auditor](<geo-listing-auditor/SKILL.md>) | 把已有Rufus报告转成场景、人群、决策点和表达要求，对照当前标题和五点评分。 | 六维评分、缺失/薄弱点与修改优先级。 |
| [Listing通用AI购物可读性体检](USE-CASES.md#amazon-ai-listing-auditor) | [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) | 兼顾SEO、转化和AI问答，检查购物助手是否能准确理解、概括和比较产品。 | 页面评分卡、问题诊断、修改建议及FAQ/Q&A内容，按任务可重写文案。 |
| [六类搜索意图与购买路径审计](USE-CASES.md#amazon-listing-intent-auditor) | [amazon-listing-intent-auditor](<../../curated/overrides/amazon-listing-intent-auditor/SKILL.md>) | 检查规格细化、泛化、等同、替代、互补和无关六类搜索转换，定位页面与流量错位。 | 搜索路径图、意图覆盖诊断、评分与优化路线。 |
| [Rufus检索与页面结构审计](USE-CASES.md#listing-rufus-auditor) | [listing-rufus-auditor](<listing-rufus-auditor/SKILL.md>) | 以专利模式为参考，检查检索准备、属性、图片/A+、变体、评论问答及可售等页面结构。 | 评分卡、意图图、P0/P1/P2修复清单及页面模块建议。 |
| [买家问题到推荐答案审计](USE-CASES.md#rufus-listing-answer-auditor) | [rufus-listing-answer-auditor](<rufus-listing-answer-auditor/SKILL.md>) | 围绕买家问题、可回答内容、名词短语和语义关联，检查内容是否支持答案与推荐。 | 买家问题地图、答案准备度评分、模块诊断、改写建议及行动计划。 |

<a id="ads"></a>

## 亚马逊广告投放与优化（8）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [Hanna广告运营总入口](USE-CASES.md#hanna-amazon-ads) | [hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>) | 对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。 | 诊断路径、测算、实验方案和带适用条件的动作清单。 |
| [广告词库与词根测试池](USE-CASES.md#hanna-keyword-research) | [hanna-keyword-research](<hanna-keyword-research/SKILL.md>) | 结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。 | 去重分层词库、词根表现与测试候选队列。 |
| [新品广告架构与测试节奏](USE-CASES.md#hanna-new-product-launch) | [hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>) | 为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。 | 首轮广告结构、预算情景、测试安排与进度检查点。 |
| [探索流量转入精细投放](USE-CASES.md#hanna-res-per-migration) | [hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>) | 把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。 | 迁移候选、验证步骤、源否定审核及回滚条件。 |
| [ACoS升高与花费无单诊断](USE-CASES.md#hanna-acos-diagnosis) | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) | 拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。 | 原因拆解、需补证据、核心保护和优先级动作。 |
| [稳定老品广告拓量](USE-CASES.md#hanna-growth-plan) | [hanna-growth-plan](<hanna-growth-plan/SKILL.md>) | 在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。 | 核心保护、探索预算边界、流量扩展与复测计划。 |
| [断货、促销与转化突变排查](USE-CASES.md#hanna-scenario-triage) | [hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>) | 遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。 | 异常分支判断、停损安排、恢复条件与复测计划。 |
| [搜索词与ASIN否定建议](USE-CASES.md#negative-keyword-optimizer) | [negative-keyword-optimizer](<negative-keyword-optimizer/SKILL.md>) | 结合产品相关性、利润和投放阶段分析ST报表，分级筛选否定词与否定商品，做词根复核。 | 分级否词/否ASIN建议、理由、否定类型与层级及保护项。 |

<a id="bundle"></a>

## Bundle组套内容与主图（2）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [白底产品图拼成Bundle主图](USE-CASES.md#amazon-bundle-image-composer) | [amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>) | 用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。 | 2000×2000白底JPG组合主图。 |
| [飞书驱动的Bundle图文流程](USE-CASES.md#amazon-bundle-automation) | [amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>) | 读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。 | Bundle主图、标题、Item Highlights、五点与飞书字段更新。 |

<a id="planning"></a>

## 业绩计划与库存清货（3）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [月度业绩与广告预算计划表](USE-CASES.md#artifact-template-amazon-performance-plan) | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) | 把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。 | 可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。 |
| [日本/美国逐SKU清货与弃置测算](USE-CASES.md#amazon-clearance-jp-us) | [amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>) | 比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。 | 逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。 |
| [清货渠道快速回款对比](USE-CASES.md#clearance-sales-boost) | [clearance-sales-boost](<clearance-sales-boost/SKILL.md>) | 比较Outlet、Coupon加广告、正常销售、FBA清货与移除等通道的回收和损失。 | 按产品的渠道对比表与项目HTML报告，原技能使用JPY口径。 |

<a id="monitoring"></a>

## 页面监控与新品准备度（2）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [ASIN页面变化监控系统](USE-CASES.md#amazon-listing-monitor) | [amazon-listing-monitor](<../../curated/overrides/amazon-listing-monitor/SKILL.md>) | 搭建定时采集与基线对比流程，监控标题、价格、五点、可售、卖家、类目、变体等变化。 | 监控脚本/部署配置、变化记录与飞书提醒机制。 |
| [新品展示机会准备度检查](USE-CASES.md#notable-arrivals-checker) | [notable-arrivals-checker](<notable-arrivals-checker/SKILL.md>) | 从同类热门产品结构、点击吸引力、转化准备和冷启动动量，检查新品展示机会的准备程度。 | 准备度评分、缺口、页面/优惠建议及7天/30天行动计划。 |

<a id="support"></a>

## 活动、站外内容与跨境配套（3）

| 中文用途 | 技能ID与入口 | 做什么 | 主要交付 |
|---|---|---|---|
| [电商活动完整策划方案](USE-CASES.md#doubao-ecommerce-proposal) | [doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>) | 围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。 | 包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。 |
| [跨境短视频与达人内容运营](USE-CASES.md#doubao-cross-border-growth-content) | [doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>) | 基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。 | 脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。 |
| [跨境合规、税务与物流风险梳理](USE-CASES.md#doubao-ecommerce-compliance-tax-logistics) | [doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>) | 按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。 | 风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。 |

## 使用与维护口径

- 本页按任务分类，每项只计一次；可通过浏览器查找中文名称或技能ID。后续新增/实质更新技能时，同步更新本页、使用说明与中文JSON目录。
- 跨境、多平台、税务物流等是亚马逊业务的配套技能，适用范围不限于Amazon。
- 本次只整理导航和用途，未合并、删除或改写技能逻辑，也未逐项执行40项技能。源技能中固定阈值、费用、政策、算法与专利推导须按本次业务核实。
- `amazon-listing-generator`在正式索引中标记了依赖待核。其他条目未标记不代表运行资源已齐全；两项正式维护入口详见表格链接。
- Hanna来源与测试范围见[说明](../../reports/hanna-amazon-ads-2026-11-13.md)。

整理日期：2026-11-13。


## 新增来源范围草稿（2026-11-13）

另收录11个Zach亚马逊相关Skill草稿，均在本目录，入口见[16篇顺序与配套资料交付](../../reports/zach-cangjie-20261113.md)。其余5个通用方法按既有分类放置。草稿未计入上方40项正式导航，未作为真实业务验收版本。

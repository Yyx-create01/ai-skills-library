# 42个已收录Skill：功能、资料与调用示例

[返回分类导航](README.md) · [结构化目录](catalog.zh-CN.json)

既有35项来自项目/工具与Hanna课程定制，本次新增7项来自Zach公开仓库原版。下列说明来自技能正文与索引，描述其设计用途；不代表本轮逐项运行通过。示例中的产品与数据均为使用情境，不含真实业务数据。

可直接用自然语言描述任务。技能已安装且当前环境支持显式调用时，也可使用 `$技能ID`。仓库里有文件不等于当前环境已经安装，连接器、脚本、账号与源数据仍需可用。

<a id="choose"></a>

## 相似技能怎么选

| 容易混淆的方向 | 分工 |
|---|---|
| Listing全案、优化和写作 | generator从研究到全套模块；optimizer围绕现有页面分阶段诊断重写；writer提供围绕买家问题的写作方法；title只处理标题；localization侧重语言、平台与商品设置。 |
| 四种VOC分析 | amazon-voc-analysis侧重飞书评论库与痛点溯源；voc-comment-analysis侧重逐条打标和Excel；voc-insight侧重任务失败与买前疑虑的证据判断；review-analyzer-v3进一步覆盖Listing、图片和A+。产品定位与组套开发交voc-product-strategist。 |
| AI购物内容与搜索意图 | amazon-ai-listing-auditor做Alexa for Shopping等AI购物场景的通用内容体检；amazon-listing-intent-auditor看六类搜索路径。旧版Rufus采集和专用审计已停用。 |
| Hanna总入口与六个子技能 | 总入口处理综合判断和内部能力；六个子技能分别处理选词、新品、迁移、ACoS、老品增量、事件异常。明确子任务时直接选子技能。 |
| ACoS诊断与否词 | 先用hanna-acos-diagnosis判断问题来源；明确要生成否词清单再用negative-keyword-optimizer。高ACoS本身不证明应否词。不同规则冲突时按本次目标、证据与经济条件复核。 |
| 两种清货 | clearance-sales-boost侧重渠道快速对比，含原项目假设；amazon-clearance-jp-us侧重JP/US逐SKU、截止日、仓储/超龄、广告与弃置的完整经济比较。 |
| 月度计划与老品拓量 | performance-plan按月落成父子体目标、预算和利润工作簿；hanna-growth-plan负责稳定广告的扩量策略与受控探索。两者可衔接，但不重复计算预算。 |

## 术语速查

- **VOC**：用户声音，通常来自评论、问答和使用证据。
- **SQP**：Amazon搜索查询表现报表；与广告搜索词报表ST不同。
- **Alexa for Shopping / AI购物**：购物助手问答与推荐场景；**GEO**在本目录指为生成式搜索/回答改善信息表达。
- **ACoS / CPC / CVR**：广告花费占广告销售额比例 / 单次点击成本 / 转化率。
- **RES / PER**：Research探索 / Performance精细管理；**SP / SB / SD**：商品推广 / 品牌推广 / 展示型推广；SBV为品牌视频。
- **Bundle / A+**：组合商品 / 品牌增强型页面内容。

## 逐项功能卡

### 选品、竞品与产品开发

<a id="doubao-product-selection"></a>

#### 选品与品类机会筛选

技能入口：[doubao-product-selection](<doubao-product-selection/SKILL.md>)

- **功能**：结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。
- **准备资料**：预算、目标平台、货源优势、经验与品类偏好。
- **交付内容**：3–5个候选品类、五维评分、切入建议与风险。
- **调用示例**：用 `$doubao-product-selection`：我有10万元预算和五金工厂资源，想做美国站，帮我筛选细分品类。
- **何时选它 / 边界**：适合先选赛道；不是单个ASIN的详细广告计划，推荐需验证供应链和小批量测试。

<a id="competitive-analysis"></a>

#### 竞品调研与对比报告

技能入口：[competitive-analysis](<competitive-analysis/SKILL.md>)

- **功能**：解析竞品表，结合关键词和可用评论，比较竞品结构和机会。
- **准备资料**：竞品Excel、产品关键词；评论Excel可选，关键词接口按环境接入。
- **交付内容**：HTML与Excel竞品报告。
- **调用示例**：用 `$competitive-analysis`：根据这份竞品表和评论表，分析hose clamp pliers的竞争格局。
- **何时选它 / 边界**：适合有竞品清单时做横向调研；仅想逐条分析评论时选VOC类。

<a id="voc-product-strategist"></a>

#### 从评论到产品定位与组套开发

技能入口：[voc-product-strategist](<voc-product-strategist/SKILL.md>)

- **功能**：从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。
- **准备资料**：评论数据、产品范围；已有规格、购物篮或测试证据可补充。
- **交付内容**：评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。
- **调用示例**：用 `$voc-product-strategist`：从这批竞品评论中判断，是否值得做端子加压接工具套装，哪些规格还需要验证。
- **何时选它 / 边界**：面向产品开发；不把评论频次当市场需求量，也不直接生成可发布Listing。

### 评论分析与用户洞察（VOC）

<a id="amazon-voc-analysis"></a>

#### 飞书竞品评论与痛点溯源

技能入口：[amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>)

- **功能**：从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。
- **准备资料**：飞书/Lark多维表格评论库、ASIN与品牌归属；需要对应访问能力。
- **交付内容**：可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。
- **调用示例**：用 `$amazon-voc-analysis`：分析飞书里的竞品评论，并把最严重痛点细化到部件与具体失效机制。
- **何时选它 / 边界**：适合飞书评论库和可追溯查询；不是新品SKU决策的最终审批。

<a id="voc-comment-analysis"></a>

#### 评论逐条打标与Excel统计

技能入口：[voc-comment-analysis](<voc-comment-analysis/SKILL.md>)

- **功能**：逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。
- **准备资料**：评论表、ASIN及自家/竞品区分；Listing功能对比需Listing数据，缺失时明确标记。
- **交付内容**：VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。
- **调用示例**：用 `$voc-comment-analysis`：把这些评论逐条标注，分开统计汽车/摩托车载体与音响/照明系统，生成Excel。
- **何时选它 / 边界**：适合要逐条明细和统计表；不自动把痛点变成产品卖点，不把不同维度拼成无证据场景。

<a id="voc-insight"></a>

#### 任务失败与买前疑虑洞察（Beta）

技能入口：[voc-insight](<voc-insight/SKILL.md>)

- **功能**：围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。
- **准备资料**：评论、问答、图片评论、Listing证据；也可提供待验证任务链或产品假设。
- **交付内容**：分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。
- **调用示例**：用 `$voc-insight`：判断买家真正担心的是接头压不好还是防水看不见，用评论证据验证并说明缺口。
- **何时选它 / 边界**：当前为Beta方法技能；证据不足会降级，不代替SKU配比、包装、供应商或定价执行方案。

<a id="review-analyzer-v3"></a>

#### VOC到Listing、图片与A+完整方案

技能入口：[review-analyzer-v3](<review-analyzer-v3/SKILL.md>)

- **功能**：联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。
- **准备资料**：评论库与目标产品范围；完整方案还需竞品Listing、图片、A+、问答等资料及相应接口。
- **交付内容**：18章交互HTML报告、P0/P1/P2动作、图片策略、A+计划及Listing文案。
- **调用示例**：用 `$review-analyzer-v3`：把评论和竞品页面一起分析，交付VOC报告、图片表达方案与A+内容计划。
- **何时选它 / 边界**：适合需要从评论走到运营物料的完整任务；资料不齐时不能假装做过完整竞品视觉验证。

### 关键词资产与搜索表现

<a id="keyword-asset-library"></a>

#### 产品线关键词资产库

技能入口：[keyword-asset-library](<keyword-asset-library/SKILL.md>)

- **功能**：合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。
- **准备资料**：产品表、Listing表、广告推广商品报告、搜索词报告及SellerSprite MCP。
- **交付内容**：13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。
- **调用示例**：用 `$keyword-asset-library`：给这条产品线建立可供SEO、广告和新品扩展共同使用的关键词资产库。
- **何时选它 / 边界**：适合长期产品线资产沉淀；仅做首轮广告选词可用hanna-keyword-research。

<a id="sqp-brand-analysis"></a>

#### SQP品牌搜索表现周报

技能入口：[sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>)

- **功能**：比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。
- **准备资料**：Amazon SQP周CSV；至少两周才可做周环比，运行脚本需pandas和matplotlib。
- **交付内容**：Markdown报告、分析CSV和趋势PNG。
- **调用示例**：用 `$sqp-brand-analysis`：对比最近4周SQP，找出品牌份额下滑词以及相对大盘逆势上涨的词。
- **何时选它 / 边界**：需要SQP而非普通广告ST报表；脚本中的比率是筛选口径，不代表自然增量或因果效果。

<a id="ecommerce-related-traffic-optimizer"></a>

#### 关联流量地图与多ASIN分工

技能入口：[ecommerce-related-traffic-optimizer](<ecommerce-related-traffic-optimizer/SKILL.md>)

- **功能**：从搜索意图、替代与互补关系梳理流量路径，结合Listing、广告和同产品线ASIN分工找缺口。
- **准备资料**：单个或多个ASIN/链接、站点、产品事实、关键词或广告数据；部分步骤依赖原项目规则文件。
- **交付内容**：关联流量地图、关键词矩阵、页面修改建议、广告结构和分ASIN行动卡。
- **调用示例**：用 `$ecommerce-related-traffic-optimizer`：分析这5个同类ASIN的流量重叠，给每个产品划分关键词领地并找互补流量。
- **何时选它 / 边界**：偏全链路策略与产品线分工；详细文案或否词需对应专门技能及可用资源。

### Listing文案与本地化

<a id="amazon-listing-generator"></a>

#### 从关键词到完整上架内容包

技能入口：[amazon-listing-generator](<amazon-listing-generator/SKILL.md>)

- **功能**：从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。
- **准备资料**：关键词/ASIN、真实产品规格与市场资料；完整流程依赖项目资源和相关数据接口。
- **交付内容**：标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。
- **调用示例**：用 `$amazon-listing-generator`：从这个关键词和产品规格开始，先做定位与竞品研究，再生成完整美国站上架内容。
- **何时选它 / 边界**：适合从零做全案；正式索引标记有依赖待核，原技能中的字符规则执行前需按站点与类目核实。

<a id="listing-optimizer"></a>

#### 已有Listing诊断与重写

技能入口：[listing-optimizer](<listing-optimizer/SKILL.md>)

- **功能**：按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。
- **准备资料**：已有Listing文本/链接/ASIN，产品事实与目标关键词；竞品数据按需补充。
- **交付内容**：英文优化文案、中文逐模块诊断和HTML汇总。
- **调用示例**：用 `$listing-optimizer`：诊断这个父体和三个子体的标题、五点与搜索词，再按确认方向输出重写版。
- **何时选它 / 边界**：适合已有页面的逐模块改进；诊断与重写有阶段安排，不等于自动发布。

<a id="amazon-listing-writer"></a>

#### 围绕买家问题写Listing

技能入口：[amazon-listing-writer](<amazon-listing-writer/SKILL.md>)

- **功能**：把买家问题转成直接答案，再分配到标题、五点、描述和搜索词等模块。
- **准备资料**：产品真实规格、买家问题、竞品痛点、品牌语气和目标词。
- **交付内容**：以问答语义组织的Listing文案及模块布局建议。
- **调用示例**：用 `$amazon-listing-writer`：围绕买家最关心的兼容性、规格和使用场景，为这个产品写英文Listing。
- **何时选它 / 边界**：偏文案写法与模块分工；技能中关于算法和重复词的主张是其方法框架，不当成已独立核实的平台规则。

<a id="amz-title-optimize"></a>

#### 标题压缩与关键词重构

技能入口：[amz-title-optimize](<amz-title-optimize/SKILL.md>)

- **功能**：结合卖家精灵关键词数据，选择核心词与属性，重构标题和商品亮点。
- **准备资料**：原标题、真实规格、目标站点及SellerSprite MCP数据。
- **交付内容**：CTR/SEO两个标题版本、Item Highlights、Search Terms建议与关键词分层。
- **调用示例**：用 `$amz-title-optimize`：只优化这个美国站标题，保留准确规格，给点击导向和搜索导向两个版本。
- **何时选它 / 边界**：只改标题时优先选它；原技能采用75/125字符口径，需先核实本次站点与类目要求。

<a id="doubao-listing-localization"></a>

#### 多平台Listing本地化与商品诊断

技能入口：[doubao-listing-localization](<doubao-listing-localization/SKILL.md>)

- **功能**：跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。
- **准备资料**：目标国家/语言/平台、产品事实、原页面或供应商资料；诊断需Seller Center等可用证据。
- **交付内容**：本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。
- **调用示例**：用 `$doubao-listing-localization`：把这份中文商品资料转成日本站表达，并检查属性、变体和页面可售问题。
- **何时选它 / 边界**：适合跨站点或跨平台迁移；平台规则应查官方资料，不能套用统一的美国站文案规范。

### Alexa for Shopping与AI购物内容审计

<a id="amazon-ai-listing-auditor"></a>

#### Listing通用AI购物可读性体检

技能入口：[amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>)

- **功能**：兼顾SEO、转化和AI问答，检查购物助手是否能准确理解、概括和比较产品。
- **准备资料**：Amazon链接、截图或Listing文本；产品事实与图片、问答等资料按可用范围提供。
- **交付内容**：页面评分卡、问题诊断、修改建议及FAQ/Q&A内容，按任务可重写文案。
- **调用示例**：用 `$amazon-ai-listing-auditor`：检查这份页面是否能让AI购物助手说清产品规格、适用对象和购买理由。
- **何时选它 / 边界**：适合直接依据页面内容检查AI购物问答准备度；评分不证明实际推荐率提升。

<a id="amazon-listing-intent-auditor"></a>

#### 六类搜索意图与购买路径审计

技能入口：[amazon-listing-intent-auditor](<../../curated/overrides/amazon-listing-intent-auditor/SKILL.md>)

- **功能**：检查规格细化、泛化、等同、替代、互补和无关六类搜索转换，定位页面与流量错位。
- **准备资料**：Listing、站点、品类、产品事实与关键词；竞品和广告结构可补充。
- **交付内容**：搜索路径图、意图覆盖诊断、评分与优化路线。
- **调用示例**：用 `$amazon-listing-intent-auditor`：检查这个Listing是否覆盖规格词、替代品和配件需求，画出买家的搜索路径。
- **何时选它 / 边界**：偏搜索意图路径；正式入口位于curated/overrides，目录名为3.检查listing搜索意图-意图打分的是保留包。

### 亚马逊广告投放与优化

<a id="hanna-amazon-ads"></a>

#### Hanna广告运营总入口

技能入口：[hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>)

- **功能**：对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。
- **准备资料**：业务目标、商品阶段、站点、利润与广告/销售报表，按任务提供。
- **交付内容**：诊断路径、测算、实验方案和带适用条件的动作清单。
- **调用示例**：用 `$hanna-amazon-ads`：用Hanna方法诊断这条链接的广告，先判断是流量、转化、预算还是结构问题。
- **何时选它 / 边界**：不确定用哪个Hanna子技能时先选它；课程方法不是自动调广告，也不把固定天数或点击数当通用阈值。

<a id="hanna-keyword-research"></a>

#### 广告词库与词根测试池

技能入口：[hanna-keyword-research](<hanna-keyword-research/SKILL.md>)

- **功能**：结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。
- **准备资料**：核心词、产品事实、同赛道ASIN、真实关键词/搜索词数据。
- **交付内容**：去重分层词库、词根表现与测试候选队列。
- **调用示例**：用 `$hanna-keyword-research`：给新品建广告词库，区分核心、属性和场景词，并安排小规模测试。
- **何时选它 / 边界**：适合广告选词与探索；不能把人工组合词当成真实搜索记录，长期产品线资产表选keyword-asset-library。

<a id="hanna-new-product-launch"></a>

#### 新品广告架构与测试节奏

技能入口：[hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>)

- **功能**：为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。
- **准备资料**：新品状态、目标订单口径、售价利润、库存，以及可追溯CVR/CPC或明确情景。
- **交付内容**：首轮广告结构、预算情景、测试安排与进度检查点。
- **调用示例**：用 `$hanna-new-product-launch`：这个新品还没稳定出单，帮我设计首轮广告测试和预算情景。
- **何时选它 / 边界**：适合从零测试；成熟赢家迁移选res-per-migration，突发异常选scenario-triage。

<a id="hanna-res-per-migration"></a>

#### 探索流量转入精细投放

技能入口：[hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>)

- **功能**：把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。
- **准备资料**：词级/ASIN级成熟表现、源RES与目标PER结构、归因与预算背景。
- **交付内容**：迁移候选、验证步骤、源否定审核及回滚条件。
- **调用示例**：用 `$hanna-res-per-migration`：这些搜索词已稳定出单，规划从自动/探索活动迁到精细活动，避免断流。
- **何时选它 / 边界**：先验证新PER获量与表现，再考虑源RES精否；首次测试不是迁移。

<a id="hanna-acos-diagnosis"></a>

#### ACoS升高与花费无单诊断

技能入口：[hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>)

- **功能**：拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。
- **准备资料**：同口径广告报表、价格/利润、归因周期、商品与核心流量背景。
- **交付内容**：原因拆解、需补证据、核心保护和优先级动作。
- **调用示例**：用 `$hanna-acos-diagnosis`：最近ACoS从可接受变成亏损，判断是点击贵了、转化掉了还是流量结构变了。
- **何时选它 / 边界**：负责先定位原因；具体批量否词选negative-keyword-optimizer，竞价和预算实验可走Hanna总入口。

<a id="hanna-growth-plan"></a>

#### 稳定老品广告拓量

技能入口：[hanna-growth-plan](<hanna-growth-plan/SKILL.md>)

- **功能**：在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。
- **准备资料**：成熟产品表现、核心贡献、增长目标、利润/库存和可用探索预算。
- **交付内容**：核心保护、探索预算边界、流量扩展与复测计划。
- **调用示例**：用 `$hanna-growth-plan`：核心广告已稳定但单量到瓶颈，帮我扩中长尾和ASIN流量，并控制试错成本。
- **何时选它 / 边界**：适合稳定老品增量；按月拆父子体目标和利润表时再用业绩计划模板。

<a id="hanna-scenario-triage"></a>

#### 断货、促销与转化突变排查

技能入口：[hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>)

- **功能**：遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。
- **准备资料**：异常发生时间、库存/可售、价格促销、页面变化、广告与转化数据。
- **交付内容**：异常分支判断、停损安排、恢复条件与复测计划。
- **调用示例**：用 `$hanna-scenario-triage`：补货后广告有点击却不出单，按可售、归因和转化漏斗帮我排查并制定恢复步骤。
- **何时选它 / 边界**：适合事件触发的异常；日常ACoS治理和正常新品建架构用对应子技能。

<a id="negative-keyword-optimizer"></a>

#### 搜索词与ASIN否定建议

技能入口：[negative-keyword-optimizer](<negative-keyword-optimizer/SKILL.md>)

- **功能**：结合产品相关性、利润和投放阶段分析ST报表，分级筛选否定词与否定商品，做词根复核。
- **准备资料**：搜索词报告或候选清单、产品规格、售价/毛利、投放目标及自有品牌ASIN信息。
- **交付内容**：分级否词/否ASIN建议、理由、否定类型与层级及保护项。
- **调用示例**：用 `$negative-keyword-optimizer`：分析这份SP搜索词报告，列出应否、观察和保留的词，并解释经济依据。
- **何时选它 / 边界**：适合明确要做否词清单；与Hanna的否词审计有重叠，应校准本次条件，不能机械叠加不同技能阈值。

### Bundle组套内容与主图

<a id="amazon-bundle-image-composer"></a>

#### 白底产品图拼成Bundle主图

技能入口：[amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>)

- **功能**：用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。
- **准备资料**：按分组命名规则准备的产品白底图片、布局需求；运行需Python与Pillow。
- **交付内容**：2000×2000白底JPG组合主图。
- **调用示例**：用 `$amazon-bundle-image-composer`：把这些端子和工具的白底图按组拼成Bundle主图，保留原包装文字。
- **何时选它 / 边界**：只做现有素材合成；生活方式场景、产品重绘或Listing文案需其他流程。

<a id="amazon-bundle-automation"></a>

#### 飞书驱动的Bundle图文流程

技能入口：[amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>)

- **功能**：读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。
- **准备资料**：配置好的飞书Base与字段、ASIN组、Amazon页面访问及原项目合成脚本。
- **交付内容**：Bundle主图、标题、Item Highlights、五点与飞书字段更新。
- **调用示例**：用 `$amazon-bundle-automation`：根据这张飞书表的ASIN组生成Bundle图和文案，并写回指定Bundle字段。
- **何时选它 / 边界**：适合已有组套方案后的图文执行；不代替组套产品验证，回写需当前任务授权及可用飞书接口。

### 业绩计划与库存清货

<a id="artifact-template-amazon-performance-plan"></a>

#### 月度业绩与广告预算计划表

技能入口：[artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>)

- **功能**：把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。
- **准备资料**：目标月份、父子体关系、历史销售/广告/利润、库存与计划工作簿或参考模板。
- **交付内容**：可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。
- **调用示例**：用 `$artifact-template-amazon-performance-plan`：按这些历史报表，给下个月拆父子体目标、B/C端SP/SB预算和广告后订单毛利。
- **何时选它 / 边界**：适合整月目标与经营预算；预算测算以效率和容量为条件，不保证达标，不直接调整真实广告。

<a id="amazon-clearance-jp-us"></a>

#### 日本/美国逐SKU清货与弃置测算

技能入口：[amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>)

- **功能**：比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。
- **准备资料**：JP/US SKU库存、单件包装尺寸重量、采购头程、售价费用、销量与计划截止日。
- **交付内容**：逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。
- **调用示例**：用 `$amazon-clearance-jp-us`：比较这批日本和美国库存提前弃置、按原速卖和增投清完，给出每个SKU的亏损与操作上限。
- **何时选它 / 边界**：适合带截止日、仓储和弃置成本的完整测算；费用需核对当期规则，计算不等于执行弃置。

<a id="clearance-sales-boost"></a>

#### 清货渠道快速回款对比

技能入口：[clearance-sales-boost](<clearance-sales-boost/SKILL.md>)

- **功能**：比较Outlet、Coupon加广告、正常销售、FBA清货与移除等通道的回收和损失。
- **准备资料**：产品成本/售价/FBA费、库存与日销；Outlet资格和原项目配置按需提供。
- **交付内容**：按产品的渠道对比表与项目HTML报告，原技能使用JPY口径。
- **调用示例**：用 `$clearance-sales-boost`：快速比较这些滞销品做Outlet、Coupon加广告还是FBA清货，哪个能多回款。
- **何时选它 / 边界**：原流程带固定费率、周期和历史店铺参数，需先更新；完整JP/US截止清货测算优先amazon-clearance-jp-us。

### 页面监控与新品准备度

<a id="amazon-listing-monitor"></a>

#### ASIN页面变化监控系统

技能入口：[amazon-listing-monitor](<../../curated/overrides/amazon-listing-monitor/SKILL.md>)

- **功能**：搭建定时采集与基线对比流程，监控标题、价格、五点、可售、卖家、类目、变体等变化。
- **准备资料**：ASIN清单、飞书配置、GitHub Actions及外部定时触发环境。
- **交付内容**：监控脚本/部署配置、变化记录与飞书提醒机制。
- **调用示例**：用 `$amazon-listing-monitor`：给这批ASIN搭一个每天检查标题、价格和可售变化的监控，并配置飞书提醒。
- **何时选它 / 边界**：这是建设监控系统的技能，不表示监控已启用；正式入口在curated/overrides，实际提醒需明确配置与授权。

<a id="notable-arrivals-checker"></a>

#### 新品展示机会准备度检查

技能入口：[notable-arrivals-checker](<notable-arrivals-checker/SKILL.md>)

- **功能**：从同类热门产品结构、点击吸引力、转化准备和冷启动动量，检查新品展示机会的准备程度。
- **准备资料**：新品ASIN/页面、上线时间、同类竞品与可用销售/流量/互动证据。
- **交付内容**：准备度评分、缺口、页面/优惠建议及7天/30天行动计划。
- **调用示例**：用 `$notable-arrivals-checker`：检查这个新品的Notable Arrivals准备情况，指出证据缺口和下阶段动作。
- **何时选它 / 边界**：技能的100分模型是卖家侧诊断框架，不是官方获标门槛、概率估计或获标保证。

### 活动、站外内容与跨境配套

<a id="doubao-ecommerce-proposal"></a>

#### 电商活动完整策划方案

技能入口：[doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>)

- **功能**：围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。
- **准备资料**：平台、品类、活动节点、目标、预算、库存、价格权限、历史资料与品牌素材。
- **交付内容**：包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。
- **调用示例**：用 `$doubao-ecommerce-proposal`：为黑五做一份Amazon站内外联动活动方案，按货品、优惠、预算和库存拆解。
- **何时选它 / 边界**：适合完整活动策划；只改Listing、做一张图片或算单个广告出价时不用它。

<a id="doubao-cross-border-growth-content"></a>

#### 跨境短视频与达人内容运营

技能入口：[doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>)

- **功能**：基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。
- **准备资料**：目标市场/渠道、真实规格卖点、可用素材、授权/优惠信息与内容目标。
- **交付内容**：脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。
- **调用示例**：用 `$doubao-cross-border-growth-content`：给美国站这款产品做3条UGC脚本和达人Brief，所有性能说法都要有资料支持。
- **何时选它 / 边界**：主责内容生产；纯预算、竞价、扩量和停投决策只做证据检查，详细广告动作使用广告技能。

<a id="doubao-ecommerce-compliance-tax-logistics"></a>

#### 跨境合规、税务与物流风险梳理

技能入口：[doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>)

- **功能**：按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。
- **准备资料**：产品事实、目的国、平台、履约方式；发票、装箱单、报价、认证资料按具体任务提供。
- **交付内容**：风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。
- **调用示例**：用 `$doubao-ecommerce-compliance-tax-logistics`：检查这批五金配件发往美国FBA需要哪些合规和清关资料，并复核报价与落地成本。
- **何时选它 / 边界**：属于跨境配套；税务、法规与费用需核对当前权威资料，不把方法建议当最终法律认定。

## 本次新增：Zach作者原版

<a id="zach-product-research"></a>

### Sorftime选品调研与完整报告

- Skill：`zach-product-research`（Zach原版）
- 输入：品类关键词、目标站点、预算与成本假设；Sorftime账号及MCP接口。
- 交付：市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。
- 验证与依赖：已通过作者示例渲染校验；当前会话无Sorftime工具，在线采集尚待连接。

示例：用zach-product-research调研美国站便携风扇，先确认Sorftime数据与成本参数。

<a id="zach-feature-demand-validator"></a>

### 评论、搜索与社区交叉验证功能需求

- Skill：`zach-feature-demand-validator`（Zach原版）
- 输入：品类或ASIN、待验证功能、站点；Sorftime数据或可追溯评论证据包及公开搜索资料。
- 交付：需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。
- 验证与依赖：评论证据包解析已运行；三路真实采集和整份需求判断未执行。

示例：用zach-feature-demand-validator验证便携风扇可换电池功能的需求。

<a id="zach-search-term-analyzer"></a>

### BA热门搜索词与自家ASIN份额分析

- Skill：`zach-search-term-analyzer`（Zach原版）
- 输入：Brand Analytics Top Search Terms原始CSV、自家ASIN；可选品类词表与阈值。
- 交付：场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。
- 验证与依赖：本地脚本和合成BA报表验证；BA份额系数不等于实际CVR，阈值为作者默认。

示例：用zach-search-term-analyzer分析这份BA周报，自家ASIN为B012345678。

<a id="zach-search-term-report-analyzer"></a>

### 广告搜索词清洗、分类与决策报告

- Skill：`zach-search-term-report-analyzer`（Zach原版）
- 输入：SP/SB/SD搜索词CSV或Excel、单个ASIN、品牌、目标ACoS；Listing快照可选。
- 交付：词根分类工作簿、明细CSV、否词候选、报告、HTML操作台与运行JSON。
- 验证与依赖：作者107项本地测试通过；语义分类需AI或人工完成，输出候选不直接改广告。

示例：用zach-search-term-report-analyzer分析搜索词报告，品牌Example，目标ACoS20%。

<a id="zach-listing-health-checker"></a>

### Listing前台巡检与搜索可见性检查

- Skill：`zach-listing-health-checker`（Zach原版）
- 输入：ASIN列表、站点；期望卖家、关键词与输出目录可选。
- 交付：前台价格、购物车、卖家、配送、排名等检查结果及关键词可见性报告。
- 验证与依赖：CLI与离线解析检查；真实Amazon访问可能受地区、验证码和页面结构影响，未宣称在线巡检跑通。

示例：用zach-listing-health-checker检查这些ASIN的购物车和配送状态。

<a id="zach-sif-cvr-threshold-analyzer"></a>

### 业务日报与SIF排名联合测算预警阈值

- Skill：`zach-sif-cvr-threshold-analyzer`（Zach原版）
- 输入：单ASIN日级业务报表、SIF日级关键词缓存；核心词、起投日可选。
- 交付：候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。
- 验证与依赖：作者5项本地测试通过，含样例端到端；真实分析仍需SIF缓存和业务报表。

示例：用zach-sif-cvr-threshold-analyzer分析这份业务日报与SIF缓存。

<a id="zach-seller-skill-creator"></a>

### 把卖家工作流程编成可复用Skill

- Skill：`zach-seller-skill-creator`（Zach原版）
- 输入：重复性运营流程、业务目标、步骤、方法、触发方式、输出要求与样例。
- 交付：Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。
- 验证与依赖：UTF-8模式自校验通过；六问引导可用，Claude/API描述优化链尚未实测。

示例：用zach-seller-skill-creator把我的每周广告复盘流程写成Skill。

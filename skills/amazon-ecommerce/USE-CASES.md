# 36项Skill：功能、资料与调用示例

[返回任务分类](README.md) · [结构化目录](catalog.zh-CN.json)

每项只有一个主分类；跨场景用途在说明中保留。来源和验证沿用记录，分类调整不代表新增安装或真实业务验证。

<a id="compare"></a>

## 相似技能怎么选

| 想区分的任务 | 对应入口 | 怎么选 |
|---|---|---|
| 选品方向 / 市场进入 / 已有竞品表 | [doubao-product-selection](<doubao-product-selection/SKILL.md>) / [zach-product-research](<zach-product-research/SKILL.md>) / [competitive-analysis](<competitive-analysis/SKILL.md>) | 分别对应方向初筛、Sorftime深度调研、已有Excel对比；按已有资料选择，不强制串行。 |
| 功能要不要做 / 产品该怎么定义 | [zach-feature-demand-validator](<zach-feature-demand-validator/SKILL.md>) / [voc-product-strategist](<voc-product-strategist/SKILL.md>) | 前者验证一个功能需求；后者用评论证据形成定位、SKU和组套候选。 |
| 飞书痛点 / 逐条Excel / 疑虑洞察 / 内容全案 | [amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>) / [voc-comment-analysis](<voc-comment-analysis/SKILL.md>) / [voc-insight](<voc-insight/SKILL.md>) / [review-analyzer-v3](<review-analyzer-v3/SKILL.md>) | 按数据位置与交付深度选择，四项不要求每次全跑。 |
| 产品线词库 / 广告测试词库 | [keyword-asset-library](<keyword-asset-library/SKILL.md>) / [hanna-keyword-research](<hanna-keyword-research/SKILL.md>) | 前者维护跨ASIN长期资产和分工；后者为本次广告探索安排词与词根测试。 |
| BA / SQP / 广告搜索词报表 | [zach-search-term-analyzer](<zach-search-term-analyzer/SKILL.md>) / [sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>) / [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) | 分别看市场热门词份额、品牌搜索漏斗、实际付费投放；不能互换报表。 |
| 从零做页面 / 优化旧页面 / 只做内容审计 / 本地化 | [amazon-listing-generator](<amazon-listing-generator/SKILL.md>) / [listing-optimizer](<listing-optimizer/SKILL.md>) / [amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>) / [doubao-listing-localization](<doubao-listing-localization/SKILL.md>) | 分别负责内容规划、改写、证据与意图检查、跨语言/市场适配。 |
| 查ACoS原因 / 筛搜索词动作 | [hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>) / [zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>) | 前者拆成本与贡献来源；后者处理报表、逐词证据、否定范围和CPA测试预算。 |
| 首轮新品测试 / 迁移已有赢家 / 稳定老品扩量 | [hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>) / [hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>) / [hanna-growth-plan](<hanna-growth-plan/SKILL.md>) | 按商品和词的真实阶段选，不用未验证词冒充赢家。 |
| 只拼主图 / 飞书组套图文 / 站外视频达人素材 | [amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>) / [amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>) / [doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>) | 输出与运行条件不同：本地图片、飞书流程、站外内容。 |
| 月度业绩 / 节点活动 / 库存清退 | [artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>) / [doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>) / [amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>) | 分别计划常规经营目标、专项活动、逐SKU清货与弃置。 |
| 页面状态 / 转化与排名风险 | [amazon-listing-monitor](<amazon-listing-monitor/SKILL.md>) / [zach-sif-cvr-threshold-analyzer](<zach-sif-cvr-threshold-analyzer/SKILL.md>) | 前者检查前台可见状态与变化；后者用业务日报和SIF历史缓存回测关联。 |


产品经济测算与样品验收可直接接收五套VOC中的有效证据；已有产品定义时不要求再跑voc-product-strategist，也不要求五套全跑。

## 全部36项功能卡

<a id="selection"></a>

## 选品与产品开发（7项）

### 方向初筛

<a id="doubao-product-selection"></a>

#### 选品与品类机会筛选

入口：[doubao-product-selection](<doubao-product-selection/SKILL.md>)

- **什么时候用**：还没有确定品类，先比较多个生意方向。
- **具体功能**：结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。
- **需要资料**：预算、目标平台、货源优势、经验与品类偏好。
- **交付内容**：3–5个候选品类、五维评分、切入建议与风险。
- **调用示例**：用 `$doubao-product-selection`：我有10万元预算和五金工厂资源，想做美国站，帮我筛选细分品类。
- **使用边界**：适合先选赛道；不是单个ASIN的详细广告计划，推荐需验证供应链和小批量测试。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 市场与竞品调研

<a id="zach-product-research"></a>

#### Sorftime市场调研与选品评估

入口：[zach-product-research](<zach-product-research/SKILL.md>)

- **什么时候用**：已经选定方向，需要用Sorftime判断市场是否值得进入。
- **具体功能**：通过Sorftime采集市场与竞品数据，标注产品属性、交叉比较供给，结合成本假设评估进入机会。
- **需要资料**：品类关键词、目标站点、预算与成本假设；Sorftime账号及MCP接口。
- **交付内容**：市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。
- **调用示例**：用 `$zach-product-research`：用zach-product-research调研美国站便携风扇，先确认Sorftime数据与成本参数。
- **使用边界**：已通过作者示例渲染校验；当前会话无Sorftime工具，在线采集尚待连接。
- **来源**：Zach原版；收录、安装、离线验证与实际业务效果分别判断。

<a id="competitive-analysis"></a>

#### 竞品调研与对比报告

入口：[competitive-analysis](<competitive-analysis/SKILL.md>)

- **什么时候用**：已有竞品Excel，想横向比较竞争格局和机会。
- **具体功能**：解析竞品表，结合关键词和可用评论，比较竞品结构和机会。
- **需要资料**：竞品Excel、产品关键词；评论Excel可选，关键词接口按环境接入。
- **交付内容**：HTML与Excel竞品报告。
- **调用示例**：用 `$competitive-analysis`：根据这份竞品表和评论表，分析hose clamp pliers的竞争格局。
- **使用边界**：适合有竞品清单时做横向调研；仅想逐条分析评论时选VOC类。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 需求验证与产品定义

<a id="zach-feature-demand-validator"></a>

#### 新功能需求验证：评论、搜索与社区

入口：[zach-feature-demand-validator](<zach-feature-demand-validator/SKILL.md>)

- **什么时候用**：想加某个功能，需要先确认消费者是否真的在意。
- **具体功能**：交叉核对评论、关键词和社区中的需求证据，判断某项微创新是否值得继续验证与开发。
- **需要资料**：品类或ASIN、待验证功能、站点；Sorftime数据或可追溯评论证据包及公开搜索资料。
- **交付内容**：需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。
- **调用示例**：用 `$zach-feature-demand-validator`：用zach-feature-demand-validator验证便携风扇可换电池功能的需求。
- **使用边界**：评论证据包解析已运行；三路真实采集和整份需求判断未执行。
- **来源**：Zach原版；收录、安装、离线验证与实际业务效果分别判断。

<a id="voc-product-strategist"></a>

#### 从评论到产品定位与组套开发

入口：[voc-product-strategist](<voc-product-strategist/SKILL.md>)

- **什么时候用**：有评论证据，想决定产品定位、SKU或组套结构。
- **具体功能**：从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。
- **需要资料**：评论数据、产品范围；已有规格、购物篮或测试证据可补充。
- **交付内容**：评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。
- **调用示例**：用 `$voc-product-strategist`：从这批竞品评论中判断，是否值得做端子加压接工具套装，哪些规格还需要验证。
- **使用边界**：面向产品开发；不把评论频次当市场需求量，也不直接生成可发布Listing。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 经济性、供应商与样品验证

<a id="amazon-product-economics"></a>

#### 产品经济性与首批投资测算

- **入口**：[amazon-product-economics](amazon-product-economics/SKILL.md)
- **什么时候用**：需要决定产品能否盈利、广告能花多少或首批占用多少资金。
- **资料**：站点、币种、成交收入、逐项成本、广告CVR、报价、MOQ、交期与首批数量；未知单列。
- **交付**：三情景经济测算JSON/CSV、现金支付节点、缺口和投资条件。
- **示例**：按供应商报价和保守/基准/乐观假设，计算目标CPA、允许CPC和首批资金占用。
- **边界**：离线计算已验证；不查询实时FBA，不推断真实销量，不替代专利、准入与样品验收。

<a id="amazon-product-sample-validation"></a>

#### 产品规格、供应商打样与验收

- **入口**：[amazon-product-sample-validation](amazon-product-sample-validation/SKILL.md)
- **什么时候用**：已有产品方向，需要打样、供应商比较、测试或小批量验收。
- **资料**：产品定义与证据锚点、规格版本、BOM、报价、任务测试协议和实测记录。
- **交付**：规格/BOM、报价对比、样品验收JSON/CSV、整改记录与小批量验收条件。
- **示例**：把已有VOC产品定义转成工厂规格，对比同规格报价并核对样品是否达到验收门槛。
- **边界**：不新增评论分析；离线核对不等于物理实验、法规认证、供应商背书或量产批准。

<a id="voc"></a>

## 评论分析与买家洞察（4项）

### 评论取证与统计

<a id="amazon-voc-analysis"></a>

#### 飞书竞品评论与痛点溯源

入口：[amazon-voc-analysis](<amazon-voc-analysis/SKILL.md>)

- **什么时候用**：评论存在飞书，需要追溯具体痛点和对应ASIN。
- **具体功能**：从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。
- **需要资料**：飞书/Lark多维表格评论库、ASIN与品牌归属；需要对应访问能力。
- **交付内容**：可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。
- **调用示例**：用 `$amazon-voc-analysis`：分析飞书里的竞品评论，并把最严重痛点细化到部件与具体失效机制。
- **使用边界**：适合飞书评论库和可追溯查询；不是新品SKU决策的最终审批。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="voc-comment-analysis"></a>

#### 评论逐条打标与Excel统计

入口：[voc-comment-analysis](<voc-comment-analysis/SKILL.md>)

- **什么时候用**：需要每条评论的翻译、标签和可核对的Excel统计。
- **具体功能**：逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。
- **需要资料**：评论表、ASIN及自家/竞品区分；Listing功能对比需Listing数据，缺失时明确标记。
- **交付内容**：VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。
- **调用示例**：用 `$voc-comment-analysis`：把这些评论逐条标注，分开统计汽车/摩托车载体与音响/照明系统，生成Excel。
- **使用边界**：适合要逐条明细和统计表；不自动把痛点变成产品卖点，不把不同维度拼成无证据场景。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 深度洞察与运营方案

<a id="voc-insight"></a>

#### 任务失败与买前疑虑洞察（Beta）

入口：[voc-insight](<voc-insight/SKILL.md>)

- **什么时候用**：想理解买家任务为什么失败，以及买前有哪些疑虑。
- **具体功能**：围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。
- **需要资料**：评论、问答、图片评论、Listing证据；也可提供待验证任务链或产品假设。
- **交付内容**：分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。
- **调用示例**：用 `$voc-insight`：判断买家真正担心的是接头压不好还是防水看不见，用评论证据验证并说明缺口。
- **使用边界**：当前为Beta方法技能；证据不足会降级，不代替SKU配比、包装、供应商或定价执行方案。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="review-analyzer-v3"></a>

#### VOC到Listing、图片与A+完整方案

入口：[review-analyzer-v3](<review-analyzer-v3/SKILL.md>)

- **什么时候用**：需要把评论洞察进一步落成Listing、图片和A+方案。
- **具体功能**：联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。
- **需要资料**：评论库与目标产品范围；完整方案还需竞品Listing、图片、A+、问答等资料及相应接口。
- **交付内容**：按资料与任务生成VOC交互HTML、证据台账、动作建议、图片/A+策略及Listing方案；不强制固定章节数。
- **调用示例**：用 `$review-analyzer-v3`：把评论和竞品页面一起分析，交付VOC报告、图片表达方案与A+内容计划。
- **使用边界**：可复用代码、规则与模板已恢复并完成离线合成测试。仍需本次资料和模型环境；在线采集、飞书及完整业务产出未验证。历史字符政策需按站点类目核实。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="search"></a>

## 关键词资产与搜索数据（3项）

### 产品线词库

<a id="keyword-asset-library"></a>

#### 产品线关键词资产库

入口：[keyword-asset-library](<keyword-asset-library/SKILL.md>)

- **什么时候用**：多个ASIN需要共用词库、分工词群并找覆盖缺口。
- **具体功能**：合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。 支持多ASIN词群分工、覆盖缺口与互补流量矩阵。
- **需要资料**：产品表、Listing表、广告推广商品报告、搜索词报告及SellerSprite MCP。
- **交付内容**：13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。
- **调用示例**：用 `$keyword-asset-library`：给这条产品线建立可供SEO、广告和新品扩展共同使用的关键词资产库。
- **使用边界**：适合长期产品线资产沉淀；仅做首轮广告选词可用hanna-keyword-research。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 搜索报表

<a id="zach-search-term-analyzer"></a>

#### BA热门搜索词与ASIN份额分析

入口：[zach-search-term-analyzer](<zach-search-term-analyzer/SKILL.md>)

- **什么时候用**：手里是BA Top Search Terms，想看热词市场和点击/购买份额。
- **具体功能**：按自家ASIN是否进入点击TOP3区分存量经营与市场进入，分析热词竞争结构及点击/转化份额。
- **需要资料**：Brand Analytics Top Search Terms原始CSV、自家ASIN；可选品类词表与阈值。
- **交付内容**：场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。
- **调用示例**：用 `$zach-search-term-analyzer`：用zach-search-term-analyzer分析这份BA周报，自家ASIN为B012345678。
- **使用边界**：本地脚本和合成BA报表验证；BA份额系数不等于实际CVR，阈值为作者默认。
- **来源**：Zach原版；收录、安装、离线验证与实际业务效果分别判断。

<a id="sqp-brand-analysis"></a>

#### SQP品牌搜索表现周报

入口：[sqp-brand-analysis](<sqp-brand-analysis/SKILL.md>)

- **什么时候用**：手里是SQP，想看品牌搜索漏斗和周变化。
- **具体功能**：比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。
- **需要资料**：Amazon SQP周CSV；至少两周才可做周环比，运行脚本需pandas和matplotlib。
- **交付内容**：Markdown报告、分析CSV和趋势PNG。
- **调用示例**：用 `$sqp-brand-analysis`：对比最近4周SQP，找出品牌份额下滑词以及相对大盘逆势上涨的词。
- **使用边界**：需要SQP而非普通广告ST报表；脚本中的比率是筛选口径，不代表自然增量或因果效果。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="listing"></a>

## Listing制作、审计与本地化（4项）

### 生成与优化

<a id="amazon-listing-generator"></a>

#### 从关键词到完整上架内容包

入口：[amazon-listing-generator](<amazon-listing-generator/SKILL.md>)

- **什么时候用**：新产品需要从关键词和属性规划完整上架内容。
- **具体功能**：从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。
- **需要资料**：关键词/ASIN、真实产品规格与市场资料；完整流程依赖项目资源和相关数据接口。
- **交付内容**：标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。
- **调用示例**：用 `$amazon-listing-generator`：从这个关键词和产品规格开始，先做定位与竞品研究，再生成完整美国站上架内容。
- **使用边界**：可复用代码、规则与模板已恢复并完成离线合成测试。仍需本次资料和模型环境；在线采集、飞书及完整业务产出未验证。历史字符政策需按站点类目核实。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="listing-optimizer"></a>

#### 已有Listing诊断与重写

入口：[listing-optimizer](<listing-optimizer/SKILL.md>)

- **什么时候用**：已有Listing需要诊断重写，或只改标题。
- **具体功能**：按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。 也可只改标题，提供CTR/SEO两版，并将买家问题映射到真实证据和模块。
- **需要资料**：已有Listing文本/链接/ASIN，产品事实与目标关键词；竞品数据按需补充。
- **交付内容**：英文优化文案、中文逐模块诊断和HTML汇总。
- **调用示例**：用 `$listing-optimizer`：诊断这个父体和三个子体的标题、五点与搜索词，再按确认方向输出重写版。
- **使用边界**：适合已有页面的逐模块改进；诊断与重写有阶段安排，不等于自动发布。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 内容审计与本地化

<a id="amazon-ai-listing-auditor"></a>

#### Listing问答证据与搜索意图审计

入口：[amazon-ai-listing-auditor](<amazon-ai-listing-auditor/SKILL.md>)

- **什么时候用**：想查页面是否回答买家问题、覆盖购买意图并有事实支撑。
- **具体功能**：统一检查页面问答证据、六类搜索意图和新品准备缺口，输出一个证据台账。
- **需要资料**：站点、ASIN/URL、页面文字/截图与真实规格，可选评论、Q&A和搜索词。
- **交付内容**：证据台账、搜索路径、FAQ缺口、页面模块修改及优先级；按需改文案。
- **调用示例**：用 `$amazon-ai-listing-auditor`：审查这条Listing，结合AI购物问答和六类搜索意图，指出缺失证据。
- **使用边界**：内容审计不代表实际Alexa采集、推荐或官方获标验证；缺资料标未知。
- **来源**：维护合并版；收录、安装、离线验证与实际业务效果分别判断。

<a id="doubao-listing-localization"></a>

#### 多平台Listing本地化与商品诊断

入口：[doubao-listing-localization](<doubao-listing-localization/SKILL.md>)

- **什么时候用**：要把商品内容改写到另一语言、站点或平台。
- **具体功能**：跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。
- **需要资料**：目标国家/语言/平台、产品事实、原页面或供应商资料；诊断需Seller Center等可用证据。
- **交付内容**：本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。
- **调用示例**：用 `$doubao-listing-localization`：把这份中文商品资料转成日本站表达，并检查属性、变体和页面可售问题。
- **使用边界**：适合跨站点或跨平台迁移；平台规则应查官方资料，不能套用统一的美国站文案规范。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="ads"></a>

## 广告投放与优化（8项）

### 综合诊断总入口

<a id="hanna-amazon-ads"></a>

#### Hanna广告运营总入口

入口：[hanna-amazon-ads](<hanna-amazon-ads/SKILL.md>)

- **什么时候用**：广告问题涉及多个环节，还不确定先查哪里。
- **具体功能**：对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。
- **需要资料**：业务目标、商品阶段、站点、利润与广告/销售报表，按任务提供。
- **交付内容**：诊断路径、测算、实验方案和带适用条件的动作清单。
- **调用示例**：用 `$hanna-amazon-ads`：用Hanna方法诊断这条链接的广告，先判断是流量、转化、预算还是结构问题。
- **使用边界**：不确定用哪个Hanna子技能时先选它；课程方法不是自动调广告，也不把固定天数或点击数当通用阈值。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

### 选词与新品测试

<a id="hanna-keyword-research"></a>

#### 广告词库与词根测试池

入口：[hanna-keyword-research](<hanna-keyword-research/SKILL.md>)

- **什么时候用**：要建立或扩充广告词库，安排受控词根测试。
- **具体功能**：结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。
- **需要资料**：核心词、产品事实、同赛道ASIN、真实关键词/搜索词数据。
- **交付内容**：去重分层词库、词根表现与测试候选队列。
- **调用示例**：用 `$hanna-keyword-research`：给新品建广告词库，区分核心、属性和场景词，并安排小规模测试。
- **使用边界**：适合广告选词与探索；不能把人工组合词当成真实搜索记录，长期产品线资产表选keyword-asset-library。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

<a id="hanna-new-product-launch"></a>

#### 新品广告架构与测试节奏

入口：[hanna-new-product-launch](<hanna-new-product-launch/SKILL.md>)

- **什么时候用**：新品或订单不稳定，需要首轮投放结构和测试节奏。
- **具体功能**：为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。
- **需要资料**：新品状态、目标订单口径、售价利润、库存，以及可追溯CVR/CPC或明确情景。
- **交付内容**：首轮广告结构、预算情景、测试安排与进度检查点。
- **调用示例**：用 `$hanna-new-product-launch`：这个新品还没稳定出单，帮我设计首轮广告测试和预算情景。
- **使用边界**：适合从零测试；成熟赢家迁移选res-per-migration，突发异常选scenario-triage。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

### 报表与成本诊断

<a id="zach-search-term-report-analyzer"></a>

#### 广告搜索词分析、否词与测试止损

入口：[zach-search-term-report-analyzer](<zach-search-term-report-analyzer/SKILL.md>)

- **什么时候用**：已有SP/SB/SD搜索词报告，要筛否词、否ASIN和暂停测试候选。
- **具体功能**：清洗SP/SB/SD报表、语义分类、逐词否定审计，按目标CPA预警/暂停，区分归因、样本与经济止损。
- **需要资料**：搜索词报表或轻量词/ASIN表；商品事实、品牌/ASIN、站点币种、目标ACoS、客单价/CPA与归因状态。
- **交付内容**：六类报告、否词/否ASIN候选、独立暂停清单、预算与证据明细。
- **调用示例**：用 `$zach-search-term-report-analyzer`：分析这份搜索词报告，客单价30美元、目标ACoS20%，默认6美元预警、12美元暂停；先确认归因。
- **使用边界**：逐词有证据才否定；词根不继承效果结论；测试暂停不等于否词；聚合建议须定位投放ID。离线90项通过，真实投放未验证。
- **来源**：维护合并版；收录、安装、离线验证与实际业务效果分别判断。

<a id="hanna-acos-diagnosis"></a>

#### ACoS升高与花费无单诊断

入口：[hanna-acos-diagnosis](<hanna-acos-diagnosis/SKILL.md>)

- **什么时候用**：ACoS升高或花费无单，先判断是CPC、CVR、客单价还是流量结构问题。
- **具体功能**：拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。
- **需要资料**：同口径广告报表、价格/利润、归因周期、商品与核心流量背景。
- **交付内容**：原因拆解、需补证据、核心保护和优先级动作。
- **调用示例**：用 `$hanna-acos-diagnosis`：最近ACoS从可接受变成亏损，判断是点击贵了、转化掉了还是流量结构变了。
- **使用边界**：负责先定位原因；具体批量否词选negative-keyword-optimizer，竞价和预算实验可走Hanna总入口。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

### 迁移与扩量

<a id="hanna-res-per-migration"></a>

#### 探索流量转入精细投放

入口：[hanna-res-per-migration](<hanna-res-per-migration/SKILL.md>)

- **什么时候用**：探索里已有真实赢家，要迁入精细管理并检查源否定。
- **具体功能**：把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。
- **需要资料**：词级/ASIN级成熟表现、源RES与目标PER结构、归因与预算背景。
- **交付内容**：迁移候选、验证步骤、源否定审核及回滚条件。
- **调用示例**：用 `$hanna-res-per-migration`：这些搜索词已稳定出单，规划从自动/探索活动迁到精细活动，避免断流。
- **使用边界**：先验证新PER获量与表现，再考虑源RES精否；首次测试不是迁移。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

<a id="hanna-growth-plan"></a>

#### 稳定老品广告拓量

入口：[hanna-growth-plan](<hanna-growth-plan/SKILL.md>)

- **什么时候用**：老品已有稳定贡献，想在保护核心订单的前提下增加流量。
- **具体功能**：在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。
- **需要资料**：成熟产品表现、核心贡献、增长目标、利润/库存和可用探索预算。
- **交付内容**：核心保护、探索预算边界、流量扩展与复测计划。
- **调用示例**：用 `$hanna-growth-plan`：核心广告已稳定但单量到瓶颈，帮我扩中长尾和ASIN流量，并控制试错成本。
- **使用边界**：适合稳定老品增量；按月拆父子体目标和利润表时再用业绩计划模板。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

### 异常处置

<a id="hanna-scenario-triage"></a>

#### 断货、促销与转化突变排查

入口：[hanna-scenario-triage](<hanna-scenario-triage/SKILL.md>)

- **什么时候用**：断货、大促、竞品促销或转化突变，需要先分支排查再处置。
- **具体功能**：遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。
- **需要资料**：异常发生时间、库存/可售、价格促销、页面变化、广告与转化数据。
- **交付内容**：异常分支判断、停损安排、恢复条件与复测计划。
- **调用示例**：用 `$hanna-scenario-triage`：补货后广告有点击却不出单，按可售、归因和转化漏斗帮我排查并制定恢复步骤。
- **使用边界**：适合事件触发的异常；日常ACoS治理和正常新品建架构用对应子技能。
- **来源**：Hanna课程整理；收录、安装、离线验证与实际业务效果分别判断。

<a id="creative"></a>

## 商品图片、Bundle与站外内容（3项）

### Bundle图片与图文流程

<a id="amazon-bundle-image-composer"></a>

#### 白底产品图拼成Bundle主图

入口：[amazon-bundle-image-composer](<amazon-bundle-image-composer/SKILL.md>)

- **什么时候用**：已有产品照片，只需要本地拼成真实白底组套图。
- **具体功能**：用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。
- **需要资料**：按分组命名规则准备的产品白底图片、布局需求；运行需Python与Pillow。
- **交付内容**：2000×2000白底JPG组合主图。
- **调用示例**：用 `$amazon-bundle-image-composer`：把这些端子和工具的白底图按组拼成Bundle主图，保留原包装文字。
- **使用边界**：只做现有素材合成；生活方式场景、产品重绘或Listing文案需其他流程。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="amazon-bundle-automation"></a>

#### 飞书驱动的Bundle图文流程

入口：[amazon-bundle-automation](<amazon-bundle-automation/SKILL.md>)

- **什么时候用**：组套记录在飞书，希望串联资料、图片与文案流程。
- **具体功能**：读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。
- **需要资料**：配置好的飞书Base与字段、ASIN组、Amazon页面访问及原项目合成脚本。
- **交付内容**：Bundle主图、标题、Item Highlights、五点与飞书字段更新。
- **调用示例**：用 `$amazon-bundle-automation`：根据这张飞书表的ASIN组生成Bundle图和文案，并写回指定Bundle字段。
- **使用边界**：适合已有组套方案后的图文执行；不代替组套产品验证，回写需当前任务授权及可用飞书接口。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 站外内容制作

<a id="doubao-cross-border-growth-content"></a>

#### 跨境短视频与达人内容运营

入口：[doubao-cross-border-growth-content](<doubao-cross-border-growth-content/SKILL.md>)

- **什么时候用**：要做短视频、达人Brief、UGC或多语言内容测试。
- **具体功能**：基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。
- **需要资料**：目标市场/渠道、真实规格卖点、可用素材、授权/优惠信息与内容目标。
- **交付内容**：脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。
- **调用示例**：用 `$doubao-cross-border-growth-content`：给美国站这款产品做3条UGC脚本和达人Brief，所有性能说法都要有资料支持。
- **使用边界**：主责内容生产；纯预算、竞价、扩量和停投决策只做证据检查，详细广告动作使用广告技能。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="planning"></a>

## 经营计划、库存与合规（4项）

### 目标与活动计划

<a id="artifact-template-amazon-performance-plan"></a>

#### 月度业绩与广告预算计划表

入口：[artifact-template-amazon-performance-plan](<artifact-template-amazon-performance-plan/SKILL.md>)

- **什么时候用**：要把月度目标拆成父子体销量、广告预算和阶段计划。
- **具体功能**：把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。
- **需要资料**：目标月份、父子体关系、历史销售/广告/利润、库存与计划工作簿或参考模板。
- **交付内容**：可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。
- **调用示例**：用 `$artifact-template-amazon-performance-plan`：按这些历史报表，给下个月拆父子体目标、B/C端SP/SB预算和广告后订单毛利。
- **使用边界**：适合整月目标与经营预算；预算测算以效率和容量为条件，不保证达标，不直接调整真实广告。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="doubao-ecommerce-proposal"></a>

#### 电商活动完整策划方案

入口：[doubao-ecommerce-proposal](<doubao-ecommerce-proposal/SKILL.md>)

- **什么时候用**：要围绕大促或节点制作完整活动执行方案。
- **具体功能**：围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。
- **需要资料**：平台、品类、活动节点、目标、预算、库存、价格权限、历史资料与品牌素材。
- **交付内容**：包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。
- **调用示例**：用 `$doubao-ecommerce-proposal`：为黑五做一份Amazon站内外联动活动方案，按货品、优惠、预算和库存拆解。
- **使用边界**：适合完整活动策划；只改Listing、做一张图片或算单个广告出价时不用它。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

### 库存与跨境风险

<a id="amazon-clearance-jp-us"></a>

#### 日本/美国逐SKU清货与弃置测算

入口：[amazon-clearance-jp-us](<amazon-clearance-jp-us/SKILL.md>)

- **什么时候用**：要比较清货、增投和弃置，确定逐SKU处理方案。
- **具体功能**：比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。 可统一口径比较Outlet、Coupon等可用渠道。
- **需要资料**：JP/US SKU库存、单件包装尺寸重量、采购头程、售价费用、销量与计划截止日。
- **交付内容**：逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。
- **调用示例**：用 `$amazon-clearance-jp-us`：比较这批日本和美国库存提前弃置、按原速卖和增投清完，给出每个SKU的亏损与操作上限。
- **使用边界**：适合带截止日、仓储和弃置成本的完整测算；费用需核对当期规则，计算不等于执行弃置。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="doubao-ecommerce-compliance-tax-logistics"></a>

#### 跨境合规、税务与物流风险梳理

入口：[doubao-ecommerce-compliance-tax-logistics](<doubao-ecommerce-compliance-tax-logistics/SKILL.md>)

- **什么时候用**：要梳理商品准入、标签、税务、知识产权或清关物流风险。
- **具体功能**：按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。
- **需要资料**：产品事实、目的国、平台、履约方式；发票、装箱单、报价、认证资料按具体任务提供。
- **交付内容**：风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。
- **调用示例**：用 `$doubao-ecommerce-compliance-tax-logistics`：检查这批五金配件发往美国FBA需要哪些合规和清关资料，并复核报价与落地成本。
- **使用边界**：属于跨境配套；税务、法规与费用需核对当前权威资料，不把方法建议当最终法律认定。
- **来源**：既有项目或工具；收录、安装、离线验证与实际业务效果分别判断。

<a id="monitoring"></a>

## 页面巡检与转化排名预警（2项）

### 前台页面状态与变化

<a id="amazon-listing-monitor"></a>

#### 页面即时巡检与持续变化比较

入口：[amazon-listing-monitor](<amazon-listing-monitor/SKILL.md>)

- **什么时候用**：要查当前购物车、卖家和配送，或持续比较页面变化。
- **具体功能**：立即检查前台健康状态，或按站点、配送上下文和确认身份进行SQLite快照比较。
- **需要资料**：ASIN、站点、可选卖家与关键词；持续比较另需含真实身份/时间/配送上下文的快照。
- **交付内容**：巡检报告、当前可见状态、基线与变化JSON、采集和身份异常。
- **调用示例**：用 `$amazon-listing-monitor`：检查这些ASIN的购物车和配送；再用确认身份的快照与本地基线比较。
- **使用边界**：立即巡检无需飞书；比较器不自动采集、调度或通知。离线9项通过，网站/飞书/部署未验证。
- **来源**：维护合并版；收录、安装、离线验证与实际业务效果分别判断。

### 转化与自然排名预警

<a id="zach-sif-cvr-threshold-analyzer"></a>

#### 业务CVR与SIF自然排名预警

入口：[zach-sif-cvr-threshold-analyzer](<zach-sif-cvr-threshold-analyzer/SKILL.md>)

- **什么时候用**：有业务日报和SIF排名缓存，要回测站外放量期间的转化预警。
- **具体功能**：对齐日业务转化和SIF关键词自然排名，回测哪些转化区间更常伴随排名波动，并给出候选观察线。
- **需要资料**：单ASIN日级业务报表、SIF日级关键词缓存；核心词、起投日可选。
- **交付内容**：候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。
- **调用示例**：用 `$zach-sif-cvr-threshold-analyzer`：用zach-sif-cvr-threshold-analyzer分析这份业务日报与SIF缓存。
- **使用边界**：作者5项本地测试通过，含样例端到端；真实分析仍需SIF缓存和业务报表。
- **来源**：Zach原版；收录、安装、离线验证与实际业务效果分别判断。

<a id="tooling"></a>

## 运营流程沉淀工具（1项）

### Skill编写与迭代

<a id="zach-seller-skill-creator"></a>

#### 把运营流程做成可调用Skill

入口：[zach-seller-skill-creator](<zach-seller-skill-creator/SKILL.md>)

- **什么时候用**：某个重复流程已明确，想把它做成以后可调用的Skill。
- **具体功能**：梳理运营目标、步骤、方法、调用方式和输出，编写Skill及支持资源，并按所选阶段评估和迭代。
- **需要资料**：重复性运营流程、业务目标、步骤、方法、触发方式、输出要求与样例。
- **交付内容**：Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。
- **调用示例**：用 `$zach-seller-skill-creator`：用zach-seller-skill-creator把我的每周广告复盘流程写成Skill。
- **使用边界**：UTF-8模式自校验通过；六问引导可用，Claude/API描述优化链尚未实测。
- **来源**：Zach原版；收录、安装、离线验证与实际业务效果分别判断。

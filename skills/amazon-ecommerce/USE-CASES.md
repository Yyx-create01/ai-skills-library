# 62项Skill：功能、资料与调用示例

[返回分类](README.md) · [阿波罗来源对照](APOLLO-GUIDE.md) · [结构化目录](catalog.zh-CN.json)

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



## 阿波罗与已有技能怎么选

| 任务 | 选择与区别 |
|---|---|
| ABA词库 / 属性节奏 / 旺季选品 | `apollo-skill-aba-wordlist` 反查ASIN捞词；`apollo-skill-aba-attr-accel` 看选定品类的属性周序列；`apollo-skill-aba-peak-pick` 先分产品方向。长期跨ASIN资产仍用 `keyword-asset-library`。 |
| BA热词 / SQP / SP搜索词 / Prompts / IS / 路径 | 分别是市场Top3份额、品牌搜索漏斗、实际付费词、AI购物提问、广告曝光份额、触点路径六种数据；不能替换输入或混算分母。 |
| 两套SQP | `sqp-brand-analysis` 保留既有周报；Apollo版本输出核心/机会/失守/进出列，代码机会比值为品牌购买份额÷曝光份额，和其文章的大盘Purchase Rate÷曝光份额不同。 |
| Reddit需求 / Reddit→A+ | 前者采集和统计讨论；后者读取已有语料加产品事实，生成卖点、视觉令牌及图片方案。后者不含绘图引擎；真实图需另用绘图工具和验收。 |
| 标题生成 / Listing审核 / 意图覆盖 / 关联位 | Apollo四项依次负责规则拼候选、12规则与JEV语义、词面六意图、人工推荐位与配置检查；完整已有页面重写仍选 `listing-optimizer`，跨问答证据审计选 `amazon-ai-listing-auditor`。 |
| 广告综合复盘 / 九规则诊断 / 账户结构 / PD | 分别看多维全局、待办优先级、实际花费三层、节日前后比较；PD包只有部分Notebook，其他分析需人工补完。 |
| 三步降费 / AI候选价 / 领星执行 | `apollo-skill-bid-3step` 排先调谁，`apollo-ai-bid-algorithm` 算多窗口CVR与候选值，`lingxing-bid-review` 按当前授权预检执行回查。前两项不是可直接导入的改价指令。 |
| 意图分层 / 逐词否定 | `search-term-intent-split` 是买/逛/待定词面线索；`zach-search-term-report-analyzer` 承接统一CPA预算、逐词证据与词组误伤审核。前者的否定清单必须复审。 |
| 活动数量 / 新品架构 / SP创建 | `apollo-campaign-count` 仅算数量情景；`hanna-new-product-launch` 规划架构和测试；`lingxing-sp-test-launch` 承接已授权分组创建及回查。 |
| 竞品建库 / 竞品对比 / 市场进入 | Apollo建库提供ASIN/搜索/BSR原料，`competitive-analysis` 读已有表做对比，`zach-product-research` 做完整市场进入评估。 |

新增包保留独立来源，没有自动合并或删除原技能。广告原脚本未接统一策略引擎，动作字段只能作待复核草稿；用户确认的累计CPA规则优先。


<a id="selection"></a>

## 选品与产品开发（9项）

<a id="doubao-product-selection"></a>

### 选品与品类机会筛选 · `doubao-product-selection`

结合预算、平台和货源优势，比较需求、竞争、利润、季节性和复购，筛选可切入方向。

- 输入：预算、目标平台、货源优势、经验与品类偏好。
- 输出：3–5个候选品类、五维评分、切入建议与风险。
- 调用例：我有10万元预算和五金工厂资源，想做美国站，帮我筛选细分品类。
- 边界：适合先选赛道；不是单个ASIN的详细广告计划，推荐需验证供应链和小批量测试。
- [技能入口](doubao-product-selection/SKILL.md)

<a id="zach-product-research"></a>

### Sorftime市场调研与选品评估 · `zach-product-research`

通过Sorftime采集市场与竞品数据，标注产品属性、交叉比较供给，结合成本假设评估进入机会。

- 输入：品类关键词、目标站点、预算与成本假设；Sorftime账号及MCP接口。
- 输出：市场与Top100分析、产品属性交叉表、Go/No-Go建议、Markdown/HTML/看板/Excel。
- 调用例：用zach-product-research调研美国站便携风扇，先确认Sorftime数据与成本参数。
- 边界：已通过作者示例渲染校验；当前会话无Sorftime工具，在线采集尚待连接。
- [技能入口](zach-product-research/SKILL.md)

<a id="competitive-analysis"></a>

### 竞品调研与对比报告 · `competitive-analysis`

解析竞品表，结合关键词和可用评论，比较竞品结构和机会。

- 输入：竞品Excel、产品关键词；评论Excel可选，关键词接口按环境接入。
- 输出：HTML与Excel竞品报告。
- 调用例：根据这份竞品表和评论表，分析hose clamp pliers的竞争格局。
- 边界：样本结构报告已离线生成回读；联网适配仍需实际环境验证，不固定给进入评分或备货量。
- [技能入口](competitive-analysis/SKILL.md)

<a id="zach-feature-demand-validator"></a>

### 新功能需求验证：评论、搜索与社区 · `zach-feature-demand-validator`

交叉核对评论、关键词和社区中的需求证据，判断某项微创新是否值得继续验证与开发。

- 输入：品类或ASIN、待验证功能、站点；Sorftime数据或可追溯评论证据包及公开搜索资料。
- 输出：需求判断报告和五份来源CSV，含支持、反对、信号强弱与数据缺口。
- 调用例：用zach-feature-demand-validator验证便携风扇可换电池功能的需求。
- 边界：评论证据包解析已运行；三路真实采集和整份需求判断未执行。
- [技能入口](zach-feature-demand-validator/SKILL.md)

<a id="voc-product-strategist"></a>

### 从评论到产品定位与组套开发 · `voc-product-strategist`

从真实用户任务与失败机制推导定位、SKU、组件和组套候选，并设计验证门。

- 输入：任一现有VOC的有效证据、产品任务与范围；原始评论预处理为可选外部项目。
- 输出：评论证据台账、失败矩阵、定位候选、组套架构与原型验证计划。
- 调用例：从这批竞品评论中判断，是否值得做端子加压接工具套装，哪些规格还需要验证。
- 边界：仅需重新决定定位、SKU或组套时使用；不设必经步骤，不内置自动评论分析引擎。
- [技能入口](voc-product-strategist/SKILL.md)

<a id="amazon-product-economics"></a>

### 产品经济性与首批投资测算 · `amazon-product-economics`

同口径核算广告前后贡献利润、广告承受力、MOQ和首批现金暴露。

- 输入：站点、币种、成交收入、逐项成本、广告CVR、报价、MOQ、交期与首批数量；未知单列。
- 输出：三情景经济测算JSON/CSV、现金支付节点、缺口和投资条件。
- 调用例：按供应商报价和保守/基准/乐观假设，计算目标CPA、允许CPC和首批资金占用。
- 边界：离线计算已验证；不查询实时FBA，不推断真实销量，不替代专利、准入与样品验收。
- [技能入口](amazon-product-economics/SKILL.md)

<a id="amazon-product-sample-validation"></a>

### 产品规格、供应商打样与验收 · `amazon-product-sample-validation`

接收任一现有VOC的有效产品定义，形成规格、同口径询价、样品测试和小批量评审。

- 输入：产品定义与证据锚点、规格版本、BOM、报价、任务测试协议和实测记录。
- 输出：规格/BOM、报价对比、样品验收JSON/CSV、整改记录与小批量验收条件。
- 调用例：把已有VOC产品定义转成工厂规格，对比同规格报价并核对样品是否达到验收门槛。
- 边界：不新增评论分析；离线核对不等于物理实验、法规认证、供应商背书或量产批准。
- [技能入口](amazon-product-sample-validation/SKILL.md)

<a id="apollo-skill-aba-peak-pick"></a>

### ABA季节品方向与机会筛选 · `apollo-skill-aba-peak-pick`

ABA季节品方向与机会筛选。输入：连续ABA周报、节日规则包与方向词；输出：产品实体聚类、周节奏、半衰期、尾周与机会报告MD/XLSX/JSON。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：连续ABA周报、节日规则包与方向词
- 输出：产品实体聚类、周节奏、半衰期、尾周与机会报告MD/XLSX/JSON
- 调用例：用 $apollo-skill-aba-peak-pick 处理本次对应资料，先核来源和口径，再输出产品实体聚类、周节奏、半衰期、尾周与机会报告MD/XLSX/JSON。
- 边界：用词根、子类守卫、同形词排除分产品，内置圣诞/万圣节/情人节；默认rank≤5000是经验筛查。；词条记录数、跨周去重词数、单周词数要分开；历史最大增量不能证明今年进场日期。七要素评分/供给核查需人工补证。；与属性加速度区别：本项先决定候选产品方向，属性项细看选定品类内的属性节奏；与zach-product-research相比不包含完整利润与准入决策。
- [技能入口](apollo-skill-aba-peak-pick/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-aba-peak-pick/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-competitor-lib"></a>

### ASIN与搜索结果竞品库采集 · `apollo-skill-competitor-lib`

ASIN与搜索结果竞品库采集。输入：自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分）；输出：保留来源与位次频次的去重竞品库、语义评分分类、Excel。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：自家ASIN、核心词、公开搜索/BSR/详情页、JEV key（在线打分）
- 输出：保留来源与位次频次的去重竞品库、语义评分分类、Excel
- 调用例：用 $apollo-skill-competitor-lib 处理本次对应资料，先核来源和口径，再输出保留来源与位次频次的去重竞品库、语义评分分类、Excel。
- 边界：脚本真实输入是ASIN和核心词，非README泛称的后台报表；按BSR/搜索结果建库并抓详情。与competitive-analysis区别：本项产出竞品数据原料。；目前代码固定amazon.com且BSR路径有appliances，不能直接泛化所有站点类目。价格无小数≥3位除100的启发式可能把$999误读成9.99，价格和币种必须人工核。；JEV是同赛道相关性，非竞争威胁/利润评分；未做真实抓取或JEV调用。遇验证码/拒绝访问停止，改用户合法提供快照，不切出口规避限制。
- [技能入口](apollo-skill-competitor-lib/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-competitor-lib/references/article-notes.md)；验证：CLI与合成HTML解析验证；未验证真实采集/JEV。

<a id="voc"></a>

## 评论分析与买家洞察（5项）

<a id="amazon-voc-analysis"></a>

### 飞书竞品评论与痛点溯源 · `amazon-voc-analysis`

从飞书评论库识别缺陷、购买驱动、场景和竞品弱点，支持单痛点继续深挖。

- 输入：飞书/Lark多维表格评论库、ASIN与品牌归属；需要对应访问能力。
- 输出：可追溯VOC结论、痛点与ASIN拆解；深挖时含双语评论CSV。
- 调用例：分析飞书里的竞品评论，并把最严重痛点细化到部件与具体失效机制。
- 边界：适合飞书评论库和可追溯查询；不是新品SKU决策的最终审批。
- [技能入口](amazon-voc-analysis/SKILL.md)

<a id="voc-comment-analysis"></a>

### 评论逐条打标与Excel统计 · `voc-comment-analysis`

逐条翻译和标注场景、载体、系统、任务与痛点，证据复核后分层统计，并对比Listing功能主张。

- 输入：评论表、ASIN及自家/竞品区分；Listing功能对比需Listing数据，缺失时明确标记。
- 输出：VOC Excel，含场景层级统计、场景任务一览、用户场景任务需求及Listing功能对比。
- 调用例：把这些评论逐条标注，分开统计汽车/摩托车载体与音响/照明系统，生成Excel。
- 边界：适合要逐条明细和统计表；不自动把痛点变成产品卖点，不把不同维度拼成无证据场景。
- [技能入口](voc-comment-analysis/SKILL.md)

<a id="voc-insight"></a>

### 任务失败与买前疑虑洞察（Beta） · `voc-insight`

围绕买家要做的任务、买前无法判断之处、使用失败及后果形成产品经理判断。

- 输入：评论、问答、图片评论、Listing证据；也可提供待验证任务链或产品假设。
- 输出：分级HTML洞察报告与证据台账，覆盖痛点严重度、证据缺口、运营表达和有证据支持的产品定义。
- 调用例：判断买家真正担心的是接头压不好还是防水看不见，用评论证据验证并说明缺口。
- 边界：当前为Beta方法技能；证据不足会降级，不代替SKU配比、包装、供应商或定价执行方案。
- [技能入口](voc-insight/SKILL.md)

<a id="review-analyzer-v3"></a>

### VOC到Listing、图片与A+完整方案 · `review-analyzer-v3`

联动评论、Listing、问答和竞品视觉资料，完成诊断、竞品对比及运营产出。

- 输入：评论库与目标产品范围；完整方案还需竞品Listing、图片、A+、问答等资料及相应接口。
- 输出：按资料与任务生成VOC交互HTML、证据台账、动作建议、图片/A+策略及Listing方案；不强制固定章节数。
- 调用例：把评论和竞品页面一起分析，交付VOC报告、图片表达方案与A+内容计划。
- 边界：可复用代码、规则与模板已恢复并完成离线合成测试。仍需本次资料和模型环境；在线采集、飞书及完整业务产出未验证。历史字符政策需按站点类目核实。
- [技能入口](review-analyzer-v3/SKILL.md)

<a id="apollo-skill-reddit-demand"></a>

### Reddit品类讨论采集与统计 · `apollo-skill-reddit-demand`

Reddit品类讨论采集与统计。输入：品类词与社区列表，或已有本地讨论JSON；输出：社区/评论长尾/词频统计、5张图和数据报告。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：品类词与社区列表，或已有本地讨论JSON
- 输出：社区/评论长尾/词频统计、5张图和数据报告
- 调用例：用 $apollo-skill-reddit-demand 处理本次对应资料，先核来源和口径，再输出社区/评论长尾/词频统计、5张图和数据报告。
- 边界：collect.py用公开归档和搜索；analyze.py只统计词频/社区/评论等，深度张力与机会判断仍由模型结合原文完成。；原包demo/data.json为真实公开讨论全文，本维护版不上传该语料、对应成品及绑定它的自检；另附4帖合成fixture和--data离线入口。；统计热度≠市场规模，子串词频不等于需求文档数。先核采集范围、去重和评论覆盖；本轮未运行在线采集。
- [技能入口](apollo-skill-reddit-demand/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-reddit-demand/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="search"></a>

## 关键词资产与搜索数据（6项）

<a id="keyword-asset-library"></a>

### 产品线关键词资产库 · `keyword-asset-library`

合并产品、Listing、广告和搜索词报表及卖家精灵数据，做关键词分类、评分和产品线机会分析。 支持多ASIN词群分工、覆盖缺口与互补流量矩阵。

- 输入：产品表、Listing表、广告推广商品报告、搜索词报告及SellerSprite MCP。
- 输出：13个Sheet的关键词资产Excel，含分层、分级与四象限等分析。
- 调用例：给这条产品线建立可供SEO、广告和新品扩展共同使用的关键词资产库。
- 边界：适合长期产品线资产沉淀；仅做首轮广告选词可用hanna-keyword-research。
- [技能入口](keyword-asset-library/SKILL.md)

<a id="zach-search-term-analyzer"></a>

### BA热门搜索词与ASIN份额分析 · `zach-search-term-analyzer`

按自家ASIN是否进入点击TOP3区分存量经营与市场进入，分析热词竞争结构及点击/转化份额。

- 输入：Brand Analytics Top Search Terms原始CSV、自家ASIN；可选品类词表与阈值。
- 输出：场景A/B路由、品牌/词频/市场结构/成交系数/趋势七类分析与图表。
- 调用例：用zach-search-term-analyzer分析这份BA周报，自家ASIN为B012345678。
- 边界：本地脚本和合成BA报表验证；BA份额系数不等于实际CVR，阈值为作者默认。
- [技能入口](zach-search-term-analyzer/SKILL.md)

<a id="sqp-brand-analysis"></a>

### SQP品牌搜索表现周报 · `sqp-brand-analysis`

比较品牌在搜索词上的曝光、点击、加购和购买表现，以及周变化与大盘差异。

- 输入：Amazon SQP周CSV；至少两周才可做周环比，运行脚本需pandas和matplotlib。
- 输出：Markdown报告、分析CSV和趋势PNG。
- 调用例：对比最近4周SQP，找出品牌份额下滑词以及相对大盘逆势上涨的词。
- 边界：需要SQP而非普通广告ST报表；脚本中的比率是筛选口径，不代表自然增量或因果效果。
- [技能入口](sqp-brand-analysis/SKILL.md)

<a id="apollo-skill-aba-wordlist"></a>

### ABA反查ASIN建立相关词库 · `apollo-skill-aba-wordlist`

ABA反查ASIN建立相关词库。输入：ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON；输出：最近/最佳排名、命中ASIN、相关性与分类Excel。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：ABA Top Search Terms CSV、多周竞品ASIN、目标Listing JSON
- 输出：最近/最佳排名、命中ASIN、相关性与分类Excel
- 调用例：用 $apollo-skill-aba-wordlist 处理本次对应资料，先核来源和口径，再输出最近/最佳排名、命中ASIN、相关性与分类Excel。
- 边界：从Top3点击ASIN反查真实词；最近排名是最近一次命中周，不保证是整个数据集最新周。排名不是搜索次数。；mock仅离线流程替身；JEV概率与1—10分是语义相关性判断，非回报保证。竞品品牌词不自动否定，高分不直接开投。；本地JSON可跳过Amazon抓取；在线JEV会发送Listing及词到所选服务。与keyword-asset-library相比，本项是建库前的ABA原料处理。
- [技能入口](apollo-skill-aba-wordlist/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-aba-wordlist/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-aba-attr-accel"></a>

### ABA属性词广度与旺季节奏 · `apollo-skill-aba-attr-accel`

ABA属性词广度与旺季节奏。输入：连续ABA周报、品类词、属性词根规则JSON；输出：种子ASIN、关联词、属性周矩阵、一阶差分与节奏报告。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：连续ABA周报、品类词、属性词根规则JSON
- 输出：种子ASIN、关联词、属性周矩阵、一阶差分与节奏报告
- 调用例：用 $apollo-skill-aba-attr-accel 处理本次对应资料，先核来源和口径，再输出种子ASIN、关联词、属性周矩阵、一阶差分与节奏报告。
- 边界：先取种子ASIN再反查词，用属性内去重词数形成周序列；跨属性可能重叠，不能求和当市场规模。；作者称加速度，代码实际是词数一阶差分；峰值是窗口内事后极值，不是提前预测。gift未命中只说明样本/词表没覆盖。；默认睡衣词根需按品类改；词数反映需求表达广度，不代表搜索量、销量或可直接采用的补货量。
- [技能入口](apollo-skill-aba-attr-accel/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-aba-attr-accel/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-sqp-analysis"></a>

### SQP核心词、份额与周漏斗 · `apollo-skill-sqp-analysis`

SQP核心词、份额与周漏斗。输入：已整理week/search_query及大盘/品牌各漏斗计数的CSV；输出：核心/机会/失守/进出列清单、Top5和漏斗Markdown。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：已整理week/search_query及大盘/品牌各漏斗计数的CSV
- 输出：核心/机会/失守/进出列清单、Top5和漏斗Markdown
- 调用例：用 $apollo-skill-sqp-analysis 处理本次对应资料，先核来源和口径，再输出核心/机会/失守/进出列清单、Top5和漏斗Markdown。
- 边界：文章conv_ratio=大盘Purchase Rate%/品牌曝光份额；sqp_flow.py实际=品牌购买份额/品牌曝光份额，两者不同，报告必须明确采用后者。；脚本不支持原生多文件自动拼周、也不分离自然与广告订单。SQP漏斗不是会话路径；不能从整体增长证明自然增量。；同一week/query须唯一，先去重聚合，week须可排序且连续；缺计数与0必须人工区分，原脚本部分缺值按0处理。跨周变词池会影响总盘环比。与sqp-brand-analysis并列，按所需口径选择。
- [技能入口](apollo-skill-sqp-analysis/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-sqp-analysis/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="listing"></a>

## Listing制作、审计与本地化（8项）

<a id="amazon-listing-generator"></a>

### 从关键词到完整上架内容包 · `amazon-listing-generator`

从关键词、属性或ASIN开始，经过市场与产品簇、竞品、评论和模块分配，生成整套Listing内容。

- 输入：关键词/ASIN、真实产品规格与市场资料；完整流程依赖项目资源和相关数据接口。
- 输出：标题、Item Highlights、五点、图片脚本、A+、长描述和后台搜索词等内容包。
- 调用例：从这个关键词和产品规格开始，先做定位与竞品研究，再生成完整美国站上架内容。
- 边界：可复用代码、规则与模板已恢复并完成离线合成测试。仍需本次资料和模型环境；在线采集、飞书及完整业务产出未验证。历史字符政策需按站点类目核实。
- [技能入口](amazon-listing-generator/SKILL.md)

<a id="listing-optimizer"></a>

### 已有Listing诊断与重写 · `listing-optimizer`

按提取、诊断、确认和重写四阶段优化现有页面，支持单品、父子体和批量产品。 也可只改标题，提供CTR/SEO两版，并将买家问题映射到真实证据和模块。

- 输入：已有Listing文本/链接/ASIN，产品事实与目标关键词；竞品数据按需补充。
- 输出：英文优化文案、中文逐模块诊断和HTML汇总。
- 调用例：诊断这个父体和三个子体的标题、五点与搜索词，再按确认方向输出重写版。
- 边界：适合已有页面的逐模块改进；诊断与重写有阶段安排，不等于自动发布。
- [技能入口](listing-optimizer/SKILL.md)

<a id="amazon-ai-listing-auditor"></a>

### Listing问答证据与搜索意图审计 · `amazon-ai-listing-auditor`

统一检查页面问答证据、六类搜索意图和新品准备缺口，输出一个证据台账。

- 输入：站点、ASIN/URL、页面文字/截图与真实规格，可选评论、Q&A和搜索词。
- 输出：证据台账、搜索路径、FAQ缺口、页面模块修改及优先级；按需改文案。
- 调用例：审查这条Listing，结合AI购物问答和六类搜索意图，指出缺失证据。
- 边界：内容审计不代表实际Alexa采集、推荐或官方获标验证；缺资料标未知。
- [技能入口](amazon-ai-listing-auditor/SKILL.md)

<a id="doubao-listing-localization"></a>

### 多平台Listing本地化与商品诊断 · `doubao-listing-localization`

跨语言和平台改写商品信息，并结合属性、变体、价格、可售与页面设置诊断承接问题。

- 输入：目标国家/语言/平台、产品事实、原页面或供应商资料；诊断需Seller Center等可用证据。
- 输出：本地化标题、五点、描述等字段及页面/商品设置改进建议，具体按平台需求交付。
- 调用例：把这份中文商品资料转成日本站表达，并检查属性、变体和页面可售问题。
- 边界：适合跨站点或跨平台迁移；平台规则应查官方资料，不能套用统一的美国站文案规范。
- [技能入口](doubao-listing-localization/SKILL.md)

<a id="apollo-skill-a9-conversion"></a>

### A9六意图与Listing承接检查 · `apollo-skill-a9-conversion`

A9六意图与Listing承接检查。输入：Listing JSON：标题、五点、后台词、A+模块及真实属性；输出：意图覆盖矩阵、后台词分类、路径草案和动作清单。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：Listing JSON：标题、五点、后台词、A+模块及真实属性
- 输出：意图覆盖矩阵、后台词分类、路径草案和动作清单
- 调用例：用 $apollo-skill-a9-conversion 处理本次对应资料，先核来源和口径，再输出意图覆盖矩阵、后台词分类、路径草案和动作清单。
- 边界：脚本用词面和模块标签启发式检查5种意图×3个位置，另列无关风险；不测真实CVR、不还原官方排名算法。；60/15/15/10是作者后台词配比建议，非专利权重；前80字符也是作者检查口径。竞品研究词不能直接写进自家后台词。；文章讨论查询改写路径；SQP聚合漏斗不能还原单个顾客会话。与amazon-ai-listing-auditor相比，本项更偏确定性词面检查。
- [技能入口](apollo-skill-a9-conversion/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-a9-conversion/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-listing-jev-audit-v1"></a>

### Listing规则与JEV语义审核 · `apollo-skill-listing-jev-audit-v1`

Listing规则与JEV语义审核。输入：手工Listing JSON或可访问公开ASIN；在线语义层需JEV；输出：12项规则读数、语义置信度、修改优先级与审核JSON。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：手工Listing JSON或可访问公开ASIN；在线语义层需JEV
- 输出：12项规则读数、语义置信度、修改优先级与审核JSON
- 调用例：用 $apollo-skill-listing-jev-audit-v1 处理本次对应资料，先核来源和口径，再输出12项规则读数、语义置信度、修改优先级与审核JSON。
- 边界：字符/图片数/属性数的代码检查与冗余/堆砌/宣称语义判断分开，无key不应编造语义分。；75字符、7图、8属性及0.6/6.5等含作者经验默认，本轮未核实现行站点类目政策；fail/A/C/D只表示该规则结果，不能直接称官方违规或质量分。；缺字段≠实际缺失，抓取失败不判页面不合格；JEV置信度非现实正确率。与通用问答审计相比，本项侧重字段规则与语义冗余。
- [技能入口](apollo-skill-listing-jev-audit-v1/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-listing-jev-audit-v1/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-related-traffic"></a>

### Listing关联推荐位与内容缺口 · `apollo-skill-related-traffic`

Listing关联推荐位与内容缺口。输入：产品JSON、人工观测的7类推荐位、广告与品牌设置；输出：推荐位状态、三层配置检查、场景人群语义线索和建议。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：产品JSON、人工观测的7类推荐位、广告与品牌设置
- 输出：推荐位状态、三层配置检查、场景人群语义线索和建议
- 调用例：用 $apollo-skill-related-traffic 处理本次对应资料，先核来源和口径，再输出推荐位状态、三层配置检查、场景人群语义线索和建议。
- 边界：脚本不采集实际推荐位，只处理人工输入。已占/7是确认覆盖下限；unknown必须单列，不能据此证明未占。；文章30%及关联提升自然权重是作者论点，本轮没有独立验证；自有ASIN配置不保证流量闭环。；只考虑真实相关商品、真实使用场景与合资格品牌功能，不把行为养关联解释成刷点击、刷购买或人为操纵信号。
- [技能入口](apollo-skill-related-traffic/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-related-traffic/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-listing-title"></a>

### 规则生成标题候选与词位分配 · `apollo-skill-listing-title`

规则生成标题候选与词位分配。输入：真实产品属性JSON、核心词、场景与有依据的卖点；输出：3个标题方向、字符/禁词检查、Highlights与词位分配。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：真实产品属性JSON、核心词、场景与有依据的卖点
- 输出：3个标题方向、字符/禁词检查、Highlights与词位分配
- 调用例：用 $apollo-skill-listing-title 处理本次对应资料，先核来源和口径，再输出3个标题方向、字符/禁词检查、Highlights与词位分配。
- 边界：代码是拼接与词面启发式，不调用生成模型；建议需人工审读。标题核心本身过长时仍可能超限。；MAX_TITLE=75为作者硬编码默认，本轮未验证为现行全站规则；按目标站点类目核实后再使用，不能把扫描命中直接叫违规。；与listing-optimizer区别：本项提供可复现规则候选和字符复查，前者承接已有页面诊断重写；与Listing审核项区别：本项负责生成。
- [技能入口](apollo-skill-listing-title/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-listing-title/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="ads"></a>

## 广告投放与优化（23项）

<a id="hanna-amazon-ads"></a>

### Hanna广告运营总入口 · `hanna-amazon-ads`

对广告目标、流量、报表和策略做综合诊断，并路由到明确的子技能；内含预算测算、否词审计、竞价实验等能力。

- 输入：业务目标、商品阶段、站点、利润与广告/销售报表，按任务提供。
- 输出：诊断路径、测算、实验方案和带适用条件的动作清单。
- 调用例：用Hanna方法诊断这条链接的广告，先判断是流量、转化、预算还是结构问题。
- 边界：不确定用哪个Hanna子技能时先选它；课程方法不是自动调广告，也不把固定天数或点击数当通用阈值。
- [技能入口](hanna-amazon-ads/SKILL.md)

<a id="hanna-keyword-research"></a>

### 广告词库与词根测试池 · `hanna-keyword-research`

结合核心词正查、同赛道ASIN反查和真实表现建词库，汇总词根并形成受控测试队列。

- 输入：核心词、产品事实、同赛道ASIN、真实关键词/搜索词数据。
- 输出：去重分层词库、词根表现与测试候选队列。
- 调用例：给新品建广告词库，区分核心、属性和场景词，并安排小规模测试。
- 边界：适合广告选词与探索；不能把人工组合词当成真实搜索记录，长期产品线资产表选keyword-asset-library。
- [技能入口](hanna-keyword-research/SKILL.md)

<a id="hanna-new-product-launch"></a>

### 新品广告架构与测试节奏 · `hanna-new-product-launch`

为新品或订单不稳定产品设计首轮探索结构、条件预算与点击/订单进度检查。

- 输入：新品状态、目标订单口径、售价利润、库存，以及可追溯CVR/CPC或明确情景。
- 输出：首轮广告结构、预算情景、测试安排与进度检查点。
- 调用例：这个新品还没稳定出单，帮我设计首轮广告测试和预算情景。
- 边界：适合从零测试；成熟赢家迁移选res-per-migration，突发异常选scenario-triage。
- [技能入口](hanna-new-product-launch/SKILL.md)

<a id="zach-search-term-report-analyzer"></a>

### 广告搜索词分析、否词与测试止损 · `zach-search-term-report-analyzer`

清洗SP/SB/SD报表、语义分类、逐词否定审计，按目标CPA预警/暂停，区分归因、样本与经济止损。

- 输入：搜索词报表或轻量词/ASIN表；商品事实、品牌/ASIN、站点币种、目标ACoS、客单价/CPA与归因状态。
- 输出：六类报告、否词/否ASIN候选、独立暂停清单、预算与证据明细。
- 调用例：分析这份搜索词报告，客单价30美元、目标ACoS20%，默认6美元预警、12美元暂停；先确认归因。
- 边界：逐词有证据才否定；词根不继承效果结论；测试暂停不等于否词；聚合建议须定位投放ID。离线90项通过，真实投放未验证。
- [技能入口](zach-search-term-report-analyzer/SKILL.md)

<a id="hanna-acos-diagnosis"></a>

### ACoS升高与花费无单诊断 · `hanna-acos-diagnosis`

拆分CPC、CVR、客单价和花费/订单贡献，区分样本不足、效率变化与经济停损。

- 输入：同口径广告报表、价格/利润、归因周期、商品与核心流量背景。
- 输出：原因拆解、需补证据、核心保护和优先级动作。
- 调用例：最近ACoS从可接受变成亏损，判断是点击贵了、转化掉了还是流量结构变了。
- 边界：负责先定位原因；具体批量否词选negative-keyword-optimizer，竞价和预算实验可走Hanna总入口。
- [技能入口](hanna-acos-diagnosis/SKILL.md)

<a id="hanna-res-per-migration"></a>

### 探索流量转入精细投放 · `hanna-res-per-migration`

把已有真实表现的搜索词/ASIN，从RES探索转入PER精细管理，保护核心贡献并设计回滚。

- 输入：词级/ASIN级成熟表现、源RES与目标PER结构、归因与预算背景。
- 输出：迁移候选、验证步骤、源否定审核及回滚条件。
- 调用例：这些搜索词已稳定出单，规划从自动/探索活动迁到精细活动，避免断流。
- 边界：先验证新PER获量与表现，再考虑源RES精否；首次测试不是迁移。
- [技能入口](hanna-res-per-migration/SKILL.md)

<a id="hanna-growth-plan"></a>

### 稳定老品广告拓量 · `hanna-growth-plan`

在已有稳定贡献后扩中长尾、ASIN或替代流量，并评估向SBV/SD等类型扩展。

- 输入：成熟产品表现、核心贡献、增长目标、利润/库存和可用探索预算。
- 输出：核心保护、探索预算边界、流量扩展与复测计划。
- 调用例：核心广告已稳定但单量到瓶颈，帮我扩中长尾和ASIN流量，并控制试错成本。
- 边界：适合稳定老品增量；按月拆父子体目标和利润表时再用业绩计划模板。
- [技能入口](hanna-growth-plan/SKILL.md)

<a id="hanna-scenario-triage"></a>

### 断货、促销与转化突变排查 · `hanna-scenario-triage`

遇断货补货、大促过季、竞品促销或转化暴跌，先核可售、归因和漏斗再安排处置。

- 输入：异常发生时间、库存/可售、价格促销、页面变化、广告与转化数据。
- 输出：异常分支判断、停损安排、恢复条件与复测计划。
- 调用例：补货后广告有点击却不出单，按可售、归因和转化漏斗帮我排查并制定恢复步骤。
- 边界：适合事件触发的异常；日常ACoS治理和正常新品建架构用对应子技能。
- [技能入口](hanna-scenario-triage/SKILL.md)

<a id="lingxing-search-term-roots"></a>

### 领星搜索词与双三词根挖掘 · `lingxing-search-term-roots`

用领星 MCP 的完整搜索词报表，为指定子体清洗完整搜索词及双词、三词词根，核分页、SKU归属、CVR完整分母和低样本，输出可复核词池。适用于60/90天出单词挖掘和海铺前选词；广告创建交给执行技能，单独否词不走本入口。

- 输入：60/90天子体完整搜索词报表
- 输出：清洗后的完整词、双/三词根统计和证据词池
- 调用例：为这个子体挖掘90天出单搜索词及完整分母词根，不创建广告。
- 边界：需要可用领星MCP、分页完整与实际SKU证据；真实修改按当次授权执行。此次只补导航，未重新验收在线业务。
- [技能入口](lingxing-search-term-roots/SKILL.md)

<a id="lingxing-keyword-coverage"></a>

### 领星关键词覆盖查漏 · `lingxing-keyword-coverage`

用领星 MCP 核对亚马逊 SP 拓词词池、已有精准覆盖及启用词的实际表现，检查分页与 SKU 归属，输出逐词去向和补投队列。适用于拓词后的查漏、重复投放审计和已启用关键词复核；新建广告或实际改价沿用对应执行技能。

- 输入：候选词池、已投配置及实际表现
- 输出：逐词已覆盖/漏投/表现复核与补投队列
- 调用例：核对这批拓词哪些已有精准、哪些漏投，保留重复投放范围。
- 边界：需要可用领星MCP、分页完整与实际SKU证据；真实修改按当次授权执行。此次只补导航，未重新验收在线业务。
- [技能入口](lingxing-keyword-coverage/SKILL.md)

<a id="lingxing-sp-test-launch"></a>

### 领星SP测试分组创建与回查 · `lingxing-sp-test-launch`

通过领星 MCP 为审核后的词池分组创建或复核 SP 测试广告，区分词数与活动数、每日与累计预算，生成分批参数、保存逐项回执及成功ID，完成配置回查。适用于低价海铺、小预算关键词试投和中断续建；单独选词或否词使用对应技能。

- 输入：审核词池、实际子体、分组预算、授权与累计上限
- 输出：批次参数、逐项回执、成功ID及配置回查
- 调用例：按已确认词池分组建SP测试，核日预算合计和逐项创建状态。
- 边界：需要可用领星MCP、分页完整与实际SKU证据；真实修改按当次授权执行。此次只补导航，未重新验收在线业务。
- [技能入口](lingxing-sp-test-launch/SKILL.md)

<a id="lingxing-bid-review"></a>

### 领星竞价调整、恢复与复盘 · `lingxing-bid-review`

用领星 MCP 对已有 SP 广告做小步降价、调整后复盘、恢复原价或明确授权的加价试验，联看订单成本与广告位，生成逐项计划并实时预检、执行回查。适用于预算不增加时保护有效流量和控制成本；不用于新建活动或直接批量否词。

- 输入：当前bid/配置、历史表现与位置、成本目标及授权
- 输出：逐项调整方案、预检、执行回查和前后期复盘
- 调用例：检查已授权调价候选，核原值与位置证据并生成逐项复盘。
- 边界：需要可用领星MCP、分页完整与实际SKU证据；真实修改按当次授权执行。此次只补导航，未重新验收在线业务。
- [技能入口](lingxing-bid-review/SKILL.md)

<a id="apollo-ai-bid-algorithm"></a>

### 多窗口CVR与调价候选测算 · `apollo-ai-bid-algorithm`

多窗口CVR与调价候选测算。输入：投放×日CSV，日期/点击/订单/订单客单价price/当前bid及目标ACoS；输出：CVR收缩估计、建议价CSV、参数摘要JSON。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：投放×日CSV，日期/点击/订单/订单客单价price/当前bid及目标ACoS
- 输出：CVR收缩估计、建议价CSV、参数摘要JSON
- 调用例：用 $apollo-ai-bid-algorithm 处理本次对应资料，先核来源和口径，再输出CVR收缩估计、建议价CSV、参数摘要JSON。
- 边界：多窗口和贝叶斯收缩估CVR；目标ACoS×CVR×订单AOV得到允许CPC，不能证明等于拍卖bid。脚本把它当bid候选，需另做受控实验。；price优先于销售/订单回退，须填同口径订单AOV，不能把商品标价直接代入。原代码current_bid取最后输入行，输入须按日期排序并核当前原值。；30点击、±15%、0.1—5是作者默认；低样本观察不免除累计CPA预算止损。与三步法区别：本项算逐投放候选，三步法排调整顺序。
- [技能入口](apollo-ai-bid-algorithm/SKILL.md)
- [文章、实现差异与资源说明](apollo-ai-bid-algorithm/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-adreview-auto"></a>

### 搜索词与活动报表快速复盘 · `apollo-skill-adreview-auto`

搜索词与活动报表快速复盘。输入：同窗口Search Term和Campaign CSV，可选匹配与小时字段；输出：战况、词机会、活动/匹配/时段和预算候选Markdown。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：同窗口Search Term和Campaign CSV，可选匹配与小时字段
- 输出：战况、词机会、活动/匹配/时段和预算候选Markdown
- 调用例：用 $apollo-skill-adreview-auto 处理本次对应资料，先核来源和口径，再输出战况、词机会、活动/匹配/时段和预算候选Markdown。
- 边界：多维汇总后重算比率；搜索词明细需先核跨行聚合粒度。缺小时不推时段、跨报表同笔总计不重复相加。；原代码花费5、2单/20%和无销售暂停等为粗筛候选，并未执行用户统一CPA政策；运行结果须二次审核，不能直接执行。；与报表诊断区别：本项给全局多维复盘，诊断项按规则压成待办；与PD项区别：本项无需节日前后双窗口。
- [技能入口](apollo-skill-adreview-auto/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-adreview-auto/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-pd-review"></a>

### Prime Day前后复盘参考与Notebook · `apollo-skill-pd-review`

Prime Day前后复盘参考与Notebook。输入：大促日期、前14天/促中同口径搜索词与活动数据；输出：人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段。本项保留部分Notebook与人工方法，不是完整自动分析管线。

- 输入：大促日期、前14天/促中同口径搜索词与活动数据
- 输出：人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段
- 调用例：用 $apollo-skill-pd-review 处理本次对应资料，先核来源和口径，再输出人工复盘方案；Notebook仅日聚合CTR/CPC/CVR/ACoS片段。
- 边界：包内Notebook仅读ST并日聚合，campaign路径未被使用；没有完整新词/消失词、小时、匹配迁移及出图自动管线。不得称已验证全流程。；保留空输出Notebook并补import os；原历史PNG与报告不作为可复用输入上传。日期为示例，须换本次活动，不当真实Prime Day日历。；按文章人工比较新增/消失成交词、长尾、匹配与时段；固定19点、2单20%是案例经验。缺源数据不能从历史成品倒推当前结论。
- [技能入口](apollo-skill-pd-review/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-pd-review/references/article-notes.md)；验证：部分Notebook日聚合合成数据验证；完整大促管线缺失。

<a id="apollo-campaign-count"></a>

### 广告首轮活动数量情景测算 · `apollo-campaign-count`

广告首轮活动数量情景测算。输入：标品类型或类目词数、词储备、ASIN数、日预算；输出：关键词/ASIN/自动活动数量区间与结构参数JSON。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：标品类型或类目词数、词储备、ASIN数、日预算
- 输出：关键词/ASIN/自动活动数量区间与结构参数JSON
- 调用例：用 $apollo-campaign-count 处理本次对应资料，先核来源和口径，再输出关键词/ASIN/自动活动数量区间与结构参数JSON。
- 边界：脚本按组容量取ceil，标品额外给头部2词独立活动；结果不等于一个词一个活动，也不保证每个活动吃够点击。；50美元及150/500词是作者经验，预算币种不可直接迁移；半标品当前走标品分支，须人工确认。；本地合集未给可核对的独立介绍文章链接，已读README和代码；不补猜链接。与新品架构技能区别：本项仅数量情景测算。
- [技能入口](apollo-campaign-count/SKILL.md)
- [文章、实现差异与资源说明](apollo-campaign-count/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="amazon-ad-account-structure"></a>

### 账户探索承接防守结构透视 · `amazon-ad-account-structure`

账户探索承接防守结构透视。输入：Targeting/Campaign/Bulk CSV或XLSX、品牌词与名称规则；输出：三层活动/账户透视、主导层、命名偏离表。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：Targeting/Campaign/Bulk CSV或XLSX、品牌词与名称规则
- 输出：三层活动/账户透视、主导层、命名偏离表
- 调用例：用 $amazon-ad-account-structure 处理本次对应资料，先核来源和口径，再输出三层活动/账户透视、主导层、命名偏离表。
- 边界：按实际花费主导层对照名称标签；Bulk多层先去重，但要确认每个活动都有叶级记录，不能全局丢掉仅有汇总层的活动。；原代码所有商品定向归防守，并不代表业务上全是品牌防守；竞品攻打、互补探索须人工改类。；60—85%探索只适用作者拓词情景，不是成熟利润型标准；本项诊断结构，不执行调价或预算。
- [技能入口](amazon-ad-account-structure/SKILL.md)
- [文章、实现差异与资源说明](amazon-ad-account-structure/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="amazon-report-diagnosis"></a>

### 搜索词九规则异常与待办筛查 · `amazon-report-diagnosis`

搜索词九规则异常与待办筛查。输入：搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数；输出：排序待办、全部命中、观察池与缺失规则清单。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：搜索词CSV/XLSX及可用的ASIN/广告位维度、实际经营参数
- 输出：排序待办、全部命中、观察池与缺失规则清单
- 调用例：用 $amazon-report-diagnosis 处理本次对应资料，先核来源和口径，再输出排序待办、全部命中、观察池与缺失规则清单。
- 边界：预算浪费/放量/结构九规则；top12是工作量上限，其他命中保留。R5代码只有缺列提示，未实现位置靠后诊断，即使有placement也不称已执行R5。；R8/R9需对应粒度数据；活动广告位报表不提供搜索词级位次，不能混表拼出虚构词位次。；AOV倍数、15点击、毛利率近似保本均为作者默认；必须用完整贡献利润和用户CPA规则复审。与Zach搜索词分析区别：本项规则粗筛，无逐词否定范围审核。
- [技能入口](amazon-report-diagnosis/SKILL.md)
- [文章、实现差异与资源说明](amazon-report-diagnosis/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-prompts-report"></a>

### Alexa购物Prompts报表分析 · `apollo-prompts-report`

Alexa购物Prompts报表分析。输入：SP Prompts CSV/XLSX，含Prompt details及花费点击销售；输出：体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：SP Prompts CSV/XLSX，含Prompt details及花费点击销售
- 输出：体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图
- 调用例：用 $apollo-prompts-report 处理本次对应资料，先核来源和口径，再输出体检、集中度、意图、四象限、文本特征JSON/CSV/MD，可选图。
- 边界：先按Prompt聚合重算CTR/ACoS，再比较意图和特征；促销/ASIN/市场变化仍会混淆，文本相关不证明改字能提高匹配或销售。；本项分析实际Prompts报告，非旧Rufus聊天/自动提问流程；是否存在、归因窗口和字段以用户当前导出为准。文章出现有点击/有曝光两种口径，不自造报告覆盖范围。；组内20条是经验筛查非成熟证明；不要求默认写公众号或模仿作者口吻，文章/飞书发布仅在用户要求时另做。
- [技能入口](apollo-prompts-report/SKILL.md)
- [文章、实现差异与资源说明](apollo-prompts-report/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="search-term-intent-split"></a>

### 搜索词买逛待定意图分层 · `search-term-intent-split`

搜索词买逛待定意图分层。输入：搜索词CSV/XLSX、品类买/逛词根、品牌与经营参数；输出：意图标签、命中词根、投放/否定候选/观察清单。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：搜索词CSV/XLSX、品类买/逛词根、品牌与经营参数
- 输出：意图标签、命中词根、投放/否定候选/观察清单
- 调用例：用 $search-term-intent-split 处理本次对应资料，先核来源和口径，再输出意图标签、命中词根、投放/否定候选/观察清单。
- 边界：买/逛由词形线索而非CVR决定；冲突买优先、未命中待定只是可调规则，需按语言/品类复核。；原脚本建议先词组否定、买词超限仍观察、默认客单价止损均与已确认政策不一致；输出全部视为草稿，不直接执行或自动续测。；应先用统一规则做累计CPA预算状态，再按逐词不匹配证据及完整命中范围审核否定；只因逛、待定或零单不能永久否词。合集未给独立文章链接。
- [技能入口](search-term-intent-split/SKILL.md)
- [文章、实现差异与资源说明](search-term-intent-split/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="sp-impression-share-report"></a>

### SP搜索词曝光份额体检 · `sp-impression-share-report`

SP搜索词曝光份额体检。输入：同站点同窗口SP搜索词曝光份额CSV，含IS/ISR与表现列；输出：词级汇总、份额分档、SP广告曝光池估计与竞争位置读数。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：同站点同窗口SP搜索词曝光份额CSV，含IS/ISR与表现列
- 输出：词级汇总、份额分档、SP广告曝光池估计与竞争位置读数
- 调用例：用 $sp-impression-share-report 处理本次对应资料，先核来源和口径，再输出词级汇总、份额分档、SP广告曝光池估计与竞争位置读数。
- 边界：文章链接页面明确已删除，本轮未读到正文；理解基于SKILL/README/方法文档和脚本。；每词IS/ISR唯一且窗口一致后才反推SP广告曝光池；不是搜索量或全站规模。跨日/活动原生口径需以报表定义核对，不强称品牌级。；TARGET_ACOS=35是占位非用户目标；卡方p值不能把观察性差异变成因果/业务已证实，同词行数不能证明自我抬价或无损合并。；图表模板含作者固定案例数字，必须全部替换；飞书助手是原环境说明，本轮未验证可用连接器，不默认建文档或发送消息。
- [技能入口](sp-impression-share-report/SKILL.md)
- [文章、实现差异与资源说明](sp-impression-share-report/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="apollo-skill-bid-3step"></a>

### ACoS降费分层与调整顺序 · `apollo-skill-bid-3step`

ACoS降费分层与调整顺序。输入：同层级投放CSV、目标ACoS、稳定订单及贡献约束；输出：无单/非核心高ACoS/核心/健康分层及调整影响情景。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：同层级投放CSV、目标ACoS、稳定订单及贡献约束
- 输出：无单/非核心高ACoS/核心/健康分层及调整影响情景
- 调用例：用 $apollo-skill-bid-3step 处理本次对应资料，先核来源和口径，再输出无单/非核心高ACoS/核心/健康分层及调整影响情景。
- 边界：先检查稳定订单与主力贡献，再排低影响调整；60%核心、15%无单占比、20%影响上限是作者参数，不是本账户已验证约束。；脚本线性弹性影响仅情景，不保证销量损失上限；无单流量也可能有归因延迟/辅助作用，不能称砍了不影响订单。；核心是渐进调整优先保护，不是无限预算豁免；累计测试触限仍暂停。与AI调价区别：本项选择先调谁，AI项估候选值；真实执行用领星对应技能。
- [技能入口](apollo-skill-bid-3step/SKILL.md)
- [文章、实现差异与资源说明](apollo-skill-bid-3step/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="amazon-conversion-path-budget"></a>

### 转化路径结构与预算假设 · `amazon-conversion-path-budget`

转化路径结构与预算假设。输入：Conversion Path CSV/XLSX，路径级汇总、销售订单与可选新客字段；输出：集中度、首触点、首→次转移、触点层、产品参与和候选假设。按阿波罗方法处理对应数据，运行结果须结合本库使用边界复核。

- 输入：Conversion Path CSV/XLSX，路径级汇总、销售订单与可选新客字段
- 输出：集中度、首触点、首→次转移、触点层、产品参与和候选假设
- 调用例：用 $amazon-conversion-path-budget 处理本次对应资料，先核来源和口径，再输出集中度、首触点、首→次转移、触点层、产品参与和候选假设。
- 边界：一行是窗口内路径汇总，不是一笔订单；参与销售份额可重叠，不能跨广告类型相加。路径数量覆盖与销售份额分母不同。；路径非因果，无花费/毛利不能计算增量ROI、预算比例；首→次关系不能直接证明下一笔预算该给谁。；长链≠耗时长或复购，需新客/时间证据；30天是作者建议非固定官方窗口。先核归因与观察窗口，再把预算方向转受控实验。
- [技能入口](amazon-conversion-path-budget/SKILL.md)
- [文章、实现差异与资源说明](amazon-conversion-path-budget/references/article-notes.md)；验证：离线作者自检/合成样例试跑；未做真实业务验收。

<a id="creative"></a>

## 商品图片、Bundle与站外内容（4项）

<a id="amazon-bundle-image-composer"></a>

### 白底产品图拼成Bundle主图 · `amazon-bundle-image-composer`

用确定性合成把分组产品照片排成白底组合图，保留包装文字和真实外观。

- 输入：按分组命名规则准备的产品白底图片、布局需求；运行需Python与Pillow。
- 输出：2000×2000白底JPG组合主图。
- 调用例：把这些端子和工具的白底图按组拼成Bundle主图，保留原包装文字。
- 边界：只做现有素材合成；生活方式场景、产品重绘或Listing文案需其他流程。
- [技能入口](amazon-bundle-image-composer/SKILL.md)

<a id="amazon-bundle-automation"></a>

### 飞书驱动的Bundle图文流程 · `amazon-bundle-automation`

读取飞书中2–5个ASIN一组的记录，采集产品资料、合成图片、生成组合文案并回写指定字段。

- 输入：配置好的飞书Base与字段、ASIN组、Amazon页面访问及原项目合成脚本。
- 输出：Bundle主图、标题、Item Highlights、五点与飞书字段更新。
- 调用例：根据这张飞书表的ASIN组生成Bundle图和文案，并写回指定Bundle字段。
- 边界：适合已有组套方案后的图文执行；不代替组套产品验证，回写需当前任务授权及可用飞书接口。
- [技能入口](amazon-bundle-automation/SKILL.md)

<a id="doubao-cross-border-growth-content"></a>

### 跨境短视频与达人内容运营 · `doubao-cross-border-growth-content`

基于已确认产品证据制作短视频、直播、UGC、达人Brief、本地化内容与创意测试安排。

- 输入：目标市场/渠道、真实规格卖点、可用素材、授权/优惠信息与内容目标。
- 输出：脚本、Hook矩阵、达人Brief、多语字幕、内容日历或测试方案，按任务选择。
- 调用例：给美国站这款产品做3条UGC脚本和达人Brief，所有性能说法都要有资料支持。
- 边界：主责内容生产；纯预算、竞价、扩量和停投决策只做证据检查，详细广告动作使用广告技能。
- [技能入口](doubao-cross-border-growth-content/SKILL.md)

<a id="apollo-skill-reddit-aplus-v1"></a>

### Reddit调研到A+图片方案与验收 · `apollo-skill-reddit-aplus-v1`

结合阿波罗上下篇，将已有Reddit讨论与产品事实转成问题面、卖点人群、视觉令牌、A+模块方案、出图提示词及验收清单。适用于从消费者证据规划A+或检查图片任务重复；成品图生成与文字合成需另接工具，包内不含绘图引擎。

- 输入：已采集帖子/评论JSON、产品事实、反证、品牌brief；做成品时另需可用A+模块规格、原始品牌资产和绘图/排版工具。
- 输出：问题面与卖点证据、设计令牌、模块任务表、出图提示词、成品验收清单；已有图片可选基础验色。
- [上篇：问题面、卖点与视觉](https://mp.weixin.qq.com/s/Tf7oPTg3De8ACaE8Ez93cQ) → [下篇：模块、素材、文案合成与验收](https://mp.weixin.qq.com/s/NEVwgac8TFBrgsgDK4QqDQ)，合为一个五步流程。
- 调用例：用 $apollo-skill-reddit-aplus-v1 按上下篇五步，为本次产品规划A+。先给模块任务、提示词和验收清单；需要成品时另外接绘图与可控排版。
- 边界：上下篇对应同一套五步Skill。两个ZIP的SHA256及29个文件完全一致，不是上下两套工具或新版；只保留一个入口。；文章完整流程包含竞品A+研究、AI生成底图、正式文案合成及最终验收；当前脚本输出方案/提示词/清单及可选验色，不含竞品A+自动采集、绘图、叠字或版面越界自动检测。；默认脚本的5个图片位置混合主图、副图与A+，并非下篇的5张A+成品复现；用户只做A+时先按当前后台可用模块重排，主图与A+规则分别核对。；问题面统计是去重文档数，不是人数或市场规模；讨论频次只帮助发现问题，卖点优先级还要结合产品定位、反证、实际能力与亚马逊需求证据。；猫粮演示的无鸡、单蛋白、78%及健康表述不能照搬；A+尺寸按当前账号/站点/模块核实。竞品只研究内容任务，不复制品牌资产，也不把未披露特征认作不存在。
- [技能入口](apollo-skill-reddit-aplus-v1/SKILL.md) · [上下篇整合与实现核对](apollo-skill-reddit-aplus-v1/references/article-notes.md)。此前合成demo离线通过；成品制作与视觉效果未验收。

<a id="planning"></a>

## 经营计划、库存与合规（4项）

<a id="artifact-template-amazon-performance-plan"></a>

### 月度业绩与广告预算计划表 · `artifact-template-amazon-performance-plan`

把销量、市占或排名目标拆到父子体，反推点击、预算、订单利润与分阶段日均计划。

- 输入：目标月份、父子体关系、历史销售/广告/利润、库存与计划工作簿或参考模板。
- 输出：可核算的月度Excel业绩计划，含B/C端SP/SB预算、利润及阶段安排。
- 调用例：按这些历史报表，给下个月拆父子体目标、B/C端SP/SB预算和广告后订单毛利。
- 边界：适合整月目标与经营预算；预算测算以效率和容量为条件，不保证达标，不直接调整真实广告。
- [技能入口](artifact-template-amazon-performance-plan/SKILL.md)

<a id="doubao-ecommerce-proposal"></a>

### 电商活动完整策划方案 · `doubao-ecommerce-proposal`

围绕节点、目标、人群、货品、促销、流量、预算和履约，组织可执行活动计划。

- 输入：平台、品类、活动节点、目标、预算、库存、价格权限、历史资料与品牌素材。
- 输出：包含正文、表格与视觉落位的HTML活动方案及执行/复盘安排。
- 调用例：为黑五做一份Amazon站内外联动活动方案，按货品、优惠、预算和库存拆解。
- 边界：适合完整活动策划；只改Listing、做一张图片或算单个广告出价时不用它。
- [技能入口](doubao-ecommerce-proposal/SKILL.md)

<a id="amazon-clearance-jp-us"></a>

### 日本/美国逐SKU清货与弃置测算 · `amazon-clearance-jp-us`

比较提前弃置、原速清货和增投清完的未来净回收，明确仓储、超龄与广告等费用。 可统一口径比较Outlet、Coupon等可用渠道。

- 输入：JP/US SKU库存、单件包装尺寸重量、采购头程、售价费用、销量与计划截止日。
- 输出：逐SKU方案、总亏损、未来净回收、预算上限和截止剩货处理比较。
- 调用例：比较这批日本和美国库存提前弃置、按原速卖和增投清完，给出每个SKU的亏损与操作上限。
- 边界：适合带截止日、仓储和弃置成本的完整测算；费用需核对当期规则，计算不等于执行弃置。
- [技能入口](amazon-clearance-jp-us/SKILL.md)

<a id="doubao-ecommerce-compliance-tax-logistics"></a>

### 跨境合规、税务与物流风险梳理 · `doubao-ecommerce-compliance-tax-logistics`

按产品、国家、平台和履约路径，梳理准入认证、标签宣称、税务/IP、清关与物流成本资料。

- 输入：产品事实、目的国、平台、履约方式；发票、装箱单、报价、认证资料按具体任务提供。
- 输出：风险与资料缺口清单、核验路径、单证建议或有来源的成本测算文件。
- 调用例：检查这批五金配件发往美国FBA需要哪些合规和清关资料，并复核报价与落地成本。
- 边界：属于跨境配套；税务、法规与费用需核对当前权威资料，不把方法建议当最终法律认定。
- [技能入口](doubao-ecommerce-compliance-tax-logistics/SKILL.md)

<a id="monitoring"></a>

## 页面巡检与转化排名预警（2项）

<a id="amazon-listing-monitor"></a>

### 页面即时巡检与持续变化比较 · `amazon-listing-monitor`

立即检查前台健康状态，或按站点、配送上下文和确认身份进行SQLite快照比较。

- 输入：ASIN、站点、可选卖家与关键词；持续比较另需含真实身份/时间/配送上下文的快照。
- 输出：巡检报告、当前可见状态、基线与变化JSON、采集和身份异常。
- 调用例：检查这些ASIN的购物车和配送；再用确认身份的快照与本地基线比较。
- 边界：立即巡检无需飞书；比较器不自动采集、调度或通知。离线9项通过，网站/飞书/部署未验证。
- [技能入口](amazon-listing-monitor/SKILL.md)

<a id="zach-sif-cvr-threshold-analyzer"></a>

### 业务CVR与SIF自然排名预警 · `zach-sif-cvr-threshold-analyzer`

对齐日业务转化和SIF关键词自然排名，回测哪些转化区间更常伴随排名波动，并给出候选观察线。

- 输入：单ASIN日级业务报表、SIF日级关键词缓存；核心词、起投日可选。
- 输出：候选CVR阈值、预警指标、排名事件及CSV/HTML分析报告。
- 调用例：用zach-sif-cvr-threshold-analyzer分析这份业务日报与SIF缓存。
- 边界：作者5项本地测试通过，含样例端到端；真实分析仍需SIF缓存和业务报表。
- [技能入口](zach-sif-cvr-threshold-analyzer/SKILL.md)

<a id="tooling"></a>

## 运营流程沉淀工具（1项）

<a id="zach-seller-skill-creator"></a>

### 把运营流程做成可调用Skill · `zach-seller-skill-creator`

梳理运营目标、步骤、方法、调用方式和输出，编写Skill及支持资源，并按所选阶段评估和迭代。

- 输入：重复性运营流程、业务目标、步骤、方法、触发方式、输出要求与样例。
- 输出：Skill文件与支持资源、评测任务、结果对照和打包材料，按所选阶段推进。
- 调用例：用zach-seller-skill-creator把我的每周广告复盘流程写成Skill。
- 边界：UTF-8模式自校验通过；六问引导可用，Claude/API描述优化链尚未实测。
- [技能入口](zach-seller-skill-creator/SKILL.md)

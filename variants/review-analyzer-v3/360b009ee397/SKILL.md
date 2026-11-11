---
name: review-analyzer-v3
description: >
  Amazon VOC deep analysis skill. Produces a 19-chapter (〇~十八) interactive HTML report covering:
  user personas, pain point root cause analysis (逐条差评阅读), competitor benchmarking
  (Listing + reviews + Q&A + visual comparison), P0/P1/P2 action matrix, image strategy brief,
  A+ content plan, and CDQ-compliant listing copy. Integrates with Feishu for listing data,
  main images, A+ previews, and Alexa Q&A.
  TRIGGER: user wants to analyze Amazon product reviews, generate VOC reports, do competitor
  analysis, or produce listing/image/A+ deliverables for a product category.
---

# Review Analyzer v3 — Amazon VOC 深度分析

## 维护与同步

本文件 `review-analyzer-v3/SKILL.md` 是技能规则的唯一主版本。Codex 实际加载的
`.agents/skills/review-analyzer-v3/SKILL.md` 是同步副本，不应单独编辑。

修改本文件后执行：

```bash
python tools/sync_skill.py --sync
```

仅检查两份文件是否一致：

```bash
python tools/sync_skill.py --check
```

## 分析意图路由

使用 Skill 时优先识别用户的最终用途，并将其作为输出合同：

| 用户表达 | analysis_intent | 产出 |
|---------|-----------------|------|
| 优化老链接、优化图片/A+/文案、Listing 优化 | `listing_optimization` | 保留第十六至十八章及图片、A+、CDQ Listing 文件 |
| 新品开发、产品定义、组套方案、SKU 组合 | `product_development` | 新品机会、产品概念、组套架构、样品验证；随后为选定未来 SKU 生成独立图片、A+ 和 Listing 草案，不生成老链接文案 |
| 两个都要、优化老链接同时寻找新品机会 | `both` | 共享诊断，两个分支分别生成并严格隔离 |

用户没有明确说明时，默认 `listing_optimization`，保持兼容。新品概念、未来组件和待验证功能禁止进入当前产品的图片、A+ 或 Listing。

CLI 对应参数：

```bash
python main.py data/reviews.xlsx --analysis-intent listing_optimization
python main.py data/reviews.xlsx --analysis-intent product_development
python main.py data/reviews.xlsx --analysis-intent both
python main.py data/reviews.xlsx --analysis-intent product_development --development-stage prototype --development-target S1 --generate-all
python main.py data/reviews.xlsx --supplemental-dir data --supplemental-mode semantic_only
```

## 补充证据层

用户提供购物篮、人口统计、搜索查询绩效或搜索目录绩效文件时，将它们作为与 VOC 隔离的补充证据，不计入评论频次：

- `[购物篮行为]`：提取实际共购关系，用于验证任务链和组套候选；共购不等于应当捆绑。
- `[品牌人口统计]`：只作为品牌级背景，禁止给某个 ASIN 或评论强行分配年龄、性别、收入、教育画像。
- `[搜索词语义]`：提取原始查询文本，补充用户用语、场景和任务；不得用搜索量或排序证明需求优先级。
- `[目录表现]`：提取 ASIN、标题、分类和结果背景；不能解释点击、购买或放弃的根因。
- `[跨数据源验证]`：只有当评论/Q&A 的任务证据与购物篮或查询意图一致时使用。

购物篮章节必须区分“目标父体直接共购”与“同系列/相关ASIN共购”，排除明显噪声，并以最终总结结束：实际证明了什么任务链、对组套路线有什么影响、哪些实体组套/组件数量/规格比例仍未被证明。不能只罗列共购商品。

品牌视图搜索查询不是目标ASIN专属搜索词。先读取全部去重原始词，再按产品形态筛成“直接相关核心词”和“相邻连接器/替代方案词”；通用压线钳、环形、叉形、对接、热缩、旗形、T-Tap等词不得混入盒装尼龙铲型核心买家语言，除非原词同时明确包含目标产品形态。报告必须披露总词数、直接相关词数和相邻词数。

默认 `semantic_only`，不把 CTR、CVR、销量、销售额等绩效字段放入分析提示词。仅当用户明确选择 `contextual_validation` 时保留在独立 `contextual_metrics` 中，仍禁止单指标归因、排序或预测。

## 核心能力

输入：Excel 评论数据（按品类分 sheet）+ 飞书 Listing/Alexa Q&A 数据
输出：19 章（〇至十八）交互式 HTML 报告，结构如下：

### 诊断层（〇~六章）— 看清自己
- 第一屏判断：核心 Thesis + 任务链（从买到用的完整链路，标注每步的翻车风险）
- 洞察总览：覆盖率账本 + 核心判断 + 三直觉
- 数据概览：维度统计（标注信度等级）+ 数据信号
- 用户画像：3 个画像 × 场景 × 核心诉求
- 典型用户解析：3 个用户故事 × 原话锚定
- 卖点验证：Listing 声称 vs 评论实际感知，每个卖点五层分析（核心发现+数据支撑+期望落差+典型原话+用户描述）
- 痛点归因：差评逐条阅读 → 失败模式分类 → 四象限定位 → P1-P4 加权榜 → 每个痛点完整链路（任务→失败→后果+根源+分歧边界+如果改产品/如果改表达）

### 深挖层（七~十二章）— 理解用户
- 第七、八章按项目的最高信息增量动态选题。组套开发优先使用“规格消耗与配比证据”“补充证据及边界”等直接影响决策的主题。
- 评分情感背离、假好评/妥协信号仅在样本量、评分分布和正文行为证据确有信息增量时启用；不得为了维持固定章名机械占章。
- 使用场景 × 痛点交叉分析
- 用户核心任务 JTBD 地图
- 关键词话题聚类
- 购买动机归因链

### 竞品层（十三章）— 看清别人
把自己分析透了再看竞品。五个 Part：
- **Part 1: Listing 学习** — 标题公式提炼 + Bullet 结构逐竞品对比（BOLD引导词/参数前置/规格透明三种模式）
- **Part 2: 评论分析** — 好评亮点→卖点转化 + 全品类差评交叉对比 + 各竞品独有问题×对策
- **Part 3: Q&A 犹豫点** — 全品类高频问题汇总 × 是否已回答 × 行动
- **Part 4: 定位总图** — 飞书真实评分×真实评论量×评论库行为证据结构 + 五大战略判断；分层样本不得计算产品差评率
- **Part 5: 视觉对比** — 全品类一览表 + 主图风格对比 + Bullet逐竞品对比 + A+对比 + Gap分析

竞品评论库样本超过500条时，第十三章必须同时提供：逐评论VOC证据账本、主要ASIN样本风险结构、场景×任务×痛点、正文行为失败模式、根因链、原话锚点、正向价值和Q&A犹豫点。每条评论只计一个主问题，次要问题不得重复进入标题频次；人物、场景、任务或结果无法从原文确认时必须标记信息不足并保留在评论库样本分母中。只做标签汇总或关键词命中子集不能称为“评论库样本逐条深度分析”。缺少完整竞品Listing/图片/A+数据时必须明确写出资料缺口，不得用评论推测视觉结论。

### 行动层（十四~十五章）— 做决定
- **十四章：潜在机会与差异化** — 基于本品优势和竞品弱点的机会识别（每个机会含核心发现+行动建议+VOC锚点）
- **十五章：改进建议与优先级** — 三栏分类（产品改进/表达优化/防御声明）+ 快速胜利清单 + 决策总结

### 产出层（十六~十八章）— 写方案
- 7 张图策略 Brief（每张图含 VOC 回答的问题、内容方向、文案密度、VOC 锚点、避坑指南）
- A+ 5 模块方案（trust_clarity 策略 + 买家浏览路径设计 + 合规约束）
- CDQ 合规 Listing 文案（Title + Highlights + 5 Bullets + Description + Search Terms + 与原版对比表）。Highlights 只写 Title 之外、证据充分的 feature / benefit-led feature / comparison-relevant detail，不自动承接标题溢出信息
- Title 固定保留 Brand + Category/Compound Category；Critical Spec、Variant Spec 与 Core Differentiator 不设全品类固定顺序，按买家选型重要性、证据强度、短字符清晰度和点击价值动态竞争剩余字符。被移出的信息只回候选池
- Highlights 不只是差异卖点栏。使用三条独立证据链：产品方确认、规格/BOM/认证/测试、飞书、当前 Listing 或图片等可追溯来源判断“能不能写”；评论/Q&A判断“买家为什么在意、解决什么任务及应排多前”；竞品 Listing/图片/评论判断“能不能称为差异优势”。评论没有提到某项产品事实，不等于产品没有该特性；但信息必须来源可追溯、适用范围明确且不存在事实冲突
- 产品事实状态统一为 `confirmed`（产品方或一手资料明确确认）、`source_consistent`（多个现有资料一致且无冲突）、`conditional_scope`（仅部分子体/版本成立，必须写清边界）、`conflicted`（来源冲突，禁止发布直至确认）。单一旧 Listing 或父体继承信息不得自动视为全子体事实
- Highlights 场景优先写“可复用的具体任务”，例如 `Boat Fuse Box Wiring`、`Trailer Light Repairs`、`Custom Vehicle Harness Rewiring`，而不是只写 `Marine/Automotive Use`。具体子场景必须统计独立 review_id 支持数；单条故事可以保留为证据，但不得仅因更具体就压过多条稳定场景
- 包装优势必须做竞品结构比较：是否有盒、是否分格、固定隔板或可拆规格盒、是否串格、卡扣/铰链、能否补充复用。竞品也具备普通分格时，`Organized Storage Case`/`Separated Compartments` 只能作为共性信息；只有结构层级确实不同才进入 Highlights 前部
- Highlights 排序以买家决策价值为主序，竞品差异只加权：首要购买触发/阻碍 → 能证明或强化该决策的客观差异 → 选型、安装防错与具体任务场景 → 不重复Title的自然流量词。竞品也写到的核心材质、密封、适配、食品接触、耐温或质量卖点，只降低差异等级，不取消 Highlights 准入；应标记为品类关键决策信息，不得冒充独有差异。非流量短语必须使用可追溯的美国市场惯用表达，来源限美国 Review/Q&A、本品或竞品美国站 Listing/图片文字、行业惯用技术表达；倒装或电报式查询转入 Search Terms
- Review向Listing Generator输出Buyer Signal时必须带 `related_info_unit_ids`，并尽量携带独立review数、加权支持数、近期12个月支持数和ASIN覆盖。评论不足时按 Q&A → 竞品共识 → 产品规格/图片 → 本品Listing 回退；本品Listing只能证明产品事实与卖家主张，不能单独证明买家重要性，必须标记 `listing_only`
- 每个 Highlights 短语必须记录 `phrase_class`、`decision_role`、`phrase_source`、`source_text`、`normalization_type`、`us_expression_status`。流量词另记 `traffic_source_status` 与有效 `aba_rank`：只允许 SellerSprite 确认的目标 ASIN 流量词 `target_asin_exact`，或 SellerSprite 确认的同父体核心流量词在重新匹配子体端子类型、颜色、数量、尺寸、公母、线规及功能后标记 `parent_shared_revalidated`；广告成交词或无 ABA 排名查询只能作为买家语言，不得冒充流量词
- 建立 Title↔Highlights 联动校验：Title ≤75、Highlights ≤125；共享普通语法词允许，但不得重复 Title 已拥有的品牌、品类身份、数量、单位、范围、性别或核心规格信息单元。包含同一品类词根的短语只有在新增客观决策信息时才允许，例如 Title 有 `Ring Terminals` 时 `Battery and Ground Stud Connections` 可写，单独重复 `Ring Terminals` 不可写
- Highlights 前75字符优先承载最高决策价值信息，至少出现一个 `selection_relevant`、`comparison_relevant` 或 `differentiating` 短语，不得只有流量词；若流量词排在尚未写入的更高决策价值短语之前，校验失败。Highlights 默认争取提供至少 2 个新的买家决策信息单元；若只有 1 个高价值、强证据且需要完整表达的短语，可保留单一亮点并记录例外原因，不为凑数量或填满125字符加入弱信息
- Search Terms 按完整候选短语判重，不按词根、词形或单词重合判重。只统一大小写、标点和多余空格；只有候选短语整体已在 Title、Highlights、某一条 Bullet 或 Description 中连续出现时才排除。前台有 `wire connectors` 时，`marine wire connectors` 仍整条保留；`wire connectors` 与 `wiring connectors` 也不视为同一短语
- 每条 SellerSprite、广告或历史严格相关候选短语必须整条进入审计链和字符预算，不拆词、不删词、不把剩余单词重新拼成 Search Terms。规范化后完全相同的候选短语只保留一次；产品类型、规格、颜色、公母、品牌、ASIN及事实冲突门禁继续生效。按证据优先级把完整短语装入不超过250字节的字段，放不下则跳过整条短语

## 报告质量标准

以下技法来自铲型报告的最佳实践，每个新品类报告都应遵循：

1. **"白话"引导语** — 每章开头用 amber blockquote 用大白话解释这章讲什么，降低非技术读者门槛
2. **五层卖点验证** — 核心发现 → 数据支撑 → 期望落差 → 典型原话 → 用户如何描述好处
3. **完整痛点链路** — 任务→失败→后果 + 分歧边界判断 + "如果改产品"vs"如果改表达"双路径方案
4. **Mermaid 四象限痛点图** — 将差评分为 critical_mass / silent_killer / market_signal / noise
5. **insight-box 总结** — 每个大节末尾用 insight-box 提炼关键判断，方便快速浏览
6. **本品/竞品严格分层** — 〇~十二章只谈本品，第十三章集中做竞品。不混在一起对比
6.5. **父体评论去重与子体证据边界** — 用户提供多个 `--our-asins` 时，先按 `review_id + 评论正文` 对父体评论去重；同一 review_id 同时映射到多个子体时只计一次父体频次，并披露共享映射。分别列出每个子体的原始行数、独立 review_id 数和 0 评论子体；正文未明确变体时禁止把父体评论强归因到某个子体。
7. **review_id 锚定** — 所有原话引用标注 ASIN+星级+review_id，所有统计标注 [评论库样本内全量]/[Deep Mode]/信度等级
8. **数据来源区分** — 区分 [评论库样本内全量打标]（可能是分层样本）vs [Deep Mode逐条]（样本内深读）vs [飞书数据]（真实评分/评论数、Listing/A+/Q&A）
8.1. **抽样设计声明** — 先确认评论库是产品评论全集、随机样本、按星级分层样本还是其他定向抓取。按星级分层时，样本星级构成、样本均分、低星占比、问题占比、ASIN lift均不能解释为产品真实分布、差评率、故障率或市场发生率；只用于发现行为机制、根因链和待验证方向。产品真实评分与评论数使用飞书Listing记录，并标注快照时间。
8.5. **补充文件可见性** — 用户提供购物篮、人口统计、搜索查询或搜索目录文件后，最终HTML必须显示每个文件的行数、使用位置、有效结论和禁止推断项。不能只把文件解析到JSON或在附录一句带过。
9. **行为优先，追问为什么** — 不把“喜欢/不喜欢”当需求。每个关键发现尽量还原为“人物-时刻-环境-约束 → 行为 → 任务进展 → 结果 → 根因 → 产品回应 → 页面场景价值”；没有评论证据的部分标为 `[推断]`。
9.5. **确定性场景账本** — 每条评论最多归入一个主场景，披露场景识别覆盖率，同时输出“占全部评论比例”和“占已识别场景比例”。每个场景内部交叉统计任务未完成、功能、材质、做工、耐用、易用、兼容性等痛点；场景内痛点以该场景评论数为分母，因多标签可合计超过 100%，必须附 review_id、原话及行为证据链。
10. **纯 VOC 指标边界** — 可以接收去重后的用户原始搜索词文本，仅用于参考买家用语、意图、场景、约束、任务、期望结果及关键词相关性；不把出现次数当需求量或优先级。仍不索取、不接入、不分析、不推测搜索词表现、CTR、CVR、退货率、广告指标、ROI 或版本实验数据；所有产出只称为“VOC 驱动的 Listing 假设”，不承诺经营结果。

## 分析方法

### Phase 0：Pipeline 打标（机械层，可选）
运行 `main.py` 自动完成 AI 打标（25 维度标签）。不是必选项——如果已有打标数据可跳过。
- 每条评论额外提取独立 `behavior_evidence`：人物/时刻/环境/约束→行为→任务→结果→为什么链；该对象不计入标签频次
- 自动拉取飞书 Listing 和 Alexa Q&A 数据
- 飞书品牌自动识别分辨本品/竞品 ASIN
- 指定 `--our-asins` 后，画像、场景、痛点、卖点和〇~十二章只使用去重后的本品评论；竞品评论进入独立 `competitor_reference`，不改变本品频次
- 注意：Phase 3 CLI 可能返回短摘要（<3000字），此时会尝试在 `output/*/` 下搜索当前 ASIN 匹配的已有报告加载。如果找不到，需用 Deep Mode 手动生成洞察。

### Phase 1：评论库样本内全量阅读 — 看清自己
逐条阅读用户提供的评论库原文，不再从库内二次抽样，不依赖 AI 标签；这不等于产品评论全集。
- 低星样本（★1-2）逐条阅读 → 失败模式归类 → 计数 + review_id 锚定
- 中星样本（★3-4）逐条阅读 → "差一点就五星"的改进信号
- 高星样本（★5，>100字）逐条阅读 → 卖点验证 + 买家用语提取
- 输出：〇~十二章

### Phase 2：竞品交叉 — 看清别人
把自己分析透了再看竞品，带着参照物去比。
- 竞品差评对比：同一失败模式在各竞品中占比 → 品类共性问题 vs 本品独有问题
- 竞品 Listing 学习：标题公式、Bullet 结构、买家用语 → 可提取的表达方式（飞书 listing 表提供完整数据）
- 竞品 Q&A 分析：全品类高频问题 → 转化阻碍 + 必须在 Listing 中主动回答的问题（飞书 Alexa 表）
- 竞品视觉对比：主图风格 + A+ 对比 + Gap 分析（飞书主图预览/A+预览数据）
- 输出：十三章（竞品深度分析，5 个 Part）

### Phase 3：综合判断 — 做决定
自己看完了、竞品也比完了，现在回答"所以呢"。
- 综合判断：哪些必须修、哪些是品类通病不急着修、哪些靠改表达就能消化
- 优先级排序：频次高 + 只有我们有 → 紧急修；频次高 + 全品类都有 → 差异化机会
- 区分证据等级：[评论直接证据] vs [实物验证假设]，不做无证据猜测
- 输出：十四章（机会与差异化）+ 十五章（改进建议）

### Phase 4：VOC 驱动产出 — 写方案
每条产出必须锚定到 Phase 1 的用户原话，不说"应该做 XX"，说"因为用户说了 XX，所以做 YY"。
- 7 张图策略 Brief：每张图对应一个差评暴露的信任缺口
- A+ 5 模块方案：trust_clarity 策略，带买家浏览路径设计
- CDQ 合规 Listing 文案：每条改写可追溯原版差异
- 输出：十六~十八章（产出层）

### 可选分支：新品与组套开发

仅当 `analysis_intent` 为 `product_development` 或 `both` 时启用：

- 机会路由：`existing_listing | current_product_improvement | new_product | new_bundle | insufficient_evidence`
- 新品机会卡：场景、约束、任务失败、根因、产品回应、证据、待验证项
- 组套架构：入门/场景专用/专业/补充耗材/无工具版本，仅在 VOC 有证据时生成
- 样品验证：任务完成、组件匹配、兼容边界、包装识别及失败模式
- 新品发布门按顺序检查：问题成立 → 回应路线选定 → 样品完成测试 → 用户任务测试通过 → 产品定义批准
- 独立文件：`product_development_brief.json`、`bundle_architecture.json`、`prototype_validation_plan.json`
- `concept/prototype` 阶段只允许内部线框、证据槽位和内容分配，不生成可发布 Title、Highlights、Bullets、Description 或 Search Terms
- 五道发布门全部通过并选择一个 `concept_id/sku_id` 后，才独立生成可发布候选 `new_product_image_strategy_brief.json`、`new_product_aplus_content_plan.json`、`new_product_listing_copy.json`
- 未经验证的功能必须进入 conditional claim ledger 和 `proof_needed`
- 不输出当前老链接可发布文案；未来概念必须进入 `current_listing_exclusions`，新品文件不能覆盖老链接文件

## 前置准备
1. Excel 评论数据放入 `data/`，按品类分 sheet（含 ASIN/评论正文/星级/日期/品牌等列）
2. 飞书 Listing 和 Alexa Q&A 表需在 `.env` 中配置飞书凭据
3. HTML 报告模板和渲染引擎位于 `src/templates/deep-voc/`（`render.py` + `report_template.html` + `meta.json`）

## 触发方式
```
分析[品类名称]的评论
```
按四步法执行：评论库样本内全量阅读 → 竞品交叉 → 综合判断 → VOC 驱动产出。

报告保存至 `output/{品类}-{日期}/深度洞察报告_{品类}.html`。

## 已知限制
- Pipeline Phase 3（CLI 生成洞察）对 54K 字符的大 prompt 几乎总是返回短摘要。已在 `insights_generator.py` 中修复兜底逻辑：不再从项目根目录随机加载 `VOC报告*.md`，改为按当前 ASIN 在 output 子目录中匹配已有报告。
- `src/templates/deep-voc/report_template.html` 当前是铲型报告的完整 HTML（作为 CSS/布局参考），不是纯模板。后续应改为纯数据驱动模板。

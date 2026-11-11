---
name: competitive-analysis
description: 竞品调研报告 — 一键生成 Amazon 竞品 HTML + Excel 双格式报告，覆盖 7 大板块（市场全景/竞品对比/评论洞察/关键词/进入性分析/策略/利润模型）
---

# 竞品调研报告 — 生成规则与逻辑

## 首次使用提示

当用户第一次调用本技能或询问如何使用竞品调研功能时，输出以下引导语：

> 竞品调研 SKILL 已就绪。把以下信息发给我即可：
>
> 1. 竞品数据 Excel 路径（建议命名：`产品关键词+竞品.xlsx`，如 `hose clamp pliers竞品.xlsx`）
> 2. 评论数据 Excel 路径 或 无（建议命名：`产品关键词+评论.xlsx`）
> 3. 要调研的产品关键词，如 `hose clamp pliers`
>
> 我会从关键词推断产品配置，自动解析数据、拉取关键词、生成 HTML + Excel 双格式报告。

---

## 触发规则（自动执行，无需确认）

**当用户提供竞品数据源文件（.xlsx）时，立即自动执行以下全流程，不等待用户确认：**

1. 检测到 `.xlsx` 文件 → 识别为竞品数据源
2. 如果有第二个 `.xlsx` → 识别为评论数据源
3. 推断 `--product` 参数（从文件名或已有 config 匹配）
4. 执行 `node run_all.js --src "<Excel路径>" --review-src "<评论路径>" --product <product_key>`
   - **内部自动完成**: 数据解析 → 评论摘要 → **大盘关键词 MCP 拉取**（`fetch_keywords_aba.js`）→ **ASIN 流量关键词 MCP 拉取**（`fetch_asin_keywords.js`）→ HTML + Excel 报告
   - **流量词数据源**: 卖家精灵 MCP `traffic_keyword`（每父体取销量最高子 ASIN 的 Top 3 自然搜索词），由 `fetch_asin_keywords.js` 自动调用
   - **大盘词数据源**: 卖家精灵 MCP `keyword_miner`（关键词发现+流量数据）+ `aba_research_trend`（ABA排名），由 `fetch_keywords_aba.js` 自动调用。`keyword_research` 对 niche 关键词返回 Amazon 全网热词而非品类相关词，已弃用
5. 无评论数据源 → 加 `--skip-reviews`，报告评论列显示"暂无评价数据"
6. 新品类无 config → `run_all.js` 自动创建最小配置（需 `--name` 和 `--seed`）
7. 报告生成后自动在浏览器打开 HTML

**用户说"输出XX产品竞品调研报告"同样触发。**

**文件不存在时提醒用户提供正确的路径，不要自行猜测。**

---

## 零、统一报告引擎架构

**所有品类的竞品调研使用同一套报告引擎**，产品差异通过配置文件驱动。换产品只需换一份配置文件，生成器代码不变。

### 目录结构
```
Competitive Analysis/
  engine/
    helpers.js           — 共享工具函数（$N, $P, estFba, RT, downloadImage, styles...）
    schema.js            — 规范字段名 + normalize()
    gen_html.js           — 统一 HTML 生成器（读配置+数据 → 完整HTML）
    gen_excel.js          — 统一 Excel 生成器（读配置+数据 → 7工作表Excel）
  config/
    hose_clamp_pliers.js  — 软管夹钳产品配置（列定义/分类函数/SKU方案/策略内容）
    spring_hose_clamps.js — 弹簧卡箍产品配置（待迁移）
    grease_gun_coupler.js — 黄油枪接头产品配置（待迁移）
  run_report.js           — CLI 入口: node run_report.js <product_key>
  fetch_keywords_aba.js    — 大盘关键词+ABA排名拉取脚本
  fetch_asin_keywords.js   — ASIN级流量关键词拉取脚本
  build_data_from_excel.js — Spring Clamp 数据解析器
  parse_pliers_data.js     — Hose Clamp Pliers 数据解析器
```

### 报告生成命令
```bash
node run_report.js hose_clamp_pliers   # 生成 Hose Clamp Pliers 报告
node run_report.js spring_hose_clamps   # 生成 Spring Clamp 报告（待实现配置）
node run_report.js grease_gun_coupler   # 生成 Grease Gun Coupler 报告（待实现配置）
```

### 配置文件结构
每个 `config/{product}.js` 导出：
- **元数据**: name, productKey, outputName, rate
- **数据源**: 各 JSON 文件名、缓存目录
- **产品助手函数**: classifyGroup, classifyType, extractColor, extractPieceCount, extractSize
- **列定义**: buildColumns() → 每列的 header, width, type/render
- **章节内容**: buildEntryScores(), buildSkuPlans(), buildCompetitorComparison(), buildTypeRows()
- **关键词**: keywordList, marketKeywordMeta, keywordSummaryTemplate
- **策略内容**: section1.intro, section6.phases, newProductFilter

### 数据 Schema（规范字段名）
所有数据通过 `engine/schema.js` 中定义的规范字段名，确保跨产品一致。

---

### Spring Hose Clamps — Excel 数据源
- **数据源**: Seller Sprite 导出的 Excel `竞品调研数据源/spring hose clamps.xlsx`（1309行×63列）
- **转换脚本**: `build_data_from_excel.js` → 输出 `all_groups_data.json` + `parent_variations.json`
- **子体数据**: Excel [19] 子体销量、[20] 子体销售额直接读取；数据源为空白时报告中显示 "-"（不做兜底拆分）
- **变体维度**: 从 Excel [1] SKU 列自动解析变体差异（Color/Size/Style/Item Package Quantity），存入 `all_groups_data.json` 的 `color`/`material`/`hasPliers`/`sizeMm`/`pieceCount` 字段
- **关键词**: 需要从 MCP 补充（Excel 不含关键词数据）

#### Spring Hose Clamps 竞品分析维度
从 SKU 变体数据自动识别出 6 个差异化维度：

| 维度 | 来源 | 报告列 | 说明 |
|------|------|--------|------|
| 尺寸 (Size) | SKU Size 属性 / 标题 | 尺寸 | mm 或 inch 管径，如 `6mm`、`6-25mm` |
| 数量 (Piece Count) | SKU + 标题 | 数量 | 每包件数，如 `80`、`210` |
| 颜色 (Color) | SKU Color 属性 | 颜色 | 黑色/银色/金色/灰色/蓝色/红色/镀锌（报告列名为"颜色"，非"产品特征"） |
| 材质 (Material) | 标题关键词 | (颜色列包含) | 碳钢/不锈钢/锰钢，颜色可辅助推断材质（黑色=可能65Mn，金色=镀锌碳钢） |
| 含钳子 (Pliers) | SKU + 标题 | 类型 | 决定是 MegaKit 还是普通 AssortKit |
| 套装结构 | SKU + 标题 | 类型 | 单规格/多规格套装/套装+钳子/恒压型 |
| 单价 (Unit Price) | price÷pieceCount | 单价 | 仅当数量>1时显示，否则 "-" |

#### Spring Hose Clamps 报告列 (25列)
`# | 主图 | 品牌 | 子ASIN | 变体名称 | 数量 | 尺寸 | 类型 | 价格 | 单价 | 上架日期 | BSR排名 | 父体月销 | 子体月销 | 子体月销额 | FBA费 | 评分/评价 | 颜色 | 好评总结 | 差评总结 | 目标人群 | 使用场景 | 关键词#1 | 关键词#2 | 关键词#3`

- **好评/差评总结**: 从 `review_summaries.json` 读取，为基于所有评论的综合提炼结论（非原始评论摘录）
- **使用场景**: 从评论中自动提取的场景关键词（如"汽车油管/真空管 / 园林机械"）
- **目标人群**: 根据使用场景自动推导（如"汽车维修工/DIY / 园林工人/DIY"）
- **BSR排名**: Excel 中精简为两行显示（大类+BSR# / 小类+BSR#），HTML 中保持分行显示
- **关键词**: Excel 中严格三行格式，HTML 中用 `<br>` 分行

#### 策略内容规则（证据导向）
- **严禁编造未经证实的差异点**: 策略建议必须基于实际数据（评论痛点、竞品成功案例、市场空缺）
- **uxcell 304 不锈钢系列月销仅 107 件** → 不锈钢非当前买家核心决策因素，不可作为主推策略
- **顶部竞品 (Tnisesm/Rierdge/PEROMI) 全部为碳钢** → 碳钢是市场主流
- **策略方向优先级**: 品牌包装 > A+视频内容 > 场景化套装 > 多片数性价比 > 材质升级
- **每次修改策略内容后必须核实**: 检查竞品数据中是否有支撑该策略的证据

### Grease Gun Couplers — MCP 数据源
- **数据源**: Seller Sprite MCP API（关键词搜索 + BSR 类目交叉验证）
- **文件**: `all_competitors_data.json`

### Hose Clamp Pliers — Excel 数据源
- **数据源**: Seller Sprite 导出的 Excel `竞品调研数据源/Competitor-US-Last-30-days-464508.xlsx`（719行×63列）
- **转换脚本**: `parse_pliers_data.js` → 输出 `all_groups_data_pliers.json` + `all_competitors_data_pliers.json`
- **子体数据**: Excel [20] 子体销量、[21] 子体销售额直接读取；数据源为 null 时回退到 [17] 月销量（父体级）
- **父体数据**: Excel [17] 月销量（父体总销量）、[19] 月销售额（父体总销售额）
- **关键词**: 从 `keyword_data_pliers.json` 读取大盘关键词（含ABA排名），从 `asin_keywords_pliers.json` 读取每个父体顶级子ASIN的真实流量关键词（来源：卖家精灵 MCP `traffic_keyword` / `aba_research_trend`）
- **关键词脚本**: `fetch_keywords_aba.js`（大盘关键词+ABA排名）、`fetch_asin_keywords.js`（ASIN级流量关键词）—— 每次报告前运行以刷新数据
- **关键词列（23-25）**: 仅父体销量最高子体显示关键词，其他子体显示 "-"；每格三行格式：关键词 / 流量占比 + 流量值 / 自然# + 广告#
- **报告生成器**: `config/hose_clamp_pliers.js` + `engine/gen_html.js` + `engine/gen_excel.js`（统一引擎）
- **CLI 命令**: `node run_report.js hose_clamp_pliers`
- **输出**: `E:\竞品调研\Amazon Hose Clamp Pliers 竞品调研报告.html` / `.xlsx`

#### Hose Clamp Pliers 排除逻辑 (`parse_pliers_data.js` v3)
- **v3 升级**: 使用 `analyze_competitors.js` 通用分析器模块自动检测无关产品，替代旧版手动维护的品牌黑名单（33品牌）+ 父体排除列表（31 ASIN）
- 过滤流程: 读取 Excel → 全量分组（不预过滤）→ `analyzeAll(groups, "hose clamp pliers")` → 取 `results.keep` → 父体月销 > 50 过滤 → 保存
- 分析器内置 9 个混淆品类检测规则（Pinch-Off / Ear Clamp Kits / Spring Clamp Kits / CV Boot / Fuel Line Disconnect / Electrical / Pneumatic / Diagnostic / Plastic）
- 遵循用户规则“父体中有一条子体是相关竞品 → 保留整条父体”
- Borderline 分组自动输出供用户审核
- 仅保留父体月销 > 50 的竞品

---

## 一、数据源

### 1.1 竞品数据（三重来源，缺一不可）

**⚠️ 强制规则：所有品类的竞品调研必须执行以下三步，不可跳过任何一步。**

- **文件**: `all_competitors_data.json` 或 `all_groups_data.json`
- **来源1 — 关键词搜索**: Seller Sprite MCP 的 `keyword_miner` / `competitor_lookup` 按关键词搜产品，或 Excel 导出
- **来源2 — BSR 类目交叉验证**（强制）: `node bsr_cross_validate.js --keyword "品类关键词"` → 扫描所有相关类目节点的 Top 100 → 发现关键词搜索遗漏的竞品
- **来源3 — 手动补充**: `manual_competitors.json` — 用户已知但 Seller Sprite 未收录的竞品 ASIN
- **合并逻辑**: 关键词搜索结果 + BSR 遗漏竞品 + 手动补充 → 去重后得到最终列表
- **结构**: 父体(parent) + 子ASIN(children) 嵌套数组
- **站点**: Amazon US | **月份**: 近30天滚动

### 1.2 无关产品剔除标准流程（⚠️ 所有品类强制执行）

**核心原则：一次性全量审计，不做零散修补。**

此流程必须在数据解析完成后、报告生成前执行。用硬编码排除列表 + 分类检测函数组合，正则表达式仅作辅助。

#### 步骤 1：定义品类边界
在开始过滤前，明确回答：
- 本品类「是」什么？（产品定义、核心功能）
- 本品类边界在哪里？（哪些看似相关实则属于其他品类的产品？）
- 常见混淆品类有哪些？（例如：Hose Clamp Pliers 常与 Pinch-Off Pliers、Ear Clamp Kits 混淆）

#### 步骤 2：全量分类审计
初次过滤后，将所有剩余父体逐一打标签，输出完整列表让用户确认。标签包括：
- 疑似无关品类（如 PINCH-OFF / EAR-CLAMP / CV-BOOT / CLAMP-KIT / FUEL-DISC / ELECTRICAL / PNEUMATIC / COOLANT-TESTER）
- 灰色地带产品（功能重叠，需用户判断）
- 确认相关的产品

示例命令：
```
node -e "const data=JSON.parse(require('fs').readFileSync('all_groups_data.json','utf8'));
data.forEach((g,i) => {
  const t = (g.title||'').toLowerCase();
  let tags = [];
  if (t.includes('pinch off')) tags.push('PINCH-OFF');
  // ... 更多标签
  const tagStr = tags.length ? ' *** [' + tags.join(',') + '] ***' : '';
  console.log((i+1) + '. ' + g.brand + ' | ' + g.parent + ' | ' + g.parentUnits + 'u | $' + (g.price||0) + tagStr);
  console.log('   ' + g.title.substring(0,130));
});"
```

#### 步骤 3：用户确认排除名单
将标签列表呈现给用户，一次性确认所有需要排除的父体 ASIN。不可跳过此步骤自行判断。

#### 步骤 4：实施排除（三层机制）
1. **硬编码排除父体列表** (`excludeParents` Set): 用户确认无关的父体 ASIN，直接排除。最可靠。
2. **品类检测函数**: 对于可模式化检测的混淆品类，写专用函数（如 `isEarClampProduct`、`isClampKitProduct`）。检测条件必须精确，避免"radiator"这种通用词误杀。
3. **标题/品牌关键词**: 仅用于排除 100% 确定的 case（如 "electrical disconnect"、"wire stripper"）。

#### 步骤 5：验证
排除后重新输出全部剩余列表，确认 0 个无关标签残留，然后再生成报告。

**⚠️ 反模式（禁止）：**
- 用户指出一个 ASIN → 只修这个 ASIN → 不扫描其他类似产品
- 用宽泛的正则表达式（如 `radiator`/`flexible`）判断品类
- 不输出完整列表让用户确认就自己判断

### 1.2 排除规则（通用）
- 排除非目标品类的产品
- 仅保留父体月销 > 50 的竞品
- 排除逻辑必须使用**两级体系**（Tier 1 硬排除 + Tier 2 上下文排除），防止将"用于 X 的竞品"误判为"X 产品本身"

#### Spring Hose Clamps 排除逻辑 (`isSpringHoseClamp`)

排除分两级，防止将"用于 X 的弹簧夹"误判为"X 产品本身"：

```js
// 1. MUST match one of these patterns:
'spring band hose clamp', 'spring band clamp', 'spring hose clamp',
'spring hose clip', 'spring band type', 'spring type hose clamp',
'spring clamp', 'spring clip', 'spring band clip',
'constant tension hose clamp', 'constant tension clamp',
'spring steel hose clamp', 'spring steel clamp'

// 2. Tier 1 硬排除 — 非弹簧夹品类（无条件排除）:
//    竞品夹类型: t-bolt, worm gear, quick release, nylon, ear clamp,
//                 v band, cable clamp, wire clamp, rope clamp
//    非夹类产品(夹为附件): dishwasher, garbage disposal, inlet connector,
//                        woodwork, backdrop, photography, balloon,
//                        pool cover, tarp, craft
//    工具: radiator hose clamp tool, clamp tool, plier tool,
//          hose clamp tool, hose removal tool
//    Brake Bleeder: "brake bleed", "brake bleeder" → 无条件排除（刹车放气工具非弹簧夹）

// 3. 纯工具检测:
// "Hose Clamp Pliers" → EXCLUDE (just a tool, no kit context)
// "Clamps Kit with Pliers" → KEEP (clamps + included tool)

// 4. Tier 2 上下文排除 — 仅当标题无 hose/pipe/tube 上下文时才排除:
//    这些可以是产品本身 OR 使用场景("clamp FOR X")
'hump hose', 'intercooler', 'diesel', 'exhaust clamp',
'grease gun', 'grease coupler', 'fuel filter'

// 5. MUST mention hose/tube/pipe/fuel line context

// 设计原则（防止 "silicone hose" 类 bug 复现）:
// - Tier 1: 明显不是弹簧夹的品类 → 无条件排除
// - Tier 2: 可能是使用场景 → 仅无 hose 上下文时排除
// - 有 hose 上下文 + 通过 include check = 弹簧夹产品，上下文词为使用场景
```

#### Grease Gun Couplers 排除逻辑
```js
const excludeParents = new Set(['B0FLNW98WH', 'B0D31C2W9V', 'B0CB6ZFRF1', 'B0DG534DVD', 'B0FD9VBQCK']);
const excludeChildren = new Set(['B000MD4YKM']);
```

### 1.3 BSR 类目交叉验证流程（所有节点翻页扫描 Top 100）

**核心原则**: Amazon 同一产品可能出现在多个类目树下（如 Industrial 和 Tools 两个树都有 Spring Clamps 节点）。`product_node` 返回的**所有相关节点**都必须检查，不能只看第一个。每个节点使用 `product_research` 翻页扫描 Top 100（2 页 × 50 条）。

```
1. product_node(类目关键词) → 获取 ALL 节点（可能返回几十上百个）
2. 按节点路径相关性过滤 → 排除 Office/Patio/Beauty 等明显无关大类
3. 对每个相关节点调用 product_research（空关键词+nodeIdPath），翻 2 页 × 50 条 → Top 100
4. 合并所有节点结果，按 ASIN 去重
5. 筛选月销>50 + 品类匹配的产品
6. 与关键词搜索结果对比，补入遗漏的竞品
7. 对遗漏竞品调用 competitor_lookup 补全子体
```

**关键限制**:
- `market_product_concentration` 硬限制返回 Top 10，**已弃用**，统一使用 `product_research` 翻页
- `product_research` 空关键词浏览是唯一可靠的深度扫描方式，最多覆盖 Top 100
- 大类目下小众配件可能排在 100 名之外，需通过长尾关键词搜索或用户人工补充
- **脚本**: `bsr_cross_validate.js` v3 已实现多节点统一翻页扫描 + 相关性过滤 + 去重

### 1.3.1 统一翻页扫描机制（produt_research 替代 market_product_concentration）

v3 对所有相关节点**无条件执行翻页扫描**（不再区分"混合节点"和"目标节点"）：

```
1. 对每个相关节点，用 product_research 空关键词 + nodeIdPath 翻页
2. 每页 50 条，最多翻 2 页（覆盖 Top 100）
3. 所有节点结果合并去重后，统一按 isTargetProduct() + 月销 > MIN_UNITS 筛选
4. 标记 sourceNode 为 "{节点名} (p{页码})"
```

**v2 → v3 改动原因**:
- `market_product_concentration` 仅返回 Top 10，#11+ 排名的同品类竞品被截断遗漏
- 旧深度扫描仅在 Top 10 全为非目标产品时触发，不会补充 Top 11-100 的同品类产品
- 案例：MroMax (BSR #12), Bonsicoky (BSR #12), Joyangy (BSR #17) 在 Spring Clamps 子类目排 10 名外，全部被 v2 遗漏

### 1.4 手动补充数据
- LockNLube 90° (`B07STDDN1S`): 官方数据中缺失，手动补入
- LUMAX 系列 (`B0F3M6DXCJ`): 7个子ASIN组合为1个父体

### 1.5 评论数据与摘要生成

- **评论数据源**: 用户提供的 Excel 文件 `E:\竞品调研\spring hose clamps评论数据源.xlsx`（1414行，含正向/负向/中性情感标签）
- **评论数据回退规则**: 若用户未提供评论数据源文件，必须通过卖家精灵 MCP 的评论相关接口拉取每个竞品 ASIN 的评论数据进行分析
- **摘要生成**: 对每条父体的所有评论进行综合分析，提炼出核心好评点和差评点（不是直接列举评论原文），每条 2-3 条
- **输出文件**: `review_summaries.json` — 存储每个 parent 的好评/差评总结 + 使用场景 + 目标人群
- **场景提取**: 从评论内容中自动提取使用场景关键词（汽车油管/园林机械/摩托车ATV/工业气动/管道灌溉/船舶/家电维修/热水浴缸/通用DIY）
- **目标人群**: 根据使用场景自动推导（汽车维修工/园林工人/摩托车爱好者/工业技工/管道工/船舶维修/家电维修/家庭DIY）

### 1.6 父体评论数计算规则

- **规则**: 父体的评论数（ratings）= 子ASIN评论数中出现频率最高的值（众数/mode）
- **实现**: `build_data_from_excel.js` 中的 `modeOf()` 函数——出现次数最多的值，平局时取最大值
- **原因**: 多个子体共享同一个父体评论池，子体评论数应一致；偶有单个子体数值不同为数据异常

### 1.7 关键词数据

#### 大盘关键词（Section 三: 关键词流量全景）

**自动发现流程（推荐）**:
1. `keyword_miner` MCP → 输入种子词（配置中 `seedKeyword`）→ 自动发现品类相关关键词（返回 category-scoped 关键词，不像 `keyword_research` 那样对 niche 种子词返回 Amazon 全网热词）
2. 从 `keyword_miner` 返回中提取：搜索量(searches)、购买量(purchases)、购买率(purchaseRate)、商品数(products)、供需比(supplyDemandRatio)、广告产品数(adProducts)、竞价(bid/bidMin/bidMax)、垄断点击率(monopolyClickRate)、平均售价(avgPrice)
3. 注意：`keyword_miner` **不返回** `cpc`（用 `bid` 替代）、`competition`/`topBrands`/`cpr`（这些字段需从竞品数据反推计算或用 `-` 占位）
4. `aba_research_trend` MCP → 每个关键词获取 ABA 排名
5. 输出 → `keyword_data_{product}.json`

**优势**: 无需人工维护关键词列表，换产品只需改 `seedKeyword`。`keyword_miner` 返回品类范围关键词，准确度远超 `keyword_research`（后者对 niche 搜索词返回 Amazon 全网热词而非品类相关词）。
**关键词相关性过滤**：
	- `fetch_keywords_aba.js` 默认只保留含种子词词根的关键词（如 seed="hose clamp pliers" → 关键词必须含 "hose"/"clamp"/"pliers" 之一）
	- 额外保留 2+ 单词的类产品词，排除纯数字和噪音词
	- **keyword_miner 不需要品类/节点参数**（`nodeIdPath` 可选），空关键词本身就能返回品类相关词
	- **手动校验**：生成报告后检查 Section 三的关键词列表，剔除明显不相关的词，补充品类精准长尾词


- **来源**: 卖家精灵 MCP `keyword_miner`（关键词发现+竞争数据）+ `aba_research_trend`（ABA排名）
- **存储**: `keyword_data_pliers.json`（12个核心关键词，含 ABA排名 / 月搜索量 / 月购买量 / 购买率 / Bid($) / 竞争强度 / 头部品牌 / CPR）
- **刷新脚本**: `fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json` → 调用 MCP `keyword_miner` + `aba_research_trend` 拉取最新数据写入 JSON
- **兜底**: 若 MCP 不可用，fallback 到配置中的 `keywordList` + `marketKeywordMeta` 静态数据
- **表格列**: # | 关键词 | ABA排名 | 月搜索量 | 月购买量 | 购买率 | Bid($) | 竞争强度 | 头部品牌 | CPR(竞争热度)
- **Bid = bidMax（竞价上限）**，比 `bid`（建议竞价）更能反映实际 CPC 水平。`keyword_miner` 返回 `bid`/`bidMin`/`bidMax`，`fetch_keywords_aba.js` 取 `bidMax` 为表头 Bid 值。`bid` 对低转化宽泛词（如 "hvac tools" purchaseRate 1.4%）可能低至 $0.20，不具代表性
- **竞争强度** 由 SPR（Searches / Products）内部推导为可读标签：≤5 高垄断 / 6-10 品牌集中 / 11-20 中低分散 / >20 蓝海。SPR 原始值不显示
- **头部品牌**: `keyword_miner` 不返回品牌数据，`fetch_keywords_aba.js` 通过交叉匹配 `all_groups_data.json` 中竞品标题+关键词自动反推 Top 3 品牌
- **ABA排名说明**: 亚马逊官方搜索频率排名，数值越低=搜索频次越高，数据来源于 `aba_research_trend` API（按月更新）

#### ASIN 级流量关键词（全量竞品对比表 列23-25）

**完整数据流**:
```
竞品 Excel → build_data.js → all_groups_data.json
  ↓
run_all.js Step 4: 自动为每个父体选出销量最高的子ASIN → top_asin_list.json
  ↓
fetch_asin_keywords.js: 逐条调用卖家精灵 MCP traffic_keyword → asin_keywords_{product}.json
  ↓
gen_html.js: 读取 asin_keywords_{product}.json → 渲染到列23-25（仅顶级子体显示）
```

- **来源**: 卖家精灵 MCP `traffic_keyword`（`fetch_asin_keywords.js` 自动调用）→ 每个父体取销量最高子ASIN的 Top 3 自然搜索关键词
- **前置条件**: 必须配置卖家精灵 MCP Secret Key（`mcp_config.json` 或 `SELLERSPRITE_MCP_KEY` 环境变量），且账号拥有 `traffic_keyword` 工具权限
- **自动执行**: `run_all.js` 触发规则中 Step 4 自动运行，无需手动执行。使用 `--skip-keywords` 可跳过
- **存储**: `asin_keywords_{product}.json`（keyed by **parent ASIN**，并非 child ASIN）
- **JSON 结构**: `{ "parentASIN": { "asin": "topChildASIN", "brand": "...", "units": N, "keywords": [{keyword, orgRank, adRank, trafficPct, clicks}] } }`
- **刷新脚本**: `node fetch_asin_keywords.js --product {product_key}` → 读取 `top_asin_list.json`，逐个调用 MCP 拉取真实流量词
- **规则**:
  - 仅父体内**销量最高的子体**显示关键词，其他子体显示 "-"（通过 `isTopChild` = `row.asin === parentKw.asin` 判断）
  - 每个关键词三行格式：`关键词` / `流量占比 N% | 流量值 N` / `自然# N | 广告# N`
  - 流量值 = 该关键词给 ASIN 带来的实际点击数（`clicks` 字段），非流量占比百分比
  - 优先取 `naturalSearching` 标签的关键词（支持 array/string 两种 badges 格式 + fallback 无标签时取 Top 3）
  - 销量为 0 或 null 的子体不拉取关键词数据

**⚠️ 流量词全空排查清单**（按顺序检查）:
1. **MCP Key 是否配置** — 检查 `.claude/Competitive Analysis/mcp_config.json` 是否含有效 `secretKey`，或 `SELLERSPRITE_MCP_KEY` 环境变量
2. **MCP 工具权限** — 确认卖家精灵账号有 `traffic_keyword` 工具权限（部分套餐仅含基础工具）
3. **大盘关键词是否正常** — 若 Section 三大盘关键词有数据但 Section 一列23-25为空 → 问题在 `traffic_keyword` MCP；若大盘词也为空 → MCP Key 问题
4. **asin_keywords JSON 内容检查** — 打开 `asin_keywords_{product}.json`，若所有 parent 的 `keywords` 数组为空 `[]` → `traffic_keyword` MCP 返回了数据但 `naturalSearching` badge 不匹配（v2 已加 fallback 修复）
5. **parent ASIN 键匹配检查** — `asin_keywords_{product}.json` 的 key 必须是 **parent ASIN**（非 child ASIN），与 `gen_html.js` 中 `row.parentAsin` 对应
6. **子体销量数据检查** — 若所有子体 `units` 为 null/0，`top_asin_list.json` 中所有条目会被过滤，导致无 ASIN 可查询

---

## 二、产品类型分类 (classifyType)

### 2.1 分类体系
| 类型 | 定义 | 典型特征 |
|------|------|---------|
| **单把手** | 单手柄锁定型快拆接头 | 锁定机构+单手柄，现代主流设计 |
| **双把手** | 双手柄锁定型接头 | 双侧加宽手柄，LuckyWagon等主推 |
| **90度** | 90°转角适配器 | 含"90 degree"/"right angle" |
| **套装** | 含多种不同配件的Kit | 接头+软管+油针+密封圈等组合 |
| **标准型** | 基础非锁定型 | 推入式(push-on)、button head等老式设计 |

### 2.2 分类逻辑 (优先级从高到低)
1. **ASIN级硬编码覆盖**: 对图片验证过的产品直接指定类型
2. **Kit/Set检测**: `type === 'Kit/Set'` 或标题含 `accessory kit/set`、`-piece set`、coupler+hose/needle/cleaner等
3. **90度检测**: type含90°/360° 或标题含 `90 degree/angle/°` / `right angle coupler`
4. **双把手检测**: `type === 'Dual-Handle'` 或标题含 `double handle/dual handle/non-slip double`
5. **Multi-pack**: `type === '2-Pack'/'3-Pack'` 时按标题特征细分
6. **单把手锁定型**: type含 Locking/Pro/XL 或标题含 lock/quick release/jaw/coupler
7. **标准型**: type含 Standard/Button Head 或标题含 button head/push on/slotted
8. **兜底**: 标题含90°→90度, 含double handle→双把手, 否则→标准型

### 2.3 分类验证方法
- 用户通过产品图片+标题+子体名称人工校验
- 每次修正后运行验证脚本输出分布统计
- 当前分布: 套装:41, 单把手:26, 双把手:19, 90度:11, 标准型:1

---

## 三、成本利润模型

### 3.1 汇率与费率
```
1 USD = 7.00 RMB
平台费 = 售价 × 15%
退货损耗 = 售价 × 3%
仓储费 = 售价 × 3%
FBA配送费: ≤8oz=$4.09, ≤16oz=$4.85, >16oz=$5.20
头程 = 重量(kg) × 0.454 × 10 RMB/kg ÷ 7.00
毛利 = 售价 - 平台费 - 退货损耗 - 仓储费 - FBA - 头程 - 采购成本($)
毛利率 = 毛利 ÷ 售价
```

### 3.2 采购成本 (1688中间价, 2025年5月)
| 部件 | 1688中间价(¥) | USD |
|------|:-----------:|:---:|
| 标准型接头 | ¥4.00 | $0.55 |
| 单把手锁定型 | ¥7.33 | $1.01 |
| 双把手锁定型 | ¥5.70 | $0.79 |
| XL加大型 | ¥9.00 | $1.24 |
| 90°转角接头 | ¥8.00 | $1.10 |
| 密封圈 | ¥0.20 | $0.03 |
| 防尘帽 | ¥0.35 | $0.05 |
| 收纳盒 | ¥2.00 | $0.28 |

### 3.3 13 SKU成本利润表

| SKU | 售价 | 采购 | 毛利 | 毛利率 |
|-----|:----:|:----:|:----:|:----:|
| 1-Pack 入门装 | $14.99 | $0.90 | $6.60 | 44% |
| 2-Pack 超值装 ★ | $25.99 | $2.08 | $13.12 | 50% |
| 3-Pack 商用装 | $35.99 | $2.98 | $19.91 | 55% |
| 90° 单品 | $9.99 | $1.16 | $2.43 | 24% |
| 90°+锁定型套装 ★ | $19.99 | $2.11 | $8.35 | 42% |
| Pro 标准套装 ★ | $24.99 | $2.11 | $12.23 | 49% |
| Pro XL 重载套装 | $29.99 | $3.53 | $14.55 | 49% |
| Pro 旗舰套装 | $34.99 | $3.87 | $17.67 | 51% |
| Complete 标准版 | $29.99 | $2.50 | $15.65 | 52% |
| Complete 旗舰版 ★ | $39.99 | $3.91 | $21.45 | 54% |
| 标准型单品 ★ | $7.99 | $0.60 | $1.45 | 18% |
| 标准型 2-Pack | $13.99 | $1.20 | $5.42 | 39% |
| 对比体验装 | $11.99 | $1.39 | $3.60 | 30% |

**全矩阵汇总**: 加权均价$21.02 | 加权毛利$9.66 | 加权毛利率46%

---

## 四、HTML报告结构 (7大板块)

### 4.1 板块顺序 (v5 — 含评论洞察)
| # | 板块 | 核心内容 |
|---|------|---------|
| 一 | 市场概览 | 品类定义+市场规模(KPI卡片)+品牌排名Top20+产品类型分布 |
| 二 | 全量竞品对比表 | 父体/子ASIN完整对比（含图片/品牌/售价/月销/评分/关键词） + 竞品对比总结 + **★ 评论洞察与新品建议** |
| 三 | 关键词流量全景 | 核心关键词(搜索量/购买量/转化率/CPC/SPR/竞争强度) |
| 四 | 市场进入性分析 | 7维度评分 + 评论洞察交叉验证 + 综合结论 |
| 五 | 新品成功案例分析 | 新品网格卡片：主图+品牌名+代表ASIN(可点击)+月销+价格+评分+策略+启示 |
| 六 | 差异化竞争策略与执行路线图 | 竞品对标+差异化定位+Phase 1-4执行路线图 |
| 七 | 建议组套方案与利润模型 | 多父体×子SKU矩阵(21列)：成本/毛利/利润全透视 + 评论驱动组套建议 |

### 4.2 每个板块结尾必须有"总结"
- 格式: `<div class="section-conclusion">` 蓝紫色渐变背景
- 字体: 13px bold, 深蓝色(#0d1550)
- 左边界: 6px实线深蓝
- 内容: 1-2句话提炼核心判断

### 4.3 竞品对比表特性
- JS前端筛选: 品牌/类型/价格/父体月销/子体月销/销售额/上架日期
- 同父体子ASIN合并单元格(前5列)
- 同底色标识同父体(最多10色轮换)
- 表头sticky固定
- 顶部scroll bar联动

### 4.3a 评论洞察与新品建议（板块二底部）

竞品对比表总结下方自动生成 **★ 评论洞察与新品建议** 板块，汇总所有竞品父体的评论分析：

- **一句话总结**：综合好评/差评/场景，提炼核心洞察结论
- **好评高频主题 Top 6**：从所有竞品评论中提取高频好评关键词，指导产品卖点提炼
- **差评高频主题 Top 6**：识别买家核心痛点，指导产品改进和新品组套设计
- **高频使用场景**：买家实际使用场景标签云，指导标题关键词和广告投放
- **目标人群画像**：买家角色分布，指导 listing 文案语调和营销素材风格
- **新品组套建议**：基于差评痛点+场景分布，提出具体组套优化建议
- **新品 Listing 内容建议**：基于好评高频词+场景，提出标题/五点/A+ 内容方向

**通用赞美过滤（genericPraise）**：
- 内置 40+ 中英文通用赞美词（"使用效果好""质量好""good quality""works well"等），在生成 Listing 建议时自动过滤
- 仅基于产品特有、明确的好评点生成内容建议（如"柔性轴灵活""Clic-R 不伤软管"）
- 过滤后无可用好评时，回退到场景化描述为主的内容建议

**跨板块联动**：
- Section 4（进入性分析）结论自动引用评论洞察验证进入策略（优先用 specificGood/specificBad）
- Section 7（组套方案）组套逻辑和总结自动引用评论高频好评/差评，确保组套设计基于真实买家反馈
- reviewInsights 返回对象必须包含 `specificGood` 和 `specificBad`（过滤后）供跨板块引用

**无评论数据时**：显示引导性提示，列出提供评论数据后可获得的 4 项洞察维度，并基于竞品数据给出有限推断。

### 4.3b 首次新品调研质量保证

对于无配置文件的首次调研产品（`run_all.js` 自动创建最小配置）：

1. **立即可用**：自动生成的配置包含基于数据的进入性评分、竞品对标分析、3父体4SKU组套方案
2. **明确标注缺失项**：无评论数据时报告显示引导提示（非"待分析"占位符），明确说明如何补充
3. **建议后续优化**：
   - 提供评论数据源 → 运行 `build_review_summaries.js` → 评论洞察板块自动生成
   - 编辑 `config/{product}.js` → 定制化产品助手函数（分类/颜色/数量提取）
   - 运行 `fetch_keywords_aba.js` → 刷新 MCP 关键词数据和 ABA 排名
   - 基于 1688 实际报价更新 `calcSkuCost()` 成本模型
4. **报告完整度自检清单**：
   - [ ] 产品类型分布名称是否可读（非 URL）
   - [ ] BSR 子类目排名是否显示正确（非主类目 BSR 重复值）
   - [ ] SKU 利润模型各字段（FBA/头程/平台费/退货/仓储/毛利/毛利率）是否非 $0.00
   - [ ] 评论洞察板块是否有实际数据（非引导提示）
   - [ ] Listing 建议是否过滤了通用赞美（"使用效果好""good quality"等）
   - [ ] 关键词数据是否为 MCP 实时拉取（非静态列表）
   - [ ] ASIN 流量关键词是否非全空（检查 `fetch_asin_keywords.js` 诊断输出）
   - [ ] 评分/评价列是否显示正确格式「星级 / 评论数」（非颠倒的「评论数 / 0」）
   - [ ] SKU 组套方案的采购成本是否基于实际 1688 报价
   - [ ] 策略建议是否有评论数据支撑

### 4.4 市场进入性分析评分维度
| 维度 | 权重 | 评分标准 |
|------|------|---------|
| 市场规模与增长 | - | 搜索量、购买量、复购属性 |
| 竞争格局 | - | 品牌集中度、中端空白 |
| 供应链可行性 | - | 产业带成熟度、BOM成本 |
| 利润空间 | - | 售价倍数、毛利率 |
| 差异化空间 | - | 竞品SKU覆盖缺口 |
| 进入门槛 | - | 专利/合规/资金 |
| 时间窗口 | - | 蓝海期剩余时长 |

---

## 五、Excel报告生成

### 5.1 工具
- 使用 `exceljs` 库 (支持图片插入)
- 多Sheet输出: `1-竞品对比表`, `2-品类竞争格局`, `3-关键词流量`, `4-市场进入性分析`, `5-新品成功案例分析`, `6-差异化策略与路线图`, `7-建议组套方案与利润模型`

### 5.2 图片处理
- 从Amazon图片URL下载并缓存到 `img_cache_spring/` 或 `img_cache_pliers/` 目录
- 下载超时8秒, 失败则跳过
- **竞品对比表图片（Sheet 1）**: 使用双锚点 `tl` + `br` + `editAs: 'twoCell'`，图片嵌入单元格内随行列缩放
- **新品卡片图片（Sheet 5）**: 使用单锚点 `tl` + `ext` + `editAs: 'oneCell'`，保持原图比例不拉伸（Amazon产品图均为600×600正方形）
- **⚠️ 新品卡片图片不得使用双锚点**: `br` 会强制拉伸填满合并单元格区域导致图片变形拉长

### 5.3 格式规则
- 表头: 深蓝底(#1A237E)白字, 9pt加粗
- 数据行: 9pt黑色字, wrapText, thin边框
- **数字列居中对齐**: 列 #、数量、尺寸、价格、单价、BSR排名、父体月销、子体月销、子体月销额、FBA费、评分/评价 均水平居中
- **行高**: 统一 45 点（三行文字高度），关键词列内容严格三行排列
- ASIN列: 蓝色(#1565C0)下划线超链接样式, 9pt
- 总结行: 蓝紫色底(#C5CAE9), 11pt加粗深蓝字
- 父体行合并: 通过parentRanges后处理合并前5列
- 评分单元格: ≥8分绿色, 7分橙色, ≤6分红色
- **空白值**: 数据源缺失的子体销量/销售额在报告中显示 "-"
- **BSR单元格**: 8pt字体，两行格式（大类 BSR #N / 小类 BSR #N）
- **关键词单元格**: 9pt字体，严格三行格式：
  ```
  {关键词}
  流量占比 {N}% | 流量值 {N}
  自然# {N} | 广告# {N}
  ```
  - 数据来源: 卖家精灵 MCP `traffic_keyword`（ASIN真实流量词），非标题模糊匹配
  - 仅父体内**销量最高子体**显示关键词，其他子体显示 "-"
  - 流量占比 = `trafficPct`（该关键词占该ASIN总流量的百分比），流量值 = `clicks`（该关键词为ASIN带来的实际点击数）
- **使用场景/目标人群**: 从 `review_summaries.json` 读取，非硬编码
- **Sheet 5 新品卡片**: 品牌名单独B列(加粗大字+品牌色) + ASIN HYPERLINK公式(仅显示ASIN纯文本) + 逐行指标(上架时间/父体月销/价格/评分/变体/大类BSR/小类BSR/策略/启示)，A列合并放主图（oneCell + ext 保持原图比例）
- **Sheet 7 利润模型**: 21列含Excel公式可手动调价, 修改售价(J列)或采购成本(K列)自动重算全部字段

---

## 六、文件清单与用途

### 通用脚本
| 文件 | 用途 |
|------|------|
| `engine/helpers.js` | **共享工具函数**: $N/$P/$D、estFba/getFbaFee、HL/HR/HG、RT/RTRed/RTGrn/RTBlue/RTOrg/RTNorm/RTBold/makeRT、Excel样式、writeHeader、downloadImage |
| `engine/schema.js` | **规范字段名**: PARENT_FIELDS/CHILD_FIELDS/KEYWORD_FIELDS/ASIN_KW_FIELDS + normalizeGroups() |
| `engine/gen_html.js` | **统一 HTML 生成器**: loadData() + buildRows() + generateHTML(config, data, imgCache) |
| `engine/gen_excel.js` | **统一 Excel 生成器**: loadData() + buildRows() + buildExcel(config, data, imgCache, outPath) |
| `run_all.js` | **一键全流程编排器**: `node run_all.js --src Excel --review-src 评论 --product key` → 自动完成数据解析→评论摘要→关键词发现→ASIN关键词→报告生成 |
| `build_data.js` | **统一数据解析器**: 读取任意 SellerSprite Excel → 自动检测列 → 输出 `all_groups_data_{product}.json` |
| `build_review_summaries.js` | **评论摘要生成**: 读取评论 Excel → 提取好评/差评主题 → 检测使用场景/目标人群 → 输出 `review_summaries_{product}.json` |
| `fetch_keywords_aba.js` | **关键词自动发现**: `--seed "keyword"` → 调用 MCP `keyword_miner` 发现品类关联词 → `aba_research_trend` 获取排名 |
| `fetch_asin_keywords.js` | **ASIN流量关键词**: MCP `traffic_keyword` 拉取每个父体顶级子ASIN的真实流量词 |
| `run_report.js` | **报告生成 CLI**: `node run_report.js <product_key>` 一键生成 HTML + Excel |
| `bsr_cross_validate.js` | BSR 类目交叉验证 v3（多节点+深度扫描，可复用于任意品类） |
| `analyze_competitors.js` | **通用分析器**: 自动检测无关产品（9个混淆品类），替代手动排除列表 |

### Hose Clamp Pliers 项目
| 文件 | 用途 |
|------|------|
| `config/hose_clamp_pliers.js` | **产品配置**（核心文件）: 列定义/分类函数/SKU方案/策略内容/价格模型 |
| `parse_pliers_data.js` | **数据转换**: Excel → all_groups_data_pliers.json + all_competitors_data_pliers.json（v3: 集成 analyze_competitors.js） |
| `build_review_summaries.js` | 评论摘要生成: 读取 Excel 评论数据 → 提炼好评/差评/场景/人群 |
| `fetch_keywords_aba.js` | **关键词刷新**: MCP 拉取大盘关键词+ABA排名 → keyword_data_pliers.json |
| `fetch_asin_keywords.js` | **ASIN关键词刷新**: MCP 拉取每个父体顶级子ASIN流量词 → asin_keywords_pliers.json |
| `review_summaries_pliers.json` | 评论综合数据: 每个 parent 的好评/差评总结 + 使用场景 + 目标人群 |
| `keyword_data_pliers.json` | 大盘关键词数据（12个核心关键词，含ABA排名/搜索量/购买量/CPC/SPR/CPR） |
| `asin_keywords_pliers.json` | ASIN 级流量关键词（keyed by parent，top 3 keywords + 自然/广告排名） |
| `top_asin_list.json` | 每个父体销量最高子ASIN列表（fetch_asin_keywords.js 的输入） |
| `all_groups_data_pliers.json` | 竞品合并数据（Excel转换输出，供报告生成器加载） |
| `all_competitors_data_pliers.json` | 竞品原始数据（扁平列表，用于备查） |
| `img_cache_pliers/` | 产品图片缓存目录（71张600x600主图） |

### Grease Gun Couplers 项目（待迁移至统一引擎）
| 文件 | 用途 |
|------|------|
| `gen_final_report.js` | **主文件**: 数据加载+分类+HTML生成（旧架构，待迁移到 config/grease_gun_coupler.js） |
| `gen_excel.js` | Excel报告生成(含图片下载)（旧架构，待迁移到统一引擎） |
| `fetch_all_competitors.js` | 关键词→竞品批量采集+过滤+父体分组 |
| `all_competitors_data.json` | 竞品原始数据 |
| `all_groups_data.json` | 竞品合并数据（Industrial+Tools双节点，供报告生成器加载） |
| `tools_competitors_processed.json` | Tools节点竞品处理后数据 |
| `keyword_data.json` | 关键词原始数据 |
| `update_keyword_section.js` | 热更新关键词表格(不重跑主文件) |
| `update_costs.js` | 批量更新采购成本+重算毛利 |
| `update_conclusions.js` | 批量修改总结样式 |
| `fix_classify.js` | 热更新classifyType函数 |
| `add_conclusions.js` | 添加板块总结+市场分析板块 |
| `reorder_sections.js` | 调整板块顺序 |

---

## 七、常用命令

### 
### 通用无关产品自动分析器 (`analyze_competitors.js`)

所有品类的解析脚本应集成分析器模块，替代手动维护的排除列表。

**集成步骤**:
1. 在解析脚本中 `require("./analyze_competitors")`
2. 全量分组（不预过滤）后调用 `analyzeAll(groups, categoryName)`
3. 取 `results.keep` 作为最终数据，输出 `results.borderline` 供用户审核
4. 如需新品类，在 `getCategoryConfig()` 中添加配置

**配置新品类**: 在 `getCategoryConfig()` 中定义：
- `coreProductNouns`: 核心产品名词
- `coreFunctions`: 核心功能
- `confusionCategories`: 常见混淆品类及其检测信号（titlePatterns / materialFlags / kitIndicators / excludeAlways）
- `minParentUnits`: 最小父体月销门槛

**原则**: 分析器基于产品标题和属性判断，不依赖品牌名称。这避免了品牌黑名单误杀（同一品牌可能有多种产品线）。

### 通用流程（所有品类）

```bash
# ── 一键全流程（推荐）—— 只需提供数据源 Excel 和评论 Excel ──
node "C:\Users\1\.claude\Competitive Analysis\run_all.js" \
  --src "E:/报告数据源/Competitor-US-xxx.xlsx" \
  --review-src "E:/报告数据源/reviews.xlsx" \
  --product hose_clamp_pliers

# 新品类（无配置文件）—— 自动创建最小配置
node "C:\Users\1\.claude\Competitive Analysis\run_all.js" \
  --src "E:/报告数据源/new_product.xlsx" \
  --review-src "E:/报告数据源/reviews.xlsx" \
  --product new_product_key \
  --name "New Product Display Name" \
  --seed "new product keyword"

# 跳过关键词拉取（用已有 JSON 数据，加速调试）
node "C:\Users\1\.claude\Competitive Analysis\run_all.js" \
  --src "data.xlsx" --product hose_clamp_pliers \
  --skip-keywords --skip-reviews
```

### Hose Clamp Pliers
```bash
# Step 1: 解析竞品数据
node "C:\Users\1\.claude\Competitive Analysis\parse_pliers_data.js"

# Step 2: 刷新关键词数据（大盘+ABA排名）
node "C:\Users\1\.claude\Competitive Analysis\fetch_keywords_aba.js"

# Step 3: 刷新ASIN级流量关键词（每条父体顶级子体的真实排名词）
node "C:\Users\1\.claude\Competitive Analysis\fetch_asin_keywords.js"

# Step 4: 生成报告
node "C:\Users\1\.claude\Competitive Analysis\run_report.js" hose_clamp_pliers   # HTML + Excel

# 一键全流程
node "C:\Users\1\.claude\Competitive Analysis\parse_pliers_data.js" && node "C:\Users\1\.claude\Competitive Analysis\fetch_keywords_aba.js" && node "C:\Users\1\.claude\Competitive Analysis\fetch_asin_keywords.js" && node "C:\Users\1\.claude\Competitive Analysis\run_report.js" hose_clamp_pliers

# 输出目录
# HTML: E:\竞品调研\Amazon Hose Clamp Pliers 竞品调研报告.html
# Excel: E:\竞品调研\Amazon Hose Clamp Pliers 竞品调研报告_YYYY-MM-DDTHHmm.xlsx
```

### Grease Gun Couplers
```bash
# 生成HTML报告
node "C:\Users\1\.claude\Competitive Analysis\gen_final_report.js"

# 生成Excel报告
node "C:\Users\1\.claude\Competitive Analysis\gen_excel.js"

# BSR类目交叉验证 (检查是否有遗漏竞品)
node "C:\Users\1\.claude\Competitive Analysis\bsr_cross_validate.js" --keyword "Grease Guns"

# 输出目录
# HTML: E:\竞品调研\Amazon Grease Gun Coupler 竞品调研报告.html
# Excel: E:\竞品调研\Amazon Grease Gun Coupler 竞品调研报告.xlsx
```

---

## 八、更新规则与注意事项

1. **类型分类修改**: 优先加ASIN级覆盖, 其次调整通用规则。每次修改后验证分布统计
2. **成本更新**: 修改 `update_costs.js` 中的 skus 数组, 运行后自动重算所有毛利/毛利率
3. **板块调整**: 使用独立脚本操作, 操作后验证section顺序 `<h2>[一二三四五六]、`
4. **关键词数据**: 通过 `update_keyword_section.js` 更新, 注意section边界锚点可能随板块编号变化
5. **新板块添加**: 修改产品配置文件 (`config/{product}.js`) 即可，HTML 和 Excel 生成器自动同步
6. **采购成本基准**: 以1688/Alibaba批量价(1000+)中间值为准, 汇率1 USD = 7.25 RMB
7. **排除产品**: 只排除明确非目标品类的产品, 不排除配件套装
8. **报告自动打开**: 所有报告生成器必须在 `writeFile`/`writeFileSync` 之后 + `console.log` 之后添加自动打开代码：
   ```js
   require('child_process').exec('start "" "' + outPath + '"');
   ```
   确保用户无需手动打开文件。每次更新报告后都能立即在浏览器/Excel中查看结果。

9. **竞品对比表必须包含完整的子体分析维度**（共22列，参考 grease gun coupler 报告）：
   ```
   父体合并列(#,主图,品牌,类型,BSR,父体月销) | 子体列(子ASIN,子体名称,价格,上架日期,BSR排名,
   子体月销,子体月销额,FBA费,评分/评价,产品特征,好评总结,差评总结,目标人群,使用场景,
   关键词#1,关键词#2,关键词#3)
   ```
   - **数据模型必须用子体逐行展开**（每行=1个子ASIN），同父体的父级列合并rowspan
   - **子体数据必须从 `competitor_lookup` 结果中补全**：imageUrl, fba, rating/ratings, availableDate, subcategories(BSR排名)
   - **关键词排名必须从 `traffic_keyword` 结果中补全**：每个子ASIN取top 3关键词对应搜索量/购买量/排名
   - 缺失=报告不完整，必须补齐所有维度后再输出

10. **HTML报告必须包含交互功能**（参考 grease gun coupler 报告）：
    - **顶部横向滚动条**（top-scroll）：与表格横向滚动联动
    - **筛选行**（filter-row）：品牌下拉（自动填充唯一品牌）/ 价格区间 / 父体月销≥ / 子体月销≥ / 销售额≥ / 上架日期
    - **品牌下拉自动初始化**：JS 从表格中动态提取所有品牌名填充
    - **筛选逻辑**：`getCell(row, colNum)` 支持 rowspan 回溯查找合并单元格的值
    - **表格**：min-width 设足够宽(3600px+)、thead sticky、max-height 80vh 垂直可滚
    - **同父体底色相同**：10种颜色轮换

11. **使用场景必须从评论中提取**: 禁止硬编码"汽车油管/水管"，必须从每条父体的评论内容中自动提取实际使用场景（汽车油管/真空管、园林机械、摩托车/ATV、工业/气动、管道/灌溉、船舶、家电维修、热水浴缸/SPA、通用DIY），存储在 `review_summaries.json` 的 `scene` 字段中。目标人群（`audience` 字段）根据场景自动推导。

12. **好评/差评总结必须为综合提炼**: 不是直接列举评论原文，而是对所有评论进行综合分析后提炼出的核心结论（如"弹簧钢偏薄，张力不足，不适合高压应用"而非直接引述"Flimsy thin metal"）。每个父体 2-3 条好评 + 2-3 条差评，存入 `review_summaries.json`。

13. **Excel 数字列居中对齐**: 列 1(#)、6(数量)、7(尺寸)、9(价格)、10(单价)、12(BSR)、13-16(月销/FBA)、17(评分) 必须水平居中。使用 `celNum` 样式（horizontal: center）。

14. **Excel 行高统一为三行文字高度**: 所有数据行高度 45 点，关键词列内容严格三行排列（每行用 \n 分隔，不使用空行），BSR 列精简为两行显示。图片尺寸 36×36px。

15. **父体评论数为子体众数**: `build_data_from_excel.js` 使用 `modeOf()` 函数计算父体 ratings，取子 ASIN 中出现频率最高的值（平局时取最大值），而不是取第一个子体的值。

16. **修改报告只需改配置文件**: 统一报告引擎下，修改列定义、策略内容、SKU方案等只需编辑 `config/{product}.js`，HTML 和 Excel 自动同步。修改后运行 `node run_report.js {product_key}` 即可重新生成。

17. **组套方案结构（19 SKU 四线矩阵，21列）**:
    - **父体一** (5 SKU): 黑色多规格套装，对标 Tnisesm/Rierdge，$7.49-$27.99
    - **父体二** (3 SKU): 黑色含钳子套装，对标 PEROMI/Toolwiz，$19.99-$35.99
    - **父体三** (8 SKU): 单规格双色精准装，黑金双色 6/8/10/12mm，黑色30pcs+金色40pcs，$6.49-$7.49
    - **父体四** (3 SKU): 金色多规格套装，对标 Rierdge 金色线，$6.49-$13.99
    - 组套表共 21 列：父体|父体名称|竞品对标|竞争优势|目标人群|定位|子SKU|子体名称|产品说明|售价|采购成本(¥)|采购成本($)|FBA|头程|平台费15%|退货损耗3%|仓储费3%|毛利|毛利率|预估月销|建议下单数(3月)
    - 采购成本($) = ¥/7 (Excel公式), 平台费/退货/仓储 = J×费率 (Excel公式), 毛利 = J-O-P-Q-M-N-L

18. **目标人群列**: 组套方案表中必须包含"目标人群"列（位于"竞争优势"和"定位"之间）。每个父体必须明确定义 targetAudience，基于竞品评论分析和使用场景推导，不可编造。

19. **单规格双色策略**: 金色单规格市场极度稀缺（仅 Rierdge 有 60pcs 金色变体），是差异化切入点。黑色 30pcs（65Mn 品质线）对标 Bonsicoky/Rierdge，金色 40pcs（镀锌碳钢价格线）填补市场空白。单规格产品毛利率 10-22%，核心价值在长尾覆盖而非利润。

20. **手动竞品数据补全**: `manual_competitors.json` 中的条目必须从标题中解析 color/sizeMm/pieceCount/material/hasPliers 字段（`build_data_from_excel.js` 对 manual entries 执行与 Excel entries 相同的 parse 逻辑），不可留空。

21. **报告自动打开**: HTML 和 Excel 两个生成器都在 `writeFile` 之后自动执行 `exec('start ...')` 打开文件，无需用户手动操作。

22. **关键词三行格式**: Excel 和 HTML 中关键词单元格均为严格三行：
    ```
    {关键词}
    流量占比 {N}% | 流量值 {N}
    自然# {N} | 广告# {N}
    ```
    行高 45 点以容纳三行文字。

23. **新品成功案例分析（Section 五）**:
    - **数据源**: `all_groups_data.json` 中每个子体的 `date` 字段（上架日期）+ 父体月销
    - **筛选标准**: 上架日期 ≥ 一年前（当前日期 - 365天）+ 月销 ≥ 50件
    - **代表ASIN**: 每个品牌取销量最好的子体，ASIN可点击跳转Amazon前台（HYPERLINK公式）
    - **分析维度**: 品牌名、代表ASIN、主图、上架时间、父体月销、价格区间、评分/评论、变体数、大类BSR、小类BSR、策略、启示
    - **HTML 版**: CSS Grid网格布局(270px minmax)，8张独立卡片。卡片头部：主图+品牌名+代表ASIN链接；卡片体：逐行指标(label: value)；卡片底部：蓝左边框启示
    - **Excel 版**: 独立Sheet "5-新品成功案例分析"。每张卡片9行：品牌名(B列大字+品牌色)+ASIN HYPERLINK → 上架时间 → 父体月销(红字) → 价格 → 评分/评论 → 变体 → 大类BSR → 小类BSR → 策略 → 启示(蓝底)。主图A列合并，72×72px
    - **共性总结**: 8个样本提炼共同规律（极致价格、大包装、含钳子增速快、多SKU矩阵、BSR≠月销、评论壁垒低、金色几乎空白、细分场景加分）
    - **战略启示**: 基于分析结果为自身策略提供具体定价点和产品线建议（$7.49 / $18.99 / $6.49 三价格点）
    - **注意**: 仅Rierdge有金色单规格线（2025.10上线，月销极低），无品牌化金色套装，不能说"零金色产品"
    - **⚠️ 此板块必须在每次修改组套方案/skuParents 后同步更新**，确保策略建议与最新数据一致

24. **SKU 利润模型渲染规则**：`gen_html.js` 中 SKU 行渲染使用 `p.children` 迭代时，原始子体对象**不含** `fba`/`ship`/`platformFee`/`returnLoss`/`storageFee`/`profit`/`margin` 等计算字段。这些字段仅存在于 `buildSkuPlans()` 返回的 `flat` 数组中。渲染时必须通过 `const f = skuPlan.flat.find(x => x.sku === s.sku) || {}` 查找对应 flat 条目，从 `f` 取值。**底层行汇总**（加权均价/毛利/毛利率）使用 `skuPlan.flat.reduce()` 天然正确，不受影响。

25. **BSR 子类目排名数据映射**：`buildRows()` 中 `subBsr` 必须从父体 `group.subBsr` 取值，**禁止**使用 `group.bsr || group.mainBsr`（`group.bsr` 是主类目 BSR，会导致子类目排名误显示为主类目排名值）。正确写法：`subBsr: group.subBsr || ''`。

26. **评论洞察返回对象完整性**：`reviewInsights` 对象必须包含 `specificGood` 和 `specificBad`（通用赞美过滤后的高频主题），供 Section 4 和 Section 7 跨板块引用。Section 4/7 引用时优先使用 `specificGood`/`specificBad`，长度为 0 时 fallback 到 `topGood`/`topBad`。

27. **产品类型分布名称**：Section 2 中的产品类型分布表格必须显示可读类目名称（如 "Tools & Home Improvement"），**禁止**显示原始 URL（如 `https://www.amazon.com/gp/bestsellers/hi`）。`run_all.js` 自动生成的 `buildTypeRows()` 已内置 `catMap` 映射表处理此转换。

28. **rating/ratings 字段智能归一化**：`build_data.js` 的 `buildGroups()` 和子体生成中，必须在数据写入前检测并修正 rating/ratings 字段混淆。部分 SellerSprite Excel 导出的"评分"列实际存储的是评论数（如 419），而非星级评分。星级评分范围为 1.0-5.0，因此**任何 > 5 的值必然是评论数**（含 6-10）。规则：若 `rating > 5` 且 `ratings` 为空或 ≤5 → 判定 `rating` 为评论数，交换到 `ratings`，`rating` 置为 null。≤5 的值不做交换（可能是真实星级评分）。子体和父体均需执行此归一化。修正后 `gen_html.js` 的"评分/评价"列渲染 `(r.rating || '-') + ' / ' + H.$N(r.ratings)` 才能正确显示"- / 419"而非"419 / 0"。

29. **traffic_keyword badge 兼容+fallback**：`fetch_asin_keywords.js` 的 `hasBadge()` 函数必须同时处理 Array、String、null 三种 badges 格式，大小写不敏感。若 `naturalSearching` badge 过滤后结果为 0 但 `items` 非空 → 自动 fallback 取流量占比 Top 3（不依赖 badge）。补充关键词时同样不再要求 `ads` badge。

30. **无评论数据时 reviewCount/avgStars 从竞品数据提取**：`run_all.js` 在无评论 Excel 时创建的 placeholder `review_summaries.json` 禁止硬编码 `reviewCount: 0, avgStars: 'N/A'`。必须从 `all_groups_data.json` 中智能提取：若 `g.rating > 10` → 评论数取自 `g.rating`，星级取自 `g.ratings`（若在 1-5 范围内）；反之亦然。fallback 兜底为 `reviewCount: 0, avgStars: 'N/A'`。

31. **traffic_keyword 全空诊断**：`fetch_asin_keywords.js` 运行结束后，若 `withKeywords === 0 && totalParents > 0`（所有父体流量词均为空），必须输出明确的排查建议日志：① MCP Key 配置检查 ② traffic_keyword 工具权限检查 ③ API 响应格式检查。禁止静默生成全空关键词文件。

32. **SPR 计算与竞争强度阈值**：SPR = Searches / Products（搜索量 ÷ 商品数），**非** Searches / Purchases。SPR 越高 = 越蓝海。竞争强度阈值：
    - SPR ≤ 5 → **高 · 垄断**（红海，头部品牌集中）
    - SPR 6-10 → **中 · 品牌集中**（中等竞争）
    - SPR 11-20 → **中低 · 分散**（竞争较分散）
    - SPR > 20 → **低 · 蓝海**（机会市场）
    CPR = Products / Purchases（商品数 ÷ 购买量），CPR 越低越好。`keyword_miner` 不直接返回 SPR/CPR，需从 `searches`/`products`/`purchases` 计算。

33. **列检测必须过滤 transient/派生列**：`build_data.js` 的 `detectColumns()` 中，**必须跳过**含 `月新增`/`月增长`/`同比增长` 的列。否则"月新增评分数"（如值 12）会被错误匹配为 `rating`，导致真实评分列（值为 4.5）被覆盖。同时 `ratings` 别名必须包含 `评分数`（部分 Excel 标题用"评分数"而非"评论数"）。`ratings` 必须在 `rating` 之前定义，确保"评分数"先于"评分"匹配。

34. **评论壁垒阈值**：基于竞品评论总数判定：
    - ≥1000 条 → **强**壁垒（红色标记）
    - 500-999 条 → **中**壁垒（橙色标记）
    - <500 条 → **低**壁垒（蓝色/绿色标记）
    旧阈值 100/50 过低，几乎将所有竞品判定为中高壁垒，掩盖了真实竞争格局。

35. **gen_html.js 禁止硬编码品类特定内容**：`gen_html.js` 中所有差异化定位、策略建议、组套逻辑等文案必须通过 `config` 读入。第 550 行的 `diffPositioning` fallback 不得包含其他品类的产品名词（如"钳子"）。新品类自动生成的 `run_all.js` 配置中需确保 `section6.diffPositioning` 被定义或以通用文案兜底。

36. **FBA 费用必须动态计算**：禁止硬编码 `fba: 3.0`。应使用 `H.estFba(price)` 根据售价动态估算 FBA（轻小件费率阶梯：≤$10 → $3.22, ≤$20 → $4.07, ≤$30 → $4.85, >$30 → $5.20）。竞品对比表中的 FBA 列应从 Excel 读取原始值，缺失时回退到 `estFba`。SKU 利润模型中的 FBA 同理。

37. **头程费用基于实际产品重量**：`ship = weight(kg) × 0.454 × 10(RMB/kg) ÷ rate`。weight 从竞品数据 `weight` 字段提取，不可用 `w` 参数占位 0.5kg。SKU 利润模型中每个 SKU 的 weight 应对标同类型竞品的实际重量（参考 `all_groups_data.json` 中同价格/同类型的 weight 中位数）。

38. **预估月销必须基于竞品数据推断**：SKU 利润模型中的 `estSales` 不可拍脑袋填 40/60/40/25。必须参考对标竞品的：① 价格定位 ② 上架日期（新品/老品）③ 评论数 ④ 变体数 ⑤ BSR 排名。综合判断竞品当前月销水平，然后根据自身定价策略（对标/溢价/低价）给出有数据支撑的预估。

39. **buildTypeRows 按产品特征分类**：Section 2 的产品类型分布必须按**产品功能特征**（含刀片套装 / 基础单刀款 / 金刚石切割款 / 专业款）分类，**禁止**直接显示 BSR 类目名称（如"Industrial & Scientific"）作为产品类型。类目名 ≠ 产品类型。

40. **keyword_miner 字段补全规则**：`keyword_miner` 返回的字段中：
    - 有：`searches`, `purchases`, `purchaseRate`, `products`, `adProducts`, `supplyDemandRatio`, `bid`, `bidMin`, `bidMax`, `monopolyClickRate`, `avgPrice`
    - 无：`cpc`（用 `bid` 替代）、`competition`（从 SPR 计算推导）、`topBrands`（需从竞品数据反推或标记 `-`）、`cpr`（从 products/purchases 计算）
    `fetch_keywords_aba.js` 中 `buildCompetitionMeta` 已从 `keyword_miner` 字段推导所有竞争元数据。

41. **自动配置禁止跨品类内容泄漏**：`run_all.js` 的 `createMinimalConfig()` 生成的通用配置仅应用于该产品，其中的 `buildTypeRows` 必须使用 `catMap` + `catName` 映射类目 URL → 可读名称（非直接显示 URL）。自动生成的新品报告必须通过"报告完整度自检清单"（规则 4.3b）逐项检查后再输出。
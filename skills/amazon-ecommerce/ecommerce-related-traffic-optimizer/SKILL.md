---
name: ecommerce-related-traffic-optimizer
description: amazon marketplace listing and traffic optimization workflow for products identified by amazon product links or asins. supports single-ASIN deep-dive analysis and batch multi-ASIN category-level analysis. use when auditing an amazon listing, building a keyword matrix, improving title/bullets/a+ content, designing ppc/ad keyword structure, mapping associated traffic paths, cross-comparing multiple ASINs, identifying keyword coverage gaps across a product line, or creating an execution checklist to increase keyword relevance, search weight, and conversion through related traffic signals.
---

# Ecommerce Related Traffic Optimizer

## Purpose

Generate an Amazon optimization report from a product link or ASIN. Focus on related traffic, keyword weight, and listing relevance rather than isolated keyword stuffing.

## Required Inputs

### Single-ASIN Mode
Accept any of these inputs:
- A single Amazon product link
- A single ASIN
- Product title, category, marketplace, or known seed keywords if the link/ASIN is unavailable

If the user provides only an ASIN, infer that the task is Amazon-focused. Ask for marketplace only when it materially affects keyword language or competitor selection; otherwise proceed with best-effort assumptions and state them.

### Batch Multi-ASIN Mode
Accept:
- A list of 2+ ASINs (e.g., "B0XXX, B0YYY, B0ZZZ")
- A list of 2+ product links
- A mix of ASINs and links
- A product line/category description plus a list of ASINs

When multiple ASINs are provided, detect this and switch to batch mode automatically. Ask the user whether they want:
1. **Category-level batch analysis** — shared traffic paths, keyword coverage gaps, internal competition detection, differentiated positioning per ASIN
2. **Individual reports + cross-comparison** — deep-dive each ASIN individually with a final cross-comparison summary

Default to category-level batch analysis unless the user clearly wants individual deep-dives. Ask for clarification only when the intent is ambiguous.

## Workflow

1. Identify product context: product type, category, core use case, primary customer, price tier, main differentiators, and likely substitutes.
2. Build the associated-traffic map using six intent paths:
   - specification: exact attributes, sizes, materials, features, compatibility, quantity, color, model, certification.
   - generalization: broader category and parent-category searches.
   - equivalence: synonyms, alternate naming, regional naming, and same-need terms.
   - substitution: competing product types, upgrades, cheaper alternatives, and “instead of” choices.
   - complement: accessories, bundles, refills, add-ons, use-with items, and post-purchase needs.
   - irrelevant: terms that may look related but attract the wrong audience or weak conversion.
3. Produce a keyword matrix that separates core keywords, long-tail keywords, attribute keywords, scenario keywords, audience keywords, competitor/substitute keywords, complement keywords, and negative keywords.
4. Audit listing relevance across title, bullets, main image, secondary images, video, A+ content, Q&A, reviews, variation structure, and browse node/category fit.
5. Design advertising structure that reinforces organic keyword weight through high-intent traffic and clean conversion signals.
6. Convert recommendations into an execution checklist sorted by impact, difficulty, and sequence.

## Batch Workflow

When multiple ASINs are provided, switch to this workflow instead of the single-ASIN workflow above.

1. **Catalog the cohort**: for each ASIN, identify product type, category, price tier, core use case, main differentiator, and target buyer segment. Group ASINs by shared vs. distinct features.
2. **Build a unified associated-traffic map**: map all six intent paths (specification, generalization, equivalence, substitution, complement, irrelevant) across the entire ASIN cohort. Tag each path entry with the ASINs it applies to.
3. **Keyword coverage analysis**:
   - identify keyword clusters shared across multiple ASINs
   - identify keyword clusters unique to a single ASIN
   - find keyword coverage gaps that no ASIN currently captures
   - flag internal competition risks (2+ ASINs from the same brand competing for the same keyword)
4. **Differentiation audit**: for each ASIN, determine its optimal keyword territory and how it should differ from siblings in titles, bullets, and ad targets.
5. **Advertising structure for the cohort**: design a campaign structure that allocates keywords to the best-converting ASIN, avoids internal bidding wars, and uses cross-ASIN product targeting where beneficial.
6. **Synthesis**: produce the batch report linking findings back to each ASIN with prioritized actions.

## Output Format

### Single-ASIN Report Structure

Use this report structure for single-ASIN analysis unless the user asks for another format:

1. Executive summary
   - current traffic problem
   - biggest keyword-weight opportunity
   - top 3 actions

2. Product positioning diagnosis
   - product category and buyer intent
   - target buyer segments
   - core selling angles
   - likely conversion blockers

3. Associated traffic map
   - specification paths
   - generalization paths
   - equivalence paths
   - substitution paths
   - complement paths
   - irrelevant/negative paths

4. Keyword matrix
   - table columns: keyword cluster, keyword examples, intent type, funnel stage, listing placement, ad placement, priority, notes
   - include negative keywords and risky keywords separately

5. Listing modification suggestions
   - title rewrite direction or sample title
   - five bullet rewrite direction or sample bullets
   - backend search terms guidance
   - image/A+ content module suggestions
   - review/Q&A mining opportunities
   - variation and bundle opportunities

6. Advertising structure
   - auto campaign role
   - exact campaign structure
   - phrase/broad discovery structure
   - product targeting/asins
   - complement/cross-sell targeting
   - negative keyword rules
   - budget and bid logic by intent quality

7. Execution checklist
   - immediate fixes within 24 hours
   - 7-day testing plan
   - 30-day keyword-weight flywheel plan
   - metrics to monitor: CTR, CVR, unit session percentage, TACOS/ACOS, organic rank, search query performance, add-to-cart rate, and buy box/session data where available

## Quality Rules

- Prioritize relevance and conversion quality over traffic volume.
- Treat keyword weight as a behavioral feedback loop: search, click, browse, add-to-cart, conversion, repeat purchase, and related purchase.
- Do not recommend stuffing unrelated high-volume terms into titles or bullets.
- Separate organic listing terms from PPC discovery terms.
- Always include negative keywords when ad structure is requested.
- Distinguish assumptions from observed listing facts when the listing cannot be accessed directly.
- For product links or ASINs, use available browsing or marketplace data when the environment supports it; cite sources when external data is used.
- If exact search volume data is unavailable, use priority labels instead of fabricating numbers.
- Never provide specific CPC or bid amounts in advertising recommendations. Actual CPC varies by marketplace, competition, and time period. Instead, use relative bid logic: "bid higher for high-intent exact match," "bid conservatively on broad discovery," or "start at Amazon's suggested bid and adjust based on ACOS performance." The same applies to budget figures — use percentage allocations (e.g., "40% of budget to exact match") rather than dollar amounts.
- When recommending variations, bundles, cross-sell targets, or complementary products, always include the specific ASIN alongside the product name. This lets the user immediately locate and act on the recommendation without additional searching.
- Never include ASIN codes in listing copy (title, bullet points, or product description). Amazon's product detail page rules (effective August 15, 2024) explicitly prohibit ASINs in bullet points and other customer-facing listing content. ASINs may only appear in backend search terms, advertising targeting recommendations, and internal reference sections — never in customer-visible copy.

## Skill Cross-References

This skill uses two sibling skills as specialized rule engines for their respective report sections. Do not duplicate their logic — pull from the source files directly.

### 优化listing Skill (`Listing文案优化/`)

**Location:** `Listing文案优化/rules.md`

**When to pull:** Generating report section 5 (Listing modification suggestions).

| Report Section | Pull From | Key Rules |
|---|---|---|
| Title rewrite | `rules.md` → 标题 (Title) | CDQ 算法罚则、≤75 字符硬限制、标题只答「产品是什么」、三栏分工（标题→亮点→五点）、标题选词三条件（精准度 × 搜索量 × 意图匹配） |
| Item Highlights | `rules.md` → 商品亮点 (Item Highlights) | ≤125 字符、短词短语形式不可写长句、材质/性能/适配性/认证、支持搜索收录、与标题禁止同词重复 |
| Bullet points rewrite | `rules.md` → 五点描述 (Bullet Points) | Rufus 改写范式（问题→答案→名词短语→语义桥梁）、硬性规范（ALL CAPS 标签+冒号、无结尾标点、数字与单位空格）、每条独立回答一个买家问题、亮点特征可用不同语言展开 |
| Backend search terms | `rules.md` → 后台搜索词 (Search Terms) | 250 字节限制、40/25/15/10/10 分配指南、前端三栏已出现的词不重复填入 |
| Product description | `rules.md` → 长描述 (Product Description) | 体验式描述优于罗列式、HTML 标签限制、品类特定必须信息 |
| AI semantic checklist | `rules.md` → 四、AI 语义理解安检清单 | 8 项检查：产品是什么/给谁用/解决什么问题/什么规格/和竞品有何不同/Review 顾虑/Rufus 能否回答/自然语言搜索能否找到 |
| Noun phrase templates | `rules.md` → 七、名词短语模板 | 6 种模式：属性+品类、兼容+品类、场景+品类、问题+方案、功能+结果、内容+模式 |
| Keyword layering | `rules.md` → 八、关键词分层埋入策略（2026 新规版） | 第一层标题(2-3核心词) → 第二层商品亮点(属性长尾词) → 第三层五点(场景词) → 第四层Search Terms(兜底变体)；标题↔亮点禁止同词，亮点↔五点允许概念重申但禁止原词照搬 |
| Backend structured attributes | `rules.md` → 后台结构化属性 (Structured Data Attributes) | Material/Size/Color/Compatibility/Target Audience/Use Case/Special Features 必填优先级、Entity SEO 结构化数据源 |
| Multimodal consistency | `rules.md` → AI Shopping checklist 多模态一致性检查 | 图片场景×文案定位×A+信息层级×品牌内容四维对齐 |
| Review mining | `rules.md` → Step 2a.5: Review 内容挖掘 | 买家自然语言提取、红色箭头痛点信号、惊喜使用场景、竞品差评→差异化切入点 |

### 否词 Skill (`否词/`)

**Location:** `否词/rules.md` + `否词/product_config.py` + `否词/own_brand_asins.json`

**When to pull:** Generating report sections 3 (Associated traffic map → irrelevant paths), 4 (Keyword matrix → negative keywords), and 6 (Advertising structure).

#### Stop-Loss Model (from `product_config.py`)

Before making any advertising or negation recommendation, FIRST read `否词/product_config.py` to extract:

```
售价 P     = product_config.PRODUCT['price']
毛利率 M   = product_config.PRODUCT['margin']
止损线     = product_config.PRODUCT['stop_loss']   (= P × M)
ACoS 红线  = product_config.PRODUCT['acos_red']     (= M)
ACoS 黄线  = product_config.PRODUCT['acos_yellow']  (= M × 1.5)
广告阶段   = product_config.PRODUCT['stage']
广告目标   = product_config.PRODUCT['goal']
```

If `product_config.py` does not exist or the product differs from the ASIN being analyzed, ask the user for selling price and gross margin. Never estimate when `product_config.py` is available.

**Tolerance adjustment by ad goal (否词/rules.md §1.4):**

| Goal | Coefficient | Effect |
|---|---|---|
| 冲排名/放量 | ×1.5 | Stop-loss relaxed 50% |
| 保利润（默认）| ×1.0 | Standard thresholds |
| 清库存/战略亏损 | ×2.0 | Minimal intervention |

#### Ad Structure Rules (from `否词/rules.md`)

| Report Section | Pull From | Key Rules |
|---|---|---|
| Strategy selection | `rules.md` → §6.1 新品期 / §6.3 老品稳定期 | 老品（≥90天）→ 后置否定；新品（<30天）→ 不否定/前置否定 |
| Core keyword protection | `rules.md` → §3.2 核心词保护规则 | 核心品类词 + 长尾衍生词 + 精准属性词 + 场景词 → 永不否定。只降出价、优化 Listing，从不否定 |
| Own-brand term protection | `rules.md` → §3.2.1 己方品牌词保护规则 | 品牌名本身永不否定；品牌+有害词根 → 只否词根，保护品牌名 |
| Own-brand ASIN protection | `否词/own_brand_asins.json` | 自有品牌 ASIN 在 SP 商品投放中自动标记为自有品牌，不进入否定流程 |
| Irrelevant path → negative keywords | `rules.md` → §七 否词模式库 | §7.1 完全不相关品类 / §7.2 属性不匹配 / §7.3 人群错位 / §7.4 品牌型号不兼容 / §7.5 无购买意图 / §7.7 五种误判模式 |
| Negative type selection | `rules.md` → §四 否定类型选择逻辑 | 精准否定默认优先；词组否定需满足 ≥2 个严格触发条件 + 仅广告组级 |
| Negative level selection | `rules.md` → §五 否定层级选择逻辑 | 广告组级默认优先；活动级需跨组一致无效确认 |
| Phased negation | `rules.md` → §6.4 阶段性否定规则 | 竞品 Review ≥10倍差距 → 阶段性否定 + 记录释放条件 + 定期复查 |
| Word root aggregation | `rules.md` → §八 出单词根聚合 + §十 不出单词根分析 | 排他性 ≥90% → 词组否定；利润守卫：根级 CPA < 每单毛利 → 保留 |

#### Data Flow

```
全链路流量优化分析 (this skill)
    │
    ├─ 报告 §5: Listing 优化
    │   └─ 读取 优化listing/rules.md → CDQ + Rufus 范式 + 关键词分层
    │
    ├─ 报告 §3: 关联流量地图 → 排除路径
    │   └─ 读取 否词/rules.md §七 → 否词模式库（7 类不相关模式）
    │
    ├─ 报告 §4: 关键词矩阵 → 否定关键词
    │   └─ 读取 否词/product_config.py → 止损模型参数
    │   └─ 读取 否词/rules.md §3.2 → 核心词保护清单
    │
    └─ 报告 §6: 广告结构设计
        └─ 读取 否词/rules.md §四/五/六 → 否定类型/层级/场景规则
        └─ 读取 否词/product_config.py → 止损线 + ACoS 红黄线
        └─ 读取 否词/own_brand_asins.json → 自有品牌 ASIN 白名单
```

**Rule precedence:** When rules from different skills conflict on the same topic, the more specialized skill wins:
- Listing copy → 优化listing rules override generic advice
- Negative keyword decisions → 否词 rules override generic advice
- Traffic path mapping and overall strategy → this skill's workflow remains authoritative

### Batch Report Structure

Use this structure for multi-ASIN batch analysis:

1. **Cohort overview**
   - ASIN list with product type, category, price tier, and buyer segment per ASIN
   - shared vs. differentiated product attributes matrix

2. **Unified associated-traffic map**
   - six intent paths across the cohort, tagged with applicable ASINs
   - top shared traffic paths (highest opportunity)
   - unique traffic paths per ASIN (differentiation levers)

3. **Keyword coverage matrix**
   | Keyword cluster | Intent type | Covered by ASIN(s) | Coverage gap? | Internal competition risk | Recommended owner ASIN | Priority |
   |---|---|---|---|---|---|---|

4. **ASIN differentiation guide**
   | ASIN | Recommended keyword territory | Distinct from siblings | Title positioning angle | Core ad keywords |
   |---|---|---|---|---|

5. **Internal competition & cannibalization report**
   - keywords where 2+ ASINs from the same brand are competing
   - recommended resolution: assign exclusive keyword ownership or segment by match type/funnel stage

6. **Cohort advertising structure**
   | Campaign | ASIN(s) | Match/targeting | Keyword/ASIN source | Goal | Negative rules |
   |---|---|---|---|---|---|
   - cross-ASIN product targeting opportunities
   - budget allocation by ASIN and intent quality

7. **Per-ASIN action card** (one per ASIN)
   - current listing diagnosis (concise)
   - top 3 changes (title/bullets/backend/images)
   - 3 priority ad actions

8. **Cohort execution roadmap**
   | Timing | Action | Applies to ASIN(s) | Expected signal | Metric |
   |---|---|---|---|---|
   | 24 hours |  |  |  |  |
   | 7 days |  |  |  |  |
   | 30 days |  |  |  |  |

## Batch Quality Rules

- Assign each keyword/ASIN pair to the ASIN with the highest projected conversion rate, not the one with the most reviews or best rank.
- When two ASINs are near-substitutes, give each a distinct keyword territory — do not let them compete on the same exact-match terms.
- Flag coverage gaps explicitly: “These 15 keywords drive X% of category traffic and no ASIN in this cohort is optimized for them.”
- Distinguish between intentional differentiation (healthy) and accidental overlap (wasteful).
- If the cohort spans multiple price tiers, ensure keyword assignment aligns with buyer price expectations.
- Cross-ASIN product targeting should favor complementary products within the cohort, not substitutes.

## Scoring Rubric

When useful, score the listing from 1 to 5 in these areas:
- keyword relevance architecture
- associated traffic coverage
- title and bullet conversion alignment
- image/A+ keyword storytelling
- ad structure cleanliness
- negative keyword control
- cross-sell and complement opportunity

For batch analysis, add these cohort-level scores:
- keyword coverage completeness across the cohort
- internal competition control
- differentiation clarity between ASINs
- cohort-level ad spend efficiency

Explain each score in one sentence and connect it to an action.

## Example User Requests

### Single-ASIN
- “Audit this Amazon ASIN and give me a keyword matrix plus PPC structure.”
- “Use related traffic logic to improve this listing.”
- “Here is an Amazon product link. Build an optimization report, listing edits, and execution checklist.”
- “Find substitute and complement keywords for this product and tell me how to advertise them.”

### Batch Multi-ASIN
- “Analyze these 5 ASINs in my product line: B0XXX, B0YYY, B0ZZZ, B0AAA, B0BBB. Build a category-level optimization report.”
- “Here are 3 product links for our garlic press line. Find shared keyword opportunities, coverage gaps, and give each one a differentiated positioning.”
- “Compare B0XXX and B0YYY — they are similar products at different price tiers. Optimize each for its own keyword territory and avoid cannibalization.”
- “Audit our entire supplement category: 8 ASINs. Map the unified traffic paths, flag internal competition, and propose a cohort-level ad structure.”
- “Run batch analysis on these ASINs and then generate individual deep-dive reports for the top 3 by revenue potential.”

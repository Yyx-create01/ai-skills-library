---
name: listing-optimizer
description: >
  TRIGGER IMMEDIATELY when the user:
  - Says anything about optimizing, improving, rewriting, or fixing an Amazon/亚马逊 listing, product page, title, bullets/bullet points/五点, description/描述, search terms/搜索词/关键词
  - Shares an Amazon URL (amazon.com/.de/.co.jp/.co.uk/.fr/.es/.it 等任意站点，含 dp/, gp/, /ASIN/) or ASIN — assume they want the listing audited or optimized
  - Mentions "listing优化", "改标题", "优化五点", "改描述", "搜索词优化", "Listing打分", "listing review", "Amazon SEO"
  - Pastes listing content (title, bullets, description blocks) even without an explicit optimization request
  - Asks "这个listing怎么样", "帮我看下这个产品", "怎么提升转化", "帮我改一下listing"
  This skill does structured 4-phase analysis (extract → diagnose → confirm → rewrite) across title, item highlights, bullet points, product description, and backend search terms. Output: optimized English copy + Chinese analysis. Supports single product, parent ASIN with multiple children, or batch of unrelated products.
---

# Listing 优化工具

## 概述

逐模块优化 Amazon Listing：标题 → 五点描述（Bullet Points） → 长描述（Product Description）→ 后台搜索词（Search Terms）。对照 `rules.md` 逐个检查，输出完整优化版。文案输出英文，分析说明使用中文。

**2026 亚马逊字符限制：标题 ≤ 75 字符，Item Highlights ≤ 125 字符。** Item Highlights 仅在标题不超过 75 字符时显示；旧标题超过 75 字符时，核心动作是先把标题压到 ≤75 字符。被移出的信息只返回候选池，不自动进入 Item Highlights；只有重新通过事实证据、买家决策价值、Title 去重和短语格式门禁后才能写入。

## 输入方式

### 输入回退链

按优先级依次尝试：

1. **Bookmarklet 提取（推荐）** — 用户点击书签一键复制 listing 内容到剪贴板，粘贴到聊天框即可。安装和使用说明见 `bookmarklet.html`（打开页面，复制代码，右键书签栏 → 添加页面 → 粘贴保存）。此方式最可靠，不受 Amazon 反爬限制。
2. **直接粘贴文本** — 用户手动提供各模块内容。支持随意格式，skill 会自动解析。

> **URL 自动抓取：** 用户提供 Amazon URL 后，Skill 自动运行 `fetch_listing.py` 抓取标题和五点。如抓取失败（被 Amazon 限流），回退提示用户使用 bookmarklet 或浏览器插件手动提取。

### 部分内容处理

用户可能只提供部分模块的内容（比如只想改标题，或某些模块无法提取）。处理原则：

- **只优化已提供内容的模块**，不强制要求补齐所有五个模块
- **明确标注缺失**：未提供的模块标注"未提供 / 无法判断"，跳过分析
- 用户随时可以追加模块内容，追加后继续该模块的分析

### 不编造原则

- 不凭空编造产品隐藏的信息：认证、材质、尺寸、测试结果、竞品数据
- 优化时如需补充某类信息（如"缺少材质说明"），标注 `[建议补充]` 请用户提供，而非自己猜测
- 不改动品牌名称
- 保留原始产品定位，不创造新产品卖点

支持批量处理：一次可提供多个产品的 URL 或内容，每个产品独立处理。

## 输出语言

分析诊断、改动原因、建议方向始终使用**中文**。优化后的 listing 文案语言按 URL 站点自动判断：

| URL 站点 | 文案输出语言 |
|---|---|
| `amazon.com` | 英文 |
| `amazon.co.uk` | 英文 |
| `amazon.de` | 德语 |
| `amazon.fr` | 法语 |
| `amazon.co.jp` | 日语 |
| `amazon.es` | 西班牙语 |
| `amazon.it` | 意大利语 |
| 粘贴文本（无 URL） | 默认英文，用户可指定其他语言 |

## 处理流程

### 单产品处理（完整四阶段）

```
Phase 1 → 提取并展示各模块原文

  用户提供 Amazon URL 或 ASIN 时：
  1. 提取 ASIN，判断站点和输出语言
  2. 执行 `python fetch_listing.py {ASIN} {marketplace}` 自动抓取标题和五点
  3. 抓取成功 → 展示原文，提示用户补充描述和搜索词（如有）
  4. 抓取失败 → 提示用户使用 bookmarklet 或浏览器插件手动提取

  用户直接粘贴文本时：按提供的内容展示。

Phase 2 → 收集卖家信息 + 逐模块分析

  **核心原则：能自动提取的不问、能推断的不问、没有数据的不问。**
  用户只需主动提供两样：竞品 ASIN 和 Review 文件，其余全部后端自动处理。

  **Step 2a: 快速收集（2 句提问）**

  一次性向用户提三个问题，用户可答可不答：

  > 1. 有没有你积累的核心出单关键词？没有的话我用本品 listing 关键词做基线。
  > 2. 有没有竞品 ASIN？没有的话竞品对标和同质化防御先跳过。
  > 3. 有没有评论数据（XLSX/CSV）？没有的话 Review 相关维度先跳过。

  | 用户回答 | 处理 |
  |---------|------|
  | 给了目标关键词 | 以用户提供的关键词为主体，本品 listing 关键词为基线，竞品词做交叉参考 |
  | 没给目标关键词 | 以本品 listing 现有关键词为基线，Phase 3 请用户补充确认 |
  | 给了竞品 ASIN | 抓取竞品页面 → 四维对比（标题结构/五点布局/描述角度/关键词提取）→ 交叉对比 |
  | 没给竞品 | 跳过竞品维度，标注"无竞品数据"，不做竞品对标和同质化防御 |
  | 给了 Review 文件 | 引导放到 `reviews/本品/` 下 → 走路径 A 深度挖掘 |
  | 没给 Review | 走路径 B（轻量版，不问额外问题，直接进 Step 2b） |

  **以下信息全部后端自动处理，不提问用户：**

  | 信息 | 自动来源 | 逻辑 |
  |------|---------|------|
  | 量化规格与参数 | 从 listing 原文提取 | 提取数字+单位的规格描述；listing 没写的标注 `[建议补充]` |
  | 品牌调性与目标人群 | 品牌名 → 价格带 → 文案风格 → Review 买家语言（如有） | 优先以 Review 中买家的实际用词和人群特征为准；无 Review 时基于品牌名/价格带/文案风格推断，标注 `[AI推测]` |
  | 买家常问问题 | 有 Review → 从差评和 Q&A 信号提取；没 Review → 不提问，Phase 2b 跳过 Review 相关维度 | Review 是买家常问问题的唯一可靠来源，没有就不猜 |

  **目标关键词与竞品关键词的关系：**

  目标关键词 ≠ 竞品关键词，两者来源和用途不同：

  | | 目标关键词 | 竞品关键词 |
  |------|:--|:--|
  | 来源 | 用户自己的产品认知（出单核心词、高转化长尾词） | 竞品标题/五点提取 |
  | 角色 | **主体**——这是你想占的搜索位 | **参考**——别人在用的词，用于交叉对比 |
  | 处理 | 用户提供 → 以用户为准；没提供 → 本品 listing 为基线，Phase 3 确认 | 提取后做交叉对比：竞品在用但你没列出的、你有但竞品没覆盖的、大家都在堆的通用词 |

  ---

  ### 🅰 路径 A：用户提供了评论源数据

  **触发条件：** 用户确认有评论文件，且 `reviews/本品/` 下存在 `.xlsx` 或 `.csv` 文件。

  1. **读取评论文件** — 读取 `reviews/本品/` 下所有文件，合并去重。提取：评分、标题、正文、日期、是否 Verified Purchase。
  2. **AI 打标** — 读取 `review-analyzer-skill/references/tag_system.yaml` 获取 22 维度标签定义。如该文件不存在（用户只有 listing-optimizer 项目），使用内置标签体系直接打标，核心关注：
     - `情感_总体评价` → 不推荐 / 强烈不推荐 → 差评原文提取
     - `质量_*` / `功能_*` / `体验_*` → 差/不耐用/难用 → 频次排序，找共同模式
     - `功能_具体功能` → 买家自然用词 → 优先作为关键词和文案表达，同时用于校准品牌调性与目标人群
     - `市场_竞品对比` → 不如竞品 → 差异化切入点
     - 5★ 差评 / 低★ 好评 → 评分-文本背离 → 隐藏问题 / 隐藏卖点
  3. **输出 Review 洞察摘要：**

  | 挖掘维度 | 发现 | 优化用途 |
  |---|---|---|
  | 高频痛点 | [差评共同主题 Top 3] | 在五点和描述中提前回应 |
  | 买家自然语言 | [买家高频用词] | Search Terms、文案表达、品牌调性校准 |
  | 惊喜场景 | [买家提到但 listing 未写的使用方式] | 补入描述，丰富场景化 |
  | 隐藏问题 | [5★ 差评或评分背离信号] | 文案中隐性打消顾虑 |
  | 品牌调性校准 | [买家实际描述产品的方式 vs 品牌自称的定位] | 如买家说"great for beginners"但品牌自称"Professional Grade"，以买家为准调整措辞 |

  4. 如 `reviews/竞品/` 也有文件 → 提取竞品差评主题 → 作为差异化切入点。
  5. 如评论量较大（>50条）且 `review-analyzer-skill` 目录存在，可先跑其 Python 脚本做批量预处理再读打标结果；如目录不存在，AI 分批直接打标。

  ---

  ### 🅱 路径 B：用户暂无评论数据

  **触发条件：** 用户说没有评论源文件。

  **不追问。** Review 相关维度直接跳过，Phase 2b 只做竞品对比 + 合规检查。向用户说明：

  > 好的，Review 相关维度先跳过。后续有了评论数据可以再跑一轮增强分析。

  直接进入 Step 2b，不额外收集任何信息。


  **Step 2b: 逐模块分析问题**

  按顺序：标题 → 商品亮点（2026 新规模块）→ Bullet Points → Product Description → Search Terms
  每个模块对照 `rules.md` 逐条检查，并以买家问题 + 竞品差异 + 量化规格为基准验证。

  特别注意：如果用户提供的是旧标题（>75 字符），核心分析动作是先将标题压到 ≤75 字符，确保 Item Highlights 可显示。旧标题后半段的信息只进入候选池；不得因原先在标题中出现或被压缩移出，就自动写入商品亮点。

  **商品亮点（Item Highlights）编写规范：**
  - 仅当标题 ≤75 字符时生成可用的 Item Highlights；若标题仍 >75，先修标题
  - 每条/每组为产品特性或优势驱动的短词短语，不写完整句子
  - 不重复标题中已有的品牌词、品类词、核心规格词
  - 允许写可证据支持且未被 Title 表达的特性、优势驱动短语或比较辅助细节，如材质、认证、兼容性、包装、性能参数、使用边界
  - 每个短语必须标注事实类型（feature / benefit_led_feature / comparison_relevant_detail）和决策作用（selection_relevant / comparison_relevant / differentiating）
  - 标题压缩移出的信息只进入候选池，不能自动迁移；必须重新通过证据、决策价值、去重和短语格式校验
  - 不重复 Title 已表达的品牌、品类、数量、单位、范围、性别或核心规格，也不要求填满 125 个字符
  - 不写主观比较或竞品比较句，如 `Better than competitors`、`Best Quality`；相对优势必须转写为客观可比较属性
  - 排序以买家决策价值为主序，竞品差异只加权：首要购买触发/阻碍 → 强化该决策的客观差异 → 选型与安装防错信息 → 具体任务场景 → 不重复Title的自然流量词。竞品也写到的品类关键卖点仍可进入，但只能标记为选择相关或品类关键决策信息，不冒充差异卖点；不要求各类全部出现，不为填满125字符造词
  - 证据按 Review → Q&A → 竞品共识 → 产品规格/图片 → 本品Listing 回退。评论充分时记录独立review数、加权支持数、近期支持数及ASIN覆盖；只有本品Listing时可以提取真实产品事实和当前主张，但不得直接推断“买家最在意”，需标记为低置信度 `listing_only`
  - 差异卖点词、具体场景词和价值/利益词必须使用美国 Review、Q&A、美国站 Listing/图片或行业惯用技术表达中可追溯的美国市场语言；只允许单复数、大小写、连字符和不增加新含义的任务短语压缩
  - 流量词必须来自目标ASIN真实搜索词；倒装、电报式或不自然的搜索查询不得擅自改写后放前台，转入 Search Terms 或由其他模块自然承接
  - 每个 Highlights 短语输出语言来源、来源原文、规范化方式和美国表达状态；没有来源的利益词留空
  - 默认争取提供至少 2 个新的买家决策信息单元；如果只有 1 个高价值、强证据且需要完整表达的短语，可保留单一亮点并说明例外原因，不为凑数量加入弱信息

  **五点描述（Bullet Points）编写规范：**
  - 本项目固定输出恰好 5 条
  - 每条以句子形式编写，结尾不使用标点符号
  - 多个句子之间用分号（;）分隔
  - 每条 10-255 字符
  - 使用阿拉伯数字，不用大写数字
  - 每条包含功能描述 + 一项优势
  - 最后一条优先写包装内容、使用边界或购买前确认事项；不默认写保证、退款、满意承诺类信息

  **竞品参考：** 如果第 3 项收集了竞品 ASIN 或竞品内容，从以下四个维度对比分析：
  
  1. **标题结构** — 竞品标题的信息层级、长度、句式
  2. **五点布局** — 竞品每条 Bullet 的卖点侧重和排序策略
  3. **描述角度** — 竞品如何展开场景化叙述
  4. **关键词提取** — 从竞品标题和五点中提取高频关键词和高频名词短语：
     - 如果用户在 Step 2a 提供了目标关键词 → 与用户目标词做交叉对比，找出竞品在用但用户未列出的词、用户有但竞品未覆盖的词、所有竞品都在堆的通用词
     - 如果用户未提供目标关键词 → 以本品 listing 现有关键词为基线，竞品关键词做交叉参考，列出推断词，在 Phase 3 请用户确认补充后，Phase 4 基于确认的词做高亮标注

  竞品关键词提取结果在逐模块分析前单独呈现。

  输出格式：
    - 如果发现不足 → 问题 + 为什么重要 + 建议优化方向
    - 如果该模块已经很好 → 明确标注 **「建议保持」**，说明为什么不需要改（如"标题已满足精准度/搜索量/意图匹配三条件，无需调整"）
    - 不给完整新版（保留到 Phase 4）

  五个模块全部分析完，一次性呈现给用户。

Phase 3 → 用户确认

  用户可：
    - 认可全部分析，直接进入 Phase 4
    - 对某些分析提出异议或补充
    - 追加额外的优化策略或偏好（如"主攻移动端"、"强调环保材质"）
    - 要求重新分析某个模块

Phase 4 → 输出优化版

  逐模块输出，每模块包括：
    1. 完整新版（可直接复制到 Seller Central 使用）
    2. 关键词标注版：与完整新版内容一致，但用户提供的目标关键词使用 ==高亮== 标注（在支持 Markdown 高亮的编辑器中显示为黄色底色）
    3. 预期效果：一段话简述这一模块的优化对搜索曝光、点击率、转化率的预期提升（不逐条重复 Phase 2 已分析过的问题和原因）

  五个模块（标题/商品亮点/五点/描述/Search Terms）统一输出。五点描述须符合 Step 2b 编写规范（无尾标点、分号分隔、10-255字符、数字用阿拉伯、最后一条优先写包装内容/使用边界/购买前确认事项）。

  最后输出一份**完整版 listing（合辑）**，将标题、五点、描述、搜索词优化后的完整新版汇总在一起，格式与 Seller Central 后台一致，方便直接一次性复制使用。

  最后，生成一个 **HTML 文件**（保存到 `Listing文案优化/output/` 目录），包含优化版 listing 的完整内容，每个模块带一键复制按钮，关键词高亮标注，可直接在浏览器打开使用。HTML 模板见下方"HTML 输出文件"节。
```

### 父体优化处理（一个父体 + 多个子体）

当用户要优化的 ASIN 属于一个变体父体（Parent ASIN）下的多个子体时，父体级的深度分析跑一次，子体级只替换属性值和适配的 Review 卖点。

**核心原则：**

```
父体级（跑一次）
  ├─ Review 挖掘         → 默认全父体共享，只有 Review 明确提到某子体属性时才单独分配
  ├─ 竞品对标            → P0 竞品、差异化策略，子体共用
  ├─ 买家问题收集        → 共用的问题-答案骨架
  ├─ 关键词分层          → 核心品类词、场景词子体共用
  └─ 差异化策略          → 共用

子体级（每个子体分别输出）
  ├─ 标题                → 父体级结构 × 子体 variant_spec 替换
  ├─ Highlights          → 父体级属性词 × 子体规格
  ├─ 五点                → 父体级骨架 × 子体属性值 + 该子体适配的 Review 卖点
  ├─ 长描述              → 结构一致，只换属性值
  └─ Search Terms        → 核心词共用，规格词交给标题（亚马逊变体索引自动覆盖）

Review 卖点分配原则：
  - "铜材质好"、"压接牢固" → 全父体共享（跟买多少没关系）
  - "200 Pcs 的收纳盒很方便" → 只分配给 200 Pcs 子体
  - 没有明确子体指向的 → 全部子体共享，不强行分配
```

#### Phase 0 — 父体检测与确认

```
用户输入（一个或多个 ASIN / 商品信息）
        │
   抓取第一个 ASIN 的页面
        │
   检查变体选择器（#twister）
        │
   ┌────┴────┐
   │         │
  有变体    无变体
   │         │
   │         └→ 单产品模式（现有 Phase 1→4）
   │
   如果用户给了多个 ASIN：
   → 从变体选择器提取兄弟 ASIN 列表
   → 跟用户给的清单交叉比对
       ├─ 全在变体列表里 → 同一个父体，父体优化模式
       ├─ 大部分不在 → 批量不同产品，串行逐个处理
       └─ 部分在部分不在 → 追问用户确认
        │
   如果用户只给了一个 ASIN：
   → 追问用户：
     "这个 ASIN 是变体子体，要优化整个父体下所有子体，还是只改这一个？"
       ├─ 只改这一个 → 单产品模式
       └─ 整个父体 → 父体优化模式
        │
   【父体优化模式确认后】
   从变体选择器提取所有子体 ASIN 列表
   如提不到 → 追问用户"请给一下这个父体下所有子体的 ASIN"
```

#### Phase 1 — 逐个子体抓取

```
对每个子体执行 fetch_listing.py 抓取全量 listing 内容

抓取目的：
  - 标题 / 五点 / 描述全文（不是只抓属性字段）
  - 提取当前写法的结构模板（品牌-品类-规格的排列顺序、五点标签和论证方式）
  - 定位 variant_spec 占位位置（数量/尺寸/颜色在标题和五点里分别放在哪）
  - 生成时只替换这些占位处的属性值，其余内容复用父体级输出

长描述：全量抓取，比对归一化文本
  - 结构一致 → 复用父体级输出，只换属性值
  - 有差异 → 问用户"不同子体的长描述不完全一样，统一优化还是各自处理？"
```

#### Phase 2 — 父体级深分析（跑一次）

```
Phase 2 所有步骤在父体级别只跑一次：

  Step 2a：收集卖家信息
    - 买家常问问题 → 父体级，子体共享
    - 量化规格与参数 → 核心规格共享，子体 variant_spec 各自填写
    - 竞品与差异化 → 父体级一次
    - 品牌调性与目标人群 → 父体级一次
    - 目标关键词 → 父体级核心词共享，子体变体长尾词各自补充

  Step 2a.5：Review 挖掘（父体级）
    - 所有子体共享同一套 Review 数据
    - 卖点提取后，默认标注为 [全父体共享]
    - 只有 Review 明确提到某子体的具体属性时，才标注为 [仅子体 X]
      例：Review 说"200 Pcs 版本的收纳盒设计很好" → 卖点分配给 200 Pcs 子体
      例：Review 说"铜材质导电性好" → 全父体共享（跟买哪个规格无关）

  Step 2b：逐模块分析（父体级）
    - 取第一个子体（或销量最高的子体）作为分析基准
    - 分析标题结构、五点骨架、描述框架
    - 输出的是"父体级分析结论"，标注哪些位置需要子体替换属性值
```

#### Phase 3 — 用户确认

```
呈现父体级分析结果，用户确认后进入 Phase 4。
确认范围：父体级结论（Review 洞察、竞品对标、关键词分层、主体文案骨架）
```

#### Phase 4 — 逐个子体输出

```
每个子体分别输出：

  标题：
    - 沿用父体级标题结构模板
    - 替换 variant_spec（数量/规格/颜色/尺寸）
    - 示例：
      父体结构：Brand + Category + [variant_spec], Critical Spec
      子体A：   Brand + Category + 50 Pcs, AWG 22-16, Critical Spec
      子体B：   Brand + Category + 100 Pcs, AWG 22-16, Critical Spec

  Item Highlights：
    - 父体级属性词共用
    - variant_spec（数量/规格）各自替换

  五点：
    - 父体级骨架（标签 + 论证结构）共用
    - variant_spec 位置替换属性值
    - 该子体适配的 Review 卖点融入对应条目
    - 五点之间有细微差异（比如某几条只是规格不同、某几条完全相同）
      → 按条标注差异，只替换确实不同的条目

  长描述：
    - 结构一致 → 复用，只换属性值
    - 有差异 → 已在 Phase 1 末尾问过用户，按用户选择处理

  Search Terms：
    - 核心品类词、场景词 → 子体共用
    - 规格变体长尾词（"50 pcs ring terminals" vs "100 pcs"）
      → 不需要填入 Search Terms
      → 亚马逊变体索引自动覆盖子体标题中的规格词
    - Search Terms 放前端文案未覆盖的同义词、拼写变体、长尾场景词
```

#### 特殊情况处理

所有特殊情况**标注出来、不中断流程、让用户决定**。

| # | 情况 | 处理 |
|---|------|------|
| 1 | 子体不可售 | 标注"该子体当前不可售，仍生成优化文案但建议确认是否需要" |
| 2 | 子体评分明显偏低 | 标注"该子体评分偏低，建议单独排查产品问题，文案优化可能不是优先解法" |
| 3 | 变体关系异常/已拆分 | 标注"该 ASIN 可能已从父体拆分，与页面变体列表不匹配，建议确认" |
| 4 | 子体标题结构不一致 | 标注差异，问用户"统一结构调整还是保留该子体的写法差异" |
| 5 | 变体维度无法识别 | 列出从变体选择器提取到的选项值，请用户确认每个子体的关键属性 |
| 6 | 子体数量过多（30+） | 主动问用户"这个父体有 N 个子体，全部优化还是挑几个重点？"，可建议按变体维度差异最大或销量最高筛选 |
| 7 | 五点部分条目有差异 | 按条比对标注差异程度（相同 / 仅换属性 / 完全不同），只提问真正有差异的条目，不把整个五点当作整体判断 |
| 8 | 品牌名不一致 | 标注"子体间品牌名不一致：[列出差异]，请确认正确的品牌名"，不擅自修改 |

#### 输出：侧边栏布局 HTML

父体多子体场景使用侧边栏布局 HTML（单产品仍用现有双页切换模板）。

文件命名：`[父体产品名]-listing.html`，保存到 `Listing文案优化/output/`

```
┌───┬──────────────────────────────────┐
│   │                                  │
│ 侧 │  分析报告 / 子体A / 子体B ...    │
│ 边 │                                  │
│ 列 │  [内容区]                        │
│ 表 │                                  │
│   │                                  │
│ 分 │                                  │
│ 析 │                                  │
│ 报 │                                  │
│ 告 │                                  │
│ A  │                                  │
│ B  │                                  │
│ C  │                                  │
│ D  │                                  │
│... │                                  │
└───┴──────────────────────────────────┘
```

- **左侧**：固定宽度（~200px）、可垂直滚动的导航列表。第一项为"分析报告"，后续按序排列子体（显示 variant_spec 简写便于识别，如"50 Pcs, AWG 22-16"）
- **右侧**：内容区。

**分析报告页**（与单产品版内容一致）：
- 产品基本信息
- 竞品关键词提取 + 交叉对比
- 买家痛点与场景洞察
- 逐模块诊断（以第一个子体或销量最高子体为基准）
- 底部追加变体概览表：

| 子体 | ASIN | variant_spec | 当前标题 | 备注 |
|------|------|-------------|---------|------|
| A | B0XXX | 50 Pcs, AWG 22-16 | ... | |
| B | B0YYY | 100 Pcs, AWG 22-16 | ... | ⚠️ 不可售 |
| C | B0ZZZ | 50 Pcs, AWG 16-14 | ... | ⚠️ 评分 3.5 |

**子体详情页**（每个子体一个 tab）：
- 标题（完整新版 / 关键词标注版，带复制按钮）
- Item Highlights（完整新版 / 关键词标注版，带复制按钮）
- 五点描述（完整新版 / 关键词标注版，带复制按钮）
- 长描述（完整新版 / 关键词标注版，带复制按钮）
- Search Terms（带复制按钮）
- 底部：该子体特别分配的 Review 卖点（如有），标注来源

**通用特性：** 纯静态、响应式。移动端侧边栏收起为顶部下拉选择器。

**侧边栏 HTML 结构模板：** 见下方"HTML 输出文件（父体多子体版）"节。

### 批量处理

```
产品 1：Phase 1 → Phase 2 → Phase 3 → Phase 4
  ↓ 完成后进入
产品 2：Phase 1 → Phase 2 → Phase 3 → Phase 4
  ↓
产品 N：...
```

产品间串行处理，每个产品完整走完四阶段后再进入下一个产品。

> **批量 ≠ 父体。** 批量处理是多个独立产品的串行优化。父体优化是一个父体下多个子体的统一分析+差异输出。如果用户给多个 ASIN，先按 Phase 0 判断是父体还是批量。

## 输出格式模板

### 逐模块输出（Phase 2 分析）

```markdown
## [产品名] — Phase 2 诊断

### 竞品关键词提取

| 竞品 | 提取的关键词 / 名词短语 |
|---|---|
| Twidec | `heavy duty copper lugs`, `closed end`, `ring terminals connectors`, ... |
| TKDMR | `annealed copper`, `dual wall adhesive heat shrink`, `4:1 heat shrink`, ... |
| ... | ... |

### 关键词交叉对比

| 类型 | 关键词 | 说明 |
|---|---|---|
| ⚠️ 竞品在用、你未列出 | `closed end lug`, `annealed copper` | 建议确认是否补入 |
| ✅ 你有、竞品未覆盖 | `patented toolbox` | 差异化入口，重点保留 |
| 🔄 所有竞品都在堆的通用词 | `heavy duty`, `durable` | 需用差异化角度表达，不宜照搬 |

### 标题 (Title)

**原文：** `[当前标题]`

**问题清单：**
1. **问题：** [问题描述]
   **影响：** [对搜索/转化/理解的影响]
   **方向：** [优化方向]

2. ...
```

### 逐模块输出（Phase 4 优化版）

```markdown
## [产品名] — 标题 优化

### 完整新版

> SinkSpa 3-in-1 Under Sink Organizer Mat, 34" x 22"...

### 关键词标注版

> SinkSpa 3-in-1 ==Under Sink Organizer Mat==, 34" x 22"...

### 预期效果

标题从关键词堆砌式改为自然陈述句，核心品类词和差异化卖点前移至 80 字符内，预期提升移动端点击率；补入场景词后可扩展 `under sink storage` 等相关搜索曝光。
```

### 未埋入关键词（四模块输出后统一追加）

```markdown
## 未埋入关键词

| 目标关键词 | 未埋入原因 |
|---|---|
| `cable lug crimping tool` | 压线钳为工具类产品，非本品（端子套件），埋入会误导买家 |
| ... | ... |
```

### 完整版 listing 合辑（Phase 4 最后输出）

```markdown
## [产品名] — 完整优化版

### 标题

> haisstronica 220PCS Battery Cable Lug Kit with Heat Shrink, AWG 8-1

### 商品亮点

> 99.9% Pure Copper, UL Listed, ABYC Certified, 3:1 Heat Shrink Tubing, Flared Barrel, Quick-Find Storage Toolbox

### 五点描述

- 99.9% Pure Copper Construction: Each wire lug...
- UL Listed and ABYC Certified Safety: Tested to meet...
- Flared Barrel for Quick Installation: AWG 8 to 1...
- 3:1 Heat Shrink Tubing Included: 110 pieces of...
- Quick-Find Storage System: The haisstronica toolbox...

### 长描述

[优化后完整长描述，或标注"未提供"]

### 后台搜索词

`keyword1 keyword2 keyword3 ...`
```

### HTML 输出文件（Phase 4 最后生成）

Phase 4 结束时，除了在聊天中展示 Markdown 格式的优化结果，还需生成一个 HTML 文件保存到 `Listing文案优化/output/[产品名]-listing.html`。

HTML 文件包含两个页面，通过顶部导航切换：

**Part 1 — 分析报告：**
- 产品基本信息（ASIN、站点、品牌调性、目标人群）
- 竞品关键词提取表格
- 关键词交叉对比（竞品在用/你有竞品未覆盖/通用词）
- 逐模块问题清单（原文 → 问题 → 影响 → 优化方向），标注「建议保持」的模块跳过
- 买家痛点与场景洞察（Review 挖掘结果）

**Part 2 — 输出报告：**
- 每个模块一张卡片，右上角"复制"按钮
- "完整新版"和"关键词标注版"两个 Tab 切换
- 关键词标注版中目标关键词黄色底色高亮
- 底部"未埋入关键词"表格

**通用特性：** 纯静态、响应式、浏览器直接打开。

**HTML 结构模板：**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>[产品名] - Listing 优化报告</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; color: #333; line-height: 1.6; }
  .container { max-width: 900px; margin: 0 auto; padding: 20px; }
  .header { background: #232F3E; color: #fff; padding: 24px 28px; border-radius: 8px 8px 0 0; }
  .header h1 { font-size: 20px; margin-bottom: 4px; }
  .header .meta { font-size: 13px; opacity: 0.85; }

  /* 顶部导航 */
  .nav { display: flex; background: #fff; border-bottom: 1px solid #e0e0e0; }
  .nav-btn { flex: 1; padding: 14px; font-size: 15px; cursor: pointer; border: none; background: none; color: #888; font-weight: 500; transition: color 0.2s; }
  .nav-btn:hover { color: #333; }
  .nav-btn.active { color: #232F3E; border-bottom: 3px solid #232F3E; margin-bottom: -1px; }

  /* 页面容器 */
  .page { display: none; }
  .page.active { display: block; }

  /* 分析报告样式 */
  .section { background: #fff; padding: 24px 28px; margin-bottom: 1px; }
  .section:last-of-type { border-radius: 0 0 8px 8px; }
  .section h2 { font-size: 17px; color: #232F3E; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 2px solid #f0f0f0; }
  .section h3 { font-size: 14px; color: #555; margin: 16px 0 8px; }
  .info-row { display: flex; flex-wrap: wrap; gap: 12px 32px; margin-bottom: 8px; }
  .info-item { font-size: 14px; }
  .info-item strong { color: #555; }
  .tag { display: inline-block; padding: 2px 10px; border-radius: 3px; font-size: 12px; margin: 2px; }
  .tag-red { background: #FFF0F0; color: #C00; }
  .tag-green { background: #F0FFF0; color: #070; }
  .tag-blue { background: #F0F0FF; color: #007; }
  .tag-orange { background: #FFF8F0; color: #A60; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 8px 0; }
  th { background: #f8f9fa; padding: 8px 12px; text-align: left; border-bottom: 2px solid #e0e0e0; font-weight: 600; }
  td { padding: 8px 12px; border-bottom: 1px solid #e8e8e8; vertical-align: top; }
  .issue-card { background: #fafafa; border-left: 4px solid #FF9900; padding: 12px 16px; margin: 10px 0; border-radius: 0 4px 4px 0; }
  .issue-card.good { border-left-color: #067D62; }
  .issue-card .issue-title { font-weight: 600; font-size: 14px; margin-bottom: 4px; }
  .issue-card .issue-detail { font-size: 13px; color: #555; }
  .issue-card .issue-detail span { display: inline-block; margin-right: 16px; }
  .insight-box { background: #FFFDE7; border: 1px solid #FFF9C4; padding: 12px 16px; border-radius: 4px; font-size: 13px; margin: 6px 0; }

  /* 输出报告样式 */
  .card { background: #fff; padding: 20px 24px; margin-bottom: 1px; }
  .card:last-of-type { border-radius: 0 0 8px 8px; }
  .card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .card-header h3 { font-size: 15px; color: #232F3E; }
  .copy-btn { padding: 5px 14px; background: #fff; border: 1px solid #ddd; border-radius: 4px; font-size: 12px; cursor: pointer; color: #555; }
  .copy-btn:hover { background: #f0f0f0; }
  .copy-btn.copied { background: #067D62; color: #fff; border-color: #067D62; }
  .sub-tabs { display: flex; border-bottom: 2px solid #e0e0e0; margin-bottom: 12px; }
  .sub-tab { padding: 6px 16px; font-size: 13px; cursor: pointer; color: #666; border: none; background: none; }
  .sub-tab.active { color: #232F3E; border-bottom: 2px solid #232F3E; margin-bottom: -2px; font-weight: 600; }
  .tab-content { display: none; }
  .tab-content.active { display: block; }
  .tab-content p, .tab-content li { font-size: 14px; margin-bottom: 6px; }
  .tab-content ul { padding-left: 20px; }
  .tab-content blockquote { border-left: 3px solid #ddd; padding-left: 12px; color: #555; margin: 6px 0; }
  .highlight { background: #FFEB3B; padding: 1px 2px; border-radius: 2px; }
  .footer { background: #fff; border-radius: 8px; margin-top: 16px; padding: 20px 24px; }
  .footer h3 { font-size: 15px; color: #232F3E; margin-bottom: 12px; }

  @media (max-width: 640px) {
    .container { padding: 10px; }
    .header { padding: 16px; }
    .section, .card { padding: 16px; }
    .info-row { flex-direction: column; gap: 4px; }
  }
</style>
</head>
<body>
<div class="container">

  <!-- 头部 -->
  <div class="header">
    <h1>[产品名] — Listing 优化报告</h1>
    <div class="meta">ASIN: [ASIN] &nbsp;|&nbsp; 生成日期: [YYYY-MM-DD] &nbsp;|&nbsp; 站点: [amazon.com]</div>
  </div>

  <!-- 导航 -->
  <div class="nav">
    <button class="nav-btn active" onclick="switchPage('analysis')">分析报告</button>
    <button class="nav-btn" onclick="switchPage('output')">输出报告</button>
  </div>

  <!-- ============ Part 1: 分析报告 ============ -->
  <div id="page-analysis" class="page active">

    <!-- 基本信息 -->
    <div class="section">
      <h2>基本信息</h2>
      <div class="info-row">
        <div class="info-item"><strong>品牌调性：</strong>[品牌调性]</div>
        <div class="info-item"><strong>目标人群：</strong>[目标人群]</div>
        <div class="info-item"><strong>量化规格：</strong>[关键规格参数]</div>
      </div>
      <div style="margin-top:8px;"><strong>差异化方向：</strong>[差异化描述]</div>
    </div>

    <!-- 竞品关键词提取 -->
    <div class="section">
      <h2>竞品关键词提取</h2>
      <table>
        <tr><th>竞品</th><th>提取的关键词 / 名词短语</th></tr>
        <tr><td>[竞品1]</td><td><code>keyword1</code>, <code>keyword2</code>, ...</td></tr>
        <tr><td>[竞品2]</td><td><code>keyword1</code>, <code>keyword2</code>, ...</td></tr>
      </table>

      <h3>关键词交叉对比</h3>
      <table>
        <tr><th>类型</th><th>关键词</th><th>说明</th></tr>
        <tr>
          <td><span class="tag tag-red">竞品在用、你未列出</span></td>
          <td><code>keyword</code></td>
          <td>建议确认是否补入</td>
        </tr>
        <tr>
          <td><span class="tag tag-green">你有、竞品未覆盖</span></td>
          <td><code>keyword</code></td>
          <td>差异化入口，重点保留</td>
        </tr>
        <tr>
          <td><span class="tag tag-orange">所有竞品都在堆的通用词</span></td>
          <td><code>keyword</code></td>
          <td>需用差异化角度表达，不宜照搬</td>
        </tr>
      </table>
    </div>

    <!-- 买家痛点与场景洞察 -->
    <div class="section">
      <h2>买家痛点与场景洞察</h2>
      <h3>本品 Review 信号</h3>
      <div class="insight-box">
        <strong>痛点：</strong>[从 Review/Customers say 提取的痛点]<br>
        <strong>惊喜场景：</strong>[买家提到但 listing 未写的使用方式]<br>
        <strong>买家自然语言：</strong>[买家常用的描述词汇]
      </div>
      <h3>竞品 Review 信号</h3>
      <div class="insight-box">
        <strong>竞品差评主题：</strong>[竞品买家不满的主题 → 差异化切入点]
      </div>
    </div>

    <!-- 逐模块诊断 -->
    <div class="section">
      <h2>模块诊断</h2>

      <h3>标题 (Title)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始标题]</p>
      <!-- 如有问题 -->
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[对搜索/转化/理解的影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>
      <!-- 如无问题 -->
      <!-- <div class="issue-card good">
        <div class="issue-title">建议保持</div>
        <div class="issue-detail">标题已满足精准度/搜索量/意图匹配三条件，无需调整</div>
      </div> -->

      <h3>五点描述 (Bullet Points)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始五点]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>

      <h3>长描述 (Product Description)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始描述，或"未提供"]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>

      <h3>后台搜索词 (Search Terms)</h3>
      <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始搜索词，或"未提供"]</p>
      <div class="issue-card">
        <div class="issue-title">问题 1：[问题描述]</div>
        <div class="issue-detail">
          <span>影响：[影响]</span>
          <span>方向：[优化方向]</span>
        </div>
      </div>
    </div>

  </div>

  <!-- ============ Part 2: 输出报告 ============ -->
  <div id="page-output" class="page">

    <!-- 标题 -->
    <div class="card">
      <div class="card-header">
        <h3>标题 (Title)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'title', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'title', 'highlight')">关键词标注版</button>
      </div>
      <div id="title-normal" class="tab-content active">
        <blockquote>[优化后标题]</blockquote>
      </div>
      <div id="title-highlight" class="tab-content">
        <blockquote>[带 <span class="highlight">高亮</span> 关键词的标题]</blockquote>
      </div>
    </div>

    <!-- 商品亮点 -->
    <div class="card">
      <div class="card-header">
        <h3>商品亮点 (Item Highlights)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'highlights', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'highlights', 'highlight')">关键词标注版</button>
      </div>
      <div id="highlights-normal" class="tab-content active">
        <blockquote>[优化后商品亮点内容]</blockquote>
      </div>
      <div id="highlights-highlight" class="tab-content">
        <blockquote>[带 <span class="highlight">高亮</span> 关键词的商品亮点]</blockquote>
      </div>
    </div>

    <!-- 五点 -->
    <div class="card">
      <div class="card-header">
        <h3>五点描述 (Bullet Points)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'bullets', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'bullets', 'highlight')">关键词标注版</button>
      </div>
      <div id="bullets-normal" class="tab-content active">
        <ul>
          <li>[Bullet 1]</li>
          <li>[Bullet 2]</li>
          <li>[Bullet 3]</li>
          <li>[Bullet 4]</li>
          <li>[Bullet 5]</li>
        </ul>
      </div>
      <div id="bullets-highlight" class="tab-content">
        <ul>
          <li>[带高亮的 Bullet 1]</li>
          ...
        </ul>
      </div>
    </div>

    <!-- 长描述 -->
    <div class="card">
      <div class="card-header">
        <h3>长描述 (Product Description)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'description', 'normal')">完整新版</button>
        <button class="sub-tab" onclick="switchSubTab(this, 'description', 'highlight')">关键词标注版</button>
      </div>
      <div id="description-normal" class="tab-content active">
        <p>[优化后长描述段落]</p>
      </div>
      <div id="description-highlight" class="tab-content">
        <p>[带高亮的长描述]</p>
      </div>
    </div>

    <!-- 搜索词 -->
    <div class="card">
      <div class="card-header">
        <h3>后台搜索词 (Search Terms)</h3>
        <button class="copy-btn" onclick="copyCardText(this)">复制</button>
      </div>
      <div class="sub-tabs">
        <button class="sub-tab active" onclick="switchSubTab(this, 'searchterms', 'normal')">完整新版</button>
      </div>
      <div id="searchterms-normal" class="tab-content active">
        <p><code>[搜索词内容]</code></p>
      </div>
    </div>

    <!-- 未埋入关键词 -->
    <div class="footer" id="unembedded-section">
      <h3>未埋入关键词</h3>
      <table id="unembedded-table">
        <tr><th>目标关键词</th><th>未埋入原因</th></tr>
        <tr><td>[关键词]</td><td>[原因]</td></tr>
      </table>
    </div>

  </div>

</div>

<script>
  // 顶部导航切换
  function switchPage(page) {
    document.querySelectorAll('.nav-btn').forEach(function(b) { b.classList.remove('active'); });
    document.querySelectorAll('.page').forEach(function(p) { p.classList.remove('active'); });
    event.target.classList.add('active');
    document.getElementById('page-' + page).classList.add('active');
  }

  // 输出报告内 Tab 切换
  function switchSubTab(btn, module, mode) {
    var card = btn.closest('.card');
    card.querySelectorAll('.sub-tab').forEach(function(t) { t.classList.remove('active'); });
    btn.classList.add('active');
    card.querySelectorAll('.tab-content').forEach(function(c) { c.classList.remove('active'); });
    card.querySelector('#' + module + '-' + mode).classList.add('active');
  }

  // 复制卡片当前可见内容
  function copyCardText(btn) {
    var card = btn.closest('.card');
    var active = card.querySelector('.tab-content.active');
    var text = active ? active.innerText.trim() : card.querySelector('.tab-content').innerText.trim();
    navigator.clipboard.writeText(text).then(function() {
      btn.textContent = '已复制!';
      btn.classList.add('copied');
      setTimeout(function() {
        btn.textContent = '复制';
        btn.classList.remove('copied');
      }, 1500);
    });
  }
</script>
</body>
</html>
```

### HTML 输出文件（父体多子体版）

父体优化场景使用侧边栏布局。单产品仍使用上方双页切换模板。

**HTML 结构模板：**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>[父体产品名] - Listing 优化报告</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #f5f5f5; color: #333; line-height: 1.6; }

  /* 整体布局 */
  .app { display: flex; min-height: 100vh; }

  /* 侧边栏 */
  .sidebar { width: 220px; background: #232F3E; color: #ccc; flex-shrink: 0; overflow-y: auto; }
  .sidebar-header { padding: 16px; font-size: 13px; font-weight: 600; color: #fff; border-bottom: 1px solid #37475A; }
  .sidebar-header .meta { font-size: 11px; opacity: 0.65; margin-top: 4px; }
  .sidebar-list { list-style: none; }
  .sidebar-list li { }
  .sidebar-list a { display: block; padding: 10px 16px; color: #ccc; text-decoration: none; font-size: 13px; border-left: 3px solid transparent; transition: all 0.15s; }
  .sidebar-list a:hover { background: #37475A; color: #fff; }
  .sidebar-list a.active { background: #37475A; color: #fff; border-left-color: #FF9900; }
  .sidebar-list .section-label { padding: 12px 16px 4px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: #888; }
  .sidebar-list .child-badge { font-size: 11px; color: #999; display: block; }

  /* 特殊情况标签 */
  .sidebar-list .tag-warn { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px; margin-left: 4px; }
  .sidebar-list .tag-oos { background: #5a4a3a; color: #ffb74d; }
  .sidebar-list .tag-low { background: #4a2a2a; color: #ef5350; }
  .sidebar-list .tag-split { background: #3a3a4a; color: #90a4ae; }

  /* 主内容区 */
  .main { flex: 1; overflow-y: auto; padding: 24px 32px; }
  .page { display: none; }
  .page.active { display: block; }

  /* 分析报告样式（复用单产品版） */
  .section { background: #fff; padding: 24px 28px; margin-bottom: 16px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
  .section h2 { font-size: 17px; color: #232F3E; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 2px solid #f0f0f0; }
  .section h3 { font-size: 14px; color: #555; margin: 16px 0 8px; }
  .info-row { display: flex; flex-wrap: wrap; gap: 12px 32px; margin-bottom: 8px; }
  .info-item { font-size: 14px; }
  .info-item strong { color: #555; }
  .tag { display: inline-block; padding: 2px 10px; border-radius: 3px; font-size: 12px; margin: 2px; }
  .tag-red { background: #FFF0F0; color: #C00; }
  .tag-green { background: #F0FFF0; color: #070; }
  .tag-blue { background: #F0F0FF; color: #007; }
  .tag-orange { background: #FFF8F0; color: #A60; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 8px 0; }
  th { background: #f8f9fa; padding: 8px 12px; text-align: left; border-bottom: 2px solid #e0e0e0; font-weight: 600; }
  td { padding: 8px 12px; border-bottom: 1px solid #e8e8e8; vertical-align: top; }
  .issue-card { background: #fafafa; border-left: 4px solid #FF9900; padding: 12px 16px; margin: 10px 0; border-radius: 0 4px 4px 0; }
  .issue-card.good { border-left-color: #067D62; }
  .issue-card .issue-title { font-weight: 600; font-size: 14px; margin-bottom: 4px; }
  .issue-card .issue-detail { font-size: 13px; color: #555; }
  .issue-card .issue-detail span { display: inline-block; margin-right: 16px; }
  .insight-box { background: #FFFDE7; border: 1px solid #FFF9C4; padding: 12px 16px; border-radius: 4px; font-size: 13px; margin: 6px 0; }

  /* 变体概览表 */
  .variant-overview td .warn-text { color: #ef5350; font-size: 12px; }
  .variant-overview td .warn-oos { color: #f59e4b; font-size: 12px; }

  /* 子体输出页样式 */
  .card { background: #fff; padding: 20px 24px; margin-bottom: 16px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
  .card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
  .card-header h3 { font-size: 15px; color: #232F3E; }
  .copy-btn { padding: 5px 14px; background: #fff; border: 1px solid #ddd; border-radius: 4px; font-size: 12px; cursor: pointer; color: #555; }
  .copy-btn:hover { background: #f0f0f0; }
  .copy-btn.copied { background: #067D62; color: #fff; border-color: #067D62; }
  .sub-tabs { display: flex; border-bottom: 2px solid #e0e0e0; margin-bottom: 12px; }
  .sub-tab { padding: 6px 16px; font-size: 13px; cursor: pointer; color: #666; border: none; background: none; }
  .sub-tab.active { color: #232F3E; border-bottom: 2px solid #232F3E; margin-bottom: -2px; font-weight: 600; }
  .tab-content { display: none; }
  .tab-content.active { display: block; }
  .tab-content p, .tab-content li { font-size: 14px; margin-bottom: 6px; }
  .tab-content ul { padding-left: 20px; }
  .tab-content blockquote { border-left: 3px solid #ddd; padding-left: 12px; color: #555; margin: 6px 0; }
  .highlight { background: #FFEB3B; padding: 1px 2px; border-radius: 2px; }

  /* 子体 Review 卖点标注 */
  .child-review-note { background: #E8F5E9; border-left: 3px solid #4CAF50; padding: 10px 14px; border-radius: 0 4px 4px 0; font-size: 13px; margin-top: 12px; }
  .child-review-note .source { font-size: 12px; color: #888; }

  /* 未埋入关键词 */
  .footer { background: #fff; border-radius: 8px; margin-bottom: 16px; padding: 20px 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
  .footer h3 { font-size: 15px; color: #232F3E; margin-bottom: 12px; }

  /* 响应式 */
  @media (max-width: 768px) {
    .app { flex-direction: column; }
    .sidebar { width: 100%; max-height: 200px; }
    .main { padding: 16px; }
  }
</style>
</head>
<body>
<div class="app">

  <!-- 侧边栏 -->
  <nav class="sidebar">
    <div class="sidebar-header">
      [父体产品名]
      <div class="meta">父体 · [N] 个子体</div>
    </div>
    <ul class="sidebar-list">
      <li class="section-label">分析</li>
      <li><a href="#" class="active" onclick="switchPage('analysis', this)">分析报告</a></li>
      <li class="section-label">子体</li>
      <!-- 每个子体一条 -->
      <li><a href="#" onclick="switchPage('child-[序号]', this)">[variant_spec 简写]<span class="child-badge">[ASIN]</span></a></li>
      <!-- 有异常的子体加标签 -->
      <!-- <li><a href="#" onclick="switchPage('child-[序号]', this)">[variant_spec]<span class="tag-warn tag-oos">不可售</span><span class="child-badge">[ASIN]</span></a></li> -->
    </ul>
  </nav>

  <!-- 主内容区 -->
  <div class="main">

    <!-- ============ 分析报告 ============ -->
    <div id="page-analysis" class="page active">
      <!-- 基本信息 -->
      <div class="section">
        <h2>基本信息</h2>
        <div class="info-row">
          <div class="info-item"><strong>品牌调性：</strong>[品牌调性]</div>
          <div class="info-item"><strong>目标人群：</strong>[目标人群]</div>
          <div class="info-item"><strong>量化规格：</strong>[关键规格参数]</div>
        </div>
        <div style="margin-top:8px;"><strong>差异化方向：</strong>[差异化描述]</div>
      </div>

      <!-- 变体概览 -->
      <div class="section">
        <h2>变体概览</h2>
        <table class="variant-overview">
          <tr><th>子体</th><th>ASIN</th><th>variant_spec</th><th>当前标题</th><th>备注</th></tr>
          <tr>
            <td>A</td><td>B0XXX</td><td>50 Pcs, AWG 22-16</td><td>[原标题]</td><td></td>
          </tr>
          <tr>
            <td>B</td><td>B0YYY</td><td>100 Pcs, AWG 22-16</td><td>[原标题]</td><td><span class="warn-oos">⚠ 不可售</span></td>
          </tr>
          <tr>
            <td>C</td><td>B0ZZZ</td><td>50 Pcs, AWG 16-14</td><td>[原标题]</td><td><span class="warn-text">⚠ 评分 3.5，建议排查产品问题</span></td>
          </tr>
        </table>
      </div>

      <!-- 竞品关键词提取 -->
      <div class="section">
        <h2>竞品关键词提取</h2>
        <table>
          <tr><th>竞品</th><th>提取的关键词 / 名词短语</th></tr>
          <tr><td>[竞品1]</td><td><code>keyword1</code>, <code>keyword2</code>, ...</td></tr>
        </table>
        <h3>关键词交叉对比</h3>
        <table>
          <tr><th>类型</th><th>关键词</th><th>说明</th></tr>
          <tr><td><span class="tag tag-red">竞品在用、你未列出</span></td><td><code>keyword</code></td><td>建议确认是否补入</td></tr>
          <tr><td><span class="tag tag-green">你有、竞品未覆盖</span></td><td><code>keyword</code></td><td>差异化入口，重点保留</td></tr>
          <tr><td><span class="tag tag-orange">所有竞品都在堆的通用词</span></td><td><code>keyword</code></td><td>需用差异化角度表达，不宜照搬</td></tr>
        </table>
      </div>

      <!-- 买家痛点与场景洞察 -->
      <div class="section">
        <h2>买家痛点与场景洞察</h2>
        <h3>本品 Review 信号</h3>
        <div class="insight-box">
          <strong>痛点：</strong>[差评共同主题]<br>
          <strong>惊喜场景：</strong>[买家提到但 listing 未写的使用方式]<br>
          <strong>买家自然语言：</strong>[买家常用的描述词汇]
        </div>
        <h3>竞品 Review 信号</h3>
        <div class="insight-box">
          <strong>竞品差评主题：</strong>[竞品买家不满的主题 → 差异化切入点]
        </div>
      </div>

      <!-- 逐模块诊断（以基准子体为例） -->
      <div class="section">
        <h2>模块诊断（基准：[基准子体 variant_spec]）</h2>

        <h3>标题 (Title)</h3>
        <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[基准子体标题]</p>
        <div class="issue-card">
          <div class="issue-title">问题 1：[问题描述]</div>
          <div class="issue-detail">
            <span>影响：[影响]</span>
            <span>方向：[优化方向]</span>
          </div>
        </div>
        <p style="font-size:13px;color:#666;margin-top:8px;">
          子体差异：标题中 [数量/规格/颜色] 位置各子体按 variant_spec 替换，其余结构统一。
        </p>

        <h3>五点描述 (Bullet Points)</h3>
        <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[基准子体五点]</p>
        <div class="issue-card">
          <div class="issue-title">问题 1：[问题描述]</div>
          <div class="issue-detail">
            <span>影响：[影响]</span>
            <span>方向：[优化方向]</span>
          </div>
        </div>
        <!-- 五点差异标注（如有） -->
        <table style="margin-top:12px;">
          <tr><th>五点条目</th><th>子体间差异</th><th>处理</th></tr>
          <tr><td>第1条</td><td>相同</td><td>共用</td></tr>
          <tr><td>第2条</td><td>仅数量不同（50 Pcs → 100 Pcs）</td><td>替换属性值</td></tr>
          <tr><td>第3条</td><td>相同</td><td>共用</td></tr>
          <tr><td>第4条</td><td>子体C完全不同</td><td>需确认</td></tr>
        </table>

        <h3>长描述 (Product Description)</h3>
        <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始描述，或"未提供"]</p>
        <div class="issue-card">
          <div class="issue-title">问题 1：[问题描述]</div>
          <div class="issue-detail">
            <span>影响：[影响]</span>
            <span>方向：[优化方向]</span>
          </div>
        </div>

        <h3>后台搜索词 (Search Terms)</h3>
        <p style="font-size:13px;color:#888;margin-bottom:10px;"><strong>原文：</strong>[原始搜索词，或"未提供"]</p>
        <div class="issue-card">
          <div class="issue-title">问题 1：[问题描述]</div>
          <div class="issue-detail">
            <span>影响：[影响]</span>
            <span>方向：[优化方向]</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ 子体 A ============ -->
    <div id="page-child-[序号]" class="page">
      <div class="card">
        <div class="card-header">
          <h3>标题 (Title)</h3>
          <button class="copy-btn" onclick="copyCardText(this)">复制</button>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab active" onclick="switchSubTab(this, 'child-[序号]-title', 'normal')">完整新版</button>
          <button class="sub-tab" onclick="switchSubTab(this, 'child-[序号]-title', 'highlight')">关键词标注版</button>
        </div>
        <div id="child-[序号]-title-normal" class="tab-content active">
          <blockquote>[优化后标题 — 子体属性值已替换]</blockquote>
        </div>
        <div id="child-[序号]-title-highlight" class="tab-content">
          <blockquote>[带 <span class="highlight">高亮</span> 关键词的标题]</blockquote>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>商品亮点 (Item Highlights)</h3>
          <button class="copy-btn" onclick="copyCardText(this)">复制</button>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab active" onclick="switchSubTab(this, 'child-[序号]-highlights', 'normal')">完整新版</button>
          <button class="sub-tab" onclick="switchSubTab(this, 'child-[序号]-highlights', 'highlight')">关键词标注版</button>
        </div>
        <div id="child-[序号]-highlights-normal" class="tab-content active">
          <blockquote>[优化后商品亮点 — 子体规格已替换]</blockquote>
        </div>
        <div id="child-[序号]-highlights-highlight" class="tab-content">
          <blockquote>[带 <span class="highlight">高亮</span> 关键词的商品亮点]</blockquote>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>五点描述 (Bullet Points)</h3>
          <button class="copy-btn" onclick="copyCardText(this)">复制</button>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab active" onclick="switchSubTab(this, 'child-[序号]-bullets', 'normal')">完整新版</button>
          <button class="sub-tab" onclick="switchSubTab(this, 'child-[序号]-bullets', 'highlight')">关键词标注版</button>
        </div>
        <div id="child-[序号]-bullets-normal" class="tab-content active">
          <ul>
            <li>[Bullet 1 — 子体属性值已替换]</li>
            <li>[Bullet 2]</li>
            <li>[Bullet 3]</li>
            <li>[Bullet 4]</li>
            <li>[Bullet 5]</li>
          </ul>
        </div>
        <div id="child-[序号]-bullets-highlight" class="tab-content">
          <ul>
            <li>[带高亮的 Bullet 1]</li>
            ...
          </ul>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>长描述 (Product Description)</h3>
          <button class="copy-btn" onclick="copyCardText(this)">复制</button>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab active" onclick="switchSubTab(this, 'child-[序号]-description', 'normal')">完整新版</button>
          <button class="sub-tab" onclick="switchSubTab(this, 'child-[序号]-description', 'highlight')">关键词标注版</button>
        </div>
        <div id="child-[序号]-description-normal" class="tab-content active">
          <p>[优化后长描述]</p>
        </div>
        <div id="child-[序号]-description-highlight" class="tab-content">
          <p>[带高亮的长描述]</p>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3>后台搜索词 (Search Terms)</h3>
          <button class="copy-btn" onclick="copyCardText(this)">复制</button>
        </div>
        <div class="sub-tabs">
          <button class="sub-tab active" onclick="switchSubTab(this, 'child-[序号]-searchterms', 'normal')">完整新版</button>
        </div>
        <div id="child-[序号]-searchterms-normal" class="tab-content active">
          <p><code>[搜索词内容]</code></p>
        </div>
      </div>

      <!-- 该子体特别分配的 Review 卖点（如有） -->
      <!-- <div class="child-review-note">
        <strong>📌 该子体特别卖点（来自 Review）：</strong>200 Pcs 版本配有收纳盒，买家多次提到"organizer box keeps everything sorted"
        <div class="source">来源：12条 Review 提及，评分分布 4-5★</div>
      </div> -->
    </div>

    <!-- ============ 子体 B、C... 以此类推 ============ -->

    <!-- 未埋入关键词（全父体共用） -->
    <div class="footer" id="unembedded-section">
      <h3>未埋入关键词</h3>
      <table id="unembedded-table">
        <tr><th>目标关键词</th><th>未埋入原因</th></tr>
        <tr><td>[关键词]</td><td>[原因]</td></tr>
      </table>
    </div>

  </div>
</div>

<script>
  // 侧边栏页面切换
  function switchPage(page, el) {
    document.querySelectorAll('.sidebar a').forEach(function(a) { a.classList.remove('active'); });
    document.querySelectorAll('.page').forEach(function(p) { p.classList.remove('active'); });
    el.classList.add('active');
    document.getElementById('page-' + page).classList.add('active');
  }

  // 子体输出卡片内 Tab 切换
  function switchSubTab(btn, module, mode) {
    var card = btn.closest('.card');
    card.querySelectorAll('.sub-tab').forEach(function(t) { t.classList.remove('active'); });
    btn.classList.add('active');
    card.querySelectorAll('.tab-content').forEach(function(c) { c.classList.remove('active'); });
    card.querySelector('#' + module + '-' + mode).classList.add('active');
  }

  // 复制卡片当前可见内容
  function copyCardText(btn) {
    var card = btn.closest('.card, .footer');
    var active = card.querySelector('.tab-content.active');
    var text = active ? active.innerText.trim() : card.innerText.trim();
    navigator.clipboard.writeText(text).then(function() {
      btn.textContent = '已复制!';
      btn.classList.add('copied');
      setTimeout(function() {
        btn.textContent = '复制';
        btn.classList.remove('copied');
      }, 1500);
    });
  }
</script>
</body>
</html>
```

**生成要求（父体版）：**
- 将 `[...]` 占位符替换为实际内容
- 侧边栏中每个子体链接文字使用 variant_spec 简写（如 "50 Pcs, AWG 22-16"），便于识别
- 有异常的子体加对应标签样式（`.tag-oos` 不可售 / `.tag-low` 评分低 / `.tag-split` 已拆分）
- 变体概览表的备注列标注特殊状态
- 子体详情页底部如有特别分配的 Review 卖点，用 `.child-review-note` 展示并标注来源
- 关键词标注版中目标关键词用 `<span class="highlight">关键词</span>` 包裹
- 模块诊断中五点差异按条标注（相同 / 仅换属性 / 完全不同），用表格呈现
- 文件命名：`[父体产品名]-listing.html`
- 如某模块用户未提供，该卡片显示"未提供"并隐藏复制按钮
- 未埋入关键词列表为空时，通过 CSS `display:none` 隐藏 `#unembedded-section`
- 竞品关键词提取如无竞品数据，该 section 标注"未提供竞品信息"

**生成要求（单产品版）：**
- 将 `[...]` 占位符替换为实际内容
- 关键词标注版中目标关键词用 `<span class="highlight">关键词</span>` 包裹
- 模块诊断中，标注「建议保持」的模块使用 `class="issue-card good"` 样式，无问题的模块可简化为一行说明
- 文件命名：`[ASIN]-listing.html` 或 `[产品名缩写]-listing.html`
- 如某模块用户未提供，输出报告中该卡片显示"未提供"并隐藏复制按钮
- 未埋入关键词列表为空时，通过 CSS `display:none` 隐藏 `#unembedded-section`
- 竞品关键词提取如无竞品数据，该 section 标注"未提供竞品信息"

## URL 处理说明

当用户提供 Amazon URL：
1. 验证 URL 是否为有效的 Amazon 商品页面（`/dp/`、`/gp/product/` 路径）
2. 如 URL 为搜索结果页、类目页或其他非商品页，提示用户"链接无效，请提供商品详情页链接（包含 /dp/ASIN 的 URL）"
3. 有效 URL 用途：
   - 从中提取 ASIN 作为产品唯一标识
   - 根据 URL 站点（.com / .de / .co.jp 等）自动判断文案输出语言（见上方输出语言表）
4. **自动抓取：** 执行 `python fetch_listing.py {ASIN} {marketplace}` 获取标题和五点。抓取失败时回退至 bookmarklet 或浏览器插件手动提取。
5. 后台 Search Terms 无法从任何方式获取，需用户手动提供

## Phase 4 后：用户反馈与修正

Phase 4 输出优化版后，主动询问用户是否需要调整：

- 用户无意见 → 该产品优化完成，进入下一个产品（如有）或结束
- 用户提出修改意见 → **先分析用户意见的合理性**：
  - 如果用户意见符合 `rules.md` 规范，直接采纳并更新
  - 如果用户意见与规范冲突（如"多堆几个关键词"），说明冲突原因并建议替代方案
  - 如果用户意见涉及产品事实（如"实际承重是 1500 磅不是 1200"），以用户为准
- 分析后输出修正版，再次确认

## 使用示例

**单个产品：**
> `/listing-optimizer`
> （粘贴 bookmarklet 提取的内容，或手动粘贴标题和五点）

**批量产品：**
> `/listing-optimizer`
> 产品1：（粘贴第一个产品的 listing 内容）
> 产品2：（粘贴第二个产品的 listing 内容）

**带竞品：**
> `/listing-optimizer`
> 本品 ASIN：B0XXX，竞品 ASIN：B0YYY, B0ZZZ
> （然后粘贴本品和竞品的 listing 内容）

## 注意事项

- 不在分析阶段就给出完整改写（保留到 Phase 4）
- 不保证搜索排名/AI 推荐/销量提升
- 不声称亚马逊内部算法权重
- 对不确定的改动，标注 `[建议确认]` 请用户判断
- 区分观察到的事实与建议，直接实用，使用卖家/运营者语言

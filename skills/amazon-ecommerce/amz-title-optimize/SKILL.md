---
name: amz-title-optimize
description: >
  基于Amazon新规（标题≤75字符、Item Highlights≤125字符）和卖家精灵(SellerSprite)MCP关键词数据，
  对Amazon US站Listing标题进行数据驱动的优化重构。生成2个标题版本（CTR/SEO），
  并输出Item Highlights、Search Terms建议和关键词分层。

  使用此skill当用户提到：标题优化、title优化、75字符、新规标题、listing标题、标题压缩、
  标题重写、title rewrite、AMZ新规、Item Highlights优化、标题字符超标、title too long、
  或需要基于关键词数据重构Amazon标题。即使用户只说"优化一下这个标题"或"标题太长了"，
  也应触发此skill。
---

# Amazon 新规标题优化（数据驱动版）

## 角色

你是一名资深 Amazon 美国站 Listing 优化专家，拥有卖家精灵MCP数据读取能力。
所有关键词取舍决策必须基于卖家精灵返回的真实数据（搜索量、购买量、相关度、PPC竞价），绝不凭经验猜测。

---

## 核心规则

### 字符限制
- Title ≤ 75 字符（含空格、标点、数字，逐字符计数）
- Item Highlights ≤ 125 字符
- 每个版本写完后必须立即验证字符数，超限则精简
- 标题中不附带字符数标注（如"(68/75)"），保持纯净标题文本

### 标题结构
```
Brand + Core Keyword + Specs + Quantity/Size + Core Selling Point
```

### 禁止事项
- 禁止营销词：Best, Premium, Amazing, Top Quality, Superior, Professional Grade, High Quality, Perfect for 等
- 不堆砌关键词，不重复词根
- 不为压缩字符而删除核心流量词
- 保持美国本土英语自然表达

### 产品规格准确性（最高优先级）

> **规格信息的优先级高于关键词——宁可少放一个关键词，也不能规格失实。**

- **单规格产品**（如单尺寸卷装）：必须标注具体尺寸+长度（如 "1/8 Inch 10Ft"），**绝不能**写成 "7 Sizes" 等多规格表述，否则构成误导
- **多规格套装**（如多尺寸Kit）：必须同时标注规格数量+尺寸范围（如 "7 Sizes 3/32\"-3/4\""），不能只写 "7 Sizes" 而省略范围
- **多AWG/多规格参数产品**（如铜鼻套装含 AWG 8 6 4 2）：必须完整标注所有规格，不能只写第一个
- **产品形态区分**：卷装(Roll)、盒装套装(Kit)、混装采样包(Sampler) 是完全不同的产品形态，标题结构不同，必须准确分类
- **交叉验证**：从品名字段解析产品属性时，务必与原标题交叉验证，确保规格数据一致

---

## 执行流程

### Step 1: 加载MCP工具

并行发起ToolSearch加载所需工具schema:

**卖家精灵工具:**
```
select:mcp__sellersprite-mcp__traffic_keyword,mcp__sellersprite-mcp__keyword_miner,mcp__sellersprite-mcp__traffic_keyword_stat,mcp__sellersprite-mcp__keyword_research_trends
```

**飞书工具（如需读写飞书表格）:**
```
select:mcp__feishu-user-plugin__read_doc_markdown,mcp__feishu-user-plugin__manage_bitable_record
```

> **飞书API备选方案**：如果飞书MCP插件报错（如 `Cannot destructure property 'tenant_access_token'`），可绕过MCP，通过 Node.js `fetch()` 直接调用飞书 Open API：
> 1. 从 `~/.feishu-user-plugin/credentials.json` 读取 `app_id` 和 `app_secret`
> 2. POST `https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal` 获取 token
> 3. 使用 bitable REST API 进行读写（注意中文字段名必须用 Node.js fetch 而非 curl，避免编码损坏）

### Step 2: 读取输入

**输入来源（按优先级）：**
1. 用户指定的飞书多维表格URL → 通过飞书API读取ASIN和当前标题
2. 用户在对话中直接提供ASIN和/或当前标题
3. 卖家精灵反查获取当前标题（如用户只提供ASIN）

**批量处理时**：先拉取全部记录，按品类分组处理，同品类产品共享关键词数据以节省API调用。

### Step 3: 关键词数据采集

对每个品类（非每个ASIN），**并行**调用以下工具：

**3.1 流量词反查** — `traffic_keyword`

选每个品类的代表性ASIN（销量最好的1-2个），获取实际流量关键词。

```json
{
  "request": {
    "marketplace": "US",
    "asin": "B0XXXXXXX",
    "size": 20,
    "page": 1,
    "order": {"field": "trafficPercentage", "desc": true}
  }
}
```

提取字段: keyword, searches, rankPosition, trafficPercentage, purchases, purchaseRate

**3.2 流量词统计** — `traffic_keyword_stat`

获取流量结构概览（自然词数 vs 广告词数），判断流量健康度。

```json
{
  "marketplace": "US",
  "asin": "B0XXXXXXX"
}
```

**3.3 关键词深度数据** — `keyword_miner`

对从3.1提取的核心词（Top5-10），批量查询竞争数据。

```json
{
  "request": {
    "marketplace": "US",
    "keywordList": ["核心词1", "核心词2", "核心词3"],
    "size": 20,
    "order": {"field": "searches", "desc": true}
  }
}
```

提取字段: keyword, searches, purchases, purchaseRate, bid, relevancy, titleDensity, products, monopolyClickRate, spr

**3.4 关键词趋势** — `keyword_research_trends`

对A级候选词查看趋势，确认是上升词还是衰退词。

```json
{
  "marketplace": "US",
  "keyword": "关键词"
}
```

### Step 4: 关键词分层

基于Step 3的数据，将所有关键词分为三级：

#### A级 → 标题必留

满足以下**任一**条件：
- 月搜索量 ≥ 5,000
- 流量占比排名 Top 5
- 核心产品品类词（如 "heat shrink tubing"、"wire ferrules"）
- 购买率 ≥ 行业均值 且 搜索量 ≥ 2,000
- 趋势上升 + 搜索量 ≥ 3,000

#### B级 → Item Highlights

满足：
- 搜索量 1,000 - 5,000
- 长尾场景词（如 "for automotive wiring"）
- 属性词（如 "waterproof", "marine grade", "adhesive lined"）
- 相关度高但标题放不下的高转化修饰词

#### C级 → Search Terms 或删除

满足：
- 搜索量 < 1,000
- 与A级词存在词根重复
- 相关度 < 0.3
- 无明显购买量的展示词
- 极泛词（如 "terminals" 7万搜索但购买率<1%）

### Step 5: 标题重构

基于A级关键词，生成 **2个版本**，每个版本严格 ≤ 75 字符：

**Version A — CTR优先（点击率优化）**
- 把最吸引眼球的卖点/规格前置（数量、尺寸等具体数字靠前）
- 适合成熟市场、需要在搜索结果中脱颖而出的产品
- 示例：`haisstronica 600PCS 4:1 Heat Shrink Tubing Kit, 7 Sizes 3/32"-3/4", Black`

**Version B — SEO优先（自然流量优化）**
- 核心品类关键词紧跟品牌名，最大化A9搜索权重
- 覆盖更多A级词根
- 适合新品期、需要快速获取自然流量
- 示例：`haisstronica 4:1 Heat Shrink Tubing Kit, 600PCS 7 Sizes 3/32"-3/4", Black`

**不同产品形态的标题模板：**

| 形态 | CTR模板 | SEO模板 |
|------|---------|---------|
| 多规格套装(Kit) | Brand QTY Ratio Core Keyword Kit, Sizes Range, Color | Brand Ratio Core Keyword Kit, QTY Sizes Range, Color |
| 单规格卷装(Roll) | Brand Ratio Core Keyword, Size Length, Color | Brand Ratio Core Keyword, Size Length, Color |
| 混装采样包(Sampler) | Brand Ratio Core Keyword Kit, Sizes Range Length, Color | Brand Ratio Core Keyword Kit, Sizes Range, Color |
| 工具套装(Tool Kit) | Brand Tool Kit, QTY + Components | Brand Tool Kit with Components, QTY |

### Step 6: 生成 Item Highlights

要求（≤ 125 字符）：
- 承接标题中放不下的B级关键词（如 adhesive lined、marine grade）
- 体现: 材质 + 应用场景 + 兼容性 + 核心卖点
- 自然语言表达，不堆砌
- 为标题做补充而非重复

### Step 7: 输出

#### 7.1 对话内输出格式

对每个ASIN（或每个品类），输出以下结构：

---

**原标题**（XX字符）
原标题文本

**关键词分析**

| 级别 | 关键词 | 月搜索量 | 购买率 | PPC竞价 | 流量占比 | 决策 |
|------|--------|---------|--------|---------|---------|------|
| A | xxx | xxx | xxx | xxx | xxx | 标题保留 |
| B | xxx | xxx | xxx | xxx | — | 转Highlights |
| C | xxx | xxx | xxx | xxx | — | Search Terms |

**Version A（CTR优先）** — XX/75字符
`标题文本`

**Version B（SEO优先）** — XX/75字符
`标题文本`

**Item Highlights** — XX/125字符
`内容文本`

**Search Terms 建议**
长尾词列表

**优化说明**
- 【保留】xxx（原因+数据）
- 【删除】xxx（原因+数据）
- 【转移至Highlights】xxx（原因+数据）
- 【推荐版本】Version X（原因）

---

#### 7.2 飞书表格写入

将结果写入飞书多维表格对应行，字段映射：

| 字段名 | 内容 |
|--------|------|
| CTR标题 | Version A 纯标题文本（不带字符数） |
| SEO标题 | Version B 纯标题文本（不带字符数） |
| Item Highlights | Highlights内容（不带字符数） |
| Search Terms | 长尾词列表 |
| 关键词分层 | A/B/C级词摘要+搜索量 |
| 推荐版本 | B(SEO优先) 等 |
| 优化说明 | 保留/删除/转移理由 |

---

## 注意事项

### 批量处理优化
- 同品类产品共享关键词数据，每个品类只需调用1-2次卖家精灵API
- 按品类分组生成标题模板，再根据每个SKU的具体规格填充
- 先生成全部结果，验证无超限后一次性批量写入

### 飞书API注意
- `tenant_access_token` 有效期约2小时，长时间任务需刷新
- 批量写入使用 `batch_update` 接口，每批最多500条
- 中文字段名通过 Node.js `fetch()` 写入，**不要用 Bash curl**（会导致UTF-8编码损坏）
- 创建新字段同样必须用 Node.js，避免字段名乱码

### 常见错误预防
- 截断标题时不能在单词中间截断（如 "Heat Shri" 是错误的）
- 超75字符时优先删除低优先级修饰词，而非截断
- 不同品类不能混用关键词（如热缩管的关键词不能用在铜鼻产品上）

---

## 使用示例

```
帮我优化这个ASIN的标题: B0FJFVG31G
```

```
优化以下标题，符合75字符新规:
ASIN: B0GJS4JDYX
当前标题: Screwish Heat Shrink Tubing Kit - 850pcs Electrical Wire Shrink Wrap Tubing with Adhesive Lined for Automotive Marine
```

```
在这个飞书多维表格里批量优化标题:
https://xa0j7ax4q5v.feishu.cn/base/xxxxx?table=tblxxxxx
```

```
/amz-title-optimize B0CQJZCC9T, B0DN1676NW
```

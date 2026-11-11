---
name: amazon-listing-generator
description: >
  TRIGGER when the user wants to generate a complete Amazon listing package from a keyword,
  keyword + attributes, or ASIN. Also trigger when the user talks about 一键生成Listing,
  关键词出全案, 亚马逊全案生成, 产品锚点卡, 产品簇分析, 市场结构分析, 上架策略蓝图.
  Phase 1: Market analysis, product cluster identification, anchor card generation.
  Phase 2: Competitor tiering, parameter matrix, selling point ranking, differentiation
  strategy, buyer decision path, keyword layering, Listing information allocator with
  Title↔Item Highlights validation (≤75/≤125 new rules), Stage 3 Generation Contract.
  Phase 2.5: Review Deep — full Review text analysis with time-decay weighting,
  buyer language extraction (raw/safe dual-layer), 6-field signal quality scoring,
  pending pool state flow (pending→buyer_validated/still_pending/risk_detected),
  Review Delta Contract with JSON Patch operations (replace/append/remove) driving
  Stage 3 local re-generation with delta-aware validation.
  Phase 3: Seven-module generation engine — Title, Item Highlights, Bullet Points,
  Image Scripts, A+ Content, Product Description (HTML+Plain Text), Backend Search Terms.
  Reads Contract + routing_table, fills slots, runs 10-item cross-module validation,
  compresses over-char content, re-validates, outputs complete listing package.
  Phase 4: Image/A+ deep analysis, visual optimization, opportunity gap filling.
  Rule baseline date: July 27, 2026.
---

# Amazon Listing Generator

## 五阶段总览

| 阶段 | 名称 | 核心任务 |
|:--:|------|---------|
| 1 | 市场结构识别与产品锚定 | 确定产品是谁、属于哪个产品簇、竞品候选池是什么 |
| 2 | 竞品定级与上架策略蓝图 | P0/P1/P2/排除定级、参数对比、卖点排序、差异化定位、买家决策路径、关键词分层、信息分配器、Stage 3 Contract |
| 2.5 | Review Deep 增强层 | 用全量 Review 补充买家心智，生成 Review Delta Contract，驱动阶段3 局部重生成 |
| 3 | Contract 驱动的上架物料生成 | 不再分析，只按 Contract 生成 Title、Item Highlights、Bullets、Image Scripts、A+、Description、Backend Search Terms、校验报告 |
| 4 | 视觉差异化增强层 | 基于 P0 竞品图片/A+ 实际视觉产出，生成 Visual Delta Contract，增强图片脚本和 A+ 视觉执行方向，补全锚点卡 ⑧ 机会缺口 |

---

# 阶段1：市场分析与产品锚定

## 概述

从用户输入（关键词 / 关键词+属性 / ASIN）出发，通过四层数据采集和 AI 分析，输出六件交付物，最终锁定产品锚点卡和候选竞品池，为阶段2的 Listing 全案生成提供唯一的事实基础。

**阶段1 不做**：
- 不生成正式竞品差异声明
- 不生成完整 Review 买家心智
- 不生成最终图片优化方案
- 不生成最终 Listing 文案
- 不把 AI 推测当成已确认参数

---

## 一、输入层：三种模式

| 模式 | 输入类型 | 示例 | 适用场景 |
|------|---------|------|---------|
| A — 市场研究 | 纯关键词 | `yoga mat` | 还没有明确产品，先研究市场 |
| B — 精准定位 | 关键词 + 属性限定 | `yoga mat, natural rubber, 8mm` | 已有产品方向，聚焦子市场 |
| C — 反向锚定 | ASIN | `B0XXXXX` | 已有产品，需要定位竞争簇 |

### 模式路由

```
用户输入
    ↓
解析输入类型：
  - 包含 "B0" + 10位字符 → 模式 C
  - 包含逗号分隔的属性限定 → 模式 B
  - 纯文本关键词 → 模式 A
```

---

## 二、数据采集层：四层架构

### 第一层：搜索页 × 48-60（浏览器扩展，秒级）

抓取字段：
- 关键词 / 排名 / 是否 Sponsored / ASIN / 标题
- 主图 / 价格 / Rating / Review Count / Coupon
- 类目 / 是否 Prime / 搜索页位置

作用：识别搜索意图、初筛产品类型、价格带、Review Count、Rating、广告/自然位分布。

### 第二层：详情页 × 15-30（浏览器扩展，分钟级）

先根据第一层数据做初筛（标题/主图/价格/类目），剔除明显无关品，再打开详情页。

抓取字段：
- 标题 / 五点 / Product Details / Technical Details
- A+ 文案 / 变体信息 / 图片 URL 列表（规格表由 Codex OCR 识别）
- Best Sellers Rank / 价格 / Coupon
- Package Quantity / Material / Size / Color / Compatibility

作用：提取硬参数、标题、五点、Product Details、图片 URL、A+、变体信息。图片中的规格表由阶段1 Visual Lite 的 Codex OCR 步骤处理。

### 第 2.5 层：Review Lite × 15-30（低额外成本，页面可见数据优先）

抓取字段：
- Customers say AI 摘要
- Review 关键词云（"Read reviews that mention"）
- 评分分布（5/4/3/2/1 星比例）
- 默认展示的前 8-10 条 Review
- 差评区（"Critical reviews"筛选）

**Review Lite 的能力边界**：

| 可以 | 不可以 |
|------|--------|
| 判断产品实际被买家怎么用 | 高频痛点排序 |
| 判断与标题/簇定位是否一致 | 买家决策模型 |
| 发现明显差评风险信号 | 正式机会缺口 |
| 发现参数误导信号 | 差评根因结论 |
| 辅助核心竞品池筛选 | — |

Review Lite 不生成正式买家心智，只用于辅助产品簇判断和竞品筛选。

### 第三层：Review 深度采集 × 5-10（第三方爬虫 → CSV → 项目文件夹）

只对最终筛选出的核心 5-10 个竞品做。

数据链路：
```
第三方爬虫 → 用户导出 CSV → 放进项目文件夹 → Skill 自动读取
```

CSV 内容：全量 Review 原文（含时间/评分/Verified/标题/正文/Helpful/回复）。

---

## 三、Visual Lite

| 层级 | 对象 | 目的 | 输出字段 |
|------|------|------|---------|
| 搜索页 | Top 48-60 主图 | 判断产品类型、形态、套装/单品、无关品剔除 | visual_product_type / form_factor / kit_or_single / cluster_hint |
| 详情页 | 候选竞品主图 + 规格图 | 补充参数、识别套装结构、发现图文不一致 | visible_specs / visual_mismatch_flag |

**核心约束**：阶段1 视觉分析只服务于产品识别、分簇和剔除，**不做图片优劣评价**。

### 图片规格表 OCR（Codex 视觉能力）

竞品经常把核心参数做成图片——对比表 PNG、尺寸示意图、材质分层图、包装清单 Infographic。这些信息不在 HTML 文本里，但 Codex 可以直接从 `image_urls[]` 读取。

**方法：**
1. 对每个竞品，遍历 `detail_pages[].image_urls[]`
2. 筛选可能包含规格表的图片——通常这些图片有文字密集区域、表格线、标注箭头、尺寸数字
3. 用 Codex 视觉能力逐图识别文字内容
4. 提取的参数写入 `visible_specs`，与 `product_details` 交叉验证

**提取目标：**

| 图片类型 | 识别特征 | 提取内容 |
|---------|---------|---------|
| 参数对比表 | 表格线、多列数值 | 尺寸/厚度/材质/重量/承重等数值 |
| 尺寸示意图 | 箭头标注、inch/cm | 长×宽×高、部件尺寸 |
| 材质分层图 | 多层颜色、标注线 | 材质结构、层数、表面处理 |
| 包装清单图 | 物品平铺+标注 | 套装内容、配件数量 |
| 兼容性图表 | 对勾/叉号矩阵 | 适配型号、不适用场景 |

**输出格式：**

```
visible_specs: {
  source_image_index: 3,           // image_urls[3]
  image_type: "dimension_diagram",
  extracted_params: {
    "Length": "72 inches",
    "Width": "24 inches", 
    "Thickness": "8mm (0.31 inch)"
  },
  confidence: "high",              // high | medium | low
  conflicts_with_product_details: false  // 与 Product Details 表格是否矛盾
}
```

**交叉验证规则：**

| 场景 | 处理 |
|------|------|
| 图片参数与 Product Details 一致 | 置信度升级，标记 `high` |
| 图片参数补充了 Product Details 没有的信息 | 采用，标记 `medium`，来源标注 `[图片OCR]` |
| 图片参数与 Product Details 矛盾 | 标记 `visual_mismatch_flag`，以 Product Details 为准，图片参数记录为待验证 |
| 图片模糊/无法识别 | 标记 `low`，不进入已确认参数 |

**不浪费 token 的策略：**
- 先看 `image_urls[0]`（主图）和最后几张（通常规格图在末尾），这些最可能有规格信息
- 明显是纯场景照/ lifestyle 图的跳过（没有文字密集区）
- 如果一个竞品的前 3 张图都没规格表，后续同类产品只抽样检查 1-2 张

---

## 四、竞品筛选

### 筛选逻辑：五维判断

不只看关键词是否匹配，而是判断产品是否属于同一个"产品簇"：

| 维度 | 内容 |
|------|------|
| 产品类型 | 是不是同一种东西 |
| 使用目的 | 解决同一个需求吗 |
| 硬参数 | 规格是否在同一区间 |
| 场景 | 同一个使用情境吗 |
| 价格/套装 | 同一个竞争段位吗 |

### 数量规则

| 来源 | 抓取量 | 筛选后保留 |
|------|--------|-----------|
| 核心词（模式 A） | 48-60 | 10-30 |
| 精准词（模式 B） | 24-36 | 8-15 |
| ASIN 反向（模式 C） | 30-40 | 8-15 |

---

## 五、搜索意图判断

### Step 1：意图纯度

| 条件 | 判定 |
|------|------|
| Top10 主流类型 ≥ 70% 且 Top20 ≥ 60% | **搜索意图明确** |
| Top10 在 50%-69% 或 Top20 在 45%-59% | **搜索意图半明确** |
| Top10 < 50% 且 Top20 无单一类型 > 45% | **搜索意图混合** |
| Top20 出现 ≥ 4 个互不替代的产品类型 | **关键词过泛**（额外标记） |

### Step 2：广告信号

| 条件 | 判定 |
|------|------|
| Sponsored 占 Top20 ≥ 30% | **商业竞争强** |
| Sponsored 与 Organic 主流类型一致率 ≥ 70% | **广告意图一致** |
| Organic 结果集中 且 Sponsored 结果分散 | **自然意图明确，广告扰乱** |

### Step 3：市场结构

| 条件 | 判定 |
|------|------|
| 主流类型 ≥ 70% 且差异集中在 1-3 个参数 | **高同质化市场** |
| 主流类型 ≥ 60% 且存在 ≥ 3 个稳定子簇 | **意图明确但子簇多元** |

### Search Intent Score（加权总分：0-100）

| 子模块 | 权重 |
|--------|:--:|
| 主流产品类型占比 | 35% |
| Organic 一致性 | 25% |
| 产品簇清晰度 | 20% |
| Sponsored 一致性 | 10% |
| 参数/用途同质化 | 10% |

| 分数 | 结论 | 路由 |
|------|------|------|
| 80-100 | 意图明确 | 模式 A 完整流程 |
| 65-79 | 意图较明确 | 模式 A，簇识别可简化 |
| 50-64 | 意图混合 | 建议模式 B，提示加属性限定 |
| 35-49 | 意图较泛 | 模式 B，或提示换关键词 |
| <35 | 意图不清晰 | 不推荐直接竞品分析，建议重新输入 |

九条规则用于解释原因，总分用于路由。

---

## 六、关键词分类 → 模式路由

| 类型 | 特征 | 策略 |
|------|------|------|
| 主力战场词 | 意图明确 + 子簇分化 + 高竞争 | 模式 A 全量 |
| 精准品类词 | 意图明确 + 同质化 | 模式 A 简化 |
| 长尾细分词 | 意图明确 + 占比集中 + 低竞争 | 直接属性提取 |
| 模糊杂烩词 | 意图分散 + 无主导类型 | 建议模式 B |

---

## 七、属性提取与归一化

### 原则

1. 硬参数优先 Product Details 表格，其次标题/五点/图片/A+
2. AI 只做提取和归一化，不做无来源推断
3. AI 推测值不得进入"已确认硬参数"，只能进入"待验证参数"
4. 每个参数必须标注是否参与竞品匹配
5. 描述性参数和竞争边界参数必须分开

### 流程

```
竞品数据（10-30 个产品 × 多数据源）
    ↓
第一步：提取（Extract）—— 只提取属性，不判断
    ↓
第二步：判断（Discriminate）—— 哪些属性真正能区分市场
    ↓
第三步：分簇
    ↓
输出：差异轴 + 品类基线 + 产品簇结构
```

### 模式 B 的搜索词展开

解析属性约束 → 展开为多组精准搜索词：

```
输入："yoga mat, natural rubber, extra thick, 8mm"
  →
  品类锚：yoga mat
  属性约束：{材质: natural rubber, 厚度: extra thick / 8mm}
  →
  展开搜索词：
    "natural rubber yoga mat"
    "8mm yoga mat"
    "extra thick yoga mat"
    "premium non-slip yoga mat"
```

每组词各抓 Top 8-12，合计 24-36。

### 模式 C 的 ASIN 锚定

```
输入 ASIN
    ↓
读取详情页 → 提取产品类型 / 硬参数 / 卖点 / 价格 / 类目
    ↓
反向生成核心关键词
    ↓
用关键词搜索 → 找到与 ASIN 最接近的竞品簇
    ↓
输出：ASIN 竞争定位 + "它应该和谁比"
```

模式 C 回答：
- 它应该和谁比？
- 它属于哪个搜索意图？
- 它在哪些关键词下有竞争资格？
- 它的直接竞品是谁？
- 它是主流款、细分款，还是偏离搜索意图的款？

---

## 八、差异轴发现

**核心原则**：预设"发现差异轴的方法"，不预设"具体差异轴"。差异轴由 AI 从数据中发现，但要有规则约束。

### 第一层：硬参数自然分布（从 Product Details 来）

| 规则 | 内容 |
|------|------|
| 1.1 | 参数在竞品间存在 ≥ 3 种不同值，且覆盖 ≥ 30% 竞品 → **候选差异轴** |
| 1.2 | 参数值方差极大但覆盖度 < 20% → **细分差异轴**，非主流轴 |
| 1.3 | 参数所有竞品值完全一致 → **品类基线**，非差异轴（但仍记录为买家先验认知） |

### 第二层：价格关联验证

| 规则 | 内容 |
|------|------|
| 2.1 | 候选差异轴取值段与价格正相关显著 → **价值差异轴**（买家愿意付费） |
| 2.2 | 无关 → **偏好差异轴**（不同喜好，无高下之分） |

价格本身永远是一个差异轴。

### 第三层：Review 语义验证

| 规则 | 内容 |
|------|------|
| 3.1 | 候选差异轴在 Review 中提及率 ≥ 15% → **显性差异轴**（买家主动比较） |
| 3.2 | Review 中几乎无人提 → **隐性差异轴**（品类基线，可用于A+但非五点主方向） |
| 3.3 | 差评中高频出现 → **机会差异轴**（品类普痛，解决掉就是优势） |

### 第四层：协同信号补全

| 规则 | 内容 |
|------|------|
| 4.1 | FBT/Also Bought 高频共购某类配件 → 存在"套装 vs 单品"差异轴 |
| 4.2 | Variation Theme 一致性 → 品类的天然差异轴 |

### 差异轴保留标准（五条）

一个差异轴要被保留进核心轴，至少满足：

1. **覆盖率高** — 多数竞品都提到了这个属性
2. **分布有差异** — 不是所有产品都一样
3. **影响购买决策** — 买家会因为这个维度做选择
4. **能解释价格/排名差异** — 不同参数对应不同价格带或销量表现
5. **对我们有运营意义** — 能指导标题、五点、广告、图片、选品

### 提示词七条纪律

AI 提取差异轴时必须遵守：

1. 不要套用固定模板
2. 只能基于已有竞品数据提取差异轴
3. 差异轴必须有证据来源
4. 差异轴必须能解释产品差异
5. 差异轴必须对买家决策有意义
6. 最终产品簇控制在 3-8 个
7. 小样本簇要标记为 niche，而不是强行作为主流市场

---

## 九、产品簇识别

### 分簇约束

| 情况 | 处理方式 |
|------|---------|
| 只有 1-2 个 ASIN 的小簇 | 标记为 niche，不作为主簇 |
| 占比 < 5-8% | 一般并入相近簇 |
| 能明显影响购买决策的小簇 | 即使数量少，也可保留为机会簇 |
| 默认簇数量 | 3-8 个 |
| > 10 个簇 | 说明切得太碎，需要合并 |
| < 3 个簇 | 说明差异轴不够，需要重新提取 |

### 产品簇表格：阶段1 主界面

阶段1 最重要的输出，承担三个任务：
1. 让用户理解市场结构
2. 让用户选择自己的产品归属
3. 作为后续锚点卡生成依据

| 簇 ID | 产品簇 | 核心差异轴 | 占比 | 代表 ASIN | 价格带 | Review Count 中位数 | 与输入相关性 | 建议动作 |
|:-----:|--------|-----------|:----:|-----------|--------|:-------------------:|:-----------:|:--------:|
| A | Extra Thick Yoga Mat | 厚度 / 护膝 / 家用 | 28% | ASIN1/2/3 | Mid | 2400 | 高 | 可锁定 |
| B | Natural Rubber Yoga Mat | 材质 / 防滑 / 高价 | 22% | ASIN4/5/6 | High | 1800 | 中高 | 可锁定 |
| C | Travel Yoga Mat | 轻薄 / 折叠 / 便携 | 14% | ASIN7/8 | Mid | 900 | 中 | 弱相关 |
| D | Gym Floor Mat | 大尺寸 / 地垫 | 8% | ASIN9 | Mid | 600 | 低 | 排除 |

---

## 十、用户锚定交互

### 交互流程

```
产品簇表格（含簇 ID / 建议动作）
    ↓
用户：回复"锁定 A" / "锁定 B" / "C，但厚度是 10mm"
    ↓
系统生成 → 基础锚点卡
    ↓
用户确认或再修正
    ↓
竞品筛选规则生成 → 候选竞品池分级
```

### 交互规则

- 表格每行有簇 ID，用户可通过按钮/编号/自然语言锁定
- 用户可追加修正（"C，但厚度是10mm"）
- 如果用户选的簇与硬参数矛盾，系统必须回显冲突，不得自动覆盖用户选择
- 用户不确认时，允许暂停、换词、换模式

---

## 十一、产品锚点卡

锚点卡分九模块、四段渐进填充。**锚点卡锁产品，不锁策略。**

### 锚点卡结构

#### ① 产品身份【必填】

- 产品名称
- 精确变体形态
- 类目路径
- 所属产品簇
- 变体结构（颜色/尺寸/套装）

#### ② 已确认硬参数【必填】

每个参数带字段级来源标注：

| 参数名 | 参数值 | 来源 | 可信度 | 是否参与竞品匹配 |
|--------|--------|------|--------|:----------------:|
| 材质 | Natural Rubber | ASIN1 Product Details / ASIN3 标题 | 高（多源一致） | 是 |
| 厚度 | 8mm | ASIN1/2/5 Product Details | 高 | 是 |

**来源格式**：`[竞品Product Details提取]` / `[用户提供]`

#### ③ 待验证参数【可选】

| 参数名 | AI推测值 | 推测依据 | 需要用户确认 |
|--------|---------|---------|:-----------:|
| 表面纹理 | Closed-cell | 同类橡胶垫通用工艺 | 是 |

**AI 推测值不得进入已确认硬参数，只能进入待验证参数。**

#### ④ 差异化定位【半确认】

- 核心卖点（1 个）
- 支撑卖点（3-4 个）
- 差异轴位置
- vs 竞品差异声明：**阶段2 后生成**
- 锚定阶段只生成差异化假设，不生成为正式差异声明

#### ⑤ 目标用户与场景【建议必填】

- 用户画像（一句话）
- 主使用场景
- 次使用场景
- 购买动机
- **排除场景（必填）** — 产品不适合什么场景

#### ⑥ 竞争边界【阶段2 输入】

- 直接竞品规则
- 弱竞品规则
- 排除产品类型
- 价格带定位
- 品牌调性

锚定后由系统生成，用户可调整。

#### ⑦ 买家心智【阶段3 后填充】

- 购买前关注问题
- 常见担忧
- 差评根因
- 决策触发词
- 买家语言

数据来源：第三层 Review 深度采集。

#### ⑧ 机会缺口【阶段3/4 后填充】

- 可攻克痛点
- 未回答问题
- 文案缺失信息
- 配件/捆绑机会

#### ⑨ 品牌角度【用户可选补充，任意时间】

- 品牌故事角度
- 品牌调性约束
- 禁用词
- 视觉/内容风格

### 锚点卡填充时序

```
阶段1 锚定时
  ├─ ① 产品身份        [必填，数据源：详情页 + 用户确认]
  ├─ ② 已确认硬参数     [必填，数据源：Product Details]
  └─ ③ 待验证参数      [可选，数据源：AI推测]

    ↓ 用户确认 Core

阶段1 锚定后（竞品分级完成）
  ├─ ④ 差异化定位      [半确认，差异化假设]
  ├─ ⑤ 目标用户与场景   [建议必填，数据源：详情页 + Review Lite]
  └─ ⑥ 竞争边界        [阶段2输入，系统生成]

    ↓ 进入阶段2 前

阶段2 Listing对比后
  └─ ④ vs竞品差异声明  [正式生成]

    ↓

阶段3 Review深度后
  └─ ⑦ 买家心智        [数据源：全量Review]

    ↓

阶段4 图片/A+分析后
  └─ ⑧ 机会缺口

    ↓ 任意时间
  └─ ⑨ 品牌角度        [用户可选]
```

### 锚点卡七条规则

1. 所有硬参数必须有字段级来源标注
2. AI 推测值不得进入"已确认硬参数"，只能进入"待验证参数"
3. 每个参数必须标注是否参与竞品匹配
4. 描述性参数和竞争边界参数必须分开
5. 排除场景必须作为锚点卡核心字段
6. "vs 竞品差异声明"不得在锚定阶段生成正式结论，只能生成差异化假设
7. 正式差异声明必须等核心竞品和 Review 分析完成后生成

---

## 十二、异常降级体系

### 异常表结构（十个字段）

| 字段 | 说明 |
|------|------|
| error_code | 异常代码 |
| layer | 发生在哪一层 |
| severity | L0 / L1 / L2 / L3 |
| trigger_condition | 触发条件 |
| user_message | 给用户看的解释 |
| fallback_action | 系统默认降级动作 |
| required_user_action | 是否需要用户确认 |
| confidence_impact | 对结论可信度的影响（%） |
| resume_point | 修复后从哪个阶段继续 |

### 异常场景总表

| 层级 | 异常 | error_code | 触发条件 | 等级 |
|------|------|-----------|---------|:--:|
| 采集 | 搜索结果极少 | LOW_SEARCH_RESULTS | < 10 个结果 | L1 |
| 采集 | 全部/大部分广告 | AD_DOMINATED | Top20 广告 ≥ 12 | L1/L2 |
| 采集 | 详情页被拦截 | DETAIL_PAGE_BLOCKED | 成功率 < 50% | L1/L2 |
| 采集 | 扩展失败 | EXTENSION_FAILED | 无数据返回 | L2/L3 |
| 分析 | 有效竞品 < 3 | INSUFFICIENT_COMPETITORS | 直接竞品不足 | L2 |
| 分析 | 不属于任何簇 | NO_CLUSTER_MATCH | 匹配度 < 50% | L2 |
| 分析 | 簇占比都 < 10% | NO_DOMINANT_CLUSTER | 无主流簇 | L2 |
| 分析 | 差异轴无法提取 | NO_DIFF_AXES | 数据不足或高度同质化 | L1/L2 |
| 数据源 | Review CSV 空 | REVIEW_CSV_EMPTY | 无内容 | L1 |
| 数据源 | Review 数量少 | REVIEW_SAMPLE_LOW | < 100 条 | L1 |
| 数据源 | CSV 字段不匹配 | CSV_FORMAT_ERROR | 缺必要字段 | L1/L3 |
| 交互 | 用户不确认 | USER_NOT_CONFIRMED | 锚点未锁定 | L2 |
| 交互 | 簇与参数矛盾 | CLUSTER_PARAM_CONFLICT | 关键字段冲突 | L2 |
| 交互 | ASIN 下架/变狗 | ASIN_UNAVAILABLE | 页面不可访问 | L1/L3 |

### 异常处理八条铁律

1. 采集失败时，不伪造数据，只降级分析范围
2. 搜索意图不足时，不强行输出确定结论
3. 有效竞品少于 3 个时，不生成正式竞品结论
4. Review 数据不足时，不输出频率型结论，只输出定性观察
5. AI 推测不得进入已确认硬参数
6. 用户锚点与数据冲突时，必须回显冲突，不得自动覆盖用户选择
7. ASIN 不可访问时，必须标记状态，不得用旧知识或猜测补全
8. 每次降级都要在报告中显示"置信度影响"

### 异常交互模板

每个异常必须给用户可执行选项，不只报错：

```
当前状态：发生了什么
    ↓
已找到/已确认：已有的信息量
    ↓
判断：可能原因
    ↓
可执行选项：A/B/C/D（每条都是用户可以直接做的选择）
```

示例 — 有效直接竞品不足：

```
当前异常：有效直接竞品不足

已找到：
- 直接竞品：2 个
- 弱竞品：6 个
- 排除产品：18 个

判断：
当前关键词可能不是该产品的核心搜索词，或者产品属于细分市场。

你可以选择：
A. 放宽竞品规则，加入弱竞品继续分析
B. 更换关键词重新采集
C. 提供你的产品 ASIN 作为锚点
D. 继续低样本分析，但结论会标记为低置信度
```

---

## 十三、阶段1 输出包：六件交付物

| # | 交付物 | 回答什么问题 | 用户用它做什么 |
|---|--------|------------|--------------|
| ① | 搜索意图判断 | 这个词值得做吗 | 决定继续还是换词 |
| ② | 搜索结果产品类型分布 | Amazon 认为这个词是什么 | 确认市场认知和自己理解是否一致 |
| ③ | 产品簇表格 | 市场上都有谁 | 选归属 |
| ④ | 候选竞品池 | 我的对手是谁 | 进入阶段2 |
| ⑤ | 基础锚点卡 | 我的产品是谁 | 锁定，作为全部后续阶段的锚 |
| ⑥ | 异常与置信度报告 | 哪些结论可以信 | 知道什么时候该自己介入 |

### 交付时序

```
阶段1 启动
    ↓
搜索意图判断 ① ← 第一层数据
    ↓
搜索结果产品类型分布 ② ← 第一层数据
    ↓
产品簇表格 ③ ← 第一层 + 第二层 + 第2.5层 + Visual Lite
    ↓ 用户锚定
基础锚点卡 ⑤ ← 用户确认 + 竞品数据
    ↓
候选竞品池 ④ ← 锚点卡 + 竞品筛选规则
    ↓
异常与置信度报告 ⑥ ← 全过程
    ↓
──────────── 阶段1 结束 ────────────
```

### 阶段1 终点定义

```
用户确认基础锚点卡
    ↓
系统生成阶段2 的竞品筛选规则
    ↓
输出候选竞品池（分级：直接/弱/排除）
    ↓
──────────── 阶段1 完成 ────────────
    ↓
阶段2 拿到：
  · 一份确认的基础锚点卡（① ② ③ ⑤ 模块）
  · 一份候选竞品池
  · 竞品筛选规则
```

---

## 关键约束

- 不凭空编造产品隐藏的信息：认证、材质、尺寸、测试结果
- AI 推测值必须标注 `[AI推测，请验证]`
- 不改动用户提供的产品定位和参数
- 不保证搜索排名、AI 推荐或销量提升
- 不声称亚马逊内部算法权重
- 所有降级分析必须显式标注置信度影响
- 区分观察到的事实与建议，使用卖家/运营者语言

---

---

# 阶段2：竞品定级与上架策略蓝图

## 概述

阶段2 不生成最终文案，只生成文案规则和策略蓝图。目标：把阶段1 的"产品锚点"转化成一套可执行的 Listing 生成规则。

```
阶段1：我是谁，属于哪个市场簇
    ↓
阶段2：我和谁比，赢在哪里，Listing 应该怎么表达
    ↓
阶段3：自动生成完整上架物料
```

**阶段2 不做**：不生成最终文案 / 不生成图片设计稿 / 不生成正式买家心智结论 / 不改变锚点卡已确认参数

**阶段2 输入**：基础锚点卡 + 产品簇表格 + 候选竞品池 + Review Lite + Visual Lite + 品牌约束 + rules.md

---

## 一、核心竞品定级表

### 两维评分

**Product Fit Score**（"像不像"，0-100）：产品类型一致 25 + 使用目的一致 20 + 关键硬参数接近 20 + 产品簇一致 15 + 价格带接近 10 + 视觉形态一致 5 + Review 场景一致 5

**Strategic Value Score**（"值不值得研究"，0-100）：卖点方向重叠度 25 + 搜索排名/曝光价值 20 + Listing 表达质量 15 + Review 样本价值 15 + 差异轴学习价值 15 + 价格策略参考价值 10

### 两维交叉 → 四级定级

```
              Strategic Value
              高              低
         ┌───────────┬───────────┐
   高    │   P0      │    P2     │
         │ 核心直接    │  失败样本   │
Product  │ 正面打     │  学他输    │
Fit      ├───────────┼───────────┤
   低    │   P1      │ Excluded  │
         │ 参考竞品    │  剔除     │
         │ 选着学     │  不分析    │
         └───────────┴───────────┘
```

### 固定阈值 + 动态补位

| 条件 | 定级 |
|------|------|
| Product Fit ≥ 80，Strategic Value ≥ 70，卖点方向重叠高 | P0 |
| Product Fit ≥ 65，Strategic Value ≥ 70，卖点方向不完全重叠 | P1 |
| Product Fit 40-64，或 Strategic Value 有局部价值但不适合深比 | P2 |
| Product Fit < 40，或产品类型/场景明显不符 | Excluded |

**三条强制否决**：产品类型不一致 → 不能 P0 / 使用目的不一致 → 不能 P0 / 硬参数明显冲突 → 最多 P1

**动态补位**：P0 目标 3-5 个（≤8），不足从 75-79 补 Borderline P0，仍不足不强行补齐。

### P0/P1/P2 准入与数量

| 等级 | 准入逻辑 | 数量 | 用途 |
|------|:--:|:--:|------|
| P0 | AND 七条全过 | 3-5（≤8） | 全模块深度对比 |
| P1 | OR 七条中一 | 3-5 | 选择性学习 |
| P2 | 失败样本 | 不限（只摘要） | 按失败类型归纳避坑 |
| Excluded | 类型不符 | 不限 | 记录排除原因 |

### 定级对后续模块的影响

| 模块 | P0 | P1 | P2 | 排除 |
|------|:--:|:--:|:--:|:--:|
| 参数对比 | 必须参与 | 可参与局部 | 不参与 | 不参与 |
| 卖点优先级 | 必须参考 | 参考差异方向 | 只避坑 | 不参与 |
| Title/Highlights | 必须影响 | 选择性影响 | 不影响 | 不影响 |
| 五点策略 | 必须针对 | 可借鉴表达 | 只避坑 | 不参与 |
| 图片结构 | 必须对比 | 借鉴优秀图 | 记录失败图 | 不参与 |
| Review Deep | 优先采集 | 可选 | 通常不采 | 不采 |
| 差异化声明 | 必须踩 | 不一定踩 | 不踩 | 不踩 |

---

## 二、参数对比矩阵

### 三矩阵体系

```
主矩阵：我们 vs P0 → 全参数深度对比 → 驱动卖点排序 + 差异化声明
参考矩阵：我们 vs P1 → 只比差异方向 → 找错位机会
失败/风险矩阵：P2 → 按失败类型归纳 → 避坑清单
```

### 进入矩阵的六类参数

| 类型 | 来源 |
|------|------|
| 买家决策参数 | Review Lite / Customers Say / 差评 |
| 差异轴参数 | 竞品数据分布 |
| 锚点核心参数 | 用户锚点卡 |
| 竞品高频卖点参数 | P0/P1 Listing |
| 合规/误用风险参数 | rules.md + Review |
| 信息分配关键参数 | 前五类交集 |

### 不进入矩阵的五类参数

品类基线 / 待验证（→风险矩阵）/ 内部工艺 / 低可信来源 / 无表达价值

### 对比结论（六种）：优势 / 持平 / 劣势 / 差异化 / 未确认 / 不适用

### direction_rule（七种）

| 方向 | 说明 |
|------|------|
| `higher_better` | 数值越高越好 |
| `lower_better` | 数值越低越好 |
| `range_better` | 在区间内最佳 |
| `match_better` | 精准适配 > 范围宽泛 |
| `positional` | 取决于定位 |
| `more_options_better` | 多选性更好但不核心 |
| `context_dependent` | 结合场景判断 |

### 买家在乎度分级（四档，Review Lite 阶段用分级不用频率）

**高** — Review Lite 明显出现 / P0 高频表达 / 搜索词直接包含
**中** — 竞品部分表达，买家可能关心但不是第一判断
**低** — 少量出现，不影响购买主判断
**未知** — 数据不足

### 综合评级 → 后续动作

| 综合评级 | 含义 | 动作 |
|---------|------|------|
| 核心卖点候选 | 优势 + 在乎度高 | 进入卖点排序 |
| 支撑卖点 | 优势 + 在乎度中 | 五点/图片/A+ |
| 品类必答 | 持平 + 在乎度高 | 必写，不包装成优势 |
| 差异化路径 | 方向不同有需求 | 定位/图片/A+ |
| 策略短板 | 劣势 + 在乎度中/高 | 转移战场或诚实处理 |
| 待验证机会 | 未确认 + 在乎度高 | 进验证清单 |
| 可忽略 | 在乎度低非核心 | 不占字符 |

---

## 三、卖点优先级

### 前置判断

```
持平 + 买家在乎度高 → 品类必答题 → 不进卖点排序 → 独立分配
优势/差异化 + 在乎度中/高 → 卖点候选池 → 进证据门禁 + 综合评分
劣势 + 在乎度高 → 策略短板 → "需策略处理"清单
```

### 证据门禁

| 位置 | 最低证据 |
|------|:--:|
| Title core_differentiator | ≥ 8 |
| Item Highlights / Bullet 主卖点 / 图片/A+ 强表达 | ≥ 6 |
| 规格区中性表达 | ≥ 4 |
| 待验证清单 | < 6 |

### 综合评分公式

```
卖点优先级得分 =
    买家决策权重                            × 0.40
  + (领先幅度 × 0.7 + 复制难度 × 0.3)       × 0.30
  + (短字符清晰度 × 0.4 + 买家理解度 × 0.4
     + 搜索表达价值 × 0.2)                  × 0.20
  + 证据强度                               × 0.10
```

**领先幅度**：10-独有 / 8-明显领先 / 6-小幅领先 / 4-微弱领先 / 2-持平 / 0-落后

**复制难度**：10-专利/独家 / 8-高门槛1年+ / 6-中等6-12月 / 4-少量3-6月 / 2-换供应商 / 0-竞品已在做

**短字符清晰度**：10-2-3词 / 8-4-5词 / 6-短句 / 4-多词组合 / 2-需上下文 / 0-说不清

**买家理解度**：10-秒懂 / 8-略有常识 / 6-品类常识 / 4-需专业背景 / 2-解释后仍不懂 / 0-完全不理解

**搜索表达价值**：10-高频搜索词 / 8-常见 / 6-长尾价值 / 4-很少搜 / 2-几乎无人 / 0-不具搜索意义

**证据强度**：10-多源+认证 / 8-多源一致 / 6-单一可靠来源 / 4-推断合理 / 2-仅AI推测 / 0-无来源

### 分数 → 模块分配

```
最高分 + 证据 ≥ 8 → Title core_differentiator 候选
其余 ≥ 8.0 → Item Highlights / Bullet 1 / 主图副标题候选
6.5-7.9 → Item Highlights 剩余 / Bullet 1-2 / 图 2-4
5.0-6.4 → Bullet 3-5 / 规格图 / A+
< 5.0 → 规格表/描述/后台或不写
```

### 信息类型的证据门槛

| 信息类型 | Title | Highlights/Bullet |
|---------|:--:|:--:|
| brand/category | 锚点确认 | 锚点确认 |
| hard_spec | ≥ 8（核心）| ≥ 6 |
| performance_claim | ≥ 8 | ≥ 8 或弱化 |
| certification | 必须有明确来源 | 必须有明确来源 |
| scenario_claim | ≥ 6 + 不违反反定位 | ≥ 6 |
| benefit_claim | ≥ 6 不绝对化 | ≥ 6 |
| AI 推测 | 禁止 | 禁止 |

---

## 四、差异化定位声明

### P0 竞品定位提取顺序

1. Title 前 75 字符 → 2. Item Highlights → 3. 主图视觉 → 4. Bullet 1 → 5. A+ 首屏 → 6. Review Lite 买家实际记住的点

### 战场轴与空白轴

**空白轴五道门槛**：P0 较少主打 + 买家有需求 + 我们有证据 + 能被短句讲清 + 不和排除场景冲突

### 四种策略（先过门槛，再算分）

| 策略 | 准入门槛 |
|------|---------|
| 正面超越 | 领先 ≥ 7，买家在乎 ≥ 7，证据 ≥ 6 |
| 维度重构 | 空白轴买家在乎 ≥ 6，我们优势 ≥ 6，竞品缺失 ≥ 6 |
| 场景独占 | 场景精准 ≥ 7，搜索价值 ≥ 5，不在排除场景 |
| 信任/清晰化 | 买家买错信号明显 + 竞品表达混乱 + 我们参数清楚 |

评分：通过门槛 → 各自公式计算 → 选最高分。接近时优先：正面超越 > 信任/清晰化 > 维度重构 > 场景独占。

### 内外双版本

**内部版**（给阶段3 指令）：`我们选择 [人群/场景] 作为主战场，用 [核心差异化] 对抗 P0 的 [主流定位]，同时避开 [不主打方向]。`

**外部版**（给阶段3 转写）：`Designed for [target user], this [category] combines [differentiator 1] with [differentiator 2] for [buying motivation].`

### 反定位（硬约束）

阶段3 生成禁区，每段文案过校验：

```
✗ 不主打最低价 / ✗ 不主打旅行便携 / ✗ 不主打医疗康复 / ✗ 不主打无认证的环保声明
```

### 输出结构（八项）

1. P0 竞品定位格局 / 2. 战场轴 / 3. 空白轴 / 4. 策略选择 / 5. 内部差异化声明 / 6. 外部安全表达方向 / 7. 反定位（3-5 个 + 原因）/ 8. 声明依据

---

## 五、买家决策路径

### 数据角色：P0 = 主路径 / P1 = 补充路径 / P2 = 失败信号只记录 / Q&A = 信息缺口信号

### 四类买家信号

| 类型 | 心理 | 动作 |
|------|------|------|
| Purchase Trigger | "这就是我要的" | 卖点排序 |
| Purchase Blocker | "万一…怎么办" | Bullet/图片/Q&A/A+ |
| Trust Signal | "可以信这家" | Highlights/认证/Bullet |
| Misuse Risk | "怕买错" | 排除场景/使用边界 |

### 三因子分层

**点击决策因子**（搜索页行为）→ 驱动 Title + 主图 + 价格
**购买决策因子**（详情页转化）→ 驱动五点 + 图片 + A+ + 描述
**犹豫/跳出因子**（最后一厘米）→ 驱动 Q&A + 差评回应 + 信息缺口

### 验证触点顺序

推定浏览顺序，每步带证据来源 + 置信度（高/中/低），不套固定模板。

### 输出结构（九项）

决策阶段图 / 点击前决策因子 / 下单前决策因子 / Purchase Trigger × 3-5 / Purchase Blocker × 3-5 / Trust Signal × 2-4 / Misuse Risk × 1-3 / 信息缺口 / **Downstream Action**（每条信号绑定后续模块）

---

## 六、关键词分层

### 四层分配

```
Title (75字符)      → 最高意图词 2-3 个 → "是什么、给谁用"
Item Highlights     → 标题之外的可搜索特性/优势短语 → "还有什么值得比较"
Bullet Points       → 场景词、细节参数 → "为什么选它"
Backend Search Terms → 同义词、变体、长尾词 → 250 字节补漏
```

**理念**：标题 = 是什么，亮点 = 有什么，五点 = 为什么。不跨模块重复。

### Search Terms 禁止池

竞品品牌词 / 无关品类词 / 促销词 / 主观最高级 / rules.md 禁用词 / 前端已完整覆盖短语 / 反定位场景词

---

## 七、Listing 信息分配器

### 信息单元标签集（17 标签）

| 标签 | 默认归属 | | 标签 | 默认归属 |
|------|---------|---|------|---------|
| `brand` | Title 必留 | | `compatibility` | Highlights/Bullet |
| `category` | Title 必留 | | `scenario` | Bullet/A+ |
| `compound_category` | Title 可留 | | `audience` | Bullet/A+ |
| `core_differentiator` | Title 优先 | | `package_contents` | Highlights/Image/Bullet |
| `critical_spec` | Title 优先 | | `benefit_claim` | Bullet/Image |
| `variant_spec` | Title优先；未进入Title且影响选择时可进Highlights | | `search_synonym` | Backend/Bullet |
| `material` | Highlights | | `risk_claim` | 待验证/不写 |
| `certification` | Highlights/Bullet | | `promo_or_subjective` | 删除 |
| `performance_metric` | Title/Highlights | | | |

Highlights 额外使用两层标签：事实类型为 `feature` / `benefit_led_feature` / `comparison_relevant_detail`；决策作用为 `selection_relevant` / `comparison_relevant` / `differentiating`。规格、数量、场景只是候选信息，不会自动获得 Highlights 准入资格。

规则：`type_tags` 可多个，`title_role` 只能一个。

### Title 结构

```
Required: Brand + Category/Compound Category
Selection fields: Critical Spec / Variant Spec / Core Differentiator，按品类与证据动态选择
优先级：先保证 Brand → Category/Compound Category；其余空间按买家选型重要性、证据强度、短字符清晰度与点击价值动态排序
```

广告位适配：前 50 字符含 Brand + Category/Differentiator。

### Title ↔ Item Highlights 校验器（十步）

Step 1-3：拆解 → 打标签 → 非核心移入候选池 / Step 4：补缺 / Step 5：≤75 校验 / Step 6：候选信息重新通过类型、事实来源、决策价值、流量资格、去重和短语格式校验 / Step 7：禁止重复 Title 的品牌、品类身份、数量、单位、范围、性别和核心规格信息单元 / Step 8：≤125、前75字符决策门禁与单位语义校验 / Step 9：输出最终版 / Step 10：终验

三原则：先候选再准入、不为了填满125字符硬塞、不做无增量重复。不得为了避重把精确规格改写成歧义短语。

### Item Highlights 写入

亮点 = Title 之外的可搜索特性、优势驱动特性和比较辅助短语，不是差异卖点专栏、第0条Bullet或标题溢出垃圾桶。竞品也具备但会直接影响买家选择的材质、适配、密封、食品接触、耐温、安装防错等品类关键属性仍可写，只是不得标为独有差异。默认至少增加2个买家决策信息单元；若只有1个高价值、强证据且需完整表达的短语，可保留单一亮点并记录例外原因。Title 已表达的信息单元不得展开后重复。

证据分工：产品方确认、规格/BOM/认证/测试、飞书、当前 Listing 或图片等可追溯来源决定产品事实能否写；Review/Q&A证明买家任务、约束、结果及排序价值；竞品 Listing/图片/Review证明相对覆盖和能否称为差异。产品事实不要求必须在评论中再次出现，评论未提及不等于本品不具备。事实状态使用 `confirmed` / `source_consistent` / `conditional_scope` / `conflicted`；来源必须可追溯、适用范围明确且无冲突，单一旧 Listing 或父体继承不得自动扩展到所有子体。

排序原则：买家决策价值决定主序，竞品差异只作为加权项，不拥有准入或第一位置的一票否决权。顺序为买家首要购买触发/失效恐惧 → 同等重要性下的客观差异 → 选型、安装防错与具体任务场景 → 流量补位。竞品也写到的品类关键卖点仍可进入 Highlights，但必须标记为 `selection_relevant` 或 `comparison_relevant`，不得冒充 `differentiating`。Highlights前75字符至少承载一个高决策价值短语，不能只有流量词；存在尚未写入的更高价值短语时，流量词不得提前。

证据回退链：Review独立支持充分时使用 `review_sufficient`；评论不足时依次参考 Q&A、竞品评论/Listing共识、产品规格与本品Listing。只有本品Listing时可确认候选事实和卖家当前主张，但不得直接声称“买家最在意”，标记 `listing_only` 并降低决策证据权重。Buyer Signal 应优先提供 `related_info_unit_ids`、独立review数、加权支持数、近期支持数和ASIN覆盖；自然语言模糊匹配只作为回退。

差异卖点词、具体场景词和价值/利益词必须通过美国市场语言门禁：短语需可追溯到美国 Review、Q&A、美国站本品/竞品 Listing、图片文字或行业惯用技术表达。只允许单复数、大小写、连字符、删除填充词及不增加新含义的任务短语压缩；禁止把不同来源词根拼成新的营销短语。每条输出 `phrase_source`、`source_text`、`normalization_type` 和 `us_expression_status`。

流量词必须是 SellerSprite 确认的目标 ASIN 流量来源，标记 `target_asin_exact`；或是 SellerSprite 确认的同父体核心流量来源，经目标子体的端子类型、颜色、数量、尺寸、公母、线规和功能重新匹配后标记 `parent_shared_revalidated`。两者都必须有有效 ABA 排名。广告成交词、普通搜索词或竞品用语只作语言/方向参考，不能自动称为流量词。倒装、电报式或不适合前台阅读的查询不得自行改写进 Highlights；转入 Search Terms，或由 Bullet/Description 使用有来源的自然表达承接。流量词仍必须通过 Title-owned information 去重，不能因为有流量而重复 Title 的品类身份、数量、单位、范围、性别或核心规格；共享普通语法词允许，同一品类词根只有在短语新增客观决策信息时允许。

场景必须尽量压缩为“对象+任务”或“环境+任务”，例如 `Boat Fuse Box Wiring`、`Trailer Light Repairs`、`Custom Vehicle Harness Rewiring`；`Marine Use`、`Automotive Wiring`只在评论无法稳定支持更具体子场景时使用。单一具体故事不得仅凭具体程度获得高优先级，需结合独立Review支持数。

包装信息先比较竞品是否同样具备。普通盒装/分格盒若为市场共性，退到Bullet或规格；固定隔板、可拆规格盒、防串格结构、可补充复用等只有在本品事实和竞品结构对比均成立时才进入Highlights前部。

### Search Terms 完整短语门禁

Search Terms 按完整候选短语判重，不按词根、词形、单复数或任意单词重合判重。规范化仅统一大小写、标点和多余空格，不做 stemming 或语义改写。只有候选短语整体已在 Title、Highlights、某一条 Bullet 或 Description 中连续出现时才排除。

部分重合仍保留整条短语：前台有 `wire connectors` 时，`marine wire connectors` 可以进入；`wire connectors` 与 `wiring connectors` 也按不同短语处理。不得从来源短语中删掉已出现的单词后发布残余内容，也不得把多个来源短语拆散重组。

规范化后完全相同的候选短语只保留一次。每条短语仍须通过来源资格、产品类型、规格、颜色、公母、品牌、ASIN和事实冲突门禁。按候选优先级将完整短语依次装入不超过250字节的字段；放不下时跳过整条短语。审计链记录“来源完整短语 → 前台是否完整覆盖 → 最终整条准入/排除原因”。

### Bullet Points 格式

```
[Decision Label]: [verified fact] + [buyer-relevant explanation]

Decision Label: Extra Cushioning / Fit & Compatibility / What's Included / Use Case / Size & Setup / Material Details / Before You Buy

约束：恰好5条、每条≤255字符 / 简短 / 不做无增量重复 / 不夸张 / 每条独立回答问题 / 不与 Highlights 整句照搬
```

---

## 八、新规则合规审查

详见 [listing-optimizer/rules.md](../listing-optimizer/rules.md)，基准日期 **2026年7月27日**。

**核心变更**：Title ≤75 / Item Highlights ≤125 / 五点不再堆关键词 / Search Terms 250字节

**合规红线**：禁止促销词 / 主观最高级 / 特殊字符 / 引导性语言 / 品类禁词（eco-friendly/antimicrobial/bamboo等）/ 保证用语

---

## 九、阶段三生成约束 (Stage 3 Generation Contract)

阶段2 的唯一输出接口。阶段3 拿到后不需重新分析，直接逐模块生成。

### 1. 全局约束

marketplace / language / category_type / unit_system / variation_scope

品牌 / 调性 / 禁用词 / 反定位 / 合规红线 / 字符限制（动态配置）/ 证据门禁 / verified_info_pool / forbidden_info_pool / pending_verification_pool

### 2. 模块级约束

每条约束结构化格式：

| 字段 | 示例 |
|------|------|
| module | `bullet_1` |
| purpose | `purchase_trigger + category_must_answer` |
| required_info_units | `thickness_8mm, joint_support` |
| forbidden_info_units | `travel_use, hot_yoga_claim` |
| evidence_min | `6` |
| max_chars | `255` |
| tone | `clear, factual, non-promotional` |
| fallback_if_missing | `use category_must_answer only` |

覆盖：title / item_highlights / bullet ×5 / image_script ×7 / aplus ×3 / product_description / backend_search_terms

### 3. Information Unit Routing

`info_unit_id / label / source / evidence_score / allowed_modules / required_module / forbidden_modules / priority / fallback / compression_rank`

### 4. 校验规则

字符 / 证据 / 反定位 / 禁用词 / 语义重复 / Title↔Highlights 关系 / 跨模块关键词重复 / Claim-Source 可追溯 / Unit System 一致性

### 5. 压缩规则

超字符不硬删：Title 固定保留 Brand→Category/Compound Category；Critical Spec、Variant Spec、Differentiator 按买家选型价值与证据动态取舍。移出信息只回候选池，不自动迁移。Highlights 按买家决策优先级倒序删。Bullet 缩短描述保留 Decision Label。

### 6. 待验证清单

参数名 / 买家在乎度 / 证据缺口 / 验证建议 / 受影响模块

### 7. 阶段3 铁律

> **Stage 3 may not introduce any new claim, keyword group, use case, competitor comparison, or product attribute that is not present in the Stage 3 Generation Contract.**

---

## 阶段2 输出包

| # | 交付物 | 驱动阶段3 |
|---|--------|---------|
| ① | 核心竞品定级表 | 各模块对比范围 |
| ② | 参数对比矩阵 | 卖点排序 + 差异化 |
| ③ | 卖点优先级 | Title/Highlights/Bullet 填充 |
| ④ | 差异化定位声明 | A+模块 + 主图方向 + 生成禁区 |
| ⑤ | 买家决策路径 | Bullet顺序 + 图片序列 + 信息缺口 |
| ⑥ | 关键词分层 | Search Terms + Highlights 写入池 |
| ⑦ | Listing 信息分配器+校验器 | 模块槽位填充 + 去重 |
| ⑧ | 新规则合规审查 | 全局合规红线 |
| ⑨ | Stage 3 Generation Contract | **阶段3 唯一输入** |

---

## 阶段2 八条规则

1. 不直接生成最终文案，只生成文案规则和策略蓝图
2. 竞品必须围绕用户锚点重打分，不能只看排名
3. 卖点必须同时满足：用户关心 + 我们有依据 + 竞品有差异 + 合规风险低
4. 未验证参数不能进入正式卖点
5. Review Lite 只作辅助，不输出强频率结论
6. 差异化声明必须基于核心竞品，而不是凭空生成
7. 关键词必须分层使用，不允许所有词都塞进标题
8. 阶段2 输出必须能直接驱动阶段3 自动生成

---

## 关键约束

- 不凭空编造产品隐藏的信息：认证、材质、尺寸、测试结果
- AI 推测值必须标注 `[AI推测，请验证]`
- 不改动用户提供的产品定位和参数
- 不保证搜索排名、AI 推荐或销量提升
- 不声称亚马逊内部算法权重
- 所有降级分析必须显式标注置信度影响
- 区分观察到的事实与建议，使用卖家/运营者语言
- 阶段2 不越界生成阶段3 的文案内容
- 所有生成约束来源于 rules.md（基准日期：2026年7月27日）

---

---

# 阶段3：七模块生成引擎（Codex 原生写作）

## 概述

阶段3 由 Codex 直接读取 Stage 3 Contract，逐模块生成 Listing 文案。**不再由 TypeScript 模板拼接**——每一个模块都是由 Codex 根据合约中的产品信息，按写作质量规范，用自然语言写出来的。

阶段3 不做分析，只做生成。所有决策已在阶段2 完成。

**阶段3 铁律**：

> Stage 3 may not introduce any new claim, keyword group, use case, competitor comparison, or product attribute that is not present in the Stage 3 Generation Contract.

**阶段3 六条规则**：

| # | 规则 |
|---|------|
| 1 | 不引入 Contract 之外的任何 claim / 关键词 / 场景 / 竞品对比 / 产品属性 |
| 2 | 每个生成句子可追溯到 verified_info_unit 或 safe_connective_language |
| 3 | 所有字符硬校验 → 超了先压缩 → 二次校验 |
| 4 | pending_pool 不进前端，只进建议验证清单 |
| 5 | forbidden_pool 不出现于任何模块（含 Search Terms） |
| 6 | 反定位词不出现于全部七个模块 |

---

## Step 1：读取并理解 Contract

从 `stage3_contract.json` 中加载以下对象：

### 1.1 环境约束
- `marketplace`（如 `amazon.com`）
- `language`（文案语言）
- `unit_system`（inch 或 metric）

### 1.2 全局约束
- **Brand** — 品牌名
- **反定位** — 禁止出现的词/方向
- **禁用词** — `banned_words[]`
- **合规红线** — 促销词/最高级/特殊字符禁令
- **字符限制** — Title ≤75, Highlights ≤125, Bullet ≤255, Search Terms ≤250 字节
- **differentiation_strategy** — 差异化策略名
- **differentiation_internal** — 内部差异化声明（了解定位用，原文不进前端）
- **differentiation_external_safe** — 对外安全表达（可进 Description/A+）

### 1.3 三池
- **verified_pool** — 可写入前端的 info_unit。每条含 `info_unit_id`、`content`、`type_tags`、`evidence_score`
- **pending_pool** — 买家在乎但证据不足，不进前端，只进"建议验证清单"
- **forbidden_pool** — 禁止出现于任何模块。每条含 `term_or_claim`、`reason`、`scope`

### 1.4 routing_table
每条 info_unit 标注了 `allowed_modules`、`required_module`、`forbidden_modules`、`priority`（0-10）。根据这些路由信息决定每个模块里放哪些信息。

优先级含义：
- 10 — 必须出现在 assigned 模块的核心位置
- 8-9 — 高价值，应出现在合适模块
- 6-7 — 有价值，空间允许时写入
- <6 — 低优先，可被压缩

### 1.5 module_contracts
每个模块的 `purpose`、`required_info_units`（must_include）、`forbidden_info_units`、`max_chars`、`tone`。你生成的内容必须包含所有 `required_info_units`，不包含任何 `forbidden_info_units`。

---

## Step 2：Title

**输入：** `title_contract` + routing_table 中 `allowed_modules` 含 Title 的 info_unit。

**硬限制：≤75 字符。**

### 信息优先级

1. Brand（不可删）
2. Category 或 Compound Category（不可删）
3. Selection-Critical Field（从 Critical Spec / Variant Spec / Core Differentiator 动态选择）
4. 其他选择字段（字符允许且有增量时加入）
5. 如果 Differentiator 和 Critical Spec 是同一个信息单元，只出现一次

### 写作规则

```
#1 这是一句人话，不是关键词堆砌。

   ✅ "haisstronica 220PCS Heat Shrink Wire Connector Kit, AWG 22-10"
   ❌ "haisstronica Nylon Spade Connectors Kit, AWG 22-10 compatibility, Nylon Insulated"

   前者读起来像产品名称，AI 能理解这是什么。后者读起来像搜索引擎饲料。

#2 不重复。
   Brand 只说一次。Category 只说一次。
   Differentiator 和 Critical Spec 如果是同一个东西（如 "8mm" 既是规格也是差异），
   只出现一次——不要用不同说法写两遍。

#3 用自然连接词（with / for / in），不用逗号堆砌关键词。

   ❌ "Yoga Mat, Non Slip, 8mm, 72 inch, Natural Rubber"
   ✅ "Natural Rubber Yoga Mat, 8mm Extra Thick, Non-Slip Exercise Mat"

#4 前 50 字符必须包含 Brand + Category/Compound Category，
   确保移动端搜索截断后仍能识别产品身份。

#5 写不下时（>75 字符）：
   固定保留 Brand → Category/Compound Category。
   Critical Spec、Variant Spec、Differentiator 按选型重要性、证据、短字符清晰度和点击价值动态取舍。
   被移出的信息只回候选池；不得自动迁移到 Item Highlights。
   不硬塞、不缩写到不可读。
```

### 压缩顺序（仅超字符时触发）

Brand → Category/Compound Category 不可删。其余字段按选型重要性、证据强度、短字符清晰度和点击价值排序；优先缩短最低价值的可选字段。所有移出信息只回候选池，必须重新通过目标模块门禁。

---

## Step 3：Item Highlights

**输入：** `item_highlights_contract` + routing_table 中 `allowed_modules` 含 `item_highlights` 的 info_unit。

**硬限制：≤125 字符。**
**格式：短词短语，逗号分隔。不是完整句子。**
**信息增量：不得重复Title完整短语；默认至少增加2个新的决策信息单元。若只有1个高价值、强证据且需要完整表达的短语，可保留单一亮点并记录例外原因。精确单位仅在不重复Title-owned选型事实时复用。**
**单位语义：禁止 `3 AWG Ranges`、`2 mm Sizes` 等“数量+单位”歧义结构；使用 `3 Wire Size Ranges` 或直接写出已验证范围。**

### 内容来源

排除 Title 中已经出现的品牌名和完整品类词。从 routing_table 中取 `allowed_modules` 含 `item_highlights` 的 info_unit，按 priority 从高到低排列。

### 写入优先级

1. 认证（UL Listed / ABYC Certified / CE Mark 等）
2. 关键规格（AWG 范围 / 尺寸 / 长度）
3. 材质/工艺（Tinned Copper / 304 Stainless Steel / Nylon Insulated）
4. 适配性（Compatible with / Fits）
5. 包装内容（220 Pieces / Includes Crimping Tool）
6. 场景词/搜索词价值高的短语

### 写作规则

```
#1 每条是关键词价值高的短词短语，不是句子。
   ✅ "UL Listed, Tinned Copper Contacts, 22-10 AWG, Color-Coded Tubing, 220 Pieces"
   ❌ "This kit includes 220 pieces of high quality connectors that are UL Listed."

#2 ≤125 字符。超了按买家决策优先级倒序删除：
   先删受益类（benefit_claim）→ 再删场景（scenario）→ 保留认证和关键规格。

#3 数量变体必须使用子体精确事实；Title、Highlights、Bullet 1、图片与实物装箱总数必须对账。
```

---

## Step 4：Bullet Points ×5

**输入：** `bullet_contracts[1..5]`（由阶段2 根据品类和买家决策路径动态生成）。每条含：
- `purpose` — 这条 bullet 要回答什么买家问题（如 `purchase_trigger_primary`、`blocker_response`、`category_must_answer`）
- `required_info_units` — 必须包含的 info_unit ID 列表
- `forbidden_info_units` — 禁止包含的 info_unit ID 列表

**硬限制：每条 10-255 字符。**
**格式：`DECISION LABEL: quantified benefit statement`**

### 五条分工原则

```
Bullet 1 → 买家第一决策因子（兼容性/核心卖点）     — "我能不能用"
Bullet 2 → 第二决策因子（信任/质量/认证）           — "质量有没有保障"
Bullet 3 → 场景/使用感受                            — "用起来怎么样"
Bullet 4 → 规格/材质/套装内容                       — "里面有什么"
Bullet 5 → 使用边界/避坑提醒                        — "什么情况不适合"
```

具体分工以 `bullet_contracts[].purpose` 为准。五条覆盖不同维度，互不重复。

### 写作规则（每条必须同时满足六条）

**#1 这是一句人话，一条 bullet 回答一个具体的买家问题。**

```
❌ "22-10 AWG UL Listed"
   → 买家读不懂这句话在说什么。

✅ "WIDE COMPATIBILITY: Supports wire sizes from AWG 22 to 10, covering most
    automotive, marine, and home electrical projects"
   → 明确回答了"这个接头能用在我的线上吗"。
```

**#2 数字胜于形容词。**

```
❌ "strong and durable connection"
   → 每个竞品都这么说，AI 无法区分你和竞品。

❌ "easy to install"
   → 毫无信息量。

✅ "Crimps securely onto wire and holds under 15+ lbs of pull force"
   → 量化了"有多牢固"。

✅ "Color-coded tubing in 3 sizes for instant AWG identification — no guessing"
   → 量化了"为什么好装"。
```

**#3 不说竞品也在说的废话。**

如果所有 P0 竞品都在堆 "durable"、"high quality"、"heavy duty"、"easy to use"——这些词对你没有差异化价值。你必须写出**为什么**：
- 材质差异？（"Tinned copper" vs 竞品的 bare brass）
- 工艺优势？（"Flared barrel design" vs 竞品的 straight barrel）
- 认证背书？（"UL Listed" vs 竞品无认证）
- 测试数据？（"Withstands 15+ lbs pull force" vs 竞品无数据）
否则这条 bullet 等于没写。

**#4 不搬运 info_unit 原文。转译成买家语言。**

routing_table 里的 info_unit 是信息块：
```
"22-10 AWG"          → "Supports a full range of wire sizes from 22 to 10 gauge,
                        eliminating the need for multiple connector kits"
"Tinned Copper"      → "Tinned copper contacts resist corrosion and maintain conductivity
                        in humid or marine environments"
"Nylon Insulated"    → "Nylon insulation sleeve protects against accidental shorts
                        and provides strain relief at the connection point"
"UL Listed"          → "Independently tested and UL Listed for safety — meets
                        rigorous electrical standards"
```

你是写 listing 的人，不是搬运工。买家看不懂 AWG、看不懂 Tinned Copper——你要帮他们翻译。

**#5 每条独立可读。**

买家在手机上扫到任意一条 bullet，不需要读其他四条就能理解这条在说什么。
每条必须包含：**具体参数 + 对买家的好处 + 为什么重要**。

❌ 需要在其他 bullet 里找上下文才能理解的写法。
✅ 一条 bullet 自成一体。

**#6 结尾无标点符号（Amazon 规范）。**
Decision Label 简短有力，不重复 Title/Highlights 原词。

---

## Step 5：Image Scripts ×7

保持原有 10 字段结构（`image_id` / `content_goal` / `visual_goal` / `visual_composition` / `copy_density` / `copy_candidate` / `brand_style` / `avoid_pattern` / `proof_needed` / `designer_notes`）。

主图（image_1）硬约束：纯白背景、无文字叠加、无促销标识。

---

## Step 6：A+ Content

按 `aplus_contract` 的策略类型选模块组合：

| 策略 | 模块组合 |
|------|---------|
| 正面超越 | 技术规格模块 + 产品优势解释模块 |
| 维度重构 | 使用场景模块 + 品牌故事模块 |
| 场景独占 | 使用场景模块 ×2 + 产品优势解释模块 |
| 信任/清晰化 | 技术规格模块 + 兼容性/适配说明模块 |

硬约束：A+ 面向买家，不设竞品对比列，不攻击市场上其他产品。

---

## Step 7：Product Description

**双版本：** HTML（`<p>`、`<b>`、`<ul>` 标签）+ Plain Text。

**五段结构：**
1. 开头 — 产品一句话 + 核心场景 + 情境共鸣
2. 关键卖点展开 — 与 Bullet 互补，非重复
3. 材质/工艺 — 不只说"是什么"，也说"这意味着什么"
4. 规格/兼容性 — 用对比或比喻帮买家理解
5. 包装内容/适用人群/使用建议

**写作规则：** 场景化体验叙述，帮买家想象"有了之后的生活"。不是参数罗列。自然过渡语：`Whether you're...` / `Designed for...` / `No more...`。

---

## Step 8：Backend Search Terms

**硬限制：≤250 字节。格式：** 纯小写、空格分隔、无逗号、无品牌名、无 ASIN。

六重过滤（按顺序）：exact duplicate → phrase duplicate → semantic duplicate → missing synonym → spelling variant → forbidden/anti-positioning。

---

## Step 9-11：校验 → 压缩 → 二次校验

### Step 9：十项跨模块校验

1. Title ↔ Highlights 信息增量检查：禁止完整短语及Title-owned选型事实重复；默认新增至少2个决策信息单元，单一高价值短语允许有记录的例外
2. Highlights ↔ Bullets 检查（可展开但不原词照搬）
3. Required Info Coverage — `required_info_units` 是否全部出现
4. Buyer Decision Coverage — 买家决策路径的核心卡点是否均被应答
5. Overclaim Check — 低证据（evidence < 6）的 claim 不得出现在 Title/Highlights/Bullet 1
6. Underclaim Check — 高优先级 + 强证据的信息是否被遗漏
7. **反定位检查** — 所有模块不出现反定位方向
8. **合规红线** — 无促销词/最高级/特殊字符/品类禁词/保证用语
9. 原子证据链追溯 — 每个数字、单位、材质、绝缘、防水和性别事实均有独立Claim覆盖并可追溯
10. Unit System 与单位语法一致性 — inch/mm不混用；AWG不得作为数量名词

**输出 Buyer Decision Coverage 表格：**

```
买家卡点                应答模块                是否已回答
────────────────────────────────────────────────────
规格适不适合             Title / Bullet 1          ✅
质量问题                 Bullet 2 / Image 3        ✅
使用场景                 Bullet 3 / A+             ✅
包装内容                 Bullet 4 / Image 7        ✅
适用边界                 Bullet 5 / Description    ✅
```

### Step 10：超字符自动压缩

```
Title 压缩：Brand → Category/Compound Category (不可删)
            其余选型字段动态排序；移出信息只回候选池，不自动迁移
Highlights 压缩：按买家决策优先级倒序删除
Bullet 压缩：缩短描述，保留 Decision Label 和核心数字
```

### Step 11：二次校验

压缩后重新执行十项校验。压缩导致 required info 丢失 → 回退 → 试其他路径 → 仍无法解决 → human_decision_required。

---

## Step 12：输出成品

整合全部七个模块 + 校验报告 + 压缩日志 + 追溯表 + 建议验证清单，保存为 `listing_pack.json`。

```json
{
  "meta": { "generated_at": "...", "contract_version": "...", "keyword": "...", "brand": "..." },
  "title": "≤75 字符",
  "item_highlights": "≤125 字符，逗号分隔",
  "bullet_points": [
    { "number": 1, "decision_label": "...", "body": "...", "char_count": 0 }
  ],
  "image_scripts": [
    { "image_id": "image_1", "content_goal": "...", "visual_goal": "...", "visual_composition": "...",
      "copy_density": "none", "copy_candidate": "", "brand_style": "...",
      "avoid_pattern": "...", "proof_needed": "...", "designer_notes": "..." }
  ],
  "aplus_content": { "strategy": "...", "modules": [] },
  "product_description": { "html": "...", "plain_text": "..." },
  "backend_search_terms": "lowercase space separated ≤250 bytes",
  "validation_report": { "checks": [], "all_passed": true, "blocking_failures": 0 },
  "compression_log": [],
  "traceability_table": [],
  "pending_verification_list": []
}
```

同时生成 `listing_pack.html`（浏览器可预览）。

---

## 关键约束

- 不引入 Contract 之外的任何 claim、关键词、场景、竞品对比、产品属性
- 每个生成句子可追溯到 verified_info_unit 或 safe_connective_language
- pending_pool 不进前端内容，只进建议验证清单
- forbidden_pool 不得出现在任何模块，包括 Search Terms
- 反定位词不得出现在全部七个模块
- 所有字符数硬校验，超了先压缩再二次校验
- 所有生成约束来源于 rules.md（基准日期：2026年7月27日）
- **标题和五点必须遵守写作质量规则（Step 2 和 Step 4）——自然语句、量化好处、不搬运 info_unit 原文、不说竞品也在说的废话**

# 阶段2.5：Review Deep 与买家心智补全

## 概述

阶段2.5 通过结构化打标 + 确定性统计 + AI 信号提取三层架构，从 P0 核心竞品（5-10 个）的全量 Review 中生成深层的、有数据支撑的买家心智洞察。

**两个交付物**：
- 锚点卡 ⑦ 买家心智 — 结构化买家认知档案
- Review Delta Contract — 基于 JSON Patch 的模块修正指令，驱动阶段3 局部重生成

**新架构（v2 — 结构化打标增强）**：

```
Step A（打标 + 统计）：
  Raw CSV/XLSX
    → review-normalizer（清洗/时间权重/PII 剥离）→ *_buyer_mindset.json
    → Codex 按 12 维标签体系逐条打标 → *_tagged_reviews.json
    → review-tagger（确定性统计）→ *_review_stats.json
    ↓
Step B（信号提取 → Delta Contract）：
  Codex 读取 *_review_stats.json + stage3_contract.json
    → 从统计中提取信号 → 生成 Review Delta Contract
    → delta apply-review → Stage 3 Contract v2
```

**与阶段3 的关系**：

```
路径 A（Review Deep 在阶段3 前完成）：
  阶段2 Contract v1 → Step A（打标+统计）→ Step B（信号提取）→ Stage 3 Contract v1-Enhanced → 阶段3 一步出增强版

路径 B（Review Deep 在阶段3 后完成）：
  阶段2 Contract v1 → 阶段3 Basic Pack
  → Step A + Step B → Stage 3 Contract v2 → 阶段3 局部重生成
```

阶段3 永远不直接读取 Review 原文。只读 Contract 或 Delta Contract。

---

## 一、Step A：结构化打标与统计

### 1.1 review-normalizer（代码工具）

将第三方爬虫的原始 CSV/XLSX 转换为标准化的 `*_buyer_mindset.json`（PII 已剥离）。

```bash
npx ts-node review-normalizer/index.ts --input <reviews.csv> --output data/
```

输出：`*_normalized.json`（含 source 追踪）、`*_buyer_mindset.json`（PII 剥离，供 Codex 消费）、`*_import_report.json`。

详见 review-normalizer 代码。review-normalizer 完成以下工作：
- 中文列名 → 英文列名映射
- 评分/日期/ASIN 校验
- 时间桶分层：0-12m（权重 1.0）、13-24m（权重 0.6）、24m+（权重 0.3）
- Helpful votes 对数加权
- Sentiment 分类（positive/neutral/negative）
- PII 剥离（customer_id、reviewer_name 不进 buyer_mindset 输出）

### 1.2 Codex 打标（AI 步骤，30 条/批）

Codex 读取 `*_buyer_mindset.json`，按 **12 维标签体系** 逐条打标。

**标签体系**（详见 `review-tagger/tagging-prompt.md`）：

| 维度 | 类型 | 有效值 |
|------|------|--------|
| quality_material | enum | 优秀/良好/一般/差/未提及 |
| quality_workmanship | enum | 精细/一般/粗糙/未提及 |
| quality_durability | enum | 耐用/一般/易坏/未提及 |
| function_satisfaction | enum | 超出预期/符合预期/低于预期/未提及 |
| function_specific | text | 短词短语 |
| experience_ease | enum | 简单/适中/困难/未提及 |
| experience_price | enum | 超值/合理/偏贵/未提及 |
| competitor_comparison | text | 品牌名或"无" |
| repurchase_intent | enum | 会复购/可能/不会/未提及 |
| scenario_usage | text | 家用/车载/户外/… |
| sentiment_overall | enum | 强烈推荐/推荐/中立/不推荐/强烈不推荐 |
| info_value_score | number | 1-20 |

**批量处理规则**：
- 每批 30 条（最后一批可少于 30）
- 输出为一个 JSON 数组，每条带 `review_index` 和 `tags` 对象
- 合并所有批次 → 保存为 `*_tagged_reviews.json`

**sentiment 覆盖规则**：信任文本而非星级。5★ 但充满抱怨 → `不推荐`；3★ 但说"完美" → `强烈推荐`。

### 1.3 review-tagger（代码工具，确定性统计）

```bash
npx ts-node review-tagger/index.ts --input <*_tagged_reviews.json> [--output data/]
```

输出：`*_review_stats.json` + `*_tag_validation.json`。

review-tagger 执行 9 步确定性计算（不调用 AI）：
1. 基础统计（total/tagged/ASIN/日期范围）
2. 评分分布（1-5 星计数）
3. 情感分布（sentiment_overall 计数）
4. 维度分布（每个 dimension 下各 value 的频次）
5. Top tags（dimension:value 扁平化，取前 30）
6. **加权统计**（combined_weight 加权、ASIN 覆盖率、时间桶分布、置信度 high/medium/low/product_specific）
7. 买家用语候选（从 function_specific/scenario_usage/competitor_comparison 提取高频值 → safe_expression）
8. 风险信号（quality_:差/易坏 × negative sentiment 交叉 → 严重度分级）
9. 标签完整率（每个维度的 fill_rate）

`*_review_stats.json` 是 Step B 的**唯一数据输入**。

------

## 二、Step B：从统计数据提取信号 → Review Delta Contract

### 2.1 数据输入

Codex 读取：
1. `*_review_stats.json`（review-tagger 输出）
2. `stage3_contract.json`（阶段2 输出，或阶段3 Basic Pack 附带的 contract）

**不再读取原始 Review 文本。** 所有信号从 `*_review_stats.json` 的结构化统计中提取。

### 2.2 信号提取规则

| stats 字段 | 信号类型 | 提取逻辑 |
|-----------|---------|---------|
| `weighted_stats` 中 confidence=high 且 value 为负面 | `upgraded_decision_factors` | 升级该维度在买家决策中的重要性 |
| `function_satisfaction:超出预期` 高计数 + 正面情感 | `new_purchase_triggers` | 提取买家意外满意的点 |
| `quality_:差/易坏/粗糙` × 负面情感交叉 | `new_purchase_blockers` | 生成购买阻碍描述 |
| `buyer_language_candidates` confidence=high/medium | `buyer_language_terms` | 直接注入 safe_expression |
| `risk_signals` severity=high/medium | `risk_flags` | 直接复制 description |
| `competitor_comparison` 中有品牌名 | `forbidden_pool_updates` | 竞品品牌名 → forbidden pool |
| `dimensional_stats` quality_* 负面 + 统计显著 | `module_contract_patches` | 追加 required_info_units 或调整 purpose |
| `repurchase_intent:不会` 高计数 | `meta.confidence = "medium"` | 复购意愿崩塌降低合约信心 |

### 2.3 买家语言提取（从打标数据，非原始文本）

**数据来源切换**：从 `*_review_stats.json` 的 `buyer_language_candidates` 字段提取，而非从原始 Review 文本中重新挖掘。

每个候选自带：
- `safe_expression` — 安全改写版（已由 review-tagger 预处理）
- `allowed_modules` — 建议路由到的模块
- `confidence` — high/medium/low

Codex 只需验证和筛选，不做从零提取。

### 2.4 信号质量评分（由 review-tagger 计算）

以下六个字段已由 review-tagger 的 `weighted_stats` 计算完成：

- `raw_review_count` ← `weighted_stats[].raw_count`
- `weighted_count` ← `weighted_stats[].weighted_count`
- `asin_coverage` ← `weighted_stats[].asin_coverage`
- `recent_12m_count` ← `weighted_stats[].recent_12m_count`
- `rating_distribution` ← `weighted_stats[].rating_distribution`
- `confidence` ← `weighted_stats[].confidence`

Codex 不需要重新计算这些字段。直接引用即可。

### 2.5 时间分层权重

已由 review-normalizer 在管道前端处理：

- `_meta.time_bucket`: `recent_12m`（权重 1.0）/ `mid_13_24m`（权重 0.6）/ `older_24m_plus`（权重 0.3）
- `_meta.combined_weight`: time_weight × helpful_weight

review-tagger 的 weighted_stats 已经使用 combined_weight 进行加权计算。

---

## 三、买家语言与信号提取（从标签数据）

### 3.1 买家原生语言（双层结构）

从 `*_review_stats.json` 的 `buyer_language_candidates` 提取。每个候选已经过预处理：

```
每个买家语言信号 = {
  raw_buyer_phrase:       "原始标签值（来自打标 CSV）"
  safe_expression:        "review-tagger 预处理的安全改写版"
  compliance_status:      "safe" | "needs_review" | "forbidden"
  allowed_modules:        review-tagger 建议的模块路由
}
```

**compliance_status 判定**：

```
safe — 不包含竞品品牌 + 正面陈述 + 无夸张/不可证实说法

needs_review — safe_expression 已改写但可能改变原意，或来自单 ASIN

forbidden — 本质虚假/误导，或含有竞品参照无法去除
```

Codex 只需做**质量审核**（检查 safe_expression 是否合规），不再从零提取。

### 3.2 好评驱动力提取

从 `function_satisfaction:超出预期` + `sentiment_overall:强烈推荐` 交叉筛选，结合 `function_specific` 的 top 值，提取买家意外满意的具体功能和卖点验证。

### 3.3 差评根因提取

从 `quality_material:差`、`quality_workmanship:粗糙`、`quality_durability:易坏`、`function_satisfaction:低于预期`、`experience_ease:困难` 的 `weighted_stats` 条目中提取。

差评根因分类（保持不变）：
- 耐久类 — quality_durability:易坏
- 期望落差类 — function_satisfaction:低于预期
- 信息缺失类 — 从 scenario_usage 发现的使用场景与 listing 声称不匹配
- 功能缺失类 — quality_* 差评

### 3.4 决策因子排序验证

用 `weighted_stats` 中 confidence=high 的条目，对比阶段2 Review Lite 阶段的买家在乎度，验证或修正。

---

## 四、信号质量评分（由 review-tagger 计算）

以下六字段已由 `review-tagger/computeStats.ts` **确定性计算**，存储在 `weighted_stats[]` 中。

```
每个 weighted_stat 条目附带：

{
  dimension:            "quality_material",
  value:                "差",
  
  // 原始量级
  raw_count:            95,
  
  // 加权量级（combined_weight 求和）
  weighted_count:       63.4,
  
  // 分散度
  asin_coverage:        "1/1",
  
  // 时间分层
  recent_12m_count:     45,
  mid_13_24m_count:     30,
  older_24m_count:      20,
  
  // 评分分布
  rating_distribution:  "1星:48, 2星:22, 3星:15, 4星:8, 5星:2",
  
  // 可信度（按以下规则判定）
  confidence:           "high"
}
```

### confidence 判定规则（实现于 computeStats.ts computeConfidence）

```
high — 同时满足：
  ✓ asin_coverage ≥ 30%
  ✓ 不是单 ASIN 集中
  ✓ recent_12m_count ≥ 3
  → 进入 Delta Contract，五种 scope 全部可用

medium — 满足任一：
  ✓ 跨 ASIN 但近期样本不足
  ✓ 权重计算后信号存在但量级衰减明显
  → 进入 Delta Contract，动作限定为 expression_enhancement / buyer_language

low — 满足任一：
  ✗ 信号主要来源 > 24 个月旧数据
  ✗ weighted_count 太低
  → 记录但不进入 Delta Contract

product_specific — 单 ASIN 集中：
  ✗ 单一 ASIN 占比过高且 asin_coverage 低于阈值
  → 不进全局 Contract
```

**Codex 不需要重复计算这些字段。** 直接从 `weighted_stats` 引用。

---

## 五、pending_pool 状态流

> Review Deep 可以验证：买家感知、买家语言、买家在乎度。
> Review Deep 不能验证：客观性能、认证等级、硬参数。

```
pending
    ↓
    ├─ 买家感知类 claim
    │   → buyer_validated（可进前端，但只能用买家语言引用）
    │       ✅ "buyers frequently mention grip on wet surfaces"
    │       ❌ "slip-resistant certified for wet conditions"
    │
    ├─ 硬参数/认证/性能类 claim
    │   → still_pending（Review Deep 无法升级，仍需测试/证书/Product Details）
    │
    └─ Review Deep 发现与预期矛盾的信号
        → risk_detected（买家说"不防滑"但卖家声称"superior grip"）
             → 不进前端
             → 进入风险/验证矩阵
```

---

## 六、锚点卡 ⑦ 买家心智

```
买家心智 = {
  
  买家原生语言（双层）：
    产品名词 / 属性描述 / 场景短语 / 决策词 / 比较语言
    每条 = { raw_buyer_phrase, safe_expression, compliance_status, allowed_modules }
    
  好评驱动力：
    惊喜点 / 确认的 Purchase Trigger / 验证的差异化
    
  差评根因：
    根因分类（耐久/期望落差/信息缺失/功能缺失）
    可攻克痛点 / 品类固有边界
    
  决策因子验证：
    升级的参数 / 降级的参数 / 新发现的参数
    
  买家满意度信号：
    positive_review_share / negative_review_share
    repeat_praise_themes / repeat_complaint_themes
    satisfaction_drivers / dissatisfaction_drivers
}
```

---

## 七、Review Delta Contract

### 7.1 五种 scope

```
scope                          允许的动作
──────────────────────────────────────────────────────────
expression_enhancement         替换买家语言、调整语气、优化措辞
buyer_language_update          新增 info_unit 到 routing_table
priority_adjustment            升级/降级卖点权重、调整模块顺序
blocker_response_update        新增卡点回应任务、重写 Bullet 目的
risk_correction                降级 info_unit / 移除模块 / 
                               追加 forbidden / 增加使用边界 /
                               弱化语气 / 改为显式边界声明
```

### 7.2 Delta Contract 结构（JSON Patch 风格：op / path / value）

```
Review Delta Contract = {
  
  meta: {
    version:            "v2",
    base_contract_id:   "stage3_contract_v1",
    delta_source:       "review_deep_csv",
    generated_at:       "ISO timestamp",
    review_scope: {
      p0_asin_count:     6,
      total_reviews:     4820,
      english_reviews_used: 3910,
      recent_12m_reviews:   860
    },
    confidence:         "high | medium | low"
  },

  signal_summary: {
    upgraded_decision_factors:   [],   // Review Lite 低估，Review Deep 升级
    downgraded_decision_factors: [],   // Review Lite 高估，Review Deep 降级
    new_purchase_triggers:       [],   // Review Deep 新发现的购买触发
    new_purchase_blockers:       [],   // Review Deep 新发现的购买阻碍
    new_misuse_risks:            [],   // Review Deep 新发现的误用风险
    buyer_language_terms:        [],   // 高价值买家原生语言词条
    risk_flags:                  []    // 需要关注的风险信号
  },

  routing_table_updates: [
    {
      op:               "add | modify | remove",
      info_unit_id:     "...",
      content:          "...",
      safe_expression:  "...",
      type:             "buyer_language | purchase_blocker | search_synonym | misuse_risk",
      allowed_modules:  [],
      forbidden_modules: [],
      priority:         0-10,
      source_summary: {
        review_count:       42,
        asin_coverage:      "5/6",
        rating_distribution: "mostly 4-5 star",
        recency:            "last 12 months"
      },
      confidence:       "high"
    }
  ],

  module_contract_patches: [
    {
      op:               "append | replace | remove",
      path:             "bullet_1.required_info_units",
      value:            [],
      reason:           "...",
      source_signal_id: "..."
    }
  ],

  pending_pool_updates: [
    {
      info_unit_id:       "...",
      old_status:         "pending",
      new_status:         "buyer_validated | still_pending | risk_detected",
      reason:             "...",
      evidence_score_delta: "+2"
    }
  ],

  forbidden_pool_updates: [
    {
      op:               "add",
      term_or_claim:    "...",
      reason:           "Review Deep reveals high complaint risk / unsupported claim"
    }
  ],

  affected_modules: [
    {
      module:           "bullet_1",
      priority:         "high",
      change_type:      "buyer_language_update",
      reason:           "knee comfort upgraded to high buyer importance"
    },
    {
      module:           "image_3",
      priority:         "medium",
      change_type:      "scene_update",
      reason:           "hard-floor use case appears across reviews"
    }
  ],

  validation_requirements: [
    "affected_module_self_check",
    "semantic_duplicate_check",
    "forbidden_pool_scan",
    "anti_positioning_scan",
    "claim_traceability_check",
    "required_info_coverage_check"
  ]
}
```

---

## 八、info_unit 变更的三条路径

```
info_unit 本身不安全：
  → routing_table_updates: restrict 或 remove
  → pending_pool_updates: verified → risk_detected 或 still_pending
  → module_contract_patches: 所有绑定模块 remove

info_unit 安全但不适合某模块：
  → module_contract_patches: 仅该模块 remove
  → routing_table 不变 / pool 不变

info_unit 优先级下降：
  → routing_table_updates: 改 priority 值或标记 deprecated
  → 不做 remove
```

---

## 九、阶段3 局部重生成

### Delta-aware Validation（轻量全局校验，非全量重跑）

```
仅重生成 affected_modules，但执行五项校验：

  1. affected module 自检
     → 字符数 / 证据门禁 / tone / safe_connective_language

  2. affected ↔ 相邻模块接口校验
     → Bullet 1 重写 → 检查是否和 Title/Highlights 新重复
     → Bullet 2 重写 → 检查是否和 Bullet 1 信息重叠
     → Image_3 重写 → 检查是否和重写的 Bullet 2 表达一致

  3. 全局轻量扫描
     → forbidden pool 无新增泄露
     → 反定位无新增违规
     → 无跨模块原词照搬
     → 证据链仍可追溯

  4. required info coverage 不得下降
     → 重生成前 coverage = 100%
     → 重生成后 < 100% → 回退该条修改

  5. Buyer Decision Coverage 不得下降
     → 重生成前已回答的卡点
     → 重生成后不得因措辞调整而消失
```

### 重生成输出

```
Enhanced Listing Pack（同 Basic Pack 格式，带 delta 追溯）:
  · 每个修正项标注来源：Review Delta Contract → Review Deep CSV Row
  · 每个未动模块标注：inherited from Basic Pack v1
```

---

## 阶段2.5 输出包

| # | 交付物 | 用途 | 由哪个工具产出 |
|---|--------|------|--------------|
| ① | `*_tagged_reviews.json` | 367 条 × 12 维标签的完整打标数据 | Codex（遵循 tagging-prompt.md） |
| ② | `*_review_stats.json` | 确定性统计：评分/情感/维度分布/加权统计/风险信号 | review-tagger（代码） |
| ③ | 锚点卡 ⑦ 买家心智 | 买家认知档案，所有后续阶段的买家语言语料库 | Codex（Step B 提取） |
| ④ | Review Delta Contract | 驱动阶段3 局部重生成 | Codex（Step B 从 stats 生成） |
| ⑤ | 重生成指令（affected_modules + 优先级 + 变更类型） | 阶段3 的执行清单 | Codex（Step B） |
| ⑥ | 信号质量日志（含 low / product_specific 信号） | 供人工复核 | review-tagger（`weighted_stats` 字段） |

---

---

# 阶段4：Visual Deep Analysis

## 概述

阶段3 的 Image Scripts 和 A+ Content 是基于阶段2 策略蓝图生成的内容脚本——传达到什么信息。阶段4 叠加视觉层分析：竞品实际怎么拍/怎么做？我们在视觉上怎么拉开距离？

阶段4 scope = `visual_enhancement_only`。

## 输入

```
· P0 竞品图片/A+ 素材
· Stage 3 Image Scripts
· Stage 3 A+ Content
· Stage 3 Generation Contract
· 品牌视觉约束（来自锚点卡 ⑨）
```

## 可修改 vs 不可修改

| 可修改 | 不可修改 |
|---------|---------|
| image visual_composition / visual_style_hint / avoid_pattern / layout_direction / copy_density | Title / Item Highlights / Bullets / Description / Search Terms |
| A+ module visual layout / visual hierarchy | 核心 info_units / 卖点排序 / 差异化策略 / 反定位 / 合规框架 |

## 硬规则

阶段4 发现的视觉机会，如果对应信息不在 verified_pool 中，只能进入 ⑧ 机会缺口 backlog，不能写入增强版脚本。

## 流程

### Step 1: P0 视觉采样

```
主图层：
  - 构图类型：正拍 / 45度 / 平铺 / 悬浮 / 场景嵌入
  - 产品占比：满框 / 留白 / 环境占大部分
  - 背景处理：纯白 / 灰底 / 彩色 / 生活场景
  - 辅助道具：参考物 / 配件 / 包装盒 / 无

副图层：
  - 信息图风格：实物对比照 / 图标标注 / 数字放大 / 图表 / 插画
  - 标注方式：箭头+文字 / 直接印字 / 无标注纯图
  - 色彩体系：品牌色统一 / 每张不同色 / 低调中性
  - 卖点传达密度：一张图一个卖点 vs 一张图堆多个

A+ 层：
  - 模块组合模式：哪些模块类型高频出现
  - 视觉模板：左图右文 / 上图下文 / 全幅图+叠文字
  - 信息图复杂度：简约 vs 密集
  - 品牌视觉一致性：颜色/字体/风格是否贯穿
```

### Step 2: 视觉特征结构化

```
每个 P0 竞品 → 视觉特征卡：
  主图构图 / 产品占比 / 背景 / 副图风格 / 标注方式 / 
  A+ 模板 / 色彩体系 / 信息密度 / 首屏主张
```

### Step 3: 视觉同质化轴识别

```
≥ 70% P0 使用同一视觉模式 → 高同质化（必须差异化）
50-69%                      → 中同质化（建议差异化）
< 50%                       → 不构成强同质化（只记录观察）

同一视觉模式 = 构图角度 + 信息图风格 + 标注方式 三者同时重叠。
```

### Step 4: 视觉缺失轴识别

五道门槛（全部通过才成立而不是假机会）：

```
1. 该信息在 Contract 中是 verified_info_unit
2. 买家决策路径中有中/高重要性
3. P0 竞品很少视觉化表达
4. 该信息可以通过图片/A+ 清楚表达
5. 不违反主图/A+ 合规和反定位
```

### Step 5: 视觉误导/混乱识别

```
竞品图片表达和文案定位不一致：
  例：标题说 8mm，主图俯拍看不出厚度
  例：Bullet 强调防滑，附图中没有湿滑场景
  → 避坑信号
```

### Step 6: 视觉最佳实践提取

```
某竞品某张图/A+ 模块做得特别好 → 提取设计原则

使用 reference_pattern 格式：
  reference_pattern_id:     "vis_ref_001"
  useful_principle:         "两层级标注：标题加粗 + 说明细体，双色系统"
  avoid_copying:            "竞品 C 的左图右文布局、蓝灰配色、具体构图角度"
  originality_requirement:  "使用品牌绿作为标注主色，上下结构非左右"
```

### Step 7: 生成锚点卡 ⑧ 机会缺口

```
信息在 verified_pool → 直接写入增强版 Image/A+ Scripts
信息不在 verified_pool → 进入机会 backlog：
  {
    opportunity:         "waterproof test demonstration visual",
    status:              "pending_evidence",
    suggestion:          "补充 IP 测试报告或实拍测试素材后可激活",
    affected_images:     ["image_5"],
    buyer_importance:    "high"
  }
```

### Step 8: 生成 Visual Delta Contract

```
Visual Delta Contract = {

  meta: {
    version:              "visual_v1",
    base_listing_pack:    "stage3_output_v1",
    scope:                "image_aplus_visual_enhancement_only",
    source:               "P0 visual sampling"
  },

  visual_competitor_map: [
    {
      asin:                         "",
      main_image_pattern:           "",
      secondary_image_patterns:     [],
      aplus_patterns:               [],
      visual_strengths:             [],
      visual_weaknesses:            [],
      confidence:                   ""
    }
  ],

  visual_homogeneity_axes: [
    {
      axis:           "side thickness comparison",
      p0_coverage:    "5/5",
      risk:           "high sameness",
      recommendation: "avoid direct copy; use alternative angle or structure diagram"
    }
  ],

  visual_gap_axes: [
    {
      gap:                  "material structure visualization",
      buyer_value:          "medium/high",
      related_info_units:   ["mat_001"],
      recommendation:       "create simplified cross-section visual",
      evidence_status:      "verified"
    }
  ],

  visual_delta_patches: [
    {
      op:       "modify",
      path:     "image_2.visual_composition",
      old_value: "thickness comparison photo",
      new_value: "45-degree edge view with clean thickness callout and floor contact detail",
      reason:   "P0 competitors overuse flat side-by-side thickness comparison"
    },
    {
      op:    "append",
      path:  "image_2.forbidden_elements",
      value: "generic side-by-side competitor-style thickness chart",
      reason: "avoid visual sameness"
    },
    {
      op:       "modify",
      path:     "aplus_module_1.visual_layout",
      new_value: "full-width hero image with short overlay claim and three icon-supported proof points",
      reason:   "P0 A+ modules mostly use left-image-right-text layouts"
    }
  ],

  anchor_card_opportunity_updates: [
    {
      opportunity_type: "visual_gap",
      content:          "P0 competitors do not visualize material structure clearly",
      suggested_action: "Add cross-section or layered material diagram",
      affected_modules: ["image_5", "aplus_module_2"]
    }
  ],

  content_feedback_to_contract: [
    {
      issue:                  "Visual analysis found buyers may need clearer compatibility explanation",
      affected_module:        "bullet_3",
      recommendation:         "Flag for next Stage 2 review, do not auto-edit text in Stage 4",
      severity:               "medium",
      requires_stage2_review: true
    }
  ]
}
```

### Step 9: 注入 Stage 3 Image/A+ Scripts

```
阶段3 image_script × 10 字段 + Visual Delta Contract

通过 Visual Delta 增强以下字段：
  visual_composition   — 叠加视觉差异化方向
  avoid_pattern        — 追加竞品同质化避坑
  brand_style          — 补全品牌视觉边界
  designer_notes       — 追加阶段4 视觉策略说明

新增 reference_pattern 附件（独立参考卡片，不嵌入字段）
```

### Step 10: 输出 Visual-Enhanced Image/A+ Brief

```
阶段4 输出包 = {

  ① 锚点卡 ⑧ 机会缺口（verified 直接补 / 未验证 backlog）

  ② Visual Delta Contract

  ③ Visual-Enhanced Image Scripts
     · 阶段3 image_script × 10 字段 + Visual Delta
     · 可直接交付设计师或生图工具

  ④ Visual-Enhanced A+ Content
     · 阶段3 A+ Content + Visual Delta

  ⑤ 视觉竞品地图
     · P0 视觉特征对比表
     · 同质化/空白/最佳实践/误导标注

  ⑥ content_feedback_to_contract
     · 阶段4 无权修改的文字模块问题
     · 反馈给下一版 Contract 修订
}
```

## 关键约束

- scope = `visual_enhancement_only`，不碰文案不碰策略
- 未验证信息不进增强版脚本，只进 backlog
- 主图以合规和识别速度为第一优先，差异化适度
- 视觉差异化必须有 P0 数据支撑（同质化 ≥ 50%）
- reference_pattern 只学设计原则，不复制视觉表达
- 所有输出不替代设计师，给出的是方向不是设计稿
- 发现文字模块问题时 → content_feedback_to_contract，不越界修改

---
name: amazon-listing-writer
description: Write or optimize Amazon product listings using the AI Semantic Understanding paradigm. Use when creating new listings, optimizing existing ones, or auditing listing quality from an AI shopping assistant (Rufus/Alexa) perspective. This skill treats every listing sentence as an answer to a buyer question, following modular division (Title/Bullets/Description/Search Terms) with no cross-module keyword repetition.
---

# Amazon Listing Writer — AI语义理解范式

## 概述

用 AI 语义理解范式（而非关键词密度范式）撰写和优化亚马逊 Listing。核心理念：Listing 的每一句话都是在回答一个买家问题，AI 购物助手（Rufus、Alexa Shopping）通过语义匹配做推荐，而非关键词堆砌。

适用场景：
- 从零写新链接
- 优化已有链接
- Listing 质量审计

## 三条核心原则

### 1. 算法变了：AI 语义理解度 > 关键词密度

- 旧逻辑 = 关键词密度竞赛（一个词在不同模块重复出现 3-5 次）
- 新逻辑 = AI 语义理解度（CDQ 罚堆砌，Rufus 靠语义匹配做推荐）
- 实际含义：写自然语句，让 AI 像人一样读懂你的产品，而不是让搜索引擎抓到你

### 2. Listing = 回答买家问题，不是描述产品

- 买家问题 → 直接答案 → 名词短语提取 → 语义关联 → 产品匹配
- Listing 里每一句话都应该是某个买家问题的答案
- "描述产品"思维 → "回答问题"思维

### 3. 一个词只出现一次，放在最对的位置

- 关键词不靠多模块重复堆密度，而靠分层精准布局
- 标题抢核心词，五点抢差异化词，描述抢场景词，Search Terms 收漏网之鱼
- 同一关键词不在标题和五点中同时出现

## 五步写 Listing 框架

### Step 1：信息收集（写之前先问清楚）

| 收集项 | 为什么重要 |
|--------|-----------|
| 买家常问问题 | Listing 每一句话都是在回答一个问题 |
| 量化规格 | AI 对比时优先抓数字，"holds 1200 lbs" 拼得过 "heavy duty" |
| 竞品差评点 | 竞品被骂的地方 = 你的差异化切入点 |
| 品牌调性 | 决定措辞风格（高端/专业/性价比） |
| 目标关键词 | 你希望被哪些词搜到（2-3 个最高意图词） |

**新链接 vs 优化已有链接的区别：**
- **新链接**：买家问题的提取全靠在竞品页面做"逆向分析"——竞品的差评在抱怨什么、竞品 Q&A 里哪些问题没被回答、竞品五点描述在回避什么。这些就是 listing 应该正面回答的问题。
- **优化已有链接**：买家问题从自己的 Review 和 Q&A 中提取——买家反复问什么、差评在抱怨什么、哪些问题 listing 没回答。同时审计现有文案中哪句话在堆关键词而非回答问题。

### Step 2：四类信息自查

写完之后逐条过这四个问题。如果 AI 无法从 listing 中提取这四类信息，它就没法把你推给精准用户：

1. **卖给谁？** (Who) — AI 能提取目标用户画像吗？
2. **在哪用？** (Where) — AI 知道使用场景吗？（workshop, garage, DIY, construction...）
3. **数字在哪？** (Numbers) — AI 能找到量化的规格/容量/尺寸/数量吗？
4. **和竞品有什么不同？** (Differentiation) — AI 能说出差异化理由吗？

### Step 3：模块分工（不重复、不堆砌、各司其职）

**标题：**
- 自然语句，含 2-3 个最高意图词
- 前 80 字符说清"这是什么、给谁用"
- 结构：[What it is] + [Who it's for] + [Key differentiator] + [Quantified spec]
- ≤200 字符，Title Case

**五点（5条）：**
- 每条回答一个买家问题
- 每条量化一个卖点（数字胜于形容词）
- 冒号前缀就是搜索高频词：`RUST PROTECTION: 304 stainless steel construction ensures...`
- 格式：`SEARCHABLE_TERM: quantified benefit statement`
- 每条覆盖不同维度，互不重复
- 10-255 字符，无结尾标点

**描述：**
- 场景化体验叙述，帮买家想象"有了之后的生活"
- 不是参数罗列
- 自然过渡语："Whether you're..."、"Imagine..."、"No more..."
- ≥150 字符，纯文本段落，无 HTML

**Search Terms：**
- 只收前端放不下的变体/同义/长尾词
- 前端出现的词不重复填
- 宁少勿多

### Step 4：AI 安检（8 个问题对照检查）

逐条检查：
1. 产品是什么？AI 能一句话说清吗？
2. 给谁用的？AI 能说出目标用户吗？
3. 解决什么问题？AI 能说出买家的痛点吗？
4. 什么规格？AI 能提取尺寸/材质/容量吗？
5. 有什么不同？AI 能说出差异化理由吗？
6. Review 顾虑是否回应？文案是否预判解决了常见投诉？
7. Rufus 能否自信推荐？如果有买家问"该买哪个"，能推荐这个产品并给出理由吗？
8. 自然语言能否搜到？买家搜"what's a good [产品] for [场景]"，能匹配吗？

每项评级：CONFIDENT / PARTIAL / CANNOT ANSWER

### Step 5：Rufus 改写链（每句话的生成范式）

```
买家问题 → 直接答案 → 提取名词短语 → 接上结果（feature → outcome）
→ 判断放哪个模块 → 标记需验证的声明
```

关键约束：
- 关键词必须自然融入句子，不做逗号分隔堆砌
- 宁少勿多
- 数字胜于形容词
- 一个词只放在最对的位置

## 使用方式

### 写新链接

1. 用户提供：产品名称、类目、核心关键词（2-3个）、已知的规格参数
2. 从竞品页面做逆向分析：提取差评主题、未回答的 Q&A、回避的话题、缺失的量化数据
3. 汇总买家问题清单（至少 8-12 个问题）
4. 按模块分工生成文案（标题、五点、描述、Search Terms）
5. 执行 AI 安检 8 问
6. 输出最终版本 + 质量报告

### 优化已有链接

1. 用户提供：现有 listing 文案（标题+五点+描述）
2. 提取自己的 Review 差评和 Q&A 中的问题
3. 审计现有文案：
   - 哪些买家问题已被回答？
   - 哪些句子在堆关键词而非回答问题？
   - 四类信息是否可被 AI 提取？
   - 模块分工是否正确（描述是否在重复五点？Search Terms 是否重复前端词？）
4. 给出修改后的完整版本
5. 执行 AI 安检 8 问

### 质量审计

1. 用户提供 listing 文案
2. 从 AI 购物助手视角审计
3. 输出：
   - AI 可读性评分（0-100）
   - 模块分工检查（跨模块重复词列表）
   - 四类信息可提取性
   - 合规检测
   - 8 问安检结果
   - 优先修改项

## 输出结构

```
# Listing：[产品名]

## 1. 买家问题清单
（驱动整个 listing 的核心问题）

## 2. 模块分工文案

### 标题
**EN:** [自然语句，前80字符说明是什么+给谁用]
**中文:** [本地化翻译]

### 五点描述
每条标注：回答的买家问题 | 量化数据 | 搜索词前缀

**EN:**
1. SEARCHABLE_TERM: quantified benefit statement
2. ...

**中文:**
1. 关键词前缀：量化好处陈述
2. ...

### 长描述
**EN:** [场景化体验叙述，≥150字符]
**中文:** [场景化体验叙述]

### Search Terms
**EN:** [仅变体/同义/拼写变体]
**中文:** [中文搜索词]

## 3. AI 安检结果
8 项检查逐条结果 + 总体评级

## 4. 质量报告
- AI 可读性评分 / 100
- 模块跨模块重复词
- 四类信息覆盖率
- 合规问题
```

## 关键约束

- 不要逗号分隔的关键词堆砌
- 不要跨模块重复关键词
- 数字胜于形容词（"holds 500 lbs" > "very strong"）
- 自然语句胜于关键词列表
- 每句话回答一个买家问题，否则删掉
- 不凭空编造产品没有的规格/认证/卖点
- 不保证排名、索引或 AI 推荐结果
- 保持品牌调性一致
- 遵守亚马逊合规要求（不出现促销用语、绝对化声明等）

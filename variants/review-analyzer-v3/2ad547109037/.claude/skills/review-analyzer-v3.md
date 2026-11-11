---
name: review-analyzer-v3
description: >
  Amazon VOC deep analysis skill. Produces an 18-chapter interactive HTML report covering:
  user personas, pain point root cause analysis (逐条差评阅读), competitor benchmarking
  (Listing + reviews + Q&A + visual comparison), P0/P1/P2 action matrix, image strategy brief,
  A+ content plan, and CDQ-compliant listing copy. Integrates with Feishu for listing data,
  main images, A+ previews, and Alexa Q&A.
  TRIGGER: user wants to analyze Amazon product reviews, generate VOC reports, do competitor
  analysis, or produce listing/image/A+ deliverables for a product category.
---

# Review Analyzer v3 — Amazon VOC 深度分析

## 核心能力

输入：Excel 评论数据（按品类分 sheet）+ 飞书 Listing/Alexa Q&A 数据
输出：18 章交互式 HTML 报告，结构如下：

### 诊断层（〇~六章）— 看清自己
- 第一屏判断：核心 Thesis + 任务链（从买到用的完整链路，标注每步的翻车风险）
- 洞察总览：覆盖率账本 + 核心判断 + 三直觉
- 数据概览：维度统计（标注信度等级）+ 数据信号
- 用户画像：3 个画像 × 场景 × 核心诉求
- 典型用户解析：3 个用户故事 × 原话锚定
- 卖点验证：Listing 声称 vs 评论实际感知，每个卖点五层分析（核心发现+数据支撑+期望落差+典型原话+用户描述）
- 痛点归因：差评逐条阅读 → 失败模式分类 → 四象限定位 → P1-P4 加权榜 → 每个痛点完整链路（任务→失败→后果+根源+分歧边界+如果改产品/如果改表达）

### 深挖层（七~十二章）— 理解用户
- 评分情感背离分析
- 假好评识别（妥协信号）
- 使用场景 × 痛点交叉分析
- 用户核心任务 JTBD 地图
- 关键词话题聚类
- 购买动机归因链

### 竞品层（十三章）— 看清别人
把自己分析透了再看竞品。五个 Part：
- **Part 1: Listing 学习** — 标题公式提炼 + Bullet 结构逐竞品对比（BOLD引导词/参数前置/规格透明三种模式）
- **Part 2: 评论分析** — 好评亮点→卖点转化 + 全品类差评交叉对比 + 各竞品独有问题×对策
- **Part 3: Q&A 犹豫点** — 全品类高频问题汇总 × 是否已回答 × 行动
- **Part 4: 定位总图** — 评分×评论量×差评率三维 + 五大战略判断
- **Part 5: 视觉对比** — 全品类一览表 + 主图风格对比 + Bullet逐竞品对比 + A+对比 + Gap分析

### 行动层（十四~十五章）— 做决定
- **十四章：潜在机会与差异化** — 基于本品优势和竞品弱点的机会识别（每个机会含核心发现+行动建议+VOC锚点）
- **十五章：改进建议与优先级** — 三栏分类（产品改进/表达优化/防御声明）+ 快速胜利清单 + 决策总结

### 产出层（十六~十八章）— 写方案
- 7 张图策略 Brief（每张图含 VOC 回答的问题、内容方向、文案密度、VOC 锚点、避坑指南）
- A+ 5 模块方案（trust_clarity 策略 + 买家浏览路径设计 + 合规约束）
- CDQ 合规 Listing 文案（Title + Highlights + 5 Bullets + Description + Search Terms + 与原版对比表）

## 报告质量标准

以下技法来自铲型报告的最佳实践，每个新品类报告都应遵循：

1. **"白话"引导语** — 每章开头用 amber blockquote 用大白话解释这章讲什么，降低非技术读者门槛
2. **五层卖点验证** — 核心发现 → 数据支撑 → 期望落差 → 典型原话 → 用户如何描述好处
3. **完整痛点链路** — 任务→失败→后果 + 分歧边界判断 + "如果改产品"vs"如果改表达"双路径方案
4. **Mermaid 四象限痛点图** — 将差评分为 critical_mass / silent_killer / market_signal / noise
5. **insight-box 总结** — 每个大节末尾用 insight-box 提炼关键判断，方便快速浏览
6. **本品/竞品严格分层** — 〇~十二章只谈本品，第十三章集中做竞品。不混在一起对比
7. **review_id 锚定** — 所有原话引用标注 ASIN+星级+review_id，所有统计标注 [全量]/[Deep Mode]/信度等级
8. **数据来源区分** — 区分 [全量打标]（大样本但可能浅）vs [Deep Mode逐条]（小样本但深）vs [飞书数据]（Listing/A+/Q&A）

## 分析方法

### Phase 0：Pipeline 打标（机械层，可选）
运行 `main.py` 自动完成 AI 打标（25 维度标签）。不是必选项——如果已有打标数据可跳过。
- 自动拉取飞书 Listing 和 Alexa Q&A 数据
- 飞书品牌自动识别分辨本品/竞品 ASIN
- 注意：Phase 3 CLI 可能返回短摘要（<3000字），此时会尝试在 `output/*/` 下搜索当前 ASIN 匹配的已有报告加载。如果找不到，需用 Deep Mode 手动生成洞察。

### Phase 1：全量阅读 — 看清自己
逐条阅读评论原文，不做抽样，不依赖 AI 标签。
- 差评（★1-2）全量逐条阅读 → 失败模式归类 → 计数 + review_id 锚定
- 中评（★3-4）全量逐条阅读 → "差一点就五星"的改进信号
- 好评（★5，>100字）全量逐条阅读 → 卖点验证 + 买家用语提取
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

## 前置准备
1. Excel 评论数据放入 `data/`，按品类分 sheet（含 ASIN/评论正文/星级/日期/品牌等列）
2. 飞书 Listing 和 Alexa Q&A 表需在 `.env` 中配置飞书凭据
3. HTML 报告模板和渲染引擎位于 `src/templates/deep-voc/`（`render.py` + `report_template.html` + `meta.json`）

## 触发方式
```
分析[品类名称]的评论
```
按四步法执行：全量阅读 → 竞品交叉 → 综合判断 → VOC 驱动产出。

报告保存至 `output/{品类}-{日期}/深度洞察报告_{品类}.html`。

## 已知限制
- Pipeline Phase 3（CLI 生成洞察）对 54K 字符的大 prompt 几乎总是返回短摘要。已在 `insights_generator.py` 中修复兜底逻辑：不再从项目根目录随机加载 `VOC报告*.md`，改为按当前 ASIN 在 output 子目录中匹配已有报告。
- `src/templates/deep-voc/report_template.html` 当前是铲型报告的完整 HTML（作为 CSS/布局参考），不是纯模板。后续应改为纯数据驱动模板。

# Review Analyzer v3

**基于深度 VOC 与竞品证据的 Amazon Listing 优化系统**

Review Analyzer v3 不是普通的文案生成器。它先逐条分析评论、还原用户任务与失败根因，再结合本品 Listing、竞品、Q&A、图片和 A+ 证据，判断哪些问题应该改产品、哪些应该改页面表达，最后生成可追溯的 Listing、图片和 A+ 优化方案。

默认用途是现有 Amazon Listing 优化；同时提供新品与组套开发分支。

## 核心工作流

```text
评论与补充数据
→ 本品 VOC 深度诊断
→ 场景、任务、痛点与根因分析
→ 竞品 Listing / 评论 / Q&A / 视觉对比
→ 产品改进、表达优化、风险声明决策
→ 图片策略 + A+ 方案 + CDQ 合规 Listing 文案
```

核心原则：最终页面内容必须能追溯到产品事实、买家需求或竞品证据，未经验证的功能和卖点不得进入当前 Listing。

## 三种分析意图

| analysis_intent | 适用场景 | 主要产出 |
|---|---|---|
| `listing_optimization` | 优化现有链接、文案、图片或 A+ | 19章报告、图片策略、A+方案、Listing文案 |
| `product_development` | 新品定义、SKU或组套开发 | 新品机会、组套架构、样品验证计划 |
| `both` | 同时优化老链接并寻找新品机会 | 共享诊断，两个产出分支严格隔离 |

用户未指定时默认使用 `listing_optimization`。

## 核心能力

- 评论库样本逐条深读，而不只做关键词命中或标签汇总
- 用户画像、典型故事、确定性场景和 JTBD 任务分析
- 差评失败模式、痛点四象限、根因链和 P0/P1/P2 行动矩阵
- 本品与竞品评论严格分层，避免竞品信号污染本品统计
- 竞品 Listing、评论、Q&A、主图、Bullet 和 A+ 对比
- 飞书 Listing、主图、A+ 预览和 Alexa Q&A 集成
- Title、Highlights、Bullets、Description、Search Terms 优化
- 7张图片策略 Brief 与5模块 A+ 内容方案
- 产品事实、评论/Q&A、竞品三条证据链验证
- 父体评论去重、子体证据边界和 review_id 原文锚定
- 购物篮、人口统计、搜索查询和搜索目录补充证据
- 新品机会、组套架构与样品验证的可选开发分支

## 19章报告结构

- 〇至六章：本品诊断——数据、画像、卖点、痛点与根因
- 七至十二章：深挖——场景、任务、话题与购买动机
- 十三章：竞品——Listing、评论、Q&A、定位与视觉对比
- 十四至十五章：决策——机会、差异化与行动优先级
- 十六至十八章：执行——图片、A+ 与 CDQ 合规 Listing

## 快速开始

### 1. 准备数据

将评论 Excel 或 CSV 放入 `data/`。建议至少包含 ASIN、评论正文、星级、日期和品牌字段。

如需飞书数据，在 `.env` 中配置相应凭据。

### 2. 运行现有 Listing 优化

```bash
python main.py data/reviews.xlsx --analysis-intent listing_optimization
```

### 3. 新品或组套开发

```bash
python main.py data/reviews.xlsx --analysis-intent product_development
```

### 4. 两个方向同时分析

```bash
python main.py data/reviews.xlsx --analysis-intent both
```

### 5. 使用补充数据

```bash
python main.py data/reviews.xlsx --supplemental-dir data --supplemental-mode semantic_only
```

补充数据默认只提取语义和任务信号，不使用 CTR、CVR、销量或销售额推断需求优先级。

## 主要产出

报告默认保存到：

```text
output/{品类}-{日期}/
├── 深度洞察报告_{品类}.html
├── image_strategy_brief.json
├── aplus_content_plan.json
├── listing_copy.json
└── analysis_findings.json
```

新品开发模式还会生成：

```text
product_development_brief.json
bundle_architecture.json
prototype_validation_plan.json
```

概念或样品阶段不会直接生成可发布新品 Listing；只有验证门通过并选定目标 SKU 后，才生成独立的新品图片、A+ 和 Listing 候选文件。

## 与 Listing Generator 的关系

`listing-generator` 主要从关键词、产品属性和市场结构出发生成完整 Listing。

`review-analyzer-v3` 主要从真实评论、Q&A、本品与竞品证据出发，诊断现有页面的问题并决定应该怎么改。它可以向 Listing Generator 输出结构化 Buyer Signal，但自身重点是 VOC 证据、优化决策和可追溯性。

## 项目结构

```text
review-analyzer-v3/
├── main.py                         # CLI 入口与流程编排
├── SKILL.md                        # 项目工作流说明
├── data/                           # 输入数据
├── output/                         # 报告与结构化产出
├── tests/                          # 自动化测试
├── references/                     # 标签体系与参考规范
└── src/
    ├── templates/deep-voc/         # 19章 HTML 模板与渲染
    ├── image_strategy/             # VOC → 图片策略
    ├── aplus_strategy/             # VOC → A+ 方案
    ├── listing_generator/          # VOC → Listing 文案
    ├── visual_gap/                 # 竞品视觉 Gap
    └── product_development/        # 新品与组套开发分支
```

## 定位边界

- 输出是“VOC 驱动的 Listing 优化假设”，不承诺经营结果。
- 评论库如果是分层或定向样本，不得把样本比例解释为真实故障率或市场发生率。
- 本品 Listing 只能证明产品事实或卖家主张，不能单独证明买家重要性。
- 新品概念、未来组件和未经验证的功能不得混入当前产品 Listing。

## 技能规则维护

项目内的 `SKILL.md` 是唯一主版本；工作区
`.agents/skills/review-analyzer-v3/SKILL.md` 是 Codex 使用的同步副本。
不要分别编辑两份文件。

修改主版本后同步：

```bash
python tools/sync_skill.py --sync
```

检查是否一致：

```bash
python tools/sync_skill.py --check
```

## 许可证

MIT License

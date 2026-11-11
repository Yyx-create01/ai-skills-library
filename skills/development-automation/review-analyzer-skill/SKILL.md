---
name: review-analyzer-skill
description: |
  Agent 原生的电商评论深度分析工具。
  支持22维度智能标签、14章深度洞察报告、简约可视化看板。
  Phase 3 双模式：CLI 自动生成 / AI 深度分析（按模型能力自动适配）。
  用户只需将评论数据文件放入 data/ 文件夹即可开始分析。

  当用户需要以下功能时触发：
  - 分析电商产品评论（Amazon等平台）
  - 从评论中提取用户画像、痛点和VOC（客户之声）
  - 生成产品洞察报告和机会点分析
  - 生成可视化分析报告

  触发关键词：电商评论分析、评论分析、竞品分析、用户洞察、VOC分析、产品优化、市场调研、评论数据挖掘
license: MIT
allowed-tools:
  - bash
---

# Review Analyzer Skill — Agent 原生版

AI驱动的电商评论深度分析工具，Agent原生设计，任何主流AI Coding Agent均可运行。

## 核心特性

- **22维度智能标签系统**: 人群/场景/功能/质量/服务/体验/市场/情感
- **14章深度洞察报告**: 洞察总览→用户画像→卖点痛点→改进建议→行动仪表盘→数据附录
- **简约可视化看板**: 清晰直观的设计，适合亚马逊运营日常使用和数据汇报
- **Phase 3 双模式**: CLI 自动生成（快速） / AI 深度分析（高质量），按模型能力自动适配
- **零配置数据接入**: 用户只需将评论 CSV 文件放入 `data/` 文件夹即可开始分析

## 快速开始

### 环境准备

```bash
pip install pandas jinja2 requests python-dotenv tqdm
```

### 数据输入方式

将评论数据文件放入 `data/` 文件夹，支持 CSV 格式：

```bash
# 将评论 CSV 文件放入 data/ 目录，然后运行
python3 main.py "data/你的评论文件.csv" --max-reviews 100 --creator "AI Assistant"
```

## 工作流程

### Phase 3 双模式说明

Phase 3（洞察报告生成）提供两种模式，按模型能力自动适配：

#### 🤖 CLI 模式（Phase 1-4 全自动流水线）

```
Phase 1 打标 → Phase 2 画像 → Phase 3 CLI 生成 MD → Phase 4 模板生成 HTML
```

- **原理**: 组装 ~33000 字符统计 prompt → `claude --print` → 等待 CLI 返回 Markdown
- **优点**: 全自动，无需人工介入
- **缺点**: CLI 子进程在复杂任务下倾向于返回 ~700 字摘要，报告内容空洞
- **适用**: 快速扫描、批量跑多个产品、模型能力不足以做交叉分析时

#### 🧠 Deep 模式（AI 深度分析，推荐）

```
Phase 1 打标 → Phase 2 画像 → AI 直接读取打标 CSV → 交叉分析 → 生成含 Chart.js 的 HTML
```

- **原理**: AI 直接读取 Phase 1-2 输出的打标数据和统计摘要，进行以下深度分析：
  1. 频次统计 + 多维度交叉对比
  2. 负面评论全文阅读 → 提取共同模式 → 归因
  3. 正面长评论提取 → 用户原声引用 → 卖点验证
  4. 评分-文本背离检测（5★ 写差评、4★ 大段夸赞）
  5. 标签污染纠偏（如"材质差"标签实际指包装问题）
  6. 时间趋势分析（产品在变好还是变差）
  7. 竞品结构化对比
  8. 改进建议 P0/P1/P2 分级 + ROI 预估
- **输出**: 含 Chart.js 交互图表、KPI 卡片、用户画像面板、原声引用的完整 HTML 报告
- **适用**: 需要真正有洞察力的报告、面向决策者汇报
- **参考示例**: `output/BHT/深度洞察报告.html` 和 `output/焊锡/深度洞察报告.html`

#### 模式选择逻辑

| 条件 | 默认模式 | 可覆盖 |
|------|:--:|:--:|
| 使用 Claude Opus / Sonnet 4.x 等高能力模型 | **Deep** | 用户可说"用 CLI 快速扫一下" |
| 使用 Haiku 等轻量模型 | CLI | 用户可说"做深度分析" |
| 用户明确说"深度分析""详细报告" | **Deep** | — |
| 用户说"快速扫一下""先看看" | CLI | — |
| 批量分析多个产品 | CLI（首轮） | 挑重点产品做 Deep |

### 第一步：收集参数

❗ **必须使用 AskUserQuestion 工具依次收集**，严禁跳过或猜测用户意图。

**Q1: 分析数量**（必须）
- "全部 (推荐) - 最全面分析"
- "100条 - 平衡速度与质量"
- "50条 - 快速预览结果"

**Q2: 生成可视化看板**（可选）
- "是 — 生成HTML可视化看板（推荐）"
- "否 — 仅生成数据和Markdown报告"

**Q3: 报告署名**（⚠️ 仅当 Q2 选择了"是"时才触发此问题）
- "默认：AI Assistant"
- "我想自定义署名"

**Q4: Phase 3 分析模式**
- "深度分析 (推荐) — AI 交叉挖掘，生成含图表的完整 HTML 报告"
- "CLI 快速模式 — 全自动流水线，适合快速扫描"

### 第二步：执行分析

#### 路径 A：CLI 模式（全自动流水线）

```bash
# Phase 1-4 全部由脚本自动完成
python main.py "<CSV文件路径>" \
  --max-reviews <数量> \
  --creator "<署名>"
```

#### 路径 B：Deep 模式（Phase 1-2 自动 + AI 深度 Phase 3）

```bash
# Step 1: 跑 Phase 1-2 自动打标和画像聚类
python main.py "<CSV文件路径>" \
  --max-reviews <数量> \
  --creator "<署名>"
# 这一步会输出 评论采集及打标数据_{ASIN}.csv

# Step 2: AI 读取打标 CSV，执行深度分析：
#   - Python 统计所有维度的频次分布
#   - 提取负面评论全文 → 找共同模式 → 归因
#   - 提取正面长评论 → 用户原声 → 卖点验证
#   - 评分-文本背离检测
#   - 交叉维度分析（标签污染纠偏）
#   - 时间趋势分析
#   - 竞品结构化对比
#   - 改进建议 P0/P1/P2 分级 + ROI 预估
#
# Step 3: AI 生成含 Chart.js 交互图表的完整 HTML 报告
#   输出到 output/{产品名}/深度洞察报告.html
```

### 第三步：展示结果

| 输出文件 | 路径 | 说明 |
|---------|------|------|
| 打标数据 CSV | `output/{产品名}/评论采集及打标数据.csv` | 22维度标签，CLI/Deep 共用 |
| CLI 洞察报告 MD | `output/{产品名}/分析洞察报告.md` | CLI 模式产出 |
| 可视化看板 | `output/{产品名}/可视化洞察报告.html` | HTML 看板，含 Chart.js 交互图表 |
| **深度洞察报告** | `output/{产品名}/深度洞察报告.html` | **Deep 模式产出** |

## 参考资料

- CSV格式要求: [references/csv_format.md](references/csv_format.md)
- 22维度标签: [references/tag_system.md](references/tag_system.md)
- 故障排除: [references/TROUBLESHOOTING.md](references/TROUBLESHOOTING.md)

# 评论深度分析Skill

<div align="center">

![Review Analyzer](assets/banner.png)

# Review Analyzer Skill

**一款适用于多场景评论内容的AI深度分析工具**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![English](https://img.shields.io/badge/lang-English-blue.svg)](README_EN.md)
[![中文](https://img.shields.io/badge/lang-中文-red.svg)](README.md)

**14章深度洞察报告 | 简约可视化看板 | Agent原生架构**

</div>

---

## 项目简介

Review Analyzer Skill 是一款 **Agent 原生** 的多场景评论内容深度分析工具，适配 Claude Code、OpenCode 等主流 AI Coding Agent。用户只需将评论数据文件放入 `data/` 文件夹即可开始分析，零 API Key 即可运行。

### 工作流程

```
数据输入: 将评论 CSV 文件放入 data/ 文件夹
     ↓
Phase 1: AI 深度打标（并发4，22维度标签）
Phase 2: 用户画像识别（3-4个画像，3正+3负黄金样本）
Phase 3: 洞察报告生成（14章结构化报告）
Phase 4: 统一输出（MD 报告 + HTML 看板）
```

---

## 核心特性

### 📊 22维度智能标签

全面覆盖评论信息的8大维度：

```
人群维度 (4): 性别、年龄段、职业、购买角色
场景维度 (1): 使用场景
功能维度 (2): 满意度、具体功能
质量维度 (3): 材质、做工、耐用性
服务维度 (5): 发货速度、包装质量、客服响应、退换货、保修
体验维度 (4): 舒适度、易用性、外观设计、价格感知
市场维度 (2): 竞品对比、复购意愿
情感维度 (1): 总体评价
```

### 🎨 简约可视化看板

**可直接用于工作汇报**的 HTML 报告，设计简洁清晰，包含交互式 Chart.js 图表和关键数据卡片，适合亚马逊运营日常使用。

### 📋 14章深度洞察报告

1. 洞察总览（核心判断 + 战略方向 + 市场定位）
2. 核心用户画像（多维度画像 + 核心诉求 + 原声引用）
3. 核心卖点与价值验证（数据支撑 + 用户原话）
4. 主要痛点与负面归因（严重性 + 瀑布效应 + 行动建议）
5. 改进建议与优先级（P0/P1/P2 + 预期收益）
6. 潜在机会与差异化（数据 + 建议）
7. 典型用户深度解析
8-12. 深度内容章节
13. 行动决策仪表盘
14. 数据附录

### 📦 多格式输出

| 输出 | 格式 | 说明 |
|------|------|------|
| 打标数据 | CSV | 原始评论 + 22维度标签 |
| 洞察报告 | Markdown | 14章深度分析 |
| 可视化看板 | HTML | 简约风格，适合亚马逊运营 |

---

## 系统要求

| 要求 | 详情 |
|------|------|
| **操作系统** | macOS / Linux / Windows |
| **Python** | **3.10 或更高版本**（推荐 3.11.x） |
| **Agent CLI** | Claude Code CLI、OpenCode CLI 等任一 AI Coding Agent |
| **内存** | 建议 4GB+ |

---

## 快速开始

### 方式1：使用 skills.sh 生态安装（推荐）

```bash
npx skills add buluslan/review-analyzer-skill
```

安装后，在 Claude Code 中直接用自然语言调用：

```bash
# 示例1：指定文件分析
请分析这个产品的评论：reviews.csv

# 示例2：描述需求
帮我做一下竞品评论的深度分析
```

### 方式2：手动克隆仓库

```bash
git clone https://github.com/buluslan/review-analyzer-skill.git
cd review-analyzer-skill
pip install -r requirements.txt
```

### 运行参数

```bash
# 将评论 CSV 文件放入 data/ 文件夹，然后运行
python3 main.py data/your_reviews.csv --max-reviews 200

# === 完整参数 ===
python3 main.py data/your_reviews.csv \
  --concurrent 4 \
  --creator "Your Name"

# === 快速重放（跳过打标，从已打标CSV直接执行 Phase 2-5） ===
python3 replay_phase2to5.py output/B09XYZ123-评论分析项目-6.1/评论采集及打标数据_B09XYZ123.csv
```

---

## CSV文件格式要求

工具支持自动模糊匹配列名，CSV文件需包含：

| 必需列 | 可选列名（模糊匹配） |
|--------|---------------------|
| 评论内容 | 内容/评价/body/review/text/comment |
| 评分 | 打分/rating/score/star |
| 时间（可选） | 时间/date/日期/time |

**示例**：详见 `examples/reviews_sample.csv`

---

## 输出示例

运行完成后，将在 `output/` 目录生成以下文件：

### 1. CSV标签数据
```csv
评论内容,评分,性别,年龄段,职业,购买角色,使用场景,满意度...
"The quality is amazing",5,女性,25-34岁,白领,自用,家用办公,高...
```

### 2. Markdown洞察报告
```markdown
# 产品分析洞察报告

## 核心发现
- 用户满意度：92%
- 主要优势：材质优良、设计美观
- 改进建议：优化包装、增强耐用性
...
```

### 3. HTML可视化看板
- 简约清爽设计，适合亚马逊运营汇报
- 交互式 Chart.js 图表
- 动态数据展示
- 创作者署名

---

## 使用场景

### 场景1：产品优化
分析自己产品的评论，发现用户痛点，优化产品功能和设计。

### 场景2：竞品分析
分析竞品评论，了解竞争对手的优势和劣势，寻找差异化机会。

### 场景3：市场调研
批量分析多个产品的评论，了解市场需求、用户偏好和行业趋势。

### 场景4：用户洞察
深度了解目标用户群体，构建精准用户画像，优化营销策略。

---

## 项目结构

```
review-analyzer-skill/
├── main.py                      # 主入口（4 Phase 流程）
├── SKILL.md                     # Agent 指令文件（Claude Code Skill）
├── replay_phase2to5.py          # 快速重放脚本（跳过打标）
├── requirements.txt             # Python 依赖
├── .env.example                 # 环境变量模板
├── src/
│   ├── config.py                # CLI 单一模式配置
│   ├── template_engine.py       # 统一模板引擎（Jinja2 SSR + 共享基座）
│   ├── chart_engine.py          # Chart.js 图表配置生成
│   ├── insights_generator.py    # 14章洞察报告生成（CLI subprocess）
│   ├── output_manager.py        # 输出管理（MD + HTML）
│   ├── report_generator.py      # 报告生成（兼容层）
│   ├── data_fetchers/           # 数据接入层（CSV）
│   ├── prompts/                 # 14章 Prompt 体系
│   └── templates/               # 可视化看板模板
├── assets/                      # 静态资源（3D 头像）
├── examples/                    # 示例数据 + 输出样例
├── tools/                       # 工具脚本
├── references/                  # 参考文档
└── docs/                        # 用户文档
```

---

## 常见问题

<details>
<summary><b>Q1: CSV 文件格式有什么要求？</b></summary>

**A**: CSV 文件需要包含以下列（支持模糊匹配）：
- **评论内容**：内容/评价/body/review
- **评分**：打分/rating/score
- **时间**（可选）：时间/date/日期

详见 `examples/reviews_sample.csv`
</details>

<details>
<summary><b>Q2: 可视化看板是什么样的？</b></summary>

**A**: 采用简约清晰的设计风格，包含交互式 Chart.js 图表、KPI 数据卡片和关键指标展示，可直接用于亚马逊运营日常汇报。看板为独立 HTML 文件，浏览器打开即可查看。
</details>

<details>
<summary><b>Q3: 支持哪些电商平台？</b></summary>

**A**: 理论上支持所有提供评论导出的电商平台：Amazon、eBay、AliExpress、Shopee、淘宝/天猫，以及其他 CSV 格式评论数据。
</details>

---

## 与其他工具对比

| 特性 | Review Analyzer Skill | 其他工具 |
|------|---------------------------|---------|
| **架构** | Agent 原生 Skill | 通常为独立脚本 |
| **API Key** | 零（纯 CLI） | 多数需要 API Key |
| **洞察报告** | 14章深度分析 | 基础统计 |
| **可视化** | 简约风格看板 | 单一模板或无 |
| **数据隐私** | 本地处理，不上传第三方 | 多为在线服务 |

---

## 许可证

本项目采用 [MIT License](LICENSE) 开源许可证。

---

## 技术支持

- **Issues**: [GitHub Issues](https://github.com/buluslan/review-analyzer-skill/issues)

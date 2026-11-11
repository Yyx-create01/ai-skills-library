# Phase 7 — 痛点机理细分（按需触发）

> 触发词："把 P1/P2 细化" / "这个痛点到底是哪里的问题" / "拆一下这个差评"

主报告的痛点榜（Ch5）每行一句话太粗，无法驱动产品改进和文案/做图。Phase 7 将一个粗粒度痛点拆为机理级子类，路由到下游动作。

## 执行流程（7 步）

### Step 1: 预拉取

导出该痛点对应的所有打标评论到本地 JSON。确保每条有 `review_id / brand / ASIN / star / body / tags`。

### Step 2: 设计机理子分类

针对该痛点设计约 6 个互斥且穷尽的机理子类，按"哪里出了问题 / 什么机理失败"命名（非情感标签）。示例：

| 痛点 | 子分类设计思路 |
|------|-------------|
| 产品质量缺陷 | D1 结构断裂 / D2 机构失效 / D3 材料变形 / D4 连接松脱 / D5 表面损伤 / D6 批次QC |
| 使用体验问题 | U1 操作费力 / U2 步骤繁琐 / U3 对位困难 / U4 需额外工具 / U5 说明书不清 / U6 容错低 |
| 材质问题 | M1 生锈 / M2 偏薄偏软 / M3 异味 / M4 掉色 / M5 材质与描述不符 / M6 塑料件廉价感 |

每个子类定义判定边界（两个子类冲突时哪边优先）。

### Step 3: 逐条归类

阅读预拉取的每条评论，分配 `primary`（强制）+ `secondary`（可选）+ `evidence`（原文片段，可通过 ID grep 验证）。

输出 `{pain}-classified.json`。**Σ(子类 count) = 痛点 total**。

### Step 4: 交叉表

从 classified JSON 生成（不是从记忆）：
1. 子类分布表（count / %  / low-star count）
2. 子类 × ASIN 矩阵（≥ Top 5 ASIN）
3. 子类 × 品牌矩阵
4. 现有标签 × 子类（看粗标签怎么拆）

### Step 5: 归因 + 下游路由

每个子类标注 `attribution`（哪里的问题），按路由表分配 `downstream`：

| attribution | downstream |
|------------|-----------|
| 产品结构 / 材料 / 制造缺陷 | 产品要修；做图正面回应；文案不可掩盖 |
| 规格表达 / Listing / 图文不符 | 文案+主图可直接解决 |
| 安装预期 / 使用体验 / 操作流程 | 步骤图+视频+Rufus QA 降低误用 |
| 制造一致性 / QC | QC 边界化：quality-tested，不承诺零缺陷 |
| 夸大 / 虚假宣传 | 撤过度claim，用条件化真实claim替代 |

### Step 6: 输出

- `{pain}-analysis.md` + `{pain}-analysis.html`：该痛点的完整细分报告
- **双语审计 CSV**：`id / 大类 / 子类 / brand / ASIN / star / EN-title / EN-body / 中文标题 / 中文正文`，UTF-8-BOM。英文列直接来自原始 JSON（零 LLM 编造空间），中文列逐行翻译。

### Step 7: 回写 SSOT + 主报告

- `analysis_findings.json` 中增加 `pain_themes[Pn].subthemes[]`（additive，不修改现有 key）
- 主报告 Ch5 后插入「机理细分战略读出」段：一句话分清哪些产品必须修、哪些靠文案/做图赢、哪些是 QC 及格线、该打哪个品牌/ASIN（震中）
- 降级声明更新"Phase 7 是否已做"

## QC 闸门

- [ ] classified total = 痛点 total
- [ ] 子类 Σ = total
- [ ] 品牌计数 = baseline
- [ ] 每条 id ∈ source JSON
- [ ] 报告每条引文可 grep 验证
- [ ] SSOT 变更仅为 additive（备份 diff 确认）
- [ ] 主报告含「机理细分战略读出」段

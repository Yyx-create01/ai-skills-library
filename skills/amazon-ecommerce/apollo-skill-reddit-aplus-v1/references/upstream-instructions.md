> 原作者入口存档。仅供核对来源和操作细节；本库调用以当前 SKILL.md 与 article-notes.md 的修订边界为准。

---
name: apollo-skill-reddit-aplus-v1
description: 把一批 Reddit 讨论数据，经五个步骤走成可用于亚马逊 A+ 的图片方案：①整理消费者问题面（不是词表）②定卖点与人群（含回原文找反证）③建立视觉系统与设计令牌 ④规划 A+ 图片内容与模块分工 ⑤生成出图提示词并逐张质检。当用户说「Reddit 调研怎么变成 A+ 图片」「从消费者讨论做视觉系统」「A+ 图片先回答哪个问题」「设计令牌」「A+ 五张图怎么分配卖点」时使用。无 JEV / 无绘图 API key 也能跑通全流程（降级并明确说明哪些结论没有产生）。
---

# Reddit 调研 → A+ 图片（五步）

## 这个 Skill 解决什么

Reddit 调研的常见失败不是「抓不到数据」，而是三处断链：

1. 把 Reddit 高频词直接当卖点（甚至当关键词投放）—— 讨论热度 ≠ 亚马逊搜索流量；
2. 卖点清单做出来了，但不知道该放到哪张图、先回答哪个问题；
3. 图片一张张交给设计师/AI 单独出，风格、配色、品牌锚点各走各路。

本 Skill 用一条可检查的流水线把「讨论文本 → 问题面 → 卖点与人群 → 视觉系统 → 图片任务 → 出图与质检」串起来。每一步都有落盘产物，后一步只读前一步的结果，任何一步被否都能单独重跑。

## 五步与产物

| 步骤 | 命令 | 产物 | 核心判断 |
|---|---|---|---|
| ① 整理消费者问题 | `scripts/step1_questions.py` | `01_questions.md / .json` | 用「问题面」（独立文档数）排序，不用词频 |
| ② 定卖点与人群 | `scripts/step2_positioning.py` | `02_positioning.md / .json` | 每条卖点必须能追溯到原始讨论 + 产品事实 |
| ③ 建视觉系统 | `scripts/step3_visual.py` | `03_visual_system.md` + `design_tokens.json` | 配色是卖点推理的延续，写进令牌才能被检查 |
| ④ 规划 A+ 图片内容 | `scripts/step4_aplus_plan.py` | `04_aplus_plan.md / .json` | 每张图只回答一个买家问题 |
| ⑤ 出图与质检 | `scripts/step5_image_qa.py` | `05_image_prompts.md`、`05_qa_checklist.md` | 逐张验收，不靠「看起来差不多」 |

一次跑完：`python3 run_all.py --demo`（或 `--input <目录> --out <目录>`）。

## 输入要求

`--input` 目录下放三个文件：

**`reddit_posts.json`** — 讨论帖数组
```json
[{"id":"p001","title":"...","selftext":"...","score":236,"subreddit":"catfood","num_comments":42,
  "comment_total_shown":42,"created":"2026-05-02"}]
```
`comment_total_shown` 是**页面显示的评论总数**，用于算覆盖率；没有就不算，报告里标「未提供」。

**`reddit_comments.json`** — 评论数组
```json
[{"id":"c001","post_id":"p001","body":"...","score":12}]
```

**`product_facts.json`** — 产品事实（这一步决定「能说什么」，不能靠推测）
```json
{"brand":"...","category":"...",
 "moisture_pct":78,
 "protein_sources":["rabbit"],
 "chicken_free":true,
 "mineral_disclosure":{"phosphorus_pct":0.22,"source":"批次检测 2026-08"},
 "urinary_support":{"claim_allowed":false,"rationale":"OTC 粮不得表达为处方替代"},
 "storage_note":"开封后冷藏 3 天",
 "palatability_evidence":""}
```
字段缺失 = 该卖点自动降级成「⚠️需核实」，不会凭空生成。

可选：
- `--taxonomy config/taxonomy.json` — 问题面词表（换品类必须换这份，默认是宠物食品示例）
- `--counter-evidence counter_evidence.json` — 回原文找的反证记录
- `--jev` — 用 JEV 做语境判定（无 key 时自动降级并明说）

## 关键规则（踩过的坑，别重犯）

1. **Reddit 原话不是关键词**。本 Skill 只把 Reddit 当「说服层」信息源（Listing 文案 / 图片卖点 / A+ 模块），绝不把原句当投放词。要投必须先翻译成属性词，再回 ABA / SQP 验量——那一步不在本 Skill 内。
2. **成分词和症状词不能放一起比**。`chicken` 是成分词，会出现在配方对比、推荐、成分表里；`urinary` 是症状词，指向集中。按词频排会让常见成分词顶到卖点第一位。
3. **机会点必须回原文找反证**。交集规模一小、评论区一句「XX 已经有水解蛋白泌尿处方粮」，就足以推翻「市场空白」的说法。没做反证检查的机会方向，报告里一律标「未验证」。
4. **主标题只能放排第一的卖点**。第一版五张图全部被否，就是因为主标题放了词频最高的那个卖点。
5. **主图不加文字和角标**。亚马逊主图有类目规范，调研结论不能直接做成主图角标。
6. **AI 出图会画错事实**。生肉被画成带爪的肢体、成分被画出不该有的原料——提示词必须写负面约束，出图后逐张核对「图里出现的每样东西是否真的存在于产品事实里」。
7. **医疗边界**。OTC 粮不得表达成处方粮替代；涉及疾病/结晶/堵塞，只写日常营养支持并提示遵兽医诊疗。
8. **设计令牌只能约束可配置项**。色值、字体、锚点能对齐，AI 仍可能色偏和字形崩，必须⑤再查一遍。

## 验收标准（交付前自查）

- [ ] 问题面排序不是词频排序（若两者一致，报告里要说明为什么）
- [ ] 每条卖点都有「数据依据 + 产品事实字段」两列，缺一列的不许进图片
- [ ] 至少有一条被 ⛔ 挡掉的卖点（说明合规闸门在工作）
- [ ] 机会方向标注了反证检查状态
- [ ] 5 张图每张只有 1 个主问题，标题 ≤14 字
- [ ] `design_tokens.json` 的正文色与背景对比度 ≥4.5
- [ ] QA 清单覆盖：尺寸、色值、锚点、事实、文字可读性、平台规范

## 目录

```
apollo-skill-reddit-aplus-v1/
├── SKILL.md
├── README.md
├── requirements.txt
├── run_all.py
├── scripts/          # 五个步骤 + common.py
├── config/           # taxonomy.json（问题面词表）、aplus_modules.json（A+ 模块库）
├── references/       # method.md 方法论、qa-checklist.md 逐张验收清单
└── demo/             # 合成脱敏样例 + 预期产物
```

## 依赖

仅用 Python 3 标准库；`Pillow` 可选（只有 `step5 --images` 抽样色值时才需要）。

## 免责

demo 语料为**合成样例**，仅用于跑通流程；文中任何数字都不代表真实市场研究结论。真实项目请用自己抓取的 Reddit 数据，并如实交代抓取口径与覆盖率缺口。

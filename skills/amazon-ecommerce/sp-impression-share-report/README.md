> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# SP 曝光份额报表分析 · Skill 包

**用途**：把 Amazon SP「搜索词曝光份额报表」(Sponsored Products Search Term Impression Share Report)
自动处理成完整分析报告 —— 词级透视、反推曝光池、覆盖率体检、四原型分组、证据分级，
并产出可发布的公众号文章 + 白底极简配图 + 飞书文档。

---

## 安装（可选，一条命令）

本包**未安装**。想让它自动触发，放进 Hermes 的 skills 目录：

```bash
cp -r ~/Desktop/SP曝光份额Skill包 ~/.hermes/skills/domain/sp-impression-share-report
```

或打包里的目录名改成 skill 名后放进 `~/.hermes/skills/`（任何子目录都行）。
放好后**不用重启**，下次对话就能自动加载。

> ⚠️ 不放进去的话，它只是一份文件 —— 我不会自动触发，你得每次提醒我用它。

---

## 用法

### 快速自检（30 秒）

```bash
python3 scripts/sp_search_term_is_analyze.py "<报告.csv>" --check
```

核对 4 条：行数 vs 词数 / IS·ISR 唯一性 / IS 量纲 / 透视对账。
**PASS 才往下做**（退出码 0）。

### 完整分析

```bash
python3 scripts/sp_search_term_is_analyze.py "<报告.csv>" --out "<输出目录>"
```

产出 `<输出目录>/搜索词透视表_含反推大盘.csv`，并在终端打印全套读数：
透视核对 / 分档覆盖率 / 过度投放检查 / 曝光质量 / 市场地位四象限 / 覆盖缺口五分位 /
三类战场明细 / 排名断崖 / **同词行数分布** / 资源错位 / 竞价机会 / 卡方检验。

**依赖**：`pandas` + `numpy`（**不需要 scipy**，卡方与 CI 都手算）。
macOS 上可直接用 `~/.hermes/hermes-agent/venv/bin/python3`。

---

## 目录结构

```
SP曝光份额Skill包/
├── SKILL.md                              ← 主文件（触发条件 + 三步流程 + 红线）
├── references/
│   ├── methodology.md                    ← 四层框架 / 三问 / 四原型 / 五步 / 证据分级
│   ├── pitfalls.md                       ← 字段坑 / 透视顺序 / 措辞纪律 / 红线
│   ├── report-and-writing.md             ← 报告骨架 + 公众号写法（含"去 AI 感"密度指标）
│   └── feishu-delivery.md                ← 飞书 docx 建/改/换图（含 7 个实测坑）
├── scripts/
│   └── sp_search_term_is_analyze.py      ← 分析引擎（已验证跑通，276→319 行）
└── templates/
    ├── report_template.md                ← 交付报告骨架（填空即用）
    ├── build_figures.example.py          ← 白底极简出图脚本（真实跑通过的 7 张图）
    ├── qa_render.py                      ← 渲染质检（越界 / 压页脚 / 段内文字裁切）
    └── rebuild_all.sh                    ← 一键：出图 → 质检
```

---

## 三条最容易被违反的红线

1. 🔴 **同一个词放在多个投放里不会产生内部竞争** ——
   Amazon 不让同一广告主自己跟自己竞价（系统择优/合并展示）。
   **禁止**写"内部竞争 / 自己跟自己抢 / 同一个竞价池"，**禁止**拿"CPC 随活动数上升"当证据
   （那是混淆：大词本来就贵）。只能当**描述性统计**用。
2. 🔴 **措辞用「SP 广告曝光池」，禁用「市场规模 / 搜索量」** —— 分母含广告位倍数，≠ 搜索量。
3. 🔴 **缺盈亏平衡 ACoS 就写"过度投放判定不了"** + 给敏感性表，别硬下结论。

---

## 一句话定位（决定所有措辞）

**这是一份「竞争位置诊断」，不是一份「预算审计」。**
它回答「我们在这个市场里站住了没有」，不是「这钱花得值不值」。

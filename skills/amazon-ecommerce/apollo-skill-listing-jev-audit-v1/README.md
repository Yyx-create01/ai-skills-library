> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# Listing 自动审核 Skills

给一条（或一批）Amazon Listing 做体检：**能写成规则的由代码判死结论，写不成规则的交给 JEV 判并给置信度**，最后给你一份能照着改的清单。

## 它回答什么问题

- 我的标题超 75 字符了吗？超了多少？
- 标题里是不是在重复说同一件事（Christmas Tree / Xmas Tree / Artificial Tree）？
- 规格是不是全塞进标题了，该不该迁到 Highlights？
- 有没有踩到绝对化用语、难兑现的宣称这类合规风险？
- 一批 ASIN 里，最该先改哪几条？

## 它不是评分系统

不给加权总分，只给三样：

| 输出 | 含义 |
|---|---|
| **红线** | 客观违规，必须改（超限、违禁词、硬规则失败） |
| **该改的** | 改了收益最大的几项，按杠杆排序 |
| **不用管** | 没区分度的维度，明确告诉你别浪费时间 |

理由：Amazon 从未公开过 Listing 质量的评分权重，市面上流传的百分比都是第三方推测；把没区分度的维度和有区分度的维度加权，等于用噪声稀释信号。

## 快速开始

### 1. 先看它长什么样（不需要任何 key）

```bash
python3 scripts/audit_listing.py --demo --no-jev
```

自带一份示例 Listing，跑完你会看到 12 项硬规则的逐项结论 + 红线 + 该改清单。

### 2. 审计你自己的 ASIN

```bash
# 装依赖（抓取要用；只跑 --demo 可以不装）
pip3 install -r requirements.txt

# 抓一条
python3 scripts/fetch_listing.py B0XXXXXXXX --out my.json

# 判它
python3 scripts/audit_listing.py --json my.json --no-jev
```

**不想让它联网抓**也行：把标题、五点、图片数、属性手动填进一份 JSON（照 `demo/demo_listing.json` 的字段），直接 `--json` 喂进去。

### 3. 想加语义层（冗余度 / 属性堆砌 / 宣称风险）

这三项写不成规则，要用 JEV 决策模型判。在包目录下放一个 `.env`，写上你的 key（变量名 `TYPESAFE_API_KEY`），然后去掉 `--no-jev`：

```bash
python3 scripts/audit_listing.py --json my.json
```

没有 key 也能跑，脚本会自动降级成只跑硬规则层，并在输出里明说「这三项本次没有结论」——不会用假数据糊弄你。

## 输出怎么读

- **硬规则 10/12** —— 客观项，没过就是没过，直接照着改
- **冗余度 0.79** —— 越高越可能在同一标题里重复说一件事，删掉重复段通常顺带把字符数降下来
- **属性堆砌 6.94（置信 0.58）** —— 分数高说明规格塞太满，该迁到 Highlights
- **置信度 < 0.5** —— 模型自己没把握，只当线索，不算结论
- **分级 A / C / D** —— 只看红线：A 无红线、C 一项、D 多项。跟质量高低无关

## 抓不到页面怎么办

1. 报 403 / 验证码 / 内容为空 → 加代理：`--proxy http://127.0.0.1:7897`
2. 需要 JS 懒加载区块 → 换浏览器模式：`--browser`（需另装 playwright）
3. 都失败 → 手动填 JSON，判的部分完全不受影响

## 边界（先说清，免得误用）

- **只读前台公开数据**：不登录卖家后台、不调任何第三方服务商接口。
- **后台属性完整度、Listing Quality Dashboard 的建议，抓不到** —— 这类项一律标「需后台核」，绝不猜。
- 它只告诉你哪里有问题、该怎么改；**不改你的后台设置，也不代写 Listing**。

## 目录

```
README.md            本文件
SKILL.md             给 AI Agent 读的技能说明（可忽略）
requirements.txt     抓取层依赖
scripts/fetch_listing.py   抓前台页面 → listing.json
scripts/audit_listing.py   审计 → 控制台报告 + audit_results.json
demo/demo_listing.json     示例数据
references/method.md       12 项判据 + JEV 提示词的原文口径
```

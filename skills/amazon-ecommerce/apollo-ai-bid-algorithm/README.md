> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# 阿波罗 AI 调价算法 · Skills 包

一句话：**出价 = 目标 ACoS × 转化率 × 客单价**。目标 ACoS 你自己定，客单价后台有，
唯一要预测的是转化率 —— 这个包就是用滑动窗口把转化率估准，再回代公式算出该出的价。

## 30 秒跑通

```bash
cd apollo-ai-bid-skill

# 1) 先跑示例数据，看输入输出长什么样
python3 scripts/bid_model.py --in data/sample_targeting_30d.csv --target-acos 0.25 --out out/

# 2) 换成自己的数据（同结构 CSV）
python3 scripts/bid_model.py --in 你的报表.csv --target-acos 0.30 --out out_mine/
```

**零依赖**：只需要 python3，不用装 pandas / numpy / 任何库。

## 输入格式

一行 = 一个投放 × 一天，至少 30 天：

```csv
date,target,impressions,clicks,orders,spend,sales,price,current_bid
2026-09-19,kw_exact_water_flosser,1200,42,3,31.50,89.97,29.99,0.75
```

必需：`date / target / clicks / orders / price`。
`price`（客单价）、`current_bid`（当前出价）在该投放每行重复即可。

## 输出

- `out/bid_suggestions.csv` —— 每个投放的建议价与动作（上调 / 下调 / 维持 / 继续观察）
- `out/summary.json` —— 本次运行口径，交方案时一起给，对方能复核

## 三层护栏（默认已开）

1. **贝叶斯收缩**：样本少时往大盘 CVR 收，避免「100 点击 0 单 → 出价打到地板」
2. **绝对上下沿**：`--min-bid 0.10 --max-bid 5.00`，可改
3. **单次幅度 ≤ ±15%**：公式要翻倍也不会一天跳到位，给系统学习期

## 自检

```bash
python3 scripts/selftest.py
```

11 项检查全 PASS 返回 0。改算法、改参数之后先跑它。

## 目录

```
apollo-ai-bid-skill/
├── SKILL.md                  算法思路、使用场景、四个边界
├── README.md                 本文件
├── scripts/bid_model.py      核心算法
├── scripts/make_sample_data.py
├── scripts/selftest.py
├── data/sample_targeting_30d.csv
├── out/                      示例输出
└── references/formula.md     公式推导与参数口径
```

## 数据说明

`data/sample_targeting_30d.csv` 是**纯合成数据**（随机种子 20261019），
5 个投放 × 30 天，只用来验证流程跑得通，不代表任何真实账户表现。

阿波罗 · 亚马逊广告 AI Agent

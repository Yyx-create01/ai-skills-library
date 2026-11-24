> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# 搜索词意图拆分 Skills

把一份亚马逊搜索词报告，拆成**买意图 / 逛意图 / 待定**三堆，再导出三张能直接照着动的清单：

- **投放词表** —— 该沉淀到精准/词组，或该放量的词
- **否定词表** —— 同时满足「逛意图 + 0 单 + 花费过止损线 + 点击够样本」的词
- **观察表** —— 数据不足、品牌词、待定池、逛词未达止损

每一行都写清**命中了哪条词根、凭什么这么判、下一步做什么**。不改出价、不自动否词。

---

## 一、先跑演示（不用自己的数据）

```bash
python3 demo/make_demo.py          # 生成一份脱敏演示报告（数字是编的）
python3 scripts/intent_split.py --demo
```

跑完在 `out_demo/` 里能看到：

```
out_demo/
├── 00_summary.md                  原始行数 / 聚合词数 / 保留率 / 三张清单的条数和金额
├── 01_target_words.csv
├── 02_negative_words.csv
├── 03_watchlist.csv
└── intent_split_three_lists.xlsx    （装了 openpyxl 才有）
```

演示数据跑出来的参考结果：173 行 → 103 个去重词 → 打标池 80 个（保留率 77.7%），
买 31 / 逛 23 / 待定 26 / 数据不足 21 / 品牌 2；投放 25 条、否定 12 条、观察 66 条。

## 二、跑自己的报告

1. 从广告后台导出**搜索词报告**（CSV 或 XLSX 都行，中英文列名都认）
2. 打开 `rules/config.json`，把 **`brand_words`** 和 **`aov`（客单价）** 改成自己的
3. 跑：

```bash
python3 scripts/intent_split.py --input 你的搜索词报告.csv --outdir out
```

其他阈值先别动，跑一轮看 `00_summary.md` 的保留率：落在 60%—85% 说明数据清洗正常；
明显偏低通常是曝光门槛太高或清洗过狠。

## 三、每周怎么用

第 1 周先把词根表建起来（从曝光最高的约 200 个词倒推，先 40—60 条买根 + 30—50 条逛根），
之后每周只做三件事：

1. 重跑一遍，看**否定词表**里哪些词已经连续两周达标 → 执行否定
2. 看**投放词表**里哪些买意图词转化稳定 → 迁进精准/词组
3. 看**观察表**里的待定词，从高曝光的里面补几条词根进 `rules/buy_roots.csv`

词根表越跑越贴合自己的市场，这是这套东西和一张普通 Excel 分类表最大的区别。

## 四、文件说明

```
搜索词意图拆分/
├── SKILL.md                     给 AI agent 读的操作说明（含边界）
├── README.md                    本文件
├── scripts/intent_split.py      主脚本（纯标准库）
├── rules/buy_roots.csv          买意图词根（带权重和备注）
├── rules/browse_roots.csv       逛意图词根
├── rules/config.json            全部阈值（每个参数都写了什么时候该动）
├── references/methodology.md    判据从哪来、为什么这么定
├── references/pitfalls.md       五个必踩的坑
├── references/input-columns.md  列名对照（中英文）
├── demo/make_demo.py            演示数据生成器
└── tests/test_pipeline.py       自检（python3 tests/test_pipeline.py）
```

## 五、这份东西不做什么

- **不改出价、不自动否词**：只给候选动作，执行由人决定
- **不承诺转化提升**：它解决的是判断口径不一致和重复劳动
- **不做意图的最终裁决**：词形只是线索，新品/节日/新搜索习惯出现时要人工复核

> 演示数据和示例数字都是方法演示口径，不代表任何真实账户的实际表现。

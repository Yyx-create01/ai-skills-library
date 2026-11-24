# 列名对照与报错排查

脚本按 `rules/config.json` 的 `columns` 里的别名列表匹配列名，
**大小写、空格、全角/半角括号都不敏感**（内部会归一化）。

## 必需列

| 字段 | 可接受的列名 |
|---|---|
| 广告活动 | 广告活动 / 广告活动名称 / 活动名称 / campaign / campaign name / campaign_name |
| 花费 | 花费 / 花费(USD) / 花费（USD）/ spend / spend(usd) / cost / cost(usd) |
| 销售额 | 销售额 / 销售额(USD) / sales / sales(usd) / 7 day total sales / 14 day total sales / attributed sales |

## 强烈建议有

| 字段 | 可接受的列名 | 缺了会怎样 |
|---|---|---|
| 投放类型 | 投放类型 / 投放方式 / targeting type | 自动投放与商品定向认不出 → 大量「未判定」 |
| 匹配方式 | 匹配方式 / 匹配类型 / match type | 关键词全落「未判定」 |
| 投放对象 | 投放对象 / 关键词 / 关键词文本 / targeting / keyword | 品牌词识别不了 → 防守层少算 |

## 可选

| 字段 | 可接受的列名 | 说明 |
|---|---|---|
| 订单量 | 订单量 / 订单 / orders / 7 day total orders / purchases | 没有则订单列输出 0 |
| 实体层级 | 实体层级 / 层级 / level / entity level | 有它才会做 Bulk 去重 |

## 加列名

客户的报告用了别的叫法，不用改代码，改 `rules/config.json` 就行：

```json
"columns": {
  "campaign": ["广告活动", "你的叫法"],
  "spend": ["花费", "你的叫法"]
}
```

## 常见报错

| 报错 | 原因 | 处置 |
|---|---|---|
| `缺列：广告活动（可接受的叫法：…）` | 表头对不上 | 按上表加别名，或改表头 |
| `缺少 openpyxl：…` | 传了 xlsx 但没装库 | `pip install openpyxl`，或另存为 CSV |
| `读不了这个文件（编码不认识）` | 编码既不是 UTF-8 也不是 GBK | Excel 另存为「CSV UTF-8」 |
| 摘要里出现 `未判定` 行数 | 投放类型/匹配方式缺失或写法特殊 | 看 `01_campaign_view.csv` 里 `结构层=未判定` 的行，补列或加 `value_map` 别名 |
| 防守层花费异常低 | `brand_words` 没填 | 填客户自己的品牌词 |

## 层级识别逻辑（排查用）

```
① 投放类型含 自动/auto        → 探索层
② 投放类型含 商品定向/ASIN     → 防守层
③ 投放对象命中 brand_words    → 防守层
④ 匹配方式含 精准/exact       → 承接层
⑤ 匹配方式含 广泛/词组         → 探索层
⑥ 投放类型是关键词但匹配方式空  → 未判定
⑦ 以上都不中                  → 未判定
```

顺序不能调换：② 必须在 ④ 之前（商品定向的匹配方式是空的），
③ 必须在 ④ 之前（品牌词通常是精准匹配，但任务不是承接）。

# 输入列名对照

脚本会自动识别下列列名（大小写、空格不敏感）。识别不出的情况：把表头改成左列任一名称，
或直接改 `scripts/intent_split.py` 里 `COLUMN_ALIASES`。

| 内部字段 | 必填 | 英文列名（后台导出常见写法） | 中文列名 |
|---|---|---|---|
| term | ✅ | Customer Search Term / Search Term / Query | 客户搜索词 / 搜索词 |
| clicks | ✅ | Clicks | 点击量 / 点击次数 / 点击 |
| spend | ✅ | Spend | 花费 / 支出 / 成本 |
| impressions | 建议 | Impressions | 曝光量 / 展示量 / 曝光 |
| sales | 建议 | 7 Day Total Sales / Sales | 7天总销售额 / 总销售额 / 广告销售额 |
| orders | 建议 | 7 Day Total Orders (#) / Orders | 7天总订单量 / 总订单量 / 订单量 / 订单数 |

其他列（Campaign Name / Ad Group Name / Targeting / Match Type 等）会被忽略，不影响结果。

## 支持的输入格式

- **CSV**（UTF-8 / UTF-8-BOM / 逗号或 Tab 分隔，自动识别）
- **XLSX / XLSM**（读第一个 sheet；需要本地有 openpyxl）

## 导出时注意

1. **不要预先做透视或筛选**，导原始明细。脚本自己会聚合。
2. **时间范围**与 `observation_days` 一致（默认 14 天）。取数建议 2 周起、最好 4 周。
3. **归因窗口**选好后，后续每期都用同一个。
4. 多站点账户**一个站点一份报告**，别混在一个文件里（币种和客单价都不同）。

## 报错对照

| 报错 | 原因 | 处理 |
|---|---|---|
| `缺少必要列 ['term']` | 表头没被识别 | 按上表改列名，或扩 `COLUMN_ALIASES` |
| `输入文件没有数据行` | 导出的是空表/只有表头 | 重新导出 |
| `缺少 openpyxl` | 想直接读 xlsx | 装 openpyxl，或先另存为 CSV |
| 保留率明显偏低（<60%） | 曝光门槛太高或清洗过狠 | 降 `min_impressions`，检查有没有删掉信号词 |
| 待定率特别高（>40%） | 词根表覆盖不够 | 从高曝光待定词里补词根 |

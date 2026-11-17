# 输入、分页与输出

## collect：先把分页核齐

manifest示例，路径相对于manifest本身：

```json
{
  "context": {"profile_id":"999","asin":"B000000001","sku":"DEMO-SKU","currency":"USD","ad_type":"SP","start_date":"2030-01-01","end_date":"2030-03-31","allowed_ad_group_ids":["201"],"scope_evidence":"同期广告商品报告核为该SKU专投，证据另存任务目录"},
  "pages":[{"page":1,"params":{"report_date":"2030-01-01 - 2030-03-31","profile_ids":[999]},"file":"raw-page-1.json"}],
  "expected_rows": 3,
  "key_fields":["campaign_id","ad_group_id","keyword_id","query","match_type"],
  "summary_field":"query",
  "field_map":{"query":"query","spend":"spends","direct_orders":"direct_orders"}
}
```

此示例为按整段日期聚合报表。若是日表，必须把 `date` 加入key_fields，且在field_map中保留date。字段名按当前Schema映射。不要拿多次重复导出的相同日期区间相加。`expected_rows` 指去除汇总后的全分页记录数，与 `recordsFiltered` 对照；每页必须使用同账号与主窗口，不允许缺页、重复页或重复记录。账号ID比较转字符串，避免JS长整数精度问题。

collect只保留标准指标、来源ID、查询和日期，附加字段通过field_map显式加入。原始回执另存保留。这样不会把未经核实的报表asin字段自动解释为推广子体。

脚本支持直接行数组或成功的MCP content.text/data.data/list包装。不接受失败返回、未取完的next_token、非JSON文本、缺报表字段。汇总行只有指定summary_field为空才过滤，空查询必须人工确认其含义。复杂游标接口先由执行者完成取齐，保存为明确页序，不伪造完整声明。

## analyze：标准化输入

`collected.json` 包含 `context` 与 `records`。每条必需：`record_id`、`campaign_id`、`ad_group_id`、`query`、`clicks`、`orders`、`spend`、`sales`、`impressions`。`direct_orders` 可缺，不能自动补0。禁止混SP/SB/SD与币种。只有context.allowed_ad_group_ids中的行参与子体分析，其他行计入排除数量。

可选行级asin/sku表示实际推广商品身份；搜索词报告中的asin可能是投放对象、其他筛选字段或空值，不能不核语义就照搬为推广商品。若当前工具没有逐行推广商品身份，仅用同期商品报告已证明的广告组集合归属，保留原报表另存，不伪造逐行身份。

分析配置：

```json
{
  "cvr_threshold":0.15,
  "small_sample_orders":3,
  "root_sizes":[2,3],
  "edge_stopwords":["a","an","the","and","or","for","of","to","with","in","on","by","at","from","is","are","as","no","not"],
  "approvals":[{"kind":"full","term":"example wire connector","approved":true,"theme":"接线","evidence":"合成示例产品事实核对"}]
}
```

`kind` 为 full / root2 / root3。缺approval可完成统计，但queue为空并明确待审核。根按连续token匹配，连字符和标点拆开，保留连续小数token，单复数不合并；用原查询和命中查询集合追溯。数值字段必须非负有限数，计数必须整数，零分母为null。

## 输出

- `analysis.json`：窗口、范围、排除数量、总量与完整成员关系。
- `queries.csv`、`roots2.csv`、`roots3.csv`、`high-cvr.csv`：完整分母、CTR/CVR/CPC/CPA、直接CVR、样本与异常提示。
- `queue.json`：只包含阈值达标、无订单超点击异常且人工相关性审核通过的入口。包括 `kind / term / match / source / theme / evidence`，可直接交批次创建脚本分组。根使用PHRASE，完整词使用EXACT；这些是测试入口，未来匹配效果要重新验收。

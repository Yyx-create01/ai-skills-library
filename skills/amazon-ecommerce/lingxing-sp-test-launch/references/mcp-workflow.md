# MCP 工具与数据约定

## 发现与读取

连接器封装为 `mcp__lingxing__help/search/action`，`action` 参数是 `{toolId, params}`。下面是 2026-11-16 观察到的工具 ID，不能代替当前 `search` 返回的 Schema。

| 任务 | 工具 ID | 关键点 |
|---|---|---|
| 店铺/商品身份 | 用 help 搜店铺、在线商品 | sid 为 ERP 店铺 ID，profile_id 为广告账号；写接口长 ID 按字符串保存 |
| 组合 | ad_portfolios | 校验同店铺组合 ID 与名称，处理分页 |
| 活动表现/配置 | ad_campaign_report | 日期范围、profile_ids；汇总行 campaign_id 为 null |
| 广告位 | get_sp_campaign_placement_report | profile_id 字符串，日期范围，asin 数组；不能假定按 SKU 分摊，核返回活动集合 |
| 广告商品配置 | ad_sp_product_ads | sid、campaign_ids；处理 next_token |
| SKU 区间表现 | ad_campaign_product_report | campaign_id、同一区间；排除空 ASIN 汇总行 |
| 组/词/否词验收 | ad_campaign_group_report / ad_campaign_keyword_report / ad_sp_negative_target_list | 关键词报告分页上限 200；回查实际 target ID |
| 创建 | advertising_create_sp_campaign / advertising_create_sp_ad_group / advertising_create_sp_ad / advertising_sp_add_keywords（或当前可用post_keywords） | Schema 不同，不能套一个通用 wrapper；活动先 PAUSED；业务条数与传输字节分别限制 |
| 修改 | put_campaigns_sp / put_adGroups_sp / put_targets_sp | AdsV1 wrapper，独立词 bid 与组 defaultBid 分开更新 |
| 否词 | post_targets_sp | Campaign 否定只给 campaignId，组否定只给 adGroupId；negative=true 不传 bid |

每次完整读取需要核 total/recordsFiltered、分页和重复。报告日期通常是 `YYYY-MM-DD - YYYY-MM-DD`；原始日表接口可能只收单日。`name` 可能要配合 `search_type`，必须核返回 ID，不能假定筛选生效。

读接口业务码常见外层 1 / 内层 0；写接口有apiResult逐项SUCCESS、success[]/error[]等结构。sp_test.py读取完整报告；sp_batch.py单独登记创建回执。若API返回isError、success=false或结果缺失，视为未知先回查，不把它当零成功后安全重试。

普通广告位更新枚举为 `PLACEMENT_TOP / PLACEMENT_REST_OF_SEARCH / PLACEMENT_PRODUCT_PAGE`；创建接口可能用 `TOP_OF_SEARCH / REST_OF_SEARCH / PRODUCT_PAGE`。不可混用。脚本支持MANUAL固定与LEGACY_FOR_SALES仅降低（创建时SALES_DOWN_ONLY），不支持动态提高、SPV、企业购或受众叠加。存在额外设置时人工核验，不生成简单竞价草案。

## 计划 JSON

见 example-plan。要求 profile_id/portfolio_id 是数字字符串，产品 ASIN/MSKU、currency、site_timezone、start_date/end_date 齐备。`daily_budget_limit` 表示本批日预算合计上限；`first_round_limit` 和 `stop_method` 为本轮约束，支持已落实的 `manual` 或 `automatic`。`stop_owner` 是负责方，`stop_evidence` 记录用户授权/接口核验，不能填未发生的自动停止。

每条 campaign 有本批唯一 name、budget、default_bid、bid_strategy=MANUAL或LEGACY_FOR_SALES、placements（top/rest/product 百分比）、keywords（text/match/bid/source）。source 写 historical / external / constructed，另在任务文件保留具体证据。`campaign_id`、`ad_group_id` 在平台创建回查后加入；脚本以 ID 连接，不按数组顺序推断。end_date可为空；仅日预算模式见batch-create中的budget_mode及授权字段。

`existing_keywords` 可选，内容为 text/match。只放同店铺同推广产品的在投条目，跨匹配不用自动删除；同匹配重复默认拒绝，确有本次授权时设置allow_existing_overlap=true与existing_overlap_reason，保留原有查重记录。新批次内部重复仍拒绝。

## 广告位输入

支持原始 MCP `content[].text`、嵌套 data.data 或行数组。必须 `--campaign-id` 显式选择活动，脚本先排除 null 活动汇总行，再按活动×广告位检查重复。输入应为同一区间的完整聚合报告，不能混用日表或多次报告；重复时报错而不猜测哪个有效。各选中 ID 都须返回数据；输出 `sku_attribution=unverified`，由执行者完成 SKU 独占核验后再解释。

## 回查 JSON

`readback.json` 是将工具返回映射后的记录，不能直接拿创建请求充当回查：

```json
{
  "campaigns": [{"campaign_id":"101","profile_id":"999","name":"合成测试精准","portfolio_id":"888","budget":2,"state":"ENABLED","bid_strategy":"MANUAL","placements":{"top":10,"rest":0,"product":0},"start_date":"2030-01-01","end_date":"2030-01-07"}],
  "groups": [{"ad_group_id":"201","campaign_id":"101","default_bid":0.9,"state":"ENABLED"}],
  "products": [{"campaign_id":"101","ad_group_id":"201","asin":"B000000001","sku":"DEMO-SKU","state":"ENABLED"}],
  "keywords": [{"keyword_id":"301","campaign_id":"101","ad_group_id":"201","text":"example mounting screw","match":"EXACT","bid":0.9,"state":"ENABLED"}]
}
```

`verify` 默认验收 ENABLED，可用 `--expected-state PAUSED` 核暂停草稿。商品/组/词在活动暂停时仍可 ENABLED，父级控制投放。脚本核目标集合和 bid；否词另按实际范围和 ID 回查保存，不能把通过脚本当成否词审计通过。

`requests --kind bids|placements|activate` 只生成已创建对象的参数。bids 需所有目标与商品身份匹配；placements 仅生成计划里三个普通广告位；activate 还要求预算、bid、日期、广告位等均已回查相符，允许活动当前暂停。缺 ID、缺回查、未知策略等均停止，不调用网络。部分失败重试需由执行者根据回执只选失败项。

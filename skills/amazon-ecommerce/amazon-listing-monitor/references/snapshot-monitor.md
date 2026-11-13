# 本地快照比较

快照独立于抓取器，结构如下。`identity_confirmed`必须来自页面实际选中ASIN、商品详情或可靠人工核对，不能把请求URL/传入参数当成身份验证。站点和实际配送上下文用于隔离基线。

```json
{
  "asin":"B0EXAMPLE1", "observed_asin":"B0EXAMPLE1", "identity_confirmed":true,
  "site":"US", "delivery_context":"US-90001-confirmed",
  "captured_at":"2026-11-13T09:00:00+08:00", "page_status":"ok",
  "fields":{"title":"Example product","price":"30.00 USD","buy_box":true,"seller":"Example seller"}
}
```

至少包含非空title及一个其他可核实字段；允许字段：title/price/buy_box/seller/delivery/bullets/category/variants/rating/review_count/availability。缺失或null字段保留旧基线且标明不完整，不当成删除；已确认消失的字段应传明确业务状态，如availability="unavailable"。有效字段可以比较和更新，但不得以此宣称未取得的字段正常。

页面状态不是ok、身份未确认或观测ASIN不符时记录问题，不建/改基线。同一上下文的旧时间快照拒绝更新。第一次只建基线；以后保存差异事件，标题+价格变化照样报告，不凭启发式认定变体切换。数据库是业务数据，仅保存本地工作目录，不随Skill发布。

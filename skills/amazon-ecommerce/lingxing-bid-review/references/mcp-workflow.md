# MCP取数与改价

工具名是已验证映射，不是永久Schema。每次先help发现、search读取，再action；缺接口不改用猜测的字段。脚本不存凭据、不直接调HTTP。

|用途|toolId|本流程要点|
|---|---|---|
|店铺/账号|`get_my_sids`及help发现的广告账号接口|按店铺国家匹配sid/profile，不复用案例账号|
|组合/活动|`ad_campaign_report`|报告外层code=1；`data.data`含汇总行，`recordsFiltered`为明细数。按组合、profile和真实状态核对，不只依赖请求筛选|
|关键词|`ad_campaign_keyword_report`|campaign_id/ad_group_id是数组；page从1，length≤200；不加点击过滤，以免漏掉零点击当前对象；按keyword_id定位|
|商品投放|`ad_campaign_targeting_report`|按target_id定位；length在当前Schema为字符串且≤200；with_ring必填；匹配expression/targeting_text和身份|
|广告商品|`ad_campaign_product_report`|核推广子体及混投边界|
|广告位|`get_sp_campaign_placement_report`|按实际返回位置枚举保留，别将站外/企业购混为三大位置|
|预算小时数据|`get_sp_campaign_hour_data`|核返回时区和日期；小时花费不是逐日预算耗尽历史|
|操作日志|`ad_operation_log_standard`|sid、log_source=all、sponsored_type=sp、operate_type=keywords或targets；日期≤一个月；offset/length≤200，读到total。比较BID_AMOUNT前后值，STATUS更新不当降价|
|修改独立bid|`put_targets_sp`|关键词也用targetId；bid字符串，省略state/use_default_bid/分时基准字段；每次1–1000项，按实际payload合理拆包|

## 取数保存

- 保存每页原始MCP回执和请求条件，不能直接打印整份大报告。输出摘要后将原始证据留在本地。
- 分页期间若同ID重复、总数变化、缺页或只得到前200行，先补查稳定快照；脚本不会把不完整输入当全量。已掌握全部候选时也可按小活动组定向取数，降低无关数据量。
- 报告current bid/state与历史花费共存：时间窗口限定花费，不表示竞价就是历史竞价；原配置用操作前实时回查保存。基础列表接口可补充验证，但通常无法按指定关键词ID筛选，不要假定存在该过滤。
- 日志时间与关键词last_updated_date可能展示不同时区；保留原值，没核实前不要仅凭字符串相等否认同一次变更。
- `help`找不到广告操作日志时，报告接口未发布/不可用，结合已保存的逐项回执与当前配置比较；未知来源的再次改价单列，不编造“无其他操作”。Listing日志为空也不能证明外部渠道或亚马逊端从未变更。
- 底价恢复后仍有曝光却无点击，可补查该活动广告商品报告中的实际ASIN/MSKU和投放状态，再按需读`erp_listing`库存/售价及`sales_operate_log_list`。这些工具仍需当次help/search，不能把当前有库存当作整段期间一直可售；不顺带编辑Listing或重新启用广告商品。

## bid写请求的最小结构

```json
{
  "profile_id": "SYNTHETIC_PROFILE",
  "api_version": "adsV1",
  "module_name": "Mcp",
  "one_more": 0,
  "api_method": "put_targets",
  "ad_type": "sp",
  "api_params": {"targets": [{"targetId": "SYNTHETIC_ENTITY", "bid": "0.78"}]}
}
```

`is_apply_time=true`表示正在用分时策略，不授权同步分时基准。当前skill会将有规则对象列单独处理；用户明确要求同步基准时另核规则、实时Schema和授权，不能把基准字段悄悄塞入此请求。

## 回执与重试

当前写接口业务结果常为外层`success=true/code=1`，嵌套`data.success=true/code=1`，逐项在`data.data`，每项`code=SUCCESS`及targetId/bid等。脚本也接受同等标准化结构`{"items":[...]}`，但不能用手工填SUCCESS替代真实证据。

遇`approval_ref`先查审批及服务端执行结果；超时/未知/丢失回执先读当前对象。实际bid达到目标但缺逐项成功回执时标“现价符合、回执待核”，不要重发来补一张成功回执。明确失败且当前仍为旧值，重新核授权和现状后才补失败项。

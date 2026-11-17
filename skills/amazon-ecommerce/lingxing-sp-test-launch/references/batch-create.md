# 分组、创建与中断恢复

## 合同与命令

输入queue为已逐词审核数组，字段：`text`或`term`、`match`（EXACT/PHRASE）、`theme`、`source`（historical/external/constructed）、`evidence`。可直接使用 `lingxing-search-term-roots` 的queue.json。脚本不能替代商品身份、语义或自然收录核查。

用 [../assets/batch-settings.json](../assets/batch-settings.json) 填新参数，示例是合成数据。`campaign_count` 与 `campaign_budget` 决定活动数和每活动日预算；`daily_budget_limit` 是本批日预算合计的预检上限。脚本保持主题/匹配边界，按相对词数分配活动，再均匀分词，数量不足以保持边界时会提示重新审主题。不会自动一词一活动，也不会强行把无关词混组。

`budget_mode=cumulative` 沿用原first_round_limit/stop_method/stop_owner/stop_evidence。`daily_only` 需要当前 `budget_authorization`，first_round_limit必须为空，不能默默丢弃用户之前的累计上限。日预算并非平台实际消费硬上限，脚本没有预算自动监控。end_date可以为空；真实有结束日时填站点日期与对应UTC end_datetime，不能擅自补一个日期。start_datetime为明确UTC时刻，先核它在站点时区对应start_date。

```text
python -X utf8 scripts/sp_batch.py group queue.json --settings settings.json --out plan.json
python -X utf8 scripts/sp_test.py preflight plan.json --out preflight.json
python -X utf8 scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage campaigns --out campaign-packets.json
```

`ledger.json` 不存在时从空账本开始。prepare不联网，输出requests数组。每个元素是单独packet；保存其原样packet.json，通过当前MCP `search`核Schema后，仅把packet.request中的toolId/params交action。实时Schema有差异先适配，不能为匹配脚本去猜字段。每次action后先保存原始receipt.json，再登记，完成当前阶段再进入下个阶段。

```text
python -X utf8 scripts/sp_batch.py record plan.json ledger.json packet.json receipt.json --out ledger.json
python -X utf8 scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage groups --out group-packets.json
python -X utf8 scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage ads --out ad-packets.json
python -X utf8 scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage keywords --out keyword-packets.json
```

依次执行并record各阶段的所有packet，不是仅运行上面prepare就算创建完成。缺成功依赖ID会停止。默认每包40条、20KB（含绑定描述），可用 `--max-items` 和 `--max-bytes`适配当前网关。当前广告组与关键词在父活动暂停时可为ENABLED，商品绑定使用真实SKU；父活动保持PAUSED。

## 账本与回执

- 计划SHA-256固定本次批次，packet哈希固定请求与索引映射。回执依index对应请求，不能按回执返回顺序猜ID。
- `apiResult[].code=SUCCESS` 和 `success[]/error[]` 两类回执均逐项处理。商品响应必须核提交SKU和resolved ASIN，关键词核文本、匹配、bid和父ID。
- success项写真实ID，重复登记同packet不新增；prepare跳过所有成功项。failed为平台明确拒绝，可生成仅失败部分的新packet。
- 超时、isError、缺逐项结果、响应身份错配均记unknown。unknown存在时prepare拒绝新建，先通过MCP查实。未知结果由执行者把独立回查证据与审核结论另存任务目录，再审阅修正ledger；不能把unknown直接改failed以绕过检查。
- 改关键词标点或其他计划字段会触发计划哈希变化。应先保存旧计划与账本，写清原词/提交词对应关系、重做去重，并迁移已有成功ID到新版计划，不得删除旧账本然后全量重建。此脚本刻意不自动迁移有歧义的实体。
- 本批名称前缀要查全现有活动，核实际ID、商品与计划；账本为空不代表平台没有同名对象。新建之前完成当前查重。

## 回查和启用

完整读取活动、组、商品、关键词，按mcp-workflow的标准readback格式保存，批量启用前还须在products每行保留真实ad_id，关键词keyword_id也须与创建账本一致。关键词报告每页最多200条，含空keyword_id汇总行；核recordsFiltered并取齐所有页。报告读回商品ASIN尚为空时可以保留成功创建回执里的resolved ASIN作为另一证据，但不能伪造成独立商品回查字段，先核SKU与实际广告ID的一致映射。

将ledger里的campaign/group成功ID加入plan副本，保持原plan哈希用于续建。用 `sp_test.py verify` 验收暂停配置。或：

```text
python -X utf8 scripts/sp_batch.py prepare plan.json --ledger ledger.json --stage activate --readback readback.json --out activate-draft.json
```

启用草案需要成功活动/组/商品/全量词与独立配置回查相符。仍由当前授权决定是否执行。启用接口使用put_campaigns_sp wrapper，只更新state；按逐项SUCCESS验收，之后再次读活动确认ENABLED，不把创建或启用成功等同于已获曝光或CPA已达标。结束时报告活动数、词数范围、预算合计、bid/顶部、真实状态、目标CPA及自动停止部署情况。

# 输入契约

`assets/synthetic-example.json` 可直接运行。全部 ID/产品/指标均为虚构测试数据。

## 顶层

- `scope`：`profile_id`、`sku`、`asin`、`country`、`timezone`、`product_evidence` 均必填；后者记录 Listing/SKU 与 ASIN 对应证据标识。脚本保留原值，不自动推断店铺。
- `pools`：`competitor`、`own`、`candidate`、`first` 四个数组。项为非空完整词字符串，允许重复，分别计算原始条数和唯一词数。`first` 必须是 `candidate` 子集；候选不必是竞品缺口子集。统一 NFKC、大小写与空白；不删尺寸、斜杠、连字符，不合并单复数。
- 审核全集为 competitor/candidate/first 的并集，own 仅用作市场反查对照，不自动转成投放候选。
- `snapshot`：`fetched_at` 带时区 ISO 时间、`profile_id`，`groups`，完整 `pages`。广告配置时效由执行时另做实时回查，本脚本不代替实时执行预检。
- `windows`：若有表现分析，每窗提供 `name`、`start`/`end`（站点日期）、`attribution_mature`（布尔）、`profile_id`、`pages`。同一窗口每关键词 ID 仅一行，跨窗口可重复。空窗口表示没有取表现报告，不能宣称已复盘。
- `decisions`：以完整词为 key，`action` 为 `add/reuse/hold/exclude`，`reason` 非空。没有决策的词为 `needs_review`。`add` 另需正数 `bid`、不小于 bid 的 `bid_ceiling`、`theme`、`source=historical/external/constructed`。这些值由当次证据和授权决定，没有默认值。

## 分页包

```json
{"total": 2, "pages": [
  {"page": 1, "records": [{"keyword_id": "1001"}]},
  {"page": 2, "records": [{"keyword_id": "1002"}]}
]}
```

上例只展示分页结构。页码必须从 1 连续，至少有一页（空结果用 total=0/pages=[{page:1,records:[]}]）；明细条数与 total 相等，同一包关键词 ID 不重复。total 是适配后明细总数，先核 MCP 原始 total 的定义，不自行把已取行数写成“服务端总数”。重复 ID、缺页、缺 ID、总数不符均失败，不能静默去重后称全量。

## 快照 groups 与 records

groups 每项 `ad_group_id`、`campaign_id`、`skus`（已独立核验的非空 SKU 列表）、`evidence`（任务证据文件/trace 标识）。快照中所有关键词必须能关联这些组，且组需包含目标 SKU，否则报错；一个组含多个 SKU 标为 mixed。

关键词快照项：`keyword_id`、`text`、`match`、`campaign_id`、`ad_group_id`、`state`、`campaign_state`、`ad_group_state`、`bid`（正数或 null）、可选 `serving_status`。三级 enabled 且 EXACT 才视为当前精准覆盖。其他匹配仅记录，暂停/归档不会变成启用覆盖。

快照证明当前覆盖，不能证明历史 SKU 一直未变。表现窗口的记录可提供 `product_scope`：`target_only/mixed/unknown`，默认 unknown；`target_only` 需历史产品报表证据 `scope_evidence`。即使 target_only，订单仍可能包含间接归因，不能称全是目标 SKU 订单。

## 表现窗口 records

每项含 `keyword_id`、`impressions/clicks/spend/orders/sales`（非负数或 null），可选 `serving_status`、`product_scope/scope_evidence`。统计范围只汇总当前启用精准入口，其他历史入口保留在原始报告，不混成当前精准数据。报表的未知 ID 可存在于更宽报告中，但不算当前词的表现。

某启用入口在窗口未返回、或某指标 null，则该指标的完整合计为 null；同时保留已知小计和已知入口数。缺测不判为 0。CPC=总花费/总点击，CVR=总订单/总点击，CPA=总花费/总订单，ACoS=总花费/总销售额，零分母为 null。比率是小数，ACoS=0.5 表示50%。

标签用于安排复核，均不是改价指令：unknown、zero_impressions、impressions_no_clicks、clicks_no_orders、attributed_orders。另标 small_sample（默认点击阈值20，可配置）、attribution_pending、budget_check、mixed_or_unknown_product_scope。两个日期窗口重叠时明示，不当作两份独立成熟样本。

## 输出与补投队列

`audit` 输出 `summary`、逐词 `rows`、`unresolved` 和窗口信息。action=add 但已有启用精准时阻止；reuse 无启用精准也阻止。暂缓/排除需理由，但不删除已存在的广告。

`queue` 只导出新增候选的 `{text,match,bid,bid_ceiling,theme,source,evidence}` 数组，可供现有投放 Skill 读取。分组脚本可能用组默认 bid 覆盖逐词 bid，必须在最终 plan 中保留本队列逐词数值并重新预检。队列没有活动数、预算、结束日或投放授权，不可直接提交广告 API。

# 离线脚本输入与验收

全部JSON用UTF-8，ID用非空字符串；金额为数字或十进制字符串，bid保留最多2位且>0。所有时间戳含时区；操作日志原始时间保留，不强行猜测时区。脚本无网络、凭据、广告写入或定时功能；实际取数、写入和调度由当前对话的工具完成。

## 1. 原始分页 → 标准化快照

`snapshot raw-pages.json --out snapshot.json` 输入：

```json
{
  "scope": {"profile_id":"SYNTHETIC_PROFILE","portfolio_id":"SYNTHETIC_PORTFOLIO","currency":"USD"},
  "captured_at":"2030-01-02T12:00:00+08:00",
  "groups":[
    {"name":"selected_keywords","role":"keywords","pages":[
      {"request":{"page":1,"length":200,"profile_ids":["SYNTHETIC_PROFILE"]},"response":{}}
    ]}
  ]
}
```

`response`用真实原始回执替换空对象，可为MCP content封装、JSON字符串或解析后的外层对象；例子中的请求为简略说明，实际action须满足实时Schema的完整必填字段。组role为keywords/targets/campaigns/logs，每组必须是相同筛选条件的所有分页。报告组要保留page/length，日志保留offset/length，去掉汇总行后完整总数必须等于recordsFiltered/total；过滤变化、重复ID、漏页、重复页或总数变化会停止转换。完全无数据也要保存一页总数0的成功回执。

关键词/投放从原报表读取profile_id、portfolio_id、campaign_id、ad_group_id、keyword_id/target_id、keyword_text/targeting_text、match_type/exp_type、bid、state、campaign_state、ad_group_state、is_apply_time、is_ad_group_apply_time、is_apply_rule和last_updated_date。活动读取身份、state、daily_budget、bidding、is_apply_time/is_apply_rule。当前规则字段缺失将阻止prepare对应对象，不默认“无规则”。

日志组只有实际查询本次需关注的近期修改区间时，才设置`recent_for_preflight:true`；历史30天日志不能全标近期。日志原字段operate_before/operate_after中的BID_AMOUNT用于确认是否下调。缺日志不能声称“没有改价”；对已标hold的对象保留待核。非hold对象还要结合last_updated_date判断是否应补查日志，本脚本不会替代此业务判断。

若通过其他只读列表构造标准化快照，需完成等价的分页和身份核验后才允许设置`pagination_verified:true`，不能手工勾true掩盖缺页。

## 2. 计划 → 改价与恢复请求

输入plan：

```json
{
  "scope":{"profile_id":"SYNTHETIC_PROFILE","portfolio_id":"SYNTHETIC_PORTFOLIO","currency":"USD"},
  "max_snapshot_age_minutes":15,
  "packet_size":100,
  "candidates":[{
    "entity_id":"SYNTHETIC_KEYWORD","campaign_id":"SYNTHETIC_CAMPAIGN","ad_group_id":"SYNTHETIC_GROUP",
    "kind":"keyword","text":"synthetic connector","match_type":"phrase",
    "old_bid":"1.00","new_bid":"0.95",
    "reason":"合成示例：低贡献高成本，小步收缩",
    "placement_risk":"活动顶部有成交；观察有效搜索流量是否减少",
    "hold_for_recent_update":false,
    "baseline_campaign":{"state":"enabled","daily_budget":"1.00","bidding":{"strategy":"legacyForSales","adjustments":[{"predicate":"placementTop","percentage":10}]}}
  }]
}
```

`kind=target`时text保留报表targeting_text，match_type采用exp_type（如asin）；不要把keywordId转成猜测的targetId，本接口统一targetId必须经实时Schema确认。

结果包含全部decisions及requests、restore_requests_not_executed。每项分类：ready、already_at_target、skipped；reasons包括身份不符/缺对象、未启用、配置变化、规则存在或未知、近期已降或更新待核、现价低于目标、期间改价。跳过不代表永久否定，只是本次不机械覆盖。

prepare使用真实当前时间检查快照新鲜度，`--as-of`只用于可重复的离线回放，不能在真实执行时拿旧时间绕过预检。若没有ready项，requests为空，不发送空批次。请求中只含targetId和bid；恢复参数使用实际执行前bid，保存不等于授权恢复。

## 3. 回执与回查 → 执行结果

`verify prepared.json receipts.json after-snapshot.json --out result.json`：多个写批次用`{"receipts":[原始回执1,原始回执2]}`。after-snapshot必须通过snapshot转换、含同范围全部候选及相关活动，且取数时间晚于prepare。

完成标准：逐项SUCCESS及身份/目标价匹配，随后只读接口验证实际竞价、三级状态及活动预算和bidding未变。每项结果：

- `verified_changed`：收到完整成功证据并回查通过。
- `target_matches_receipt_unconfirmed`：现价符合，但回执缺失/待审批/非SUCCESS/重复/不符，不能宣称本助手成功改价，不直接重发。
- `needs_review`：本次拟写对象的竞价或身份/状态/活动配置不符，需人工核查。
- `verified_unchanged_skipped`、`verified_unchanged_already_at_target`：未写且前后值保持。
- `skipped_object_changed_or_unavailable`：跳过对象期间再变更或无法回查，不将其当本次写失败。

未知结果只读补查后再决定是否重试，不全批盲重试。新的回查若发现他人同步修改，记录并保留，不自动恢复覆盖。

## 4. 复盘计算

`review periods.json --out review.json` 输入含：

- 同一scope、changed_entity_ids（仅实际改价且已核验成功的对象）、goals.acos（比例如0.15）、goals.cpa（币种/单）。
- attribution.before_mature/after_mature：只有核实归因口径与成熟情况才能为true。
- context.comparable：记录库存/价格/促销/配置变化等检查后再设置；另外保留context.reason和interventions供报告解读。
- cutover_day_excluded：是否已剔除调整当天。site_timezone与period.start_date/end_date保留用于人工核日期，脚本不会猜时区或替代日历检查。
- before/after.days为各窗口完整自然日数；entities为明细列表，每行含entity_id、impressions、clicks、spends、orders、sales；可输入日级多行，按ID加总。
- before/after.placements为活动级原始量列表，每行含campaign_id、placement及上述5个指标。不同站外/企业购位置保留原枚举，避免误并。必须同时保存完整位置范围，否则占比分母不可靠。

脚本按原始量加总算CPC/CVR/CPA/ACoS，按自然日数标准化点击/订单；比率分母为0输出null。期间缺少某ID标missing，不当0。cohort仅对changed_entity_ids汇总并披露缺失ID；有缺失不能宣称完整效果。位置按活动汇总，clicks/spends/orders占比各用本活动同窗口全部位置的相应原始量作分母。

输出是描述性观测；成本同时达标不等于统计证明成功。脚本不以固定点击/单数宣布样本充分、不进行因果识别、不自动推荐或执行下一降。用户报告结合真实上下文作保留/观察/恢复候选判断。

## 验证命令

```text
python -m unittest discover -s scripts -p test_bid_review.py -v
python scripts/bid_review.py --help
```

assets/synthetic-example.json包含plan、raw_before、raw_after、receipt、periods五个部分，全部合成。先分别保存为独立JSON再运行四个CLI；固定示例时间用--as-of做离线测试，真实任务重新取数。不要将真实业务输出放进Skill目录。

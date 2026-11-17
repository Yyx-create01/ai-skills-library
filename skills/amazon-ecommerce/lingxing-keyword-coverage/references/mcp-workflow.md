# MCP 取数与衔接

这些是工具发现线索，不是永久 Schema。首次 `help` 搜索描述，逐工具 `search`，再 `action`。本技能脚本没有 API 客户端。

| 用途 | 工具 ID 线索 | 注意事项 |
| --- | --- | --- |
| 定位店铺和产品 | `get_my_sids`、`erp_listing` | 核活跃 MSKU、子 ASIN、站点/profile；多条 Listing 区分在售和停售 |
| 发现相关活动 | `ad_campaign_report` | ASIN 筛选可能返回含该 ASIN 的整个混投活动；不能推导单品表现 |
| 核组配置 | `ad_campaign_group_report` | 保留活动/组 ID 和三级状态，分页核总数 |
| 核实际推广 SKU | `ad_sp_product_ads`、`ad_campaign_product_report` | 前者配置、后者历史表现互补；保存每组 SKU 列表，不从名字猜 |
| 查当前目标和表现 | `ad_campaign_keyword_report` | 可按 group/完整词查，`accurate=1`；按 keyword_id 聚合；page/length 上限按实时 Schema。先去 keyword_id=null 的汇总行，核 recordsFiltered 是否为明细数 |
| SP 原生关键词配置 | `ad_sp_keywords` | 某些版本无活动筛选，查询前核 Schema，避免无必要的全账号大范围读取 |
| 否词排查 | `ad_sp_negative_target_list` 等 | 查活动和组的适用范围，含词组否词命中范围；仅用于诊断，不自动增删 |
| 实际补投 | `post_keywords` 等 | 另做可审执行计划；只改本批字段，逐项存成功 ID；超时先只读查实际对象，未知结果不整批重发 |

`ad_campaign_keyword_report` 常见外层 `success/code` 与内层 `data.success/code` 都需核对；明细常为 `data.data`，总数常为 `data.recordsFiltered`。原生 SP 接口还可能使用 `next_token/offset`，不要套 page 页码。cursor 链需先确认终止，再转换为本脚本的归一化页；记录原 cursor 链在任务证据中。

若按多个组分别分页，每次请求链单独核总数与重复 ID，完成后才合并成一个归一化完整快照；不能拿某一组 total 覆盖全部组。报表日期是站点日期，保留窗口及时区。没有窗口内数据不等于从未投放。

## 归一化字段

| MCP 字段 | 脚本字段 |
| --- | --- |
| keyword_id | keyword_id（十进制字符串） |
| keyword_text | text |
| match_type | match（大写 EXACT/PHRASE/BROAD；其他主题类型单列，不伪装成词） |
| state / campaign_state / ad_group_state | 同名；状态归一为 enabled/paused/archived |
| bid | bid（独立竞价，不用 default_bid 代替） |
| ad_group_id / campaign_id | 同名字符串 |
| impressions / clicks / spends / orders / sales | impressions / clicks / spend / orders / sales |
| serving_status | serving_status 原文；包含 OUT_OF_BUDGET 标注预算排查 |

总记录没有 keyword_id 的汇总行只在适配时去除。快照的组身份从独立商品配置建立，不能把某条报表行自行写成“单 SKU 已核实”。归一化包和原始 MCP 响应一并保存在任务目录以便追溯。

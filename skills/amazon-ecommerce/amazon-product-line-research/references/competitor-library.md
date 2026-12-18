# 竞品库与评论来源库

竞品库同时保存商品信息、Listing快照、评论原文及逐条分析。已有评论数据库作为上游原文来源，通过脚本增量同步到竞品库的「评论证据」，拓品调研读取竞品库的一次冻结导出。不要把「已有独立评论库」误解成竞品库只放评论链接或摘要。

## 数据流与职责

| 输入 | 竞品库去向 | 研究用途 |
|---|---|---|
| 卖家精灵导出 | 竞品商品，以及有日期的市场指标明细 | 父ASIN、品牌、类目、规格包量、USD包价、销量、包装尺寸重量、参考FBA费 |
| Amazon前台采集 | Listing快照，关联商品 | 标题、亮点、实际取得的五点、顺序图片、A+、页面原文及采集异常 |
| 外部评论数据库 | 评论证据的原文、元数据及来源定位 | 逐条语义分析、来源回查、有效分母 |
| review-analyzer-v3分析结果 | 同条评论的分析字段 | 任务、买前选择理由、顾虑、买后体验、反例与锚点 |
| 评论与有日期的页面对照 | 页面评论核对 | 判断商品限制、表达问题、选型不符或证据不足 |

脚本负责取数、字段映射、去重、版本记录和覆盖核对。语义分析及商品判断由研究流程完成。卖家精灵导出和前台采集可以分别接入同一库，无须每轮重新采集已可复用的证据。字段缺失不清空已有人工补充。前台不能取得的字段标缺测，页面跳到其他子体时不可借填。

商品键用站点＋子ASIN；父ASIN保留关系。评论键用站点＋评论ID，同评论多个采集入口合并保存，不能据此认定购买变体。缺评论ID、源内冲突、站点不明进入核对队列。独立评论数仍不等于独立买家数，同文组另核。图片附件跨库不直接复用file_token；保存源附件索引和来源链接，需转存时另做受权下载上传并核验。

## 评论同步

- 来源库只读，竞品库保存当前来源标题、正文、采集日、批次、记录链接、原文哈希及同步状态。
- 新评论写入原文并标待逐条分析；已有评论补来源信息，保留分析字段。
- 原文变化时更新「当前来源标题/正文」，保留先前用于分析的「标题原文/正文原文」及旧分析，标待重审。完成语义重审后再更新分析依据及分析版本，不能只换原文而继续使用旧结论。
- 来源缺正文时单列，原文无变化不代表新一轮要求的全部分析字段均完整。
- 原文源删除或本次未返回不能触发自动删除历史证据。每次同步前备份，写入后回读；失败时先查实际写入状态再重跑。
- 两个独立Base通过脚本与来源记录链接衔接，不虚构跨Base原生双向关联。

## 可运行脚本

[export_competitor_library.py](../scripts/export_competitor_library.py) 提供两项已实现能力：按范围冻结输入；从冻结输入为评论证据补来源关联或新增原文。它不负责卖家精灵Excel导入、前台抓取、图片跨库转存、语义打标或定时任务，这些输入能力可分别接入，不应宣称全链路自动化已完成。

配置文件只放项目本地，不随Skill发布。结构如下，替换占位值：

```json
{
  "project": "项目名",
  "site": "US",
  "asins": ["B012345678"],
  "market_window": "沿用原记录周期；不要用导出日代替数据周期",
  "review_source": {
    "base": "SOURCE_BASE", "table": "SOURCE_TABLE", "view": "SOURCE_VIEW",
    "url": "https://example.feishu.cn/base/SOURCE_BASE"
  },
  "library_tables": {
    "products": {"base": "TARGET_BASE", "table": "PRODUCT_TABLE"},
    "listings": {"base": "TARGET_BASE", "table": "LISTING_TABLE"},
    "evidence": {"base": "TARGET_BASE", "table": "EVIDENCE_TABLE"},
    "page_checks": {"base": "TARGET_BASE", "table": "CHECK_TABLE"}
  }
}
```

默认使用本文对应的中文字段名。来源ASIN、市场字段可在review_source中用asin_field、site_field指定。来源市场必须匹配目标站点；COM等含义不明确时不可自动映射为US，确认含义后才配置site_aliases。目标表列名按既有竞品库结构。当前脚本按明确ASIN字段等值筛选上游，源ASIN为多值拼接时需先适配筛选，不能把零匹配视为无评论。上游view过滤条件属于本次覆盖范围。

凭据通过环境变量FEISHU_APP_ID/FEISHU_APP_SECRET或--env-file读取，不写入配置、报告或仓库。

```powershell
python scripts/export_competitor_library.py --config project.local.json --env-file local.env --out inputs/run-01
python scripts/export_competitor_library.py --config project.local.json --env-file local.env --out inputs/run-01 --sync-reviews
python scripts/export_competitor_library.py --config project.local.json --env-file local.env --out inputs/run-01 --sync-reviews --apply
```

第一条只读，目录必须全新。第二条预览，第三条在用户已授权编辑目标库时执行。首次冻结导出只是核对同步输入；写入后重新导出到新目录供报告使用。manifest保留导出时点、ASIN范围、来源和各文件哈希；review_coverage区分去重评论数、缺正文、原文冲突、可复用记录及语义队列。核对unscoped_library_rows，非零时检查是否为范围外记录或未识别的关系，不能静默省掉目标快照。

新评论的星级、认证购买、Vine、媒体转存和其他缺字段仍须补齐后才能作为合格分析底表。当前来源字段保留全部原始记录，不能把脚本导入成功记为分析完成。固定八节报告及底表使用同一冻结版本，市场原统计周期保持不变，新增证据另列采集日。

## 页面与历史评论的默认对照口径

按用户确定的调研口径，默认当前采集页面就是买家下单时看到的页面，用它直接核对历史评论中的问题与承诺。报告在数据口径统一注明这项假设，不在各条判断重复提示，不因缺少历史快照而卡住归因、方案或推进阶段。保留实际采集日期和原始快照，不把假设写成已核实的历史采集事实。已有明确改版、不同子体或销售单元变化证据时按实际版本区分；对具体买家是否阅读、理解或忽略信息仍以评论原文为据。既有底表中的「仅有当前快照」「历史页面未取得」可作为记录保留，本身不再作为证据缺口或重评条件。

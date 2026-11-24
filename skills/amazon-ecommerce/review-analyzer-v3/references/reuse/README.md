# 让一次 VOC 分析可继续使用

先找同产品、同市场的上次分析。读已有的场景明细、飞书查询结果、v3 行为证据或 HTML 原文锚点。能核对到原文的沿用，记录文件、表页、行或记录 ID。只有新增评论、范围改变或原结论缺证据时才补分析。

## 按问题选择资料

- 给评论表、要逐条 Excel 时，读[场景与任务打标](excel/method.md)。保留主场景、载体、系统、任务和后果。一个场景与一个任务的组合需要同条评论支持。只要明细就交明细。
- 给飞书评论库时，读[飞书取数与核账](feishu/method.md)。读全分页、区分自家与竞品、核总量及未标注行；核对实际表字段与可用权限。现有导出够用时直接使用。本地分析不自动触发回写、发报告或外部翻译。
- 需要判定买前疑虑或使用失败时，读[语义复核与反证](insight/method.md)。区分事实、推断、后果和缺失信息，明确哪些买家任务受到影响。沿用 v3 的行为证据与样本口径，按当次问题选方法。

## 存到产品项目里的两份产物

为后续复用保存下列两个 UTF-8 JSON。v3 原来的打标、HTML、Excel、Listing 和新品分支可以继续交付。飞书的 voc_findings.json 沿用其原 schema，按原始记录锚点映射到以下两表。已有 Excel/JSON 可复用相同稳定 ID。两表写同一个 scope 对象，包括产品范围、站点（未知则注明）、样本版本和抽样说明。

| 文件与数组 | 每条记录需要的内容 |
|---|---|
| review_evidence.json 的 reviews | evidence_id、review_id、text（原文）、source（文件/Sheet/行或飞书记录）、asins（原始映射列表）、role（own、competitor 或 unknown）。有证据时保留星级、场景、任务、结果和失败原因，缺失就留空。 |
| voc_findings_reuse.json 的 findings | finding_id、observation、sample_basis（统计或深读分母）、uncertainty、support 和 counterevidence（证据 ID 数组）。listing 和 development 按用途选填。 |

按 review_id 与正文去重，同一父体下重复映射的子 ASIN 收入同一条 asins。相同 ID 出现不同正文时保留可区分的 evidence_id 并核对版本，不静默丢弃。缺平台 ID 可用稳定的来源记录键作本地 ID，并在 source 注明。为发现分配产品内稳定编号，更新时保留原编号。重用时固定样本版本，新旧不同比例分别列出。无反证时填空数组，并说明检索范围。

## 分别交给两个用途

在本 Skill 的根目录运行，参数为产品证据文件夹。默认只读，JSON 输出到标准输出。可重复传入 --finding 筛选已有编号。

```sh
python -X utf8 scripts/voc_handoff.py "<产品证据文件夹>" listing
python -X utf8 scripts/voc_handoff.py "<产品证据文件夹>" development
```

- 进入 Codex 项目「listing优化」时传 listing 结果。每项含 sku、fact、fact_source 和 decision，说明核实的现售规格、日期或快照、可改哪个页面字段。用户只改标题时，只交标题及取舍理由。仅有评论、缺规格的发现，先作为待核实问题保留，不生成事实型卖点。
- 拓品时传 development 结果。每项含 hypothesis 和 validation，将未满足的任务交给规格、样品或需求验证。涉及定位、SKU、组件数量、供应商验证时进入 voc-product-strategist；已有明确产品定义即可接后续测算或试样。
- 两个分支都引用相同 finding_id、支持原文及反例。选错样本版本、ID 缺失或来源不全时脚本报错。确认陈述有原文支持、产品规格仍有效、候选是否值得行动，由分析者复核。

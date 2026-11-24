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
| voc_findings_reuse.json 的 findings | finding_id、observation、sample_basis（统计或深读分母）、uncertainty、support 和 counterevidence（证据 ID 数组）。新增发现只保存中性观察。旧表中的用途字段读取时忽略。 |

按 review_id 与正文去重，同一父体下重复映射的子 ASIN 收入同一条 asins。相同 ID 出现不同正文时保留可区分的 evidence_id 并核对版本，不静默丢弃。缺平台 ID 可用稳定的来源记录键作本地 ID，并在 source 注明。为发现分配产品内稳定编号，更新时保留原编号。重用时固定样本版本，新旧不同比例分别列出。无反证时填空数组，并说明检索范围。


在本 Skill 根目录运行 python -X utf8 scripts/voc_handoff.py "<产品证据目录>" --finding "<发现编号>"，读取该发现的原文及反例。省略 --finding 可读取全部发现。分析者补齐已逐条核实的发现；空数组表示尚待语义复核。

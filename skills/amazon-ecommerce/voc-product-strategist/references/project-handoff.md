# 产品开发项目交接 v1

## 按任务复用现有VOC

没有固定必经VOC技能，也不要求全部运行。优先读取用户已有产物，补影响本次决策的缺口。

| 当前任务/资料 | 可用入口与交付 |
|---|---|
| 飞书评论库、品牌/ASIN痛点取证与深挖 | review-analyzer-v3（飞书取数与核账）：voc_findings.json、查询计数、原文ID与证据边界 |
| 评论逐条打标、翻译、可核对Excel统计 | review-analyzer-v3（逐条 Excel 与场景任务统计）：场景—任务—需求明细及统计分母 |
| 判断任务为什么失败、买前无法判断什么 | review-analyzer-v3（买前疑虑与使用失败复核）：PM判断链、失败后果、证据台账和待核实问题；Beta状态原样保留 |
| 从同一评论发现继续工作 | review-analyzer-v3 提供原文与反例；改标题使用 amazon-listing-title；拓品与组套使用 voc-product-strategist。 |
| 需要进一步决定定位、SKU、组件/数量与组套 | voc-product-strategist：候选定义和五道验证门；已有有效产品定义时可直接跳过 |
| 要不要加某一功能 | zach-feature-demand-validator：评论、搜索、社区交叉证据 |

上述能力有交叉，按数据源、具体问题和交付目标选择。后续经济测算和样品验收可接收任何一套的有效证据；不强制先转成某个技能的专用JSON。HTML、Excel或文本报告也可人工映射，但须保留文件/Sheet/行/锚点，不能从摘要推造评论ID。

## 轻量交接字段

按项目实际提供JSON或表格，不为凑格式重复抓数：

- project_id、marketplace、product_scope、target_asins、parent_child_map、spec_revision。
- as_of_date（分析截至日）、source_period（数据覆盖期）、collected_at（采集时刻）分别保留。
- source_artifacts：原始文件/查询、提供方、筛选条件、分页完整性、样本设计、数据单位。
- evidence：id、claim、source_pointer、review_id（如有）、ASIN/父体、independent_sample_count、denominator、limitations。
- evidence_state：observed/quoted/estimated/inferred/unknown；collection_state：available/empty/not_collected/failed/partial；不以0代替未知或失败。
- decisions：候选、支持和反对证据、已验证边界、proof_needed、负责人、下一步。
- financial_inputs、spec_requirements、test_records 可独立附表，以evidence_id追溯。

一条共享父体评论不重复计数。定向/星级分层评论的样本占比不称市场发生率。评论需求存在不等于用户会付溢价，更不等于某套具体实现已验证。

Sorftime、卖家精灵、西柚、Excel等原始指标需记录定义与周期；周搜索量、月搜索量、估算销量、关键词购买率和本品广告CVR不得直接混用。缺乏实际接口口径核实时只做并列证据，不强行合并。

Go/No-Go分别记录需求、经济性、知识产权/准入、样品与资金条件。未通过的硬门槛不被综合高分抵消；报告、方案、样品、试产和量产状态分别维护。

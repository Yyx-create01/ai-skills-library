# 管线与契约（统一规则版）

Stage A `prepare_search_term_analysis.py`复用`clean_search_term_report.py`，归一化CSV/Excel、单ASIN过滤、时间窗原始量聚合后重算指标、词根聚类和身份硬标签。字段见field_mapping.md。硬标签不是相关性证据。

Stage B按term_classification.md分类词根、逐词覆盖并留否定证据。无法确定就标needs_listing_check，不设人为未决比例门槛。

Stage C `finalize_search_term_report.py`校验分类、加载`--policy`或`workbook.meta.decision_policy`，调用`decision_policy.py`，执行decision_rules.md，输出原六类文件。decision_policy为唯一执行规则；旧单步脚本已停止。

`meta`含asin/brand/site/report_type/target_acos/date_range/windows/baseline/has_orders_data/listing_context。`terms`含search_term/root_id/hard_tag/match_types/metrics(total,w7,w14,w30)/trend_flag；`roots`含root_id/term_count/sample_terms/metrics/hard_tag。清洗字段不足则保留未知，不用缺失冒充零。

`--policy`含currency、target_cpa或average_order_value、attribution_mature、baseline_reliable，可选warning_multiplier(1)/stop_multiplier(2)、绝对warning_spend/stop_spend、per_term预算与累计阶段指标。详见示例及decision_rules.md。脚本不从站点推币种、不从ACoS推毛利。

输出decision增加pause_test，与negative_candidate严格分开；CSV/HTML/Markdown/JSON暴露预算、成熟度和证据状态。HTML无外部依赖；候选不是广告平台批量操作文件。pending_ratio仅反映复核负担，不以降低它为目标改变事实。

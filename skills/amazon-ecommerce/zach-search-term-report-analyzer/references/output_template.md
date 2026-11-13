# 输出与验收

Markdown主报告、全词明细CSV、否词候选CSV、交互HTML、汇报HTML、run_summary.json共六类。暂停与否词分开；HTML可筛选暂停测试并展示预算、归因和证据状态。金额不默认美元。

每词保留decision/basis/confidence/reason及指标，并输出budget_state、budget(target_cpa/warning_spend/stop_spend/currency/source/scope/test_episode)、attribution_state、sample_state、zero_order_probability、cumulative_spend/orders、core_protected、classification_evidence。

核对聚合原始量、日期、缺失指标及输出间一致性。pause_test不得混入否词CSV；所有negative_candidate须有逐词证据；root否定还需完整范围审计。输出是待实施候选，不是未经定位的Amazon批量上传文件。待判定和低样本如实披露，不为了10%阈值改判。

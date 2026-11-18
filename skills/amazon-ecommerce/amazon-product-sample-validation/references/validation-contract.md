# 规格与测试合同 v1

每个项目使用 `project_id/spec_revision/as_of/currency/order_quantity`，currency是已归一的报价结算币种。每次材料、结构、供应商、工艺或包装变更都更新版本并确认受影响的复测项目。

## requirements

每项包括 `id/need_evidence_id/metric/unit/method/min_samples/allowed_failures/critical/approval`，以及至少一个 `min/max`。`min_samples`为正整数，`allowed_failures`为非负整数且小于min_samples；关键项critical=true时允许失败必须为0。approval包括 `by/at/basis`：负责人、ISO日期、阈值依据。没有真实批准不能由模型伪造。

所有requirements是当前版本的必过项目；探索性项目单列在报告中，不把缺测探索项混入已通过指标。法规/外观/兼容性等不能数值化的项目通过下述manual gates保留证据和审核，不用虚构数值替代。

## observations

每条包括 `requirement_id/sample_id/lot_id/spec_revision/value/unit/source/tested_at`。测试方法沿用requirement.method；不同条件须另立协议。一个样品对同一指标只占一个独立样本，多次重复先按预先批准的方法汇总，不把重复测量当独立样品。测试日期不得晚于项目as_of。

脚本只计算当前版本。旧版本结果保留并提示，不替代当前版本验证。样本不足为unverified；缺来源、单位不匹配或同样品重复记录为invalid；超出容许失败数为fail，关键项任何失败即fail。

## quotes

每个供应商报价包括 `supplier_id/spec_revision/quantity/moq/currency/incoterm/normalization_basis/unit_price/unit_freight/unit_duty/one_time_tooling/one_time_testing/lead_days/source/quoted_at/valid_until`。金额均归一币种且显式包含/排除项目，无费用也填0。normalization_basis描述换汇与交付地点/条款的换算；同一对比组必须一致，原始报价和换算证据另存。

报价合计=quantity×(unit_price+unit_freight+unit_duty)+one_time_tooling+one_time_testing；它不含广告、FBA、退货与仓储，因此不等于最终利润。qty<MOQ、数量不等于项目order_quantity、过期、旧版、不同币种、缺来源或归一依据的报价不参与排名。只有一个有效报价也可核算，但不能声称完成多供应商竞争性比价。

## manual_gates

`task_compatibility/compliance/ip_screening/economics` 每项包括 `status/source/reviewed_by/reviewed_at/spec_revision`。status为 `pass/fail/unverified/not_applicable`；pass和not_applicable都需来源、审核人、日期和当前版本；不适用需另附reason。合规和专利的pass代表已记录的指定范围审查，不代表全球无风险；外部专业意见的范围和限制另存。

进入pilot_candidate需全部数值项目pass、四项人工门有据pass/not_applicable、至少一个有效报价、无无效记录。任一明确失败为revise，其余为hold。该结果是评审候选，不是量产许可。

小批量计划需列批次追溯、检验标准、缺陷分级、抽样依据、退换/整改约定及负责人；真实试产完成后另记录结果和批准，不用候选状态代替。

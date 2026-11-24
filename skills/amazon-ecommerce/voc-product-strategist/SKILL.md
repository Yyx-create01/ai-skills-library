---
name: voc-product-strategist
description: 用已有 VOC 发现或产品证据评估拓品、SKU 定义、规格配比、组件与组套机会，形成产品方案及验证计划。
---

# VOC Product Strategist

## 目标

把评论转化为产品决策证据，回答“应该为谁、在什么任务中、提供什么产品与组套”。不要生成当前 Listing 文案。

## 工作流

1. 确认评论库范围：全集、随机样本、星级分层样本或定向样本。
2. 优先接收 review-analyzer-v3 的中性发现表与评论证据，按 finding_id 追溯任务失败、支持原文、反例及待验证点。已有历史飞书发现、Excel 和行为证据表也可直接映射。此处处理定位、SKU、组件数量和原型决策；优先按编号回查原文及反证。已有 development-handoff.json 可作为历史假设引用。

   如已有结构化产品计划，可用本包 scripts/product_plan/generator.py 的 命令（python scripts/product_plan/generator.py plan.json 输出目录） 检查并保存概念、SKU 与验证计划。只需评估产品方向时直接给出候选、证据强弱和下一步验证。

3. 阅读已有证据台账（或映射为 `review_evidence_ledger.json`），再回到评论原文补全本次决策所需的：人物、时刻、环境、约束、行为、任务、结果和根因。规则标签不是最终结论。
4. 区分本品与竞品；同一父体评论按 `review_id + 正文` 去重。正文未说明变体时，不要强归因到某个子体。
5. 聚合任务失败机制，区分：产品缺陷、兼容边界、规格选择、组件缺失、数量失衡、工具依赖、包装工作流和信息不足。
6. 生成定位候选，再生成组套候选。没有稳定任务链证据时，不要为了差异化强行组套。
7. 为每个候选输出验证门。样品和任务测试通过前，保持 `concept_only`，不要生成可发布新品 Listing。

## 输出合同

至少交付：

- `review_evidence_ledger.json`：逐评论原文锚点和行为证据链
- `failure_mode_matrix.json`：失败模式、独立评论数、ASIN覆盖和证据边界
- `positioning_options.json`：目标用户/任务、未满足需求、产品回应和排除边界
- `bundle_architecture.json`：组套类型、组件候选、数量状态和证明需求
- `prototype_validation_plan.json`：问题、任务链、组件、数量和产品定义五道验证门

详细字段见 `references/evidence_contract.md`。定位与组套判断规则见 `references/positioning_bundle_rules.md`。

## 证据边界

- 评论样本频次不能称为市场发生率、故障率或真实需求量。
- 一条评论最多归入一个主任务；次要问题可保留，但不得重复抬高主问题频次。
- 评论能证明问题和任务存在，不必然证明最佳解决方案。
- 共购只证明一起购买，不自动证明应该捆绑。
- 搜索词只用于语义、场景和买家语言，不用出现次数证明优先级。
- 精确组件数量和规格比例默认 `unproven`；必须由明确消耗证据、购物篮、样品测试或用户任务测试验证。
- 无证据的用户、场景、根因、组件或功能必须标记 `[推断]` 或 `proof_needed`。

## 决策门

按顺序检查：

1. `problem_exists`：原文能否证明问题真实存在？
2. `task_chain`：候选方案能否完成目标用户的完整任务？
3. `component_fit`：组件、工具和规格是否兼容？
4. `quantity_ratio`：实际消耗是否支持数量与比例？
5. `product_definition`：目标用户、场景、BOM和排除边界是否获批？

任一道未通过，都不得把候选写成已确定产品方案。

## 下游交接

需要经济测算时交给 `amazon-product-economics`；需要供应商规格、报价和样品验收时交给 `amazon-product-sample-validation`。两者也直接接收其他VOC技能的有效产物，不要求先经本技能。按 [项目交接规范](references/project-handoff.md) 保留来源、版本、样本分母和待验证状态。

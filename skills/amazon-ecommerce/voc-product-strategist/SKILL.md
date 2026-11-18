---
name: voc-product-strategist
description: >
  Analyze Amazon or ecommerce reviews to extract evidence-backed user tasks, failure modes,
  product-positioning opportunities, SKU definitions, component needs, bundle architectures,
  and prototype validation plans. Trigger when the user asks to use reviews for 新品开发、产品定位、
  重新定位、重新组套、套装设计、规格配比、SKU规划、产品定义、用户任务分析，或想判断评论能否支持
  某个产品/组套机会. Do not use as the primary skill for Listing copy, image, or A+ optimization.
---

# VOC Product Strategist

## 目标

把评论转化为产品决策证据，回答“应该为谁、在什么任务中、提供什么产品与组套”。不要生成当前 Listing 文案。

## 工作流

1. 确认评论库范围：全集、随机样本、星级分层样本或定向样本。
2. 优先复用用户已有的VOC证据，不强制重跑：`amazon-voc-analysis`的可追溯发现、`voc-comment-analysis`的逐条表、`voc-insight`的任务失败/产品定义、`review-analyzer-v3`的行为证据和改进假设均可输入。按本次定位/SKU/组套问题映射所需字段，保留原文锚点和原有证据限制。已有有效产品定义可直接交给测算或打样技能，不把本技能设成必经步骤。

   本技能是产品决策方法，**不内置自动评论分析引擎**，无需运行脚本即可开展分析。旧版 `main.py` 预处理器属于外部项目；仅在该项目已安装且确需预处理时使用：

   ```bash
   python scripts/run_project.py --check
   python scripts/run_project.py --project-root /absolute/path/to/project -- data/reviews.xlsx --product-name "品类名称"
   ```

   也可显式设置 `VOC_PRODUCT_STRATEGIST_PROJECT`。没有外部项目时复用已有VOC产物，不另建评论分析器，不假称预处理成功。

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

# 共用六节点清理与落稿

Clean Cut 直接执行本流程；主题 Cut 复用前四步，只生成清理证据，然后进入主题编排。两种模式的前置清理均保留独有内容与原顺序，不按主题相关性、篇幅或结构删选。原 Query 不改写；清理节点仅从中确定清理类别和明确排除项。高召回不授权删除，语义整理无损覆盖，四个审核只删除冗余并核对实际原声中的动作、关系与限定。六节点、输出协议和预算不变，主题选择仅归后续三个主题 SkillModel 节点。

## 工具与引用

所有脚本使用 `RunProcessorScript(script={kind:"skill",skill_id:"studio.edit.speaker_cut"}, arguments={operation,...})`。引用字段必须服从当前可见 Tool schema：Resource Protocol v2 使用 `sources={key:{artifactRef:ref}}`，v1 才使用 `input_refs={key:ref}`；两者禁止混用，同一轮不得从 v2 降级为 v1 探测参数。
只使用这个 `script` 入口，不同时传顶层旧 `skill_id`。共用清理 operation 的 arguments 字段如下，不添加 assetIds、Query 或其它字段；素材身份从 transcript 引用解析。主题阶段独立 operation 见 [主题 Cut 编排](topic-cut.md)。

| operation | arguments |
| --- | --- |
| prepare_source 原素材 | `{operation:"prepare_source",input_type:"assets",cut_mode,long_silence_policy}`，cut_mode 可省略，默认 `clean_cut`；主题必须为 `topic_cut` 且不传 long_silence_policy |
| prepare_source 草稿 | `{operation:"prepare_source",input_type:"draft",draftRef,long_silence_policy}`，可显式传 `cut_mode:"clean_cut"`，不接受主题模式 |
| analyze | `{operation:"analyze",page}` |
| prepare_semantic_units | `{operation:"prepare_semantic_units",page,flows}` |
| prepare_deletion_validation／prepare_retained_review | `{operation,page,flow,flows}` |
| finalize | `{operation:"finalize"}` |

脚本输出 `outputs[].ref` 为受管 Artifact；`summary` 给分页及基线信息。不传本地路径，不把 input URI、metadata 或展示名称冒充 Artifact。

Clean Cut 的 `long_silence_policy` 可省略，默认冻结为 `auto_remove_over_2000`。只有原 Query 明确要求保留长停顿／静音，或给出不同停顿阈值时传 `query_controlled`，继续由既有模型合同处理；一般的“自然”“流畅”不构成覆盖。Topic Cut 不接受此参数。旧 source ledger 没有该字段时按 `query_controlled` 兼容，不能为进行中的旧任务补写默认值。

引用映射中固定：`source_snapshot` 是 prepare_source 的 summary.source_snapshot_ref；`ledger` 按下述冻结规则确定。`summary.ledgerBinding={outputId:"source_ledger"}` 时，只从同次 `outputs` 中取该 output_id 的受管 ref；`{inputKey:"ledger"}` 表示沿用本次输入 ledger，不换新引用。摘要不提供脚本内部 URI 作为 Artifact。证据每次按当前数组位置重新使用连续的**十进制三位编号** `r000,r001,...,r009,r010,r011`；`r009` 之后绝不是 `r00a`。不得缺页、重复或混入旧结果，也不得沿用上一阶段的旧键名造成空洞。完整复制工具返回的 ref，包括末尾校验部分，不根据相似 URI 拼写或推测。脚本按明确 helper／页号整理传输顺序并在 summary 记录移动，不丢弃或改写结果；整理不代替完整性验证。引用读取失败且工具允许重试时，只能对照工具原始返回纠正误抄的同一引用一次；否则停止。不能移除该页、缩减证据集合或读取本地路径绕过。

**首次调用按输入事实选择。** 原素材先对全部选定视频执行一次完整转写请求且不传 `ranges`：Resource Protocol v2 使用 `AnalyzeAsset({sources:[{source:{artifactRef:...}}],full_transcript:true})`，v1 使用 `AnalyzeAsset({assets:[{asset_id:...}],full_transcript:true})`；严格服从当前可见 Schema，不跨协议探测。只要整体至少成功返回一个完整 `transcript_ref` 即可继续；prepare_source 的引用映射必须包含本次所有成功返回的完整 transcript_ref，按原素材顺序压紧为连续 `r000...`，但不要求每个选定视频都有引用。没有完整引用的视频不进入本轮剪口播执行范围，作为未处理素材报告；不得伪造空引用、把 timeout 解释成无语音，或为了凑齐素材自动轮询／重放 AnalyzeAsset。若完整 transcript_ref 数量为零则停止。仅有草稿且资源映射完整时，先 prepare_source 再按返回素材以同样形态取得 ASR；任务同时提供源草稿和原视频时，仍按草稿输入规则取得并传入所需 transcript_ref，供 Processor 严格绑定 revision 工作草稿。两种输入从首次 analyze 起，每次 Processor 都必须同时传 `ledger`、`source_snapshot` 和本阶段所需证据：analyze 的 rNNN 是完整 transcript_ref，后续清理阶段的 rNNN 才是固定阶段的模型结果。只有 transcript_ref、没有冻结账本的 analyze 不是合法调用；不要用失败调用探测参数。任何 `retryable=false` 立即停止，不能切换 input_type、重放同一引用或猜 Runtime 内部 ref。错误明确指出 unknown、reversed、cross-asset 或 read-only 地址时，这是模型证据地址非法，不是缺少 STAGE_INPUT_REFS；不得删除、补加或重排引用后重试，也不得在没有核对实际调用参数时宣称漏传某页。

`SkillModel(skill_id="studio.edit.speaker_cut",helper_id=...,input_ref=PAGE_REF,query=ORIGINAL_QUERY)` 自动读取 [model-tasks.json](../model-tasks.json) 中的独立合同。PAGE_REF 是上一步 Processor 的 `outputs` 中 `output_id="page"` 对应的完整 `ref`，不是 transcript_ref，也不是协议前缀。编排 Agent 只看 summary 并传引用，不 Read ASR／page／模型结果，不另读 model-tasks.json 或模型合同；只有最终 selection 需要 Read。

首次使用上述模板前，检查当前 Editing 子 run 已有 `Skill(action="load",skillId="studio.edit.speaker_cut")` 的成功回执。父 run 的 `load` 不继承，读取 `SKILL.md` 不产生加载授权。未加载时不得发起 SkillModel；如因此报 `skill_model_skill_not_loaded`，补做一次 `load` 后只重试原页一次。

**分页 SkillModel 必须逐页串行。** 对同一个 helper／阶段，严格执行 `准备第 N 页 → 调用该页 SkillModel → 等待工具成功返回 result_ref → 准备第 N+1 页`。任何时刻只允许一个该阶段的 SkillModel 页面调用处于执行中；不得先准备全部页面后批量调用，不得在同一轮、同一工具批次或并行分支中提交多页。工具进入“执行中”不等于完成，只有成功结果中的 `result_ref` 才允许推进页号；页面失败沿用本流程既有停止规则。

每次准备成功后以 `summary.evidenceHandoff` 为槽位唯一依据：同阶段下一页调用必须原样携带 `stagePageInputRefKeys`，其中 `requiredCarryRefKeys` 固定包含 `ledger` 和 `source_snapshot`；把当前页 SkillModel 的 result_ref 保存到 `currentPageResultKey`，核对整阶段键等于 `stageResultKeys`。全部页成功后，下一阶段必须使用 `nextStageInputRefKeys` 的完整精确集合，其中清理证据链为 `nextStageChainKeys`；不能只传 `rNNN` 而漏掉冻结引用。不要自行心算、覆盖旧槽位或根据 Artifact 哈希判断阶段。该提示只描述引用运输，不代替 Processor 对 helper、页号和完整输入的校验。

## 编排

1. **准备至少一份完整 ASR 和输入账本。**
   - 原素材：仅当前草稿为空时按素材顺序对全部选定视频调用一次完整转写请求；v2 使用 `AnalyzeAsset({sources:[{source:{artifactRef:...}}],full_transcript:true})`，v1 使用 `AnalyzeAsset({assets:[{asset_id:...}],full_transcript:true})`，**必须不传 `ranges`**（`full_transcript` 与非空 `ranges` 互斥，同传会整批 `invalid_request`）。然后 prepare_source，arguments 带 `input_type:"assets"`，rNNN 只传本次成功返回的全部完整 transcript_ref，并按原素材顺序连续编号；至少有一个即可继续。脚本在模型决策前冻结有完整 ASR 的素材与原生资源的共同可执行范围，后续预览和最终 Selection 原样复用，不再额外修剪首尾；边缘部分词保留原文并转为只读块，完全落在范围外的正文则停止，不静默丢词。缺完整 transcript_ref 的视频不参与本轮 Selection，最终结果必须列为未处理素材；不得把 ASR timeout 当作无词静音，也不得自动重试补齐。本路径只要完整 ASR，不在同一次 AnalyzeAsset 中夹带局部 range query；若另需画面/局部事实，另开只带 `ranges`、不传 `full_transcript` 的调用（可同轮并发）。
   - 草稿：当前非空草稿已经承载待清理素材时优先走此路径，即使任务同时携带原素材。arguments 带 `input_type:"draft",draftRef`，其中 draftRef 必须是任务 draft 输入的完整 `ref`，不是 assetId 或 Runtime revision ref。若任务同时携带原视频，先按当前协议使用上一条相同的完整转写请求且不传 `ranges`，再将全部 transcript_ref 作为连续 rNNN 传给本次 prepare_source；若仅有草稿且已有完整素材映射，则先 prepare_source，再按返回素材引用以当前可见 Schema 请求 AnalyzeAsset（`full_transcript:true`、不传 `ranges`）。图片不请求 ASR。只有图片而 no_effect=true 时直接说明无语音可清理，保持草稿不变。
   - 原素材整体至少一个条目的 `coverage.asr="ready"`、完整 transcript_ref 及 blueprint_ref 齐备后继续；对所有成功条目仍要求三者完整。若 partial 仅指画面概览缺项，保留警告，不把它当作 ASR 缺项；单项 ASR partial 或缺引用只记为未处理素材，不阻塞其余成功条目，全部条目都没有完整 transcript_ref 才停止。该放宽仅适用于原素材路径，不改变草稿输入的严格素材绑定。带 transcript 的 prepare_source 已冻结原生句段证据和完整转写指纹；未带 transcript 的草稿账本只在首次 analyze 输出补齐证据的 source_ledger。在进入审核前按 ledgerBinding 从 outputs 取一次，后续固定不换。各页 analyze 使用同一组完整 transcript refs，后续输入事实变化直接停止；旧未补齐账本不能进入审核。source_snapshot 始终不变，不用“最新”账本替换已有模型结果绑定的账本。
2. **固定高召回。** 用 `RunProcessorScript` 执行 analyze，rNNN 传完整 transcript refs，page 从0遍历 summary.pageCount；每页 analyze 返回 PAGE_REF 后，立即单独执行 `SkillModel(skill_id="studio.edit.speaker_cut",helper_id="review_deletions",input_ref=PAGE_REF,query=ORIGINAL_QUERY)`，等待该页成功返回 result_ref，按页序加入 HIGH_REFS 后才准备下一页。草稿窗口无语音且 no_effect 时保持草稿不变。analyze 的 page 仍为原高召回格式，不携带原生句段映射；映射只存私有 source_ledger。此步不调用 prepare_deletion_validation；后者只属于下面两个 XML 流程。高召回每页最多384个决策单位，并以32K估算输入为硬上限；只提供后台关联线索，不授权删除。
3. **确定流程并整理语义单元。**标准剪口播、混合清理、卡词／结巴用 `flows:["repetition","local"]`；明确只重复／重录用 `["repetition"]`，明确只水词／停顿用 `["local"]`。流程选择不扩张 Query 授权。初始化 CHAIN_REFS=HIGH_REFS。
   - flows 包含 repetition 时，新增一次独立语义整理阶段：固定 STAGE_INPUT_REFS=HIGH_REFS，执行 prepare_semantic_units，arguments 带完整 flows、page；每页 rNNN 均传同一份 HIGH_REFS。按页执行 prepare 与 [organize_semantic_units](../model/organize-semantic-units.md)，当前页成功返回 result_ref 后才进入下一页；收齐全部 result_ref 后按页序追加到 CHAIN_REFS。此阶段只划分源词范围，不删除、不选版本；不能省略或用高召回结果代替。
   - 每页用 editable／readonly 分开待整理正文与相邻上下文，partitionRanges 只声明必须完整覆盖的可执行范围，不替模型分句。模型独立整理各页，脚本编译无损分区并生成稳定 uN，不推断版本或删除；跨 ASR 合并、句内试说拆分及端点规则归语义整理合同。没有可靠原生句界但词地址可靠时仍可整理。无词边界的正文只读保留，报告 incomplete。AnalyzeAsset 透传原生句段证据；旧 MediaIndex 缓存缺失来源时仅补取一次版本化证据，V3 缓存不承诺自动补取。来源仍缺失时保留缺失标记，不伪造 ASR 句界、不清全局缓存，也不由 Agent 循环重试。
   - 明确只做 local 时跳过语义整理，其余局部链路不变。
4. **重复与局部双流程。**

| flow | 初审 | 终审 |
| --- | --- | --- |
| repetition | [review_repetitions](../model/review-repetitions.md) | [review_retained_repetitions](../model/review-retained-repetitions.md) |
| local | [review_fillers_pauses](../model/review-fillers-pauses.md) | [review_retained_fillers_pauses](../model/review-retained-fillers-pauses.md) |

   使用上一步 CHAIN_REFS，每个 flow 依次：
   - 每阶段开始复制冻结 `STAGE_INPUT_REFS=[...CHAIN_REFS]`，并另建空的 `STAGE_RESULTS=[]`。本阶段每一页都只传同一份 STAGE_INPUT_REFS；当前页成功后仅把 result_ref 放入 STAGE_RESULTS，绝不能把它加入下一页输入。全部页完成后一次执行 `CHAIN_REFS.push(...STAGE_RESULTS)`。进入终审时再按更新后的 CHAIN_REFS 重新冻结一份新的 STAGE_INPUT_REFS，因此终审必须包含已收齐的全部初审结果。每次传输都把完整冻结数组从 `r000` 开始按十进制重新编号。
   - prepare_deletion_validation：arguments 带 flow、完整 flows、page，rNNN 传 STAGE_INPUT_REFS；从第 0 页开始逐页准备并调用对应初审，当前页成功返回 result_ref 后才进入下一页。收齐所有页后，才把结果按页序追加到 CHAIN_REFS。
   - prepare_retained_review：重新固定 STAGE_INPUT_REFS，参数及串行遍历方式同上；当前页成功后才进入下一页，收齐全部终审页后再追加到 CHAIN_REFS。
   - 重复初审／终审接收冻结的 uN 连续原文，不插入词锚点或停顿标签、不重新分句；单元属性汇总内部停顿次数／总时长／最长时长，前后等待单列。信息等价时才比较整套讲法流畅度，不设固定扣分或自动删除。同义完整讲法只选一套，保护独有信息与补全。局部流程继续使用原 wN 及精确停顿地址，不能重选整套讲法。详细判断归各模型合同。
   - 初审输出本页完整计划，并在同次调用内完成自身的误删／漏删检查。终审优先读 retainedXml，只列新增删除；不逐项确认初审，不传初审动作清单。recoveryXml 仅为严重残句或必要信息缺失提供原文对照，restorations 明确列出例外恢复块。
   - 终审字段齐全且 reviewComplete=true 后，脚本沿用未被明确恢复的初审删除，合并新增删除并重新计算预览／自动空隙清理。空终审表示无新增修改，不表示恢复原文；缺字段、缺页或旧协议失败。局部流程从重复终审后的真实剩余正文开始，不能恢复或重选前一流程删掉的讲法。
完成前四步后，Clean Cut 继续以下落稿；主题 Cut 先执行 [主题编排](topic-cut.md)，不得提前应用清理 Selection。

5. **单次受控落稿。** finalize 的 rNNN 传完整 CHAIN_REFS，不分页。得到 final_plan、deletion_report 和 `cut_draft_state`；其中由 Processor 冻结唯一 Selection、原 source_snapshot_ref、cutMode、计划 hash 与 Selection hash，summary 给出 `draftEditingScriptOutputId:"cut_draft_state"` 和精确 evidenceHandoff。
   - 不 Read `cut_draft_state`，不展开、复制、分页或重建其中的 Selection；将 Processor 返回的完整 Artifact ref 作为唯一 `script_ref` 单次调用 `DraftEditing`，不得同时传 `selection_expression`、`source_snapshot_ref` 或 `execution_manifest`。Runtime 只接受当前 run 中已注册的本 Skill Processor 产物，验证身份、schema、hash 与冻结快照后，内部通过原有 Selection 写入链路原子应用并取得 canonical 回读。
   - 只有返回 `draft_status=applied` 且 `script_execution.deliveryComplete=true` 才算清理落稿完成。结构化安全拒绝同样结束本轮：不读取状态内容后改投普通 Selection，不删除既有主轨 ID 后追加新 ID，不改写最终计划。若返回 source_snapshot_changed 或 `replay_safe=false`，旧计划即失效，停止本轮；不得换 snapshot、重编同一计划或手写第二份 Selection。
6. **完成清理并进入必做后处理。** DraftEditing 返回成功、draft_status=applied、`script_execution.deliveryComplete=true` 且有效回读已取得后，清理阶段结束；prepared/actualDraftApplied:false、partial 或缺失回读均不表示清理已完成。no_effect 仅在已确认当前草稿有效可用时允许继续，并说明未发生清理变更，不能声称清理效果已验证；没有有效草稿时不假设已有可交接产物。清理失败时停止并报告，不通过包装绕过失败，不发布旧草稿或计划预览作为本轮清理结果。
   - Editing 随后必须读取主 Skill 的“默认红白后处理”和[红白后处理合同](templates/red-reference-planning.md)，在最新草稿上完成字幕识别、字体召回、红白规划／编译、第二次 DraftEditing 和有效回读。红白失败时最终任务失败；不能只交付 Clean Cut 草稿。
   - 红白完成后再按上游策略处理 BGM 或其他剩余编辑，保留用户明确排除项。不要求逐项授权其它包装组件，也不由本 Skill 替通用流程选择组件。
   - 以清理成功返回的最新草稿引用、canonical 回读及当前资源映射为后续基线；需要快照时重新获取，不复用清理前 source_snapshot、旧 Selection 或旧时间位置。字幕识别以清理后的主轨为目标，其他包装按该时间线定位，不重新从完整原素材装配主轨。
   - 本 Skill 的“单次落稿”只约束清理阶段。红白后处理及其它后续编辑可以正常调用 DraftEditing，但不能重复应用清理计划。红白和所有剩余工作完成后，再用最新有效草稿执行 SubmitResult；清理与后处理之间不提前提交最终结果。

## 合同、预算与验收

高召候选由[脚本精确去重](../scripts/lib/high-recall-candidates.mjs)：同页、同数组、源词起止地址与类型完全相同的项保留第一次；停顿按同一 gap 地址处理。原始模型结果不改写，final_plan.highRecallDataFiltering 记录数组名、重复项与保留项的下标（从0开始）及候选地址，finalize summary 给出去重数。不同类型、嵌套或部分重叠范围不合并；不根据文字相似度去重，不新增删除。JSON 缺项、类型、地址及资源检查仍按既有协议执行，不为纯重复枚举消耗格式修复。

[高召回合同](../model/review-deletions.md)、语义整理和四份审核合同由框架加载，均关闭 thinking，模型路由与调用方式不变。语义整理协议 v6、重复初审 v5／终审 v7、局部初审 v3／终审 v5。模型只输出协议常量、完成标记和语义动作，不复制 analysisId、baseSnapshotId、snapshotId、pageIndex、pageCount。脚本通过[请求绑定](../scripts/lib/xml-request-binding.mjs)核对受管 evidence.v3 的 helper 和完整原始 input，再从 input 绑定身份；后续快照同时包含输入及模型决定，旧协议、改动输入和错页仍失败，不伪造或改写模型返回。

语义整理按[零覆盖边界规则](../scripts/lib/semantic-boundary-filter.mjs)最多忽略一项页首空边界：仅限结果第一项恰为同实例紧邻上一页的末词，不覆盖本页任何词。它不构成单元或删除，原始返回不变；final_plan、deletion_report 的 semanticBoundaryFiltering 和 finalize summary 的 semanticBoundaryNoopCount 留痕。有效单元仍须完整、按序覆盖本页，其他越界、未知、重复端点、缺词或跨实例仍失败；不让 Agent 修改结果或另发语义重试。

两个终审只输出新增删除和 restorations。恢复依据仅在 recoveryXml 的 dN 标记中，私有账本不变成待审清单。未恢复的初审动作保留来源，新增动作记 originStage=final，恢复记 final_plan.finalReviewRestorations；deletion_report 的 plannedActions、restorations 分别列出实际编译动作和恢复，不把沿用初审伪称终审重新授权或实际落稿。

优先单页。语义整理按源词正文和完整分区输出预算分页，输入软目标8K、硬上限32K；关联组超出软目标时保持完整但不得越过硬上限，不按固定词数或时长切句。重复初审、局部初审和 Topic 初审统一使用32K输入硬上限，终审统一使用64K输入硬上限。红白规划使用64K输入硬上限且每页最多64 cues。超过偏好时沿本流程句段分连续页，最多前后六句只读上下文；语义整理不切原生 ASR 句段，重复审核不切冻结单元。初审完整删除块、关联依赖及复合停顿不拆开。终审计入 retainedXml、recoveryXml 及恢复能力的输出预算，不按逐项确认数量分页，也不采用初审密度偏好。单组超预算或超过32页明确失败，不截断或增加语义重试阶段。

SKILL 的 [model-tasks.json](../model-tasks.json) 使用 `tokenBudgetPolicy: provider`：SkillModel 宿主不设置输入/输出 token 上限，也不向模型请求发送 `max_tokens`；实际上下文和输出容量由模型服务决定。脚本只在 SKILL 内按上述32K／64K阈值规划每页证据；这不是模型请求配置。输入估算计入合同、schema、Query／信封预留和证据，格式修复保留同一策略。服务端拒绝或截断时停止，不裁剪证据或补写缺失判断。

脚本只保留必要协议、寻址、归属、资源预算和草稿基线检查，不判断语义。草稿变化即拒绝旧计划，不自动重跑。SkillModel 内部最多一次格式修复；返回 failed 或 Processor 返回 blocked 且 retryable=false 时停止本轮并报告阶段和原因，不另发语义重试、不猜 operation、不用原文绕过缺失结果。

局部审核的 cuts 是稀疏删除集合。若模型把一个非短页的每个可编辑词都逐词枚举为 filler，Processor 以 `local_review_enumerates_every_word_as_filler` 阻断，并报告 pageIndex、editableWords 和 fillerSingletons；这表示模型把局部清理误做成了全文分类，不是素材时长、分页数量或输出 token 不足。不得放宽 maxCuts、缩小分页后重放同一语义结果，或合并这些动作使其通过。普通数量超限分别报告实际 cuts／pauseCuts 与本页 limit。

[短片段处理](../scripts/lib/xml-short-fragments.mjs)：按实例内连续保留区间计算播放时长，严格小于2000ms且不与任何ASR词（含部分词）或只读正文重叠、并与已授权删除相接的残留空隙由脚本删除。未因删除形成的原始空区间不清理；图片、跨实例边界和原有自然换气不因此扩大删除。仅局部终审的 retainedXml 用 `<short_fragment duration_ms="毫秒" from="wN" to="wN"/>` 标出含词短片段，只作检查线索，仍由原流程合同决定是否删词。初审预览、终审结果和最终落稿复用同一编译器；恢复或新增动作后重新计算，不能沿用旧自动删除。final_plan 和删除报告的 automaticCleanup 单独记录规则、源范围、流程及播放时长，不伪称模型授权，不计入模型删除动作数。

当冻结策略为 `auto_remove_over_2000` 时，Clean Cut finalize 在全部模型审核与恢复动作编译完成后，用最终 exclusions 重新计算 `retainedPauses`。播放时长严格大于 2000ms 的片头、片尾或句间可证明无词静音，以 `wordless-final-silence-gt-2000ms.v1` 删除其全部真实源片并记录 pause ID、精确源区间和复合停顿总播放时长；恰好 2000ms 不删。该规则不增加 SkillModel 节点或授权动作数，不进入恢复清单，不跨图片、非连续实例或不可寻址区域，也不删除整条没有 ASR 语音的草稿视频片段。Topic Cut、`query_controlled` 和缺字段旧 ledger 不执行该规则；短残片规则保持原样。

删除完全被前一流程或本流程沿用的初审动作覆盖时，仅作幂等无操作，final_plan.dataFiltering 区分两种来源并记录阶段、地址和新增删除时长 0；不计作新增清理。单项 unitCuts 或局部 cuts 若引用未知、跨素材、逆序、当前页范围外、不可用或只读地址，以及单项 pauseCuts 引用当前页范围外或未知停顿时，脚本只过滤该删除项，在 final_plan.dataFiltering 记录原始项、类型、页号、下标、原因及新增删除时长 0；其他合法项继续编译，终审分页依赖也忽略这些被过滤项。模型原始证据不改写；字段结构、删除类型、证据顺序、输出数量上限、与语音相交的停顿及会切到未选词的范围继续严格校验，绝不裁剪或猜测修正范围。

完整试跑交付真实 MP4、Trace、最终计划／草稿区间一致性结果；隔离成片评测只接收原 Query 和最终 MP4。缺少真实导出、人工 golden 或工程评测支持时明确 `incomplete`；删除更多、视频更短或结构测试通过不等于质量提升。

---
skillId: studio.edit.speaker_cut
name: 智能剪口播
description: 原声口播剪辑：Clean Cut 去水词、停顿、重复、卡词和失败重录并保持原顺序；主题 Cut 按主题选段、整理口播稿、提炼重点或调整结构，先清理再按原声编排。支持单条／多条原始视频；已有纯主轨草稿只支持 Clean Cut。成功落稿后默认必须追加红白双语字幕后处理；未指定发布平台时固定询问抖音 9:16、B站 16:9 或小红书 3:4，选择后自动使用对应画布。自由改写和生成旁白走通用链路。
---

# 智能剪口播

至少一份完整 ASR Artifact 提供原文事实，模型决定语义，脚本提供稳定地址与精确执行。一个入口、两种模式，不用主题取舍冒充水词或重复删除。

## 先选择剪法

Director 默认可发现本 Skill，并可读取说明识别原声清理或稿件整理的适用范围；具体剪辑由 Editing 加载规则与模型合同后执行。Director 不执行本 Skill 脚本或加载内部依赖，也不强制先生成 ScriptOutput。

| 用户诉求 | 模式与边界 |
| --- | --- |
| 剪口播、去水词／停顿／重复、让表达流畅 | `clean_cut`：保留信息与原顺序 |
| 按主题整理、只保留某主题、重新组织口播稿、提炼重点并调整结构 | `topic_cut`：先完整清理，再选段编排 |
| 主题选段且明确不改变顺序 | `topic_cut`，全局编排采用 `orderIntent=preserve_source` |
| 整理结构但没有给主题 | `topic_cut`，从真实原声归纳板块 |
| 仅“精简一下”，没有主题或内容取舍要求 | 默认 `clean_cut`，不删除独有观点 |
| 清理／主题整理与字幕或包装并存 | 先完成所选模式、落稿并回读，再执行内置红白后处理；其它明确需求随后走通用编辑 |
| 自由改写台词、生成旁白、纯包装、按画面混剪 | 通用链路，不套用本流程 |
| 已有草稿要求主题重排 | 首版不支持，明确说明，不退回完整源素材 |

主题 Cut 默认包含清理，只产出原声能拼出来的稿。用户明确不要清理时退出该组合模式，交接通用选段流程，不能把“整理”扩写为清理授权。用户另有明确确认要求时尊重要求；没有时不添加稿件确认环节。

“只用原声、不改写”限制台词来源，不代表保留播放顺序。主题召回只寻找原声候选；全局编排根据原 Query 区分明确保序、按指定结构组织或自主归纳主题，复核检查冻结意图与真实拼接稿是否一致。

## Editing 交接前输入门禁

Director／Main 必须先解析本轮真实编辑输入，再创建 Editing 子 run；“用户提供的素材”“当前视频”等自然语言不是可执行绑定。

- 原始素材路径：若当前调用上下文没有明确 `assetIds`，由 Director 先加载 Hub CLI（`hub-cli`）Skill 查询可见素材，从本轮用户提供且可见的素材中取得准确 ID；冻结选择后，使用 `operation="create"`、对应 `aspectRatio` 和非空 `assetIds` 创建唯一一次 Editing 子 run。
- 已有草稿路径：使用 `operation="revise"` 并传入唯一、完整的 `draftRef`；不能用素材 ID、节点 ID或自然语言描述代替。
- 素材或草稿存在歧义时先询问或停止，不能猜测。不得先创建一个无 `assetIds`／`draftRef` 的 Editing、等待其失败，再查找素材并重开第二条剪辑链路。
- 进入 Editing 后只使用父 run 已冻结并随交接传入的输入；输入绑定缺失时失败退出，不由子 run 扫描全素材库补选。

## 发布平台与画布硬门禁

在任何 ASR、清理、落稿或红白后处理开始前，先从真实用户消息确定本轮发布平台。用户已明确平台或画幅时直接映射，不重复询问；否则只发送以下固定问询并停止执行：

> 请选择成片发布平台（选择后将自动设置画布并继续执行）：
>
> 1. 抖音（9:16）
> 2. B站（16:9）
> 3. 小红书（3:4）

| 用户选择 | 冻结画幅 | 标准画布 |
| --- | --- | --- |
| 抖音 | `9:16` | `1080×1920` |
| B站 | `16:9` | `1920×1080` |
| 小红书 | `3:4` | `1080×1440` |

用户回答序号、平台名或对应画幅都视为同一选择。一旦选定，本轮冻结该画幅，不再二次询问，不因素材尺寸自行改选。原始素材／空草稿路径交接 Editing 时传对应 `aspectRatio`，使首次落稿直接生成目标画布；不先生成跟随素材的草稿，再试图修改已有草稿根画布。

已有草稿仅在实际画布与冻结画幅一致时走 `revise + preserve`。不一致时明确停止：当前通用 DraftEditing 不支持安全迁移已有草稿根画布，不通过手写 XML、伪造新草稿或绕过安全校验冒充自动调整。

## 输入与真实 Query

- 原素材：仅当前草稿为空时，明确选择单条或多条原始视频。先读下方共用清理参考，对全部选定视频请求一次完整 ASR；整体至少取得一个完整 `transcript_ref` 即可继续，不要求每条视频都成功。将所有成功返回的 `transcript_ref` 按原素材顺序传给 `prepare_source(input_type="assets",cut_mode=所选模式)`，冻结本轮实际可执行的素材范围和模式；不能先空调用 prepare_source。没有完整 `transcript_ref` 的视频不进入本轮剪口播执行范围，必须作为未处理素材在最终结果中明确报告，不得伪造空转写、把 timeout 当作无语音，或为补齐它自动轮询／重复调用 AnalyzeAsset；若一个完整 `transcript_ref` 都没有则停止。省略 cut_mode 兼容 Clean Cut。新建 Clean Cut 默认在全部审核与恢复后自动删除播放时长严格大于 2 秒的可证明无词静音；用户明确要求保留长停顿或指定其它停顿阈值时，prepare_source 必须传 `long_silence_policy:"query_controlled"`，不能把该覆盖参数用于 Topic Cut。
- 当前非空草稿已经承载待清理素材，或用户明确传入 draftRef：固定使用草稿 Clean Cut，先读[草稿输入规则](references/draft-input.md)；修改过的视频片段默认统一为 1 倍速。`draftRef` 始终使用任务中 draft 输入的完整 `ref`，不能猜测 Runtime 的 revision 工作引用或传 assetId。任务同时提供原视频时先取得其完整 transcript_ref，并与 prepare_source 同批传入以完成严格素材绑定；不支持或有歧义时退出，不改用全素材。
- 同时有已有草稿与新素材、编辑对象不清楚时，只询问编辑对象。超过现有两小时范围或资源预算时明确停止。
- 本 Skill 没有新增 Skill ID、别名、安装过程或权限例外；已授权的包装 Skill 仍遵守用户排除项。

所有 SkillModel 继续采用 [model-tasks.json](model-tasks.json) 的 `querySource: root-user-messages` 与 `queryPolicy: strip-asset-mentions`：从同任务根运行的真实用户事件读取原 Query，按原顺序保留补充，仅去掉启动镜像及全部 `{{asset…}}` 素材标记和其空行。非素材标记及其他原文不变。找不到可信正文就停止，不采用 Director 扩写指令、Agent 自填摘要或改写稿替代。正常调用、格式修复和证据使用同一 Query。

## 按需读取与执行

进入 Editing 子 run 后，在第一次 `SkillModel` 前必须先在该子 run 内成功执行一次 `Skill(action="load",skillId="studio.edit.speaker_cut")`。Director／父 run 的加载记录不能代替子 run 加载，`Skill(action="read",resource="SKILL.md")` 也不等于 `load`。只有当前子 run 的 `load` 返回 `status="completed"` 后才能准备和调用第一页 SkillModel。若首次误报 `skill_model_skill_not_loaded`，只允许补做该次 `load`，再原样重试当前页一次；不重新准备页、不推进页号，再次失败就停止。

两种模式先加载 `jianying.hub.studio_lyra_xml_timeline_builder_v2` 并同批读其 `references/selection.md`、`references/segment-visual.md` 与 `references/timeline.md`，然后读取[共用六节点清理与落稿](references/clean-cut.md)。

```text
至少一份完整 ASR／输入账本
  → 高召回 → 语义单元整理 → 重复初审、终审 → 局部初审、终审
  → Clean Cut：finalize
  → 主题 Cut：主题召回 → 稿件编排 → 重排复核 → finalize
  → Processor 冻结 `cut_draft_state` → 单次 DraftEditing 受控落稿＋有效回读
  → 红白字幕后处理：Processor 发布受管批处理脚本 → DraftEditing 串行验批、落稿并产生完整交付凭证
  → 按需其它编辑 → SubmitResult
```

- Clean Cut 的六节点、单类清理分流、原顺序和预算不变，不读取或调用主题合同。
- 主题 Cut 固定使用完整六节点、`flows:["repetition","local"]`，前四步收齐清理证据后读取[主题 Cut 编排](references/topic-cut.md)，此时不能提前 finalize 或落稿。
- 主题召回、稿件编排和重排复核全部调用 **SkillModel**，依次使用 `recall_topic_units`、`compose_topic_manuscript`、`review_topic_manuscript`。Processor 只准备证据、校验和编译，不调用模型；不让编排 Agent 自行代做这些判断，也不转给 Script Agent 或直连模型。
- 所有分页 SkillModel 阶段严格串行：一次只准备并调用当前页，不在同一轮或同一工具批次发出多页调用；只有当前页成功返回 `result_ref` 后，才准备并调用下一页。`pageCount` 只用于确认遍历范围，不授权并发预取或并发执行。
- 前置六节点不做主题筛选：高召回提供清理线索，语义整理无损划分全文，四个审核只去冗余并保留独有表达、关系和原顺序。原 Query 中的主题／篇幅／结构要求不能变成前置删除授权。主题取舍只发生在清理完成后的三个主题 SkillModel 节点；它们只使用真实保留正文，不恢复清理删除。两类证据分开。
- 编排 Agent 只读取 summary、传递受管 Artifact，不展开全部 ASR／page／模型结果，不猜引用。ledgerBinding 指定取 outputs 的 source_ledger 或沿用输入 ledger；冻结后不换账本，清理 rNNN 与主题 tNNN／topic_plan／topic_review 分开维护。模型合同由框架按 helper 加载，不全部装入主 Agent。
- 清理和主题决策阶段不穿插 MaterialRecall、SegmentRecall、通用选段、包装或其他草稿修改。主题编排没有额外草稿，没有用 ScriptOutput／分镜卡片冒充的确认阶段；红白资源召回只在清理落稿并有效回读后开始。

## 落稿、恢复与交付

finalize 只证明清理计划已编译，并把唯一清理 Selection、冻结快照、模式和计划 hash 封装成 `cut_draft_state`；编排 Agent 不读取、不拼接 Selection，只把该完整 Artifact ref 作为 `script_ref` 单次交给 DraftEditing。DraftEditing 只接受当前 run 中已注册的本 Skill Processor 产物，验证 Skill 身份、schema、hash、冻结基线后通过原有 Selection 写入链路原子应用，并以原有 canonical 回读作为完成证明。随后红白后处理生成的大 Selection 由 Processor 拆成自包含、可恢复的顺序批次，并以 `red_batch_state` 交给另一次单次 `DraftEditing(script_ref=...)`；工具内部逐批回读验收。快照变化、缺页、错误地址、截断、hash 不符和任何 DraftEditing 安全拒绝都停止，不移除证据、改写计划、展开或手写替代 Selection，也不重新取快照为旧结果背书。SkillModel 仍最多一次格式修复，不循环语义重试。

以实际最新草稿作为字幕和后续编辑基线，不能使用原素材旧时间位置或重新装配一次主轨。单次落稿只约束清理阶段，内置后处理可正常再修改草稿；所有工作结束后提交最新结果，不提前发布清理计划为成片。

## 默认红白后处理

Clean Cut 或主题 Cut 的清理 Selection 已成功应用并回读后，必须读取[红白后处理合同](references/templates/red-reference-planning.md)并完成以下步骤；这不是可选包装，也不能因原 Query 只写“去停顿／水词／重复”而跳过。

1. 若当前草稿没有正式字幕，先对清理后的主轨执行一次**仅源语言、无翻译层**的官方字幕识别并取得有效回读；红白 SkillModel 和编译器会基于该源字幕生成英文层，识别阶段不得传翻译语言、翻译字体或双语排列参数。使用当前草稿继续编辑时不传 `source_snapshot_ref`，更不能把 `current_draft_ref` 填进该字段。不得使用清理前 ASR 时间直接生成字幕。识别失败即停止，不能先调用后处理 Processor 再回头重试；识别已成功后也不得为修正排序再次用 `clear_previous` 覆盖字幕。
2. 通过 MaterialRecall 绑定合同指定的中文、英文字体，确认本次资源映射已经进入当前草稿快照后，再执行 `red_reference_prepare`。实际落稿仍只使用本轮 MaterialRecall 的字体引用；Skill 内置的思源宋体 CN Bold 与 Clear Sans-Regular 文件只供编译器确定性计算字幕宽度、标题布局和长句档位，不替代资源绑定，也不读取用户本地字体缓存。
3. 从 `red_reference_prepare(page=0)` 开始，将返回的真实 page 交给 `SkillModel(helper_id="plan_red_reference_layers")`；严格按 summary 的 `evidenceHandoff` 串行推进。只有当前页成功取得对应 `rNNN` 后，才能携带此前全部结果准备下一页；后续页和 compile 必须传同一 `red_prepared` 引用，完整来源字幕列表和 hold 配置由该 artifact 内的冻结上下文恢复，不从可能被界面截断的 summary 复制 `subtitle_ids`。每一步原样使用 `nextOperation.arguments`，不得并发预取、跳页、在compile时翻转配置，或由编排 Agent 自填英文、关键词、标题或布局。
4. 全部页完成后，用同次 `red_prepared` 和 summary 要求的全部连续 `r000..rNNN` 执行 `red_reference_compile`。可选hold若填成自身、未授权跨cue或无效目标，由Processor仅在派生编译证据中过滤并输出独立审计，不修改原始 evidence，也不重新prepare/重跑页面；合法且已授权的后续cue hold保持不变。只有 summary 给出 `red_batch_state`、`draftEditingScriptOutputId` 且 `selectionStatus` 可用时才能继续；缺页、错页、blocked 或缺字体时停止。
5. 不读取任何批次 Selection；把 `red_batch_state` 的完整 Artifact ref 作为唯一 `script_ref` 单次调用 DraftEditing，不同时传 `selection_expression`、`source_snapshot_ref` 或 `execution_manifest`。工具仅接受当前 run 中已注册的本 Skill Processor 产物，每批最多 64 个视觉节点并同时受完整 Selection 字符预算约束；工具内部在每批前回读 canonical 当前草稿、只发布下一缺失批，并在第一批使用冻结快照、后续批次基于最新草稿。不得预读未来批次、自己切批、补写节点或跳号。只有 DraftEditing 返回 `draft_status=applied`、`script_execution.deliveryComplete=true` 和 `delivery_receipt_ref`，并证明全部批次及节点完成，才可提交成片；只有返回 `replay_safe=true` 时才允许用同一 `script_ref` 恢复。`source_snapshot_changed` 或 `replay_safe=false` 表示冻结批次已失效，必须停止并从最新草稿重新执行红白 prepare／compile，不得重放旧批次。

红白后处理失败、快照变化、Selection 不完整或回读无效时，本轮状态为失败，不能调用成功态 SubmitResult，也不能把仅完成 Clean Cut 描述成最终交付。用户明确禁止字幕或包装时不静默违背约束：退出本 Skill 的默认成片能力并报告冲突。红白编译只接受本轮冻结的三种标准画布：抖音 `1080×1920`、B站 `1920×1080`、小红书 `1080×1440`。编译前必须核对草稿实际尺寸与冻结画幅；不一致就停止，不在后处理阶段擅自改根画布。

主题稿、来源映射和缺失板块是可查看 Artifact，不是口述台词生成授权。编排先组成完整讲法再分章，复核对最终每段提交承接、闭合与原意检查。主题取舍与清理删除分别报告；部分主题缺失或不可寻址内容标记 `incomplete`，但不能用它放行残句。没有有效正文或严重语义断裂未解决时不落稿。保留稿件不意味着等待用户确认。

验证分别检查技能／模式召回、实际调用顺序、最终效果。完整试跑交付真实 MP4、Trace、稿件／源区间映射及计划／草稿一致性；隔离成片评测只接收原 Query 和 MP4。缺少真实导出、人工 golden 或评测证据时保持 `incomplete`，不把视频变短或静态测试通过当作效果提升。

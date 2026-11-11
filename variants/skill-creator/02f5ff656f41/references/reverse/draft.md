# 草稿反解

## 输入边界

- **生产输入**必须是当前 Hub 会话中已存在的托管参考草稿，且来自 XML Workspace → Blueprint → lyra-cli 消费链路。参考草稿可以由同一会话中的兄弟 Editing 任务产生，不要求位于当前 Skill Creator 任务工作区。
- 生产核心输入只强依赖用户选定参考草稿的最终 Workspace Snapshot：`current_draft.xml`、`resource_map.json` 和 EditingWorkspace 的 canonical fingerprint。
- 历史操作、对话与工具 trace 仅可作为 Creator 上游可选 provenance；不得把最后一次局部修改误当成完整创作方法。
- 只有 `draft_info.json` 的外部剪映草稿不在本模块范围内。
- **消费输入**是另一工作区中的目标素材、故事板或目标草稿。目标工作区可以为空，不能假设它拥有生产阶段的参考 XML。

## 紧凑生产路径

本次沉淀范围仅为所选托管草稿的剪辑包装时，读取本文件并按以下顺序完成生产，不因降低 editing 优先级再增加一次剪辑意图确认。目标包含整条画布生成与剪辑链路时，按 `references/reverse/canvas-conversation.md` 生产完整 workflow，同时沿用本文件为其中由托管草稿支持的 editing 模块生成确定性产物；草稿反解是整体 Creator 的生产模块，不以单一包装包替代整条链路：

1. 调用 `ReadSkillContext({"view":"draft_index"})` 获取当前 Hub 会话的候选元数据；草稿内部文件由生产工具读取。
2. 读取成功且零候选时 `draft_reverse_applicable=false`，返回普通画布工作流、视频反解或正向创建；一候选直接使用其 `run_id`；多候选把草稿选择并入下一步问询。索引读取失败时报告缺口。
3. 调用 `ReadSkillContext({"view":"session_detail"})` 读取当前 Hub 会话中与所选草稿创作直接相关的用户消息和剪辑结果摘要，只提取“剪辑约束为何如此”的 provenance；最终 XML 仍是包装事实的最高优先级证据。把对话中的明确数字约束、必须完整保留项、可替代项和自由发挥授权归并到 Fidelity 决策，不把助手自述或最后一次局部修改当成用户要求。
4. 汇总用户已给出的展示名、适用边界、不适用边界、扩写授权与 Fidelity 决策，并把最终 XML 实际观察到、但真实剪辑对话尚未明确决定的维度合并到 `questions`。候选维度为 `shot_timing`、`effect_stack`、`effect_parameters`、`transition_rhythm`、`text_packaging`、`sticker_packaging`、`audio_packaging`、`filter_packaging`、`resource_identity`；源草稿没有相应证据的维度不机械补问，有证据的维度不能因为模型觉得默认值合理而跳过。每个维度只能落为 `strict`（必须守住）、`adaptive`（保留意图并允许目标适配）或 `free`（不要求继承），并记录可逐字核验的 `editing_conversation` 或 `user_confirmation` provenance。下文默认值只是 Creator 向用户提出的推荐候选，不能作为确认、不能写成 `reference_default` 后直接关闭问题。“按你判断”“按默认”“你决定”等宽泛授权只允许 Creator 组织候选，不等于用户已经确认每个维度。
5. 每道选择题都显式设置 `allow_custom_input=true` 提供真实自由输入入口；`options` 列举具体、互斥的候选答案，不用“其他”选项代替输入框。开放名称或描述题使用 `free_text`，不传该题型未声明的字段，遵循根入口的问询输入合同。已确认的信息直接复用；`skill_id` 使用用户指定的合法标识，或按能力语义生成稳定英文 kebab-case ID；`display_name` 保留中文默认名称，不用英文 ID 替代。
6. 确定创建范围与包模式。默认沉淀当前 Hub 画布的完整有效工作流，使用 `creation_scope="full_workspace_workflow"`、`package_mode="workflow_augmentation"`，并把根入口已经索引的 editing 模块 ID 传为 `editing_module_id`；只有用户明确只沉淀草稿包装时，才能使用 `creation_scope="draft_packaging_only"`、`package_mode="standalone_editing"`。完整工作流要先用 `Write` 写完 `SKILL.md`、全部模块 references 和其他资源，完成写后语义回读与修正，再调用 `CreateSkillPackage` 接管草稿反解模块；工具首次接管会原子建立 pending 状态，最终确认后才原子注入完整协议。不能依赖模型手写 pending，不能在工具成功后继续手改包，也不能因新任务工作区暂时看不到根包而降级成 standalone。Runtime 会在同一 Hub 会话的安全任务工作区内恢复已写好的 workflow 草稿，仍找不到时返回组合错误。
7. 所有已观察维度都有明确决策后，用当前 Profile 调用一次 `CreateSkillPackage` 获取 `clarification_required` 回执。向用户展示回执 `confirmationScope` 中的创建范围、包模式、editing 模块与 workflow 组合身份，再展示 `candidateRules` 中的完整规则汇总，包括每个维度的 strict / adaptive / free、数字范围、资源替代和扩写边界；不得只说“按参考风格”或隐藏默认项。此时必须直接结束当前轮，不能再调用 `CreateSkillPackage`，也不能用 `questions` 继续问询；生成确认卡不能代替这次规则确认。等待汇总之后、来自一条新对话消息的新用户答复。只有明确同意当前汇总并继续生成的答复才算确认；否定、取消、要求修改或无关回复均不能授权写入。用户修改任一规则时，在新一轮更新 Profile 并重新获取与新汇总绑定的挑战；用户确认时把当前答复逐字写入 `profile.rule_confirmation.evidence`，并把该回执的 `clarificationChallenge` 原样写入 `profile.rule_confirmation.challenge`，不得由模型代写或改写确认文案。
8. 带最终确认再次调用 `CreateSkillPackage({source_type:"managed_draft", creation_scope:"draft_packaging_only"|"full_workspace_workflow", package_mode:"standalone_editing"|"workflow_augmentation", run_id, skill_id, display_name, editing_module_id?, profile:{fidelity,shot_timing?,rule_confirmation}})`；`creation_scope` 和 `package_mode` 必须按上一步成对填写，没有隐式默认值。`shot_timing` 和 `rule_confirmation` 都是 `profile` 的子字段，严禁放到工具入参顶层。workflow_augmentation 的“必要信息”包含上一步已完成的根包与语义回读。`profile.fidelity` 写入各维度 mode、provenance 和可核验 evidence；明确的镜头数字范围同时写入 `profile.shot_timing={min_duration_ms,preferred_duration_ms,max_duration_ms}`。不要只把“3–4 秒”“完整叠加特效”等要求写进 intent 自然语言。若仍返回 `clarification_required`，只有 `unresolvedDimensions` 严格减少时才继续；未减少或同一轮再次取得完整汇总挑战时必须停止，不能通过改写 evidence 重试。确认 challenge 同时绑定所选草稿、范围、包模式、editing 模块与 workflow 组合指纹；这些内容变化后必须重新展示汇总并取得新确认。Producer、Compiler、IR fingerprint、确定性文件树与路径安全由该工具执行；workflow_augmentation 还校验现有根包、editing 模块索引和最终整包文件。
9. 成功回执包含 `packageMode`、完整文件清单、`selectedRunId`、`sourceFingerprint` 与 `executionIrFingerprint` 时报告创建成功；workflow_augmentation 还必须返回属于当前包的 `editingModuleResource`。工具失败或回执不完整时停止生产并如实报告。返回 `composition_invalid` 表示尚未写任何反解产物，应按 guidance 修正根包后重试，不能伪造成功。

如果候选集合变化使 `CreateSkillPackage` 返回 `selection_required`，展示最新候选供用户选择，并复用已确认的 Profile。

## Fidelity 推荐候选

- `effect_stack` 推荐 `strict`：最终 XML 中同一目标集合共同出现的特效 / 滤镜 stack 必须完整保留，不能挑一个代表资源重复铺设。
- 其余维度推荐 `adaptive`：保留参考表达意图，按目标素材数量、内容、曝光、对白和安全区适配。用户对话中出现“严格、必须、每段 N–M 秒、原样保留、全部叠加”等明确语句时，将对应维度提议为 `strict` 并记录原句；出现“可以自由发挥、不必沿用”等明确语句时提议为 `free`。
- 这些推荐只用于减少用户理解成本，不能自动写成已确认决策。最终 Profile 必须来自真实剪辑对话或本次明确用户确认，并经过完整规则汇总挑战绑定。
- 最终 XML 与用户对话冲突时，不自行猜测：把冲突维度一次问清。用户确认优先于旧对话，旧对话优先于 `reference_default`。
- `shot_timing` 的最终 XML 默认只形成自适应参考范围；对话或用户确认中有明确数字时，必须形成可执行 `targetRangeMs`。`strict` 范围在 Bootstrap canonical readback 逐片段校验；Augment 只读，不为迎合参考时长改变既有主轨。
- `resource_identity=adaptive` 允许 Exact 失败后语义替代，但不允许把一个已召回特效代替整个 stack；`strict` 要求对应 requirement 成功绑定，否则按 required / fallback 停止或显式跳过。
- 用户要求“文字模板样式不变”“沿用同一个模板”“原样复刻当前样式”或同义表达时，不能只把 `text_packaging` 设为 strict 后仍让 `resource_identity` 默认为 adaptive：必须把模板结构/参数与具体资源身份分开向用户说明，并优先建议两者都为 strict。只有用户明确接受同类替代时，`resource_identity` 才可 adaptive；否则 Exact 失败必须停止或按 optional 显式跳过，严禁静默换成语义相似模板。

## 草稿选择与证据

- 候选来自当前 Hub 会话的受管任务工作区，具有 canonical revision 与 canonical XML sha256。同一 `draft_ref` 血缘返回最新 canonical 状态。
- 多份候选时 `next_route=draft_selection_required`，由用户选择一个 `run_id`，随后以该草稿作为生产事实来源。
- 最终 XML 是包装事实的最高优先级证据，资源映射和 EditingWorkspace 状态补充语义与完整性校验。生产与消费分别使用参考草稿和目标工作区素材。

## 生产模型与分层执行边界

生产阶段形成完整可审计的 **Audit IR**，再通过确定性 compiler 生成供 Runtime 使用的完整 **Execution IR**；Emitter 从同一份 Execution IR 投影出模型可见的紧凑执行计划和按需 Fragment，不能让模型常驻读取完整 IR：

1. **Draft Evidence IR / Audit IR**：记录最终 XML 中可验证的包装节点、资源、时序、布局、canonical fingerprint、生产 profile 和省略策略。它用于调试、回放生产依据和重新编译，不注入正常消费上下文。
2. **Portable Draft Template**：把 XML 中可迁移的包装结构参数化为 Fragment、Packaging Pattern、Resource Palette、Node Prototype、Shot Slot、Content Slot、Temporal Anchor、Placement、Repeat Policy、Constraint 与 Mode Policy。Fragment 表达单个源证据；Pattern 才表达可迁移规则；Palette 表达同一种结构行为可轮换选择的具体资源，不能把资源数量误当成结构叠加层数。`placement` 独立描述 document / track / segment / boundary / overlay 结构宿主，`targetSelector` 描述目标视觉镜头、镜头边界、对白 cue 或语义事件，`cardinality` 决定按目标拓扑展开、证据有界或预算约束。`sourceOccurrences` 只表示参考证据丰富度，除非 `cardinality.policy=evidence_bounded`，不得成为下次输入素材数量或节点数量的上限。它保留参考布局和结构证据，但不保存参考主素材、事实文案、本地路径、固定节点 ID 或可直接覆盖目标的完整草稿。文字模板 Fragment 必须携带 `textFitPolicy`；贴纸 Fragment 必须携带 `stickerFitPolicy`，把参考尺寸和持续时间转换成可在目标画面上再次适配的保守上限。
3. **Packaging Recipe IR**：描述何时使用、如何按新画面和用户意图迁移、镜头数变化策略、避让规则与降级顺序。
4. **Executable Capability Plan**：声明消费时需要的 material recall、剪辑执行协议与 lyra-cli 能力，不把当前工具版本或一次运行结果固化为永恒事实。
5. **Execution IR**：包含 Portable Draft Template、Packaging Recipe、Executable Capability Plan 和 `systemExecutionPolicy`，并携带由内容计算的 fingerprint。它必须包含完整 Fragment / Node Prototype 和 Packaging Pattern，由 DraftEditing Runtime 使用目标主轨拓扑确定性展开 `once_per_draft`、`once_per_track`、`once_per_segment` 和 `once_per_boundary`；`once_per_cue`、`per_semantic_event` 等开放 Pattern 由目标内容绑定但仍受证据、预算和验收约束，required 开放 Pattern 无法绑定时必须停止，不能静默省略。不同输入的图片、视频、音频数量和切分方式可以与参考完全不同；视觉 Pattern 以目标视觉镜头与边界为拓扑，音频和 cue Pattern 按各自语义事件绑定，不能要求与参考素材一一对齐。它必须明确写入边界为 DraftEditing、静态布局预检和 managed revision boundary 使用 `system_latest`，且禁止直接 lyra-cli 和失败后盲目重放。
6. **Model 决策目录 + Runtime 原型**：模型通过 Skill 读取时只获得风格族、开放事件、目标文字用途和资源召回计划。消费使用 `DraftEditing.packaging_request` 提交内容选择，由 Runtime 生成节点、绑定并识别目标字幕；不用逐个读取 Fragment 或手写 Manifest。普通 text 若实际承载口播或歌词，生产时按源元数据和创作证据用 `profile.text_roles` 分组标记 speech/lyrics/decoration；无证据时保留未定用途，不因单镜头或片尾位置猜成歌词。

历史包兼容资源保留在磁盘供 Runtime 与审计使用：`assets/draft-reverse-executable-plan.json` 只保留模式选择、Fidelity、镜头时长、扩写边界、Pattern、Palette、Capability Plan、系统执行策略和 Fragment 索引；Node Prototype、参数及逐 Fragment 布局策略拆到 `assets/draft-reverse-fragments/fragment-NNN.json`。这些原型不再向模型展开；完整 `assets/draft-reverse-execution-ir.json` 标记为 Runtime-only，不进入 Director 或 Editing Agent 的模型上下文。

Execution IR 必须能由 Audit IR 确定性重编译，fingerprint 必须一致；不得靠手工复制两套结构维持同步。Audit IR 中的参考媒体 ref、节点 ID、事实文字、本地路径和未通过能力验证的模板字段不得进入 Execution IR。

模型执行计划及按需 Fragment 必须由 Emitter 从已编译 Execution IR 确定性投影，全部携带同一个 `executionIrFingerprint`。它们不能成为第二套手写事实源；Runtime 验收仍以完整 Execution IR 为唯一机器合同。

Portable Draft Template 默认采用 `evidence_strict`：Content Slot 必须由真实 Fragment 派生，并声明 `evidenceFragmentIds`、`renderingPolicy`、`resourceRequirement`、`fallback` 与 `maxOccurrences`。只有用户或生产 Skill Profile 明确授权时才能进入 `creative_expand`；扩写节点必须记录目标语义或用户意图来源，不能伪装为参考证据。

普通文本必须与文字模板分开建模为 `component=text`。生成的 Skill 必须声明 `plainTextPolicy`：只有当前 `user prompt` 明确要求普通文本片段（`explicit_user_prompt`），或参考草稿确实存在普通文本 Fragment（`reference_plain_text_fragment`）时才能生成；否则严禁添加不含 `<template>` 的普通文本。泛化风格意图不能替代这两类证据，文字模板失败也不能降级成普通文本。

最终 XML 是包装事实的最高优先级证据；当 EditingWorkspace 摘要缺项但 XML 存在节点时，以 XML 为准并记录差异。

Producer 必须遍历 `<multi>` 和主轨片段内部的包装节点，并通过组件适配器统一推导 placement。特效、滤镜不能只看标签名：父宿主与 `apply_type` 共同决定 document、track 或 segment；转场属于 boundary，音乐属于 document，文字、字幕、贴纸和音效属于 overlay 或对应的真实局部宿主。

同构证据覆盖全部源片段或边界时，应归纳成一个可复用 Pattern，不能把 N 份源 Fragment 当成目标也必须生成 N 份的配额。多项在相同目标集合共同出现时用 `groupId` 表达 stack/co-occurrence，不在自然语言中暗示固定数量。

## 一期包装范围

- 字幕模板与句级字幕样式
- 文字模板与文字动画
- 贴纸
- 音乐与音效
- 转场
- 滤镜
- 特效

主视频、素材顺序、故事结构和镜头语义只用于建立锚点，不进入可复用包装补丁。

## 消费双模式

消费时先检查目标主轨：

- **Bootstrap**：目标主轨为空。仅使用目标工作区提供的素材、故事板和用户意图建立主轨，再将 Portable Draft Template 的包装节点绑定到目标镜头、文案和时间线。不得复制或猜测参考主素材。
- **Augment**：目标主轨非空。以目标已有主轨为权威，只合并包装层；应用前后校验媒体引用、顺序、裁切、速度和故事结构不变。

两个模式共享同一份 Portable Draft Template。参考 XML 只存在于生产证据侧，不能在生成的 `SKILL.md` 中写成消费前提或“当前工作区底模”。

## 可迁移性

- 当前一期允许用 `vimo://` 精确定位符 1:1 复用包装资源，不保存绝对缓存路径、用户媒体路径或实例运行路径。
- 消费降级由 `resource_identity` 决定：adaptive 才执行 Exact → Semantic Adapt → Recipe Rebuild → Skip/Stop；strict 只允许 Exact，失败后按 required 停止、按 optional 显式跳过。资源替代不得改变 Pattern 的 component、placement、repeat.policy 或 group 语义。
- 不假设输入固定为参考草稿的素材数量。先按画面与用户意图识别开场、卖点、过程、反应和结论等语义角色；缺少对应角色时再按归一化时间进度映射。
- 文案、字幕和事实性结论必须来自当前素材与用户意图，不能复用参考草稿的菜名、价格、口感或评价。
- 目标文案可能明显长于参考文案。实例化文字模板时必须执行 `textFitPolicy`：`enforce_max_width` 模式把 `max_width` 与合法的 `overflow` 写入相对布局宿主 `<transform>`；已有显式 `width`、左右双侧 padding 或绝对布局时保留作者约束并单独检查可见边界。不能只复制参考 `scale` 或锚点，也不能生成互斥布局字段。
- 参考草稿中的贴纸可能依赖特定画面留白，甚至覆盖整段镜头。反解时必须生成 `stickerFitPolicy`：保留参考 scale 作为 baseline，但将可执行 Node Prototype 截断到保守 `maxScale`，将锚点持续时间截断到 `maxDurationMs`。目标素材固有外框未知且参考没有 scale 时必须保留省略，让资源使用自适应默认值，不能把缺失尺寸理解为 `scale=1` 安全。
- 贴纸与文字模板存在时间重叠时，消费端必须同时验证可见区域；优先错开时间，其次换角落并缩小，无法证明安全时按 Fragment fallback 跳过或停止。
- `renderingPolicy=text_template_only` 的槽位必须保持文字模板组件，资源失败时按 `fallback` 跳过或停止，禁止静默降级为普通文字。文字模板默认只开放内容、时序、安全布局和 `textFitPolicy`；样式、字体与动画覆盖必须经过能力验证。
- 题材、风格名、适用范围、禁用范围和表达意图来自本次反解结果及用户确认的 Skill Profile；生产代码不得写死某个示例题材或风格。

## 资源请求与执行约束

- workflow Director 交接 editing 模块时，`assets/draft-reverse-execution-ir.json` 必须通过 `skillResources` 标记 `exposure="runtime"`；`assets/draft-reverse-executable-plan.json`、`assets/material-recall-binding-plan.json` 和 editing reference 使用默认 model exposure。Director 不读取或转述这些 JSON；Editing Agent 只读取紧凑计划、资源摘要和本次需要的 Fragment，完整 IR 由 DraftEditing Runtime 自行读取。
- `assets/material-recall-binding-plan.json` 是消费阶段唯一的资源请求入口。首轮请求由 `initial_request_batches` 明确分批，每批不得超过 `policy.max_requirements_per_call`。
- `requirement_id` 在一次消费中保持唯一；已 resolved 的 binding 不得重复召回。Exact 失败后只对 unresolved binding 使用其 `semantic_fallback_request`，并继续按同一上限分批。
- 生成 XML 时只消费 MaterialRecall 本轮实际返回的 `blueprint_ref`，不得从 IR 中的 `resourceId`、`exactLocator` 或自然语言转述自行拼接资源引用。
- Runtime 布局守卫是消费兜底：对于未显式声明宽度约束的相对布局文字模板，补充安全最大宽度与 `scale-down`；对贴纸补充保守 scale 和时长上限，并拒绝与同期文字模板相撞的 Selection。显式宽度策略和绝对布局保持作者语义，由上游验收负责确认可见边界。
- 消费后的布局决策由系统生成 `packaging_layout_report_ref`；生成 Skill 只要求调用方保留并检查该报告，不复制报告算法或在 Skill 内固化事务实现。
- 草稿反解 Skill 调用 DraftEditing 时必须同时提交对象形态的 `execution_manifest`，不能再次 `JSON.stringify`：`skillId` 和 `executionIrFingerprint` 从模型执行计划读取并对齐已加载 Skill，每一个实际新增包装节点恰好有一个紧凑 node binding，包含 XML `nodeId`、`component`、`patternId`、`origin` 和结构 `target`。只有显式授权的 creative expansion 可以没有 `patternId`。Runtime 从完整 Execution IR 和目标拓扑补全可唯一推导的 `operationId`、`temporalTarget` 与 `resourceKeys`，模型不得复制完整 IR 或猜测这些确定性字段。
- 所有 reference-backed 节点对外统一提交 `origin={kind:"pattern"}`；模型严禁提交 Runtime 内部的 `skill_pattern`、`reference_fragments` 或 `operationId`。Runtime 只针对当前任务明确选择的草稿反解 Skill，把确定性的 `target_topology` Pattern 补全为已签名的内部操作，把开放 Pattern 收敛到同组件类型的受限参考证据；自动加载的 XML Builder 等基础 Skill 仍可正常提供能力，但不能冒充包装规则授权。当前任务新增创作使用可逐字核验的 `explicit_user_authorization`，或在生产 profile 已明确开启 `creative_expand` 时使用 `profile_authorization`。普通文本不接受 profile 授权，只允许参考普通文本 Fragment 或当前 user prompt 的逐字明确请求。
- Pattern 绑定 Resource Palette 时，每个目标节点只绑定按 Palette 策略选中的一个主资源及其依赖；只有效果 / 滤镜等真实结构 stack 才要求同一目标同时具备全部成员。不得把 Palette 中的多个替代资源全部叠加，也不得把 stack 偷换成只复用一个代表资源。
- DraftEditing 在写入前校验模式、Manifest 与 authored Selection，在 readback 后生成 Packaging Execution Report，并把紧凑的 `packaging_execution_verification` 直接返回给模型；新增节点无法追溯、Pattern 确定性/required 开放操作漏执行或重复、placement/宿主改变、Augment 主轨或既有包装节点发生变化时必须阻断发布。
- Static-layout 预检和受管 revision/失败保护属于 DraftEditing 系统能力。生成 Skill 只声明必须经过这些 `system_latest` 守卫，不复制布局算法、事务实现或回滚逻辑，从而自动跟随系统迭代。

## 交付

草稿反解有两种交付形态，共用同一个 Producer、Compiler 和 IR 合同：

- `draft_packaging_only + standalone_editing`：仅在用户明确收窄到所选草稿包装时，生成一个原子 `editing` Skill。
- `full_workspace_workflow + workflow_augmentation`：默认沉淀完整画布工作流，且其中某个 `editing` 模块由所选托管草稿支持时，把草稿反解资源注入同一 workflow Skill 的 `references/modules/editing/<editing_module_id>.md`，不额外生成或依赖外部子 Skill。反解专属说明放在 `references/draft-reverse/` 命名空间，避免与其他模块的通用 references 冲突。
- 当前包级 Execution IR 由一个明确的 `editing_module_id` 持有；多个普通 editing 模块可以共存，但不能对不同模块反复注入并覆盖同一包的 IR。确需并列多份草稿协议时报告当前能力缺口或拆成独立 Skill。

两种形态至少包含：

- `SKILL.md`
- `assets/draft-reverse-execution-ir.json`
- `assets/draft-reverse-executable-plan.json`
- `assets/draft-reverse-fragments/fragment-NNN.json`（每个 Execution Fragment 一份，供模型按需读取）
- `assets/material-recall-binding-plan.json`
- standalone 的 `references/draft-reverse-audit-ir.json` 与 `references/execution-manifest.md`，或 workflow 中对应的 `references/draft-reverse/draft-reverse-audit-ir.json` 与 `references/draft-reverse/execution-manifest.md`
- 双模式、资源降级、执行和验收说明

交付前校验 schema、Audit ID 与 Execution IR fingerprint、compiler 重编译一致性、模型执行计划与按需 Fragment 的 fingerprint / 索引闭包、紧凑计划不含 Node Prototype、fragment/pattern/slot/resource 引用闭包、Pattern placement/repeat/group 与 Evidence 一致、Content Slot 证据非空且与 Fragment 精确对应、canonical fingerprint、参考媒体和事实文案泄漏、绝对路径泄漏、Bootstrap/Augment 模式闭包、`evidence_strict` / `creative_expand` 授权边界、普通文本来源边界、文字模板 `renderingPolicy` / `textFitPolicy`、MaterialRecall 分批上限、Execution Manifest 与包结构。

正常 Hub 生产链路只通过 `CreateSkillPackage` 生成、注入并验收草稿反解产物；完整 workflow 的其他模块仍由 Creator 的普通包流程生产。仓库内不保留需要手工传实例绝对路径的草稿反解调试 CLI。

# 红白恢复：现有 RunProcessorScript 入口

沿用 skill_id="studio.edit.speaker_cut" 和已注册 scripts/speaker_cut_cli.mjs，不新增权限或工具。

## 准备与语义

已有字幕草稿委派给 Editing 时，顶层必须使用 operation="revise" 并将 draftRef 设为当前真实 local:// 引用；仅给 assetIds 不代表已绑定 source_draft。child 先核对 sourceDraftContext、实际画布、原字幕正文/ID/数量和编辑对象；缺失或错稿就停止，不能转为新建空稿。

Editing 必须在当前 child run 内实际调用 Skill `{"action":"load","skillId":"studio.edit.speaker_cut"}` 并成功后再调用 SkillModel；继承 skill_context 或父任务曾 load 不代表当前 run 已加载。

先经正规 MaterialRecall 绑定实际落稿字体：CN 7501667885752831286、EN 7267742759698567717。字体绑定会改变 input_hash，须在prepare前完成，不能借旧font1。

Skill 包内固定携带与上述 resource ID 精确匹配的思源宋体 CN Bold、Clear Sans-Regular 字体文件。Processor 仅使用这些内置文件计算中英文字幕宽度、标题布局和短句／长句档位，不读取用户本地字体缓存，也不把内置文件路径传给 DraftEditing。草稿字体引用仍必须来自本轮 MaterialRecall 和当前 `resource_map`。

最小调用使用当前真实字段；不添加未经合同支持的 consumption 值，不写死返回 font1/font2：

```json
{"requests":[{"requirement_id":"red-reference-cn-font","asset_type":"font","resource_id":"7501667885752831286","role":"中文宋体正文","query":"思源宋体CN Bold","optional":false},{"requirement_id":"red-reference-en-font","asset_type":"font","resource_id":"7267742759698567717","role":"英文正文","query":"Clear Sans-Regular","optional":false}]}
```

实际字体引用只使用本次 MaterialRecall 回执及当前 resource_map 中的匹配结果。


```json
{"arguments":{"operation":"red_reference_prepare","page":0},"input_refs":{}}
```

默认source_mode=official_current_caption_snapshot。脚本读取正规SDK当前XML、ref、canonical_revision、input_hash与资源表；不重跑ASR/清理，不把当前字幕冒称原ASR。支持applied，以及status=empty但真实主轨、字幕、ref/revision/hash均非空的正式staged基线。后者始终标prepared_not_applied，空XML或其他状态拒绝。草稿画布必须是已在任务开始前冻结的标准平台画布：抖音 `1080×1920`、B站 `1920×1080`、小红书 `1080×1440`。脚本根据实际尺寸选择唯一布局，不在此阶段修改根画布。多个sub有真实换行语义，不能拼平。

官方字幕不要求结束点与主轨精确相等。字幕正文和起点保持不变；只要字幕已经在主轨内开始，结束点超过清理后主轨尾部时，脚本就把该条用于包装的结束点裁齐到主轨尾部，并在冻结 ledger、semantic candidate、native plan recovery 和 summary 中记录 `subtitle_timing_adjustments`／计数。整条字幕落在主轨外或来源为 ASR 兼容模式时仍以 `invalid_cleaned_subtitle_time` 停止。不得把这个边界修正描述成字幕缺失、重新识别、正文修复或清理前 ASR 时间复用。

默认选当前subtitle；已有red_supported_包装时必须显式arguments.subtitle_ids传原CN ID，避免把EN当新中文。可选allow_cross_cue_hold。当前字幕模式只有整句粒度，不造逐词时码。整句超出参考侧栏宽度时，按真实字体测量选既有长句档并可转全宽居中，但不再动态缩小字号，也不因宽度或最小可读字号阻塞；超宽风险写入 fidelityLosses，须实渲检查裁切或遮挡，不删字或拆造时码。模型已给单条过宽标题时，若存在唯一明确的“ · ”则作为两行排版断点，分隔符保留在上行，两行可精确拼回原文；没有该断点或拆分后仍过宽时保持原文和模板字号，允许超宽并记录，不再因标题宽度阻塞。

每次prepare输出red_prepared、当前page及`summary.evidenceHandoff`。用既有SkillModel helper_id="plan_red_reference_layers"、实际page引用及真实原Query，取得该页对应的真实rNNN evidence。每页最多64条cue；这是硬上限，不是固定页长，输入或输出预算先触发时必须提前拆页。分页不能拆开单条cue，所有页拼接后须与冻结输入数量、顺序和ID完全一致。分页必须严格串行：page 0成功得到r000后，page 1必须同时携带首次prepare输出的`red_prepared`引用和r000；page N继续携带同一冻结prepared及完整连续r000..r(N-1)。只按`evidenceHandoff.nextOperation.arguments`、`exactInputRefKeys`和`inputRefRecipe`原样组装；完整source_mode、subtitle_ids和hold配置由red_prepared内的冻结上下文恢复，nextOperation不重复长字幕ID数组，编排Agent不得从会截断数组的summary展示中抄写subtitle_ids，也不得在compile时新增或翻转allow_cross_cue_hold。Processor会逐页核验冻结账本、输入、helper及合同。当前页的JSON、顶层schema、cue覆盖、segment覆盖、译文和其它事实字段仍须完整；关键词只复制当前 cue `keyword_anchors` 的首尾ID，不输出文字或手算下标。非法、反向、越过当前segment或与已接受关键词重叠的关键词会被过滤并写入`red_keyword_locator.rejections`，不阻断同页其它合法包装；可选hold中的自身目标、未授权跨cue目标及其它无效目标会从派生编译证据过滤并写入`red_cross_cue_hold_filter`，原始模型evidence不修改，也不触发重新prepare；合法且已授权的后续cue hold保持不变。除关键词、可选hold与叉号的上述确定性降级外，截断、缺页、半页、重复/漏掉cue、结构残缺仍立即停止。不得并发准备、并发调用、跳页、覆盖旧key或把本页结果放回本页prepare。最后按evidenceHandoff携带同一prepared及全部连续结果compile。红白专用 schema 要求全部六种 CN 角色都有非空 translation 且严格对应 EN 角色，缺译在 SkillModel 输出校验阶段处理；仍只允许既有一次格式修复，不手填英文或重标旧 helper evidence。编译同时核验该 helper 当前声明的 version/promptHash/schemaHash；更换合同后必须重新 prepare 并取得真实新模型结果。普通 plan_caption_layers 继续供其它模板使用。模型选择左右/居中、长句档、关键词、标题与hold。只有第一页可生成title_top/title_bottom，后续页titles必须为空；用户要求两行标题时应分别选择有原文依据的两条简短标题，不把两行长文拼成一个标题角色。当前编译的“ · ”断点兼容只负责确定性排版，不替代正常语义规划，也不修改已有模型证据。关键词范围在同段；keyword_overlay在此page仅表示已观察到的×字符候选，不重复关键词、不代替任意贴纸。

官方字幕识别只生成源语言字幕，不在识别操作里同时生成英文翻译；英文由本合同的 SkillModel 决策和编译阶段产生。若历史草稿已经包含按相同时间窗成组追加的平行双语字幕，且调用未显式指定 `subtitle_ids`，Processor 只冻结文档中第一条完整时间轴作为源字幕，并在 summary 报告忽略的平行字幕数量；它不删除、重排或重识别草稿字幕。平行轨时间窗不能逐条精确对应，或存在其它多轨歧义时立即 blocked。不得用第二次 `clear_previous` 识别规避该校验。

原ASR链路兼容：arguments.source_mode="asr"，input_refs必须有context、caption_provenance、cleanup_result；若有真实清理后词对齐，成对传word_alignment/source_word_records。保留原来源合同，不伪造清理证据。

## 编译与正规落稿

```json
{"arguments":{"operation":"red_reference_compile","max_text_tracks":8},"input_refs":{"prepared":"首次prepare的实际red_prepared引用","r000":"第0页真实SkillModel evidence引用","r001":"第1页真实SkillModel evidence引用（仅在pageCount>1时）"}}
```

模式、subtitle_ids与hold配置需与prepare相同；原ASR模式还须传同一context/来源/清理/词对齐输入。

source_snapshot_ref是官方artifact句柄，SDK不能直接读它；只原样传递。每次句柄可变化：compile严格比draftRef/revision/input_hash/XML和资源实际hash及来源配置，允许同基线换句柄。模型evidence仍绑定prepare的冻结ledger；最终DraftEditing使用compile新source_snapshot_ref。任何真实基线变化均须重新prepare/SkillModel。

输出red_content、完整red_native_plan、red_semantic_candidate、red_reuse、red_scope、精简red_selection_report、独立red_selection_manifest/red_selection_fidelity明细，以及 `red_cross_cue_hold_filter` hold过滤审计和 `red_negation_cross_filter` 叉号过滤审计；正规字体绑定齐全且映射通过时另输出持久化 `red_batch_state`，其中冻结全部最多 64 节点的顺序批次、hash和回读预期，不把整份超大Selection暴露给模型搬运。

**主下一步：**默认读取red_selection_report摘要，不读取任何单批Selection，只把red_batch_state的完整Artifact ref作为 `script_ref` 单次交给DraftEditing。DraftEditing只接受当前run内已注册的本Skill Processor产物，内部在每批前按当前XML核验字体、正文、时段、基础样式、关键词和位置，只应用第一个未完成批次；第一批携带冻结source_snapshot_ref，后续批次以最新草稿为基线。仅当失败结果明确给出replay_safe=true时，重试同一script_ref才可从canonical回读恢复进度并避免重放已完成append；source_snapshot_changed或replay_safe=false必须停止，并从最新草稿重新prepare／compile。不得模型自行重组超大Selection、猜造后续节点或跳过验证。只有script_execution.deliveryComplete=true且取得delivery_receipt_ref才是红白完成；否则禁止SubmitResult。每批只落实受支持子集：同段keyword红色/粗体、全句字体排版、中英、标题/线和×。局部字号/描边与原生动效等缺失逐项报告，不称完整保真。完整nativeplan独立保留所有目标效果。缺字体或正文不能安全映射时Selection报告blocked，nativeplan仍供核对。复用中文字幕只要求当前ID和正文准确；包装计划调整其时间时直接生成对应替换并在 fidelityLosses 记录前后时段，不再以时间不一致阻塞。

Processor自身所有结果actualDraftApplied=false/executionAllowed=false，仅表示未执行；这不阻止Editing通过正式DraftEditing应用明确的校准Selection。native_apply始终关闭，不得提交陈旧XML或伪造applied。只有真正DraftEditing回执及回读才验已应用。

## 可选复用检查

仅在已有正规证据时，成组传workspace_state、id_map、native_full、native_summary；id_map采用官方{xml_id,seg_id}。native回读不是正常计划/Selection输出的必需输入。重跑native差异另成对传previous_ownership、previous_plan；旧计划/ID/正文/时码/完整可见样式hash均须真实一致。summary的track.segments用于轨道归属，parent_id不是轨道。

native复用blockers只约束完整原生路径，不覆盖合法批次Selection状态，不应因此跳过已输出的当前批次。Selection重跑需selection_ownership实际记录数组：nodeId/xmlId/canonicalNodeSha256/receiptRef；外部改动或没有真实所有权会拒绝重复添加。

`9:16`、`16:9`、`3:4` 均使用确定性布局；其中横屏与 3:4 的实渲标定仍待完成，不把静态编译通过冒充视觉验收。动效序列、完整效果和人工可编辑性仍待实际评测。请求结构见[operations.schema.json](../../scripts/red-reference/operations.schema.json)。


## 红白语义修正
普通重点词只用keywords的cue相对UTF-16范围，正文由脚本从原字幕切出。emphasis唯一角色negation_cross表示明确否定/纠错叉号，默认空；每段至多1、每页遵守 `negationCrossBudget`、全片至多3，禁止重叠。不再接受keyword_overlay。compile 不再因可选叉号超预算或重叠阻断整轮：它保留时间最早、地址合法且互不重叠的预算内候选，过滤其余候选，把原始/派生哈希、保留项和原因写入 `red_negation_cross_filter`；原始 SkillModel evidence 保持不变，字幕、译文、分页和来源绑定仍按原合同严格校验。叉号位置与颜色沿用参考布局，字号固定为参考配置的三分之二，不缩放字幕、标题或画布。不要重标旧r000，必须重新prepare并调用当前独立prompt/schema的真实helper。标题仍由模型按用户语义选择0/1/2条、文案与来源；最终标题和后线固定参考开场0..min(4300,totalMs)，原模型窗口保存在titleTimingDecisions，不能称其为ASR时码。

报告读取：摘要保留所有差距代码/数量、阻断、sourceSnapshotRef、Selection哈希、原CN IDs和标题时间窗。red_selection_manifest保留逐节点完整正文/时间/字体/关键词及XML；正式回读逐项核对、定位节点或重跑ownership时读取。red_selection_fidelity保留全部逐节点差距；出现readBeforeApply标记、要核对具体字段/节点或作效果验收前读取。明细引用只消费本次实际outputs及report.detailArtifacts，不能编造selection_ref；摘要不能替代完整Selection，也不代表完整保真。

### 关键词范围定位

红白 prepare 为每个 cue 提供逐字符 `keyword_anchors`。模型只输出现有的 `from_anchor`／`to_anchor`，不输出关键词文字、occurrence 或 UTF-16 数字。编译器将首尾锚点映射为冻结 cue.text 的连续范围，再确定关键词正文和实际 occurrence；它不改写、补词或跨过中间字符拼接短语。非法或重叠的关键词仅被过滤，原始 evidence 哈希、成功解析和过滤原因都写入 `red_keyword_locator`；这不是证据修补，也不放宽字幕正文、译文、分页或来源绑定校验。

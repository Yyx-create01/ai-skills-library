# 主题 Cut：先清理、再按原声编排

仅用于原始视频的主题选段和结构整理；不处理草稿重排、自由改写或生成旁白。完整六节点已完成，但真实草稿尚未修改。原 Query、输入账本、资源窗口和 source_snapshot_ref 全程不变。

## 三阶段职责

| operation | helper | 结果职责 |
| --- | --- | --- |
| prepare_topic_recall | recall_topic_units | 分页扫描清理后单元，召回请求相关原声及必要上下文；标签只作导航，不新增需求 |
| prepare_topic_manuscript | compose_topic_manuscript | 从原 Query 确定所需内容和顺序，组合完整讲法，再组织板块与段落 |
| prepare_topic_review | review_topic_manuscript | 先独立顺读无标题原话，再核实编排主张；在冻结意图内输出完整最终主题计划 |

三个 helper 均使用同一 SkillModel；不指定独立模型，不开启 thinking，不新增授权或鉴权兜底。模型输出主题、顺序意图、状态及 uN 地址，复核另输出逐段 speechCheck；私有词账本、源时间和执行 Selection 不交给模型重算。召回和编排保持 v2，主题复核输入／输出升级 v3，旧结果明确拒绝，不能修改旧 Artifact 来补齐新合同；原六节点协议不变。

主题召回发生分页时沿用共用清理参考的严格串行规则：只准备并调用当前页，等待该页 SkillModel 成功返回 `result_ref` 后才进入下一页；不得预取全部页面后并发提交。稿件编排与复核仍在其全部前置页面成功收齐后依次执行。

## 引用和调用

所有调用保留共用流程的 `script={kind:"skill",skill_id:"studio.edit.speaker_cut"}`。

- `r000,r001,...` 永远只传收齐的六节点 CHAIN_REFS，按原顺序保持不变，不能追加主题结果。
- `ledger` 固定传原素材 prepare_source 输出的 source_ledger，cutMode 必须为 topic_cut；`source_snapshot` 传同次冻结引用。三个主题阶段及 finalize 原样复用清理时的 ledger，不按时间挑“最新”或退回其他账本。
- `t000,t001,...` 只传收齐的主题召回 result_ref，按页顺序排列，不得缺页。
- `topic_plan` 是稿件编排 result_ref；`topic_review` 是重排复核 result_ref。
- 三个 prepare 的 arguments 都只有 `{operation,page}`。主题召回遍历 summary.pageCount；后两阶段为全局单页，page 固定 0。

1. **主题召回**：只传 ledger、source_snapshot、rNNN，执行 prepare_topic_recall。每页 PAGE_REF 交给 recall_topic_units，全部页收齐后形成 tNNN。prepare 输出的 cleanup_plan 和 topic_catalog 仅是可溯源证据，不 Read、不作为新 rNNN、不落稿。
2. **稿件编排**：保持同一 ledger、source_snapshot、rNNN，增加完整 tNNN，执行 prepare_topic_manuscript。PAGE_REF 交 compose_topic_manuscript，保存 topic_plan。
3. **重排复核**：同上增加 topic_plan，执行 prepare_topic_review。PAGE_REF 交 review_topic_manuscript，保存 topic_review。复核可以一次调整完整单元，但不能切词、恢复清理删除或反复调用编排。
4. **最终编译**：`arguments={operation:"finalize"}`，传 ledger、source_snapshot、完整 rNNN、tNNN、topic_plan、topic_review。没有复核结果不得 finalize，不能退回 clean_cut 规避。
5. **唯一落稿**：按共用参考把 finalize 返回的 `cut_draft_state` 完整 Artifact ref 作为唯一 `script_ref` 单次交给 DraftEditing，不读取或重建其中的 Selection。只应用这份主题最终状态，不先应用清理 Selection；`draft_status=applied`、`script_execution.deliveryComplete=true` 且 canonical 回读成功后再做字幕和包装。

每阶段校验完整输入、原 Query、Skill 与 helper、合同版本及 prompt/schema 哈希、页归属和快照；任务级 Artifact 权限仍由 Runtime 验证。主题召回还校验 sequenceBinding 的版本、声明哈希及本页地址序列哈希，消费端从同一受管输入重新计算，不信任结果自报的完成状态。后续引用必须对应当前完整召回集合和稿件；编排确定的 orderIntent 也随稿件冻结进复核输入。结果改动、换页、跨运行或旧协议均失败，不猜测修正。召回各页只负责本页候选，不能各自推定或表决全局顺序。

复核输入将两类阅读内容分开：manuscriptXml 仅按最终顺序展示真实原话，跨章节展平为 paragraph，units 属性保留寻址；compositionProposal 单独提供编排者的 status、sections、missingTopics 和 issues，作为待核实主张。标题、候选标签和前阶段缺口判断都不补入台词，也不能扩大原 Query。旧合同结果因版本／哈希与完整输入绑定而拒绝，不改写旧 Artifact。

编排先组成能闭合的讲法，再分章。提问和实际回答可合成同段，输入段落边界不是冻结地址；问句不因疑问形式自动成为残句，但对象和承接必须明确。主题复核的每个最终 paragraph 必须含 speechCheck：opening、contextUnitIds、closure、meaning。检查绑定本段 unitIds；依赖背景时，只能引用最终稿此前段落已播放的原声。JSON schema 在 SkillModel 内拒绝 ready/incomplete 与 unresolved 的自相矛盾组合，沿用最多一次格式修复；Processor 再独立检查承接地址与状态，不新增语义重试。blocked 保留模型失败证据且不产出 Selection。脚本不判断自然语言是否成句，模型填 complete/preserved 仍需真实效果验证，不能当作语义证明。

## 原声、顺序与编译

sourceXml 由清理后词原样拼接，使用 `<asset>`、`<unit id="uN">`、`<splice/>` 和 `<readonly>`。单元内部及相邻展示单元的真实源区间不连续处都标记剪接，不让清理或筛选形成的缺口伪装成连续原话；不展示或恢复缺口中的词。单元内部可能对应多个源区间，不能把它们变成一个覆盖已删内容的大区间。每个模型单元沿用语义整理的边界，不因主题再次分句；清理后单元不保证独立成句，主题模型要通过完整单元组合保留观点、条件及必要承接，脚本不添加语义闭合的规则判断。

语义单元间仍保留的静音归前一单元，素材开头保留静音归首单元；沿用清理结果，不按新阈值删除停顿。选中的完整单元携带其真实保留片段，脚本只做顺序编译，不使用标点、相似度或停顿预判主题。每个单元最终最多一次。

每个主题输入固定 `sourceSpeechPolicy="verbatim"`：只使用原声，不改写实际台词。它是内容约束，不是源顺序约束。编排输入不预置顺序，由全局 compose_topic_manuscript 根据完整原 Query 一次确定 orderIntent：

- `preserve_source`：用户明确要求入选内容保持原顺序；编译器验证全篇单元按原素材及源时间顺序出现。
- `follow_requested_structure`：用户指定板块的呈现顺序或关系，且不要求保序；通过完整单元编排满足要求。
- `organize_by_topic`：用户要求主题选段或结构整理，没有指定顺序也不要求保序；按内容与承接组织，不强制制造重排。

召回页的候选排列不代表成片顺序授权。“只用原声、不改写、保留原意”不能推导出 preserve_source；明确的保序与结构要求不能同时满足时返回 blocked，不放弃约束或反问用户确认一个模型自行添加的限制。

复核必须原样回传冻结 orderIntent，不能从保序改为允许重排；发现意图与 Query 矛盾，或无法在该意图内消除严重语义断裂时返回 blocked，不追加语义重试。其余两种意图仍须复核用户结构和承接。脚本不按关键词分类、不自动排序“纠正”结果；意图判断是否正确需通过真实 Query 与结果验证，不能由协议及顺序守卫通过推定。

三种意图均只允许选择已召回的完整清理后单元，不重复播放、不恢复清理删除。稿件预览、来源映射和最终 Selection 共用同一编译结果。

主题标签只是候选导航，不能升级为必需章节或覆盖证明。编排和复核均以原 Query 核实缺口，以实际原话核实结构及承接，不能用无声标题、未播放候选或后文解释当前回指。复核修订后检查完整最终稿，不以修好单个缺口代表整体无退化。必要上下文未召回或已经清理删除时，只能在现有候选内安全取舍或报告缺口，不扩张候选权限、不恢复原六节点删除。

## 预算、缺口和交付

主题召回优先单页，超过硬预算才按完整单元分页，最多32页，不做固定Top-K。编排和复核读取完整候选原文；单页超出实际可用预算即停止，不丢候选、截原文或让主 Agent 吞下全文。输入包含合同、schema、原 Query 和证据；召回还计入通用 sequenceBinding 的紧凑系统约束，沿用独立输入／输出预算及一次格式修复重算。

召回 assignment 对本页每个可选单元按 availableUnits 顺序出现一次，topics=[] 仅表示模型已判断不属于主题候选；不是清理删除。仅 recall_topic_units 声明 sequenceBinding，由 SkillModel 在发布成功结果前校验缺项、重项、错序及外页地址，失败占用现有的一次格式修复机会，不另开语义重试。修复后仍失败则停止，不把缺项自动补成 topics=[]，也不重新传递同一无效结果反复准备编排。Processor 仍独立复查完整覆盖。

全素材无相关原声时报告 blocked。少部分用户要求的内容缺失且有独立连贯正文时可交付 incomplete，明确 missingTopics；覆盖粒度来自原 Query，不为定性问题追加数量、机制或分别独立解释要求，也不把候选标签报成用户需求。必要承接和来源限制写入 issues，区分已观察到的缺口与未经证明的原因，不推断是清理误删或 ASR 损坏。保留稿仍有无法消除的严重语义断裂时不落稿。

引用错误必须依据错误槽位定位：rNNN 只含六节点清理结果，tNNN／topic_plan／topic_review 分别对应三种主题 helper，不将同一结果同时追加两套集合。Processor 失败时不产出页面或 Selection；retryable=false 则停止本轮，保留原调用及错误，不试换账本、删证据、换操作或连续 finalize。再次验证应新建完整运行，不能拼接两轮的有效片段。summary 的 cleanupEvidenceCount／topicRecallEvidenceCount 仅供核对集合数量，不代表完整性或成功证明。

编排或复核判定 blocked 时，失败 summary 保留 blockedStage、missingTopics、topicIssues 和 unavailableSourceCount。交付时区分缺失主题与来源不可寻址，不能只报“生成失败”；原模型 Artifact 仍保留。此 summary 不包含可执行产物，actualDraftApplied=false，不得继续落稿或把旧草稿当作结果。其他输入／协议错误仍按原失败原因停止，不伪造主题判断。

finalize 除 final_plan、deletion_report、selection 外输出：

- manuscript：真实稿件正文、单元顺序、播放时长、缺失主题及检查结论。
- manuscript_text：供查看的纯文本稿，标题是导航，不是片中台词。
- source_map：每个单元对应的素材、源片段和最终时间位置。

deletion_report 中 topicOmissions／omittedUnits 是主题取舍，plannedActions 仍是原清理动作，topicUnavailable 标记不可寻址来源。summary.topicStatus 不等于草稿成功；出现 incomplete 必须在最终交付说明缺口。稿件和来源引用作为证据保留，不需要创建新分镜 UI，也不等待稿件确认。

---
name: skill-creator
description: 支持参考图片、视频和音频的反解分析与复刻规划，以及 Hub Skill 的查询、创建、修改和调试。适用于拆解参考、用自己的素材复刻，或沉淀可复用创作方法。
metadata:
  category: workflow
  allowed-tools: Skill ReadSkillContext PrepareSkillWorkspace AnalyzeAsset CreateReferenceImage Read Edit Write CreateSkillPackage questions WebSearch
---

# Hub Skill 创建器

将用户需求、选定画布与对话、显式图片 / 视频 / 音频和已核验能力整理为可追溯的创作依据，按本次目标选择交付流程。

## 先确定交付目标

| 用户目标 | 本次流程与交付 |
| --- | --- |
| 分析参考 | 取证并解释内容、视听规律、适用边界和未知；以分析结果交付 |
| 用自己的素材复刻 | 分别理解参考与待用素材，依据已确认规则完成本次创作，核验真实产物与可用预览 |
| 创建或沉淀 Skill | 提炼固定规则与使用变量，按包合同创建并验收自包含的工作区 Skill 包，等待用户确认保存 |

以用户明确表达确定交付目标；选择 `/skill-creator` 本身只表示加载能力。目标歧义会改变交付物或执行成本时才询问。用户明确要求创建或确认沉淀时进入包生成流程，以已确认要求、适用证据和已核验能力编写方法；媒体试生成按用户目标另行执行。

按用户目标确定参考与待用素材各自的用途，以及需保留和替换的内容。参考支撑已选的风格、结构、节奏等维度，待用素材承载本次主体与内容；同一素材承担两种用途时沿用已明确范围，仅对影响结果的歧义询问。

需要判断是否建议沉淀或补充沉淀要求时，读取 `references/clarification-authoring.md`。

**生产包强约束：工具信息最多保留工具名称（`tool_name`）。生成或修改的目标 Skill 包禁止写入工具 schema、参数定义、输入输出协议或带参数的调用示例，也不得转存到 references、assets、脚本或模板。工具协议由使用时的实际工具面提供；创作目标、业务输入输出和内容依赖仍用业务语言表达。所有创建、转换与反解入口均遵循 `references/skill-package-contract.md` 的工具信息边界，交付前按 `references/semantic-review.md` 检查全包。**

## 查询与修改

- 查询已安装 Skill 时，使用 `ReadSkillContext(view="installed_list")` 获取实际安装列表；读取具体内容时使用 `view="installed_file"`、`skill_id` 和相对文件路径。`skill_id` 使用工具返回的稳定 ID，显示名称来自 `name`。
- 修改已安装 Skill 时，先用 `PrepareSkillWorkspace(source_skill_id="...")` 将完整包复制到当前任务工作区，以返回的副本路径、正文和文件列表为依据；已有工作区修改按默认策略保留。目标是当前工作区内尚未安装的 Skill 时，直接读取实际文件后修改。
- 修改副本包含 `assets/draft-reverse-package-manifest.json`、`<!-- draft-reverse:begin -->` 或 `<!-- draft-reverse:pending -->` 时，先读取包清单和反解 editing 合同判断其状态。只有未被清单保护的工作流根说明或其他非 editing 模块可以走普通编辑；任何清单保护文件（独立包的 `SKILL.md` 也在其中），以及参考草稿决定的模板身份、布局、节奏、资源、参数或其他反解规则，都严禁只改 Markdown/JSON，必须重新选择可用的托管源草稿、更新 Fidelity Profile 并以 `CreateSkillPackage` 重新注入。源草稿不可用或包仍为 pending 时停止并说明修复前置条件，不能把“固定继承参考样式”等文案写进不具备反解产物的包。
- 重试、重新制作或跨任务继续修改已安装技能时，先调用 `ReadSkillContext(view="installed_list")` 核实源技能，再用 `PrepareSkillWorkspace` 准备工作区。已有修改按默认策略保留，以本次返回的路径和 `save_mode` 继续编辑：本人技能关联原记录，官方或非本人技能准备独立副本。工作区目录是否存在只表示编辑副本的状态；保存状态以实际回执为准。
- 用户要求卸载后重建时，区分工作区副本、本地已安装版本和云端记录。删除工作区目录不能替代卸载；只有对应管理能力返回成功才报告卸载或删除完成，能力不可用时如实说明。继续修改原技能与创建独立新副本仍按用户已确认的目标处理，不擅自切换。
- 根据用户要求和当前正文确定受影响区块，读取相关 references；正文截断时，按返回的 `entry.next_read` 调用 `Read`，按需使用行范围读取完整相关段落后再修改。
- 已有内容使用 `Edit` 精确修改，按受影响区块依次替换；新增文件使用 `Write`。整篇重写用于用户明确要求整体重构的情况，其余修改保留未受影响的内容、文件和语义。
- 交付前回读改动文件确认结果，并按 `references/semantic-review.md` 检查用户要求覆盖、旧规则冲突、身份与引用一致性、错字和重复表达；相关引用受影响时一并回读，修正后交付。
- 本人 Skill 的名称、描述或内容修改使用原记录的编辑副本；官方和非本人 Skill 使用独立新副本，保存后获得自己的技能身份。以 `PrepareSkillWorkspace` 返回的 `relativePath` 和 `save_mode` 为准：`update` 更新原记录，`save` 新建副本。用户主动要求独立副本时填写新的 `target_skill_id`。保留包内 `skillId`，若 `skill.json` 也声明了 `name` 或 `description`，同步修改对应字段。
- 普通创建或修改的交付物是工作区内待确认保存的 Skill 包；按“对用户回复”说明变更，等待用户在保存卡片中确认保存或确认更新，本地安装和云端同步均以实际回执为准。工具写入完成不代表已经保存到本地安装目录或云端。

## 对用户回复

- 按实际目标描述完成状态：分析报告说明证据与限制；复刻说明真实产物、可用预览和未完成部分；创建 Skill 才说明包生成与保存状态。规则已整理不等于媒体已生成，反解完成也不等于 Skill 已保存。
- 普通进度与最终回复使用面向用户的语言，只说明目标、已完成的具体变化、实际保存状态，以及需要用户确认的事项；待保存时简述“已修改，确认更新后生效”，保存完成以实际回执为依据。失败或缺口说明对结果的影响和可执行的下一步。
- 询问模式等待创建确认时，用“方案已整理，确认后我会开始创建技能”说明当前状态；用户确认且开始写入后再说明“正在创建技能”，写入与验收完成后再说明“技能已创建，可查看详情或保存并使用”。自动模式按实际执行进度说明，不提示等待创建确认。面向用户称“技能”，文件组织细节留在执行回执中。
- 工具名称、调用参数、工作区准备过程、内部身份和反解指纹属于执行回执信息；用户明确询问技术细节、文件位置或排障原因时，再按实际信息解释并提供必要路径。
- Skill 包的完整文件、规则和必要验收信息仍按交付合同保存，聊天回复聚焦结果摘要与用户决策。

## 保存名称

- 创建和保存 Skill 时，用户可见名称默认使用中文，写入 `SKILL.md` frontmatter 的 `name` 和正文一级标题。只有用户主动要求英文命名或明确指定英文名称时才使用英文；VLOG、AIGC 等通用缩写可保留，不因需求含英文术语就改用全英文名称。名称语言已有默认规则，无需额外反问。
- 显示名称与包内标识分别保存：frontmatter 显式写 `skillId`，使用小写英文、数字和连字符；新建草稿目录使用 `skills/<skillId>/`，编辑副本使用准备结果返回的目录。包内资源保持相对路径。安装后的运行时 ID 使用系统返回的 `skillMetaId`，Skill 调用和 `skillResources` 引用使用该运行时 ID。修改现有包保留实际包内 ID；已有 `skill.json` 时同步其名称、描述，保留其他字段。用户已明确指定的名称直接沿用。
- 普通 `Write` 按上述字段落盘；调用生成脚本时，兼容字段 `name` 传稳定 ID，`displayName` 必须传本轮确定的显示名称；脚本将二者分别写成 frontmatter 的 `skillId` 与 `name`。草稿反解的 `skill_id` 与 `display_name` 分别承担相同职责。额外沉淀的子 Skill 同样遵循中文默认规则。

## 问询输入合同

适用于所有阶段及反解入口的 `questions` 调用。让用户能填写预设选项以外的要求，不能只在题干中说“可补充”。

普通创建或修改在组织问题前读取 `references/clarification-authoring.md`：逐项核对目标、画幅、视频时长、画面风格、声音和参考等适用必确认项，再按主题分组与去重。每题一个明确决策，保留分轮未发送的缺口；已回答项共享，最新明确修改覆盖同对象旧值。草稿反解仍按其紧凑路径组织问题。

- 每道 `single_choice` / `multi_choice` 必须显式设置 `allow_custom_input: true`，同时提供具体、合理的 `options`。调用前逐题检查，不得省略该字段或设为 false；“其他”“自定义”等普通选项文字不能代替真实输入框。
- 名称、文案、主体内容等无法预设答案的开放问题使用 `free_text`，其本身就是输入框，按 schema 只传题干和题型，不添加 `options` 或 `allow_custom_input`。可枚举的风格等偏好仍使用带自由输入的选择题。
- 比例题按当前工具协议使用 `ratio`；它暂不支持自由输入字段，不能靠 Skill 声称已开启输入框，也不伪造参数或改用其他题型绕过协议。用户需要选项之外的比例时，说明该表单限制，可在对话中补充，再按能力边界核验。
- 合并问询时保留每道选择题的输入入口；用户填写的自定义答案与点击选项同样作为后续决策依据。只询问未决项，不为展示输入框额外增加无关问题。

选择题参数示例：

```json
{
  "questions": [{
    "stem": "包装更倾向哪种风格？",
    "question_type": "single_choice",
    "options": ["自然纪实：标题克制、少装饰", "时间手账：突出时间、手写感标题"],
    "allow_custom_input": true
  }]
}
```

## 路由优先级

按已确定的交付目标读取适用指引。以下包创建与草稿反解路由仅用于 Skill 目标。

- 从已有外部 Skill、创作提示词或方法文档转为 Hub Skill 时，先读取 `references/external-skill-conversion.md`。保留源稿明确的固定要求、使用变量与创作范围，再完成本地适配；不把转换任务误当作一次具体媒体创作。
- 用户明确提供图片、视频、外部文档或已有 Skill 作为创建或反解输入时，按该输入的专项入口取证；修改或调试已安装 Skill 时按安装列表、包内容和编辑副本取证。除非用户同时明确要求纳入当前画布，否则这些入口不调用 `ReadSkillContext(view="overview")`，也不把无关画布扩入范围。
- 用户要求把当前 Hub 画布、刚完成的创作或本次完整创作过程沉淀为 Skill，且未明确只沉淀某个子部分时，证据范围默认为当前画布中的完整有效工作流：先用 `ReadSkillContext(view="overview")` 定位画布、会话导航和托管草稿摘要，再按需深读节点、会话与最终草稿。该默认值只决定取证范围，不预设最终分类；一个分类足以承担目标时仍生成原子 Skill。草稿反解是 workflow 内 editing 模块的 Producer，不能因为存在草稿就把根范围缩成包装 Skill。只有用户明确选择“仅草稿包装 / 仅剪辑包装 / 仅某个 editing 子模块”时，才把创建范围收窄为 `draft_packaging_only`。
- 本次目标仅是从所选草稿沉淀剪辑包装 Skill 时，直接进入草稿反解紧凑路径，读取 `references/reverse/draft.md`。目标是完整画布创作链路时，继续画布反解；范围内已有真实草稿既支持其中的 `editing` 判断，也必须由草稿反解 Producer 为该 editing 模块生成确定性 IR。完整链路仍是一个 workflow Skill，不改成单一草稿包装包。
- 用户明确要求从当前草稿生成 Skill、复用草稿包装，或明确选择 Editing 草稿作为证据源时，直接进入草稿反解紧凑路径，读取 `references/reverse/draft.md`。
- 用户要求沉淀“刚刚的剪辑 / 成片 / 当前效果”但未明确只沉淀剪辑包装时，先调用 `ReadSkillContext(view="overview")` 保留完整画布工作流范围，再依据首屏托管草稿摘要判断 editing 证据；候选摘要截断、多候选待选择，或进入草稿反解 Producer 前需要完整候选身份时，再调用 `draft_index`。只有用户明确仅复用当前滤镜、特效、转场、字幕、文字模板、贴纸、音乐等剪辑包装时，才直接以 `draft_index` 开始紧凑路径；不能仅凭上一轮 Prompt 或助手摘要声称已经读取最终效果。
- 索引存在合格草稿且用户强调“当前效果、最终成片、实际落地结果、严格参考包装”时，以最终 Workspace Snapshot 为最高优先级证据，直接进入 `references/reverse/draft.md`；即使同一句出现“过程”也不能降级成只复述对话。
- 索引存在合格草稿且用户明确要复用交互步骤、创作决策过程、工具链或完整工作流时，读取 `references/reverse/canvas-conversation.md` 提炼整体模块与交接；只要所选范围仍包含该草稿实际承担的剪辑包装，就同时读取 `references/reverse/draft.md`，以最终 Snapshot 为 editing 模块事实。两类证据可以在一个 workflow 内组合，不再二选一。只有用户明确排除最终剪辑结果或 editing 模块时才不注入草稿反解产物。
- 草稿索引读取成功且零份合格候选时，不强行走草稿反解，继续普通画布工作流、视频反解或正向创建；读取失败时报告具体缺口，不能把失败当作零候选。
- 其他从画布、对话流或已有创作链路沉淀 Skill 的请求读取 `references/reverse/canvas-conversation.md`；分析图片、视频或按需求设计 Skill 时走对应入口。

## 总流程

按以下顺序执行：

1. 先确定分析、复刻或沉淀目标，再判断证据入口是外部 Skill、画布 / 对话、图片、视频、音频、草稿还是正向需求。未明确收窄的剪辑结果沉淀先用 `overview` 保留完整画布范围并查看草稿摘要，明确仅沉淀剪辑包装时才直接用 `draft_index`，再澄清真正影响证据路线的关键决策。
2. 按已识别的证据来源读取最小必要上下文：从当前 Hub 画布或刚完成创作沉淀且范围未知时先用 `ReadSkillContext(view="overview")` 定位，再按需读取节点正文、剪辑相关会话和输入素材；明确的外部 Skill、文档、图片、视频、已安装 Skill 或正向需求直接走对应入口，不为统一流程额外读取画布。用户明确只沉淀草稿包装时可直接使用 `draft_index`。草稿反解由确定性生产工具消费用户选定草稿的最终 XML Workspace Snapshot。
3. 按阶段 2 的完成条件核验拟采用规则的证据，读取本次目标所需的能力约束，确认可执行范围；满足条件后，按已确定的交付目标继续。
4. Skill 目标通过证据与能力核验后，选择最终分类，先在对话中给出拟创建技能的名称、描述和大致流程，再生成一个主 Skill 包。草稿反解还必须在落盘前展示工具回执中的创建范围、包模式、editing 模块、workflow 组合身份和全部已观察维度的完整规则汇总，并取得该汇总之后的一条明确同意生成的新用户答复；否定、取消、修改意见、无关回复、默认建议、模型代判或生成确认卡都不能替代这次规则确认。无草稿反解模块时使用普通 `Write`；用户明确仅沉淀草稿包装时使用 `CreateSkillPackage(creation_scope="draft_packaging_only", package_mode="standalone_editing")`，不得先用 `Write` 生成半成品；默认的完整画布 workflow 包含托管草稿支持的 editing 模块时，先用 `Write` 写根入口和全部模块，再以 `CreateSkillPackage(creation_scope="full_workspace_workflow", package_mode="workflow_augmentation")` 接管目标 editing 模块。工具首次接管时会原子写入 `<!-- draft-reverse:pending -->`，最终确认后再原子替换为确定性 IR、包清单和执行合同；不要依赖模型手写 pending，也不要在工具完成后继续修改受保护资源。带 pending 标记的包不是可预览、保存或安装的成品。范围与包模式不匹配时不得重试成 standalone。仅在用户确认时额外沉淀可复用子 Skill。

询问模式下，首次写入目标技能包时由运行时展示“取消 / 确认”卡，用户确认后才继续写入该包的文件。需求问卷的回答不代表生成授权，不用 `questions` 重复模拟这张确认卡；反过来，生成确认卡也只授权写文件，不能替代草稿反解的 Fidelity 完整规则汇总确认。取消后停止本次生成，等待用户的新要求；只有写包工具成功后才说明技能已创建并展示技能卡。自动模式直接执行生成，但草稿反解的规则确认仍不可跳过。此确认只授权生成工作区文件，不代表已发布、安装或保存到云端；云端保存与安装继续由技能卡的用户操作触发。需要保存到包内的参考文本和参考图也放在该生成阶段，前面的分析阶段仅采集候选。

当前阶段产生此前不可知、且必须由用户决定的新缺口时，返回澄清状态。用户回答后保留仍有效的已确认要求，最新明确修改覆盖同对象旧值；未发送或未回答的缺口继续分轮补齐，再从暂停阶段继续。

画布与对话反解按 `references/reverse/canvas-conversation.md` 执行：未知范围用 `ReadSkillContext(view="overview")` 定位，已知节点用 `node_detail` 批量深读，对话用 `session_detail` 读取当前或同一 instance 内指定 session；按工具返回的 `next_call` 续读所需内容。只有对话时不要求虚构画布。出现只有用户能决定的新缺口时回到澄清，得到答案后继续解析。

阶段 3 发现能力不支持或受限时，说明已核验边界，让用户决定放弃要求或采用已确认支持的替代能力。

回环时保留已确认需求；Skill 目标的适用未决项关闭后才能进入阶段 4。分析与复刻按各自交付目标验收，不进入包生成阶段。

## 阶段 1：意图理解与澄清

- 判断交付目标、目标场景、期望效果、作用对象、参考与待用素材、交付范围、实现路线和降级偏好。分析只澄清取证范围，复刻只澄清本次创作要求；名称、通用化范围和使用变量在选择沉淀后再确定。
- 从画布或对话沉淀时，按 `references/reverse/canvas-conversation.md` 执行“用户明确范围优先、相关已有资源默认保留、不确定项反问询”。用户未明确排除参考资源时，尽可能保留本次范围内用途明确的参考图、风格提示词等，不为已明确的参考用途重复询问是否留存；是否需要保留、版本或使用边界不确定时才合并反问。
- 目标包含 AIGC 生成时，先读取 `references/aigc-prompting.md`，按图片、视频或音频选择适用约束。画幅、视频时长、画面风格等核心项缺失且无有效授权时必须问询，不用工具默认或参考元数据代替用户决策；区分固定要求和用户明确同意的运行变量，不把遗漏当作无要求。
- 普通创建或修改涉及视觉风格、包装或声音表达时，按 `references/creative-direction.md` 澄清方向并形成可观察的规则。方向未定时提供 2–3 个有实质差异且保留已确认要求的选项，合并到本轮问询；方向已定或已授权发挥时直接沿用，不增加确认关卡。
- 意图或细节不足时，整理未决问题，按依赖组织问询；每轮发送前去重并检查问题及选项是否相互冲突、是否违背已有要求。Skill 不设固定的每轮题数，具体提交遵循当前 `questions` 接口，选择题显式开启自由输入。
- “包装一下”这类宽泛要求需要确认包装范围；“加字幕”这类明确动作需要确认会改变结果的关键参数。
- 用户目标依赖当前资料、案例或风格事实时，可以用 `WebSearch` 补充事实；创作决策以用户选择和已确认目标为准。

### 实现路线合同

- `editing` 默认低优先级：用户明确提出剪辑或剪辑包装需求，或在路线问询中选择剪辑（含组合实现中的剪辑部分）时，才纳入对应执行模块；其他职责优先考虑 `structure`、`shots`、`processor`。画布反解例外：本次选中的链路已有真实草稿时，按已保留的生成与剪辑内容确定路线，正常保留 `editing`，无需用户再声明一次剪辑意图。无关草稿、“成片”等视觉词或工具可用性不能单独触发分类，明确 AIGC 生成中的包装效果仍属于生成要求。
- 目标承担媒体生成或实际剪辑职责时，在询问包装范围、复刻程度或产物形式前，先确定工作状态 `implementation_route`，取值只能是 `aigc`、`editing` 或 `hybrid`。纯结构、分镜内容规划不需要为了分类选择执行路线，也不补入生成或剪辑模块。
- 用户明确提出 AIGC Skill、生成式创作、文生图/视频、图生视频、风格转绘或直接生成媒体时，锁定为 `aigc`，不重复询问实现路线。
- 用户明确要求对已有素材、草稿或时间线执行裁剪、编排、字幕、转场、调色、混音或剪辑包装时，锁定为 `editing`，不重复询问实现路线。
- 用户同时明确要求生成新元素，并把这些元素与已有素材进行时间线合成时，锁定为 `hybrid`。
- 当效果描述可以由生成或剪辑完成、且实现方式仍不明确时，先调用 `questions` 询问“你希望这个效果通过哪种方式实现？”，提供以下选项并允许自由输入：
  - **AIGC 生成**：用生成模型直接生成带该风格的图片或视频；
  - **剪辑实现**：把效果应用到已有素材或时间线；
  - **组合实现**：AIGC 生成元素，再通过剪辑完成合成。
- 实现路线与内容覆盖范围是两个独立决策。“完整复刻”“全套包装”等范围选择不能覆盖已确认的 `implementation_route`；只有用户明确改变实现方式，或能力核验失败后用户选择替代路线，才能更新它。
- 后续阶段和回环始终携带已确认的 `implementation_route`。素材观察、范围回答、分类示例和工具建议都不能自行改变路线。
- 外部源方法明确要求生成后裁剪、混音等时间线动作，且用户要求保留这些动作、没有更具体的路线限制时，生成与剪辑共同构成 `hybrid`，无需重复确认同一后期意图。用户已明确只接受 `aigc` 时，源方法不能覆盖该决定；核验纯生成能否满足固定效果，不能满足时只询问新增的取舍。

### 草稿反解入口

按 `references/reverse/draft.md` 完成候选选择、剪辑对话 provenance、Fidelity Profile 问询和交付验收：`draft_index → session_detail（仅剪辑相关 provenance）→ 合并问询全部已观察维度 → 完整规则汇总 → 新的用户确认 → CreateSkillPackage`。最终 XML 决定包装事实，对话只帮助区分哪些约束 strict / adaptive / free；默认值只能作为推荐候选，不能充当创建者确认。明确数字约束必须写入结构化 profile，不能只留在 intent 文案中。`CreateSkillPackage` 返回 `clarification_required` 时保留现有 Profile，按回执补问或展示汇总；只有用户在该回执之后确认，才把 `clarificationChallenge` 原样写入 `profile.rule_confirmation.challenge` 重试。该工具负责草稿反解 IR 的确定性生产与最终包验收：原子 editing 直接生成完整包，workflow 则注入同一包的指定 editing 模块，不能由 `Write` 手工仿造 IR。

## 阶段 2：上下文解析

素材理解适用于三种目标；本节涉及目标 Skill 的资源保留与包文件组织时，仅在已确认沉淀后执行。取证阶段采集候选和来源，包内写入仍按生成阶段的确认合同完成。

参考反解先围绕用户要复用的效果组织定向问题，理解其组织方式、关键关系和适用的变化过程。全片概况用于确定观察范围与待细看的位置；已有观察直接回答这些问题时复用，否则针对缺口取得对应证据。定向问题用业务语言表达，调用方式由工具描述提供。

**证据完成条件**：从参考提炼规则时，在当前上下文形成简短规则草案：拟保留的效果与具体规则、对应素材及观察位置、适用边界和未解决项。按以下条件核验草案，证据充分的规则进入复刻规划或 Skill 分类与写包；关键缺口继续取证或按用户确认的范围调整处理。草案承载可核验的结论，沿用已有记录，不新增文件、固定表单或额外用户确认。

- 将用户要求、参考中已观察事实、推断与新增创作方案分别标明来源。用户回答确定期望与取舍；参考事实以实际读取或分析结果为依据。
- 每条影响目标效果的参考规则，都有可定位的观察、具体组织方式或关系，以及适用条件和复用边界。按本次目标区分需要保持的组织方式、关系和适用的变化过程，以及允许替换的内容属性；分别落实到下游实际消费的规则、完整模板与产物验收项。主题与风格标签用于确定方向，具体执行含义由证据和已确认要求支撑。
- 多份参考共同提炼时，规则声明覆盖的来源逐一有对应证据；部分来源支持的做法保留其适用范围，有实质差异的做法保留为条件化变体。代表样本用于提出候选规律，其余来源按现有证据与目标相关缺口完成核验。
- 每轮素材理解后，主动核对已有答案的观察依据，判断结论是否完整回答目标所需事实，并逐项判断未回答内容是否会改变拟采用规则、执行方式或验收结果。会改变的缺口先转成具体问题，通过适用的补读、局部核验或精细理解补齐，再进入规则定稿与写包；其余未知保留适用限制，已有充分证据直接复用。视频反解按 `references/reverse/video.md` 的取证循环推进：事实疑问交给素材理解，必要取舍交给用户；每轮更新结论和剩余问题，再判断下一步。
- 关键缺口无法补齐时，说明对目标效果的影响，向用户确认补充输入或可接受的范围调整，再按确认后的范围继续。纯正向需求按用户要求与能力约束设计，素材取证仅适用于实际提供的参考。

- 在适用的资源保留范围内，用户输入、选定画布 / 对话或外部 Skill 中的 AIGC 风格正文或明确提示词完全无需修改、可直接原样复用时，按 `references/reference-texts.md` 保存到 `assets/` 作为参考文本；无参考图也适用。目标包明确生成前读取并原样使用正文；需要改写、适配或替换正文中变量的内容放在规则或提示词模板中，用户明确排除的参考文件不因可原样保存而重新纳入。
- 画布与对话来源按 `references/reverse/canvas-conversation.md` 确认范围和版本，再提炼流程并保留相关已有资源。明确要求按原范围执行；未限定时默认保留参考图、风格提示词等，不因通用化或文字可描述而丢弃，也不扩大到无关历史资源。
- 对本轮显式引用且 ready 的图片、视频和音频使用 `AnalyzeAsset`，按参考与待用素材各自用途获取视觉观察、声音特征、语音文字及时间信息。
- 素材分析后，主动判断是否需要补充参考图：难以描述的字形装饰、构图、纹理、主体外观或光色关系，按 `references/reference-images.md` 提取候选、用 `AnalyzeAsset` 定位和核验，再保存到目标 Skill 的 `assets/`，注明参考范围和可替换内容。文字已足够表达时无需额外提图；画布与对话反解中按默认规则或用户要求应保留的已有参考图仍须保存，不受该判断影响。这些派生图片沿用已确认源素材的证据关系。
- 用户要求图片反解、参考图复刻或从图片提炼可复用 Skill 时，读取 `references/reverse/image.md` 的分析方法，按本次目标取证并形成视觉规格；其中分类与写包规则仅用于 Skill 目标，输入素材是图片本身不决定分类。
- 用户要求视频反解、逐镜拆解、复刻规划，或从参考视频提炼可复用 Skill 时，读取 `references/reverse/video.md`，按“全片理解 → 问题定位 → 局部细看或用户澄清 → 结果核验 → 更新结论与剩余问题”循环推进。主动检查快速变化、承接不清和观察矛盾的区间，以实际证据判断是否需要进一步细看；所有影响交付的关键事实缺口和必要决策均有明确处置后，再按分析、复刻或沉淀目标交付。
- 独立音频参考按 `references/reverse/video/analyze-asset-routing.md` 的声音分析规则取证，选择语气、音乐、环境声、音效和节奏等适用维度；原话或逐词时间由实际转写支持，覆盖要求按声音目标核验。
- 视频反解形成局部事实与跨段规律两类结构化综合结果，以目标所需证据决定分析轮次。同一问题、同一时段的局部再观察属于补证，每次明确要取得的增量证据；证据充分时进入规则提炼，仍有关键缺口时继续核验或按能力边界处理。交付可核验的事实与结论，不输出隐藏思维过程。
- 同一主体或视觉载体跨窗口持续移动、变形，或通过接触触发后续变化时，建立连续性链：记录身份锚点、空间路径、触发关系、形态序列、跨镜头入画/出画承接和最终状态。证据不足时保留为 unresolved，不把各形态默认解释为独立元素。
- 素材分析范围为本轮显式引用的可用素材，以及用户选定反解范围内的相关源素材。`ReadSkillContext` 返回画布引用事实；素材当前可用性以实际分析或资源准备工具的成功回执为准。选定图片可通过 `CreateReferenceImage` 核验并准备，再使用返回的 `asset_id` 分析或保存。派生图片沿用同一来源范围，画面事实来自工具结果或用户明确说明。
- 解析后出现只有用户能决定的新缺口时，连同尚未解决的旧缺口去重并检查冲突，按依赖组织 `questions`；保留未发送项，必要缺口补齐后继续本阶段。
- 完成适用的画布、对话和素材解析后进入阶段 3；无图片、视频或音频输入只跳过素材理解，不跳过已要求的画布或对话读取。
- 草稿反解模式不要求重新分析未显式引用的源视频。核心反解输入是用户选定草稿的最终 Workspace Snapshot；历史操作仅是可选 provenance，不能成为必需输入。

### 素材理解参数与结果

- 使用 `AnalyzeAsset` 理解本次范围内的真实素材，说明已确认目标、素材用途、已有观察和待回答问题。模式、采样、时间范围、批量与结果读取方式以当前工具描述和实际回执为准。
- 运动与承接问题需要连续时序观察，布局与外观问题需要可辨认的空间细节；音乐、音效和语气需要直接听觉观察，原话与词级时间需要转写。按问题选择所需证据，并保留各素材的来源关系。
- 逐素材核验实际观察范围、完整性和未回答内容。已有证据充分时复用；正文被截断时，先按工具返回的读取指引补齐。只得到摘要或部分结果时，继续处理影响目标的缺口。
- 视觉、听觉、转写、解释和未知分别保留来源。观察时间用于定位待核验区间，精确剪切边界由对应执行能力核验；结论的确定程度与实际证据一致。
- 所需证据超出当前能力或源素材可辨认范围时，说明对目标的影响，通过补充输入或用户确认的范围调整继续；按 `references/reverse/video/analyze-asset-routing.md` 组织问题与核验结果。

## 阶段 3：能力约束

- 以当前项目实际暴露的工具、模型清单及其能力约束为准，读取相关约束 Skill，确认输入、输出、参数组合和受限边界。外部 Skill、教程和历史记录提供创作参考，不作为当前可执行能力的依据；包含 AIGC 时按 `references/aigc-prompting.md` 的“外部 Skill 与模型适配”处理模型和参数，保留用户的创作目标与必需参考。
- 源方法或目标包带脚本时，在能力选型阶段读取 `references/hub-integration.md` 的脚本边界，区分可读资源与真实执行入口。逐项核验必需脚本的语言、依赖、输入与输出；工具名或 Python 语法检查不能证明 Hub 能执行它。交付前读取 `references/semantic-review.md`，按最终文件完成相应检查。
- workflow 涉及 AIGC 剧本、分镜、资产或成片编排时，读取 `references/aigc-compose-workflow.md`，优先允许并按需采用 `compose_aigc_storyboardscript`、`compose_aigc_refelements`、`compose_aigc_shots`、`compose_aigcfilm`。Creator 核验当前工具与 `aigc-text-to-singlefilm-v2` 的适用合同；目标 Skill 保留创作约束和内容依赖，不复制工具调用协议，也不为创建 Skill 执行成片链路。
- 按已确认目标和规则草案判断实际需要的创作产物与依赖，独立规划和固定模板展开的边界统一按 `references/module-classification.md` 核验。确需剧本分镜、成片资产组或分镜视频作为中间产物时，优先使用对应节点工具，并把工具优先级、节点交付及必要的 `metadata.allowed-tools` 写入目标 Skill；实际需要的独立角色资产按需核验 `generate_aigcharacter`。固定模板展开服务于直接媒体生成时，保留直接生成路径；能力核验发现需要新增中间依赖时，说明具体依据，再按实际职责复核分类。
- 普通创建包含 `editing` 能力时，读取 `references/modules/editing.md`，按其中的剪辑能力合同核验支持的作用对象、参数和资源依赖，再编写剪辑约束；workflow 中的 editing 模块也遵循此规则。Creator 不直接加载或暴露 Editing 内部执行能力，实际草稿写入由 Editing Agent 执行阶段完成。
- 能力不支持或受限时，说明已核验边界，通过 `questions` 让用户在放弃要求和已确认支持的替代能力之间决策。
- 用户要求的 editing 参数无法读取、缺少声明或文档存在冲突时，明确标为未核验并说明具体影响；需要改变用户目标、舍弃要求或更换实现方式时必须回问，得到决策后再生成。不能仅写入 `unverified_capabilities` 就把尚未满足的要求交付为可执行能力。
- 权威约束覆盖的能力可以写入执行承诺；其他能力写入 `unverified_capabilities` 并标明验证方式。
- 将已确认的创作方向映射为受支持的参数、参考控制和验收条件。多个模块共用的规则按 `references/creative-direction.md` 组织，各模块明确如何消费；共享风格规范不增加能力分类，也不替代每个模块的独立合同。
- 目标 Skill 使用参考进行生成时，按 `references/reference-images.md` 写清真实资源路径、用途、必须保留与允许替换的特征，并要求适用生成实际引用该参考。Creator 核验当前能力能否消费资源；目标包不保存参数填法、资源导入或绑定教程，文字描述不能替代必需参考。

## 阶段 4：分类与生成

仅用于用户明确要求创建 / 修改 Skill，或已确认将结果沉淀为 Skill 的任务。纯分析和单次复刻的交付不依赖本阶段。

1. 普通创建和完整画布工作流读取 `references/module-classification.md`，先确认目标产物类型；承担媒体生成或实际剪辑职责时，再用已确认的 `implementation_route` 执行路线门禁，最后判断最终产物属于单能力分类还是 `workflow`。仅沉淀所选草稿包装的紧凑路径跳过本步骤，由确定性 Producer 输出原子 `editing` Skill；草稿属于完整画布链路时不跳过分类，只把其确定性产物组合进 workflow 的 editing 模块。
2. 目标产物是图片时执行强门禁：无论输入是文字、图片还是视频，最终只生成一个或多个 `processor` Skill，不生成 `workflow`，也不为叙事意图、画面规划或参考图分析额外拆出 `structure`、`shots` 或 `editing`；这些内容合并进图片提示词合同。多个独立图片能力无法合并时，分别生成原子 `processor` Skill。
3. `implementation_route=aigc` 时，把风格、动效、转场观感、节奏和色彩等目标改写为生成提示、参考控制、时间一致性或生成能力已支持的输出处理，归入一个或多个 `processor` 模块；不得因参考视频看起来经过包装而加入 `editing`。独立裁片、混音、字幕时间线不能隐藏在“生成后处理合同”中；需要这些实际剪辑动作时按实现路线合同处理。
4. `implementation_route=editing` 表示使用已有素材剪辑，不等于 `metadata.category=editing`。需要决定章节、叙事顺序或首尾职责时保留 `structure`，需要选择高光、安排各单元画面或判断替代镜头时保留 `shots`，实际时间线操作与包装归入 `editing`；这些职责需要交接时生成 `workflow`。例如“根据长素材实际内容自动提取若干段 / 高光”包含语义选片，必须保留 `shots → editing` 交接；只有用户已给定区间，或规则只是与内容无关的固定时间切分时，才能由原子 `editing` 承担。如果目标必须生成新元素，先回问是否改为 `hybrid`，不能暗中加入生成路线。
5. `implementation_route=hybrid` 时，分别写出生成侧 `processor` 与时间线侧 `editing` 的输入输出和交接；两侧都必须来自用户确认的目标。
6. 以已核验的规则草案和已确认目标为依据，按 `references/module-classification.md` 区分固定模板展开与独立内容规划。固定顺序、动作、构图和时序共同服务于同一生成目标时，保留在 `processor` 内；需要独立形成内容方案并交给后续能力消费时，才增加对应规划分类。分类依据实际职责与交接，工具调用次数和文件数量不决定分类。
7. 只有确实需要至少两个不同分类，且它们之间存在必须表达的顺序、并行、条件分支、输入输出交接或流程级降级时，才生成完整、自包含的 `workflow` Skill。`structure`、`shots`、`processor`、`editing` 每类仍可为 `0..N`，同类模块可以重复出现，不要求四类齐全；模块多、步骤多或工具多都不能替代“至少两个不同分类”的门禁。多组 shots 可分别服务不同叙事模块或内容单元，逐组说明归属；分镜内容按 `references/modules/shots.md` 实际写成 Markdown 表格。
8. 纯 AIGC 中的媒体生成与保存职责归入 `processor`，不自动产生 `editing`；视频等非图片目标仍可按实际需要包含独立的 `structure` 或 `shots`。只有 `implementation_route` 为 `editing` 或 `hybrid`，并且已确认目标或画布反解范围包含实际剪辑 / 包装职责时，才创建 `editing` 模块。
9. AIGC 场景中的一个 `processor` 表示一份可独立提交给生成能力的完整提示词合同。先按目标生成物汇总 structure、shots、运镜、包装、时序、声音和参考控制，再按最小可执行提示词分组生成 `0..N` 个 processor；模块数量不等于媒体生成次数。按 `references/aigc-prompting.md` 先将已选规则、上游规划与变量组成完整提示词模板，再据此整理生成目标、输入与参考、能力边界和验收标准；模块摘要从完整创作内容提炼，规划模块继续保留自身决策与输出职责。模板沉淀用户的提示词写法、风格、具体资产与全部适用约束，仅包含适用维度。只有工具操作而无独立创作知识的步骤不单独建立 processor。
10. 能由同一能力在一次提示词生成中共同满足的约束进入同一个 processor。只有目标独立、存在生成物依赖、能力边界不兼容或用户明确要求独立中间产物时才拆分，并记录 `split_justification`。
11. 存在跨镜头连续性链时，processor 在 `continuityAndTransformation` 中写出同一载体的完整有序变化；已确定需要独立 `shots` 模块时，由该模块提供各镜头状态和空间承接。连续性规则可直接属于原子 processor，形态数量和镜头数量不增加分类或 processor 数量。
12. 最终分类为 `workflow` 时，检查其中是否存在高度可复用、边界独立的能力模块。候选必须具有跨 workflow 复用价值、清晰的独立触发条件和完整输入输出；仅仅属于某个分类不构成候选。
13. 存在候选时，在写入子分类 Skill 前合并调用一次 `questions`：列出每个候选的名称、分类、独立边界和复用价值，由用户决定“仅生成完整 workflow”或“同时沉淀推荐子 Skill”，并允许自由输入指定候选。只有用户确认的候选才生成独立子分类 Skill；无候选时不询问。
14. 仅当用户明确选择只沉淀草稿包装时，使用 `implementation_route=editing`，按 `references/reverse/draft.md` 调用 `CreateSkillPackage(creation_scope="draft_packaging_only", package_mode="standalone_editing")`。默认完整 workflow 中某个 editing 模块由托管草稿支持时，保留整个 workflow 的路线与分类，按同一 reference 取得 profile，最后调用 `CreateSkillPackage(creation_scope="full_workspace_workflow", package_mode="workflow_augmentation", editing_module_id="<module-id>")` 注入该模块。工具可恢复同一 Hub 会话中兄弟任务已经写好的完整 workflow 草稿；发现同 ID workflow 时禁止改成 standalone 绕过组合校验。
15. 无草稿反解模块的普通创建用 `Write` 把最终包写入 `skills/<skill-id>/SKILL.md`。单能力 Skill 按内容规模决定是否使用 `references/`；workflow 的根入口只保留模块索引、编排、交接和读取条件，每个模块使用一个独立 reference 保存完整合同。同一分类允许有 `0..N` 个模块及对应 references；默认路径为 `references/modules/<category>/<module-id>.md`，也可使用其他同包 `references/*.md` 路径。即使用户选择沉淀子 Skill，workflow 包仍保留全部规则，不依赖子 Skill 才能运行。含草稿反解 editing 模块时，先写完上述普通内容并完成语义回读，再调用 `CreateSkillPackage(workflow_augmentation)`；工具负责为目标 editing reference 建立唯一 pending 状态，并在最终确认后以确定性执行合同替换，生成 `assets/draft-reverse-package-manifest.json`。成功回执后禁止继续 `Write` / `Edit` 改包；后续若修改受保护反解合同，必须重新调用该工具收口。
    使用阶段有反问询条件时，按 `references/clarification-authoring.md` 单独生成 `references/clarification.md`，根入口在创作前引用，模块共用；固定创作规则与完整提示词不混入问卷，制作阶段的未决项仍须先解决。
16. 普通创建或修改完成最后一次 `Write` / `Edit` 后，必须重新读取 `references/semantic-review.md`，再用 `Read` 回读最终 `SKILL.md` 及其引用的必要文件；写入前读取验收说明、依赖模型记忆或只检查 Write 回执都不算回读。核对要求覆盖、跨模块一致性、能力依据、参考消费与可迁移性，修正问题后重新回读；新增用户决策返回澄清。workflow 需要草稿反解注入时，这次语义回读与修正必须发生在最终 `CreateSkillPackage` 之前。
17. 受控 runtime 能执行 bundled scripts 时，在回读后运行现有 `scripts/validate-skill-package.mjs`；不能执行时按 `references/skill-package-contract.md` 手工检查，并在交付中如实说明未运行脚本校验。最终 frontmatter 禁止保留 `metadata.domain`。没有最后一次写入后的成功回读，不得声称“已完成语义验收”；文件检查与场景推演也不能表述为媒体执行验证通过。
18. 写入及相应验收完成后核对全部产物路径、`implementation_route`、最终分类、workflow 内部模块与连接关系、processor 提示词分组及其拆分依据、用户确认沉淀的子 Skill、已分析素材和未核验能力。草稿反解同时核对回执中的 packageMode、selectedRunId、sourceFingerprint、executionIrFingerprint；workflow_augmentation 还要核对 editingModuleResource 属于当前同一包。执行追踪信息保留在回执中，对用户按“对用户回复”说明结果与必要确认。

草稿反解生成的原子 editing Skill，或被注入 workflow editing 模块的草稿反解资源，都使用同一份 Portable Draft Template：目标工作区为空时先用目标素材建立主轨再实例化包装，目标工作区已有草稿时保持主轨并增量合并包装。题材、风格和适用边界来自反解证据与用户确认的 Skill Profile，不得写死某个示例场景。

## Skill 包结构

| 路径 | 规范等级 | 用途 | 生成要求 |
| --- | --- | --- | --- |
| `SKILL.md` | MUST | 唯一根入口，声明 Skill 名称、description、metadata、适用边界、工作流和读取顺序 | 始终生成 |
| `references/` | CONDITIONAL | 存放被根入口按需读取的分类规则、领域知识、流程约束和验证说明 | workflow 必须把各分类详细内容拆入这里；单能力 Skill 按内容规模生成 |
| `references/clarification.md` | CONDITIONAL | 使用阶段的反问询条件与问题 | 有适用问询时独立生成，在创作前读取；无条件时省略 |
| `scripts/` | MAY | 存放确定性后处理、结构校验、输入归一化或打包辅助脚本 | 需要稳定处理文件、JSON、清单或校验时生成 |
| `assets/` | CONDITIONAL | 存放参考图、固定参考文本、模板、静态配置、示例输入或可复用轻量资源 | 只有完全无需修改的 AIGC 风格正文或明确提示词才保存为参考文本；其他资源按已确认用途生成 |
| `metadata` | MUST | Skill 分类与工具能力声明的容器 | 必须作为合法 YAML mapping 写在 frontmatter 内 |
| `metadata.category` | MUST | 标记 Skill 的能力分类或组合类型 | 使用 `structure`、`shots`、`processor`、`editing` 或 `workflow` |
| `metadata.sub_category` | CONDITIONAL | processor 的单一产出分类 | 仅 processor 内容明确命中 `text`、`image`、`video`、`audio` 中一类时填写；无法命中或涉及多类时省略 |
| `metadata.allowed-tools` | MAY | 声明 Skill 需要的工具能力 | 只写已核验且实际需要的工具，执行权限由当前 Hub 工具面决定 |

## Reading Order

分析与单次复刻先读对应素材入口；组织问题或判断是否建议沉淀时读 `references/clarification-authoring.md`。只读取本次所需的分析与能力约束，包分类、写入和保存章节在明确 Skill 目标后适用。

普通生成或校验标准 Skill 包时，按顺序读取：

1. `references/skill-package-contract.md`
2. `references/context-extraction.md`
3. 涉及画布、对话流或已有创作链路沉淀时，读取 `references/reverse/canvas-conversation.md`
4. 涉及图片反解、参考图复刻或从图片提炼 Skill 时，读取 `references/reverse/image.md`
5. 涉及视频反解、复刻或从参考视频提炼 Skill 时，读取 `references/reverse/video.md` 及其按需引用的子文档
6. 参考反解的规则草案通过阶段 2 核验后，读取 `references/module-classification.md`；正向创建以已确认需求与能力为分类依据
7. 单能力 Skill 只读取对应的 `references/modules/<category>.md`；workflow 读取 `references/modules/workflow.md`，并按内部模块实际使用的分类读取相应 module reference
8. `references/hub-integration.md`

外部 Skill 或方法文档转换先读取 `references/external-skill-conversion.md`。普通澄清及组织目标包的使用阶段反问询时读取 `references/clarification-authoring.md`；涉及创作方向时在澄清与能力核验阶段读取 `references/creative-direction.md`；普通包写入后、交付前读取 `references/semantic-review.md`。这些指引不改变草稿反解紧凑路径。

反解文档统一位于 `references/reverse/`，只读取与证据源对应的入口；图片和视频混合输入时分别执行对应理解，不把视频的时间范围协议用于图片。草稿反解的读取入口为 `references/reverse/draft.md`。草稿索引读取成功且 `draft_reverse_applicable=false` 时，按普通创建流程读取所需 reference。

## Frontmatter 合同

每个生成的 `SKILL.md` 都使用以下结构，`metadata` 保留 `category`，按需声明 `allowed-tools`。`category=processor` 时按 `references/modules/processor.md` 判断 `sub_category`：目标产出仅命中 `text`、`image`、`video`、`audio` 中一类才写入该枚举字符串，无法命中或涉及多类时完全省略字段；其他 category 不写。新建或修改时去除 `domain`；工具能力按阶段 3 核验，工具清单不替代创作规则，也不在正文扩写通用操作教程。

```yaml
---
skillId: <稳定英文标识>
name: <中文显示名称；仅用户要求时使用英文>
description: <何时使用、能完成什么和能力边界>
metadata:
  category: structure | shots | processor | editing | workflow
  allowed-tools: <只填写已核验且实际需要的工具>
---
```

## 交付内容

分析交付证据结论与限制；复刻交付真实产物及预览。以下包交付清单只用于已明确的 Skill 目标。

- 主 Skill 的名称、description、唯一分类、适用边界和不适用边界。
- workflow 在 `SKILL.md` 交付模块索引、执行关系、输入输出交接和失败降级，在同包独立模块 references 中交付完整合同；不把可运行性建立在外部子 Skill 上。
- 用户确认额外沉淀子分类 Skill 时，列出候选理由、用户决策和子 Skill 路径。
- 图片反解请求交付证据化的视觉规格，并根据目标产物分类；目标产物是图片时交付一个或多个原子 `processor` Skill，不交付 workflow。
- 视频反解请求同时交付证据覆盖状态、未确认项，以及反解规则到 workflow 内部能力模块或单能力 Skill 的映射；不得把单帧印象或无证据推断写成稳定规则。
- 每个包的 `SKILL.md` 主体内容，以及需要拆分的 references、scripts 或 assets。
- 画布与对话反解同时交付资产保留与替换清单，区分真实随包文件、参考用途和运行时输入；资源保存或消费能力的未决缺口须先询问处理方式。
- 必要时向接入方单独说明工具依赖、Agent 能力、运行权限和 Hub 注册要求；不将平台接入或操作教程写入创作 Skill。
- 最小验证用例，包括用户 query、预期创作决策、预期输出和失败边界。
- 受控 runtime 可执行 bundled scripts 时，`scripts/generate-skill-package.mjs` 支持批量生成标准 Skill 文件树，`scripts/validate-skill-package.mjs` 校验每个包。

## 约束

- Skill 文档使用正向、无状态的当前行为描述，聚焦稳定能力、输入输出、边界和验证方式。
- 普通创作 Skill 沉淀用户的创作知识，不复述平台通用工具用法。工具参数、节点 ID 交接、资源导入、提交轮询和通用重试不写入 processor，也不转移到根入口或其他 reference；workflow 只编排内容依赖与创作决策，能力核验仍由 Creator 完成。
- description 必须能帮助模型准确判断何时使用本 Skill，并与已有 Skill 形成清晰职责区分。
- 单能力 Skill 承担一种能力分类；workflow 是组合能力的独立分类，在一个包内保留全部必要模块规则和编排逻辑，其中分类细节位于 references，根入口负责路由。
- 分类不是固定阶段。一个分类可以完整承担需求时使用原子 Skill；workflow 必须至少编排两个不同分类，并按需求决定每类模块是否存在及其数量，不补齐未命中的分类，不把“产出成片”本身视为 `editing`。
- 输入素材的模态不决定最终分类。目标产物是图片时只生成 `processor`，图片反解得到的构图、叙事意图和画面规划都进入图片提示词合同。
- AIGC processor 保存一份完整提示词合同。structure、shots、参考选择和提示词整理可以作为其输入或准备规则，但不自动增加 processor；processor 数量由独立目标、输入依赖和已核验能力边界决定。
- 连续移动或变形的同一载体在提示词合同中保持一个身份和一条有序变化链；不按形态、镜头或接触节点拆成独立生成物。
- 有媒体生成或实际剪辑职责时，已确认的 `implementation_route` 是分类前置条件；范围选择、素材观察和“完整复刻”等措辞不能把 `aigc` 隐式改成 `editing` 或 `hybrid`。
- 不因一个 workflow 涉及多个模块就自动拆包；只有高度可复用候选经过用户确认后才额外沉淀子分类 Skill。
- 只暴露模型需要稳定感知的概念；工程排查信息放在独立记录中。
- 外部服务、权限、工具和 schema 只使用已确认信息；缺少确认时说明缺口和验证方式。
- `scripts/` 中的脚本承担确定性文件生成、归一化或校验；创意判断保留在 Skill 指令和模型推理中。
- `assets/` 保存按适用的默认保留规则或用户明确要求应随包复用、且已实际保存的素材、参考图、固定参考文本、静态模板、样式预设和示例输入。画布与对话反解的默认范围按 `references/reverse/canvas-conversation.md`；固定风格正文按 `references/reference-texts.md` 原样沉淀，需要适配的提示词保留为规则或模板。一次生成的资产也可成为稳定资源，但不默认保留无关、已放弃或重复的中间产物。
- 随包图片、音频、视频和固定参考文本以 `assets/` 相对路径声明用途和选择条件。使用时遵循系统提示词的按需建画布节点与 ref 引用规则；Skill 加载不自动导入资源或创建节点，包内不固化节点或资产 ID。静态配置和脚本按文本资源读取。
- 需要用户决策时直接调用 `questions`。

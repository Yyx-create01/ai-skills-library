---
skillId: "jianying.hub.studio_lyra_xml_timeline_builder_v2"
name: "XML 草稿编排"
description: "根据用户目标、普通工具结果和显式产物引用编写 Selection Expression（局部修改表达式），由 DraftEditing（草稿编辑工具）校验并应用；XML 字段以生成的基础协议文档为准。"
---

# XML 草稿编排

> 此目录由基础协议、宿主规则与展示 schema（模式定义）生成；修改源声明后运行更新脚本，不直接维护生成文件。

- 本技能是 Selection Authoring Guide（宿主局部修改编写指南）。草稿修改使用原始 selection_expression；已加载草稿反解技能要求时，同时提交独立的 execution_manifest（包装执行清单）。清单不嵌入表达式；XML 片段只是表达式参数，不向该工具提交完整 draft 文档、命令或文件操作步骤。
- DraftEditing 是唯一草稿写入口。模型或通用 generated 脚本自行构造 Selection 前，必须先根据完整任务一次列齐本次全部 XML 标签、宿主、片段族、变换与扩展动作，并在同一批完整读取 selection 与全部相关一级模块；所有必要 read 均返回 completed 并取得完整正文前，禁止构造或执行 Selection，不得用 DraftEditing 报错探测规则。MaterialRecall 的定向 exact bind 或语义搜索可以在此完整读取门禁前完成，但不得据此提前构造 Selection；完整规则必须在首次 DraftEditing 前读齐。本技能所有读取要求均允许复用 Runtime 当前已挂载的同一资源有效完整正文，仅补读缺失或失效资源；摘要、目录和记忆不能替代完整正文。生成前同时读取当前草稿、用户请求和上次工具结果；仅修改授权范围，保留其他节点和未被要求修改的属性。
- 资源 ref（引用）只能来自普通工具结果中明确可用的 blueprint_ref（可供 XML 消费的资源引用），或当前草稿中未修改的原引用；示例引用不是可复制的资源。写稿前先列出本轮可用 ref 白名单，新增或替换的 `videoN`、`imageN`、`audioN`、`soundN`、`musicN`、`filterN`、`effectN`、`fontN` 等必须逐字命中白名单；禁止按素材数量、自然顺序、资源名称或期望效果猜测不存在的编号。
- 协议字段、单位、枚举、父子关系、Selector（选择器）与 Mutation（修改操作）由基础 schema（模式定义）说明；整草稿字幕或歌词识别只使用一个 draft 根级、无 target/mode 的 subtitle_recognize（字幕识别操作）或 lyric_recognize（歌词识别操作），与本轮普通时间线修改写入同一 target_xml 缓存；不得把整草稿识别按主轨片段展开为多个节点，也不得为新 XML 生成 multi+target 旧写法。不猜字段，不把预览生成或结构校验通过当作实际执行成功。
- 仅对同一能力连续无结果的 search（语义搜索）限制探测次数；read（精确文件读取）不计入次数。收到 capabilityProbeStatus=unsupported（语义探测次数耗尽）后停止同义搜索；load/index（入口或目录读取）已返回的技能内精确路径仍可读取。必要协议须取得完整正文后才可编写对应编辑；没有精确协议时停止依赖该能力的资源召回，继续独立编辑并在结果中说明缺口。

## 输入与资源来源

- 生成前核对当前草稿、上次 DraftEditing 普通结果、授权素材及区间、已解决资源、未授权修改的声音和引用内容、就绪跟踪候选以及上次拒绝问题。必要引用或候选缺失时，先补齐对应输入或采用用户允许的降级。
- 用户视频、图片、独立音频使用 AnalyzeAsset（素材分析工具）返回的 blueprint_ref；平台音乐、音效、字体、模板、蒙版等使用 MaterialRecall（平台资源召回工具）的 resolved_resources[].blueprint_ref。不要把用户音频唯一标识当平台 resource_id（平台资源标识）。
- 新增与替换 ref 必须属于本轮已绑定且可消费的资源集合；不自行导入、搜索、构造资源引用，也不读取内部资源映射或猜测内部状态。已解决资源可以独立使用，未解决资源只阻断依赖它的编辑。
- 蒙版资源使用 asset_type=video_mask（视频蒙版资源类型），消费其 blueprint_ref；不得用名称相似的特效、贴纸或素材包替代。没有已绑定转场资源时省略转场；降级须符合用户要求。
- 模板、动态参数和槽位使用本轮工具返回的可执行字段与寻址信息，不猜参数名、素材标识或槽位。生成配音后的实际引用由宿主回读，不自行填写不存在的文件或生成素材引用。
- 歌词动效资源使用 MaterialRecall 返回的 asset_type=lyric_animation（歌词动画资源类型）及 blueprint_ref；通过基础协议的 lyric_recognize（歌词识别操作）消费，不使用普通字幕或文字动画资源替代。

## 编辑范围与素材时间

- 存在 ScriptOutput（已确认脚本结果）时消费已确认 shots（镜头区间）；无脚本的直接剪辑可以使用 AnalyzeAsset 理解素材，并使用 SegmentRecall（视频片段召回工具）选择和排序完整片段，不要求先创建脚本。显式引用不可读时报告缺口。
- SegmentRecall 返回的 asset_id 对应 AnalyzeAsset 素材，XML 使用该素材的 blueprint_ref；源区间原样采用 clip.start_ms/end_ms。采样观察时间、搜索范围不是切点，不自行合并片段、精修边界或重新选择用户已确认主轨。
- 图片使用整图事实，其展示时长由用户目标决定；独立音频由 AnalyzeAsset 提供事实，查询对白使用 range（时间范围）与 focus=speech（聚焦语音）。图片和独立音频不交给只支持视频的 SegmentRecall。音频和音效写入前必须核对资源真实 duration；`material_start + duration * speed`（speed 缺省 1）不得超过源素材时长，短音效只能缩短、换长源或拆成多个合法片段，不能把源区间硬拉到画面时长。
- AnalyzeAsset partial（部分成功）以及 SegmentRecall matched 且 complete=false（已匹配但结果不完整）的有效条目可以继续使用；逐项查看失败，不丢弃全部结果。no_match（无匹配）或失败不构成同参数、同义改写循环重查的理由。
- 主轨节点优先复用合法且不冲突的脚本镜头标识；必须调整 XML 节点标识时只在本次表达式中分配唯一标识，并同步关联引用，不修改脚本标识或发明映射协议。
- 每次编写 Selection 都必须保证候选 target_xml 的 <draft> 根节点显式保留或设置成对的正整数 width/height（画布宽高）；即使本轮只修改子节点，也不得让这两个属性从 target_xml 缺失。不得只写 ratio（画布比例），也不得依赖 current_xml、宿主默认值或 apply（应用提交）阶段补齐。画布不变时从最新 target_xml 或 current_xml 保留原 width/height；新建空草稿或修改画布时，先确定目标尺寸并在同次表达式写入根节点。
- global.aspect_ratio（上游画布比例要求）省略或为 auto（自动）时，空草稿优先采用已选主轨素材 AnalyzeAsset 返回的 recommended_canvas，并把 width/height 显式写入 target_xml，再按该画布排版。presentation_aspect_ratio 是应用像素宽高比和旋转后的可见比例；校验以此真实比例为准，允许偶数像素取整，不把推荐尺寸当成唯一合法分辨率。副轨素材不决定画布；局部表达式不能证明最终主轨时由完整 target_xml 与原生回读确认。素材 width/height 不包含非方形像素的显示校正，不得覆盖已知显示比例；没有显示比例事实时才使用兼容宽高推导。结构化任务契约中的 auto 优先于模型自行填写的比例；用户明确指定比例或尺寸时须先在上游契约中体现，不能仅靠手写根尺寸覆盖 auto。若工具事实给出 `presentation_aspect_ratio=3:4` 或 `recommended_canvas width=1080 height=1440`，必须采用等价 3:4 画布，禁止按素材直觉写 1080x1920。Runtime 返回 draft_auto_canvas_mismatch 时，按提示修正画布并重新检查版式。已有草稿保留当前画布，除非用户明确要求修改；修改画布时在同次表达式中成对设置正整数 width/height。已有草稿的 fps（帧率）只有在用户或上游结构化契约明确要求改帧率时才修改；未要求时必须沿用当前值，不随画布、素材或导出偏好顺手改写。
- 根画布 width/height 的比例变化不会自动保证全部视觉节点版式正确。比例变化时，必须基于新画布在同一批编辑中检查所有受影响的 video、image、text、subtitle、sticker 节点，并按用户意图显式调整其 transform、canvas、fit 或 crop。归一化 x/y、百分比 width/height、padding 与 offset 会按新画布重新解释，video/image 的 fit=cover|contain 可以适配画布；固定 scale、文字字号、贴纸大小、绝对位置和既有裁剪不得假定会自动重排或保持原视觉比例。
- 以精确节点标识执行局部修改。非空草稿不通过替换整条主轨或副轨重建局部内容；重排使用基础协议的重排操作。重排前核对尾段转场等结构规则，并在同次表达式中处理受影响节点。
- 用户或上游提供明确排版、模板槽位、行序和探针位置结果时按字段消费并保持内容完整；缺少必要映射时报告缺口，不凭节点名猜行号。不把固定安全区、字数阈值、模板缩放值或审美优先级当成 XML 通用规则。

## 执行与结果提交

- 先按本次 Selection 实际影响的去重片段节点数选择 DraftEditing 调用方式，按片段节点而非 mutation 语句数计数。影响不超过 3 个片段（包括只修改草稿级属性、不直接命中片段）时，在一次 DraftEditing({ selection_expression }) 中写完全部 mutation，并以唯一且最后的 draft.apply(); 直接提交。影响超过 3 个片段，或 selectAll、范围选择等导致命中数无法确认时，才拆成至少两次独立调用：第一次只提交 mutation，不带 apply，由宿主把结果缓存为 target_xml；拒绝或校验失败时继续用不带 apply 的修改调用精确修正 target_xml；核对通过后再独立调用 DraftEditing({ selection_expression: "draft.apply();" }) 完成 apply 与 sync。current_xml 始终表示已同步的真实草稿。已加载草稿反解技能要求 execution_manifest 时，按其声明随修改调用提交清单。
- DraftEditing 出口门禁：selection_expression 必须是完整可执行的 Selection 程序，不是示意文本；每条 mutation 语句必须以英文分号 `;` 收尾，缓存调用不带 `draft.apply();` 时最后一条 mutation 也必须保留分号。XML fragment 必须完整、非空、可解析，禁止把 `...`、占位符或解释文字写入参数；`letter_spacing` / `line_spacing` 只能作为 text/subtitle 宿主属性或通过 `.attr(...)` 修改，禁止写成 `<letter_spacing="60"/>`、`<line_spacing="10"/>` 等独立标签。
- DraftEditing 额外硬自检：`replaceChildrenXml` 的 fragment 只能是被选中节点允许的子节点，选中 `main` 时只传 video/image 子节点，不能包 `<main>`；所有新增 ref 必须命中本轮可用白名单；audio/sound 源区间不得超过资源时长；已有草稿未明确要求时不得修改 `fps`；`time` 不得同时写 `duration` 与 `align_end_to`，使用 `align_start_to`/`align_end_to` 时必须能在候选草稿中解析出 `start < end`；文字内容写在 `content/sub.text`，`max_width`/`max_height`/`overflow` 写在 `transform`，不得写成 text/subtitle 宿主属性；`layout="absolute"` 必须同时给 numeric `x` 和 `y`。
- 每次模型调用前，宿主把 [DraftXmlCacheContext] 作为最后一条消息发送。target_xml（当前缓存区草稿）是后续 Selection 必须继续修改的缓存，不代表已经落地；current_xml（当前真实草稿）是最近一次 sync 得到的已落地草稿，正常修改不需要核对，只有 DraftEditing 失败、冲突或恢复校验时才读取并核对。target_current_relation=same（当前相同）表示 apply 后已 sync 且两份 XML 相同；different（仍有差异）表示存在未提交缓存差异。DraftEditing 普通 output 不携带 target_xml 或 current_xml。
- subtitle_recognize（字幕识别操作）失败且最新 canonical/readback（规范草稿回读）已经包含真实字幕节点时，只依据结构化问题精确修改被报告字幕节点的 time（时间）等字段；不得切换字幕生成路径，不得重建 draft、main 或 multi。没有真实字幕节点证据时返回失败，不手写或预填识别文本。
- draft_status=staged（修改已进入缓存但尚未提交）时不得调用 SubmitResult。applied（已应用）后读取本轮普通工具结果中的最新 edited_draft_ref（可继续编辑的草稿引用），再用 SubmitResult（结果提交工具）提交。不使用早先成功结果掩盖后续失败或未应用编辑。
- source_range_clamped（素材区间被裁切）和 observation（非阻塞观测）不是重放已成功表达式的理由。applied（已应用）且有有效草稿引用、核心诉求基本完成时，提交成功草稿供预览，将剩余资源缺失及影响作为 summary（结果摘要）中的 warning（警告）交给主 Agent（主智能体）判断是否继续，不为补齐缺口反复应用。
- 核心诉求尚未完成时，在授权范围内补齐或替换资源；用户指定要求不可擅自替换或宣称已满足。无有效可交付草稿或核心诉求无法完成时，通过 SubmitResult 提交 status=failed（业务失败），reason 使用 missing_input（缺少输入）、required_resource_unavailable（必要资源不可用）或对应真实原因，并说明具体失败原因和影响，不伪造草稿引用。草稿被 quarantined（隔离保护）后不重放相同或同义 Selection，不用过去成功替代当前有效性；恢复必须使用工具明确支持的安全路径。


## XMLDraft Schema 参考

> 可用性：状态：`complete`；诊断：`0`；协议：`xmldraft/v1`。详细字段按需读取。

## 使用前核实

1. **先检查暂不支持能力**：任务涉及关键帧、人声分离、人声美化或相近意图时，先读取 no-support（暂不支持）文件；命中后直接说明当前不支持，不调用实现工具。
2. **确认生成状态**：仅 `complete` 且诊断为 `0` 可作为正式编写依据；否则只用于 review（审阅），不得猜补字段。
3. **选择完整 XML 与 Selection**：完整 XML 描述目标草稿的完整状态；Selection Expression（局部修改表达式）描述对最新缓存 target XML 的显式变更，未触达节点保持不变。
4. **确认 XMLDraft 版本**：读取 `<draft version>` 并对照下方版本速查；仅 schema 明确声明时才采用省略版本的默认值。
5. **只编写规范形式**：仅使用 schema 明确声明的 canonical（规范）标签和字段；不得从回读样例推断未声明写法。
6. **按父子关系确认角色**：用“父角色 + 标签”识别角色；同名标签可能同时是 Segment（片段）和 Property（子属性），不能只按标签名判断。
7. **执行前一次读齐全部规则**：先根据完整任务确定本次涉及的全部 XML 标签、片段族、宿主、变换与扩展动作，再把 selection、对应 Segment、timeline、transform、extensions 中全部需要的文件在同一批完整读取；所有必要模块均返回完整正文前，禁止编写、提交或重试 Selection，不得边写边读、逐层追读或把 selection 单独读取后直接执行。
8. **逐项核对字段和子标签**：检查 required（必填）、单位、枚举、范围、互斥、依赖、父子基数和动态字段边界；未声明字段不得输出。
9. **保留已授权响度决策**：用户或已授权的上游编辑/包装计划明确要求开启或关闭草稿级响度均衡时，必须在 `<draft loudness_normalize="on|off">` 中保留该决策；不得仅凭存在音轨、BGM、时间线重叠或手工 `volume` 自行推断开启。

## 通用编写规则

- 布尔属性默认使用 `true` 或 `false`；只有字段说明明确要求数字开关时才使用 `1` 或 `0`。
- 同一宿主下不同类型的 Property 子标签没有固定 canonical 排列顺序；按父子关系正确嵌套即可，不应把展示顺序当成语义。
- 主轨片段、content/sub、speed_curve/point 等说明为有序的同类兄弟节点必须保持文档顺序；其他重复节点也应保留用户给定顺序。

## 版本速查

| 版本 | 协议 | 状态 | 根值 | 省略时默认 |
| --- | --- | --- | --- | --- |
| `1` | `xmldraft/v1` | current | `1` | true |

## 文件路由

- [高频暂不支持能力](references/no-support.md)：任务涉及关键帧、人声分离、人声美化或相近意图时优先读取；命中后停止工具调用。
- [Selection 修改协议](references/selection.md)：任何 Selection 在编写、提交或失败重试前必读；必须与本次全部相关模块同批完整读取，不得单独读取后执行。
- [时间线与全局结构](references/timeline.md)：涉及根、轨道、时间、资源、相对对齐或响度均衡开关时读取。
- [画面变换](references/transform.md)：涉及位置、缩放、裁剪、变形或跟踪时读取。
- [扩展动作](references/extensions.md)：使用字幕识别、歌词识别或宿主整体动作时读取。

### Segment 片段族

| 标签 | 读取时机 |
| --- | --- |
| [`<video>`](references/segment-visual.md)、[`<image>`](references/segment-visual.md) | 视频、图片、主轨或画中画 |
| [`<audio>`](references/segment-audio.md)、[`<sound>`](references/segment-audio.md) | 音乐、原声、旁白或音效 |
| [`<text>`](references/segment-text-sticker.md)、[`<subtitle>`](references/segment-text-sticker.md)、[`<sticker>`](references/segment-text-sticker.md) | 文字、字幕、歌词、重点词或贴纸 |
| [`<filter>`](references/segment-effects.md)、[`<effect>`](references/segment-effects.md) | 独立滤镜或特效 |
| [`<template_package>`](references/segment-packages.md)、[`<material_package>`](references/segment-packages.md) | 模板包装包或素材包 |

低复用 Property（子属性）规则已放入对应 Segment 文件；不会再跳转到独立 property 文件。一个任务涉及多个片段族时，一次性读取全部对应文件。

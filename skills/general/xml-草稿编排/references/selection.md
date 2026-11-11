# XMLDraft Selection 修改协议

> 读取时机：执行前置条件——本轮首次编写或提交 Selection 前，失败重试引入新能力或宿主时同样适用；必须先按完整任务一次确定所需 XML 模块，并在同一批完整读取本文件与全部相关 Segment、timeline、transform、extensions 规则。所有必要模块的完整正文均已读取并逐项核对后才可执行；不得只读本文件、边写边补读、用 DraftEditing 报错探测规则，或在缺少模块时提交或重试。

## 提交边界

- 宿主执行：`target_draft.xml` 是持续累积修改的待应用目标，通过 patch 或 selection 更新；Selection 在临时副本执行，共用 patch 候选校验规则后原子写入。不得直接覆盖 current_draft.xml 或 id_map.json。`--preview` 仅返回候选 XML、基础版本和包含资源映射的 candidate_revision，不写工作区，也不执行程序中的 apply()。提交可用 `--candidate-revision` 校验预演的候选及资源契约未变。
- 版本保护：`--base-revision` 可选；传入时必须与本次 target XML revision 一致，版本不匹配在任何 target 写入前失败。
- 结果边界：patch 和 selection 是并列目标修改协议。Selection 实际影响不超过 3 个去重片段时可在同一次表达式末尾执行 `draft.apply();`；超过 3 个片段或命中数无法确认时，使用 selection（保存）→读取 target/修正→独立 apply（落轨）。缓存成功不代表真实草稿已经修改。
- 表达式完整性：`selection_expression` 必须是完整可执行的 Selection 程序，不是片段、示意文本或解释。每条 mutation 语句必须以英文分号 `;` 结束；只保存 target 缓存、不带 `draft.apply();` 时，最后一条 mutation 也必须保留末尾分号。禁止提交停在 `)`、反引号、引号或 XML fragment 后面的未收尾表达式。

## Selector

支持：`tag`, `#id`, `>`, `A B (descendant)`, `A, B (group)`, `[attr=value]`, `[attr*=value]`, `[attr^=value]`, `[attr$=value]`, `:first-of-type`, `:last-of-type`, `:nth-of-type(n)`, `:has(selector)`。

- `draft.select()` 必须恰好命中一个节点；入口契约为 `exactly_one`。
- `draft.selectAll()` 必须至少命中一个节点；入口契约为 `one_or_more`。
- 稳定定位：selector 的节点 ID 与属性条件必须逐字来自最新 `DraftXmlCacheContext` 的 target/current XML；已有节点优先按稳定 XML `id` 定位，不得根据运行时 UUID、素材标题、数组位置、素材顺序或预期时间猜测身份。收到 `selector matched no nodes` 后只按最新上下文修正，不尝试同义 selector。
- 每条语句必须以且仅以一个选择入口开始（最终的 `draft.apply()` 提交语句除外）：`draft.select("完整 selector")` 或 `draft.selectAll("完整 selector")`；入口之后只能链接 Mutation（修改操作），不能再次调用 `select` 或 `selectAll`。
- DraftEditing 不是读取或探测工具；除已有 staged target 时单独提交 `draft.apply();` 外，每条 `select`/`selectAll` 语句必须包含至少一个 Mutation，禁止用 select-only 或无 mutation 的 apply 获取草稿状态。
- 每条 Selection 语句都必须用英文分号 `;` 结束；多条语句之间也必须用英文分号分隔。换行只用于排版，不是语句分隔。不要用空格、换行或中文分号 `；` 代替，否则解析器会报 `expected a chained mutation or ';'`。
- `selectAll` 只是在语句开头选择多个节点的入口，不是可链接的 Mutation。修改另一个目标时，必须另起一条语句，并再次从完整 selector 开始。
- 正确：`draft.select("#title > content > sub").attr("text", "新标题"); draft.selectAll("text").attr("letter_spacing", "60"); draft.apply();`
- 错误：`draft.select("draft").selectAll("text").attr("letter_spacing", "60"); draft.apply();`
- 错误：`draft.select("main").replaceChildrenXml("<video id=\"v1\"/>")`
- 正确：`draft.select("main").replaceChildrenXml("<video id=\"v1\"/>");`
- 报错 `unsupported mutation method: selectAll` 表示 `selectAll` 被放在入口后的链中，不是 `selectAll` 整体不受支持；将完整 selector 放入另一条从 `draft.selectAll(...)` 开始的语句，不要原样重试。

## Mutation 与参数

| 方法 | 参数数 | 参数类型 |
| --- | ---: | --- |
| `attr` | 2 | `attribute_name`, `dom_value` |
| `removeAttr` | 1 | `attribute_name` |
| `text` | 1 | `dom_value` |
| `appendXml` | 1 | `xml_fragment` |
| `prependXml` | 1 | `xml_fragment` |
| `beforeXml` | 1 | `xml_fragment` |
| `afterXml` | 1 | `xml_fragment` |
| `replaceWithXml` | 1 | `xml_fragment` |
| `replaceChildrenXml` | 1 | `xml_fragment` |
| `appendXmlFile` | 1 | `workspace_path` |
| `replaceWithXmlFile` | 1 | `workspace_path` |
| `replaceChildrenXmlFile` | 1 | `workspace_path` |
| `reorderChildrenById` | 1 | `id_list` |
| `remove` | 0 | — |
| `empty` | 0 | — |

参数值语义：

- `attribute_name`：representation=xml_attribute_name
- `dom_value`：representation=decoded_dom_string; entity_rule=literal_characters
- `xml_fragment`：representation=serialized_xml_fragment; entity_rule=escape_reserved_characters
- `workspace_path`：representation=workspace_relative_or_absolute_path
- `id_list`：representation=comma_separated_direct_child_ids
- `resource_ref`：必须逐字来自本轮 AnalyzeAsset、MaterialRecall 或当前草稿中仍保留的真实引用；禁止按素材数量、自然顺序、资源标题或样例自行发明 `videoN`、`imageN`、`soundN`、`musicN`、`filterN`、`effectN`、`fontN` 等编号。
- 字符串字面量：`double_quoted`, `single_quoted`, `backtick_raw_no_interpolation`。
- 显式变更：未触达节点保持不变；删除节点或属性必须显式使用 `remove()` 或 `removeAttr()`，不能靠省略表达删除。

## Fragment 与事务

- fragment：新增或完整替换复杂子树时使用 workspace 内的 XML fragment；fragment 必须完整、非空、可解析，并符合 XMLDraft 父子关系、ID 唯一、ref 可解析和裸毫秒时间规则，且路径不得逃逸 workspace。禁止传空字符串、`...`、placeholder、解释文字或未闭合 XML。禁止把 `letter_spacing` / `line_spacing` 写成 `<letter_spacing="60"/>`、`<line_spacing="10"/>` 等 `<name=...>` 非法标签；它们只能作为 text/subtitle 宿主属性，或通过 `.attr(...)` 修改。
- `replaceChildrenXml` 的参数是“新子节点列表”，不是被选中节点本身；`draft.select("main").replaceChildrenXml(...)` 只能传 `<video>`/`<image>` 子节点，禁止传 `<main>...</main>`；`draft.select("multi").replaceChildrenXml(...)` 只能传 multi 的合法子节点，禁止传 `<multi>...</multi>`。
- 事务：每轮 Selection 生成完整内存候选，语法或阻断错误不写 target；只有 protocol_validation.advisory_allowlist 明确列出的协议诊断可作为建议警告继续，其余协议诊断全部阻断。不超过 3 个去重片段时可在同一次表达式提交；超过 3 个片段或命中数无法确认时只保存候选、不附带 apply，确认全部修改完成后单独 apply，应用失败保留 target。
- 提交：canonical 形式为 `draft.apply();`，必须是最后一条语句且可省略（省略时只修改 target，不执行 apply）且只能出现一次；参数数为 `0`。
- 多轮修改：成功后读取最新 target 和返回的 canonical_revision，再局部修改；失败只修正本批，不重放已成功批次。apply 部分失败或 applied_with_sync_gap 时先 sync --current-only 更新观察状态并保留 target，不用完整 sync 覆盖未完成修改。
- 恢复收敛：收到 `move postcondition failed: target start not changed` 或 `Partial draft persisted` 后，只基于最新回读对明确失败节点做一次最小修正；不得反复修改同一节点的 `time.start` 或同义时间字段。若目标 start 已等价或原生拒绝移动，改修可生效的 `duration`/锚点或停止并报告，不继续 Read 分片与 apply 循环。

## 时间联动

- 依赖闭包：修改主轨顺序、主轨片段、duration、speed、start 或任一 align_* 字段时，必须从完整 canonical 建立端点反向依赖闭包，在合并候选上检查引用、循环、范围与正时长。
- `time` 属性组合必须先按场景二选一：固定区间使用 `start` 或 `align_start_to` 加 `duration`；锚定区间使用 `align_start_to` 加 `align_end_to`，不得再写 `duration`。同一 `<time>` 内禁止同时出现 `duration` 与 `align_end_to`。
- 使用 `align_start_to` 与 `align_end_to` 时，必须基于最新 canonical/readback 端点和 offset 计算出正向区间 `start < end`；端点循环、结束不晚于开始、或大负 offset 把区间推成反向时，先改用合法锚点/固定时长或 sync 后重算，不提交试错。
- 主轨联动：在已有主轨开头插入 video/image 且用户意图是保持既有副轨与原主轨内容的相对关系时，Selection 中只写主轨结构变更，依赖 apply 的主轨联动；不得再对这些既有副轨片段的 `time.start` 增加相同偏移。主轨联动 apply 成功后，在同一 workspace 编写后续 Selection 前必须先完成完整 sync，以联动后的最新 readback 同时刷新 current/target；只刷新 current 或沿用旧 target 会产生反向时间差异。只有用户明确要求改变相对位置时，才基于最新 readback 计算剩余差值并修改 start；不得使用素材声明的原始时长预估帧对齐后的联动量。

## 字段语义路由

- 时间字段必须遵循对应字段的时间单位规则；不得根据示例值或相邻字段推断单位。

| 语义 | 宿主 | XML 路径 | 属性 | 值规则 |
| --- | --- | --- | --- | --- |
| copy | text, subtitle | content → sub | text | — |
| timeline | video, image, audio, sound, text, subtitle, sticker, filter, effect, material_package, template_package | time | start, duration, material_start | interval maps to start=start,duration=end-start |
| playback_speed | video, audio, sound | time | speed | 仅适用于支持变速的音视频片段；文字、字幕、贴纸禁止 time.speed，即使值为 1 |
| transform | video, image, text, subtitle, sticker | transform | layout, x, y, scale, rotation, fit, crop, crop_position, crop_rotation, max_width, max_height, overflow | rotation:counterclockwise=negative |
| transition | video, image | transition | ref, duration | duration=attribute;no-time-child |
| volume | video, audio, sound | (宿主) | volume | — |

## 禁止与限制

- 不得生成旧 DOM CRUD patch、执行 JavaScript、访问网络或任意文件系统，也不得调用 allowlist 之外的方法。
- 字段归属、值域和父子关系以对应 Segment 与 Property 文件为准，不在本文件重复字段表。
- 限制：`expression_bytes`=1048576；`selector_bytes`=8192；`selector_groups`=64；`fragment_bytes`=4194304；`fragment_nodes`=100000；`fragment_depth`=256；`has_predicates_per_selector`=8；`statements`=1000；`mutations_per_statement`=100。

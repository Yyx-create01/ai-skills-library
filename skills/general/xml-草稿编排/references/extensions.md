# XMLDraft 扩展动作

> 读取时机：需要整体执行并在 apply（应用）阶段展开的字幕识别、歌词识别或宿主动作时读取。

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `extension_action:lyric_recognize` — `<lyric_recognize>`
独立歌词识别操作节点；识别范围优先由父标签自动推导，可选应用歌词动画。
- 父角色：`element:draft`, `segment:video`, `segment:audio`, `element:multi`
### 编写规则
- 只接受 id、target、animation_ref。id 必填且在草稿中唯一；每个草稿最多一个 lyric_recognize，歌词动画作用范围为整个草稿。
- 父标签决定识别范围：draft 表示整草稿歌词识别，不填写 target；video 或 audio 表示只识别该父媒体片段，从父节点 id 自动推导目标，同样不填写 target。按目标源媒体识别，不受 volume=0 或轨道静音影响，也不修改播放音量。新 XML 优先使用 draft 或媒体父标签，不显式选择 mode。
- 指令与目标状态未改变时不重复执行。
- animation_ref 必须绑定 Materials 中的 lyric_animation 资源。歌词识别和歌词动画不支持双语、字体、颜色、字号、阴影、排列或显式 mode 参数；填写这些参数必须在规划阶段报错，不静默忽略。
- 同步保留 lyric_recognize 标签及其原有字段和父子层级，不转换成 subtitle_recognize。
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `animation_ref` | 单语歌词识别结果使用的动画资源引用；歌词识别当前不支持双语。 | resource_ref |
| `id` | XML 节点在当前草稿中的唯一标识。 | id |
| `target` | 识别操作的目标片段 ID：subtitle_recognize 支持 video/audio/sound；lyric_recognize 支持 video/audio。 | id_ref |

## `extension_action:subtitle_recognize` — `<subtitle_recognize>`
普通字幕识别操作节点，支持单语、双语和自动关键词；识别范围优先由父标签自动推导，再同步真实字幕。歌词识别使用独立 lyric_recognize 标签。
- 父角色：`element:draft`, `segment:video`, `segment:audio`, `segment:sound`, `element:multi`
### 编写规则
- subtitle_template_ref 可选，必须引用 Materials 中已绑定的 subtitle_template。执行前准备模板，识别后仅给本次生成的字幕应用；无此参数保持原行为。
- 首版模板限单个 subtitle_recognize，且不与双语或显式字体、字号、颜色、阴影组合；不支持组合在识别前报错。模板只改变样式，保留正文和时间。
- 模板失败保留已识别字幕并报告失败阶段；失败后先 sync/读取真实草稿并保留已生成字幕，再以同一 workspace、识别 id 和相同识别输入重试或更换模板，不重新识别；不重放会删除真实字幕的旧完整 XML。执行状态不确定、草稿身份改变或已记录字幕缺失时停止并要求核实，不自动重跑 ASR；
- id 必填，在草稿中唯一且不得与时间线片段 ID 冲突；同一识别宿主最多声明一个 subtitle_recognize。
- 父标签决定识别范围：draft 表示整草稿识别，不填写 target；video、audio 或 sound 表示只识别该父片段，从父节点 id 自动推导目标，同样不填写 target。按目标源媒体识别，不受 volume=0 或轨道静音影响，也不修改播放音量。
- 新 XML 优先使用 draft 或媒体父标签，不再显式选择 mode。
- language 省略为 Auto；translate_language_code 省略只写原文，填写有效目标语言时请求双语字幕。原文失败或数量为 0 时操作失败；译文请求、写回失败或数量不一致时保留原文并返回 warning，不得静默降级或用 text 补齐。
- keywords 是显式 opt-in（主动开启）能力：省略或写 false 时不执行关键词检测，也不应因短剧、口播、醒目或大字号等语义自行开启。仅当 query 明确要求划重点时，keywords=true 才会在字幕识别全部成功后额外执行一次 draft algo subtitle-keywords 自动划重点；该命令是草稿级作用域，因此同一草稿最多一个 subtitle_recognize 可开启。需要精确控制词语、颜色或加粗时仍在回读后的真实 subtitle 内写显式 keyword。
- keyword_size 与 keyword_scale 只控制自动划重点文字的字号，不改变关键词集合；keywords=true 且两者均省略时默认 keyword_scale=1.0，使划重点文字保持普通字幕字号。首次执行顺序为字幕识别、关键词检测、关键词样式更新。两者同时提供时不报错，keyword_size 优先，忽略 keyword_scale 并输出 warning；规范化同步只保留生效的 keyword_size。只修改或移除这两个字段时不得重新执行字幕识别或关键词检测；移除后恢复默认倍率 1.0。
- 带 keyword_size 或 keyword_scale 的 subtitle_recognize 在成功同步后保留为可继续编辑的声明；未带关键词样式的旧节点仍按一次性识别操作消费。
- color、size、text_bold 设置公共颜色、字号和粗体，translation_color、translation_size 覆盖译文。省略字段继承现有值，译文未覆盖时继承公共设置。order=source_top 为原文在上，translation_top 为译文在上；省略保持原有排列。order 和所有 translation_ 样式只允许双语，单语填写必须规划阶段报错并禁止执行。
- 不接受 recognize_type、animation_ref 或 mode；歌词识别与歌词动画使用独立 lyric_recognize，恢复原有歌词处理方式。
- font_ref 与 translation_font_ref 指向 Materials 中可下载的平台 font 资源；公共字体作用于原文和译文，译文可单独覆盖。字体解析失败必须在识别前报错，禁止静默回退到默认字体。字体名如“中黑体”须先通过 Materials 绑定为真实字体资源引用。
- 粗体按能力版本处理：当前能力接受 `text_bold` 时，识别节点直接写 `text_bold="1"` 并让识别写回应用粗体；若当前能力拒绝 `text_bold`，不得重跑 ASR，识别成功并回读真实 `<subtitle>` 后，再通过 `<sub text_bold="1">` 补齐粗体。描边仍不属于 `subtitle_recognize`，也走回读后的 `<sub text_outline_color="#000000" text_outline_width="15">` 后修改路径。
- text_shadow 及 text_shadow_color/alpha/smoothing/distance/angle 设置公共阴影；translation_shadow 及 translation_shadow_color/alpha/smoothing/distance/angle 覆盖译文。颜色为 #RRGGBB，不透明度、模糊度、距离使用 0–100 的裸滑杆值，角度为 -180–180。设置阴影细节时自动开启阴影，显式 false/0 优先关闭；省略的细节沿用现值。所有 translation_ 样式仅双语可用，歌词识别不支持字体或阴影参数。
- 字体、粗体和阴影在识别写回时应用到本次结果，先确定字体字号再测量双语上下布局；不修改已有的其他文字或字幕。
- `multi` 仅用于兼容旧 XML：其直接子标签 `subtitle_recognize` 必须填写 `target`，且 `target` 必须指向最终 XML 中的 `video`、`audio` 或 `sound`；禁止生成 `multi` 下不带 `target` 的 `subtitle_recognize`。新 XML 必须使用 `draft` 或媒体父标签并省略 `target`，不再显式选择 `mode`。
- 宿主选择示例（以 `subtitle_recognize` 为例）：
- 推荐的整草稿识别：`<draft><subtitle_recognize id="subrec1"/></draft>`。
- 推荐的单媒体识别：`<video id="v1" ref="video1"><subtitle_recognize id="subrec1"/></video>`；目标由父节点 `v1` 自动推导。
- 仅兼容旧 XML：`<multi><subtitle_recognize id="subrec1" target="v1"/></multi>`；`v1` 必须实际解析为 `video`、`audio` 或 `sound` 片段。
- 禁止：`<multi><subtitle_recognize id="subrec1"/></multi>`。它没有可推导的源媒体，会在 DraftEditing 阶段直接失败。
- 提交前做一次宿主/目标静态检查：扩展动作位于 `multi` 时检查 `target` 非空且可解析；位于 draft 或媒体父节点时检查不要冗余写 `target`。这一步必须在构造 Selection 后、调用 DraftEditing 前完成，不用失败调用探测规则。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `clear_previous` | 运行识别前是否清理该类型的既有识别结果。 | boolean | — | — | true |
| `color` | 本次普通字幕的公共字体颜色，格式 #RRGGBB；双语同时作用于原文和译文，译文可单独覆盖。省略保持现有颜色。 | color | — | — | — |
| `font_ref` | 本次普通字幕使用的字体资源引用，必须对应 Materials 中可下载的平台 font 资源；识别前下载解析，不接受字体名称或未知引用。 | resource_ref | — | — | — |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — | — |
| `keyword_scale` | 自动划重点文字相对普通字幕字号的正数倍率；1 保持相同字号，1.3 表示放大到 1.3 倍。 | number | multiplier | range: minimum_exclusive=0 | 1.0 |
| `keyword_size` | 自动划重点文字的绝对字号，沿用 sub size 的剪映字号正数口径，不是像素；只更新关键词样式，不触发字幕识别或关键词检测。 | number | — | range: minimum_exclusive=0 | — |
| `keywords` | 是否在普通字幕识别成功后自动运行草稿级智能关键词划重点。keyword_size 和 keyword_scale 仅设置自动划重点字号；精确关键词样式仍使用 subtitle 下的 keyword。 | boolean | — | — | false |
| `language` | 识别使用的 BCP-47 语言标签或 Auto 自动检测。 | string | — | — | Auto |
| `order` | 双语字幕上下排列策略，仅普通双语字幕支持；省略保持原排列。 | enum | — | enum: source_top, translation_top | — |
| `size` | 本次普通字幕的公共字号，沿用 sub size 的正数口径，不带单位；未明确时控制在 8–12：竖屏/方屏参考 8–10、横屏参考 9–12；不要默认写 14；译文可单独覆盖，省略保持现有字号。不是像素，不随画布分辨率放大，双语还须检查两行总高度。 | number | — | range: minimum_exclusive=0 | — |
| `subtitle_template_ref` | 可选的已绑定字幕模板引用；只应用到本次识别生成的字幕，省略保持原行为。 | resource_ref | — | — | — |
| `target` | 识别操作的目标片段 ID：subtitle_recognize 支持 video/audio/sound；lyric_recognize 支持 video/audio。 | id_ref | — | — | — |
| `text_bold` | 本次识别生成普通字幕的粗体开关；1/true 开启，0/false 关闭。 | boolean | — | — | — |
| `text_shadow` | 整段文字阴影开关。 | boolean | — | — | — |
| `text_shadow_alpha` | 整段文字阴影不透明度的百分制滑杆值；0 透明、30 表示 30%、100 不透明。30% 写 30，不套用 text_alpha 的 0.3 写法。 | number | — | range: maximum=100; minimum=0 | — |
| `text_shadow_angle` | 整段文字阴影方向角度。 | number | degree | range: maximum=180; minimum=-180 | — |
| `text_shadow_color` | 整段文字阴影颜色。 | color | — | — | — |
| `text_shadow_distance` | 整段文字阴影距离滑杆值；用户给距离 10 时写 10，不视为像素或画布百分比。值增大会让阴影离字形更远；未要求调整且已有阴影时沿用现有值。 | number | — | range: maximum=100; minimum=0 | — |
| `text_shadow_smoothing` | 整段文字阴影模糊滑杆值；用户给模糊 30 时写 30。0 边缘较锐，30 比 10 更模糊；不使用底层 0 至约 0.1667 的引擎数值。未要求修改时省略。 | number | — | range: maximum=100; minimum=0 | — |
| `translate_language_code` | 普通字幕双语识别的目标语言代码；仅 recognize_type=subtitle 可用，省略时只生成原文。译文失败或数量不一致只返回 warning 并保留原文；lyrics 使用时在规划阶段报错。 | string | — | — | — |
| `translation_color` | 译文字体颜色，格式 #RRGGBB，仅普通双语字幕支持，省略时继承 color 或原有颜色。 | color | — | — | — |
| `translation_font_ref` | 译文字体资源引用，仅双语普通字幕可用；必须绑定 Materials 中的可下载平台 font 资源，省略继承公共字体。 | resource_ref | — | — | — |
| `translation_shadow` | 译文覆盖：整段文字阴影开关。 仅普通双语字幕支持；省略时继承公共样式。 | boolean | — | — | — |
| `translation_shadow_alpha` | 译文覆盖：整段文字阴影不透明度的百分制滑杆值；0 透明、30 表示 30%、100 不透明。30% 写 30，不套用 text_alpha 的 0.3 写法。 仅普通双语字幕支持；省略时继承公共样式。 | number | — | range: maximum=100; minimum=0 | — |
| `translation_shadow_angle` | 译文覆盖：整段文字阴影方向角度。 仅普通双语字幕支持；省略时继承公共样式。 | number | degree | range: maximum=180; minimum=-180 | — |
| `translation_shadow_color` | 译文覆盖：整段文字阴影颜色。 仅普通双语字幕支持；省略时继承公共样式。 | color | — | — | — |
| `translation_shadow_distance` | 译文覆盖：整段文字阴影距离滑杆值；用户给距离 10 时写 10，不视为像素或画布百分比。值增大会让阴影离字形更远；未要求调整且已有阴影时沿用现有值。 仅普通双语字幕支持；省略时继承公共样式。 | number | — | range: maximum=100; minimum=0 | — |
| `translation_shadow_smoothing` | 译文覆盖：整段文字阴影模糊滑杆值；用户给模糊 30 时写 30。0 边缘较锐，30 比 10 更模糊；不使用底层 0 至约 0.1667 的引擎数值。未要求修改时省略。 仅普通双语字幕支持；省略时继承公共样式。 | number | — | range: maximum=100; minimum=0 | — |
| `translation_size` | 译文字号，仅普通双语字幕支持，省略时继承 size 或原有字号；沿用 sub size 数值口径。 例如公共 size="10"、translation_size="9" 表示译文比原文略小，不是 9 像素；无需区别大小时省略覆盖。 | number | — | range: minimum_exclusive=0 | — |

## 执行语义

- extension_action（扩展动作）不是最终时间线片段，而是对整体操作意图的占位声明。
- 先完成普通时间线修改，再执行识别；不能在当前表达式中预先引用识别结果。
- `draft.apply()` 由宿主按目标最终状态执行该声明；成功后回读为真实字幕、歌词或普通时间线节点。
- 当前表达式不能预先引用尚未生成的结果 ID；后续修改必须以最新普通工具返回的真实节点为准。

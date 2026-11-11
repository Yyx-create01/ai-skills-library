# XMLDraft 文字与贴纸片段

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `property:animation` — `<animation>`
视频、图片、文字、字幕或贴纸的显式动画引用。
- 父角色：`segment:video`, `segment:image`, `segment:text`, `segment:subtitle`, `segment:sticker`
### 编写规则
- animation_type 只接受 in, out, loop, group, caption；不得写 combo。 text/subtitle 的独立动画设置只支持 in/out/loop；caption/group 只可原样保留已有模板的回读动画，不可独立新增或修改时序。
- duration 和 start 使用裸毫秒；slot_index 仅用于包含 template 的 text 或 subtitle，不带 template 的宿主禁止使用。
- ease/easing 当前会被 Blueprint 忽略，新 XML 不得用它承诺缓动效果。
### 属性与场景
场景：`standard`（普通片段上的资源动画）；`template_text_slot`（带 template 的文字或字幕片段上的槽位动画）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 适用场景 |
| --- | --- | --- | --- | --- | --- |
| `animation_type` | 动画作用阶段或字幕动画类型。 | enum | — | enum: in, out, loop, group, caption | 全部 |
| `duration` | 动画自身的持续时长，使用非负裸毫秒。 300 为 0.3 秒的较快动作，1000 为 1 秒，3000 为 3 秒的较长动作；结合宿主可见时长选择，不把示例当固定默认值。 | number | ms | range: minimum=0 | 全部 |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — | 全部 |
| `slot_index` | 从 0 开始的模板文字槽位序号；仅 speech 或 animation 的明确槽位覆盖使用。 | integer | — | range: minimum=0 | `template_text_slot` |
| `start` | 动画相对宿主片段可见起点的开始偏移，使用非负裸毫秒。 | number | ms | range: minimum=0 | 全部 |

## `property:content` — `<content>`
文字或字幕内容容器，按顺序承载一个或多个 sub。
- 父角色：`segment:text`, `segment:subtitle`
### 编写规则
- 文案内容只能写入 `content` 下的 `sub.text`，或通过 Selection 修改 `text#id content sub` / `subtitle#id content sub` 的 `text` 属性；禁止把 `content` 当作 `<text>` 或 `<subtitle>` 宿主属性输出或修改。
### 属性
无。

子标签：`sub`。

## `property:keyword` — `<keyword>`
字幕重点词声明，按最终字幕原文和出现次数定位局部强调。
- 父角色：`segment:subtitle`
### 属性
| 名称 | 说明 | 类型 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `bold` | 字幕 keyword 的加粗开关，新 XML 只使用 `true` 或 `false`； | boolean | — | — |
| `color` | sub 和 keyword 的 canonical 文字颜色；新 XML 的 sub 优先使用 `color`，同一 sub 不与 `text_color` 同时输出；只接受 `#RRGGBB`。 | color | — | — |
| `occurrence` | 相同字幕原文重复出现时选取的第几次，从 1 开始。 | integer | range: minimum=1 | 1 |
| `text` | 文字内容或用于匹配字幕重点词的原文。 | string | — | — |

## `property:speech` — `<speech>`
文字转语音配置，引用已绑定音色并可指定语速和模板槽位。
- 父角色：`segment:text`
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — |
| `slot_index` | 从 0 开始的模板文字槽位序号；仅 speech 或 animation 的明确槽位覆盖使用。 | integer | range: minimum=0 |
| `speed` | 视频、音频、音效或语音的速度倍率：0.5 为半速、1 为原速、2 为两倍速；写 1.25 表示 1.25 倍，不写 125。 time.speed 仅用于支持变速的音视频片段；text/subtitle/sticker 的 time 禁止填写 speed，即使值为 1。speech.speed 是生成配音的语速，按 speech 规则使用。 | number | range: minimum_exclusive=0 |

## `property:sub` — `<sub>`
一段文字内容或模板输入槽位，承载文案和局部富文本样式。
- 父角色：`property:content`
### 编写规则
- 新 XML 的 sub 文字颜色只使用 color；
- range_start 和 range_end 使用半开区间，必须落在当前文字内并满足 range_start < range_end。
- 当宿主 `<text>` 或 `<subtitle>` 包含 `<template>` 时，使用 `addressing="index"`（按序号寻址）：每个 `<sub>` 按文档顺序映射到从 0 开始的同序号槽位，不按默认文案、标题、语义、展示行数或 `source_slot_id`（来源槽位标识）匹配；`<sub>` 不写 `slot_index`。一个 `<sub>` 内的换行不会新增槽位。
- 文字模板槽位没有有效目标文案时使用素材中的 `slot.default`（槽位默认文案）：省略整个 `<content>` 时全部槽位回退默认文案；只提供前 K 个 `<sub>` 时，后续槽位回退各自默认文案；`<sub text="">` 也使当前槽位回退默认文案。若 default 本身为空，回退结果仍为空。
- 槽位匹配是连续的位置映射，省略前面的 `<sub>` 会使后续文案前移。只覆盖较后槽位时，为前面的槽位输出 `<sub text=""></sub>` 空占位；例如三槽模板只覆盖槽位 1，应依次输出一个空 `<sub>` 和槽位 1 的新文案，槽位 0 与未提供的槽位 2 均使用默认文案。
- 模板槽位容量以对应资源的 `metadata.text_template_slot_count`（文字模板槽位数量）或 Materials XML（素材描述 XML）的 `<slots count>` 为准，空默认文案仍计入容量。新 XML 不得输出超过容量的 `<sub>`；超出时执行层只保留前 N 个槽位的文案与样式并返回 `text_template.slot_overflow`（文字模板槽位溢出）warning（警告）。
- 模板槽位的 `font_ref`、`size`、`color`、`text_alpha`、描边、粗体、斜体和下划线可在不同 `<sub>` 上独立设置；字间距、行间距、对齐、排列、阴影、弯曲和文字发光属于宿主级属性，不能通过不同 `<sub>` 分槽设置。
- 以下字号预算仅用于不含 template 的普通 text/subtitle；用户明确字号优先，其次沿用目标片段或同草稿中可读文字的字号。模板输入槽位未要求改字号时省略 size，模板整体尺寸由宿主 transform 控制。
- 字号按画布方向和宽高比例选择，不随画布像素数同比放大：1080×1920 与 720×1280 使用同一竖屏预算。竖屏或方屏标题 12–14、字幕和短角标 8–10；横屏标题 14–16、字幕 9–12。
- 数值尺度举例（同字体、同文案、同排版且未做外框缩放）：size="10" 可作常规字幕起点；size="16" 可作横屏普通标题起点；size="32" 的字号是 16 的两倍，属于明显大字；size="160" 是 16 的十倍，极易遮挡主体和超出画面，不能当作 160 像素的常规标题。实际外框还受字体、字数和换行影响，必须检查成片。
- 用户未要求大字、全屏文字或强视觉字卡时，竖屏和方屏不超过 18、横屏不超过 20；这些是设计预算而非协议上限。不要默认选 6 或更小字号，也不要照抄 24、48、64 等示例大字号。用户明确要求超大字仍可设置，并核实完整可见性。
- 普通文字用 sub.size 调整字形大小，不新增 transform.scale 代替字号。默认标题可用 justify-self="center" align-self="end" padding-bottom="16%"；字幕底部留距可选 12% 或 16%。不要同时补四边 padding 来表达安全区，因为同轴双侧 padding 会派生尺寸并改变文字显示大小。
- 普通文字上下左右至少各留画布 5% 的可见安全余量；这是完整文字外框的检查标准，不是必须输出四边 padding。长文案先按自然短语换行，再减小字号或调整位置；不能仅凭中心点在画内就判定安全。
### 属性
| 名称 | 说明 | 类型 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `color` | sub 和 keyword 的 canonical 文字颜色；新 XML 的 sub 优先使用 `color`，同一 sub 不与 `text_color` 同时输出；只接受 `#RRGGBB`。 | color | — | — |
| `font_ref` | 字体资源引用的规范字段；可作为 text 或 subtitle 宿主的整段默认字体，也可作为 sub、模板 slot 或 style 的局部字体；值必须是已绑定字体资源 ID，不能写未绑定的字体名称。 | resource_ref | — | — |
| `range_end` | 局部富文本半开区间的结束字符索引。 | integer | range: minimum=0 | — |
| `range_start` | 局部富文本半开区间的起始字符索引。 | integer | range: minimum=0 | — |
| `size` | 文字字号，使用剪映字号数值，不是像素或画布百分比；普通横屏标题通常取 14–16，字幕取 9–12。具体预算与模板边界见本节编写规则。 | number | range: minimum_exclusive=0 | — |
| `text` | 文字内容或用于匹配字幕重点词的原文。 | string | — | — |
| `text_alpha` | 文字不透明度，0 完全透明、0.5 半透明、1 完全不透明；50% 写 0.5，与 text_shadow_alpha 的百分制滑杆不同。 | number | range: maximum=1; minimum=0 | 1 |
| `text_bold` | 局部文字粗体开关；1 开启、0 关闭。 | boolean | — | — |
| `text_bold_italic` | 同时开启局部文字粗体和斜体。 | boolean | — | — |
| `text_italic` | 局部文字斜体开关；1 开启、0 关闭。 | boolean | — | — |
| `text_outline_color` | 文字描边颜色。 | color | — | — |
| `text_outline_width` | 文字描边宽度滑杆值，可选，必须为非负数。可选联动建议：需要明确描边外观时，可同时设置 text_outline_color（描边颜色）与 text_outline_width（描边宽度），分别指定颜色和粗细；二者不是必须同时填写的组合。 数值是面板滑杆而非像素；用户给 25 点就写 25，未要求描边时省略，不把示例 20 或 25 当默认值。 | number | range: minimum=0 | — |
| `text_underline` | 局部文字下划线开关；与文字弯曲互斥。 | boolean | — | — |

## `property:template` — `<template>`
文字或字幕的模板资源引用；当前不支持用空 ref 移除模板。
- 父角色：`segment:text`, `segment:subtitle`
### 编写规则
- 已有 text/subtitle 的 template ref 不支持原地替换；只改文案时保留 template 并修改 content/sub，更换模板时以全局唯一新 ID 整体替换宿主 text/subtitle 节点，同时保留用户未要求修改的时间和布局。
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref |

## `segment:sticker` — `<sticker>`
贴纸片段，必须放入 multi，可设置布局、跟踪和四角变形。
- 父角色：`element:multi`
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref |

子标签：`animation`, `time`, `tracking`, `transform`。

## `segment:subtitle` — `<subtitle>`
真实字幕片段；可用直接子节点 keyword 声明重点词。
- 父角色：`element:multi`
### 编写规则
- 整段默认字体与 text 相同，直接写在宿主：`<subtitle font_ref="font1">`。font_ref 必须引用本轮已绑定的 font 资源；某个 sub 需要不同字体时才在该 sub 上写 font_ref 覆盖。
- `letter_spacing` 与 `line_spacing` 是 subtitle 宿主属性，新增或替换时写成 `<subtitle letter_spacing="60" line_spacing="10">`，局部修改时使用 `draft.selectAll("subtitle").attr("letter_spacing", "60");` 或 `draft.selectAll("subtitle").attr("line_spacing", "10");`。禁止写成独立子标签 `<letter_spacing="60"/>` 或 `<line_spacing="10"/>`。
- `content` 不是 subtitle 宿主属性；`max_width`、`max_height`、`overflow` 不是 subtitle 宿主属性，必须写在 `<transform>` 子标签或通过 `draft.select("subtitle#id transform").attr(...)` 修改。

- 阴影参数使用面板滑杆数值；设置距离、角度或首次启用阴影时同时承接 text_shadow_distance（距离）与 text_shadow_angle（角度），未指定的一侧沿用现值，缺少现值时分别参考 8 和 -45。不要仅因开启阴影就补写未要求修改的透明度或模糊度。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 |
| --- | --- | --- | --- | --- |
| `font_ref` | 字体资源引用的规范字段；可作为 text 或 subtitle 宿主的整段默认字体，也可作为 sub、模板 slot 或 style 的局部字体；值必须是已绑定字体资源 ID，不能写未绑定的字体名称。 | resource_ref | — | — |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `letter_spacing` | 整段文字的字间距滑杆值，写在 text 或 subtitle 宿主上；用户说字间距 10 就写 10，不折算成 0.1 或像素。未要求修改时省略，改后检查文字总宽度。 | number | — | — |
| `line_spacing` | 整段文字的行间距滑杆值，写在 text 或 subtitle 宿主上；用户说行间距 10 就写 10，不折算成 0.1 或像素。未要求修改时省略，改后检查多行文字总高度。 | number | — | — |
| `text_alignment` | 整段文字对齐方式，可选；text_typesetting=horizontal 时横排仅使用 left、center、right；text_typesetting=vertical 时竖排仅使用 top、center、bottom。可选联动建议：需要同时指定排列方向和对齐效果时，可配合 text_typesetting（文字排列方向）设置，并按对应方向选择合法对齐值。 | enum | — | enum: left, center, right, top, bottom |
| `text_curve_angle` | 整段文字弯曲或弧形排版角度。 | number | degree | — |
| `text_glow_color` | 整段文字发光颜色；仅在同一 subtitle 宿主已有有效 text_glow_ref 时使用，不能单独启用发光。 | color | — | requires: text_glow_ref |
| `text_glow_range` | 整段文字发光扩散范围的百分制滑杆值；20 比 50 更收敛、80 扩散更广，写 50 不写底层 0.5。仅在同一 subtitle 宿主已有有效 text_glow_ref 时使用，未要求调范围时省略。 | number | — | requires: text_glow_ref |
| `text_glow_ref` | MaterialRecall 以 asset_type=text_glow 绑定后返回的真实 blueprint_ref；新增发光时必填。 | resource_ref | — | — |
| `text_glow_strength` | 整段文字发光强度的百分制滑杆值；20 较弱、50 中档、80 较强，50% 写 50，不写 0.5。仅在同一 subtitle 宿主已有有效 text_glow_ref 时使用，未要求调强度时省略。 | number | — | requires: text_glow_ref |
| `text_shadow` | 整段文字阴影开关。 | boolean | — | — |
| `text_shadow_alpha` | 整段文字阴影不透明度的百分制滑杆值；0 透明、30 表示 30%、100 不透明。30% 写 30，不套用 text_alpha 的 0.3 写法。 | number | — | — |
| `text_shadow_angle` | 整段文字阴影方向角度。 | number | degree | — |
| `text_shadow_color` | 整段文字阴影颜色。 | color | — | — |
| `text_shadow_distance` | 整段文字阴影距离滑杆值；用户给距离 10 时写 10，不视为像素或画布百分比。值增大会让阴影离字形更远；未要求调整且已有阴影时沿用现有值。 | number | — | — |
| `text_shadow_smoothing` | 整段文字阴影模糊滑杆值；用户给模糊 30 时写 30。0 边缘较锐，30 比 10 更模糊；不使用底层 0 至约 0.1667 的引擎数值。未要求修改时省略。 | number | — | — |
| `text_typesetting` | 整段文字排列方向，支持 horizontal 或 vertical。 | enum | — | enum: horizontal, vertical |

子标签：`animation`, `content`, `keyword`, `template`, `time`, `transform`。

## `segment:text` — `<text>`
纯标题、说明文案或手动 caption 文字片段，必须放入 multi。
- 父角色：`element:multi`
### 编写规则
- 整段默认字体直接写在宿主：`<text font_ref="font1">`。font_ref 必须引用本轮已绑定的 font 资源；某个 sub 需要不同字体时才在该 sub 上写 font_ref 覆盖。
- `letter_spacing` 与 `line_spacing` 是 text 宿主属性，新增或替换时写成 `<text letter_spacing="60" line_spacing="10">`，局部修改时使用 `draft.selectAll("text").attr("letter_spacing", "60");` 或 `draft.selectAll("text").attr("line_spacing", "10");`。禁止写成独立子标签 `<letter_spacing="60"/>` 或 `<line_spacing="10"/>`。
- `content` 不是 text 宿主属性；`max_width`、`max_height`、`overflow` 不是 text 宿主属性，必须写在 `<transform>` 子标签或通过 `draft.select("text#id transform").attr(...)` 修改。

- 阴影参数使用面板滑杆数值；设置距离、角度或首次启用阴影时同时承接 text_shadow_distance（距离）与 text_shadow_angle（角度），未指定的一侧沿用现值，缺少现值时分别参考 8 和 -45。不要仅因开启阴影就补写未要求修改的透明度或模糊度。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 |
| --- | --- | --- | --- | --- |
| `font_ref` | 字体资源引用的规范字段；可作为 text 或 subtitle 宿主的整段默认字体，也可作为 sub、模板 slot 或 style 的局部字体；值必须是已绑定字体资源 ID，不能写未绑定的字体名称。 | resource_ref | — | — |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `letter_spacing` | 整段文字的字间距滑杆值，写在 text 或 subtitle 宿主上；用户说字间距 10 就写 10，不折算成 0.1 或像素。未要求修改时省略，改后检查文字总宽度。 | number | — | — |
| `line_spacing` | 整段文字的行间距滑杆值，写在 text 或 subtitle 宿主上；用户说行间距 10 就写 10，不折算成 0.1 或像素。未要求修改时省略，改后检查多行文字总高度。 | number | — | — |
| `text_alignment` | 整段文字对齐方式，可选；text_typesetting=horizontal 时横排仅使用 left、center、right；text_typesetting=vertical 时竖排仅使用 top、center、bottom。可选联动建议：需要同时指定排列方向和对齐效果时，可配合 text_typesetting（文字排列方向）设置，并按对应方向选择合法对齐值。 | enum | — | enum: left, center, right, top, bottom |
| `text_curve_angle` | 整段文字弯曲或弧形排版角度。 | number | degree | — |
| `text_glow_color` | 整段文字发光颜色；仅在同一 text 宿主已有有效 text_glow_ref 时使用，不能单独启用发光。 | color | — | requires: text_glow_ref |
| `text_glow_range` | 整段文字发光扩散范围的百分制滑杆值；20 比 50 更收敛、80 扩散更广，写 50 不写底层 0.5。仅在同一 text 宿主已有有效 text_glow_ref 时使用，未要求调范围时省略。 | number | — | requires: text_glow_ref |
| `text_glow_ref` | MaterialRecall 以 asset_type=text_glow 绑定后返回的真实 blueprint_ref；新增发光时必填。 | resource_ref | — | — |
| `text_glow_strength` | 整段文字发光强度的百分制滑杆值；20 较弱、50 中档、80 较强，50% 写 50，不写 0.5。仅在同一 text 宿主已有有效 text_glow_ref 时使用，未要求调强度时省略。 | number | — | requires: text_glow_ref |
| `text_shadow` | 整段文字阴影开关。 | boolean | — | — |
| `text_shadow_alpha` | 整段文字阴影不透明度的百分制滑杆值；0 透明、30 表示 30%、100 不透明。30% 写 30，不套用 text_alpha 的 0.3 写法。 | number | — | — |
| `text_shadow_angle` | 整段文字阴影方向角度。 | number | degree | — |
| `text_shadow_color` | 整段文字阴影颜色。 | color | — | — |
| `text_shadow_distance` | 整段文字阴影距离滑杆值；用户给距离 10 时写 10，不视为像素或画布百分比。值增大会让阴影离字形更远；未要求调整且已有阴影时沿用现有值。 | number | — | — |
| `text_shadow_smoothing` | 整段文字阴影模糊滑杆值；用户给模糊 30 时写 30。0 边缘较锐，30 比 10 更模糊；不使用底层 0 至约 0.1667 的引擎数值。未要求修改时省略。 | number | — | — |
| `text_typesetting` | 整段文字排列方向，支持 horizontal 或 vertical。 | enum | — | enum: horizontal, vertical |

子标签：`animation`, `content`, `speech`, `template`, `time`, `tracking`, `transform`。

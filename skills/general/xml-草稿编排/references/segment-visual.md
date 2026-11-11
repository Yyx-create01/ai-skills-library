# XMLDraft 视觉片段

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `element:brush` — `<brush>`
自定义抠像画笔笔划，使用动作、覆盖类型和点序列描述交互输入。
- 父角色：`property:matting`
### 编写规则
- brush 仅用于 matting mode=custom。
- coverage=stroke 可写 size；coverage=region 由多边形自动求尺寸，禁止写 size。
- action 只接受 select 或 erase，precision 只接受 fast 或 precise。
- 源素材采样时刻换算为 at=(source_time-material_start)/speed；不得把源素材绝对时间直接写入 at，也不得截断或钳制越界时间、点坐标。
### 属性、子标签与场景
场景：`stroke`（带百分比画笔尺寸的笔划选择）；`region`（由点集围成区域，不显式设置画笔尺寸）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 | 适用场景 |
| --- | --- | --- | --- | --- | --- | --- |
| `action` | 自定义抠像画笔动作，select 保留区域，erase 擦除区域。 | enum | — | enum: select, erase | — | 全部 |
| `at` | 视频中相对当前片段可见起点的局部时间，必须满足 0 ≤ at &lt; duration；不是源素材绝对时间。支持裸毫秒、us/ms/s/min 或相对片段时长的百分比。图片可省略，执行时固定为源时间 0。 | string | — | — | — | 全部 |
| `coverage` | 自定义抠像画笔的覆盖类型，stroke 表示轨迹，region 表示闭合区域。 | enum | — | enum: stroke, region | — | 全部 |
| `precision` | 自定义抠像画笔的处理精度，fast 优先速度，precise 优先边缘精度。 | enum | — | enum: fast, precise | — | 全部 |
| `size` | stroke（笔划覆盖）的画笔直径占源素材宽度的百分比，范围 0.1% 至 25%；省略时为 2%，region（区域覆盖）禁止填写。 尺度参照：0.1% 很细、2% 为默认笔划、20% 已覆盖源素材宽度的五分之一；这里的 size 必须带百分号，不能套用文字 size="16" 的字号口径。 | string | percent | range: maximum=25; minimum=0.1 | 2% | `stroke` |
| `point` | 自定义抠像画笔采样点，按笔划顺序提供。规则：coverage=stroke（笔划覆盖）按采样顺序提供点；coverage=region（区域覆盖）按多边形边界顺序提供至少三个不同顶点，不重复闭合点，不自交且面积非零。 | 子标签 | — | 1..unbounded; coverage=region 时为 3..unbounded | — | 全部 |
| `point.value` | 控制点的数值字段；使用 x/y 点对时不额外推断 value，不承接美颜、美体或音量单位。 | number | — | — | — | 全部 |
| `point.x` | 源素材横向归一化坐标；0 为左边，1 为右边，以未裁剪、未变换的源素材为基准。 | number | normalized_coordinate（源素材归一化坐标） | 必填; range: maximum=1; minimum=0 | — | 全部 |
| `point.y` | 源素材纵向归一化坐标；0 为上边，1 为下边，左上角为 (0,0)，右下角为 (1,1)。 | number | normalized_coordinate（源素材归一化坐标） | 必填; range: maximum=1; minimum=0 | — | 全部 |

## `property:alpha` — `<alpha>`
视频或图片片段透明度配置，使用 value 属性表示不透明度，例如 <alpha value="0.8"/>。
- 父角色：`segment:video`, `segment:image`
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `value` | 片段不透明度，使用 0 至 1 裸数；0 为完全透明，1 为完全不透明，不使用百分号。 50% 不透明度写 value="0.5"，不写 50。 | number | 必填; range: maximum=1; minimum=0 |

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

## `property:body_reshape` — `<body_reshape>`
视频或图片的智能美体配置，不使用 category。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- `body_reshape` 必须包含 ref, value, face_mode，禁止写 category；value 范围为 0 至 100。
- `face_mode` 只接受 `multi` 或 `single`；single 必须同时写非空 face_id，multi 不写 face_id。
### 属性与场景
场景：`single_face`（对一张指定人脸应用美体能力）。
| 名称 | 说明 | 类型 | 约束 | 适用场景 |
| --- | --- | --- | --- | --- |
| `face_id` | face_mode=single 时智能美颜或美体所针对的非空人脸 ID。 | id_ref | — | `single_face` |
| `face_mode` | 智能美颜或美体的人脸选择模式。 | enum | enum: multi, single | `single_face` |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | `single_face` |
| `value` | 当前美体能力的百分制强度。 | number | range: maximum=100; minimum=0 | `single_face` |

## `property:canvas` — `<canvas>`
视频或图片的画布背景；blur 表示模糊背景，none 表示清除。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- type=blur 时可写 0 至 1 的 blur；type=none 时不写 blur。
- 画布背景不需要资源 ref；canvas 与同一视频或图片的 transform fit/crop（前景适配与裁剪）相互独立，允许同时存在。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `blur` | 画布背景模糊强度使用 0 至 1 裸数；四档参照为 0.0625（轻微）、0.375（中等）、0.75（强）、1（最强）。不要套用滤镜 intensity 的百分制写成 75；未指定时运行时默认为 0.75。 | number | range: maximum=1; minimum=0 |
| `type` | 画布背景模式，blur 开启模糊，none 清除背景。 | enum | enum: blur, none |

## `property:effect` — `<effect>`
跟随单个 video 或 image 的局部视频特效；与独立 segment:effect 角色不同。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- 先读取当前 ref 对应的本轮召回资源类型：只有 type=effect 才生成 <effect>；type=filter 必须改用 <filter>。不得按展示名、搜索词或风格文案判断资源类型。
- 特效不提供通用整体强度属性。所有可调参数必须写入 slider_params（资源滑杆参数容器），参数名、值域和语义只以本轮 recall（资源召回）返回的当前 ref（资源引用）声明为准。
- 召回没有声明所需参数时省略该赋值并说明缺口；未要求调整的滑杆保留资源默认值。
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref |

子标签：`slider_params`。

## `property:face_beauty` — `<face_beauty>`
视频或图片的智能美颜配置，category 限定皮肤、脸型、五官或妆容。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- face_beauty 必须包含 category, ref, value, face_mode；value 范围为 0 至 100。
- `face_mode` 只接受 `multi` 或 `single`；single 必须同时写非空 face_id，multi 不写 face_id。
### 属性与场景
场景：`single_face`（对一张指定人脸应用美颜能力）。
| 名称 | 说明 | 类型 | 约束 | 适用场景 |
| --- | --- | --- | --- | --- |
| `category` | 智能美颜能力分类，仅接受 skin、shape、feature 或 makeup。 | enum | enum: skin, shape, feature, makeup | `single_face` |
| `face_id` | face_mode=single 时智能美颜或美体所针对的非空人脸 ID。 | id_ref | — | `single_face` |
| `face_mode` | 智能美颜或美体的人脸选择模式。 | enum | enum: multi, single | `single_face` |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | `single_face` |
| `value` | 当前美颜能力的百分制强度。 | number | range: maximum=100; minimum=0 | `single_face` |

## `property:fade` — `<fade>`
视频原声、音频或音效的淡入淡出配置。
- 父角色：`segment:video`, `segment:audio`, `segment:sound`
### 编写规则
- 挂在 video 下时作用于视频片段的原声；挂在 audio 或 sound 下时作用于对应独立声音片段。
- in/out 是无单位后缀的非负毫秒时长，分别作用于宿主片段开头和结尾，不表达画面转场。
- 局部修改时保留未被要求修改的方向；移除淡入淡出使用 Selection（局部修改表达式）删除对应 fade 节点。
- 淡入淡出举例：in="500" out="1000" 表示开头半秒淡入、结尾一秒淡出；相同 1 秒淡出在 3 秒短音效中占三分之一、在 10 秒音乐中占十分之一，按宿主时长调整，不把毫秒值当音量百分比。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 |
| --- | --- | --- | --- | --- |
| `in` | 声音淡入持续时长，裸毫秒；0 不做淡入、500 为半秒、1000 为一秒。 | number | ms | range: minimum=0 |
| `out` | 声音淡出持续时长，裸毫秒；0 不做淡出、500 为半秒、1000 为一秒。 | number | ms | range: minimum=0 |

## `property:filter` — `<filter>`
跟随单个 video 或 image 的局部滤镜；与独立 segment:filter 角色不同。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- 先读取当前 ref 对应的本轮召回资源类型：只有 type=filter 才生成 <filter> 并可使用 intensity；type=effect 必须改用 <effect> 和资源声明的 slider_params。不得按展示名、搜索词或风格文案判断资源类型。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `intensity` | 滤镜的整体强度，使用 0 至 100 的用户面板百分值。70% 强度写 70，不写 0.7 或 70%。此属性只用于 filter（滤镜）；effect（特效）只使用当前资源召回声明的滑杆参数。 | number | range: maximum=100; minimum=0 |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — |

子标签：`slider_params`。

## `property:mask` — `<mask>`
视频或图片的蒙版几何和资源配置。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- `mask` 使用 `ref` 引用已绑定 video_mask 素材且语义须匹配 shape；不得写 mask_ref、运行时 UUID 或裸 resource_id。
- shape 只接受 rectangle, circle, heart, pentagram, line, mirror, custom, contour, text, heterosexual；几何字段直接平铺，不嵌套 config。
- width/height 相对画布宽高，center_x/center_y 相对画布中心，0,0 才是居中；像素换算：w=width*canvas_width，h=height*canvas_height，cx=canvas_width/2+center_x*canvas_width/2，cy=canvas_height/2-center_y*canvas_height/2。
- feather 0 至 0.05 近硬边，0.06 至 0.12 常规融合，0.13 至 0.2 明显柔化，0.21 至 0.3 强融合；无明确弥散或溶解意图不超过 0.3，小蒙版更保守。
- circle 需满足 width*canvas_width=height*canvas_height 才是像素等径正圆；16:9 可写 width="0.28125" height="0.5"。line 表示分割线两侧的半平面，不是窄条；round_corner 只用于 rectangle。
- 没有明确几何要求时按意图给初值：rectangle width/height 0.6、center 0、feather 0.05 至 0.1；圆形按画布比例换算；柔和 line center 0、rotation -20 至 -35、feather 0.1 至 0.2；custom、contour、text 不猜参数。
- 只输出必要字段；涉及 feather、invert、shape 或大幅尺寸变化时检查代表帧。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `center_x` | 蒙版中心横向偏移；0 居中，正右负左，±1 对应画布左右边缘。 | number | normalized_scalar | range: maximum=1; minimum=-1 | — |
| `center_y` | 蒙版中心纵向偏移；0 居中，正上负下，±1 对应画布上下边缘。 | number | normalized_scalar | range: maximum=1; minimum=-1 | — |
| `feather` | 蒙版羽化强度，0 至 1 裸数；0 为硬边，常规融合 0.05 至 0.12，禁止套用 matting 的 0 至 100 或 0 至 1000 量纲。 | number | normalized_scalar | range: maximum=1; minimum=0 | — |
| `height` | 蒙版高度占画布高度的比例，0 至 1 裸数；0.6 表示 60%。 | number | normalized_scalar | range: maximum=1; minimum=0 | — |
| `invert` | 是否反选蒙版保留区域；false 保留内部，true 保留外部。 | boolean | — | — | false |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — | — |
| `rotation` | 蒙版旋转角度，顺时针为正、逆时针为负，使用角度裸数。 | number | degree | — | 0 |
| `round_corner` | 矩形蒙版圆角强度，0 至 1 裸数，只用于 rectangle。 | number | normalized_scalar | range: maximum=1; minimum=0 | — |
| `shape` | 蒙版的几何形状。 | enum | — | enum: rectangle, circle, heart, pentagram, line, mirror, custom, contour, text, heterosexual | — |
| `width` | 蒙版宽度占画布宽度的比例，0 至 1 裸数；0.6 表示 60%。 | number | normalized_scalar | range: maximum=1; minimum=0 | — |

## `property:matting` — `<matting>`
视频、图片或模板媒体槽位的抠像配置。
- 父角色：`segment:video`, `segment:image`, `property:slot`
### 编写规则
- mode 只接受 `ai`, `custom`, `sam3`, `none`；模板 media slot 只接受 ai 或 none。
- sam3 必须同时写 mask_ref 和非负 segment_time，且禁止 brush；custom 必须有一条合法 brush 或已声明的扁平 custom 参数。
- 描边须写真实 stroke_ref；未指定滑杆须省略，禁止自行猜测，继承 slider_params 默认值。size/distance/texture 映射 effects_adjust_size/effects_adjust_distance/effects_adjust_texture；size 缺省 35。
- 普通素材 feather 为 0–100、expand 为 -20–20；模板槽均为 0–1000，效果仍须检查预览。
### 属性与场景
场景：`ai_with_stroke`（普通视频或图片的智能抠像与完整描边）；`custom_flat`（普通视频或图片的扁平自定义抠像输入）；`sam3`（已准备 SAM3 mask 的视频或图片抠像）；`resource_assisted`（已绑定抠像能力资源的智能抠像）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 | 适用场景 |
| --- | --- | --- | --- | --- | --- | --- |
| `brush_shape` | 扁平自定义抠像的快捷区域形状。 | enum | — | enum: rect, ellipse, circle, center, line, full | — | `custom_flat` |
| `brush_size` | 扁平自定义抠像画笔的像素大小。 | number | — | range: minimum_exclusive=0 | — | `custom_flat` |
| `brush_size_relative` | 相对于画面尺度的自定义抠像画笔厚度。 | number | — | range: minimum_exclusive=0 | — | `custom_flat` |
| `brush_type` | 扁平自定义抠像的画笔类型。 | enum | — | enum: fast, general, eraser, fasteraser | — | `custom_flat` |
| `expand` | 抠像边缘扩散；普通视频/图片范围 -20 至 20，模板槽位范围 0 至 1000。 | number | — | — | — | `ai_with_stroke` |
| `feather` | 抠像边缘羽化程度；普通视频/图片范围 0 至 100，模板槽位范围 0 至 1000。 | number | — | — | — | `ai_with_stroke` |
| `interactive_time` | 交互式蒙版输入对应的片段内时间。 | number | ms | — | — | `custom_flat` |
| `mask_ref` | SAM3 或自定义抠像所引用的已绑定 mask 资源 ID；普通 mask 标签使用 ref。 | resource_ref | — | — | — | `sam3` |
| `mode` | 抠像工作模式，视频或图片支持 ai, custom, sam3, none；模板槽仅支持 ai, none。 | enum | — | enum: ai, custom, sam3, none | — | 全部 |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — | — | `resource_assisted` |
| `reverse` | 抠像是否反向保留区域；false 保留主体。 | boolean | — | — | false | `ai_with_stroke`, `sam3` |
| `segment_time` | SAM3 种子帧相对目标片段可见起点的时间，必须是非负裸毫秒。 | number | ms | range: minimum=0 | — | `sam3` |
| `stroke_alpha` | 抠像描边透明度滑杆值。 | number | — | range: maximum=100; minimum=0 | — | `ai_with_stroke` |
| `stroke_color` | 抠像描边颜色。 | color | — | — | — | `ai_with_stroke` |
| `stroke_distance` | 描边距离；默认取 effects_adjust_distance。 | number | — | range: maximum=100; minimum=0 | — | `ai_with_stroke` |
| `stroke_ref` | 真实已绑定的 matting_stroke 描边素材 ID。 | resource_ref | — | — | — | `ai_with_stroke` |
| `stroke_shadow` | 描边阴影；默认取 effects_adjust_shadow。 | number | — | range: maximum=100; minimum=0 | — | `ai_with_stroke` |
| `stroke_size` | 描边大小；默认取 effects_adjust_size，缺失时为 35。 | number | — | range: maximum=100; minimum=0 | 35 | `ai_with_stroke` |
| `stroke_texture` | 描边纹理；映射 effects_adjust_texture，默认取资源值。 | number | — | range: maximum=100; minimum=0 | — | `ai_with_stroke` |

子标签：`element:brush`。
子标签约束：`element:brush`：最多 1 个。

## `property:mix_mode` — `<mix_mode>`
副轨 video 或 image 的混合模式；主轨禁止使用。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- 只能用于 multi 中的副轨 video 或 image，主轨禁止使用。
- mode 必须使用稳定英文枚举；启用时 ref 必须引用已绑定 mix_mode 素材，mode=off 时不需要 ref。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `mode` | 稳定英文混合模式；off 表示关闭。 | enum | enum: multiply, overlay, screen, darken, lighten, soft_light, hard_light, color_burn, color_dodge, linear_burn, difference, color_filter, off |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — |

## `property:slider_params` — `<slider_params>`
滤镜或特效参数容器；属性名和值域来自当前资源已验证的参数声明。
- 父角色：`segment:filter`, `segment:effect`, `property:filter`, `property:effect`
- 动态字段来源：当前 ref 在本轮 recall 结果或 resource_map.json 中的 metadata.slider_params 声明。
- 动态字段边界：只接受资源元数据已声明且值域已验证的参数；先确认宿主 ref 的资源 type，再从该 ref 的 slider_params 逐项取 key（参数键）、description（参数语义）和值域。key 必须逐字复制，数值必须处于声明的值域内。参数名、值域或语义缺失时不得推断或赋值；
### 编写规则
- 先把用户要求拆成独立参数语义，再与当前资源 metadata.slider_params 的 key 和 description 逐项匹配；只输出语义明确且唯一匹配的参数。未匹配的数值不得塞给任意滑杆，应省略该赋值并说明资源没有对应声明。
- 正例：当前特效召回返回 key=effects_adjust_filter、值域 0–100、语义为滤镜，用户要求该滑杆为 0，则写 <effect ref="effect2"><slider_params effects_adjust_filter="0"/></effect>。effect2 必须是该次召回返回的 type=effect 资源引用。
- 反例：同一召回未返回 intensity，却因预设写着“强度 60”而写 <effect ref="effect2" intensity="60"/> 或 <slider_params intensity="60"/>，均不合法；也不能把 60 改写为 effects_adjust_filter 或猜测的其他参数。这只是未声明参数的示例，同一规则适用于任何参数名。
### 属性
无固定属性，按资源声明填写。

## `property:transition` — `<transition>`
相邻主轨片段边界上的转场，挂在边界左侧 video 或 image 内。
- 父角色：`segment:video`, `segment:image`
### 编写规则
- `<transition>` 只能挂在存在后继主轨 video/image 的边界左侧片段内；最后一个或唯一一个 main-track 片段后面没有相邻片段，禁止包含 `<transition>`。批量给主轨片段加转场时必须先确认主轨顺序，只给非尾段添加；需要结尾淡出时改用宿主片段的 `fade` 或 `animation`，不要用 transition。
- 普通转场可从 300–800 毫秒起调：300 较快、800 较缓；1000 是 1 秒，对短镜头会明显拖慢切换。按用户意图和相邻片段时长选择，不纳入主轨总时长。
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 |
| --- | --- | --- | --- | --- |
| `duration` | 转场自身持续时长，不参与主轨片段时间线累计。 | number | ms | range: minimum=0 |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — |

## `segment:image` — `<image>`
图片片段；位于 main 时是主轨，位于 multi 时是画中画。
- 父角色：`element:main`, `element:multi`
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref |

子标签：`alpha`, `animation`, `body_reshape`, `canvas`, `effect`, `face_beauty`, `filter`, `mask`, `matting`, `mix_mode`, `time`, `tracking`, `transform`, `transition`。
子标签约束：`filter`：位于 main 轨道时最多 1 个。

## `segment:video` — `<video>`
视频片段；位于 main 时是主轨，位于 multi 时是画中画。
- 父角色：`element:main`, `element:multi`
### 属性
| 名称 | 说明 | 类型 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — |
| `volume` | 视频原声音量滑杆值；0 静音、50 为原始幅度的一半、100 保持原始音量、200 为两倍幅度，范围 0–1000。30% 写裸数 30，不写 0.3 或 30%；1000 不是普通默认值，实际响度须试听。 | number | range: maximum=1000; minimum=0 | 100 |
| `z_order` | 同层片段的画面层级；数值越大越靠前。 | integer | — | — |

子标签：`extension_action:lyric_recognize`, `extension_action:subtitle_recognize`, `alpha`, `animation`, `body_reshape`, `canvas`, `effect`, `face_beauty`, `fade`, `filter`, `mask`, `matting`, `mix_mode`, `speed_curve`, `time`, `tracking`, `transform`, `transition`。
子标签约束：`extension_action:lyric_recognize`：最多 1 个；`filter`：位于 main 轨道时最多 1 个。

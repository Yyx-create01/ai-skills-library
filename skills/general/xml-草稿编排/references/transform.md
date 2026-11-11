# XMLDraft 画面变换

> 读取时机：涉及位置、缩放、裁剪、变形或跟踪时读取。

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `property:deform` — `<deform>`
transform 内的静态四角变形，仅支持 video、image 和 sticker。
- 父角色：`property:transform`
### 编写规则
- type 固定为 corner_pin，upper_left, upper_right, lower_left, lower_right 四个 x,y 数值对必须成组出现。
- deform 必须是 transform 的直接子标签，仅支持 video, image, sticker；text 和 subtitle 必须阻断。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `lower_left` | 静态 deform 左下角的 x,y 数值对。 | string | — |
| `lower_right` | 静态 deform 右下角的 x,y 数值对。 | string | — |
| `type` | 静态四角变形类型，固定为 corner_pin。 | enum | enum: corner_pin |
| `upper_left` | 静态 deform 左上角的 x,y 数值对。 | string | — |
| `upper_right` | 静态 deform 右上角的 x,y 数值对。 | string | — |

## `property:tracking` — `<tracking>`
文字、贴纸或副轨视觉片段的视频运动跟踪或平面跟踪配置。
- 父角色：`segment:video`, `segment:image`, `segment:text`, `segment:sticker`, `element:compound`
### 编写规则
- 运动跟踪与平面跟踪字段不得混用。
- motion 使用 center_x, center_y, width, height 和 target_seg_id；surface 使用四角坐标与可选 surface_name，不写运动框或 target_seg_id。
- tracking 只能作用于 text, sticker 或 multi 中的 video/image follower；主轨 video/image 不得作为 follower 自跟踪。
### 属性与场景
场景：`motion`（矩形跟踪框跟随一个不同且时间重叠的来源片段）；`surface`（平面四角跟踪与可选平面名称）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 | 适用场景 |
| --- | --- | --- | --- | --- | --- | --- |
| `center_x` | 跟踪框或蒙版中心的归一化横坐标，画布中心为 0。 | number | normalized_scalar | range: maximum=1; minimum=-1 | — | `motion` |
| `center_y` | 跟踪框或蒙版中心的归一化纵坐标，向上为正。 | number | normalized_scalar | range: maximum=1; minimum=-1 | — | `motion` |
| `height` | 运动跟踪框的归一化高度，范围大于 0 且不超过 2。 | number | normalized_scalar | range: maximum=2; minimum_exclusive=0 | — | `motion` |
| `left_down_x` | 平面跟踪或直接四角结构的左下角横坐标。 | number | normalized_scalar | — | — | `surface` |
| `left_down_y` | 平面跟踪或直接四角结构的左下角纵坐标。 | number | normalized_scalar | — | — | `surface` |
| `left_up_x` | 平面跟踪或直接四角结构的左上角横坐标。 | number | normalized_scalar | — | — | `surface` |
| `left_up_y` | 平面跟踪或直接四角结构的左上角纵坐标。 | number | normalized_scalar | — | — | `surface` |
| `right_down_x` | 平面跟踪或直接四角结构的右下角横坐标。 | number | normalized_scalar | — | — | `surface` |
| `right_down_y` | 平面跟踪或直接四角结构的右下角纵坐标。 | number | normalized_scalar | — | — | `surface` |
| `right_up_x` | 平面跟踪或直接四角结构的右上角横坐标。 | number | normalized_scalar | — | — | `surface` |
| `right_up_y` | 平面跟踪或直接四角结构的右上角纵坐标。 | number | normalized_scalar | — | — | `surface` |
| `surface_name` | 平面跟踪名称，仅在 surface 模式有效。 | string | — | — | — | `surface` |
| `target_seg_id` | 视频跟踪来源片段的 XML ID；必须与宿主不同且时间重叠。 | id_ref | — | — | — | `motion` |
| `tracker_type` | 视频跟踪类型，支持 motion 或 surface。 | enum | — | enum: motion, surface | motion | 全部 |
| `width` | 运动跟踪框的归一化宽度，范围大于 0 且不超过 2。 | number | normalized_scalar | range: maximum=2; minimum_exclusive=0 | — | `motion` |

## `property:transform` — `<transform>`
宿主视觉片段的静态布局、位置、缩放、旋转和裁剪配置。
- 父角色：`segment:video`, `segment:image`, `segment:text`, `segment:subtitle`, `segment:sticker`
### 编写规则
- 绝对布局与相对布局不得混用：absolute 只用 layout, x, y 表达位置；相对布局使用 justify-self, align-self, padding-* 和 offset_*。
- 使用 `layout="absolute"` 时必须同时提供数值型 `x` 和 `y`，并核对完整外框在画布内；缺少任一坐标时不要写 absolute，改用 justify-self/align-self/padding/offset 的相对布局。
- `fit` 与 `scale` 不得同时输出；显式 width/height 或有效同轴双侧 padding 存在时保留尺寸约束并忽略 scale。
- width, height, padding-* 与 offset_* 必须使用百分比字面量；默认相对布局不写 layout=relative。
- 位置尺度举例：右上角留边可写 justify-self="end" align-self="start" padding-right="5%" padding-top="5%"；距底部 16% 用 align-self="end" padding-bottom="16%"；中心下移 10% 用 align-self="center" offset_y="-10%"，不能用中心锚点加单侧 padding-bottom 代替。
- 普通文字使用 sub.size 控制字号，不新增 scale；安全余量应检查完整可见外框，不能机械输出四边 padding（同轴双侧会派生尺寸）。用户未指定模板整体尺寸时，可给模板文字宿主 max_width="80%" max_height="80%" overflow="scale-down"；已有同轴尺寸或双侧边距时保留该轴约束，仅补另一轴上限。80% 是兜底设计预算，仍要检查装饰及动画是否遮挡主体。
- 相对布局的 `justify-self`、`align-self`、`padding-*`、`max_width`、`max_height` 和 `overflow` 是 authoring-only（仅创作阶段生效）布局指令。apply 后，sync 按最终可观察状态归一化，可能仅回写等价的中心对齐、`offset_*`、最终 `width`/`height` 或 `scale`，不保证保留原字段。原字段缺失但最终几何等价时不是 readback gap（回读缺口）；继续编辑应以最新 sync 结果为基准，仅在用户提出新的布局要求时重新声明这些指令。
- width, max_width 不得同时出现。
- height, max_height 不得同时出现。
- padding-left, padding-right, max_width 不得同时出现。
- padding-top, padding-bottom, max_height 不得同时出现。
- max_width, max_height, overflow 仅支持宿主 segment:text, segment:subtitle。
- 同时出现overflow 时，必须提供至少一个字段：max_width, max_height。
- overflow=wrap 且 宿主 text_typesetting!=vertical 时，必须提供字段：max_width。
- overflow=wrap 且 宿主 text_typesetting=vertical 时，必须提供字段：max_height。
### 属性与场景
场景：`absolute_scale`（精确坐标、等比缩放与裁剪）；`absolute_fit`（精确坐标并按画布适配，不与 scale 混用）；`relative_box`（相对锚点、边距、偏移与宽度约束）；`relative_height`（仅用高度百分比约束包围盒）；`text_maximum`（文字或字幕双轴最大尺寸；不与精确尺寸或同轴双侧边距混用）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 | 适用场景 |
| --- | --- | --- | --- | --- | --- | --- |
| `align-self` | 相对布局纵向锚点：上、中或下。 | enum | — | enum: start, center, end | — | `relative_box`, `text_maximum` |
| `crop` | 视频或图片裁剪比例，如 1:1、16:9；也可写关闭值重置。 | string | — | — | — | `absolute_scale` |
| `crop_position` | 与 crop 配套的裁剪锚点；省略表示居中。 | enum | — | enum: left, top, right, bottom, left_top, right_top, left_bottom, right_bottom | — | `absolute_scale` |
| `crop_rotation` | 与 crop 配套的裁剪框旋转角度。 | number | degree | — | 0 | `absolute_scale` |
| `fit` | 视频或图片适配画布的方式。 | enum | — | enum: cover, contain, none, scale-down | — | `absolute_fit` |
| `height` | 最终渲染包围盒高度占画布高度的百分比；与 width 同时写时 width 优先。 例如 height="20%" 表示画布高度的五分之一；不是像素，也不是 scale 倍率。 | number | percent | range: minimum_exclusive=0 | — | `relative_height` |
| `justify-self` | 相对布局横向锚点：左、中或右。 | enum | — | enum: start, center, end | — | `relative_box`, `text_maximum` |
| `layout` | 布局模式；省略表示相对布局，absolute 表示绝对坐标布局。 | enum | — | enum: absolute, relative | — | `absolute_scale`, `absolute_fit` |
| `max_height` | 仅文字或字幕：可见高度上限，使用正百分比；与 height、上下双侧 padding 互斥。 | string | percent | range: minimum_exclusive=0 | — | `text_maximum` |
| `max_width` | 仅文字或字幕：可见宽度上限，使用正百分比；与 width、左右双侧 padding 互斥。 例如 max_width="80%" 仅限制超出画布宽度 80% 的文字，短文字不放大。 | string | percent | range: minimum_exclusive=0 | — | `text_maximum` |
| `offset_x` | 相对当前锚点的水平中心偏移，正值向右；0% 不额外偏移、10% 右移画布宽度的十分之一、-10% 左移同样距离。写百分比字面量，不写像素。 | string | percent | — | — | `relative_box` |
| `offset_y` | 相对当前锚点的垂直中心偏移，正值向上；0% 不额外偏移、10% 上移画布高度的十分之一、-10% 下移同样距离。写百分比字面量，不写像素。 | string | percent | — | — | `relative_box` |
| `overflow` | 仅文字或字幕：scale-down 在超限时等比缩小、不放大；wrap 先按文字主轴换行或换列，仍超限时再按 max_width/max_height 等比缩小。横排 wrap 必须提供 max_width，竖排必须提供 max_height。未设置 max_width/max_height 时不会触发此最大尺寸约束；已设置上限但省略 overflow 时按 scale-down 处理。可选联动建议：需要同时限制文字宽高时，可组合 max_width（宽度上限）、max_height（高度上限）与 overflow（溢出处理方式）；上限由目标布局决定，不规定固定比例。 | enum | — | enum: scale-down, wrap | scale-down | `text_maximum` |
| `padding-bottom` | 相对布局底部边距，必须使用百分比。 | string | percent | — | — | `relative_box` |
| `padding-left` | 相对布局左侧边距，必须使用百分比。 | string | percent | — | — | `relative_box` |
| `padding-right` | 相对布局右侧边距，必须使用百分比。 | string | percent | — | — | `relative_box` |
| `padding-top` | 相对布局顶部边距，必须使用百分比。 | string | percent | — | — | `relative_box` |
| `rotation` | 逆时针为负、顺时针为正的角度：0 不旋转，-10 为逆时针 10 度，10 为顺时针 10 度，90 为四分之一圈；使用角度裸数，不写弧度或百分比。 | number | degree | — | 0 | `absolute_scale`, `relative_box` |
| `scale` | 视觉对象的等比缩放倍率；相同对象下 0.5 为基准宽高的一半、1 保持基准大小、2 为两倍宽高。0.5 不保证占画布 50%；需要画布占比时使用支持该语义的 width/height。普通文字字号使用 sub.size。 | number | — | range: minimum_exclusive=0 | 1 | `absolute_scale`, `text_maximum` |
| `width` | 最终渲染包围盒宽度占画布宽度的百分比。 例如 width="30%" 表示可见宽度占画布 30%，width="80%" 会拉到 80%，也可能放大原本较小的对象；只需上限时使用 max_width。 | number | percent | range: minimum_exclusive=0 | — | `relative_box` |
| `x` | 绝对布局的归一化横坐标；0 为画布中心、-1 为左边界、1 为右边界，0.5 为从中心向右移动画布宽度的四分之一。不是像素，必须配合 layout="absolute"；中心坐标合法不代表整个对象仍在画内。 | number | — | — | — | `absolute_scale`, `absolute_fit` |
| `y` | 绝对布局的归一化纵坐标；0 为画布中心、1 为上边界、-1 为下边界，-0.5 为从中心向下移动画布高度的四分之一。不是像素，必须配合 layout="absolute"。 | number | — | — | — | `absolute_scale`, `absolute_fit` |

子标签：`deform`。

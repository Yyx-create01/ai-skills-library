# XMLDraft 包类片段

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

## `property:slot` — `<slot>`
模板包槽位替换，按 source_slot_id 寻址媒体、音频、文字或贴纸输入。
- 父角色：`segment:template_package`
### 编写规则
- kind=media、audio 或 sticker 时使用 ref 引用已绑定素材，不写文字样式字段；kind=text 时写 content 及所需文字样式，不写 ref。
- promote_to_slot=true 仅用于显式要求把模板原始槽位素材晋升为可替换素材时；可单独保留原素材，也可和本次 ref/content 替换一起使用。
### 属性与场景
场景：`media`（媒体槽位替换）；`audio`（音频槽位替换）；`text`（文字槽位替换及完整样式覆盖）；`sticker`（贴纸槽位替换）；`promote`（将模板原始槽位素材显式晋升为可替换素材）。
| 名称 | 说明 | 类型 | 约束 | 默认值 | 适用场景 |
| --- | --- | --- | --- | --- | --- |
| `content` | 模板文字槽位要填入的用户可读文案。 | string | — | — | `text` |
| `font_ref` | 字体资源引用的规范字段；可作为 text 或 subtitle 宿主的整段默认字体，也可作为 sub、模板 slot 或 style 的局部字体；值必须是已绑定字体资源 ID，不能写未绑定的字体名称。 | resource_ref | — | — | `text` |
| `font_size` | 模板槽位或样式覆盖的字号。 | number | range: minimum_exclusive=0 | — | `text` |
| `inherit` | 模板槽位是否继承模板原有素材或样式。 | boolean | — | — | 全部 |
| `kind` | 模板槽位的语义种类，区分媒体、音频、文字与贴纸输入。 | enum | enum: media, audio, text, sticker | — | 全部 |
| `promote_to_slot` | 将模板原始槽位素材晋升为可替换素材；仅在明确要求保留模板内置媒体或音频但暴露为可后续替换槽位时使用。 | boolean | — | false | `promote` |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — | `media`, `audio`, `sticker` |
| `source_slot_id` | 模板原始槽位 ID；新 XML 的 canonical 寻址字段。 | id_ref | — | — | 全部 |
| `sync_group` | 需要同步更新的模板槽位分组标识。 | string | — | — | 全部 |
| `text_alpha` | 文字不透明度，0 完全透明、0.5 半透明、1 完全不透明；50% 写 0.5，与 text_shadow_alpha 的百分制滑杆不同。 | number | range: maximum=1; minimum=0 | 1 | `text` |
| `text_color` | 模板 slot 的 canonical 文字颜色；新值使用 `#RRGGBB`。 | color | — | — | `text` |

子标签：`matting`, `style`。

## `property:style` — `<style>`
模板槽位的文字样式覆盖。
- 父角色：`property:slot`
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `font_ref` | 字体资源引用的规范字段；可作为 text 或 subtitle 宿主的整段默认字体，也可作为 sub、模板 slot 或 style 的局部字体；值必须是已绑定字体资源 ID，不能写未绑定的字体名称。 | resource_ref | — |
| `font_size` | 模板槽位或样式覆盖的字号。 | number | range: minimum_exclusive=0 |

## `segment:material_package` — `<material_package>`
素材包片段，引用已绑定素材包并表达整体添加意图。
- 父角色：`element:multi`
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref |

子标签：`time`。

## `segment:template_package` — `<template_package>`
剪同款模板包片段，通过 slot 子标签填写媒体、文字或贴纸槽位。
- 父角色：`element:multi`
### 编写规则
- 必须至少提供一个可由模板 source_slot_id 唯一寻址的 slot；不得猜测模板中不存在的槽位。
### 属性与场景
场景：`with_media_slot`（使用一个已知媒体槽位填充模板）。
| 名称 | 说明 | 类型 | 适用场景 |
| --- | --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | `with_media_slot` |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | `with_media_slot` |

子标签：`slot`, `time`。

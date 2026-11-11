# XMLDraft 时间线与全局结构

> 读取时机：涉及 draft/main/multi、时间、资源、对齐或公共时间线能力时读取。

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `element:compound` — `<compound>`
复合片段定义，通过成员引用把多个片段组合为一个时间对象。
- 父角色：`element:draft`, `element:compounds`
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id |
| `members` | 复合片段成员 ID 列表的紧凑表示。 | string |

子标签：`element:member`, `time`, `tracking`。

## `element:compounds` — `<compounds>`
复合片段定义容器，集中承载 compound 声明。
- 父角色：`element:draft`
### 属性
无。

子标签：`element:compound`。

## `element:draft` — `<draft>`
XMLDraft 根标签，声明画布并承载主轨、副轨及特殊结构。
- 父角色：无
### 属性
| 名称 | 说明 | 类型 | 单位 | 约束 | 默认值 |
| --- | --- | --- | --- | --- | --- |
| `background_color` | 草稿画布背景颜色。 | color | — | — | — |
| `fps` | 草稿画布帧率；已有草稿未被用户或上游结构化契约明确要求改帧率时沿用当前值。 | number | — | range: minimum_exclusive=0 | — |
| `height` | 草稿画布的像素高度。 | number | pixel | — | — |
| `loudness_normalize` | 草稿级响度均衡策略，on 开启、off 关闭；用户或已授权的上游编辑/包装计划明确要求时写入对应值。不得仅凭存在音轨、BGM、时间线重叠或手工 volume 推断开启。保持手工音量、静音与淡入淡出不变。 | enum | — | enum: on, off | — |
| `ratio` | 草稿画布宽高比。 | string | — | — | — |
| `version` | 根节点声明的 XMLDraft 协议版本；省略时按版本 1 处理。 | enum | — | enum: 1 | 1 |
| `width` | 草稿画布的像素宽度。 | number | pixel | — | — |

子标签：`element:compound`, `element:compounds`, `extension_action:lyric_recognize`, `element:main`, `element:multi`, `extension_action:subtitle_recognize`。
子标签约束：`element:compounds`：最多 1 个；`extension_action:lyric_recognize`：最多 1 个；`element:main`：最多 1 个；`element:multi`：最多 1 个。
### 编写规则
- global.aspect_ratio 为 auto 或上游工具返回 `presentation_aspect_ratio`、`recommended_canvas` 时，根画布必须服从该结构化契约并显式写成对 width/height；例如主轨呈现比例为 3:4 且推荐 1080x1440 时，不得凭素材原始尺寸或竖屏直觉写 1080x1920。收到 draft_auto_canvas_mismatch 时按工具推荐画布修正，并同步检查受影响布局。
- 已有草稿的 fps 只有在用户或上游结构化契约明确要求改帧率时才修改；未要求时必须从最新 current/target 沿用，不随画布尺寸、素材帧率或导出偏好顺手改写。

## `element:main` — `<main>`
唯一主轨容器，按文档顺序承载连续的主画面片段。
- 父角色：`element:draft`
### 编写规则
- 在已有主轨开头插入 video/image 时，底层 apply 会按实际落轨后的新增主轨时长自动联动后移已有 multi 片段；该行为不表示重新执行字幕或歌词识别。
### 属性
无。

子标签：`segment:image`, `segment:video`。

## `element:member` — `<member>`
复合片段成员引用，指向参与组合的既有片段。
- 父角色：`element:compound`
### 属性
| 名称 | 说明 | 类型 |
| --- | --- | --- |
| `segment_id` | compound member 所引用的 XML 片段 ID。 | id_ref |

## `element:multi` — `<multi>`
副轨容器，承载音频、文字、贴纸、画中画和全局能力片段。
- 父角色：`element:draft`
### 属性
无。

子标签：`extension_action:lyric_recognize`, `extension_action:subtitle_recognize`, `segment:audio`, `segment:effect`, `segment:filter`, `segment:image`, `segment:material_package`, `segment:sound`, `segment:sticker`, `segment:subtitle`, `segment:template_package`, `segment:text`, `segment:video`。
子标签约束：`extension_action:lyric_recognize`：最多 1 个。

## `property:speed_curve` — `<speed_curve>`
视频的曲线变速配置，由预设资源或有序 point（控制点）定义。
- 父角色：`segment:video`
### 编写规则
- 只支持视频宿主；预设曲线只写 ref，自定义曲线不写 ref 且至少提供两个有序控制点。旧草稿回读中的 ref 与控制点混合形态必须先规范化，不直接作为新目标提交。
### 属性、子标签与场景
场景：`preset`（使用已绑定曲线预设，只提供 ref，不提供控制点）；`custom`（不用预设资源，至少两个有序控制点）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 适用场景 |
| --- | --- | --- | --- | --- | --- |
| `ref` | 已绑定 curve_speed 曲线预设的资源 ID；预设模式只写 ref，自定义模式只写控制点。 | resource_ref | — | — | `preset` |
| `point` | 自定义变速曲线的有序控制点；预设模式不得提供。规则：控制点按 x 严格递增排列，首点 x=0、末点 x=1；执行层端点比较容差为 1e-9。 | 子标签 | — | 未提供ref 时为 2..unbounded; 同时出现ref 时为 0..0 | `custom` |
| `point.value` | 控制点的数值字段；使用 x/y 点对时不额外推断 value，不承接美颜、美体或音量单位。 | number | — | — | `custom` |
| `point.x` | 源素材上的归一化时间进度；0 为素材起点，1 为素材终点，不是画面坐标或毫秒时间。 | number | normalized_progress（素材归一化进度） | 必填; range: maximum=1; minimum=0 | `custom` |
| `point.y` | 该进度处的播放速度倍率；1 为原速，必须为有限正数，当前未声明上限。 | number | multiplier（速度倍率） | 必填; range: minimum_exclusive=0 | `custom` |

## `property:time` — `<time>`
宿主片段的时间线区间、素材入点、倍速和相对对齐配置。
- 父角色：`segment:video`, `segment:image`, `segment:audio`, `segment:sound`, `segment:text`, `segment:subtitle`, `segment:sticker`, `segment:filter`, `segment:effect`, `segment:material_package`, `segment:template_package`, `element:compound`
### 编写规则
- 所有时间属性只接受不带单位后缀的裸数字，统一按毫秒解释；us、ms、s、min、m 等单位后缀均非法。
- align_end_to 和 duration 都是时长来源，同一 time 中不得同时输出。 time.speed（片段播放速度）仅用于支持变速的音视频片段；text/subtitle/sticker（文字、字幕、贴纸）不得设置 time.speed，即使值为 1。普通文字固定区间示例：`<time start="0" duration="3000"/>`。文字生成配音的 speech.speed（配音语速）是独立字段，不受此限制。
- 固定区间与锚定区间二选一：固定时长写 `start` 或 `align_start_to` 加 `duration`；锚定区间写 `align_start_to` 加 `align_end_to`，不得再写 `duration`。错误：`<time align_start_to="v1.left" align_end_to="v1.right" duration="1000"/>`。
- 锚定区间必须能在候选草稿中解析为正向时间段：按 `align_start_to`/`align_end_to` 端点和 offset 展开后需满足 start < end。不能证明端点存在、存在依赖循环、结束不晚于开始，或 offset 把区间推成反向时，不要提交该组合。
- multi 内的片段写 duration 时必须同时写 start 或 align_start_to；main 片段不写 start。 material_start（素材内起点）不能代替 start（时间线起点）。
- 对 `video`、`audio`、`sound`，源区间结束点 `material_start + duration * speed`（`speed` 缺省 1）必须小于等于当前 `ref` 的真实素材时长；主轨 `video` 同样适用。`material_start > 0` 时，`duration` 上限为 `(素材时长 - material_start) / speed`，不能继续写满素材完整时长。
### 属性与场景
场景：`absolute_fixed`（副轨绝对起点与固定时长）；`aligned_interval`（按片段或主轨端点对齐开始与结束）。
| 名称 | 说明 | 类型 | 单位 | 约束 | 适用场景 |
| --- | --- | --- | --- | --- | --- |
| `align_end_offset` | 相对终点绑定后的毫秒偏移，左移为负、右移为正。 | number | ms | — | `aligned_interval` |
| `align_end_to` | 相对终点绑定的端点；canonical 格式为 `segment_id.left` 或 `segment_id.right`，主轨整体使用 `main.left` 或 `main.right`。 | id_ref | — | — | `aligned_interval` |
| `align_start_offset` | 相对起点绑定后的毫秒偏移，左移为负、右移为正。 | number | ms | — | `aligned_interval` |
| `align_start_to` | 相对起点绑定的端点；canonical 格式为 `segment_id.left` 或 `segment_id.right`，主轨整体使用 `main.left` 或 `main.right`。 | id_ref | — | — | `aligned_interval` |
| `duration` | 宿主片段在时间线上占用的持续时长，不随 speed 改写。 例如 duration="3000" 始终表示时间线上 3 秒；恒定 speed="2" 时会消耗 6 秒源素材，必须确认素材范围足够。 | number | ms | range: minimum=0 | `absolute_fixed` |
| `material_start` | 片段从源素材内部开始取用的时间；0 从素材开头取，2500 从素材内 2.5 秒处取，使用裸毫秒，不是草稿时间线起点。 | number | ms | range: minimum=0 | 全部 |
| `speed` | 视频、音频、音效或语音的速度倍率：0.5 为半速、1 为原速、2 为两倍速；写 1.25 表示 1.25 倍，不写 125。 time.speed 仅用于支持变速的音视频片段；text/subtitle/sticker 的 time 禁止填写 speed，即使值为 1。speech.speed 是生成配音的语速，按 speech 规则使用。 | number | — | range: minimum_exclusive=0 | 全部 |
| `start` | 副轨片段的绝对起始时间，或动画在宿主片段内的起始偏移；0 为对应起点，1500 为其后 1.5 秒，使用裸毫秒。 | number | ms | range: minimum=0 | `absolute_fixed` |

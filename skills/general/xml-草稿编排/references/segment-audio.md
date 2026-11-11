# XMLDraft 音频片段

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

## `property:beats` — `<beats>`
音乐节拍配置或只读节拍点序列；文本点位单位为毫秒。
- 父角色：`segment:audio`, `segment:sound`
### 编写规则
- 目标素材已有 beats metadata（节拍元数据）时，节拍配置的 mode 固定写数字字面量 `1`，level 为 0 至 4；不得自造节拍点文本。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `level` | 节拍密度等级，0 至 4 越大越密；0 是最稀、2 是中间档、4 是最密。0 不表示关闭，移除节拍须删除 beats；档位不是每秒节拍数。 | integer | range: maximum=4; minimum=0 |
| `mode` | 节拍分析模式；新 XML 启用 beat 时固定写数字字面量 1。 | enum | enum: 1 |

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

## 音频源区间约束
适用于 `audio` 和 `sound` 片段。
- 写入 `<time>` 前必须核对当前 `ref` 的真实 `duration_ms`；源区间结束点 `material_start + duration * speed`（`speed` 缺省 1）不得超过资源时长。
- `material_start > 0` 时，`duration` 上限为 `(duration_ms - material_start) / speed`；不得从素材中段开始后仍使用完整素材时长。
- 短音效不得为贴合画面时长而拉长源区间；只能缩短 `duration`、换更长素材，或拆成多个各自不越界的合法片段。

## `segment:audio` — `<audio>`
普通音频、配乐或背景音乐片段，必须放入 multi。
- 父角色：`element:multi`
### 编写规则
- 配乐需要轻于原声时可从 volume="30" 至 "60" 起调，突出音乐可从 "120" 至 "200" 起调；这些是混音起点，实际响度还受素材本身影响，不得仅凭数值认定人声清楚。
- 写入 `<time>` 前必须核对音频资源真实时长；源消耗区间为 `material_start + duration * speed`，speed 省略时按 1 计算，结果不得超过 AnalyzeAsset 或 MaterialRecall 返回的 duration。资源时长不足时缩短片段、换用更长资源或拆成多个合法片段，不得把一个源片段硬拉长到目标时长。
### 属性
| 名称 | 说明 | 类型 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — |
| `volume` | 音频音量滑杆值；0 静音、50 为原始幅度的一半、100 保持原始音量、200 为两倍幅度，范围 0–1000。30% 写裸数 30，不写 0.3 或 30%；1000 不是普通默认值，实际响度须试听。 | number | range: maximum=1000; minimum=0 | 100 |

子标签：`extension_action:lyric_recognize`, `extension_action:subtitle_recognize`, `beats`, `fade`, `time`。
子标签约束：`extension_action:lyric_recognize`：最多 1 个。

## `segment:sound` — `<sound>`
音效、提示音或声音点缀片段，必须放入 multi。
- 父角色：`element:multi`
### 编写规则
- 音效通常较短，写入 `<time>` 前必须核对 sound 资源真实时长；`material_start + duration * speed` 不得超过源素材 duration。需要覆盖更长窗口时，改为缩短音效、错峰多段重复或换长音源，禁止让单个 sound 消耗超出源时长。
### 属性
| 名称 | 说明 | 类型 | 约束 | 默认值 |
| --- | --- | --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — | — |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — | — |
| `volume` | 音效音量滑杆值；0 静音、50 为原始幅度的一半、100 保持原始音量、200 为两倍幅度，范围 0–1000。30% 写裸数 30，不写 0.3 或 30%；1000 不是普通默认值，实际响度须试听。 | number | range: maximum=1000; minimum=0 | 100 |

子标签：`extension_action:subtitle_recognize`, `beats`, `fade`, `time`。

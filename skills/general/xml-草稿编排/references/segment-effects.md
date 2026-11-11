# XMLDraft 效果片段

> 子标签索引约定：无前缀名称均为 `property:`；未标注出现限制时采用 Schema 默认 `0..unbounded`。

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

## `segment:effect` — `<effect>`
独立主轨或全局视频特效片段；与局部 property:effect 角色不同。
- 父角色：`element:multi`
### 编写规则
- 先读取当前 ref 对应的本轮召回资源类型：只有 type=effect 才生成 <effect>；type=filter 必须改用 <filter>。不得按展示名、搜索词或风格文案判断资源类型。
- 特效不提供通用整体强度属性。所有可调参数必须写入 slider_params（资源滑杆参数容器），参数名、值域和语义只以本轮 recall（资源召回）返回的当前 ref（资源引用）声明为准。
- 召回没有声明所需参数时省略该赋值并说明缺口；未要求调整的滑杆保留资源默认值。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `apply_type` | 独立 effect 的作用范围，区分 main 与 global。 | enum | enum: main, global |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — |

子标签：`slider_params`, `time`。

## `segment:filter` — `<filter>`
独立全局或时间段滤镜片段；与局部 property:filter 角色不同。
- 父角色：`element:multi`
### 编写规则
- 先读取当前 ref 对应的本轮召回资源类型：只有 type=filter 才生成 <filter> 并可使用 intensity；type=effect 必须改用 <effect> 和资源声明的 slider_params。不得按展示名、搜索词或风格文案判断资源类型。
### 属性
| 名称 | 说明 | 类型 | 约束 |
| --- | --- | --- | --- |
| `id` | XML 节点在当前草稿中的唯一标识。 | id | — |
| `intensity` | 滤镜的整体强度，使用 0 至 100 的用户面板百分值。70% 强度写 70，不写 0.7 或 70%。此属性只用于 filter（滤镜）；effect（特效）只使用当前资源召回声明的滑杆参数。 | number | range: maximum=100; minimum=0 |
| `ref` | 已绑定外部素材或能力资源的 ID 引用。 | resource_ref | — |

子标签：`slider_params`, `time`。

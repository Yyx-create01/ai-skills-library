# XMLDraft（XML 草稿协议）高频暂不支持能力

> 读取时机：任务涉及下列能力或相近意图时，在规划或调用工具前读取。Schema（模式定义）中标记 `no-support: true` 的能力会自动收录；条目保留 role（角色）标识，其中 keyframe（关键帧）、MotionGraph（动态图形运行时）与 provider（能力提供方）用于源码检索。

命中任一能力后，直接说明当前暂不支持；不调用素材分析、资源召回、草稿编辑或其他实现工具，也不做同义改写后重试。

## Schema 标记的能力

- `element:application_params`：MotionGraph 特效的应用参数容器。
- `element:plane`：MotionGraph 平面目标；可写字段由当前 provider 的参数声明决定。
- `element:runtime_target`：MotionGraph 特效的运行时目标容器。
- `element:text_style`：MotionGraph 文本样式参数；可写字段由当前 provider 的参数声明决定。
- `property:keyframe`：单个程序化关键帧，时间相对宿主片段起点。
- `property:keyframes`：程序化关键帧集合，按子节点顺序承载 keyframe。
- `segment:motiongraph_effect`：MotionGraph 特效片段，包含运行时目标和应用参数。

## 额外高频能力

- **人声分离**：当前暂不支持分离人声与伴奏。
- **人声美化**：当前暂不支持人声美化、音色润色等处理。

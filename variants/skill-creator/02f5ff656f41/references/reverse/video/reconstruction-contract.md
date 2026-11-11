# `skill-creator.video-reverse.v1`

反解中间产物使用 JSON 兼容对象，按本次分析、复刻或沉淀目标记录必要证据与结论；仅在生成 Skill 阶段建立目标包。没有证据的可选字段可以省略；会影响理解、复现或 Skill 分类的缺口必须进入 `unresolved`。

## 顶层

```yaml
schema: skill-creator.video-reverse.v1
profile: skill_derivation | faithful | style_only
implementation_route: aigc | editing | hybrid # 涉及生成 / 剪辑时记录，纯规划可省略
status: blocked | partial | reverse_ready | skill_ready
source_assets: []
analysis_passes: []
evidence_items: []
coverage_map: null
synthesis_rounds: []
continuity_chains: []
characters: []
locations: []
props: []
visible_texts: []
dialogues: []
audio_layers: []
events: []
semantic_units: []
narrative_edges: []
style_rules: []
pattern_map: null
skill_mapping: []
processor_groups: []
unresolved: []
gate_results: []
```

## 事实与证据

每个事实保留：

```yaml
claim_status: observed_visual | observed_audio | observed_asr | metadata | user_provided | strong_inference | interpretation | unresolved
evidence_ids: []
alternatives: []
```

只有工具明确返回 confidence 时才保留原值，不自行编造置信度。

`source_assets[]` 记录 `asset_id`、媒体信息、coverage、实际返回的 overview sections、custom / range 观察覆盖和 failures，并区分参考与本次待用素材的实际用途。未请求 overview 不记为失败。`analysis_passes[]` 按调用顺序记录请求的 assets、query/output、实际指定的 mode/fps/modality/range（使用 custom 写法时保留原请求）、include 或 ranges/detail，实际返回时段与 analyzed_range、响应状态和完整性；截断结果保留真实 delivery 引用及补读完成情况。只记录实际使用的字段，不为缺省参数补造值。

`evidence_items[]` 至少包含：

```yaml
evidence_id:
pass_index:
range_index: null
asset_id:
start_ms:
end_ms:
kind: overview_section | range_summary | transcript | visual | custom_observation | custom_interpretation
source_field:
content:
tags: []
limitation:
```

overview evidence 的 limitation 标为 `navigation_only`。range summary 的 limitation 标明它不能替代 visual 或 transcript 直接证据。custom 保留本次 query 和真实 source_field（例如 `assets[0].custom_result.units[1].observations[0]`），不伪装成 range visual；可定位的视觉观察标为 observed_visual，precise 音频的直接听觉观察标为 observed_audio，解释或推断单独标记，不由字段名自动决定 claim_status。两种 custom 观察沿用 custom_observation，通过实际请求与 claim_status 区分模态；逐字对白仍引用实际 transcript。

custom 观察的 `range_index` 为 null；工具未提供或无法核验的时间写 null、证据 ID 用 untimed，不能凭请求范围填成 0–全长。有效时间也只是理解定位；在 limitation 标明近似、采样与连续性限制，不宣称帧级精度。声音观察保留音轨范围与近似定位限制，语气、音乐或节奏描述不冒充逐字字幕或精确节拍点。

## 覆盖与结构化综合

`coverage_map` 记录全片内容单元、高影响标记、直接证据覆盖、缺口和处置。以实际返回的可定位观察 / transcript 建立映射，custom 与 range 同样按证据内容判定；请求整片、schema 合法、duration 可用或自报完成布尔值均不能替代证据映射。未补读的正文与只有解释的条目不算已覆盖。

`synthesis_rounds[]` 记录可检查的综合职责：

```yaml
round_id:
purpose: local_facts | cross_unit_patterns | gap_reconciliation | final_mapping
input_unit_ids: []
produced_fact_ids: []
produced_rule_ids: []
unresolved_ids: []
```

每次反解至少包含 `local_facts` 和 `cross_unit_patterns` 两类职责。该结构只保存输入范围、产出结论和缺口，不保存隐藏思维过程。发生补证时增加 `gap_reconciliation`，并重新生成受影响的规则映射。

## 跨镜头连续性链

`continuity_chains[]` 记录同一主体或视觉载体跨镜头移动、触发和变形的有序关系。只有直接视觉证据或用户说明足以连接相邻状态时才确认同一性；否则把候选关系写入 uncertainties。

```yaml
chain_id:
carrier_id:
identity_anchor:
source_unit_ids: []
states:
  - state_id:
    form:
    entry_position:
    exit_position:
    movement:
    evidence_ids: []
transitions:
  - from_state_id:
    to_state_id:
    trigger_type: contact | proximity | gesture | temporal | environmental | unknown
    trigger_target:
    spatial_path:
    transformation:
    environment_effect:
    evidence_ids: []
terminal_state_id:
invariants: []
uncertainties: []
```

状态表示同一载体在不同时刻的可见形态，不表示独立生成物。相邻状态至少保留空间位置或移动方向的承接证据；存在接触触发时同时记录接触对象、接触前状态、变化区间和变化后状态。环境扩散或全局风格变化由触发它的 transition 关联，不从主体动作链中剥离。

## 实体、事件与语义单元

- `characters[]`：稳定 ID、来源标签、身份状态、可见连续性标记及关联单元；不得仅凭外观推断姓名、年龄、职业、关系或情绪。
- `locations[]`：环境、空间、光线/时段线索、重复标志及关联单元。
- `props[]`：外观、位置或持有者、用途、前后状态及事件关联。
- `visible_texts[]`：返回文字、可读性、功能、时间和视觉证据；不与 ASR 合并。
- `dialogues[]`：原始 transcript、时间、speaker 原标签、归属状态、语义作用和证据；摘要不能冒充原话。
- `audio_layers[]`：speech/music/ambient/effect/silence 类型、时间、描述和直接音频证据；ASR 仅支持实际返回的语音内容，不能证明音乐、音效或静默。
- `events[]`：actor、location、props、action、state_before、state_after、outcome、coverage 和证据；缺失状态保持空值。

`semantic_units[]` 按源时间排序，记录 source range、实体与事件关联、observable content、shot language、audio、narrative function、转入转出、证据和 uncertainties。range 起止是理解窗口，不宣称为精确物理切点。

## 关系与风格

`narrative_edges[]` 的 relation 使用 `ordered_before`、`same_scene`、`same_subject`、`spatially_continues`、`transforms_into`、`contact_triggers`、`environment_propagates`、`setup_payoff`、`cause_effect`、`contrast` 或 `unresolved`。时间相邻只支持 `ordered_before`；连续、变形、触发和因果必须有额外视觉、对白或用户证据。

`style_rules[]` 覆盖视觉媒介/写实度、调色、曝光与对比、纹理、布光、构图、景别、镜头运动、转场、节奏、字体图形和声音混合。每条规则列出 supporting unit/evidence；少于两个分散单元时标记 `single_instance`。

`pattern_map` 分别保存 `narrative_rules`、`shot_rules`、`expression_rules` 和 `audio_visual_rules`。每条跨段规律记录支持单元、证据、变化条件、例外和复用范围；不适用的维度明确标记，不用空泛描述补齐。

`implementation_route` 来自用户明确表达或阶段 1 的 `questions` 回答。反解模式、素材观察、覆盖范围和分类建议都不能改写该字段；只有用户明确改选，或能力核验失败后用户确认替代方案，才能更新。

## Skill 映射

仅在明确创建或确认沉淀时填写 `skill_mapping[]`。分析或单次复刻可省略或留空，按本次目标消费事实、规则与素材，不分配目标 Skill 身份。`reverse_ready` 表示证据就绪；真实复刻结果与 `skill_ready` 的包完成状态分别验收。

`skill_mapping[]` 把反解规则变成能力模块合同：

```yaml
mapping_id:
category: structure | shots | processor | editing | workflow
rule:
source_unit_ids: []
evidence_ids: []
reuse_scope: stable_rule | instance_constraint | example_only
required_tools: []
capability_status: verified | unverified | unsupported
target_skill_id:
dependencies: []
unresolved_ids: []
```

- `stable_rule` 需要跨单元证据或用户明确确认。
- `instance_constraint` 仅用于用户要求复现的当前实例。
- `example_only` 可以解释规则，但不能变成强制执行要求。
- `skill_mapping[]` 必须服从顶层 `implementation_route`：`aigc` 不生成 `editing` 映射；`editing` 若需要生成新元素则进入 unresolved 并回问；`hybrid` 分别记录生成与合成映射及交接。
- `workflow` 映射仅用于至少两个不同分类确需编排与交接的情况，在同一目标包的独立 references 中保留完整模块合同，由根入口连接；每类数量为 `0..N`，同类模块可重复。一个分类足够时使用原子 Skill；目标产物为图片时按主指引只生成 processor。
- 可独立复用的模块能力先记录为候选；只有用户通过 `questions` 确认后，才分配独立 `target_skill_id`。workflow 的映射不因额外子 Skill 而删除。

## Processor 提示词分组

`processor_groups[]` 只用于 AIGC 或 hybrid 路线的生成侧。单次复刻将这些创作要求用于本次生成，沉淀时再写入目标 Skill。一个分组对应一份可独立执行的提示词合同：

```yaml
processor_id:
target_output:
consumed_structure_ids: []
consumed_shot_ids: []
positive_prompt:
negative_constraints: []
temporal_and_motion: []
continuity_and_transformation: []
visual_packaging: []
audio_plan: []
reference_assets: []
capability_constraints: []
acceptance_criteria: []
split_justification: null
```

先按目标生成物汇总结构、分镜和表达约束，再执行最小可执行提示词分组。能由同一生成能力、相容输入和同一提示词共同满足的约束进入同一组。`continuity_and_transformation` 消费相关 `continuity_chains[]`，把载体身份、移动路径、触发关系、形态顺序和终态改写为可执行的有序提示词。目标独立、存在生成物依赖、能力边界不兼容或用户明确要求独立中间产物时可以拆分；多个分组必须写明 `split_justification` 及对应证据或用户决策。

## 未解决项与门禁

`unresolved[]` 记录 subject、question、impact、已尝试 pass、证据、reason 和 disposition。`gate_results[]` 对应质量门禁中的固定 gate ID、status、受影响对象、证据、原因和处置方式。不得降低门禁或补造证据来改变状态。

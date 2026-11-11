# workflow：完整工作流

## 怎么理解

workflow 是承载完整、自包含组合能力的独立分类。分类不是阶段：workflow 的门禁是至少两个不同分类，并自由决定是否包含 `structure`、`shots`、`processor`、`editing` 模块，以及每个分类包含多少个模块；每个分类的数量都是 `0..N`。同类模块可以重复，未命中的分类保持为 0，不为凑齐流程补写模块。一个分类能够完整承担请求时使用原子 Skill，不生成 workflow。

常见组合包括：

- 纯生成式视频：叙事规则 `structure` 与分镜规则 `shots` 分别建立，再由一份完整提示词合同 `processor` 消费并生成目标视频，不需要 `editing`。
- 多目标生成：每个独立目标对应一份 `processor` 提示词合同；如果始终只有 processor 分类，使用一个或多个原子 processor Skill，不生成 workflow。确有其他分类参与时，只有存在真实依赖才连接前后生成结果。
- 从 0 到 1 剪辑成片：可以按实际需求包含 `structure`、`shots`、一个或多个 `processor`、一个或多个 `editing`。
- 用户明确要求章节式 VLOG 剪辑与包装：`structure` 决定章节与首尾结构，`shots` 选择高光、各章画面和片尾空镜，`editing` 消费这些决策完成时间线与包装。实现路线为 editing，整个包分类为 workflow；同一个 Agent 可以执行这些模块。只有 VLOG 题材或章节规划要求时，不套用本例的 editing 模块。
- 长视频拆条：片段筛选 `shots` → 时间线拆分 `editing`；没有新元素生成时不需要 `processor`。

`structure`、`shots` 和 `processor` 可以在同一 workflow 中保持独立职责；模块数量与媒体生成次数是两个不同维度。AIGC processor 按最小可执行提示词分组，数量为 `0..N`，不按分析维度机械拆分。

同一次生产可按叙事职责保留多组 shots。例如下列两组有不同的选片与设计规则，可以分别保存，最终由同一个 processor 消费：

| shots 模块 | 服务的叙事模块 / 内容单元 | 独立职责 | 分镜表位置 |
| --- | --- | --- | --- |
| `opening-shots` | `opening-structure` 的悬念开场 | 从结果选取高光局部，留下待正文回答的信息 | `references/modules/shots/opening-shots.md` |
| `chapter-shots` | `chapter-structure` 的各章过程 | 每章覆盖环境、关键动作和结果，保持动作与空间承接 | `references/modules/shots/chapter-shots.md` |

下游按结构顺序使用适用的分镜表，AIGC processor 的 `consumedShotIds` 同时列出两组 ID；不因此增加生成次数。若多个内容单元共用同一套镜头规则，一组 shots 内按单元分表或重复展开即可；一个 structure 也可以连接多组 shots。具体表格编写遵循 `references/modules/shots.md`。

## AIGC 原生工具选择

Creator 为剧本、分镜、资产与成片逻辑选择能力时，优先按 `references/aigc-compose-workflow.md` 允许 `compose_aigc_storyboardscript`、`compose_aigc_refelements`、`compose_aigc_shots`、`compose_aigcfilm`，由其内置创作能力落实内容与风格要求。只选择用户目标实际需要的阶段；目标正文保留创作规则，不复制 API 参数和操作步骤。

“一份完整提示词”不限制 workflow 的工具调用总次数；原生成片链的资产、分镜、合片具有真实依赖时保留这些调用。纯文本或只需单次生成的目标不必补全成片链，分类仍由能力职责决定。

## 写入目标 Skill 的内容合同

- 有媒体生成或实际剪辑职责时，先沿用已确认的 `implementation_route` 决定允许出现的模块：`aigc` 不含 `editing`，`editing` 不暗中加入生成模块，`hybrid` 明确两侧交接。纯内容规划无需补选执行路线；editing 按分类指引的用户意图或画布反解草稿证据进入，workflow 的完整性不要求补齐路线之外的分类。
- `SKILL.md` 的 `## 能力模块` 只保留模块索引，列出实际模块的唯一 ID、分类、目标和详细规则 reference；输入、规则、输出、能力边界、验收条件及 processor 提示词合同写入对应模块的 `references/`。
- 分类内容必须离开根入口，并且每个模块使用独立 reference。同一分类允许有 `0..N` 个模块及对应文件；默认路径为 `references/modules/<category>/<module-id>.md`，也可以使用其他同包 `references/*.md` 路径，但两个模块不共用同一个 reference。
- workflow 通过模块 ID 说明创作顺序、并行、条件分支、内容输入输出交接、用户接受的创作替代和终止条件；根入口与 references 都不承载通用工具教程。
- 有使用阶段的反问询时，根入口先读同包 `references/clarification.md`，各模块共享回答；具体问题不散落到多个模块。需要剧本分镜、资产或分镜视频节点时，按 Creator 的 `references/aigc-compose-workflow.md` 在根流程写明对应工具优先级与节点产物，保留真实前置依赖，不能只列工具名或交付文本描述。
- 每个模块必须有独立的创作决策、提示词、风格或资产知识。去掉工具操作后没有这些内容的步骤不单独建模块；例如仅将已有分镜顺序合成视频，可写为流程交付要求，不建立只包装合片工具的 processor。
- 模块 ID 必须唯一；workflow 必须至少出现两个不同分类。达到该门禁后模块分类可以重复，每类数量仍为 `0..N`。
- 纯 AIGC workflow 可以由 `structure`、`shots`、`processor` 等至少两个不同分类组成而没有 `editing`。每个 processor 保存一份可独立执行的完整提示词合同；可由一次提示词生成共同满足的要求合并，必要拆分记录 `split_justification`。仅有多个 processor、没有其他分类时应保持原子 processor Skill，而不是包装成 workflow。生成和保存最终媒体仍是 `processor`；只有明确的时间线剪辑动作才使用 `editing`。
- 同一视觉载体跨多个镜头持续移动或变形时，`shots` 记录各镜头的状态与空间承接，processor 使用一条 `continuityAndTransformation` 串联全部状态。只要目标和能力边界未变化，不能按形态或镜头拆成多个 processor。
- 所有必要规则保留在 workflow 包中；分类细节位于同包 `references/`，不依赖外部子 Skill。
- workflow 中由当前 Hub 会话托管草稿支持的 `editing` 模块仍属于同一 Skill 包：先写根入口和全部模块，再用 `CreateSkillPackage(creation_scope="full_workspace_workflow", package_mode="workflow_augmentation", editing_module_id="<module-id>")` 接管该模块。工具先原子建立 pending 状态，最终确认后再把 Execution IR、资源绑定计划、审计资料和消费桥接确定性注入同一包。不得把草稿反解结果另存为外部 editing Skill，也不得只用自然语言概括最终草稿效果；后续任务工作区为空时让 Runtime 恢复同会话根包，不得改走 standalone。
- 一个 workflow 当前只选择一个 editing 模块持有包级草稿反解执行协议；同一参考草稿的包装职责应合并到该模块，其他不依赖该反解 IR 的 editing 模块仍可按普通合同保留。若确需并列消费多份不同草稿协议，当前能力应拆为独立 Skill 或报告能力缺口，不能反复调用工具覆盖前一份 IR。
- 多个模块共用的创作要求按 Creator 的 `references/creative-direction.md` 形成同包共享规范，根入口声明读取顺序，各模块说明消费哪些要求及如何落实。共享规范不替代独立模块文件，不算新分类；没有共同规则时不强制生成。
- 能力缺失或未核验时，说明阻塞点并让用户决定补齐、替换或缩短链路。

推荐结构：

```markdown
## 能力模块

### narrative-structure

- 分类: `structure`
- 目标: 明确内容单元及叙事推进
- 详细规则: `references/modules/structure/narrative-structure.md`

### shot-design

- 分类: `shots`
- 目标: 明确分镜顺序与画面承接
- 详细规则: `references/modules/shots/shot-design.md`

### video-prompt

- 分类: `processor`
- 目标: 汇总结构、分镜、运镜与包装，形成一份可独立执行的视频提示词合同
- 详细规则: `references/modules/processor/video-prompt.md`
```

每个模块 reference 保存一份完整合同：

```markdown
# video-prompt

- 分类: `processor`
- 目标: 汇总结构、分镜、运镜与包装，形成一份可独立执行的视频提示词合同

## 输入
## 规则
## AIGC 生成规范
## 输出
```

## 高度可复用子 Skill 候选

模块内容同时满足以下条件时，才作为独立子 Skill 候选：

- 能跨多个 workflow 或创作场景复用，而非只服务当前链路；
- 有独立、明确的触发条件；
- 不依赖当前 workflow 的隐含状态即可描述完整输入输出和验收方式。

发现候选后，先通过 `questions` 列出候选名称、分类、独立边界和复用价值，让用户决定仅保留完整 workflow，还是额外沉淀全部或指定候选。未获用户确认不得生成子 Skill。用户确认后，子 Skill 是额外交付物；workflow 仍保留完整规则。

## 验证

检查 workflow 至少包含两个不同分类；一个分类足以完整承担请求时已改为原子 Skill；根入口只负责索引和编排，每个模块都能定位到自己的同包 reference，且没有两个模块共用文件；每个分类数量符合需求而不是固定模板；所有模块和交接都有明确输入输出；AIGC processor 数量来自最小可执行提示词分组而不是分析维度；纯 AIGC 未隐式加入 `editing`；不加载任何外部子 Skill 时仍可独立执行；额外子 Skill 都有用户确认记录和独立复用边界。

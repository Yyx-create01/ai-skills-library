# Skill Package Contract

## 目标

生成的每个 Hub Skill 包应当符合统一 Skill 协议，并能被 Hub 的 Skill 读取逻辑稳定消费。一次请求默认交付一个与最终分类对应的主 Skill；workflow 是完整、自包含的主 Skill，用户确认后可以额外交付高度可复用的子分类 Skill。

## 工具信息边界（强约束）

- 目标生产包涉及工具时，最多保留工具名称（`tool_name`）；`metadata.allowed-tools` 也只声明名称。步骤的目的、内容依赖和预期产物用业务语言表达，具体调用以使用时实际暴露的工具 schema 为准。
- 禁止保存完整、局部或改写后的工具 schema，包括 `inputSchema` / `outputSchema`、参数字段及其类型、必填项、默认值、枚举目录、返回值结构、参数映射表，以及带参数的 JSON / YAML / 代码调用示例。该约束覆盖整个包，包括根入口、references、assets、脚本、模板和配置，不能换路径或格式规避。
- Creator 核验能力和执行生产工具时仍读取当前真实协议；这些协议只用于本次生产，不写入目标 Skill。外部 Skill、历史调用和工具文档中的协议同样不随包保存，不能以“原样保留”或“参考文本”为由沉淀到 assets。
- Skill 自身的业务输入输出、创作规则、提示词变量与验收标准照常保留。例如“输出 2K 竖版图片”是创作约束；工具的分辨率字段定义和可选值目录属于工具 schema，不进入生产包。
- 创建、修改、外部转换和全部反解路径统一执行；交付回读发现工具协议残留时，先移除协议并保留创作语义，再复查，未满足本约束不得通过验收。

## 输出模型

能力分类、固定模板展开与独立规划的边界统一按 `references/module-classification.md` 判断。本合同规定分类成立后的包结构；写包时使用已确认目标、规则与能力依据，交付时按最终正文复核分类。

- 只有一个无需流程容器的原子能力时，主 Skill 使用 `structure`、`shots`、`processor` 或 `editing`。
- 只有至少两个不同分类都不可缺少，且需要表达模块连接、串并行、条件分支、输入输出交接或流程级降级时，主 Skill 使用 `workflow`，并在一个包内包含全部必要规则。
- 目标产物是图片时只交付一个或多个原子 `processor` Skill，不使用 workflow；输入图片但目标为其他产物时仍按实际能力职责分类。
- workflow 不要求组件 Skill 存在，也不通过外部组件依赖换取完整性。
- 只有高度可复用、可独立触发、输入输出完整的候选经过用户确认后，才额外生成子分类 Skill。
- 子 Skill 是可选的复用副产物；workflow 保留对应规则并保持自包含。

## 包结构

| 路径 | 规范等级 | 内容 | 约束 |
| --- | --- | --- | --- |
| `SKILL.md` | MUST | 唯一根入口 | 包含 frontmatter、适用场景、输入输出、工作流、读取顺序和验收方式 |
| `references/` | CONDITIONAL | 分类规则和参考材料 | workflow 必须在此保存分类详细内容；文件不写 frontmatter，由 `SKILL.md` 明确读取顺序或按需读取条件 |
| `references/clarification.md` | CONDITIONAL | 本 Skill 使用阶段的反问询指引 | 有适用问询时独立保存，根入口在创作前引用，所有模块共用 |
| `scripts/` | MAY | 确定性辅助脚本 | 脚本处理结构化输入输出，不做创意判断，不读取运行日志或临时路径 |
| `assets/` | CONDITIONAL | 随包素材、参考图、固定参考文本、静态模板和配置 | 只有完全无需修改的 AIGC 风格正文或明确提示词才保存为参考文本；需改写或填变量的提示词放在规则或模板中；其他资源按已确认用途保存 |

符合原样复用条件的参考文本按 `references/reference-texts.md` 保存为 UTF-8 `.txt` 或 `.md`，由根入口或消费模块链接并在生成前读取；最终提示词原样使用该正文，变量留在外部模板。普通 `Write` 直接写文件；生成脚本沿用已有 `assets` 数组的 `path`、`content`，并在 Workflow 与 `referenceAssets` 中说明读取条件、用途和消费位置，不新增 JSON 字段或依赖自动读取。

画布与对话反解的资源范围按 `references/reverse/canvas-conversation.md` 执行：用户明确范围优先，未限定时尽可能保留相关已有参考图、风格提示词等。默认保留与用户明确保留的资源同样需要真实文件或适用模板、消费规则和保留清单，不能以没有逐项要求打包为由省略；不确定项先问询，不扩大到无关历史资源。

## Frontmatter

| 字段 | 规范等级 | 内容 | 约束 |
| --- | --- | --- | --- |
| `skillId` | MUST（新生成包） | 稳定技术标识 | 使用符合工具约束的小写字母、数字和连字符，与包目录一致；修改已有包时保留其 ID |
| `name` | MUST | 用户可见名称 | 默认中文，只有用户主动要求英文或明确指定英文名称时使用英文；与正文一级标题一致 |
| `description` | MUST | 召回描述 | 说明何时使用、能完成什么、不适合什么 |
| `metadata` | MUST | 分类与工具能力声明的容器 | 必须是 frontmatter 内合法缩进的 YAML mapping |
| `metadata.category` | MUST | 能力分类或组合类型 | 使用 `structure`、`shots`、`processor`、`editing` 或 `workflow` |
| `metadata.sub_category` | CONDITIONAL | processor 的单一产出分类 | 仅 `category=processor` 且目标产出明确属于 `text`、`image`、`video`、`audio` 中一类时填写该字符串；无法命中或涉及多类时省略，不能用数组、空值或其他枚举占位 |
| `metadata.allowed-tools` | MAY | 工具能力声明 | 只写已核验且实际需要的工具，执行权限由当前 Hub 工具面决定 |

```yaml
---
skillId: chapter-title-packaging
name: 章节标题包装
description: 在已有镜头序列需要时间线剪辑、字幕和包装时使用。
metadata:
  category: editing
  allowed-tools: Skill DraftEditing
---
```

名称与目录 ID 分别保存，不能只把正文标题翻成中文却仍把 frontmatter `name` 写成英文 ID；安装列表使用 `name` 展示。现有缺少 `skillId` 的英文包仍按原协议读取，不因此批量改名。确需修改显示名时先显式保留读取到的实际 ID；包内已有 `skill.json` 时同步其中的 `name` 并保留其他字段，因为安装器会优先采用 JSON 清单中的名称。

新建或修改 Skill 时，metadata 保留 `category`，按需声明 `allowed-tools`，去除 `domain`。生成器兼容旧输入的 `allowedTools`，统一输出为 `allowed-tools`，不输出 `domain`。工具能力由 Creator 根据当前工具面核验，正文保留创作知识，不扩写通用工具教程。

processor 的 `sub_category` 按 `references/modules/processor.md` 判断，输入或参考的模态不作为子分类。普通 `Write` 与脚本生成遵循相同规则；脚本输入使用 `metadata.sub_category`，仅透传 processor 的一个合法枚举字符串，其余情况省略，内容是否仅命中一类由 Creator 判断。校验器检查字段适用范围和枚举合法性，语义验收检查它与实际内容是否一致。

调用 `scripts/generate-skill-package.mjs` 时，为兼容既有输入，`name` 仍传目录 ID，例如 `chapter-title-packaging`，另用 `displayName: "章节标题包装"` 传显示名称。Creator 新生成时必须填写 `displayName`；旧脚本调用未提供该字段时仍保留旧名称行为。使用 `Write` 时直接写上述 frontmatter，不把生成器输入字段 `displayName` 当作已安装包的显示字段。

## 使用阶段的反问询

按 `references/clarification-authoring.md` 组织：在 `references/clarification.md` 写触发条件、具体问题、回答方式、跳过条件与继续规则；根入口保留简短的提前读取入口。已确认固定要求和完整提示词不夹入问卷，制作阶段的未决项不能推迟为使用阶段变量。

生成脚本使用已有 `references` 数组传入该文件的路径和 Markdown 内容，识别到后会在创作前增加读取入口，并将其置于 Reading Order 首位。无需新字段；没有问询条件时省略该文件。

## Workflow 合同

- `metadata.category` 为 `workflow`。
- 根入口在 `## 能力模块` 中列出实际模块；每个模块有唯一 ID、分类、目标和指向其独立同包 reference 的详细规则路径。
- workflow 至少包含两个不同分类。四个能力分类的模块数量分别为 `0..N`，允许多个模块使用相同分类，但不要求分类齐全。
- `## Workflow` 通过模块 ID 说明顺序、输入输出交接、条件分支和失败降级。
- 需要画布分镜或资产节点时，按 `references/aigc-compose-workflow.md` 写出对应工具优先级及节点交付要求；这类简短能力选择可以进入 Workflow，参数和通用调用协议不进入正文。Markdown 表格保存可复用分镜规则，不能替代实际节点交付。
- 各模块的输入、规则、输出、能力边界、验收条件和可选提示词合同存在于各自同包 reference 中，不内嵌到 workflow 根入口。
- 每个模块使用独立 reference；同一分类的 `0..N` 个模块对应 `0..N` 个文件。默认路径为 `references/modules/<category>/<module-id>.md`，也允许使用其他同包 `references/*.md` 路径，但两个模块不得共用同一文件。
- 纯 AIGC workflow 不要求包含 `editing`；没有明确时间线剪辑动作时不得补入 `editing`。
- 已确认需要独立叙事或分镜规划时，分别使用 `structure`、`shots` 表达；固定模板展开保留在所属能力内部，媒体生成次数按实际能力确定。
- AIGC `processor` 的数量为 `0..N`，每个带 `promptContract` 的 processor 对应一份可独立执行的完整生成提示词。
- 默认采用最小可执行提示词分组：同一目标生成物、相同输入依赖且生成能力兼容时，把内容、动作、运镜、时序、声音和视觉包装约束合并到同一份合同。
- 只有存在独立目标生成物、前一生成物作为后一生成输入、已核验的能力不兼容边界，或用户明确要求独立中间产物时才拆分多个提示词合同；多个合同时每份都必须记录 `splitJustification`。
- 不加载任何可选子 Skill 时，workflow 仍拥有完整输入、执行规则、输出和验收方式。
- 额外子 Skill 必须记录用户确认，并拥有独立的 description、输入输出和适用边界。

## 分镜表规范

已按分类指引确定需要 `shots` 时，分镜内容按 `references/modules/shots.md` 实际写为 Markdown 表格，并在表前或模块输入中说明服务的叙事模块与内容单元。一个 workflow 可有多组 shots，每组表格位于各自的独立 reference；原子 shots 可在根入口或同包 reference 保存。固定镜头模板可在所属 processor 中按适合的形式组织。

使用生成器时，原子 `shots` 的根级或 workflow 的 `shots` 模块可传 `shotTable`，值为非空 Markdown 字符串（含表头、分隔行和内容行，不带代码围栏）。生成器在对应文件的 `## 分镜表` 原样输出；其他分类不使用此字段。为兼容旧输入，脚本不强制该字段，但 Creator 新生产的分镜内容应提供表格。使用 `Write` 时直接写同样的表格，无需保留生成器字段名。

## AIGC 生成规范

原子 `processor` Skill 可以在根级声明 `promptContract`；`workflow` 中的 `processor` 模块在自己的 reference 内声明 `promptContract`。其他分类不得声明该字段。

| 字段 | 规范等级 | 内容 |
| --- | --- | --- |
| `targetOutput` | MUST | 本次生成唯一、明确的目标产物 |
| `consumedStructureIds` | CONDITIONAL | 消费的 `structure` 模块 ID 数组；没有依赖时省略 |
| `consumedShotIds` | CONDITIONAL | 消费的 `shots` 模块 ID 数组；没有依赖时省略 |
| `positivePrompt` | MUST | 核心提示词模板，包含目标、内容和已定义的可替换变量；辅助数组仅补充增量约束 |
| `negativeConstraints` | CONDITIONAL | 已确认的避免事项数组；不代表工具支持负向参数 |
| `temporalAndMotion` | CONDITIONAL | 适用的时序、动作和运镜约束数组 |
| `continuityAndTransformation` | CONDITIONAL | 同一载体跨镜头移动、触发和形态变化的有序链 |
| `visualPackaging` | CONDITIONAL | 适用的光色、材质、特效和视觉包装约束数组 |
| `audioPlan` | CONDITIONAL | 已确认的声音约束数组；明确静音也是有效要求 |
| `referenceAssets` | CONDITIONAL | 实际参考资源的相对路径或语义用途数组；没有参考时省略 |
| `capabilityConstraints` | MUST | 与创作有关的适用范围、效果限制或已授权取舍，至少一项；不填写 API 操作说明 |
| `acceptanceCriteria` | MUST | 对目标生成物的可观察验收标准，至少一项 |
| `splitJustification` | CONDITIONAL | 同一 Skill 有两份及以上提示词合同时必填，说明真实的输出、依赖或能力边界 |

条件字段只在有相应依赖或约束时填写；省略等价于空数组，已提供时仍必须为数组。适用要求尚未确认时应先按 `references/aigc-prompting.md` 询问，不能以省略字段代替用户决策。

生成器将上述字段写成 `## AIGC 生成规范`，依次包含“生成目标”“输入与参考”（有内容时）“完整提示词模板”“能力边界”“验收标准”。`negativeConstraints`、`temporalAndMotion`、`continuityAndTransformation`、`visualPackaging`、`audioPlan` 的非空内容全部内联到完整模板，只保留一份，不再输出各维度的空栏目。用 `Write` 直接生产时遵守相同结构。校验器兼容已有的 `AIGC 提示词合同` 格式。

`referenceAssets` 同时用于创作输入说明和完整模板中的参考控制，必须写清包内路径、用途、保留项和可替换项。只声明该生成目标会消费的参考，可选项写明用户确认的条件；明确必须以适用资产为实际参考，不能用文字记忆替代。生成器保留这些语义，不从文件名猜测参考范围，也不声称参考已经完成技术绑定。

生成包保留提示词写法、风格、资产使用要求与验收依据，不追加 `skillResources`、`ref_*`、节点 ID、导入、提交、轮询等通用平台教程。接口和绑定方式由能力层提供，Creator 生产时自行核验，不复制到根入口、processor 或其他 reference。

`promptContract` 汇总本目标的完整创作内容：固定内容组织与镜头模板可直接写入，实际存在独立 `structure`、`shots` 时消费其方案，再合并兼容的运镜、时序、连续变形和包装约束。`continuityAndTransformation` 按身份锚点、空间路径、触发、形态变化和终态描述同一载体的一次连续表演，完整模板保留这一有序链。提示词分组按实际目标与必要依赖确定。

## 内容原则

- 用当前行为描述稳定合同。
- 根入口保持短而清晰，细节放入 `references/`。
- processor 保存用户创作知识；workflow 保存创作顺序、内容交接和用户特有的分支规则。若某步骤只剩工具调用与返回值转交，就不为它单独生成模块；通用操作协议不进入产出正文。
- 多个模块确有共享创作规则时，可增加同包 `references/creative-direction.md`，由根入口声明读取顺序、各模块显式消费；原子 Skill 可直接内联。共享规范不改变分类，不替代独立模块 reference，也不新增必填 JSON 字段或空栏目。
- 普通包交付前按 Creator 的 `references/semantic-review.md` 核对要求、模块交接、能力和资产；结构校验通过不等于语义一致或媒体运行验证通过。
- 在适用场景和能力边界中体现已确认的 `implementation_route`；范围选择不改变实现路线，分类和模块必须与路线一致。
- 单能力 Skill 表达一种能力分类；一个分类足以承担请求时不得生成 workflow。workflow 在一个包内表达至少两个不同分类及其必要编排。
- 长对话沉淀 Skill 时，只写可复用经验和可验证结果。
- 不写 trace、运行编号、临时路径、调试过程或模型思考。

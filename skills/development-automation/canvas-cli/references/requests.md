# 操作条件、请求执行与结果

`canvas` 使用 [SKILL.md](../SKILL.md#入口与输入) 定义的 Runtime 绝对入口。示例中的 ID、素材引用和 token 使用实际查询返回值；每次新写入分配唯一 requestId。

[command options](#command-options) · [check](#check) · [独立批量写入](#独立批量写入) · [batch](#batch) · [operation get](#operation-get) · [generation resubmit](#generation-resubmit) · [generation get](#generation-get)

## command options

查询执行指定操作所需的信息与参数要求，用于确定操作对象、准备参数和取得提交所需的校验凭证。具体返回内容取决于操作及查询条件：节点编辑可查询目标详情和状态凭证；生成操作可查询模型、参数选项及限制；朗读设置可查询可用音色。operation 必填，使用协议名；nodeId 使用已确认的实际目标。

### 目标与状态证据

```bash
canvas command options --operation nodes.rename --node-id role-id
canvas command options --operation node.setGenerationInput --node-id video-id
canvas command options --operation generation.resubmit --node-id video-id
```

普通编辑使用返回的 target.stateToken；返回 preconditions 的操作，使用其中与本次写入对应的凭证。target 提供当前节点详情，角色根还提供 descriptionNodeId、imageNodeId、voiceNodeId；编辑槽位时以该槽位 ID 查询对应操作。

| 操作 | 查询对象与结果 |
| --- | --- |
| nodes.rename 等节点编辑操作 | 提供 nodeId，获取目标详情与状态证据 |
| node.setGenerationInput / node.replaceMaterial | nodeId 必填，按实际媒体类型返回规则 |
| generation.resubmit | nodeId 必填，按需查询已保存输入和启动条件；提交时由 Host 管理版本校验 |
| image.add / video.add / audio.add | 可不提供 nodeId，读取模型目录与规范 |

多个操作或目标使用[批量查询](#批量查询)。证据绑定所查询的操作与目标，后续修改后需要重新取得。

### 模型、生成参数与音色

```bash
canvas command options --operation video.add
canvas command options --operation video.add --model model-id-from-options
```

无 nodeId 的 image.add/video.add/audio.add 查询返回模型规范。省略 model 返回模型候选；指定模型 ID（忽略大小写）返回 modelSchema，其中保留参数说明、默认值和 allOf 条件限制，source.toolId 标明适用的 generate_* 入口。字段沿用规范中的名称和单位，默认策略属于该入口；缺失的名称、说明或能力不补造。此结果用于了解模型，不提供画布写入凭证。search、limit 和 cursor 用于候选分页；模型详情完整返回。

带节点时，model 是 draftInput.input.model 的便捷写法，按画布模型 ID、其次显示名称精确匹配，忽略大小写。未找到或存在歧义时返回 availability=unavailable、resolution=none/multiple 及候选。同一请求同时提供 model 和 draftInput 中的模型时，两者必须指向同一个 canonical ID。

带节点且省略 model 时，结合节点已有输入及 draftInput 查询当前规则；尚未选择模型时，model 字段提供候选，needsInput 提示仍需选择的必填参数。已明确模型时直接查询该模型规则。

画布生成输入查询返回 fieldRules、resolvedValues、modeRules 和 preconditions。编辑可复用 constraintsToken 和 targetStateToken，target 提供当前节点详情。写入使用查询对应的 operation 与 canonical 模型 ID。generation.resubmit 默认直接提交 nodeId，由 Host 按节点已保存参数独立校验；需要限定为之前查询的版本时，可携带该操作返回的 preconditions。

fieldRules 提供参数类型、必填、默认值、候选、长度、数值范围及参考限制；modeRules 补充首尾帧等模式的参考数量和角色要求。resolvedValues 是本次解析使用的参数条件，默认值需显式填写到写入输入。规则或目标状态变化时重读；更改模式等联动选择后重新查询。规则描述的范围由 rulesScope 表达，实际提交仍会检查素材就绪及商业化条件。

复杂候选使用 JSON 文件或 stdin。options.json 示例：

```json
{
  "operation": "node.setGenerationInput",
  "nodeId": "video-id",
  "model": "model-id-from-options",
  "draftInput": {
    "input": {
      "fieldValues": { "resolution": "1080p" }
    }
  }
}
```

执行 `canvas command options --file options.json`。draftInput 是业务 input 的部分候选，候选中出现的 nodeId 必须与查询目标一致。model 也可填写在 draftInput.input.model 或 draftInput.generationInput.model 中。

按单个字段查询模型候选：

```bash
canvas command options --operation video.add --field-path /input/generationInput/model
```

fieldPath 使用返回的精确路径：编辑模型为 /input/input/model，创建模型为 /input/generationInput/model。search、limit 和 cursor 沿用当前分页规则，nextCursor 非空时继续翻页；complete=false 时不能断言候选不存在。

用户指定音色名称时，使用对应操作按名称或关键词搜索：

```bash
canvas command options --operation audio.setTtsVoice --node-id audio-id --search "<用户指定的音色名称>"
```

执行时将占位符替换为用户实际指定的音色名称或关键词，从搜索结果中选择与用户要求匹配的真实 voiceId，构造音色写入。此查询使用音色搜索接口，不带搜索词的空结果不代表整个音色库为空；批量查询时，每项音色查询同样填写 search。规则或目录不可用时，先恢复查询条件再继续依赖该结果的操作。

### 批量查询

多个操作、节点或模型可通过 queries 一次查询，各项独立传参。执行 `canvas command options --file -`，stdin 示例：

```json
{
  "queries": [
    { "operation": "node.setGenerationInput", "nodeId": "实际图片节点 A" },
    { "operation": "node.setGenerationInput", "nodeId": "实际图片节点 B" }
  ]
}
```

节点 ID 使用当前任务实际值，省略 model 时读取节点当前模型；需要切换模型时在对应项传入实际 model。各项还可携带自己的 draftInput、fieldPath、search、limit、cursor。根据 results[].query 和 index 对应目标，读取成功项 data.target 与 data.preconditions，将对应 targetStateToken、constraintsToken 放入该节点批量编辑项的 preconditions。不同项和不同操作的证据不能混用。需要候选参数联动校验时，在该项 draftInput 中一起传入。

已知多个目标的首次查询与冲突后的重读均使用 queries，合并当前需要读取的目标。`node.setGenerationInput` 返回的目标凭证允许位置和尺寸变化；节点内容、生成配置或所属关系变化会使其失效。其他编辑和素材来源继续使用各自的状态凭证。

成功项的证据可直接用于对应操作；失败项单独处理。查询不会冻结画布快照，后续写入仍逐项校验状态。

查询多个分类目录时可重复 --operation；查询同一分类的多个模型时可重复 --model；每项条件不同时使用 --queries 或文件：

```bash
canvas command options --operation image.add --operation video.add --operation audio.add
canvas command options --operation image.add --model model-a --model model-b
canvas command options --queries '[{"operation":"image.add","model":"image-model-id"},{"operation":"video.add","model":"video-model-id"}]'
```

跨分类的每项查询独立绑定 operation、model，以及该项需要的 nodeId、draftInput、search、limit、cursor 等字段。多 operation 搭配其他参数时使用 `--queries` 显式配对。同分类可重复 `--model`，其余参数共同用于这些模型。`--queries` 与其他 flags 互斥；文件/stdin 使用 `{"queries":[...]}`，与顶层单项字段互斥，每批 1–50 项。

单项 flags/文件保持原返回结构；queries（含仅一项）和重复 flags 返回 resultKind=query-batch。results 按输入顺序返回，每项包含从 0 开始的 index、完整 query、ok 和 data 或 error；参数、分页游标和写入凭证均以该项为准。结构不合法时整批拒绝，业务查询失败时逐项返回并保留其他结果。status 为 ok/partial/failed，部分或全部失败时退出码为 1；只重试失败项，availability=unavailable 的项也计为失败。

## check

检查命令参数是否有效，以及当前画布是否满足操作条件，包括目标节点是否存在、状态凭证是否有效、操作是否符合规则。传入完整操作请求；batch 会检查其中的各个步骤。仅检查，不实际修改画布；检查通过后，正式执行仍会重新校验当时的状态。

```bash
canvas check --file check.json
```

check.json：

```json
{
  "schemaVersion": 1,
  "requestId": "rename-1",
  "operation": "nodes.rename",
  "input": {
    "nodeId": "node-id",
    "title": "示例标题"
  },
  "preconditions": {
    "targetStateToken": "target-token"
  }
}
```

输入为待提交的完整写请求，operation 写领域操作名。返回 valid 和 issues；预检只检查当前快照，不预留状态、不代表已经提交。修正内容或证据后使用新的 requestId，实际写入仍会校验最新状态。

generation.resubmit 预检读取目标状态和当前模型约束；实际商业化鉴权在提交时执行，valid=true 不代表权益已经放行。

请求引用输入附件时，check 会读取本地素材并准备媒体元数据。check 或写入明确返回 `input_asset_metadata_pending`、retryable=true，表示本次尚未提交画布，元数据暂未就绪；可稍后以相同请求重试。若修改了内容或状态证据，使用新的 requestId。超时或响应丢失导致提交结果未知时，按 [operation get](#operation-get) 恢复。

## 独立批量写入

[批量创建](create.md#批量创建)和[独立批量编辑](edit.md#独立批量编辑)使用相同的请求身份与结果约定。它们一次 CLI 调用最多处理 32 项，每项使用对应命令的单节点 input 与 preconditions，独立校验和提交。

身份结构错误（如重复 itemId）在写入前拒绝。业务错误按项返回，一项失败后继续执行，已成功项保留。返回 items 与输入顺序一致，每项包含 itemId、requestId、status，以及 result 或 error；summary 汇总 succeeded、failed、pending。

| 整体 status | 含义 | 退出码 |
| --- | --- | --- |
| applied | 全部成功 | 0 |
| partial | 部分失败，成功项已保留 | 1 |
| failed | 全部失败 | 1 |
| pending | 至少一项待确认，优先于其他汇总状态 | 3 |

CLI 为每项生成稳定的 requestId。原样重试、重排或选取子集时，保持批次 requestId、itemId、输入及证据，已成功项恢复原结果。修改失败项的内容或证据时，只给该项分配新 itemId。

pending 或进程中断时，用回执中的逐项 requestId 执行 [operation get](#operation-get)，批次 ID 不能代替逐项 ID。回执丢失时可原样重跑恢复各项；未知提交不会自动重提。

check 接受相同的批量输入，逐项返回 valid，不提交。关联动作需要一起成功时使用 [batch](#batch)。

## batch

将相互依赖或必须一起完成的多个操作一并提交。目标和内容需事先明确，适用于以下情况：

- 后一步依赖前一步结果：例如创建角色节点后，将新角色加入资产整理组；加入时引用创建步骤返回的节点 ID。
- 多个操作必须一起完成：例如将节点从 A 分组移出，再加入 B 分组，避免只完成移出操作。

全部成功才生效；任一步失败，整批不生效。后一步通过 stepResult 引用前一步返回的节点 ID，具体格式见下方示例。

单个操作直接使用对应命令。多个节点各自改名等独立操作可以分别提交；同类操作处理多个独立目标且允许部分成功时，优先使用该命令支持的 `input.items`，见[独立批量写入](#独立批量写入)。

本轮已准备好请求内容时，优先一次 Shell 调用，并将下方完整请求序列化为 JSON 字符串填入工具的 `stdin` 字段。command 使用 Runtime 提供的绝对入口；stdin 作为工具参数传入。保留原 requestId 和完整输入用于结果恢复。需要保存或复用请求文件时使用 `canvas batch --file batch.json`。

```bash
canvas batch --file -
```

stdin 请求正文：

```json
{
  "schemaVersion": 1,
  "requestId": "text-group-1",
  "operation": "batch",
  "input": {
    "steps": [
      {
        "stepId": "a",
        "operation": "text.add",
        "input": {
          "title": "第一段",
          "text": "内容一"
        }
      },
      {
        "stepId": "b",
        "operation": "text.add",
        "input": {
          "title": "第二段",
          "text": "内容二"
        }
      },
      {
        "stepId": "group",
        "operation": "group.create",
        "input": {
          "title": "文案组",
          "nodeIds": [
            {
              "stepResult": {
                "stepId": "a",
                "field": "nodeId"
              }
            },
            {
              "stepResult": {
                "stepId": "b",
                "field": "nodeId"
              }
            }
          ]
        }
      }
    ]
  }
}
```

用于需要共同提交的关联动作，最多 32 步，按顺序在同一事务内执行，任一步失败整批不提交。stepId 唯一，operation 使用协议名；示例用前序创建结果组成普通分组。

生成使用 generation resubmit，可一次提交多个节点。编辑 batch 保证文档事务原子性；远端生成逐项跟踪，允许部分成功。

stepResult 只允许放在节点 ID 位置，只引用前序步骤公开的节点字段；resultFields 见具体命令 help。已有目标统一使用事务开始前的状态 token，新建目标使用前序结果引用。顶层与步骤的 nodeStateTokens 按 ID 合并，步骤值优先；其他条件按字段覆盖，仅传递给适用步骤。显式步骤条件必须适用于该操作。

CLI 对 `batch` 和 `check` 的 batch 请求执行发送前凭证检查：

| 步骤情况 | 合并后需要的凭证 |
| --- | --- |
| 操作已有节点 | 该节点的 nodeStateTokens；只有单目标且操作支持时可用 targetStateToken |
| 引用前序创建的节点或角色槽位 | 免旧状态 token |
| 通过 assetOrganizer.addMembers 的 nodeId 引用资产整理组 | 沿用输入 organizerId 的来源；已有资产整理组仍需状态 token |
| 通过 group.addMembers 的 nodeId 引用普通分组 | 沿用输入 groupId 的来源；已有普通分组仍需状态 token |
| node.setGenerationInput，或创建 text/image/video/audio 时提供 generationInput | constraintsToken，包括前序新建的目标 |

仅当顶层已提供所需凭证，或该步骤无需凭证时，步骤 preconditions 才可省略。不同操作、节点或生成配置的规则凭证分别使用对应 command options 的结果，按需在步骤内覆盖。以下两个步骤继承同一已有节点的状态，规则凭证来自该节点的 node.setGenerationInput 查询：

```json
{
  "schemaVersion": 1,
  "requestId": "edit-batch-1",
  "operation": "batch",
  "preconditions": {
    "nodeStateTokens": { "image-id": "target-token" },
    "constraintsToken": "rules-token"
  },
  "input": {
    "steps": [
      {
        "stepId": "prompt",
        "operation": "node.setGenerationInput",
        "input": { "nodeId": "image-id", "input": { "prompt": "用户确认的生成描述" } }
      },
      {
        "stepId": "rename",
        "operation": "nodes.rename",
        "input": { "nodeId": "image-id", "title": "用户确认的名称" }
      }
    ]
  }
}
```

ID 和 token 替换为实际查询结果。缺凭证时，CLI 在发送 HTTP 前返回 canvas_cli_invalid_arguments，退出码为 2；error.issues 提供 stepId、operation 和字段路径。Host 继续验证凭证有效性、目标当前状态和事务一致性。

同一已有目标的同种操作一批只执行一次。result 按 stepId 返回，issues 标明 stepId、operation 和字段路径。修正内容或状态证据后使用新的 requestId；原结果未知时先查询 operation get。

## operation get

查询已提交命令的执行状态和结果。使用原请求 ID（requestId）或操作 ID（operationId）；命令超时或未收到结果时，可用它确认之前的命令是否已执行成功，不重新执行命令。

```bash
canvas operation get --request-id request-1
```

查询原业务 requestId 或 operationId，恰好提供其中一个。该命令读取已有执行结果，不重新执行写入。pending、超时或响应丢失时先恢复原请求，不能通过换 ID 再写一次来猜测结局。

| 返回情况 | 退出码 | 处理 |
| --- | --- | --- |
| applied / noop | 0 | 报告已确认提交 / 无需修改 |
| pending / 发送后结果未知 | 3 | 保留原身份，继续查询 |
| 参数错误 / check valid=false | 2 | 按字段修正 |
| conflict / rejected | 1 | 重读并重新规划 / 处理拒绝原因 |

优先遵循 nextAction：query-operation 查询原请求；reread-and-replan 重读重组；correct-request 修正输入；restore-context 恢复执行上下文；verify-scope 核对工程和画布。修改目标、内容或 token 后分配新 requestId。

state_conflict 后按来源批量刷新：源素材用 get-media-history；编辑目标、待入组成员及现有容器用 command options。保留原选定的 resultRef，若该版本已不可用则停止使用该来源。所有 memberIds 对应的已有成员都需要 nodeStateTokens。已发生结构变更后，下一次写入重新取证；相同旧 token 改 requestId 或把 batch 拆成单条不会消除冲突。独立批量仅重试失败项，applied/noop 的项直接复用回执。

operation_not_found 只表示当前作用域无记录。核对原账号、实例、工程、画布、绑定代际和业务请求 ID；无法确认原结果时报告未知，停止自动重发。记录按作用域隔离，当前不承诺跨作用域检索或固定保留时长。超时、断连、服务重启都不能替代权威提交回执。

### 批量恢复

批量查询多个写请求时，执行 `canvas operation get --file requests.json`，文件内容为 `{"requestIds":["实际逐项请求 ID A","实际逐项请求 ID B"]}`。最多 32 个非空、唯一 ID，一次 CLI 调用按序查询；单项不存在或失败不阻止其他项恢复。使用 add / 编辑回执 items[].requestId，批次命名空间 ID 不能代替逐项 ID。

批量回执保留 items[].requestId、result、error 和 nextAction，summary 汇总 succeeded、failed、pending。所有项 applied/noop 时整体 status=ok；部分失败为 partial，全失败为 failed，有待确认项优先为 pending。退出码分别为 0、1、1、3；这里汇总的是操作结果，查询成功但操作被拒绝仍计入 failed。恢复沿用已有账本和提交回执，不重新执行写操作。

## generation resubmit

使用节点当前保存的生成参数，对画布中已有的图片、视频、文本或音频媒体节点重新提交生成。支持单节点和批量提交。支持空节点和已有内容节点；重新生成期间保留旧内容，成功后替换，失败保留旧内容。正在生成的节点须先查询原任务；角色使用实际槽位 ID。指定节点即可提交：

```bash
canvas generation resubmit --node-id image-id --request-id generation-1
```

Host 在首次预检时记录节点和规则版本，冻结实际生成参数，并在准备和鉴权后重新校验；过程中发生变化则停止提交。可按需查询 command options 检查启动条件。若明确要求使用之前查询的版本，可同时传入 --target-state-token 和 --constraints-token，Host 会严格校验。也支持完整请求文件或 stdin：

```json
{
  "schemaVersion": 1,
  "requestId": "generation-1",
  "operation": "generation.resubmit",
  "input": { "nodeId": "image-id" }
}
```

Host 接收请求后负责鉴权、上传、远端任务及画布写回；CLI 命令退出后继续执行，用户取消 Run 或会话释放会中止等待。相同 requestId 和完整内容只执行一次；相同 ID 改内容会冲突。同节点已有未确认生成时查询原请求。

### 一次提交多个节点

用户要求“批量生成”或“全部生成”时，先将范围解析为固定的节点清单，再通过一次 CLI 调用提交。默认只选择用户范围内待生成的节点；用户明确要求全部重新生成时才加入已有结果的节点。清单中的每项指定实际 nodeId，Host 分别管理其版本和生成参数。

```bash
canvas generation resubmit --file generation-batch.json
```

```json
{
  "schemaVersion": 1,
  "requestId": "generation-batch-1",
  "operation": "generation.resubmit",
  "input": {
    "items": [
      { "nodeId": "image-1" },
      { "nodeId": "image-2" }
    ]
  }
}
```

也支持 `--file -` 配合 Shell stdin。每批 1–50 项，同一节点只能出现一次；批量请求若需显式限定版本，把完整 preconditions 放在对应项中。整批预检和一次合并鉴权通过后，各节点并发执行。单节点请求及多个批次可同时接纳和执行。产品内 Agent 在当前工具轮完成后等待本轮生成结果，需要并行的独立任务应在同一工具轮提交或使用批量请求。提交准备阶段保持 starting；不要重复提交已有在途请求的节点。每项沿用被冻结的生成参数，实际写回前检查目标是否变化。

批量生成允许部分成功，已成功项不回滚。重复提交相同 requestId 与内容只查询原批次。重启后仅查询原任务或原提交回执；尚未派发的项返回 failed，已成功项不再执行。需要补跑时，仅对已确认失败的项确认当前已保存配置，用新的 requestId 提交。

## generation get

查询已提交任务的生成进度，以及生成结果是否已更新到对应的画布节点。生成服务产出素材后，还需将图片、视频或音频更新到目标节点；只有生成完成且节点更新已确认，才能报告成功。

```bash
canvas generation get --request-id generation-1
```

单节点查询返回原 requestId、nodeId、taskIds、state、terminal，以及已有的结果和画布提交回执。批量查询返回 nodeIds，result.items 提供逐项 executionId、taskIds、state 和结果，result.summary 汇总各状态数量。批次 state=succeeded 表示全部成功；failed 表示全部已结束且至少一项失败；unknown 表示仍有未确认项，需查询原请求。operation get 也可按该 requestId 恢复查询。

| state | 含义与处理 |
| --- | --- |
| starting | Host 已记录请求，由运行时继续跟踪，尚不能报告远端任务已提交 |
| running | 远端任务已接纳，由运行时继续跟踪 |
| succeeded | 生成成功且画布回执为 applied / noop |
| failed | 执行前拒绝、远端失败或目标变化导致写回被拒绝，按原因处理 |
| unknown | 接纳、生成或画布提交结果待确认，保留原身份并核对任务及画布 |

starting、running 的退出码为 0，表示命令受理；unknown 为 3，failed 为 1。退出码 0 不表示生成完成。

汇报时以最新查询的业务回执为准：`starting` 只能报告“提交待确认”，附原 requestId；不能表述为“提交成功”“已进入远端队列”或“已受理待生成”。批量请求逐项核对 state 与 taskIds，部分节点有 taskId 不代表全部已提交。若本轮在确认前结束，明确说明待确认；只有实际安排了后续查询机制，才承诺自动跟进。

### 跟踪与恢复

产品内 Agent 提交生成后，CLI 同步返回回执并退出；运行时在下一次模型调用前保存 continuation 并等待，Host 继续生成和更新画布。终态结果以独立的 `custom-agent.generation-completion.v1` 事件交给 Agent，再继续原任务；等待期间无需反复调用 `generation get`，也不消耗模型轮次。批量请求等待全部项目结束，并逐项保留成功结果与失败原因。

`nextAction=query-generation` 保留手动查询入口：CLI 外部调用者或需要核实时，使用原 requestId 查询。自动等待最长 30 分钟；到期事件中的 `timed_out` 表示等待到期，任务可能仍在运行，不能当作生成失败或重新提交的依据。`unknown` 和 `verify-generation` 都要求根据原 requestId、taskIds 核对产品任务与画布。

同一作用域内，Host 重启后查询持久化的原任务句柄或画布提交回执，目标与生成时一致时可继续写回。目标删除、配置或内容变化时停止写回；原任务或提交结果仍无法确认时保持 unknown，不创建新任务。

失败时读取 error 的 stage、details、causes 和 requestId。鉴权拒绝先在产品中处理权益；确认原请求为 failed 后，重新查询状态与规则证据，再使用新的 requestId 提交。

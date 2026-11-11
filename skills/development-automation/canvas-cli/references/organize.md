# 整理节点

`canvas` 使用 [SKILL.md](../SKILL.md#入口与输入) 定义的 Runtime 绝对入口。示例中的 ID、素材引用和 token 使用实际查询返回值；每次新写入分配唯一 requestId。

[图片与资产混合整理](#图片与资产混合整理) · [asset-organizer create](#asset-organizer-create) · [asset-organizer add-members](#asset-organizer-add-members) · [asset-organizer remove-members](#asset-organizer-remove-members) · [group create](#group-create) · [group add-members](#group-add-members) · [group remove-members](#group-remove-members) · [group dissolve](#group-dissolve)

资产整理组组织资产卡，普通分组组织画布节点。先按用户所需结构选择命令；成员可通过重复参数或 JSON 数组一次传入。

写入结果以 status 为准：applied 为已确认提交，noop 为无需修改。pending、响应丢失或 conflict 按 [operation get](requests.md#operation-get) 处理；继续编辑前通过 [command options](requests.md#command-options) 获取对应操作的新状态证据。

## 图片与资产混合整理

用户要求将纯图片，或图片与已有资产一起组成资产整理组、加入已有资产整理组时，按以下流程准备成员。素材理解和提问由 Agent 调用工具完成，类型确定后使用 CLI 写入。

### 确认输入与类型

1. 根据用户引用、当前选择及节点详情逐项盘点：已有角色、角色组、场景、道具资产直接复用；普通图片和图片附件需要先确定资产类型。记录每个来源到目标成员的对应关系，已有资产按节点实例保留，不因共享 assetId 或图片资源而合并。确认是新建资产整理组还是加入哪个已有组；目标有歧义时通过 questions 确认。
2. 用户已明确每张图的用途（角色、场景或道具）时直接采用，包括用户明确作用于整批图片的类型要求。“把这些图整理一下”只确定整理动作，没有确定资产类型。
3. 对未确定类型的图片，优先复用能对应本张图及版本的已有素材理解事实；事实不足时调用 AnalyzeAsset。assets[].asset_id 使用当前输入或资产查询返回且已确认对应源图的 AssetLibrary UUID，不用画布 nodeId、URL 或 sourceRef.resultRef 代替。必要时通过前台 Shell 的 hubcli asset list / hubcli asset get 核对资产信息，不能仅凭同名候选认定对应关系；无法确定图片身份或素材不可读时说明具体缺口，通过 questions 请用户指定用途或决定暂不添加该图。
4. AnalyzeAsset 图片输入不传 ranges；将本轮必要图片合并提交，遵循当前工具批量上限（overview 最多 64 项）。在各项 image_query 中带上用户整理目标，询问主要可见主体、适合作为角色／场景／道具的依据，以及无法确定或存在多种用途的情况。读取该图 overview.sections 中的事实和未知，只有证据足以支持明确用途时才选定类型。同一素材的理解可以复用，但保留各引用实例及各自用户用途。
5. 主体无法辨认、多人或多物且目标未定、角色与场景等用途均合理、结果自相矛盾或缺少有效画面事实时，必须调用 questions，收到明确回答后再转换。不要用模型自报置信度代替依据，也不为提高置信度反复重查同张图。partial 时复用有效结果，仅针对未解决图片提问。

提问使用实际图片名称，并在重名时补充引用序号或节点 ID；题干说明具体歧义，single_choice 提供相关类型选项并设置 allow_custom_input=true。按当前 questions 上限（每次最多 4 题）合并未决问题，已明确的图片不再询问。例如图片同时包含人物和房间时：

```json
{
  "questions": [{
    "stem": "图片「客厅人物」同时包含人物和房间，你希望作为哪类资产？",
    "question_type": "single_choice",
    "options": ["角色", "场景", "暂不添加这张图"],
    "allow_custom_input": true
  }]
}
```

等待回答期间先保留准备结果，整批成员类型确定后再执行创建与入组。取消、未回答不等于确认；用户选择暂不添加时只排除对应图，其余继续。所有图片均被排除且没有已有资产时，不创建空组。

### 创建资产并入组

默认通过 sourceRef 复用原图资源创建新资产卡，保留原图节点；名称、描述和音色按已取得的业务信息填写，可选字段缺失时省略。图片分类只决定资产类型，不自动补写角色背景或生成提示词。

| 确定类型 | 创建动作 | 图片引用位置 |
| --- | --- | --- |
| 角色 | characterGroup.add | input.image.sourceRef，入组使用角色根 nodeId |
| 场景 | image.add，input.assetType=scene | input.content.kind=material，input.content.material.sourceRef |
| 道具 | image.add，input.assetType=prop | input.content.kind=material，input.content.material.sourceRef |

画布图的 sourceRef 复制 get-media-history 返回的指定版本；附件使用当前任务中已就绪的 sourceRef.assetId。完整格式见[素材引用](create.md#素材引用)及[从已有图片创建角色卡](create.md#从已有图片创建角色卡)。用户明确要求直接修改原图节点分类时，场景／道具可使用 [image set-asset-type](edit.md#image-set-asset-type)，随后将该节点入组。

使用 [batch](requests.md#batch) 将创建资产与 assetOrganizer.create / assetOrganizer.addMembers 组合提交。memberIds 中已有资产使用真实节点 ID，新资产使用前序创建步骤的 stepResult.nodeId；已有资产整理组和已有成员携带事务开始前查询的 nodeStateTokens。已属于目标组的成员保留原状；其他组内成员按用户确认的迁移范围先移出，再加入目标组。

下面示例将两张已确定为角色、场景的输入图片与一个已有资产一起加入现有资产整理组。所有占位 ID、UUID 和 token 替换为实际查询值，优先通过 `canvas batch --file -` 提交，并将完整 JSON 序列化后传入 Shell 工具的 stdin 字段，一次调用完成：

```json
{
  "schemaVersion": 1,
  "requestId": "organize-images-1",
  "operation": "batch",
  "preconditions": {
    "nodeStateTokens": { "organizer-id": "organizer-token", "existing-card-id": "card-token" }
  },
  "input": {
    "steps": [
      {
        "stepId": "role",
        "operation": "characterGroup.add",
        "input": { "image": { "sourceRef": { "assetId": "角色图片的实际附件 UUID" } } }
      },
      {
        "stepId": "scene",
        "operation": "image.add",
        "input": {
          "assetType": "scene",
          "content": { "kind": "material", "material": { "sourceRef": { "assetId": "场景图片的实际附件 UUID" } } }
        }
      },
      {
        "stepId": "organize",
        "operation": "assetOrganizer.addMembers",
        "input": {
          "organizerId": "organizer-id",
          "memberIds": [
            "existing-card-id",
            { "stepResult": { "stepId": "role", "field": "nodeId" } },
            { "stepResult": { "stepId": "scene", "field": "nodeId" } }
          ]
        }
      }
    ]
  }
}
```

新建组时将最后一步改为 assetOrganizer.create，省略 organizerId 及其 token；纯图片输入省略 existing-card-id 及其 token。batch 最多 32 步，超过时按“每批创建并入组”分批，首批创建的组供后续批次使用，并在各批前刷新已有节点证据；分批仅保证每批原子性。以真实回执汇总已入组成员和待处理项，pending 时先恢复请求结果再续跑。

## 查询角色集合

character-set 组织同一角色的多个形态，每个形态是 character-group，内部包含描述、形象和音色槽位。

根据上下文或当前选择确定集合 ID，通过 `command options --operation characterSet.dissolve --node-id character-set-id` 读取集合详情；target.childIds 表示直接成员。需要编辑多个角色状态时，通过 command options 的 queries 一次取得对应角色卡及其槽位 ID，operation 使用实际要执行的操作。仅查询不会解散集合。

## character-set create

```bash
canvas character-set create --title '主角' --member-ids role-a --member-ids role-b --node-state role-a token-a --node-state role-b token-b --request-id character-set-1
```

至少一个成员且不能重复，成员必须是结构完整的 character-group，全部位于画布根级或同一个健康的资产整理组内。结构完整表示槽位结构有效，允许槽位内容未填充。已有成员携带查询得到的 nodeStateTokens。title 可选，省略时由领域操作命名；集合布局与形态顺序由领域操作维护。

创建角色卡并组合为集合可通过 `canvas batch --file request.json` 一次提交。以下展示步骤结构，角色名称和描述应使用用户已确认内容，完整请求封装见 [batch](requests.md#batch)：

```json
{
  "schemaVersion": 1,
  "requestId": "character-set-batch-1",
  "operation": "batch",
  "input": {
    "steps": [
      { "stepId": "form-a", "operation": "characterGroup.add", "input": { "title": "形态甲" } },
      { "stepId": "form-b", "operation": "characterGroup.add", "input": { "title": "形态乙" } },
      {
        "stepId": "set",
        "operation": "characterSet.create",
        "input": {
          "title": "主角",
          "memberIds": [
            { "stepResult": { "stepId": "form-a", "field": "nodeId" } },
            { "stepResult": { "stepId": "form-b", "field": "nodeId" } }
          ]
        }
      }
    ]
  }
}
```

新建目标的 stepResult 引用免旧状态 token；混入已有角色卡时，为这些卡片补齐事务开始前的 nodeStateTokens。后续步骤可通过 set 的 stepResult.nodeId 引用集合。

## character-set dissolve

```bash
canvas character-set dissolve --character-set-id character-set-id --target-state-token set-token --request-id dissolve-character-set-1
```

使用查询得到的集合 stateToken，也可用 `--node-state` 指定。解组保留角色卡及其槽位，成员返回集合原来的父级，移除集合本身及连接到集合的连线。batch 的 characterSetId 支持前序创建步骤的 stepResult.nodeId。

## asset-organizer create

使用已确认的资产节点创建资产整理组。输入包含普通图片或图片附件时，先按[图片与资产混合整理](#图片与资产混合整理)确认资产类型并创建对应资产节点。全部成员已存在时，直接调用本命令，通过 memberIds 一次传入；成员数量不改变这是一项创建操作的语义。需要先创建资产节点，再引用新节点入组时，使用上方[创建资产并入组](#创建资产并入组)的多步骤 batch。

```bash
canvas asset-organizer create --title '成片资产' --member-ids card-a --member-ids card-b --node-state card-a token-a --node-state card-b token-b --request-id organizer-1
```

memberIds 至少提供一个成员，每个已有成员携带对应的 nodeStateTokens；示例中的 --node-state 后依次是成员 ID 和其状态 token。允许成员卡片缺少物料。

成员较多时使用 stdin，通过一次 Shell 调用执行：

```bash
canvas asset-organizer create --file -
```

将以下完整请求序列化为 JSON 字符串，传入 Shell 工具的 stdin 字段；成员 ID、token 和 requestId 替换为本次实际值：

```json
{
  "schemaVersion": 1,
  "requestId": "organizer-1",
  "operation": "assetOrganizer.create",
  "preconditions": {
    "nodeStateTokens": { "card-a": "token-a", "card-b": "token-b" }
  },
  "input": {
    "title": "成片资产",
    "memberIds": ["card-a", "card-b"]
  }
}
```

创建结果提供组 nodeId。名称可通过 `--title` 或 JSON 的 `input.title` 在创建时设置，省略时自动命名；batch 中的 assetOrganizer.create 同样支持 input.title。

## asset-organizer add-members

向已有资产整理组加入根层级的角色、场景或道具节点，保留资产整理组 ID、名称及原有成员，并重新排布。输入包含普通图片或图片附件时，先按[图片与资产混合整理](#图片与资产混合整理)确认资产类型并创建对应资产节点，再加入目标资产整理组。

```bash
canvas asset-organizer add-members --organizer-id organizer-a --member-ids card-b --node-state organizer-a organizer-token --node-state card-b member-token --request-id organizer-add-1
```

通过 command options 分别查询资产整理组与目标成员的状态，携带全部 nodeStateTokens。memberIds 可重复传入多个成员；已属于其他组的卡片需先移出原组。返回现有资产整理组的 nodeId。

## asset-organizer remove-members

将指定直接成员移回画布根层级，保留节点内容和引用。资产整理组仍有成员时，将移出的卡片放到组外右侧空闲位置，与资产整理组及其他节点保持间距，并重新排布剩余成员。

```bash
canvas asset-organizer remove-members --organizer-id organizer-a --member-ids card-b --node-state organizer-a organizer-token --node-state card-b member-token --request-id organizer-remove-1
```

资产整理组与目标成员均需携带最新 nodeStateTokens。移出最后一个成员时移除空组容器及连接该容器的连线，保留成员及其连线。返回 memberIds 和 organizerRemoved。每次操作支持整体撤销，也可在 batch 中与其他编辑组合。

## storyboard create

将至少两个根级、未归组的图片或视频节点创建为分镜组；创建时按画布位置从上到下、从左到右排序。

```bash
canvas storyboard create --member-ids video-a --member-ids video-b --node-state video-a token-a --node-state video-b token-b --request-id storyboard-1
```

返回组 nodeId。已有成员均需携带最新 nodeStateTokens；创建后可使用 rename 修改名称。

## storyboard add-members

```bash
canvas storyboard add-members --storyboard-id storyboard-a --member-ids video-c --node-state storyboard-a group-token --node-state video-c video-token --request-id storyboard-add-1
```

将根级图片或视频按输入顺序追加到组尾，保留分镜组 ID、内容和原有顺序，并更新布局。已在目标组内的成员不重复添加；其他组的成员需要先移出。组与所有目标成员均需携带最新 nodeStateTokens。

## storyboard remove-members

```bash
canvas storyboard remove-members --storyboard-id storyboard-a --member-ids video-c --node-state storyboard-a group-token --node-state video-c video-token --request-id storyboard-remove-1
```

将直接成员移到画布根级、分镜组右侧，保留媒体内容及成员连线，重排剩余成员。最后一个活动成员移出时移除空组容器及连接容器的连线。返回 memberIds 与 storyboardRemoved。组与成员均需携带最新 nodeStateTokens。

## storyboard dissolve

```bash
canvas storyboard dissolve --storyboard-id storyboard-a --target-state-token group-token --request-id storyboard-dissolve-1
```

保留全部成员及其画布位置，移除分镜组容器和连接容器的连线。上述操作支持撤销和 batch；batch 中 storyboardId 与 memberIds 可引用前序创建步骤的 stepResult.nodeId，已有节点仍需事务开始前的状态凭证。

## group create

创建普通分组。

```bash
canvas group create --title '文案组' --node-ids text-a --node-ids text-b --node-state text-a token-a --node-state text-b token-b --request-id group-1
```

nodeIds 为已有成员，每个成员提供对应状态证据，title 可选。创建结果的 nodeId 可供 [batch](requests.md#batch) 后续步骤引用。多个成员组成一个组属于一次领域操作。

## group add-members

向普通分组添加节点，保留分组 ID、名称及节点内容。目标须为画布根级的普通分组；成员须为画布根级节点或该组的直接成员。已在组内的节点保持原状；其他组内的节点需先移出原组。普通分组不能作为成员加入，避免形成嵌套。节点还需满足画布已有的所属约束，例如角色节点不能嵌套到普通分组中；约束不满足时整次操作回滚。

```bash
canvas group add-members --group-id group-id --member-ids node-id --node-state group-id group-token --node-state node-id node-token --request-id group-add-1
```

先通过 `command options --operation group.addMembers --node-id 实际节点ID` 分别查询分组及目标成员的状态，使用 `--node-state` 传入各自的 stateToken。多个成员重复 `--member-ids`，每次支持 1–128 个不同节点。添加后保持各节点的绝对位置，调整分组边界以包含全部成员。返回分组 nodeId。

## group remove-members

将普通分组的直接成员移回画布根级，保留节点内容和节点连线。目标须为画布根级的普通分组；仍有成员时，移出的节点放到组外右侧，剩余成员保持绝对位置并更新分组边界。移出最后一个成员时，保留成员绝对位置，移除空分组及连接空分组的连线。

```bash
canvas group remove-members --group-id group-id --member-ids node-id --node-state group-id group-token --node-state node-id node-token --request-id group-remove-1
```

分组及所有目标成员均需携带最新 nodeStateTokens；多个成员重复 `--member-ids`，每次支持 1–128 个不同节点。返回 memberIds 和 groupRemoved（是否移除了空分组）。成员增减均支持撤销及 batch；添加成员返回的 nodeId 可作为后续步骤的分组 ID。

## group dissolve

解散普通分组，保留成员。

```bash
canvas group dissolve --group-id group-id --request-id request-1 --target-state-token target-token
```

解散指定普通分组，保留组内节点，所属关系和位置由领域操作处理。groupId 使用查询得到的普通组 ID，并携带该组的状态证据；资产整理组成员变更不使用该命令。

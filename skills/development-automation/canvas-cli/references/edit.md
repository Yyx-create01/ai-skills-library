# 编辑节点与生成输入

`canvas` 使用 [SKILL.md](../SKILL.md#入口与输入) 定义的 Runtime 绝对入口。示例中的 ID、素材引用和 token 使用实际查询返回值；每次新写入分配唯一 requestId。

[rename](#rename) · [move](#move) · [text set-content](#text-set-content) · [replace-material](#replace-material) · [image set-asset-type](#image-set-asset-type) · [set-generation-input](#set-generation-input) · [audio set-sub-type](#audio-set-sub-type) · [audio set-tts-voice](#audio-set-tts-voice) · [audio set-speech-rate](#audio-set-speech-rate)

## 编辑约定

目标、槽位、来源和范围明确时直接执行；有歧义时先确认实际对象，候选使用真实名称、所属组或 ID 区分，取得回复后再继续对应修改。

使用 [command options](requests.md#command-options) 获取对应操作的目标详情与状态证据。角色名称作用于根节点；描述、形象和音色作用于 target 返回的 descriptionNodeId、imageNodeId、voiceNodeId，并以槽位 ID 查询对应编辑操作的证据。

写入结果以 status 为准：applied 为已确认提交，noop 为无需修改。待确认或冲突按 [operation get](requests.md#operation-get) 处理；继续编辑时获取下一操作所需的新证据。多个独立目标的同类操作见[独立批量编辑](#独立批量编辑)。

## rename

修改指定画布节点的名称，使用 nodeId 指定节点、title 提供新名称。

```bash
canvas rename --node-id node-id --title '示例标题' --request-id request-1 --target-state-token target-token
```

nodeId 指定实际目标，title 是写入的新名称。修改角色名称时使用角色根 ID。

## move

修改节点在画布中的位置，x/y 使用相对于父节点的坐标，保持节点的所属关系。

```bash
canvas move --node-id node-id --x 100 --y 200 --target-state-token target-token --request-id move-1
```

x/y 使用目标父节点的相对坐标，操作保持所属关系。flags 展示单节点移动；多节点使用 input.items 和 preconditions.nodeStateTokens 的完整 JSON。移动不承接资产整理组成员增删。

## text set-content

修改指定文本节点的内容，包括角色中的描述子节点。nodeId 指定要修改的文本节点；修改角色描述时使用角色的 descriptionNodeId。

```bash
canvas text set-content --node-id node-id --text '示例文本' --request-id request-1 --target-state-token target-token
```

text 覆盖原内容，空字符串表示显式清空。角色描述使用 descriptionNodeId，状态证据对应 text.setContent。

## replace-material

替换图片、视频或音频节点的素材并保留历史，类型由目标 nodeId 确定。

```bash
canvas replace-material --file replace-material.json
```

replace-material.json：

```json
{
  "schemaVersion": 1,
  "requestId": "request-1",
  "operation": "node.replaceMaterial",
  "input": {
    "nodeId": "target-id",
    "material": {
      "sourceRef": {
        "nodeId": "source-id",
        "resultRef": "result-ref",
        "stateToken": "source-token"
      }
    }
  },
  "preconditions": {
    "targetStateToken": "target-token"
  }
}
```

保留目标节点身份和旧素材版本。源素材类型须与目标匹配，sourceRef 可引用画布素材版本或当前任务输入附件，格式及适用范围见[素材引用](create.md#素材引用)。

使用目标槽位最新的 stateToken。提交确认表示画布权威状态已经更新，下游渲染进度按实际状态反馈。角色形象使用 imageNodeId，音色素材使用 voiceNodeId；角色根节点不能直接替换。

多个独立目标使用本命令的 input.items；关联替换要求共同提交时使用 [batch](requests.md#batch)。

## image set-asset-type

用于用户明确要求修改已有图片节点分类的场景，保留该节点 ID，将其分类设为场景或道具。用户提供原图并要求新建资产卡时，使用 [add image 创建新卡](create.md#从已有图片创建场景或道具卡)，保留原图并复用其图片资源。

```bash
canvas image set-asset-type --node-id node-id --asset-type scene --request-id request-1 --target-state-token target-token
```

将图片节点标记为 scene 或 prop，使用真实 image 节点 ID。角色的形象槽位仍属于角色结构；创建角色卡使用 add character-group。

## set-generation-input

编辑指定节点当前支持的生成输入，保留省略的设置。

```bash
canvas set-generation-input --file set-generation-input.json
```

set-generation-input.json：

```json
{
  "schemaVersion": 1,
  "requestId": "request-1",
  "operation": "node.setGenerationInput",
  "input": {
    "nodeId": "node-id",
    "input": {
      "prompt": "示例提示词"
    }
  },
  "preconditions": {
    "targetStateToken": "target-token",
    "constraintsToken": "rules-token"
  }
}
```

保存生成输入，至少提供一个输入字段。省略字段保留现有值，fieldValues 按键合并，references 整体替换，[] 显式清空引用；prompt 空字符串清空文本，fieldValues 单键清空须符合产品允许值。模型切换校验合并后的配置。先查询 command options，再携带目标 stateToken 和 constraintsToken；约束变化时重读并分配新请求 ID。用户要求生成新内容时，保存成功后查询 generation.resubmit 的当前规则和状态证据，再调用 [generation resubmit](requests.md#generation-resubmit)。

动态选项的 draftInput 填本例 input 对象；查询 operation=node.setGenerationInput，并携带目标 nodeId。字段路径按完整写请求使用 /input/input/model，候选由 command options 返回。

`node.setGenerationInput` 的目标凭证保护节点内容、生成配置和所属关系，允许位置与尺寸变化；同组其他图片改画幅触发布局重排后可继续使用该凭证。必须从该操作的 command options 返回值取得 targetStateToken，其他操作或素材历史的凭证不通用。单项写入、check 和 batch 中的该操作遵循相同规则，constraintsToken 仍校验当前模型约束。

| 目标类型 | 输入差异 |
| --- | --- |
| text | 当前只支持 prompt；正文使用 text set-content |
| image | prompt、model、fieldValues、references 按当前模型规则校验 |
| video | 同上，引用还可包含 frameRole: first / last |
| audio | prompt、model、fieldValues、references 按当前模型规则校验；音色目录选择使用 audio set-tts-voice |

视频首帧参考：在完整请求的 input.input.references 中放入 `[{"sourceRef":{"nodeId":"source-id","resultRef":"result-ref","stateToken":"source-token"},"frameRole":"first"}]`，替换为真实来源和证据。非视频目标提供 frameRole 会被拒绝，模型仍须支持该参考。

服务端根据真实目标类型校验。角色根或分组等不支持类型会被拒绝，角色须使用实际槽位 ID。check、独立写入和 batch 采用相同的类型与规则校验。

## audio set-sub-type

设置音频节点的生成子类型，通过 subType 指定音频用途。

```bash
canvas audio set-sub-type --node-id node-id --sub-type music --request-id request-1 --target-state-token target-token
```

subType 支持以下取值，也可通过 `canvas audio set-sub-type --help` 查看枚举：

| subType | 用途 |
| --- | --- |
| music | 音乐 |
| sound_effect | 音效 |
| speech | 文本朗读（TTS） |
| voice | 配音（video_dubbing） |

切换到 speech 以外的子类型会清空 ttsVoice；切到 speech 保留当前音色字段，不自动选择新音色。

## audio set-tts-voice

设置或清除音频节点的朗读音色。设置音色时节点须为 speech（文本朗读）类型，voiceId 使用当前产品音色目录的查询返回值。

```bash
canvas audio set-tts-voice --file audio-set-tts-voice.json
```

audio-set-tts-voice.json：

```json
{
  "schemaVersion": 1,
  "requestId": "request-1",
  "operation": "audio.setTtsVoice",
  "input": {
    "nodeId": "node-id",
    "voice": {
      "voiceId": "voice-id-from-options"
    }
  },
  "preconditions": {
    "targetStateToken": "target-token"
  }
}
```

用户指定音色名称时，先用 `command options --operation audio.setTtsVoice --node-id audio-id --search "<用户指定的音色名称>"` 按名称或关键词搜索；执行时将占位符替换为用户实际指定的名称或关键词，选择匹配的真实 voiceId。不带搜索词的空结果不代表整个音色库为空；批量查询时，每项音色查询同样填写 search。设置非空音色时目标必须为 speech 子类型，否则返回 INVALID_TTS_VOICE。voice: null 表示用户明确要求清空；选项缺失时不默认清空。这个设置使用音色目录身份，音频物料替换使用 replace-material 与 sourceRef。

## audio set-speech-rate

设置音频节点的朗读语速。节点须为 speech（文本朗读）类型且已选择朗读音色；本命令仅修改设置，不发起生成。

```bash
canvas audio set-speech-rate --node-id node-id --speech-rate 0 --request-id request-1 --target-state-token target-token
```

speechRate 范围为 -50 至 100，0 为正常语速。目标必须是 speech 子类型且已经选择 ttsVoice，否则返回 TTS_VOICE_REQUIRED。

## 独立批量编辑

rename、text set-content、replace-material、set-generation-input、image set-asset-type、audio set-sub-type、audio set-tts-voice、audio set-speech-rate 支持 input.items。一次 CLI 调用最多 32 项，顺序独立提交，一项失败后继续，成功项保留。例如执行 `canvas rename --file request.json`：

```json
{
  "schemaVersion": 1,
  "requestId": "rename-many-1",
  "operation": "nodes.rename",
  "input": {
    "items": [
      { "itemId": "first", "input": { "nodeId": "实际节点 A", "title": "主角" }, "preconditions": { "targetStateToken": "A 的状态证据" } },
      { "itemId": "second", "input": { "nodeId": "实际节点 B", "title": "配角" }, "preconditions": { "targetStateToken": "B 的状态证据" } }
    ]
  }
}
```

每项使用该命令的单节点 input 和 preconditions。set-generation-input 每项还需 constraintsToken；素材替换保留各自的来源证据。多个目标可通过 [command options 批量查询](requests.md#批量查询) 获取条件，按 query 对应填入每项，避免混用证据。

已知多个目标时，使用一次 `command options --file -` 的 `queries` 获取全部条件；部分失败后也只对失败目标合并重读，再以新 requestId 提交修正后的请求。成功项保持原状。

缺失目标 ID 或重复 nodeId 在任何写入前拒绝。父子节点、素材来源与目标之间可能互相影响；后续项证据失效时返回该项冲突，不自动刷新后写入。要求关联操作一起成功时使用 [batch](requests.md#batch)。

状态汇总、逐项身份、重试和预检见[独立批量写入](requests.md#独立批量写入)。move 的多节点输入属于同一次布局操作，见 [move](#move)。

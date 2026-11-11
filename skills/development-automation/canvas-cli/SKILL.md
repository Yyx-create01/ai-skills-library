---
name: canvas-cli
description: Canvas 画布节点或卡片的关系查询与原子操作、AI成片资产整理组及其成员的确定性管理，或已有 AIGC媒体节点的直接重抽与改参重提交时使用。支持查询连线、引用、当前选择和素材历史，以及基于已确定内容或素材创建、替换、移动、重命名、分组和整理节点；不负责成片资产的创作设计、生成规划或完整组合交付。本 Skill 可操作剪辑草稿等画布节点本身，但不处理其内部的素材筛选、剪切编排、粗剪精剪、轨道编辑、字幕、特效、包装和去水词等传统剪辑操作
---

# 画布操作

先完成本 Skill 及所需参考的加载，再执行依赖其说明的命令。按下方任务索引读取相关命令参考；具体 flags、字段类型和枚举以当前命令的 help 为准。

## 入口与输入

通过 Shell Tool 前台执行 Runtime 提供的绝对入口：`bun "<skill-root>/scripts/main.mjs"`。下文 `canvas` 代表这一前缀。命令目录是静态的，实际执行范围由 Runtime 当前工程授权决定。

每次 Shell 调用只执行一条直接命令，例如 `bun "<skill-root>/scripts/main.mjs" document get-document-properties`。Runtime 据此注入当前调用的服务地址和临时凭证；命令中不要添加管道（如 `| head`）、重定向（如 `2>&1`）、`cd &&` 或其他命令串联。查询结果通过分页参数控制数量。收到 `canvas_cli_unsupported_shell_syntax` 表示尚未启动，应按直接命令格式修正后重试。

少量标量使用命名参数；素材引用、嵌套输入和事务仅在当前 Shell run schema 支持前台 stdin 时使用 `--file -` 配合前台 Bash / PowerShell 的通用 `stdin` 字段，一次工具调用直接提交 JSON。stdin 是 UTF-8 JSON 字符串，上限 256 KiB（UTF-8 字节），执行器写入后关闭输入流。macOS 当前不支持前台 stdin；该平台或需要保存/复用请求时，先用 Write 创建 JSON 文件，再使用 `canvas <command> --file request.json`。文件/stdin 与业务 flags 互斥。查询输入是参数对象；写入输入是包含 schemaVersion、requestId、operation、input 及所需 preconditions 的完整请求。

支持前台 stdin 的 Shell 工具参数示例：`{"command":"bun \"<skill-root>/scripts/main.mjs\" batch --file -","stdin":"完整请求 JSON 字符串"}`。JSON 放在 stdin 字段，command 中只保留直接命令，不使用 heredoc。

复用画布素材时批量查询媒体历史取得 sourceRef；当前任务附件或导入素材使用 sourceRef.assetId 引用，V2 任务原样填写 artifact:// 短引用，只有旧协议任务填写真实 UUID，不要互相替换。编辑和整理前用 command options 的 queries 一次读取全部目标及成员。help 在同版本内复用。关联创建与归集优先在一个 batch 中用 stepResult 串联，减少中间查询和版本窗口；已有成员仍需逐项携带状态凭证。

已知多个编辑目标时，首次查询和冲突后的重读都使用一次 `canvas command options --file -`，将各目标放入 `queries`；单目标使用单项参数。完整示例见下方快速开始。每个目标使用对应返回项的凭证，查询结果按需翻页。

业务结果与结构化错误写 stdout，诊断写 stderr。ok 表示调用被处理，完成情况以业务状态为准；写入状态与恢复见 [operation get](references/requests.md#operation-get)，生成阶段见 [generation get](references/requests.md#generation-get)。

## 快速开始

已确认角色根节点，用户明确要求改名时：

```bash
canvas command options --operation nodes.rename --node-id role-id
canvas rename --node-id role-id --title 角色甲 --target-state-token target-token --request-id rename-1
```

上例分两次 Shell 调用执行。role-id 使用实际角色根 ID，target-token 使用第一步返回的 target.stateToken，rename-1 替换为本次唯一请求 ID。

同时修改多张图片的生成参数时，先执行一次 `canvas command options --file -`，stdin 为：

```json
{
  "queries": [
    { "operation": "node.setGenerationInput", "nodeId": "实际图片节点 A" },
    { "operation": "node.setGenerationInput", "nodeId": "实际图片节点 B" }
  ]
}
```

从 `results` 按 `query.nodeId` 对应读取 `data.target`、`data.fieldRules` 和 `data.preconditions`，再构造 `set-generation-input` 的 `input.items`。生成参数编辑凭证允许目标位置和尺寸变化；生成配置、节点内容或所属关系变化仍需重读。该凭证仅用于 `node.setGenerationInput`，其他操作使用各自查询取得的凭证。

## help

```bash
canvas --help
canvas add --help
canvas rename --help
canvas rename --help --json
```

顶层列动作，分组列类型，具体帮助列 flags、输入方式、必需证据和示例；追加 --json 展开输入、输出及错误 Schema。同版本帮助可复用，动态模型和音色仍需 [command options](references/requests.md#command-options) 查询。

## 命令索引

### 查询关系、素材与选择

| 用户意图 | 命令 |
| --- | --- |
| 读取边（节点连线关系）、筛选边或查询与指定节点相连的边 | [document get-edge](references/query.md#document-get-edge)、[document get-edges](references/query.md#document-get-edges) |
| 查看画布属性，如画布 ID、草稿 ID、节点数量和根节点 ID 列表 | [document get-document-properties](references/query.md#document-get-document-properties) |
| 查询素材被哪些节点用作参考 | [document get-usages](references/query.md#document-get-usages) |
| 查看节点当前及历史的图片、视频或音频素材 | [document get-media-history](references/query.md#document-get-media-history) |
| 查询画布当前选中的节点 | [context get-selection](references/query.md#context-get-selection) |

### 创建节点与资产卡

| 用户意图 | 命令 |
| --- | --- |
| 创建文本卡片 | [add text](references/create.md#add-text) |
| 创建链接卡片 | [add link](references/create.md#add-link) |
| 创建图片、场景或道具卡 | [add image](references/create.md#add-image) |
| 使用已有图片新建场景或道具卡，保留原图 | [从已有图片创建场景或道具卡](references/create.md#从已有图片创建场景或道具卡) |
| 创建视频或音频卡片 | [add video](references/create.md#add-video)、[add audio](references/create.md#add-audio) |
| 创建角色节点 | [add character-group](references/create.md#add-character-group) |

复用画布素材、任务输入附件或当前任务导入素材时，读取[素材引用](references/create.md#素材引用)。远程文件先按 `hub-cli` Skill 用标准 Shell 下载并导入，成功后使用回执中的 `data.asset_ids`。

### 编辑节点与生成输入

| 用户意图 | 命令 |
| --- | --- |
| 修改节点名称或在画布中的位置 | [rename](references/edit.md#rename)、[move](references/edit.md#move) |
| 修改文本节点的内容 | [text set-content](references/edit.md#text-set-content) |
| 替换图片、视频或音频节点的素材 | [replace-material](references/edit.md#replace-material) |
| 编辑目标节点的生成输入 | [set-generation-input](references/edit.md#set-generation-input) |
| 修改已有图片节点的场景或道具分类 | [image set-asset-type](references/edit.md#image-set-asset-type) |
| 设置音频节点的生成子类型、朗读音色或语速 | [audio set-sub-type](references/edit.md#audio-set-sub-type)、[audio set-tts-voice](references/edit.md#audio-set-tts-voice)、[audio set-speech-rate](references/edit.md#audio-set-speech-rate) |

### 整理节点

| 用户意图 | 命令 |
| --- | --- |
| 向资产整理组加入资产节点 | [asset-organizer add-members](references/organize.md#asset-organizer-add-members) |
| 将资产节点移出资产整理组 | [asset-organizer remove-members](references/organize.md#asset-organizer-remove-members) |
| 创建资产整理组 | [asset-organizer create](references/organize.md#asset-organizer-create) |
| 查询角色集合及形态成员 | [查询角色集合](references/organize.md#查询角色集合) |
| 将角色节点组成角色集合或解组 | [character-set create](references/organize.md#character-set-create)、[character-set dissolve](references/organize.md#character-set-dissolve) |
| 创建或解散普通分组 | [group create](references/organize.md#group-create)、[group dissolve](references/organize.md#group-dissolve) |
| 向普通分组添加节点或将节点移出普通分组 | [group add-members](references/organize.md#group-add-members)、[group remove-members](references/organize.md#group-remove-members) |
| 创建分镜组、添加或移出图片视频、解散分镜组 | [storyboard create](references/organize.md#storyboard-create)、[storyboard add-members](references/organize.md#storyboard-add-members)、[storyboard remove-members](references/organize.md#storyboard-remove-members)、[storyboard dissolve](references/organize.md#storyboard-dissolve) |

### 按已有配置重新生成

| 用户意图 | 命令 |
| --- | --- |
| 使用节点已保存的输入提交生成 | [generation resubmit](references/requests.md#generation-resubmit) |
| 查询生成进度，以及生成结果是否已更新到画布节点 | [generation get](references/requests.md#generation-get) |

### 选项与请求控制

| 用户意图 | 命令 |
| --- | --- |
| 查询操作所需的信息与参数要求 | [command options](references/requests.md#command-options) |
| 检查命令参数及操作条件是否满足 | [check](references/requests.md#check) |
| 将相互依赖或必须一起完成的多个操作一并提交 | [batch](references/requests.md#batch) |
| 查询已提交命令的执行状态和结果 | [operation get](references/requests.md#operation-get) |

## 一次处理多个目标

先按领域动作数量选择入口：一个动作直接调用对应命令；多个已有成员创建一个资产整理组仍是一次 `assetOrganizer.create`，使用 `memberIds` 一次传入。多个独立目标优先使用对应命令支持的 `input.items`，每项可以有不同参数。多个动作需要一起成功，或后一步需要引用前一步结果时，使用 `batch`。

部分成功时保留成功项，仅重读并处理失败项；对多个失败目标合并查询。重新规划后仍连续发生同类 `state_conflict` 时，先检查目标之间的父子、引用或内容依赖；需要共同提交的修改改用 `batch`，持续被外部修改的目标应报告冲突，不循环重复同一批请求。

| 任务 | 入口与结果语义 |
| --- | --- |
| 同类型创建、同类编辑，允许部分成功 | [批量创建](references/create.md#批量创建)、[独立批量编辑](references/edit.md#独立批量编辑)：各项独立提交 |
| 多个动作需要一起成功，或后一步引用前一步结果 | [batch](references/requests.md#batch)：同一事务，失败整批不提交 |
| 将多个已有资产卡创建为一个资产整理组 | [asset-organizer create](references/organize.md#asset-organizer-create)：一次创建，传入全部 memberIds 和 title |
| 移动多个节点 | [move](references/edit.md#move)：一次布局操作 |
| 提交多个节点生成 | [批量生成](references/requests.md#一次提交多个节点)：逐项跟踪，允许部分成功 |
| 查询多个操作条件或请求结果 | [批量选项查询](references/requests.md#批量查询)、[批量结果恢复](references/requests.md#批量恢复)：逐项返回 |

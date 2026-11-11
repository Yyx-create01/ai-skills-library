---
skillId: hub-cli
name: Hub CLI
description: 使用 Hub CLI 查询当前画布及任务可见的资产库素材、取得真实 AssetID，或将文本和当前任务文件导入资产库时使用。当前支持 asset list/get/import；远程文件通过标准 Shell 命令下载，画布节点和连线操作使用 canvas-cli，剪辑草稿内部编辑使用剪辑工具。
---

# Hub CLI

先加载并阅读本 Skill，再执行依赖它的命令；不要将首次使用与 Skill 加载并行。

在前台 Shell（Bash / PowerShell）调用 Host 提供的 `hubcli`，无须安装，不用于后台会话或其他 CLI 的专用执行域。参数以 `hubcli --help` 或 `hubcli asset <list|get|import> --help` 为准。

## 权限与范围

Director 可查询和导入；Editing 仅可导入，缺少上游交接的素材 ID 时回报缺口；Script 无资产权限。Skill 和帮助不增加权限；命令不可用或被拒绝时报告真实错误，不安装替代程序、构造授权环境或调用隐藏工具绕过。

可见素材不等于用户已授权使用。沿用用户已选素材及真实 `asset_id`，不用本地路径、临时 ref 或猜测的 ID 替代。当前不支持导出、删除、媒体生成或草稿内部编辑。

Shell 默认从当前任务 workspace 启动（显式执行策略可覆盖），相对路径基于当前工作目录；`cd` 不会影响后续调用。`hubcli` 可在任意已授权工作目录直接调用，无须定位或切换到 App 安装目录。

`hubcli --help` 的 `environment.workspace/output/temporary` 是 Host 按当前任务提供的实际目录，供 Shell、Write、Edit 共用；不硬编码用户目录或临时目录。Write/Edit 传入实际路径，不会展开 `$CUSTOM_AGENT_OUTPUT_DIR` 等 Shell 变量。Shell 文件系统默认只读，凭据和 Host 内部状态仍受保护；任务目录外写入需授权，目录可写不代表已获联网授权。文件工具和 CLI 业务调用仍校验各自的授权范围。普通脚本、变量和组合命令在当前任务沙箱内执行，不需要为免审改写命令；新增资源权限由统一卡片确认，可选当前对话或仅本次。沙箱越界后先检查已完成的结果，通过文件工具申请缺少的路径权限，再执行后续操作，不自动重放整段 Shell。

## 查询素材

已有准确 ID 时直接 get；缺少 ID 时按用户目标查询当前画布及任务可见素材：

```sh
hubcli asset list --media-kind video --limit 20
hubcli asset get --asset-id '<真实AssetID>' --include-origin
```

`list` 返回 `data.items` / `data.asset_ids`；需更多候选时将 `data.next_cursor` 原样传给 `--cursor`。可按 `media_kind`、`origin_kind`、`processor_id`、`keyword` 过滤，`limit` 为 1–200。`get` 返回 `data.asset`，`--include-origin` 增加安全来源摘要。向 AnalyzeAsset 或 Editing 交接时按目标工具 schema 传真实 AssetID。

## 下载后导入

远程素材使用标准 Shell 命令下载到 Host 提供的 `CUSTOM_AGENT_OUTPUT_DIR`，联网需求通过 Shell 工具的 `allowNetwork: true` 声明；Host 复用已生效的当前对话联网授权，仅在缺少权限或存在需确认风险时询问；它不是 curl 或 hubcli 的命令行参数。例如 Bash：

```sh
curl -q --globoff --fail --location --silent --show-error --url '<用户提供的原始URL>' --output "$CUSTOM_AGENT_OUTPUT_DIR/video.mp4"
```

保留用户提供的原始 URL，并正确引用参数；`--globoff` 将方括号等字符按 URL 本身处理，`--show-error` 保留失败原因。下载返回成功后，按下节通过 `hubcli asset import` 导入 `host-file://task-output/video.mp4`。下载和导入分步执行，本地导入不声明外网权限；导入参数错误时修正请求，等待审批时等待 Runtime 结果，结果不确定时恢复原导入请求，均复用已下载文件，不重跑已成功的下载。

## 导入文本或文件

简单导入直接使用 flags，无须先写请求文件。每次业务操作使用唯一、稳定的 `request_id`，示例 ID 不跨操作复用：

```sh
hubcli asset import --request-id import-video-001 --source '{"type":"local_resource","local_handle":"host-file://task-output/video.mp4"}'
```

复杂 JSON：当前 Shell run schema 支持前台 `stdin` 时，可用 `--file -` 并将 JSON 放在工具的 stdin 字段；否则用 Write 创建 UTF-8 请求文件，再传 `--file`。macOS 当前不支持前台 stdin，使用 flags 或文件。以下为文本导入的 JSON 结构：

```json
{
  "request_id": "import-notes-001",
  "source": { "type": "inline_text", "text": "需要交付的正文" },
  "metadata": { "display_name": "说明" }
}
```

文件先写入 `CUSTOM_AGENT_OUTPUT_DIR`，再用相对该目录的受管句柄引用，如上例的 `video.mp4`：

```json
{
  "request_id": "import-video-001",
  "source": {
    "type": "local_resource",
    "local_handle": "host-file://task-output/video.mp4"
  },
  "metadata": { "display_name": "视频结果" }
}
```

Bash 用 `$CUSTOM_AGENT_OUTPUT_DIR`，PowerShell 用 `$env:CUSTOM_AGENT_OUTPUT_DIR`，中文或空格路径加引号。来源文件的读取必须已有任务授权。`local_handle` 也接受当前账号和任务可见的 `asset-library://<真实AssetID>`，不接受绝对路径、远程 URL 或任意临时路径。

```sh
hubcli asset import --file "$CUSTOM_AGENT_WORKSPACE_DIR/request.json"
```

默认消费 stdout / `hubCliResults`，只有需要保存回执时才加 `--out`；无需追加 `echo` / `cat` 重复获取结果。`--help` 提供参数与最小示例，`--schema` 返回完整契约。

CLI 请求文件上限 1 MiB，Shell 前台 stdin 上限 256 KiB（UTF-8 字节），更大内容用受管文件。JSON 字段为 snake_case，flags 为 kebab-case；`--file -` 只在当前 Shell 支持前台 stdin 时使用。`--file` 不与业务 flags 混用，只有 `--request-id` 可补充或校验文件中的同名键。可选 `output_id` 只能填写 Runtime 提供的当前输出槽；不传时只登记本 Run 资产，不代表必需输出槽已完成。

## 使用导入结果

`status=succeeded` 后使用 `data.asset_ids` 中的真实 AssetID。AnalyzeAsset / Editing 按各自 schema 接收这些 ID，无须先创建画布节点。Canvas 使用 `canvas-cli` Skill，将媒体引用写为 `input.content.kind=material` 和 `input.content.material.sourceRef={"assetId":"<返回的AssetID>"}`；图片、视频、音频分别使用对应的 add 命令。导入回执、文件路径和 URL 均不能代替 AssetID，素材类型与当前任务可用范围仍由 Host 校验。

## 结果与续跑

优先按 Shell 的 `hubCliResults` 判断业务结果；直接 CLI 调用按 stdout 的业务 JSON 判断。Shell completed/exitCode 只表示原进程结果，不代表每条子命令或素材操作成功；`businessStatus` 汇总 Host 业务状态。已有 Host 回执时以其为准，没有回执时不推断业务成功。可观测的 Bash 管道通过 `pipelineExitCodes` 返回各段退出码，非零值结合命令语义判断。关键调用直接读取回执，避免用 `head` 或追加 `echo` 代替结果判断；长输出由工具截断并提供日志路径。

参数错误的 `data.guidance` 给出合法调用方式；修正输入后再执行，不重复错误参数或猜测新选项。`--out` 另存同一回执，保存失败时读取 stdout；出现 `data.result_ref` 时用 Read 读取完整回执。成功资产 ID 在 `data.asset_ids`，同时保留 `requestId`（对应输入 `request_id`）和 `data.operation_id`；回执文件不是素材。

| status | 含义与下一步 | CLI 退出码 |
| --- | --- | --- |
| `succeeded` | 本次调用成功，使用返回的真实资产与交付结果 | 0 |
| `failed` / `canceled` | 终态，按错误说明处理，不自动重提写入 | 1 |
| `invalid_input` | 参数不合法，核对当前帮助 | 2 |
| `pending` | 操作未结束，按回执建议等待后恢复原请求 | 3 |
| `awaiting_approval` | 等待 Runtime 审批卡片，批准后继续观察原请求结果 | 3 |
| `unknown` | 操作结果未确认，恢复原请求，不能当作没有副作用 | 3 |

同一导入请求参数冻结。等待或结果不确定时恢复原请求，不传 `--file` 或新的业务参数，不换 ID 重提：

```sh
hubcli asset import --resume --request-id import-video-001
```

`import` 使用持久请求和恢复机制，拒绝后不重新提交。

`list/get` 不支持 resume，失败后按错误原因重做该只读查询。`--timeout-ms`（1–600000）仅控制本次等待。Bash 管道检查各进程退出码，PowerShell 检查 `$LASTEXITCODE`；退出码 3 表示未完成，不是可重做的失败。

Shell 资源授权与素材业务权限分别校验；已授权范围内的常规调用自动执行，询问模式在业务写入处确认。业务批准只推进原导入或其资产关联，不重跑 Shell 或后续脚本；续跑不得重放整段命令。新前台 Shell 可用原请求 ID 恢复并关联审批；批准后读取 Runtime 结果，必要时再 resume，不持续轮询审批。

若 `data.business_status=succeeded` 且 `data.delivery.status=blocked`，保留已入库资产并说明交付未完成，不重复导入来“补交付”。身份、权限或任务上下文失效时停止恢复并报告原因。

## 脚本调用

JS/TS 脚本在同一前台 Shell 中用 Host 提供的 Bun 运行，通过 `HUBCLI_SDK_ENTRY` 加载 SDK。例如 Director 查询：

```js
const { createClient } = await import(process.env.HUBCLI_SDK_ENTRY);
const client = createClient();
const result = await client.invoke('asset.list', { media_kind: 'video', limit: 20 });
```

SDK 沿用 CLI 的参数、权限、状态和恢复规则。先检查 `result.status`；导入恢复用 `client.resume('asset.import', '<原请求ID>')`。入口缺失时报告执行域不可用，不硬编码安装路径。

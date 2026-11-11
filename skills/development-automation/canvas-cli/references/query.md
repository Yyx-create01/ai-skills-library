# 查询画布

`canvas` 使用 [SKILL.md](../SKILL.md#入口与输入) 定义的 Runtime 绝对入口。示例中的 ID 和素材引用使用实际值。结论以业务查询的返回结果和覆盖范围为准。

[document get-edge](#document-get-edge) · [document get-edges](#document-get-edges) · [document get-document-properties](#document-get-document-properties) · [document get-usages](#document-get-usages) · [document get-media-history](#document-get-media-history) · [context get-selection](#context-get-selection)

编辑目标的详情和状态证据统一通过 [command options](requests.md#command-options) 获取；多个目标用 queries 合并查询。仅复用媒体时直接批量查询 get-media-history，返回的 sourceRef 已包含所需状态证据。

## document get-edge

按 edgeId 读取一条边（节点连线关系）。存在时返回 found=true，edge 包含 edgeId（连线 ID）、type（连线类型）、source（起点节点 ID）和 target（终点节点 ID）；不存在时返回 found=false、edge=null，表示查询成功且未找到该连接。

```bash
canvas document get-edge --edge-id edge-id
```

edgeId 使用实际连线 ID；该入口只查询连线。查询不存在的连接是正常查询结果，不应据此将整轮对话判为失败。鉴权失败、画布未就绪等执行错误仍按失败处理。

## document get-edges

分页查询画布中的边（节点连线关系），例如查询某个节点有哪些连线，或哪些连线以指定节点为起点或终点。每条返回 edgeId（连线 ID）、type（连线类型）、source（起点节点 ID）和 target（终点节点 ID）。

```bash
canvas document get-edges
```

用 type、source、target 过滤边列表。`canvas document get-edges --node-id node-id` 同时查询该节点的入边和出边；nodeId 必须存在，与其他条件取交集，每条边只返回一次。读取 items 和 nextCursor，默认每页 50、最多 100；返回列表只表示所选过滤范围。

## document get-document-properties

读取当前画布的 ID、草稿 ID、快照版本（revision）、节点数量和根节点 ID 列表。

```bash
canvas document get-document-properties
```

返回 properties 中的 canvasId、draftId、revision、nodeCount、rootNodeIds，用于确认当前画布及根节点。revision 是画布快照信息；节点写入仍使用该节点的 stateToken。

## document get-usages

分页查询指定节点的素材被哪些节点用作参考，包括当前引用关系，以及草稿中已保存的任务输入和生成历史中的引用记录。

例如：图片节点先生成图片 A，某个视频使用 A 作为参考生成；之后图片节点重新生成图片 B。当前连线只能说明节点之间的引用关系，历史记录用于确认视频生成时是否使用了 A。“素材版本”指该节点某一次生成或替换得到的具体素材；记录无法确认时，以 versionKnown 和 coverage 为准，不推断使用了当前图片。

```bash
canvas document get-usages --node-id node-id
```

scope 可选 current、submitted、all。current 查询草稿中的当前边关系；submitted/all 包含草稿中已保存的任务输入快照与生成历史，查询由后端读取草稿完成。尚未保存到草稿的任务输入不在覆盖范围内，coverage=partial 时不能将未查到解释为没有引用。可用 resultRef 筛选指定素材版本；返回中的 referenceInstanceId 表示引用实例，相同资产在不同实例中的使用分别计数。结合 versionKnown、证据来源和 nextCursor 判断结果，不将候选关系当作确定历史。

## document get-media-history

分页查看节点当前及历史的图片、视频或音频素材，支持一次查询多个节点。例如，一个图片节点先后生成了 A、B、C 三张图片，可查询历史中保存的这些素材、哪张正在使用，以及创建节点或替换素材所需的引用信息。

```bash
canvas document get-media-history --node-id node-id
```

返回当前及历史媒体的 sourceRef、resultRef、isCurrent、availability，并提供 currentResultRef 和节点 stateToken。复制完整 sourceRef 供创建或替换使用；再次写入前确保源证据仍有效。本命令读取历史列表，当前命令目录没有独立的历史切换入口。

多个源节点优先一次批量查询，重复 `--node-id`，`limit` 对每个节点独立生效：

```bash
canvas document get-media-history --node-id image-id --node-id audio-id --limit 10
```

每个节点有独立分页条件时，执行 `canvas document get-media-history --file queries.json`：

```json
{
  "queries": [
    { "nodeId": "image-id", "limit": 10 },
    { "nodeId": "audio-id", "limit": 5, "cursor": "该节点上次返回的 nextCursor" }
  ]
}
```

也可使用 `--queries` 传入上述数组，或 `--file -` 配合 Shell stdin。ID 和游标使用真实查询值。queries 每批 1–50 项，与顶层 nodeId/limit/cursor 互斥；多个 `--node-id` 不能共用 `--cursor`。

单节点 flags 或文件保持原返回结构。queries（含仅一项）或重复 `--node-id` 返回 `resultKind=query-batch`：results 按输入顺序返回 index、query、ok，以及 data 或 error。成功项从 data.items 复制完整 sourceRef，从 data.nextCursor 获取该节点的下一页；只对有下一页的节点继续查询。状态为 ok/partial/failed，部分或全部失败时退出码为 1；保留成功项，只重试失败项。一次批量不冻结画布快照，写入时仍校验各来源的 stateToken。

## context get-selection

查询画布当前选中的节点，返回节点 ID 列表（nodeIds）、选择是否有效（selectionStatus）和画布快照版本（revision）。本命令只返回节点选择，不返回选中的连线或节点内容。

```bash
canvas context get-selection
```

读取产品当前选择与 selectionStatus。stale 表示选择上下文失效，不能解释为用户没有选择；按结果恢复上下文或改用明确对象查询。修改选中对象前确认实际目标及所需状态证据。

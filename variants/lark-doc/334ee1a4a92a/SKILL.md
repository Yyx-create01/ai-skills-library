---
name: lark-doc
version: 2.1.0-customagent
description: 飞书文档与表格：读取、解析和总结 Docx、Sheets 电子表格、Base 多维表格及 Wiki 下的这些内容，支持创建和编辑 Docx 正文、处理文档图片附件。当用户给出飞书文档或表格 URL/token，或要求分析表格数据时使用；表格仅支持读取，幻灯片暂不支持。用户要求创作飞书文档时，必须由主 Agent 直接撰写正文并写入飞书，不得调用 `generate_text`。
---

# 飞书文档与表格

用于读取 Docx、Sheets、Base 及 Wiki 下的这些内容，并创建和编辑 Docx 正文。遇到 doubao.com 的 `/docx/`、`/wiki/`、`/sheets/` 或 `/base/` URL/token 也按路径和 token 路由到本 Skill，不要因为域名不是飞书而回退 WebFetch。

在支持 `canvas-cli` 的画布会话中，用户仅发送飞书文档或表格链接，或要求读取、解析、总结链接时，先加载 `canvas-cli`，按其 [add link](../canvas-cli/references/create.md#add-link) 流程创建并读取链接卡，再用 `find_nodes` 查询原卡的状态和内容，继续完成用户请求。表格查看 `document.coverage`，只基于已读取范围作答；需要更多内容时按下方表格读取说明补读。用户明确要求不添加画布、仅提供 token，或链接域名不在画布支持范围内时，使用下方直接读取能力。创建或编辑飞书文档按用户指定的写入目标执行，成功后按下方“写入后的画布交付”创建文档链接卡。

直接读取按实际类型分流：`/docx/` 用 `docs +fetch`；`/sheets/` 用 `sheets`；`/base/` 用 `base`；`/wiki/` 先用 `wiki +node-get` 解析 `obj_type` / `obj_token`。Wiki、Sheets、Base 的命令及分页规则见 [表格与 Wiki 读取](references/lark-table-read.md)。不要把表格交给 `docs +fetch`，也不要因其无法读取表格就判定 Agent 不支持。

**身份：文档操作默认使用 `--as user`。** 直接执行 `lark-cli ...`；不要先用 `which lark-cli`、`command -v lark-cli` 等命令探测路径，native 打包环境已把 `lark-cli` 注册到 `PATH`。

```bash
# 读取正文
lark-cli docs +fetch --doc "文档URL或token" --doc-format markdown --as user

# 新建文档
lark-cli docs +create --content '<title>标题</title><p>正文</p>' --as user

# 追加到文档末尾
lark-cli docs +update --doc "文档URL或token" --command append --content '<p>新增内容</p>' --as user

# 精确替换文本
lark-cli docs +update --doc "文档URL或token" --command str_replace --pattern "旧文本" --content "新文本" --as user
```

## 前置条件

执行对应操作前必须先读取需要的 reference：

1. 所有认证、授权、身份、权限不足、scope 问题先加载 [`../lark-shared/SKILL.md`](../lark-shared/SKILL.md)。
2. 直接读取 Docx 用 [`references/lark-doc-fetch.md`](references/lark-doc-fetch.md)；直接读取 Sheets、Base 或解析 Wiki 类型先读 [`references/lark-table-read.md`](references/lark-table-read.md)。
3. 创建或编辑文档正文时，默认先读 [`references/lark-doc-xml.md`](references/lark-doc-xml.md) 和 [`references/style/lark-doc-style.md`](references/style/lark-doc-style.md)。用户明确要求 Markdown 或提供 Markdown 内容时，改读 [`references/lark-doc-md.md`](references/lark-doc-md.md)。
4. 从零创建文档时加读 [`references/lark-doc-create.md`](references/lark-doc-create.md) 和 [`references/style/lark-doc-create-workflow.md`](references/style/lark-doc-create-workflow.md)。
5. 编辑已有文档时加读 [`references/lark-doc-update.md`](references/lark-doc-update.md) 和 [`references/style/lark-doc-update-workflow.md`](references/style/lark-doc-update-workflow.md)。
6. 插入图片或附件时加读 [`references/lark-doc-media-insert.md`](references/lark-doc-media-insert.md)。
7. 画布会话中的所有文档写入，均加载 `canvas-cli` 并读取其 [add link](../canvas-cli/references/create.md#add-link) 说明，成功后执行下方交付流程。

## 写入后的画布交付

在支持 `canvas-cli` 的画布会话中，任何飞书文档写入成功后，都必须在当前画布交付指向目标文档的链接卡，包括创建文档、追加或替换正文、编辑内容块、插入媒体或附件。用户明确要求不添加画布时遵从该要求。

1. 先确认用户要求的实际写入已成功。分多步写入时逐步记录结果，按已完成的内容反馈；文档骨架创建成功只代表该步骤完成。
2. 链接使用用户指定的目标文档 URL，或创建/查询接口实际返回的文档 URL（如 `data.document.url`、`doc_url`）。只有文档 ID/token 时先取得真实文档地址，不猜测域名或用素材地址代替文档地址。Wiki 场景中，写入命令按对应 reference 使用实际目标 ID，链接卡保留真实文档访问 URL。
3. 先检查当前对话关联的画布是否已有同一文档的链接卡，覆盖本轮及此前轮次。上下文已有 `nodeId` 时先用 `find_nodes` 按 ID 核对卡片仍存在且未删除；没有有效匹配时，按 `{"mode":"node_type","node_type":"link"}` 查询当前画布的链接卡，核对 `source_url` 和 `soft_deleted`。查询失败不能当作卡片不存在，应先解决查询问题。
   - 同一文档按实际文档身份判断：Docx URL 中相同的文档 token 可识别为同一文档，定位锚点和分享参数不改变文档身份；Wiki 与 Docx 地址不同的情况，按 [表格与 Wiki 读取](references/lark-table-read.md) 解析实际 `obj_type` / `obj_token` 后核对。标题相同不足以判定同一文档；身份尚未确认时继续解析，不盲目建卡。
   - 已有有效卡片时复用其 `nodeId`，包括仍在加载、待授权或读取失败的卡片，按原卡状态处理。历史已有多张时复用当前引用或已确认的一张，不自动删除或合并其他卡片。只有确认没有有效匹配时，才加载 `canvas-cli`，按 [add link](../canvas-cli/references/create.md#add-link) 创建卡片，保存 `requestId` 和返回的 `nodeId`；标题使用已知文档标题，未知时省略。用户明确要求另建卡片时按要求执行。
4. 文档写入与卡片创建分别判断成功。建卡结果待确认时查询原操作，重试沿用同一 `requestId`；不得因建卡失败而重跑已成功的文档写入。卡片正文读取状态按 `add link` 说明处理，已有卡片的缓存正文不能作为本次写入成功的证据。
5. 回复时说明实际写入结果和链接卡状态。卡片创建失败、缺少真实 URL 或当前会话不支持画布时，保留已成功写入的文档，并明确说明链接卡尚未创建及原因。

## 快速决策

- 只读 / 摘要：画布会话中的飞书文档和表格链接先创建并读取链接卡；其余场景按上方实际类型分流。表格数据可直接用于总结或按用户要求创建文本节点，无需用户先转成 Docx。
- 创建新文档：用 `docs +create`；默认 XML，Markdown 只在用户明确要求时使用。
- 追加整段内容：用 `docs +update --command append`。
- 明确旧文本到新文本：用 `docs +update --command str_replace`。
- 按位置插入、替换、移动 block：先按 `lark-doc-fetch.md` 获取 block id，再按 `lark-doc-update.md` 使用 `block_insert_after`、`block_replace`、`block_move_after` 等指令。
- `overwrite`、`block_delete`、资源删除等可能破坏已有内容的操作，必须先向用户说明影响范围并获得明确确认。
- 写入后用退出码 0 或返回 JSON 的 `ok == true` 判断成功；如果需要验证正文，再用 `docs +fetch` 局部读取。
- 如果返回 `need_user_authorization`、权限不足或 scope 相关错误，加载 `lark-shared` 并按错误 hint 中的真实 scope 走授权；写入命令不要把 scope 降级成 readonly。
- 文档内嵌 sheet、bitable 时，提取 token、sheet-id、table-id 等定位信息，按 [表格读取](references/lark-table-read.md) 获取所需数据；IM、评论、Drive 权限等其它对象只说明边界。

## Shortcuts

| Shortcut | 说明 |
| --- | --- |
| [`+fetch`](references/lark-doc-fetch.md) | Fetch Lark document content |
| [`+create`](references/lark-doc-create.md) | Create a Lark document with XML / Markdown |
| [`+update`](references/lark-doc-update.md) | Update a Lark document with append / str_replace / block operations |
| [`+media-insert`](references/lark-doc-media-insert.md) | Insert a local image or file at the end of a Lark document |
| [`+media-download`](references/lark-doc-media-download.md) | Download document media or whiteboard thumbnail |
| [`+media-preview`](references/lark-doc-media-preview.md) | Preview document media |
| [`+resource-download` / `+resource-update` / `+resource-delete`](references/lark-doc-resource-cover.md) | Manage Docx cover image resources; update/delete require explicit confirmation |

## 不在本 Skill 范围

- 文档评论、Drive 文件权限、复制文档副本、文件夹管理。
- 电子表格和多维表格的创建、写入、结构修改；幻灯片的读取与编辑。
- IM 消息、日志、审批、日历等其它飞书业务对象的内部操作。
- 二维码授权展示；授权始终按 `lark-shared` 的 URL-only 状态机处理。

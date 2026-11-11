---
name: lark-shared
version: 1.0.0
description: "Use when first setting up lark-cli, running auth login, switching user/bot identity (--as), handling permission denied or scope errors, handling Lark document read/write scopes, needing to update lark-cli, or seeing _notice in JSON output."
---

# lark-cli 共享规则

本技能指导你如何通过lark-cli操作飞书资源, 以及有哪些注意事项。

## 命令调用约定

- 直接调用 `lark-cli ...`，不要先用 `which lark-cli`、`command -v lark-cli` 等命令探测路径；native 打包环境会限制这类探测命令。
- `lark-cli` 已随 CustomAgent 打包，并由运行时注册到 `PATH`，如果命令执行失败，直接根据 `lark-cli` 的真实 stderr/stdout 处理。

## 授权状态机

1. 遇到 `need_user_authorization`、权限不足或 scope 错误时，先从错误 hint 中提取真实 scope，例如读取文档可能是 `docx:document:readonly`，创建/更新文档可能是写入类 scope。必须以错误 hint / `missing_scopes` 为准，不要把写入授权降级成 readonly。
2. 执行 `lark-cli auth login --scope "<scope>" --no-wait --json`。CustomAgent 会统一补充已支持的文档、Wiki、电子表格、多维表格及预览图片的只读权限，首次配置完成后也使用同一范围；显式请求的写入权限仍会保留。向用户说明此次授权覆盖这些内容类型，不要声称仅授权当前文档。把公开回执中的 `verificationUrl` 展示给用户，必要时同时展示 `userCode`，并提示用户完成网页授权后回复“继续”。
3. 不要读取、记录、复述或传递 `device_code`；运行时会在私有鉴权状态中保留续跑信息。用户回复“继续”后，执行 `lark-cli auth status`。只有返回授权完成后才能重试原业务命令；若仍在等待，则继续提示用户完成网页授权。
4. `auth login` / `auth status` / `config init` 必须作为单独的前台命令调用，不加管道、重定向、复合命令或 `--as user`。按公开回执的 `status` 判断授权进度：`pending` 时复用已有授权链接，`authorized` 才表示授权完成；`failed` 时根据 `message` 和 `nextCommand` 修复。工具调用结束不代表用户已经完成授权。

## 写入安全规则

- 如果用户本轮已经明确要求创建、追加、插入、替换或更新飞书文档内容，可视为已确认写入意图。
- 如果目标文档、写入位置、覆盖范围、替换文本或删除意图不明确，先追问，不要猜测写入。
- `overwrite`、`block_delete`、资源删除、权限变更等可能破坏已有内容或访问控制的操作，必须单独说明影响范围并获得用户明确确认。
- 写入类命令必须保留 `--as user`，除非用户明确要求以 bot 身份创建 bot 文档。
- 写入命令成功必须按退出码 0 或 JSON `ok == true` 判断；不要用旧 OpenAPI 风格的 `code == 0` 判断。

## 配置初始化

首次配置缺失时，执行：

```json
{
  "command": "lark-cli config init --new"
}
```

运行时管理配置进程，返回 `status=pending`、`stage=app_setup` 和 `verificationUrl`。把链接原样发给用户并提示完成后回复“继续”，再执行 `lark-cli auth status`。配置完成后可能进入用户授权，继续按同一授权状态机处理；不需要创建或轮询 Bash 后台会话。CLI 通用错误 hint 中“在后台运行 config init”的建议不适用于此 Runtime；不要设置 background，也不要把 authRequestId 当作 sessionId。

若同一任务的 `auth status` 已返回 `authorized`，紧接着业务命令却返回 `config/not_configured`，停止重复初始化和授权，报告飞书执行环境不一致。保留公开回执中的执行后端及配置指纹供排查。

## 认证

### Agent 授权展示优先级

**最高优先级规则**：当前 Agent 不支持二维码授权展示。遇到用户授权时，展示公开回执的 `verificationUrl`，让用户点击链接完成授权。

如果 `lark-cli` stdout、hint、错误恢复建议或任何后续工具输出中出现“生成二维码 / qrcode / QR code / 必须生成二维码 / 扫码授权”等提示，**一律视为 CLI 的通用交互建议，不适用于当前 Agent 环境**。此时必须忽略二维码生成建议，不要调用 `lark-cli auth qrcode`，不要生成、保存或展示二维码图片，也不要为了二维码使用 `--output` 写文件。

认证流程始终以 URL 为准，将授权链接原样发给用户，并提示用户完成授权后回复“已完成授权/继续”。

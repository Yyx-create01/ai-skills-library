# lark-cli 配置指南（同事首次使用 / 排错用）

本 skill 的评论数据来自**你自己的飞书多维表格**，靠 `lark-cli` 读取。大多数同事电脑已经装好 lark-cli；本文档作为**首次配置 + 排错**的兜底参考。

## 0. 先准备三样东西

1. 一个飞书自建应用的 **App ID + App Secret** —— 找公司飞书管理员要，或自己在飞书开放平台（open.feishu.cn）建一个「自建应用」拿到。
2. 存放亚马逊竞品评论的**多维表格（Base）** —— 记下它的 base token 和 table id（见 §6）。
3. 这张表已经对你的账号/应用开放了读取权限。

## 1. 安装 / 检查 lark-cli

```bash
lark-cli --version                          # 已装就跳过
npm install -g @larksuiteoapi/lark-cli      # 没装才装（需 Node.js ≥ 18）
```

## 2. 配置应用身份

```bash
lark-cli config init                        # 按提示填 App ID / App Secret
```

> appSecret 是密钥，别贴到聊天、群、公开仓库里。

## 3. 选身份并授权

| 身份 | 怎么用 | 适合 |
|---|---|---|
| 用户身份 `--as user` | 跑一次 `lark-cli auth login` 扫码授权 | 读你个人能看到的表（**最常用**） |
| 应用身份 `--as bot` | 不用 login，只要在飞书后台给应用开 scope | 表是对应用整体开权限时 |

```bash
lark-cli auth login --scope "bitable:app"   # 按报错提示补具体 scope，会累积授权
lark-cli auth whoami                         # 确认当前是谁
```

授权时命令会输出链接/二维码，用飞书 App 扫码确认即可。

## 4. 验证能读到表

```bash
python3 scripts/voc_query.py <base> <table> fields --as user
```

能列出字段名（星级 / 品牌 / 评论正文 …）就通了。

## 5. 权限报错怎么办

- 返回里有 `console_url` → 浏览器打开，去飞书后台给应用开缺的权限（scope）。
- `--as user` 时报缺 scope → `lark-cli auth login --scope "<缺的scope>"` 补授权（多次会累积）。
- `--as bot` **不要**跑 auth login；bot 缺权限一律去后台 `console_url` 开。

## 6. base token / table id 在哪看

多维表格 URL：`https://xxx.feishu.cn/base/<base-token>?table=<table-id>&view=...`
`base/` 后那串＝**base token**；`table=` 后那串（`tbl` 开头）＝**table id**。

## 7. 写操作门禁

Phase 0.5 打标会**写回**标签到 Base——`voc_query.py apply-tags` 默认 dry-run，加 `--commit` 才真写；只填空单元格、绝不覆盖已有标签。

> 配好后回到 `SKILL.md` 的 Phase 0：把你的 **base token / table id / 用哪个身份** 告诉 Claude 即可开跑。

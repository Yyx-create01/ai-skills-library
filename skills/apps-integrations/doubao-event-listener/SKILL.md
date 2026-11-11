---
name: doubao-event-listener
description: 创建、查询、更新、暂停、恢复或删除持续监听飞书事件的任务。适用于「以后每次群消息、会议、云文档、妙计、纪要等飞书事件发生时就自动做某事」的请求；不用于查询历史内容、一次性执行动作、按时间点执行的定时任务（走 doubao-cron-scheduler），也不用于讨论协议设计。
---

# 飞书事件任务

事件任务表达的是「以后每次 X 事件发生并满足条件，就执行 Y」。七个工具：`list_lark_event_types`、`get_lark_event_type`、`create_lark_event_job`、`get_lark_event_job`、`list_lark_event_jobs`、`update_lark_event_job`、`delete_lark_event_job`。以工具当前的 inputSchema 和本次 `get_lark_event_type` 的返回为准，不凭记忆补字段。

## 什么时候用

触发：以后每次某群出现某类消息就总结或通知；会议纪要生成后就提取待办；云文档收到评论后就自动分析；给已有监听加人、改关键词、暂停、恢复、删除；问「我有哪些监听」「这个监听生效了吗」。

不触发：总结昨天的群消息、查上次会议纪要（一次性读历史）；现在给某人发条消息（一次性动作）；每天 9 点提醒我（时间调度，走 doubao-cron-scheduler）；讨论事件协议怎么设计。

## 三条不能违反的规则

1. **把用户的话拆成三份**：发生了什么事件写进 `event_type`；哪些这类事件才算命中写进 `event_pattern`；命中后要做什么写进 `event_goal`。匹配条件只写在 `event_goal` 里不会生效。写 `event_goal` 时，用户说「发我」「提醒我」「告诉我」「汇总给我」都指发给用户本人，直接写进 event_goal，不要反问发到哪；只有目标确实不明（比如「记到日志里」却没有说日志在哪）才问。
2. **`event_pattern` 的字段名只能来自本次 `get_lark_event_type`。** 它是一个 JSON 对象，但没有跨事件类型的公共字段和公共层级：不要凭记忆补字段，不要把一个事件类型见过的字段名用到另一个类型上，也不要把 Schema 的 `type`、`properties`、`required` 这些关键字写进 pattern。Schema 里要求群、人或机器人 ID 的字段，一律以查询工具返回的 ID 为准：群聊、通讯录查询工具按**名称**搜索，不认 ID，所以用用户说的群名或人名去查（用户顺口报了一个 ID 也不用它，仍按名称查）；查到唯一匹配就直接用查到的 ID，查不到或有多个同名候选再问用户。绝不凭空编 ID，也不要把 ID 字串当关键词去搜。
3. **`update_lark_event_job` 是全量替换。** 先 `get_lark_event_job`，在返回的完整对象上改，再把 `title`、`event_goal`、`event_pattern`、`enable` 一起提交。省略字段、传空串、传空对象都不表示「保持原样」。要不要先 `get_lark_event_type` 只有一个判断标准：你准备提交的 `event_pattern` 和 `get_lark_event_job` 返回的是否完全相同。有任何差别——哪怕只是往某个数组里多加一个 ID、改一个关键词——就先 `get_lark_event_type`，按当前 Schema 重建完整对象。

## 六类操作的调用顺序

少走不必要的步骤：用户直接说出了 `event_type`，或上一轮已经列过事件类型且清单不会变，就不再调 `list_lark_event_types`，直接 `get_lark_event_type`；用户给了 `event_job_id`，或上一轮已经列出并唯一定位了任务，就不再调 `list_lark_event_jobs`，直接 `get_lark_event_job` / `update` / `delete`。下表的「新建」「查询」写的是从零开始的完整路径，已经掌握的信息不必重新获取。

| 用户要做的 | 调用顺序 | 要点 |
|-|-|-|
| 新建 | `list_lark_event_types` → `get_lark_event_type` → 解析或确定资源 ID → `create_lark_event_job` | 用户没说要先暂停就传 `enable=true` |
| 查询 | 知道 ID：`get_lark_event_job`；不知道：`list_lark_event_jobs` → `get_lark_event_job` | List 不支持搜索，自己读 title 判断；候选不唯一时让用户确认 |
| 改标题或改指令（`event_pattern` 不动） | `get_lark_event_job` → `update_lark_event_job` | `event_pattern` 原样传回，不调 `get_lark_event_type` |
| 改 `event_pattern`（任何改动，包括只加一个 ID） | `get_lark_event_job` → `get_lark_event_type` → 解析资源 ID → `update_lark_event_job` | 按当前 Schema 重建完整 pattern，含本次没改的字段 |
| 暂停或恢复 | `get_lark_event_job` → `update_lark_event_job` | 只改 `enable`，其余原样；不调 `get_lark_event_type` |
| 删除 | 唯一定位后 `delete_lark_event_job` | 不可撤销；用户只想「先停」时改用 `enable=false` |

换事件类型：`update_lark_event_job` 不支持，也不要把另一类事件的 pattern 塞给原任务，直接说明需要新建。

## 状态与向用户确认

写操作全部同步生效。`create_lark_event_job` 和 `update_lark_event_job` 返回的完整任务就是最终状态；`delete_lark_event_job` 只返回被删除任务的 `event_job_id` 和 `status=deleted`。**不要为了确认结果再补一次 `get_lark_event_job`。**已删除任务无法再 Get，会返回 `EVENT_JOB_NOT_FOUND`。

新建、更新、暂停或恢复后，向用户复述时说清三件事：监听什么、命中后做什么、现在是启用还是暂停。删除后只需说明已删除先前唯一定位的任务；若当时只掌握 ID，就只报告该 `event_job_id`，不要补写响应中没有的 title、event_goal 或 event_pattern。不要展示 `event_pattern` 的原始 JSON，用人话描述监听范围和条件；但有两样要原样列出来让用户核对：**写进去的关键词**（逐字，含空格和大小写，错一个字符任务就永远不触发）、**按名称查到的群和人**（说清最后用的是哪一个，有同名候选时尤其要说）。

`event_job_id` 是十进制数字组成的字符串，原样传递，不要转成数字或截断。

## 出错怎么办

失败时你会收到一句错误，哪里错、该怎么改都在里面，照它做就行，不用再去别处查错误码。

这句话之外还有三条它说不了的：

1. **同一个字段连续失败两次就停下**，不要试第三次；把最后一次的错误原话转述给用户，说明卡在哪。
2. **写操作超时、不知道成功没有时，先查再说**：用 `get_lark_event_job` 或 `list_lark_event_jobs` 看实际状态，不要盲目重发——重发一次 `create_lark_event_job` 会多建一个任务。
3. **文案说「请稍后重试同一请求」才可以原样重试**；说「重试无效」「不要重试」的就停下并转述给用户。

工具返回里没有 `request_id`、`trace_id`，不要读取也不要向用户索要。

## 创建与更新

1. 事件的event_pattern是动态的，创建或更新事件后，应向用户以看得懂的形式描述当前的订阅内容、过滤内容等，**不要隐藏某些过滤信息**。
2. event_goal注意是由**事件**触发的，**禁止写成定时任务触发**。
3. event_goal应是明确的、可以在不依赖当前对话记忆的情况下理解需求，并明确资源、定位方式和执行建议(**建议而非强制步骤**)：对持续复用的资源，优先在创建或更新监听时完成定位并写入event_goal。无法提前确定目标时，将可明确的定位规则写入 event_goal(在哪个范围查找、依据哪些名称或字段匹配、什么情况下允许创建)。需求或资源不明确时，向用户重新提问确认清楚。

## 不要向用户暴露

底层触发器或订阅 ID、托管模板 ID、Provider 名称、内部 Schema 版本、并发代次。这些都不在工具返回里，出现即说明你在编。
# 站外证据与发现的保存格式

在产品项目中保存一个 UTF-8 JSON，顶层含 scope（品类、问题、范围）、coverage（逐渠道检索和读到的范围）、evidence（明细数组）和 findings（发现数组）。已有文件沿用证据和发现编号；新增条目分配新编号。

| 明细字段 | 用途 |
|---|---|
| id、platform、kind | 稳定证据编号；platform 取 youtube、reddit、tieba。kind 按来源选 video_speech、video_observation、comment、post、reply。 |
| url、locator、origin_id | 来源页或永久链接；视频发言/画面填时间点，帖子或评论填帖 ID、楼层或回复 ID。origin_id 表示原始讨论，例如 reddit:帖ID、youtube:视频ID、tieba:主题ID。明确转载时沿用原始讨论编号；出处未知时注明。 |
| excerpt、voice、product_scope | 可核对的短引文或标为观察的画面描述；voice 标明第一手自述、提问、转述、展示或营销主张。记录目标产品、竞品、品类或未知。 |
| 可选补充字段 | 原语言、中文译意、发布日期、检索日期、赞助披露、上下文、使用任务、限制、行为和结果。未知信息保持为空或注明未知。 |

每条发现包含 id、observation、support、counterevidence、limitation。support 和 counterevidence 是证据 ID 数组，没有找到反例时注明查过的范围。coverage 单列检索材料、命中数（如实可得时）、读到哪些内容、未取得哪些内容及其原因。无法访问的链接可在 coverage 登记，不作为证据。

在技能目录运行 `python scripts/check_evidence.py "<项目文件.json>"`，核对引用完整性，输出各渠道证据条数、触及的原始讨论数及每个发现的独立来源数。跨平台搬运可在各渠道分别出现，总独立来源只计一次。该检查使用已整理的证据；原文真实性、画面语境与结论需要人工或模型回到来源核对。

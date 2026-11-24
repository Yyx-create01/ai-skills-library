# Apollo_Melody公众号知识：竞品防守、自然排名与老品恢复

2026-11-24按用户发来的顺序处理三篇公开问答，形成8张方法卡。这里是文章改写的知识参考，不增加正式Skill数量；作者文中建议的动作未对真实账户执行。

| 顺序 | 文章精华 | 方法卡 |
|---|---|---:|
| 01 | [Q&A 229丨竞品一直降价冲榜，除了跟价还能怎么办？](qa229-competitor-price-defense/DIGEST.md) | 2 |
| 02 | [Q&A 228丨广告都打满了，为什么自然排名还是上不去？](qa228-ad-marginality-and-organic-lift/DIGEST.md) | 3 |
| 03 | [Q&A 227丨老品流量和排名一直掉，加广告组也没救吗？](qa227-mature-product-recovery/DIGEST.md) | 3 |

| 方法 | 日常能帮你做什么 |
|---|---|
| [竞品价格事件分流](qa229-competitor-price-defense/references/capabilities/competitor-price-triage.md) | 辨别短促、持续降价与未知，安排临时收缩或后续取证。 |
| [核心防守与替代流量](qa229-competitor-price-defense/references/capabilities/core-defense-and-alternative-traffic.md) | 按相关性、贡献和经济边界选保护词，并列受控替代入口。 |
| [边际预算与新流量入口审查](qa228-ad-marginality-and-organic-lift/references/capabilities/marginal-budget-and-traffic.md) | 区分预算额度和实际消耗，核词级瓶颈及新入口价值。 |
| [基础竞价与位置受控成本实验](qa228-ad-marginality-and-organic-lift/references/capabilities/bid-placement-experiment.md) | 分别看基础bid、位置溢价和实际CPA，设计可回退实验。 |
| [自然增量指标与证据审计](qa228-ad-marginality-and-organic-lift/references/capabilities/organic-lift-evidence.md) | 解释TACoS、新客与停投数据能说明什么，防止把代理指标当因果。 |
| [提价过渡与回退](qa227-mature-product-recovery/references/capabilities/price-transition-and-rollback.md) | 核允许价格、成本与真实价值，规划分段提价及失败回退。 |
| [老品下滑的漏斗与经营事件诊断](qa227-mature-product-recovery/references/capabilities/mature-product-decline-triage.md) | 先查可售、配送和漏斗，再定位页面、竞争、事件与结构。 |
| [广告组覆盖与去留审查](qa227-mature-product-recovery/references/capabilities/ad-group-coverage-review.md) | 停组前逐词核商品、匹配、启用和承接，兼顾经济止损。 |

## 这批资料保留的关键判断

TACoS下降不能单独证明自然单增加；首位溢价归零不排除首位；低CPC不保证低CPA；暂停广告组不等于删除历史；唯一词不值得为保历史无限花费。30天零单全停与唯一词零单留组的原文冲突已明确登记。原文固定天数、比例及“成交密度”解释不作为默认操作阈值或官方排名公式。

## GBrain怎么查

直接对AI说“查这批文章的竞品降价防守”“查TACoS和自然单的关系”“查老品广告组去留”。当前连接用`recall`的`entity=knowledge/apollo-wechat`和`grep`关键词检索；`grep`匹配连续子串，长问题可先拆核心术语，不是向量语义检索。

```json
{"entity":"knowledge/apollo-wechat","grep":"竞品降价","limit":5,"budget_tokens":3500}
{"entity":"knowledge/apollo-wechat","grep":"TACoS","limit":5,"budget_tokens":3500}
{"entity":"knowledge/apollo-wechat","grep":"广告组去留","limit":5,"budget_tokens":3500}
```

[8条入库摘要](gbrain/records.jsonl) · [入库回执](gbrain/import-receipt.json) · [8项内容与8个关键词回读](gbrain/verification.json)。摘要带原文和完整卡片定位；完整步骤保存在本库，不声称全文页面或向量入库。

[来源与使用限制](SOURCES.md) · [离线验证及范围](validation/README.md) · [知识库总入口](../README.md)

## 新增：第二批7篇（2026-11-24）

[按输入顺序阅读这7篇精华与方法卡](batches/20261124-batch2/README.md)：上架90/270天、Q&A225、223、222、221、220、226。另保留低样本、否词类型、数据矛盾及预算风险的边界说明，继续作为知识参考，不增加正式Skill。

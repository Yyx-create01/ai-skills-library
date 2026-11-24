# Apollo公众号第二批：7篇精华与16项方法

2026-11-24按用户输入链接的顺序蒸馏。本文和方法卡是来源可追溯的知识参考，不增加正式Skill，也没有对真实账户执行任何文中动作。

| 输入顺序 | 文章精华 | 方法卡数 |
|---|---|---:|
| 01 | [[数据研究] ASIN上架90天vs270天：4个变量决定广告怎么投](lifecycle-90-270-four-metrics/DIGEST.md) | 2 |
| 02 | [Q&A 225丨只点击不出单的词，要不要否定掉？](qa225-negative-and-report-scope/DIGEST.md) | 3 |
| 03 | [Q&A 223丨为什么我的广告点击，全都跑到商品详情页去了？](qa223-placement-and-bid/DIGEST.md) | 2 |
| 04 | [Q&A 222丨预算不多，如何在有限花费下做到长时间曝光？](qa222-limited-budget-and-pacing/DIGEST.md) | 2 |
| 05 | [Q&A 221丨广告没动，ACoS 怎么突然从 35% 涨到 60%？](qa221-acos-shock-and-structure/DIGEST.md) | 2 |
| 06 | [Q&A 220丨新品预算不多，广告该怎么打才不白烧？](qa220-new-product-budget/DIGEST.md) | 2 |
| 07 | [Q&A 226丨标品的大词，到底要打到什么程度才转长尾？](qa226-core-to-longtail-and-low-traffic/DIGEST.md) | 3 |

| 方法用途 | 来源顺序 |
|---|---|
| [历史切片四指标比较](lifecycle-90-270-four-metrics/references/capabilities/historical-four-metric-comparison.md) | 01 |
| [推守观察清的限定场景分流](lifecycle-90-270-four-metrics/references/capabilities/lifecycle-action-matrix.md) | 01 |
| [新品否词影响与拦截范围核查](qa225-negative-and-report-scope/references/capabilities/negative-scope-and-new-product.md) | 02 |
| [零单样本、相关性与经济停止](qa225-negative-and-report-scope/references/capabilities/zero-order-evidence-and-stop.md) | 02 |
| [账户份额与ASIN表现的粒度审查](qa225-negative-and-report-scope/references/capabilities/account-share-vs-asin-performance.md) | 02 |
| [定向类型与展示位置的分离排障](qa223-placement-and-bid/references/capabilities/targeting-vs-placement.md) | 03 |
| [调整后竞价与广告位经济承受力](qa223-placement-and-bid/references/capabilities/adjusted-bid-and-placement-economics.md) | 03 |
| [小预算样本与分时方案审查](qa222-limited-budget-and-pacing/references/capabilities/limited-budget-sampling-and-schedule.md) | 04 |
| [预算耗尽与复盘节奏审查](qa222-limited-budget-and-pacing/references/capabilities/budget-exhaustion-and-review.md) | 04 |
| [ACoS突升的指标与事件分解](qa221-acos-shock-and-structure/references/capabilities/acos-shock-decomposition.md) | 05 |
| [新品精简架构的证据与资源审查](qa221-acos-shock-and-structure/references/capabilities/lean-structure-evidence.md) | 05 |
| [新品预算容量与有限词池测试](qa220-new-product-budget/references/capabilities/new-product-budget-feasibility.md) | 06 |
| [零单与有限ACoS的口径一致性核查](qa220-new-product-budget/references/capabilities/zero-order-acos-reconciliation.md) | 06 |
| [核心词转长尾的阶段与经济复核](qa226-core-to-longtail-and-low-traffic/references/capabilities/core-to-longtail-economics.md) | 07 |
| [多架构低曝光的多因排障](qa226-core-to-longtail-and-low-traffic/references/capabilities/low-impression-multi-cause-triage.md) | 07 |
| [市场上限与广告互补流量审查](qa226-core-to-longtail-and-low-traffic/references/capabilities/market-ceiling-and-complementary-traffic.md) | 07 |

## 日常重点

- 上架年龄只是历史定位，不是FBA仓储库龄；不同库龄群体的中位数不等于同一ASIN成长或广告因果。四种代表模式不覆盖所有组合，三降只启动评估，不直接下架。
- 精准否定改成词组否定通常扩大拦截，不能用来释放误伤。零单概率不是词无效的后验，相关性、归因成熟与经济停止分别判断。
- 拆独立活动不创造ASIN市场搜索词份额；先核报告定义、分母、资格、完整分页和管理成本。
- 商品页或首位溢价归零不排除该位置；设置bid不同于实际CPC。建议价上限不证明已排除出价问题。
- 预算提前耗尽不证明值得加钱，日预算、同轮累计上限与实际扣费分别记录。观察成熟样本不能成为突破损失上限的理由。
- 新品CTR＜0.5%不能读成已达到0.5%；零单与有限ACoS先修口径，2.5/8美元字段未明不能当售价或毛利。

## GBrain检索

entity为`knowledge/apollo-wechat`，本批摘要前缀`APOLLO20261124B2`。16项正文/来源精确回读及16个关键词测试通过；旧批8项保持，因此Apollo累计10篇、24张方法卡。

```json
{"entity":"knowledge/apollo-wechat","grep":"零单概率","limit":10,"budget_tokens":5000}
{"entity":"knowledge/apollo-wechat","grep":"预算耗尽","limit":10,"budget_tokens":5000}
{"entity":"knowledge/apollo-wechat","grep":"生命周期","limit":10,"budget_tokens":5000}
```

`grep`是连续子串匹配，长问题先拆核心词；当前为关键词记忆检索与完整卡片定位，不声称全文页面或向量入库。摘要附原文URL与完整步骤链接。

[入库摘要](gbrain/records.jsonl) · [回执](gbrain/import-receipt.json) · [内容与关键词核验](gbrain/verification.json) · [限定验证](validation/README.md) · [来源及限制](SOURCES.md) · [Apollo总入口](../../README.md)

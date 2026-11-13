# Hanna亚马逊广告运营技能：来源与交付范围

日期：2026-11-13。类别：`skills/amazon-ecommerce/`。新增七个发现入口，合计15张能力卡。

| 入口 | 用途 |
|---|---|
| [hanna-acos-diagnosis](../skills/amazon-ecommerce/hanna-acos-diagnosis/SKILL.md) | 用于亚马逊广告ACoS升高、花费无单、成本结构失衡与高贡献流量保护。按CPC/CVR/AOV和花费订单贡献诊断，区分样本不足与经济停损；输出优先级动作。具体否词范围交否词审计，具体bid/预算配置交实验。 |
| [hanna-amazon-ads](../skills/amazon-ecommerce/hanna-amazon-ads/SKILL.md) | Hanna亚马逊广告运营总入口。用于未明确子任务的跨环节诊断、课程概览与术语，以及广告目标、流量结构、报表口径、否词检查、竞价预算实验、预算测算、自然单实验、广告相关Listing改进和广告类型选择。若需求已明确为建词库、新品测试、RES→PER迁移、ACoS诊断、老品增量或库存 |
| [hanna-growth-plan](../skills/amazon-ecommerce/hanna-growth-plan/SKILL.md) | 用于亚马逊老品已有稳定贡献后要拓量、扩中长尾/ASIN、寻找低成本替代流量，或把SP胜出候选扩到SBV/SD时，制定保护核心与限制探索的预算及复测计划。触发：老品增量、单量瓶颈、scale、alternative traffic。纯ACoS降费、新品首轮架构、单个bid/广告位试 |
| [hanna-keyword-research](../skills/amazon-ecommerce/hanna-keyword-research/SKILL.md) | 用于亚马逊广告核心词正查、同赛道ASIN反查、词表去重分层、全量词根表现计算和受控测试队列。仅迁移已验证赢家、只求预算公式或诊断现有ACoS问题时不单独触发；不把人工组合冒充真实搜索词。 |
| [hanna-new-product-launch](../skills/amazon-ecommerce/hanna-new-product-launch/SKILL.md) | 用于亚马逊广告新品或订单尚不稳定商品的首轮架构、预算情景、相关入口筛选及点击/订单进度自查。只建词库、只迁移成熟赢家、稳定老品扩量或突发库存物流异常时不单独触发。 |
| [hanna-res-per-migration](../skills/amazon-ecommerce/hanna-res-per-migration/SKILL.md) | 用于亚马逊广告把已有真实表现的搜索词/ASIN从RES探索转入PER精细管理、核心保护、源否定审核及迁移回滚。没有词级成熟证据的首次测试、纯竞价预算实验或自然增量因果测试时不单独触发。 |
| [hanna-scenario-triage](../skills/amazon-ecommerce/hanna-scenario-triage/SKILL.md) | 用于亚马逊广告遇断货/补货、大促/过季、CVR暴跌或ACoS暴涨、竞品促销、新品有投却不动等事件时，先核可售、归因和漏斗，再给分支处置、停损与恢复计划。触发：stockout recovery、conversion shock、promotion、launch troublesh |

## 来源与使用

Hanna Academy基础10节、中阶20节、高阶14节，共44节、约17.5小时。依据本地自动转写逐段阅读，关键缩写和部分算例另核画面；不等于全课逐字人工校正。卡片保留课号、时间戳、短引和视频出处，原视频、整份转写、业务账号资料及原工程未上传。课程原附件、完整客户账本未取得。

总入口按任务加载卡片；六个独立技能分别处理词库、新品测试、RES→PER迁移、ACoS诊断、老品增量、异常场景。其余九张卡经总入口调用。Listing、库存和利润只作为广告决策约束或广告相关分支。计算脚本只读取输入JSON，不连接账户；Python3标准库即可运行。

## 已完成的限定验证

- 初版30道合成实操：技能版机械26/30，无技能基线30/30；60份匿名答案的独立语义检查均通过。
- 修订三张卡的JSON数值/null输出契约；一条预算断言经独立复核改为未知，因为日均花费低于预算不能证明所有时段不受限。原始答案与断言留在本地审计。
- 修订技能版30/30机械通过（26份沿用、4份重跑）；另4道新保留题和8份修订/保留答案语义检查通过。修订断言下无技能基线29/30；不据此宣称模型能力提升或统计非劣。
- 42条名称/描述发现及9条内部路由，51/51；其中21条为保留题。15张能力卡结构/短引、七个技能格式和相对引用通过。
- 离线计算资源11项检查通过；从本机安装目录显式加载的3题通过，其中实际运行预算CLI。该加载抽测不等于桌面自动发现已被端到端验证。

测试为独立上下文代理上的合成离线任务；本次未修改真实广告账户，未验证收益。课程固定比例/点击数/天数均为经验，不是默认操作阈值。未独立核实2026当前平台政策；真实操作按当前站点字段、任务数据、有效授权与复查/回滚条件处理。来源与许可沿用上游，本库保持私有。

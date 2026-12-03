---
name: hanna-amazon-ads
description: |
  Hanna亚马逊广告运营总入口。用于未明确子任务的跨环节诊断、课程概览与术语，以及广告目标、流量结构、报表口径、否词检查、竞价预算实验、预算测算、自然单实验、广告相关Listing改进和广告类型选择。若需求已明确为建词库、新品测试、RES→PER迁移、ACoS诊断、老品增量或库存促销/CVR异常处置，优先对应独立Hanna技能；不处理一般文案、采购清货账本或其他平台广告。
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: router
  cangjie.bundle-id: bundle.hanna-amazon-ads
  cangjie.capability-count: 15
  cangjie.entrypoint-count: 7
---
# Hanna亚马逊广告运营课程 — 来源路由入口（compact pack）

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 一般电商文案、采购/清货损益账本或其他平台广告。
- 未核现行政策的资格保证、评论操纵、排名/收益承诺。

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先明确亚马逊广告的经营目标、产品阶段、利润和库存约束，再确定动作。
2. 同周期、同归因、同币种、同粒度汇总原始量后重算指标；零分母标未定义。
3. RES探索与PER保护是投放角色；迁移先核新PER获量及表现，再考虑原RES精否。
4. 有单词频只筛候选；词根CVR必须包含相关零单搜索词，少量订单不证明稳定高转化。
5. 固定bid、位置调整上限、建议bid和实际CPC分别记录；预算情景不承诺订单或自然增量。
6. 课程百分比、步长和天数是经验参数；真实动作按任务已有授权、当前站点规则与观测回滚条件执行。
7. SQP 联合诊断按“市场需求 → 流量份额 → 点击后成交”，分别命名点击/曝光、购买/点击、购买/查询量与购买份额。先读 report-audit 的分母字典；自然位稳定或广告转化改善不能直接证明自然单变化，需 organic-test 的测量边界。完整同词跨周分析交 `amazon-sqp`（已安装时），不能用不同周词表合计代替固定词池。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 亚马逊广告目标设定；冲排名还是保利润；按稳定性判断运营阶段；广告管理节奏与人力配置 | references/capabilities/hanna-goal-setting.md | references/capabilities/hanna-market-structure.md、references/capabilities/hanna-budget-scenario.md |
| 亚马逊广告流量结构判断；标品非标品投放方向；属性细分赛道选择；ABA与商机探测器结构分析 | references/capabilities/hanna-market-structure.md | references/capabilities/hanna-keyword-research.md、references/capabilities/hanna-goal-setting.md |
| 亚马逊广告关键词研究；ASIN反查与词库去重；词根CVR计算；核心流量转化词根组合；关键词测试队列 | references/capabilities/hanna-keyword-research.md | 已晋级为独立 Skill `hanna-keyword-research`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 亚马逊新品广告架构；不稳定商品重做测试；有限预算首轮分批投放；新品点击不足排障；新品订单进度自查 | references/capabilities/hanna-new-product-launch.md | 已晋级为独立 Skill `hanna-new-product-launch`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 亚马逊广告RES转PER；自动广泛好词迁移精准；迁移后是否否定源词；核心词独立保护；迁移承接验收与回滚 | references/capabilities/hanna-res-per-migration.md | 已晋级为独立 Skill `hanna-res-per-migration`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 选择广告报告；合并同词数据；重算加权指标；核对日期与归因；比较推广与购买SKU | references/capabilities/hanna-report-audit.md | references/capabilities/hanna-acos-diagnosis.md、references/capabilities/hanna-negative-audit.md、references/capabilities/hanna-bid-budget-test.md |
| 诊断ACoS变高；排查无单花费；分析花费结构；保护高贡献投放；决定优化优先级 | references/capabilities/hanna-acos-diagnosis.md | 已晋级为独立 Skill `hanna-acos-diagnosis`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 审查否词候选；防止否词误伤；选择精准或词组否定；检查无关属性；分析全量词根表现 | references/capabilities/hanna-negative-audit.md | references/capabilities/hanna-report-audit.md、references/capabilities/hanna-acos-diagnosis.md、references/capabilities/hanna-res-per-migration.md |
| 选择加预算还是加价；测试广告位溢价；迁移核心预算；分批收缩支出；检验低份额扩量假设 | references/capabilities/hanna-bid-budget-test.md | references/capabilities/hanna-report-audit.md、references/capabilities/hanna-acos-diagnosis.md、references/capabilities/hanna-budget-scenario.md、references/capabilities/hanna-res-per-migration.md、references/capabilities/hanna-organic-test.md |
| 按目标单量估预算；换算广告订单占比；测算CPA和点击需求；比较预算情景；检验资金库存缺口 | references/capabilities/hanna-budget-scenario.md | references/capabilities/hanna-goal-setting.md、references/capabilities/hanna-report-audit.md、references/capabilities/hanna-bid-budget-test.md、references/capabilities/hanna-new-product-launch.md |
| 亚马逊老品增量规划；相关中长尾与商品流量拓展；低成本替代关键词比较；SP胜出候选跨广告类型扩展 | references/capabilities/hanna-growth-plan.md | 已晋级为独立 Skill `hanna-growth-plan`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 自然单目标关键词筛选；SQP PI解释与候选排序；关键词自然位广告实验；广告蚕食与全盘结果复盘 | references/capabilities/hanna-organic-test.md | references/capabilities/hanna-report-audit.md、references/capabilities/hanna-market-structure.md、references/capabilities/hanna-keyword-research.md、references/capabilities/hanna-bid-budget-test.md、references/capabilities/hanna-growth-plan.md、references/capabilities/hanna-budget-scenario.md |
| 断货前广告收缩与补货恢复；大促前中后及季节切换处置；CVR暴跌和ACoS暴涨排障；竞品促销影响应对；新品推不动漏斗诊断 | references/capabilities/hanna-scenario-triage.md | 已晋级为独立 Skill `hanna-scenario-triage`（已安装时优先直接使用；本卡仅作原文与背景补充） |
| 广告转化相关Listing事实核验；广告关键词与标题五点布局；AI生成Listing事实审核；页面改动草稿与差异交付 | references/capabilities/hanna-listing-improve.md | references/capabilities/hanna-acos-diagnosis.md、references/capabilities/hanna-scenario-triage.md、references/capabilities/hanna-keyword-research.md、references/capabilities/hanna-market-structure.md、references/capabilities/hanna-report-audit.md |
| 亚马逊广告类型选择；商品ASIN与类目定向筛选；SP胜出候选跨类型复测；自有ASIN防守与蚕食检查 | references/capabilities/hanna-ad-type-targeting.md | references/capabilities/hanna-new-product-launch.md、references/capabilities/hanna-growth-plan.md、references/capabilities/hanna-market-structure.md、references/capabilities/hanna-keyword-research.md、references/capabilities/hanna-bid-budget-test.md、references/capabilities/hanna-report-audit.md |

**非能力类查询**：
- 书名/作者/章节/整书概览 → references/overview.md
- 术语解释 → references/glossary.md
- 决策规则速查（不需要原文依据时） → references/cheatsheet.md
- 完整意图与关键词索引（本表未覆盖的意图先查这里） → references/capability-index.md

## 加载规则

- 每次任务先读本文件，再按路由表加载 **1** 张能力卡；任务明确跨域时最多加载 2 张。
- 概览/书名类问题不加载能力卡，用「核心原则」与 overview.md 回答。
- 路由表与 capability-index.md 都无法命中的意图，明确告知超出本书范围，不要硬套。

## 边界与判停

- 缺币种、周期、归因或关键分母时，输出缺口和条件方案，暂停数值动作。
- 只在当次授权覆盖的范围操作真实账户；输入冲突或超过止损条件时暂停、复核或按计划回滚。
- 重要结论依赖未取得附件/未知工具公式/未经验证因果时，标为假设或待核，不补造。

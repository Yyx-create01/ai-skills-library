---
name: zach-search-term-report-analyzer
description: 分析亚马逊SP/SB/SD广告搜索词与ASIN报告，清洗聚合、词根分类、买逛意图分层、受限测试、目标CPA预警与暂停、逐词否定范围审计，输出CSV、Markdown和HTML。适用于搜索词分析、否词和商品否定；BA热门搜索词、SQP和纯ACoS来源诊断分别使用对应技能。
---

# 广告搜索词分析与否词审计

用搜索词报表和品类词根标出买、逛、待定及命中依据。仅取意图线索，投放、暂停及否定按主流程的累计 CPA、逐词证据和命中范围复核。 [区分搜索词中的购买和浏览意图](references/search-intent/usage.md)

本入口已吸收 `negative-keyword-optimizer`。保留 Zach 的清洗、7/14/30天聚合、模板和输出能力；执行统一规则，不再使用旧固定金额、点击门槛证明无效或核心词无限保护。

## 输入与模式

- **完整报告模式**：CSV/XLSX/XLSM/XLS、单ASIN、品牌、目标ACoS、站点和币种，商品事实或Listing快照。多ASIN先拆分，SP/SB/SD分别保持归因口径。
- **轻量否词模式**：可用粘贴表格、词列表或商品ASIN列表。缺指标只判断有证据的需求匹配，不补造CVR、利润、预算或效率结论，不强制用户准备另一份报告。
- 复用本会话已给出的参数。缺目标、币种、客单价等仍可清洗与描述，缺预算时不能默认为固定美元金额或建议无限续测。

先读 [统一决策规则](references/decision_rules.md)。涉及精准/词组、广告组/活动或否定ASIN时，再读 [否定策略与范围审核](references/negative-targeting.md)。

## 完整报告流程

路径均相对本Skill目录；Windows用 `python -X utf8`。输出放本次工作目录。

```bash
python scripts/prepare_search_term_analysis.py <report.csv> --asin B0XXXXXXXX --brand ExampleBrand --target-acos 0.20 --site US --output-dir <work/intermediate>
```

可选 `--report-type SP`、`--windows 7,14,30`、`--listing-context-file <listing.md>`。字段见 [映射](references/field_mapping.md)，管线见 [架构](references/architecture.md)。

读取工作簿和 [分类指南](references/term_classification.md)，分类词根，逐个审核全部否定候选、品牌和ASIN及偏离词根的长尾词；写 `root_classifications.json`。词根是背景，不替代单词成熟证据。没有证据时保留 `needs_listing_check: true`，不为了降低待判定占比强行分类。

准备本次 `policy.json`，格式见 [示例](examples/policy-sample.json)。例：本次币种USD、声明客单价30、目标ACoS20% → CPA6，预警6，暂停12。`attribution_mature` 按实际报表归因成熟度填写；`baseline_reliable` 表示是否有足够且同口径基准，不能自动设真。

```bash
python scripts/finalize_search_term_report.py <work/intermediate/workbook.json> --classifications <work/intermediate/root_classifications.json> --policy <work/policy.json> --output-dir <work/report>
```

六类输出：Markdown、全词明细CSV、否词候选CSV、交互HTML、汇报HTML、运行JSON。暂停测试单独展示，不混入否词CSV。两个HTML自包含。CSV保留预算、币种、归因、证据与范围字段。缺订单数据是未知，不是零单。

## 审核与执行

核对原始总计、归因与日期、缺失字段、词与词根样本来源、所有否定的逐词证据及完整命中范围、暂停对象、上限与复盘节点。聚合至ASIN/搜索词的结果不能直接映射成活动级批量操作；先定位原始campaign/group/target ID。所有输出均为建议，执行真实修改按用户当前授权；授权已覆盖时不重复询问，记录原值和回滚条件。

报告须把“归因未成熟／样本不足／语义不匹配／经济止损”分开。待判定占比仅披露，不为了达到10%而伪造结论。低样本有单词不自动放量，高贡献入口渐进调整。仅缺页面文字不证明产品没有能力；Listing词面覆盖是检查线索，反馈修改需真实商品证据。

旧 `analyze_search_term_decisions.py` 已停止运行，不允许绕过统一规则。此包是 Zach MIT 原版的维护衍生版，原提交和许可见 `UPSTREAM.json` 与 `_attribution/`。

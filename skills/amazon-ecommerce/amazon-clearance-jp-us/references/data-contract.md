# 数据要求、关联与脚本输入

## 来源分工

| 数据 | 必要字段与核对 |
| --- | --- |
| 库存/库龄 | 店铺、SKU/MSKU、ASIN、父ASIN、快照日、可售/不可售/预留/在途定义、总数、库龄各桶、体积及单位、尺寸分段。说明预留是否已经包含在FBA总量，不能再加一次。 |
| 成本/重量 | 单件采购成本及币种、单件头程及币种、包装尺寸、官方分段/重量、实重与实抛。用户指定实抛可作测算口径，但不能冒充官方移除计费重量。 |
| 产品表现 | 起止日、店铺、ASIN/SKU、销量、订单、销售额、Sessions、广告费/点击/直接订单/直接销售额、自然订单、退款及促销。月数据可只有月标识，实际覆盖日另记。 |
| 订单利润 | 币种、成本/FBA/平台费/运费/促销/退款/仓储/广告各项，核实正负号及毛利润包含项。 |
| listing/搜索词（可选） | 价格、标题亮点、搜索词点击/花费/成交及相关性；可提出定向优化，不自动改链接。 |
| 费率证据 | 站点、官方链接/后台截图或报表、适用时间、含税、单位、尺寸/品类、最低件费、仓储利用率及资格。 |
| 批量清货 | 站点、币种、后台资格及可处理数量、不可售原因、尺寸分组/计费重量（美国lb）、ASP或评估价值代理及期间、本站清货佣金与处理费来源、回收比例情景。已提交时收集订单/货件的提交、取消、出库及付款状态与数量；不要为获得数据试提交不可撤销订单。 |

按店铺＋ASIN＋SKU粒度匹配，处理同ASIN多MSKU及SKU后缀，不静默去掉“-JP”等。父体汇总行和子体明细不得双算；多SKU归为一行必须明确分摊或保持ASIN粒度，不能对每个SKU复制整行销量。

库存与库龄快照不一致时先衔接：总库存减少可按FIFO扣最老桶；增加但无入仓证明的数量记未知库龄，不能自称新货。区间上界与真实最高库龄不同，例如“366+”不能以366永不跨入456。缺入仓日时上界应开放/保守，或标无法确定。

“可售月＝库存÷IF(7日销量=0,1,7日销量)÷4”中分母1是防除零占位。7日销量为0时不得反推真实卖速或自然销量为1件/周；直接用7日实际销量÷7。

自然订单为负、广告归因超过总订单、期间不同均需异常标记。归因广告订单可能跨ASIN/存在窗口重叠，不能直接当新增订单。自然卖速用历史自然订单/期间估计时，说明每单件数及停投保留率假设。

## 现有项目经验（非固定参数）

每次按本次店铺、父体与SKU确认范围，不将其他美国店铺的相似产品混入。共享版本不包含真实SKU/ASIN、店铺或库存快照；业务原始文件独立留存。

新数据“2026.10月覆盖10/1—10/29”按29天实际处理，既不能当31天也不能自动补成10/30或外推整月。报告更新请求只更新指定内容，不顺带重算不相关策略。

## 计算辅助脚本

`clearance_math.py`使用Python标准库，仅提供独立核算；不生成Excel、不联网、不修改原始资料。执行：

```text
python scripts/clearance_math.py --input normalized.json --output result.json
python scripts/clearance_math.py --self-test
```

normalized.json字段（全部金额不含展示千分位，日期ISO）：

```json
{
  "market": "US",
  "start_date": "2026-11-02",
  "end_date": "2026-12-31",
  "age_snapshot_date": "2026-11-02",
  "fx_to_cny": 7,
  "include_disposal": true,
  "terminal_action": "dispose",
  "rates": {
    "verified_for_plan": true,
    "source": "本次已核对的政策/后台来源",
    "verified_on": "2026-11-02",
    "volume_unit": "ft3",
    "basic_by_month": {"2026-11": 2.4, "2026-12": 2.4},
    "util_by_month": {"2026-11": 0, "2026-12": 0},
    "assessment_day": 15,
    "age_bands": [
      {"min_days": 0, "max_days": 180, "volume_rate": 0, "min_per_unit": 0},
      {"min_days": 181, "max_days": 210, "volume_rate": 0.5, "min_per_unit": 0},
      {"min_days": 211, "max_days": 240, "volume_rate": 1, "min_per_unit": 0},
      {"min_days": 241, "max_days": 270, "volume_rate": 1.5, "min_per_unit": 0},
      {"min_days": 271, "max_days": 300, "volume_rate": 5.45, "min_per_unit": 0},
      {"min_days": 301, "max_days": 330, "volume_rate": 5.7, "min_per_unit": 0},
      {"min_days": 331, "max_days": 365, "volume_rate": 5.9, "min_per_unit": 0},
      {"min_days": 366, "max_days": 455, "volume_rate": 6.9, "min_per_unit": 0.3},
      {"min_days": 456, "max_days": null, "volume_rate": 7.9, "min_per_unit": 0.35}
    ]
  },
  "skus": [{
    "sku": "DEMO-ONLY", "name": "合成演示品", "qty": 10,
    "volume": {"value": 0.01, "unit": "ft3"},
    "purchase_cny": 14, "freight_local": 0.5,
    "disposal_fee_local": 1, "disposal_quote_confirmed": false,
    "processing_extra_per_unit_local": 0, "processing_extra_confirmed": false,
    "ages": [{"min_days": 400, "max_days": 455, "qty": 10}],
    "scenarios": [{
      "name": "现价限额", "price_local": 8, "units_per_day": 0.2,
      "commission_rate": 0.15, "refund_rate": 0.03,
      "fba_per_unit_local": 3, "other_per_unit_local": 0,
      "ad_budget_local": 20
    }]
  }]
}
```

这是格式演示，不是可复制的店铺真实输入。特别是util_by_month必须先按账户/分段资格计算；0需有证据或明确的临时豁免假设。不同尺寸/品类费率的SKU分开调用，不能共享一个不适用费率卡。

rates.verified_for_plan不是脚本自行认证：填写者必须查到来源、生效期、季节/类别。历史费率不可直接标真。超龄费档从0连续覆盖且末档开放；ages是按FIFO排序、互不重叠的年龄桶，数量需等于当前供处理库存。未知库龄不要编年龄，应先给保守上下界并标注，无法界定时停止确定性核算。

脚本按每日开盘库存、当日均匀销量估算，利用附加仅按年龄超过30天部分；每月评估日按当天销售前库存。销售计划参数由分析者验证，脚本不会把预算自动变成销量。处理期复杂账单用独立估算后的每件追加参数，不能从本脚本0推断免收。

terminal_action=retain且期末有余货时，脚本保留成本资产、给已售部分损益及未收回成本，完整清货总亏损留空，且不输出确定最优方案。此时需补齐后续处置/持有边界才能完成全方案比较。

## 可选：本站全量批量清货候选

在US或JP的单个SKU中可加入 `liquidation` 对象；不提供就不自动建此渠道。下例为US：market/currency必须与计划站点/币种一致；JP改为JP/JPY并使用日本本币参数。此对象只测“本次Q件全被接收”的即时处理假设，资格不能代替买家接收保证。部分可处理时分拆互不重叠的库存批次，再把不可处理部分的销售/弃置/持有结果桥接回全批；不得用全量函数掩盖缺口。

```json
{
  "market": "US",
  "currency": "USD",
  "eligibility": "unknown",
  "eligibility_source": "本次后台资格状态或尚未核实说明",
  "value_basis_local": 10,
  "value_basis_source": "合成演示：历史ASP代理，不是亚马逊报价",
  "processing_fee_per_unit_local": 0.25,
  "fee_source": "本次已核对的处理费来源及适用期",
  "other_cost_local": 0,
  "other_cost_note": "合成演示基线：提交前费用与利用率附加等待核查，不代表免收"
}
```

`value_basis_local`为单件评估价值代理（US=USD，JP=JPY），不是采购成本或已扣费净回收；`other_cost_local`为本批整笔额外费用（不是单件），包括计划开始至提交前持有，以及未获豁免的其他费用，不能重复放进处理费。输入必须附说明，0不代表确认免费。JP收费版的标准件处理费50JPY、大件/特殊处理160JPY，佣金11%；US用美元重量档、佣金15%。日本旧免费期不可直接用于当前计划。

`eligibility`取 `confirmed` / `unknown` / `ineligible`。未知资格可以输出条件金额，但不参与最低亏损候选选择；不符合资格不输出清货金额。confirmed也只在全量接收假设下参与比较；脚本不判断宏观需求或保证接收。

`calculate_plan`输出一个本站批量清货候选，嵌套5%、7.5%、10%三档 `recovery_cases`，以最高情景亏损（5%）作保守比较，不把10%单独当可选择动作。5%不是保证下限，须另外测无清货人/取消及费用恢复的后备情景。未提供此对象的模型推荐不包括批量清货，不能称已覆盖所有途径。

单独核算用 `liquidation_scenarios(...)` 的本币字段；也可调用限定币种的 `us_liquidation_scenarios(...)` / `jp_liquidation_scenarios(...)`。处理费帮助函数为 `us_liquidation_processing_fee(...)`、`jp_liquidation_processing_fee(standard)`。超过2lb（美国标准）/10lb（美国其他组）的重量进位在用户来源中未明确，函数要求显式选择比例估算或有证据的进位规则，不默默按整磅进位。真实计划优先采用已核实单件处理费。零售后的期末清货、订单取消、回款日和复杂税务由报告分段桥接，不能伪装成脚本已模拟。

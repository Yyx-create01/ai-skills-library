# 测算合同 v1

输入JSON包含 `project_id`、`marketplace`、`currency`、`as_of`（ISO日期）、`scenarios`。情景建议 `conservative/base/optimistic`，也可按用户指定命名；不自动生成未知情景。

情景数值都使用 `{ "value": 12.5, "status": "quoted", "source": "报价编号/文件位置", "as_of": "2026-11-18" }`。状态为 `observed/quoted/estimated/unknown`；unknown的value应为null。裸数兼容但一律视为未注明来源的估算。已观测/报价值需有source和as_of，否则降为估算并提示。脚本不核验来源真假。

`unit` 必填：

| 字段 | 单位和口径 |
|---|---|
| revenue | 每单成交收入，扣折扣，不含代收销售税；退款预期在returns中单独核算 |
| ad_revenue | 同一广告订单口径的广告归因销售额，作为ACoS分母；与revenue差异要解释 |
| ad_cost | 每个广告订单的广告成本，用于广告后利润 |
| retained_profit | 期望保留的每单利润，扣广告和开发摊销后 |
| ad_cvr | 同站点、同SKU、同归因窗口广告订单/点击，0–1；0时允许CPC为0 |
| development_amortization | 每单开发/模具/测试费用摊销；为0时也须显式说明 |

`costs`必填且所有项显式提供，0代表有依据的零费用：
`procurement/packaging/inbound_freight/inbound_duty/fba/referral/promotion/storage/returns/other_variable`，均为每单金额。平台佣金先按实际佣金基数与费率换算成referral；不固定15%。promotion不重复扣除已在revenue中扣掉的折扣。storage为体积、库存天数与适用费率测算的每单摊额；returns为预期退款和处理损失减可回收价值的增量准备，避免重复扣已计成本。

`inventory`必填：`quantity/moq/deposit_rate/fixed_tooling/fixed_testing/other_fixed/launch_ads/cash_buffer_rate/production_days/shipping_days/sell_through_days/payout_lag_days`。数量、MOQ、天数为非负整数；quantity>0，MOQ>0；比例在0–1内。开发摊销与固定现金支出分别计入利润与现金，不在同一利润公式重复扣。

公式：

```
pre_ad_contribution = revenue - sum(costs)
post_ad_contribution = pre_ad_contribution - ad_cost
post_ad_after_development = post_ad_contribution - development_amortization
break_even_acos = pre_ad_contribution / ad_revenue
target_cpa_raw = pre_ad_contribution - development_amortization - retained_profit
target_cpa = max(0, target_cpa_raw)
allowed_cpc = target_cpa * ad_cvr
```

盈亏平衡ACoS不含开发摊销，另输出含开发摊销的ACoS。贡献利润为负时保留负的比值和不可行状态，不包装成可投放预算。所有比值输出小数；展示百分比时乘100并注明单位。

现金模型为保守的**首批现金暴露上限**，不是逐日峰值现金流：全部采购、包装、头程、关税 + 固定开发/测试/其他投入 + 首发广告准备金，再加显式缓冲比例；不扣预计销售回款。不包含已由成交收入结算扣取的FBA、佣金等周转资金，额外储备应放other_fixed或单列补充，不冒充完整现金流预测。

支付节点：第0天采购与包装订金；生产结束付尾款、头程和关税；首发广告在到货日预留；固定投入第0天；缓冲金第0天预留。首次可能回款=生产天数+运输天数+回款延迟，批次卖完并回款=再加售罄天数；这是用户交期假设，不含平台扣留、断货和补货滚动。定金以外的真实账期不同，应修改节点记录后另算。

高利润不代表可以量产。任何结论需同时披露MOQ约束、现金上限、关键缺失和产品验证状态。

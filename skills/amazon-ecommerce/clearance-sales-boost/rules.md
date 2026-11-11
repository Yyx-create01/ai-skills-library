# 亚马逊清货动销 — 规则引擎

本文件是亚马逊清货动销技能的规则引擎核心，包含所有量化阈值、通道成本模型、决策树、场景规则和公式推导。SKILL.md 引用本文件中的详细判断逻辑。

---

## 一、数据模型与字段映射

### 1.1 统一库存记录（每条 ASIN 一条）

所有分析基于统一数据模型。字段来源优先级：CSV 原始数据 > 手动输入 > 默认值。

| 字段 | 类型 | 来源 | 说明 |
|------|------|------|------|
| `asin` | str | 必填 | Amazon Standard Identification Number |
| `sku` | str | 可选 | Seller SKU |
| `fnsku` | str | 可选 | FBA Fulfillment Network SKU |
| `product_name` | str | CSV/手动 | 产品标题 |
| `category` | str | 配置 | Amazon 类目路径 |
| `fba_available` | int | 库存健康报告 | FBA 可售数量 |
| `fba_inbound` | int | 库存健康报告 | 在途数量 |
| `fba_reserved` | int | 库存健康报告 | 预留数量 |
| `fba_total` | int | 计算/CSV | FBA 总库存 |
| `fba_aged_180_270` | int | 库龄报告 | 180-270天库龄 |
| `fba_aged_270_365` | int | 库龄报告 | 270-365天库龄 |
| `fba_aged_365_plus` | int | 库龄报告 | 365天以上库龄 |
| `age_days` | int | 库龄报告 | 最早入库天数 |
| `est_ltsf_amount` | float | 库存健康报告 | 预估长期仓储费 |
| `landed_cost_per_unit` | float | 配置/手动 | 单件落地成本（含采购+物流+ prep） |
| `fba_fee_per_unit` | float | 配置/手动 | 单件 FBA 配送费 |
| `referral_fee_pct` | float | 配置（默认15%） | 销售佣金比例 |
| `storage_fee_per_unit_month` | float | 配置/计算 | 月度仓储费/件 |
| `current_price` | float | 库存健康报告/手动 | 当前售价 |
| `msrp` | float | 手动 | 建议零售价 |
| `daily_velocity` | float | 计算 | 日均销量（30天） |
| `units_sold_30d` | int | 业务报告 | 近30天销量 |
| `gross_margin_per_unit` | float | 计算 | 单件毛利 = 售价 - 成本 - FBA费 - 佣金 |
| `gross_margin_pct` | float | 计算 | 毛利率 |
| `review_count` | int | 手动 | 评价数 |
| `review_rating` | float | 手动 | 星级评分 |
| `size_tier` | str | 配置 | 尺寸等级 |
| `is_hazmat` | bool | 配置 | 是否危险品 |
| `is_restricted_for_liquidation` | bool | 配置 | 是否被清货计划排除 |

### 1.2 三种 CSV 报表字段映射

#### 1.2.1 库存健康报告 (Inventory Health Report)

| Seller Central 原始字段 | 映射目标 | 备注 |
|---|---|---|
| ASIN | `asin` | 主键 |
| SKU | `sku` | |
| Fulfillable Quantity | `fba_available` | |
| Inbound Quantity | `fba_inbound` | |
| Reserved Quantity | `fba_reserved` | |
| Your Price | `current_price` | |
| Estimated long-term storage fee | `est_ltsf_amount` | 下一个收费日预估 |
| Product Name | `product_name` | |

#### 1.2.2 FBA 库龄报告 (FBA Aged Inventory Report)

| Seller Central 原始字段 | 映射目标 |
|---|---|
| ASIN | `asin` |
| SKU | `sku` |
| qty-to-be-charged-longTermStorageFee-6-mo | `fba_aged_180_270` |
| qty-to-be-charged-longTermStorageFee-12-mo | `fba_aged_270_365` |
| qty-to-be-charged-longTermStorageFee | `fba_aged_total` |
| age-of-oldest-unit-days | `age_days` |
| estimated-long-term-storage-fee | `est_ltsf_amount` |

#### 1.2.3 按 ASIN 业务报告 (Business Report by ASIN)

| Seller Central 原始字段 | 映射目标 |
|---|---|
| (Child) ASIN | `asin` |
| (Parent) ASIN | `parent_asin` |
| Title | `product_name` |
| Sessions - Total | `asin_session_count_30d` |
| Page Views - Total | `asin_page_views_30d` |
| Units Ordered | `asin_ordered_units_30d` |
| Ordered Revenue | `asin_ordered_revenue_30d` |
| Unit Session Percentage | `asin_conversion_rate_30d` |

### 1.3 手动输入最低要求

至少提供以下字段：
- ASIN（必填）
- 当前库存量（必填）
- 单件落地成本（必填）
- 当前售价（必填）
- 日均销量估算（必填）

缺失字段使用 `product_config.py` 中的默认值兜底。

---

## 二、紧急度分类体系

### 2.1 五级库龄分层

| 层级 | 天数范围 | 标签 | 颜色 | LTSF 状态 |
|------|---------|------|------|----------|
| Normal | 0-90天 | 正常 | 🟢 #22c55e | 无风险 |
| Monitor | 90-180天 | 关注 | 🔵 #3b82f6 | 临近关注 |
| High | 180-270天 | 高风险 | 🟡 #f59e0b | 即将触发 LTSF |
| Critical | 270-365天 | 紧急 | 🟠 #f97316 | LTSF 已触发 |
| Emergency | 365+天 | 危急 | 🔴 #ef4444 | LTSF 叠加 |

### 2.2 流速评分（0-10分）

```
基准流速:
  high_velocity:   >= 5 件/天 → 评分 7-10（线性映射）
  moderate_velocity: 1-5 件/天 → 评分 4-7
  slow_velocity:     0.14-1 件/天（1-2件/周） → 评分 1-4
  dead_velocity:     0 件/天 → 评分 0
```

流速趋势调整：
- 近7天日均/近30天日均 > 1.3 → accelerating（趋势向好，评分+1）
- 近7天日均/近30天日均 < 0.7 → decelerating（趋势恶化，评分-1）

### 2.3 毛利分层

| 层级 | 毛利率 | 标签 | 清货意义 |
|------|--------|------|---------|
| Negative | < 0% | 负毛利 🔴 | 卖一件亏一件，仅可做移除/清货 |
| Thin | 0-10% | 薄利 🟡 | 有限的降價空間，折扣 ≤ 15% |
| Moderate | 10-25% | 中等 🔵 | 多数通道可行，有操作空间 |
| Healthy | > 25% | 健康 🟢 | 不应是清货问题，检查 Listing/广告 |

### 2.4 紧急度矩阵（库龄 × 毛利）

| 库龄\毛利 | Negative | Thin | Moderate | Healthy |
|-----------|----------|------|----------|---------|
| Emergency | CRITICAL | CRITICAL | CRITICAL | CRITICAL |
| Critical | CRITICAL | CRITICAL | CRITICAL | HIGH |
| High | CRITICAL | HIGH | HIGH | MEDIUM |
| Monitor | HIGH | MEDIUM | MEDIUM | LOW |
| Normal | MEDIUM | MEDIUM | LOW | LOW |

**流速修正**：零销量（dead velocity）+ 非 CRITICAL → 自动升一级

### 2.5 LTSF 风险标记

`ltsf_risk_flag = True` 当：
- `age_days >= 365 - LTSF_RISK_DAYS`（默认 LTSF_RISK_DAYS = 30，即335天起预警）
- 或 `est_ltsf_amount > 0`（已有 LTSF 预估金额）

---

## 三、七大通道成本模型

### 3.1 通用公式

对每个（产品, 通道）组合：

```
净回收(NET_RECOVERY) = (通道价格 × 预计售出量 × (1 - 佣金率))
                       - (FBA配送费 × 售出量)
                       - 通道专有成本

总成本(TOTAL_COST) = (落地成本 × 售出量) + 已产生仓储费 + LTSF

净损益(NET_PL) = 净回收 - 总成本

ROI = 净回收 / 总成本 - 1.0

回收率 = 净回收 / (原价 × 售出量)   # 账面价值回收比例

清货天数 = 库存量 / (日均销量 × 流速乘数)

风险调整ROI = ROI × (1 - 风险因子)
```

### 3.2 通道 1: Coupon + 降价

**适用条件**：所有产品

**折扣策略**（自动建议）：
- CRITICAL: 建议折扣 15-40%（min(0.40, max(0.15, -毛利率 + 0.05))）
- HIGH: 建议折扣 10-30%
- MEDIUM/LOW: 建议折扣 5-20%

**成本构成**：
```
新售价 = 原价 × (1 - 折扣率)
Coupon 面值 = 新售价 × 10%（建议值）
Coupon 成本 = (Coupon面值 + $0.60兑换费) × 售出量 × 兑换率（默认10%）
通道成本 = (原价 - 新售价) × 售出量 + Coupon成本
```

**流速乘数**：1.2x - 5.0x（与折扣深度正相关，受评分/评价数修正）

**风险因子**：0.10（低风险——卖家完全可控）

### 3.3 通道 2: Amazon Outlet Deal

**适用条件**：FBA 产品 + Amazon 邀请 + 评分 ≥ 3.0

**折扣**：典型 25-60%（默认 35%）

```
Outlet 价 = 原价 × (1 - 折扣率)
Outlet 处理费 = $0.50/件（估算）
通道成本 = (原价 - Outlet价) × 售出量 + Outlet处理费 × 售出量
```

**流速乘数**：2.0x - 8.0x

**风险因子**：0.35（需要 Amazon 邀请，审批不确定；流量相对有限）

**不适用标记**：如无法从 CSV 确认有 Outlet 邀请，标记 `⚠️ 需确认是否有Outlet邀请`

### 3.4 通道 3: Deal 站 (Slickdeals / Kinja 等)

**适用条件**：评分 ≥ 4.0 + 评价 ≥ 50

**折扣**：典型 40-70%（默认 55%）

```
Deal 价 = 原价 × (1 - 折扣率)
Deal 佣金 = Deal价 × 售出量 × 10%（5-15%）
通道成本 = (原价 - Deal价) × 售出量 + Deal佣金
```

**流速乘数**：5.0x - 30.0x（爆发力最强）

**风险因子**：0.45（Deal 站可能拒稿；Deal 用户评价苛刻；品牌形象影响）

**附加风险提示**：
- 大量低价成交可能拉低历史售价（影响后续定价）
- Deal 站用户退货率偏高
- 一周内涌入大量新评价（可能触发 Amazon 审查）

### 3.5 通道 4: 捆绑销售 / BOGO

**适用条件**：自有互补产品有库存 + 评分 ≥ 3.5 + 评价 ≥ 10

**折扣**：典型 15-35%（默认 25%）

```
有效单价 = 原价 × (1 - 捆绑折扣率)
通道成本 = (原价 - 有效单价) × 售出量（无额外费用）
```

**流速乘数**：1.5x - 4.0x

**风险因子**：0.15（品牌感知好，但没有流量爆发力）

**互补产品匹配**：
- 同品牌同类目下的配套产品（如：端子套件 + 热缩管）
- 使用场景重叠产品（如：车用电池线 + 电池端子）
- 捆绑价应低于「分别购买的总价」

### 3.6 通道 5: 广告强推

**适用条件**：毛利率 ≥ -10%（至少需要能承受一定广告亏损）

```
目标日均销量 = 库存量 / 60天
增量销量 = max(0, 目标日均 - 当前日均)
所需点击 = 增量销量 / CVR基准(默认5%)
广告预算 = 所需点击 × CPC(默认$0.80)

净回收 = (原价 × 售出量) - 佣金 - FBA费 - 广告预算
```

**流速乘数**：1.5x - 5.0x（取决于预算）

**风险因子**：0.40（ACoS 可能失控；广告流量不一定等于购买流量）

**重要限制**：
- 仅适用于 Moderate/Monitor 紧急度层级
- 如果毛利率 < 0，跳过此通道
- 广告预算不应超过「库存价值 × 20%」

### 3.7 通道 6: Removal Order (移除/销毁)

**适用条件**：所有 FBA 产品

**销毁模式**：
```
移除费 = 按尺寸等级（标准$1.50 / 大件$3.00 / 超大件$5.00）
总移除成本 = 移除费 × 库存量
净回收 = $0
总成本 = 落地成本 × 库存量 + 移除费 × 库存量 + LTSF
净损益 = -总成本（全额损失）
ROI = -100%
```

**退回模式**：
```
移除费（含退运费）= 销毁费 + $0.50/件
净回收 = 落地成本 × 15%（通过其他渠道的可能回收）
净损益 = 净回收 - 总成本
```

**何时胜出**：当所有其他通道的净回收 < 移除费时（即卖一件亏的比移除费还多）

**风险因子**：销毁 0.0（确定结果）/ 退回 0.25

### 3.8 通道 7: FBA 清货计划 (FBA Liquidations Program)

**适用条件**：
- FBA 产品
- 非危险品
- 非限制类目（消耗品、个护、特定电子产品不可用）

**成本模型**：
```
清货回收 = MSRP × 回收率（约 5-20%，默认 10%）× 库存量
处理费 = 已含在回收率中（Amazon 直接扣除）
净回收 = 清货回收
清货周期 = 约 30 天
```

**风险因子**：0.05（Amazon 官方保障，确定性极高）

**何时胜出**：
- 产品已被判死刑（无其他通道可行）
- 回收金额 > 移除销毁的负收益
- 不想折腾（一键提交，Amazon 全权处理）

---

## 四、什么都不做的基线模型

```
自然销量90天 = 日均销量 × 90
剩余库存 = max(0, 库存量 - 自然销量)
仓储费90天 = 月仓储费率 × 3 × 平均库存
LTSF暴露 = 预估LTSF金额
剩余库存成本 = 落地成本 × 剩余库存（潜在全损）

净损益 = 自然销售收入(扣除费用) - 总成本
```

此基线用于横向对比所有通道——每个通道的 NET_PL 必须优于 "什么都不做"，否则不值得执行。

---

## 五、三层决策引擎

### 5.1 Tier 1：紧急度阀门

基于库龄层级的通道预筛选：

| 库龄层级 | 可用通道 | 目标 |
|---------|---------|------|
| Emergency (365+) | Removal, Liquidation, Deal Sites | 止血，回收次要 |
| Critical (270-365) | Coupon(深折), Deal Sites, Removal, Liquidation | 在下次LTSF前回收 |
| High (180-270) | 全部 7 通道 | 主动清货，最大化回收 |
| Monitor (90-180) | Coupon, Bundle, Ads, Outlet | 温和干预 |
| Normal (0-90) | Coupon(浅折), Bundle, Ads | 不应清货，优化营销 |

### 5.2 Tier 2：毛利阀门

| 毛利层级 | 可用通道 | 限制 |
|---------|---------|------|
| Negative | Removal, Liquidation | 不投入额外成本 |
| Thin (0-10%) | Coupon(≤15%折), Bundle, Removal, Liquidation | 不投广告 |
| Moderate (10-25%) | 全部 | - |
| Healthy (>25%) | Coupon(浅折), Bundle, Ads, Outlet | 非清货问题 |

### 5.3 Tier 3：通道专项过滤

- Deal 站: 评分 ≥ 4.0 + 评价 ≥ 50
- Outlet: 需 Amazon 超额库存邀请
- Bundle: 需自有互补产品有库存
- FBA 清货: 非危险品 + 非限制类目
- 广告强推: 毛利 > -10% + 评分 ≥ 3.5 + 评价 ≥ 15

### 5.4 综合评分公式

```
SCORE = w1 × (净回收 / 库存价值)    — 回收能力 (0.35)
      + w2 × (1 - 清货天数/90)       — 速度 (0.30)
      + w3 × (调整后ROI + 1.0) / 2   — ROI (0.20)
      + w4 × (1 - 风险因子)           — 确定性 (0.15)
```

权重可在 `product_config.py` 的 `DECISION_WEIGHTS` 中调整。

---

## 六、优先级评分与分级

### 6.1 产品优先级评分

```
PRIORITY_SCORE = 0.35 × 紧急度数值 + 0.30 × 流速因子
               + 0.15 × LTSF因子 + 0.20 × 库龄因子
```

其中：
- 紧急度数值: CRITICAL=1.0, HIGH=0.7, MEDIUM=0.4, LOW=0.1
- 流速因子: 1 - 流速评分/10（越慢越紧急）
- LTSF因子: 1.0 if ltsf_risk_flag else 0.0
- 库龄因子: min(age_days/365, 1.0)

### 6.2 分级行动方案

| 百分位 | 等级 | 行动时间 | 说明 |
|--------|------|---------|------|
| Top 25% | 🔴 立即执行 | 7天内 | 高紧急度 + 高库存价值 |
| 25-50% | 🟠 本周 | 14天内 | 需要快速行动 |
| 50-75% | 🟡 30天内 | 30天内 | 有计划地处理 |
| Bottom 25% | 🟢 监控 | 下次复查 | 暂不紧急 |

---

## 七、特殊场景规则

### 7.1 滞销新品（上架 < 90天但流速极低）

- 优先排查 Listing 问题（优化标题/五点/A+/图片/价格）
- 清货不是首要方案——产品可能只是曝光不足
- 仅当 Listing 优化 30 天后流速仍 < 0.1/天时，纳入清货分析
- 此时库存库龄可能已达 90-120 天

### 7.2 季节性产品过季

- 季节结束前 30 天启动清货分析
- 优先 Coupon + Deal 站（快速爆发）
- 如果季节已过，直接走 Removal 或 Liquidation（明年再来可能已经过时/过期）
- 季节性产品持有成本 = 仓储费 × 9个月（等到下个季节）

### 7.3 品牌退出 / 关店

- 所有库存都是清货对象
- 按库存价值排序，从高到低处理
- 优先 Removal（退回海外仓）+ 线下/其他平台清货
- 时间窗口紧：按关店日期倒推

### 7.4 变体合并 / Listing 整合

- 多个变体 ASIN 合并到一个父 ASIN
- 先分析各变体流速，高流速保留，低流速清货
- 清货完成后删除低流速变体

### 7.5 大促后库存残余

- Prime Day / Black Friday 后 7 天评估
- 如果大促期间销量远低于预期（< 预期的 30%），立即启动清货
- 选择速度最快的通道（Deal 站 / Outlet）

---

## 八、监控与复查规则

### 8.1 复查周期

| 紧急度 | 首次复查 | 后续频率 |
|--------|---------|---------|
| CRITICAL | 7天 | 每周 |
| HIGH | 14天 | 每两周 |
| MEDIUM | 30天 | 每月 |
| LOW | 60天 | 每两月 |

### 8.2 成功指标

- 清货进度 = 已售出/清货总量
- 回收达成率 = 实际净回收 / 预测净回收
- 时间偏差 = 实际清货天数 / 预测清货天数

### 8.3 升级规则

- 回收达成率 < 50% + 已过一半计划时间 → 考虑切换到备选通道
- 实际流速 < 预测的 30% → 加大折扣深度或换通道
- LTSF 日期临近但进度 < 50% → 直接走 Removal/Liquidation

---

## 九、通道选择决策树

```
开始：产品进入清货分析
│
├─ 库龄 ≥ 365天？
│  ├─ 是 → 毛利率 > 0？
│  │  ├─ 是 → Deal站 (快速爆发) 或 Coupon深折 + Liquidation备选
│  │  └─ 否 → Removal vs Liquidation → 选回收金额最高的
│  │
│  └─ 否 → 库龄 ≥ 270天？
│     ├─ 是 → 评分+评价够Deal站？
│     │  ├─ 是 → Deal站 vs Coupon深折 → 选复合评分最高的
│     │  └─ 否 → Coupon深折 vs Outlet → 选复合评分最高的
│     │
│     └─ 否 → 库龄 ≥ 180天？
│        ├─ 是 → 全通道比较 → 选复合评分最高的
│        │
│        └─ 否 → 毛利高？
│           ├─ 是 → 先优化 Listing/广告，观察 30 天
│           └─ 否 → Coupon vs Bundle → 选复合评分最高的
```

---

## 十、公式速查表

### 核心公式

| 公式 | 表达式 |
|------|--------|
| 单件毛利 | `price - landed_cost - fba_fee - price × referral_pct` |
| 库存风险价值 | `fba_total × landed_cost_per_unit` |
| 售罄天数 | `fba_total / daily_velocity`（velocity=0时为∞） |
| 止损线 | `单件毛利额 × fba_total` |
| 什么都不做的 90 天成本 | `仓储费90天 + LTSF + 自然销售收入(扣除费用) - 总成本` |

### 通道 ROI 速查

| 通道 | ROI 范围（典型） | 回收率范围 | 清货速度 |
|------|-----------------|-----------|---------|
| Coupon + 降价 | -30% ~ +20% | 50-85% | 中（30-90天） |
| Outlet Deal | -50% ~ 0% | 30-65% | 快（14-60天） |
| Deal 站 | -70% ~ -20% | 20-50% | 极快（3-14天） |
| 捆绑/BOGO | -20% ~ +15% | 60-80% | 中（30-90天） |
| 广告强推 | -60% ~ +10% | 50-90% | 中等（30-60天） |
| Removal 销毁 | -100% | 0% | 快（14天） |
| Removal 退回 | -90% ~ -70% | 5-15% | 快（14天） |
| FBA 清货 | -95% ~ -80% | 5-20% | 慢（30天） |

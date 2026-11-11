---
name: clearance-sales-boost
description: >
  TRIGGER when the user talks about 清货, 清库存, 动销, 滞销, 滞销库存, liquidation, clearance,
  sales velocity, 亚马逊清货, 清货利润分析, 清货对比. Also trigger when user pastes Amazon
  inventory data or mentions Outlet/奥特莱斯, 促销清货, 降价清货. Analyzes profit/loss across
  multiple channels (Outlet, Coupon+Ads, normal sales, FBA liquidation, removal) and recommends
  the optimal clearance strategy per product. Output: clean comparison table in JPY.
---

# 清仓动销利润计算器

## 目的

找出未来能让你回款最多、损失最小的那个选项。

它会把你的视线从"我已经亏了多少"这个无法改变的事实上，强行拉到"我接下来怎么选才能多拿回一块是一块"这个唯一有意义的问题上。

沉没成本已经发生。唯一值得思考的问题是：**下一步选哪个，亏最少。**

## 一句话概述

对每个产品，逐通道算 — Outlet vs Coupon+广告 vs 正常卖 vs FBA清货 vs 移除销毁，选亏损最少的。

## 决策逻辑

```
有 Outlet 推荐？
  ├─ 是 → 报 Outlet（零促销费 + 免费专属流量）
  └─ 否 → 创造条件给它流量
            ├─ 有 Deal 邀请？→ 报 Deal（付费但流量巨大）
            └─ 没 Deal？    → Coupon + 广告引流
                              ├─ 日预算 ¥500-1000 小跑
                              ├─ 挂显眼绿色 Coupon 标签
                              └─ 目标是让产品动起来，不是烧钱求盈利
```

核心思维：**不纠结已经亏了多少，只看下一步哪个选项能多拿回一块钱。**

## 需要的数据

| 数据 | 来源 | 格式 |
|------|------|------|
| 产品基础信息 | `data/*.xlsx` | SKU、品名、售价、采购价、长宽高、重量、FBA费 |
| 库存/流速 | `data/*.csv` | Seller Central 库存报告（ASIN、库存量、日销） |
| Outlet 资格（可选）| `data/outlet_prices.json` | SKU → Outlet 价格 |

产品 Excel 列序：
```
SKU | 品名 | 店铺 | 售价 | 采购价 | 长cm | 宽cm | 高cm | 重量kg | FBA fee配送费
```

库存 CSV 关键列：
```
asin | sku | available | 配送商品数量（过去 30 天）
```

Outlet JSON 格式：
```json
{"HX1073-JP": 951.2, "HX1118": 2399.2}
```

## 运行

```bash
cd "清库存"
python main.py --check
python main.py
```

输出日本站、haisstronica-US 和 Screwish-US 三店铺汇总 HTML 报告。默认不会自动打开浏览器；需要时使用 `python main.py --open`。

## 通道计算方式

### Outlet
```
收入 = Outlet价格 × 库存 × 0.85（减15%佣金） - FBA费 × 库存
亏损 = 总落地成本 - 收入
```

### Coupon + 小额广告
```
广告预算 = ¥500/天 × 90天 = ¥45,000
广告售出 = 预算 / ¥115 CPC × 3% CVR ≈ 12件
自然售出 = 日销 × 90天
Coupon费 = ¥150 + 折后销售额 × 1.5%
收入 = 折后售价 × 售出量 × 0.85 - FBA费 × 售出量 - 广告预算 - Coupon费
```

### 正常卖（90天基线）
```
自然售出 = min(日销 × 90, 库存)
仓储费 = 体积cm³/1000 × ¥22.44/月 × 3月 × 库存（含利用率附加费）
收入 = 原价 × 售出 × 0.85 - FBA费 × 售出 - 仓储费
```

### FBA 清货计划
```
毛回收 = 售价 × 7.5% × 库存
佣金 = 毛回收 × 11%
处理费 = ¥50/件 × 库存（标准尺寸）或 ¥160/件（大件）
净回收 = 毛回收 - 佣金 - 处理费
```

### 移除销毁
```
按 Amazon JP 弃置费表：
  标准尺寸: ≤200g=¥60, ≤500g=¥90, ≤1000g=¥130, >1000g=200+85/kg
  大件: ≤500g=¥170, ≤1000g=¥220, ≤2000g=¥310, ≤5000g=¥520, >5000g=870+100/kg
总弃置费 = 单件费 × 库存
全损 = 总落地成本 + 总弃置费
```

## 成本构成

```
落地成本 = 采购价（Excel） + 头程（20 RMB/kg × 重量kg × 20.5 JPY/RMB）
仓储费 = 基础费率(¥5.676/1000cm³/月) + 利用率附加费(¥16.762, >52周档位)
佣金 = 售价 × 15%
```

## 注意事项

1. Outlet 资格由 Amazon 系统判定，需在 Seller Central → 库存规划查看
2. 头程汇率 (20.5 JPY/RMB) 会波动，需定期更新
3. 仓储利用率档位（>52周）取决于账户整体周转，需确认
4. 删掉「移除/清货」列就是纯动销方案

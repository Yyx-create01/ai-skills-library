> 原作者入口存档。仅供核对来源和操作细节；本库调用以当前 SKILL.md 与 article-notes.md 的修订边界为准。

---
name: apollo-skill-adreview-auto
title: 广告复盘自动生成
description: 上传 Search Term 报表与 Campaign 报表两份导出，自动生成五块复盘：广告战况（花费/销售额/ACoS/CTR/CVR/CPC）、搜索词机会（可放大词 / 浪费词 / 观察名单）、匹配方式对比、时段表现、下一轮预算配置建议。缺列会自动跳过对应小节并说明。纯标准库、本地运行、不联网、不改后台。领取方式：转发对应公众号文章，把截图发给销售即可获取。
version: 1.0.0
---

# 广告复盘自动生成

> 阿波罗客户 Skills · v1 · 领取自公众号文章（转发文章后凭截图向销售索取）

## 这个包解决什么

每做一次复盘都要：导 Search Term、导 Campaign、做透视表、算 CTR/CVR/ACoS……半天过去了，真正开始思考时人已经累了。

这个包把「整理数据」那半天省掉：把两份报表丢进去，直接出五块结论，你只负责判断——

- 为什么这个词值得放大？
- 为什么这个时段要加预算？
- 为什么这个结构效率更高？

## 产出的五块

| 块 | 内容 |
|---|---|
| 一、广告战况 | 花费 / 销售额 / ACoS / ROAS / CTR / CVR / CPC / 订单，一次看全 |
| 二、活动层 | 每个活动花多少、出多少、效率如何，按花费排序 |
| 三、搜索词机会 | 可放大词（有单且 ACoS 低）、浪费词（花钱无单）、观察名单（点击够多但转化差） |
| 四、匹配方式 | broad / phrase / exact 三档的效率对比 |
| 五、时段表现 | 每个时段的订单与 ACoS，指出订单最多的时段 |
| 六、预算建议 | 每个活动给动作（加预算 / 维持 / 小幅压缩 / 压缩 / 暂停）与幅度 |

## 怎么用

```bash
# 1. 先看内置案例
python3 adreview_auto.py --demo

# 2. 换成自己的两份报表
python3 adreview_auto.py --st search_term.csv --campaign campaign.csv --out out/review.md

# 只有一份也能跑
python3 adreview_auto.py --st search_term.csv --out out/review.md
```

## 输入要求

Search Term 报表（`--st`）：搜索词、曝光、点击、花费、销售额、订单；有 `match type` 与 `hour` 会多出第四、五节。

Campaign 报表（`--campaign`）：广告活动、曝光、点击、花费、销售额、订单。

缺列不会报错，对应小节会写明「这一节跳过」，不会替你瞎猜。

## 报告怎么看

1. **先看第一节的整体 ACoS** 在不在目标内——在目标内，重点就不是压成本，而是找放大词
2. **再看浪费词**，那是唯一砍了不影响订单的部分
3. **时段只做倾斜，不做证明**——订单最多的时段先加一点，别一上来全天提价
4. **预算建议一次只动一档（20%）**，动完等 3–7 天再看

## 改规则

`rules.json`：`target_acos`、`min_clicks_to_judge`（样本太小的不判断）、`scale_min_orders` / `scale_max_acos`（可放大词门槛）、`waste_spend_min`（判浪费词的最低花费）、`budget_step`（预算调整步长）。

## 这个包不做什么

- 不抓后台、不改后台、不写价
- 不预测销量
- 报表里没有的维度（时段/匹配方式）不会替你编

---

阿波罗宇宙办公室

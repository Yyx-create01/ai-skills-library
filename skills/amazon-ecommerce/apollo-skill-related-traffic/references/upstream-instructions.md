> 原作者入口存档。仅供核对来源和操作细节；本库调用以当前 SKILL.md 与 article-notes.md 的修订边界为准。

---
name: apollo-skill-related-traffic
title: Listing 关联流量
description: 亚马逊详情页关联流量（AI 推荐位）体检工具。输入产品信息、标题五点、7 个关联位的现状、投放与后台设置情况，输出关联位占据率、三层打法（广告抢入口 / 行为养关联 / 后台闭环）缺口清单、四特征自检（强场景 / 强人群 / 强问题解决 / 强语义标签）、以及按优先级排序的动作清单。纯标准库、本地运行、不上传数据。领取方式：转发对应公众号文章，把截图发给销售即可获取。
version: 1.0.0
---

# Listing 关联流量

> 阿波罗客户 Skills · v1 · 领取自公众号文章（转发文章后凭截图向销售索取）

## 这个包解决什么

亚马逊的站内流量结构里，搜索之外的第二大入口是**详情页关联流量**，也就是 Frequently Bought Together、Compare with Similar Items、Customers Also Bought、Customers Also Viewed、Sponsored Products related to this item、Related Videos、Brand Recommendation 这七个位置。

这七个位置不是「猜你喜欢」那么简单，它们是系统的**商品关系图谱**入口：系统靠「一起被点、一起被买、一起被浏览」判断你和谁是一类，再把推荐位给你。所以关联流量不只是多一条流量来源，它还会反过来强化你的自然排名与关键词权重。

这个包把这件事变成一份可执行清单：告诉你现在占了几个位、三层打法缺在哪一层、系统凭什么推荐你、下一步具体做什么。

## 什么时候用它

- 广告越投越贵，自然流量不见长
- 不知道详情页那些「Customers Also Bought」位为什么总是别人的 ASIN
- 想上 SP 商品投放（ASIN 定投）但不知道该投谁、怎么验
- 卖配件/耗材，主品流量吃不到

## 怎么用

```bash
# 1. 先看内置案例（一把人体工学办公椅）
python3 related_traffic.py --demo

# 2. 换成自己的产品
cp examples/product_example.json my_product.json
# 编辑 my_product.json：产品信息、标题五点、7 个关联位现状、投放与后台设置
python3 related_traffic.py --input my_product.json --out out/
```

输出 `out/related_traffic_report.md`。

## 输入字段

| 字段 | 说明 | 必填 |
|---|---|---|
| main_product / category | 产品与类目 | 是 |
| title / bullets | 在售标题与五点（用来算四特征与语义标签） | 建议 |
| complements | 互补品/配件（能带出配件链动作） | 建议 |
| competitors | 你想拦的竞品 ASIN | 建议 |
| positions | 7 个关联位现状，填 yes / no / unknown | 是 |
| campaigns | SP ASIN 定投、SD 竞品拦截、SB、SBV 有没有开 | 是 |
| backend_closed_loop | bundle / New Model / Promotion / Brand Story / A+ 对比表 / Add an Accessory 有没有做 | 是 |
| semantic_tags | 你认定属于自己产品的语义标签 | 建议 |

`positions` 里写 `unknown` 会被当成**未占**算——你没确认过的位，系统大概率也没给你。

## 报告怎么看

| 部分 | 怎么用 |
|---|---|
| 一、结论 | 三个通过率，分母都写在表里，可以自己核。先看「关联位占据」这一行 |
| 二、7 个关联位 | 逐个确认，unknown 的去前台/后台实机看一遍再回来重跑 |
| 三、三层打法 | 缺什么、缺在哪一层，一层一层补，不要跳层 |
| 四、四特征 | 系统凭什么推荐你；缺哪个就补哪个，补的位置写在下面的提示里 |
| 五、动作清单 | 按高/中优先级做，每条都写了「在哪做、怎么做、怎么验」 |
| 六、竞品拦截名单 | 直接拿去开 SP 商品投放与 SD 商品投放 |

**最常见的错**：一上来就加价。关联位是**结构问题**，加价只会把同一批流量买贵。

## 改规则

`rules.json` 里有：7 个关联位的清单、四特征词表、后台闭环工具清单、动作库文案。你的类目有专属词（比如宠物类的 for anxious dogs），加进 `feature_lexicon` 对应数组即可。

## 这个包不做什么

- 不去抓后台真实数据，现状靠你填
- 不给排名预测，也不保证开了商品投放就进关联位
- 不代改后台设置

---

阿波罗宇宙办公室

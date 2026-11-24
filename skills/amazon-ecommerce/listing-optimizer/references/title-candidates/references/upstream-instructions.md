> 原作者入口存档。仅供核对来源和操作细节；本库调用以[模块用法](../usage.md) 与 article-notes.md 的修订边界为准。

---
name: apollo-skill-listing-title
title: Listing 标题优化
description: 75 字符标题新规下的 Listing 优化工具。输入产品信息、核心关键词与卖点，输出三个方向的标题候选（全部按 75 字符硬校验）、关键词分配表（Title / Product Highlights / Bullet / Search Terms 各放什么）、以及合规检查（超长、词根堆砌、促销语、高风险宣称词）。领取方式：转发对应公众号文章，把截图发给销售即可获取。
version: 1.0.0
---

# Listing 标题优化

> 阿波罗客户 Skills · v1 · 领取自公众号文章（转发文章后凭截图向销售索取）

## 这个包解决什么

亚马逊 75 字符标题新规之后，标题不再承担「把所有关键词都塞进去」的任务，它的作用是**定义商品身份**。关键词要重新分配：核心实体词进 Title，材质属性进 Product Highlights，场景和购买理由进 Bullet，长尾和同义词进 Search Terms。

这个包把上面这套判断变成可执行的输出：给一份产品信息，直接拿到三个方向的标题候选（每个都按 75 字符校验过）、一份关键词分配表、一份合规检查结论。

## 什么时候用它

- 标题被新规卡住，不知道砍哪些词
- 关键词有一堆，不知道哪个该放标题、哪个该放 Highlights
- 改完怕违规（超长、堆砌、促销语、医疗宣称）

## 怎么用

```bash
# 1. 先看内置案例（宠物饮水碗）
python3 listing_opt.py --demo

# 2. 换成自己的产品
cp examples/product_example.json my_product.json
# 编辑 my_product.json，填产品类型、属性、场景、痛点、关键词
python3 listing_opt.py --input my_product.json --out out/
```

输出 `out/listing_report.md`：三个标题候选 + 合规检查 + 关键词分配 + Highlights 建议。

## 输入字段

| 字段 | 说明 | 必填 |
|---|---|---|
| product_type | 核心产品词，如 Collapsible Dog Water Bowl | 是 |
| brand | 品牌名，没有就留空 | 否 |
| attributes | 材质/尺寸/功能等属性词 | 建议 |
| use_cases | 使用场景、人群 | 建议 |
| pain_points | 消费者痛点、想解决的问题 | 建议 |
| keywords | 从后台/ABA 拿到的关键词清单 | 建议 |
| material / size / features | 拆开写，会直接进 Highlights 建议 | 否 |

## 三个版本怎么选

- **A 搜索覆盖版**：新品期，标题多吃几个搜索入口
- **B 转化表达版**：成熟链接，属性 + 场景，冲点击率和转化
- **C 差异化版**：同质化严重，用痛点解法区分

一次只换一个版本，投 3–7 天看 CTR/CVR，别一次全改——改了标题广告数据会波动，当天结论不可信。

## 规则可改

`rules.json` 里是促销语、高风险宣称词、禁用字符三张表。类目特殊就自己加词，脚本会按新表检查。

## 边界

- 包内工具只做**规则化**判断：字符数、重复词根、禁用词、关键词分层。它不替你做「哪个卖点更打动人」这种判断——那要靠你的 VOC 和竞品数据。
- 想让 AI 直接写文案，用 `README.md` 末尾给的提示词模板，接你自己的模型。
- 输入数据你自己提供，包内不含任何客户数据；工具给的是「怎么组织信息」，不保证排名或销量。

> 对应台账序号：6｜本包由阿波罗整理，仅供领取者自用，请勿二次分发。

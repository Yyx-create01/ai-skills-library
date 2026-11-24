> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# Listing 标题优化 · 使用说明

**amazon 75 字符标题新规下，把产品信息变成可用标题 + 关键词分配方案。**

---

## 一、环境

- Python 3.9 以上，**不需要装任何第三方库**（纯标准库）
- 在 `apollo-skill-listing-title` 文件夹里运行

```bash
python3 --version     # ≥3.9 即可
```

---

## 二、30 秒跑通

```bash
python3 listing_opt.py --demo
```

会打印一份完整报告，同时保存到 `out/listing_report.md`。报告里包含三个方向的标题、合规检查、关键词分配表、Product Highlights 建议。

---

## 三、换成自己的产品

### 1. 复制模板

```bash
cp examples/product_example.json my_product.json
```

### 2. 填字段

```json
{
  "brand": "",
  "product_type": "Collapsible Dog Water Bowl",
  "attributes": ["Silicone", "Non Slip", "Portable", "750ml"],
  "use_cases": ["for Travel", "for Dogs", "Outdoor"],
  "pain_points": ["Easy to Clean", "Leak Proof"],
  "material": ["Food-grade silicone"],
  "size": ["750ml / 25oz"],
  "features": ["Collapses flat for storage"],
  "keywords": ["dog water bowl", "portable dog bowl", "travel dog bowl"]
}
```

- `product_type` 必填，是「这东西到底是什么」最核心的说法
- `attributes` 写材质、尺寸、结构特点
- `use_cases` 写什么人、在什么地方用
- `pain_points` 写消费者抱怨什么（从 Review、Q&A 里抄原话最好）
- `keywords` 从后台搜索词报告或 ABA 里导出来，一行一个

### 3. 跑

```bash
python3 listing_opt.py --input my_product.json --out out/
```

---

## 四、报告怎么看

| 部分 | 怎么用 |
|---|---|
| 三个标题候选 | 挑一个方向，**一次只换一个**，投 3–7 天看 CTR/CVR |
| 合规检查 | 有红字就改，尤其是「超长」「促销语」「高风险宣称」 |
| 关键词分配表 | 核心词进标题，属性进 Highlights，场景进 Bullet，长尾进 Search Terms |
| Highlights 建议 | 直接拿去填 Product Highlights，别把属性再塞回标题 |

**最常见的错**：三个版本全上、或者标题里把属性重复写两遍。前者数据没法归因，后者浪费字符。

---

## 五、改规则

`rules.json`：

```json
{
  "promo": ["free shipping", "best seller", "sale"],
  "medical": ["cure", "treat", "prevent"],
  "banned_chars": ["!", "?", "$"]
}
```

你的类目有特殊禁词，加进对应数组就行。

---

## 六、想让 AI 直接写文案

这个包里是**规则工具**，保证确定性（字符数、重复词、禁词）。要 AI 出文案，用下面这段提示词接你自己的模型（Claude / GPT / DeepSeek 都行）：

```
你是亚马逊 Listing 优化专家。现在执行 75 字符标题新规下的优化。

产品信息：
- 产品类型：{product_type}
- 属性：{attributes}
- 使用场景：{use_cases}
- 消费者痛点：{pain_points}
- 关键词清单：{keywords}

要求：
1. 输出 3 个方向的标题，每个 ≤75 字符（含空格），并标出实际字符数：
   A 搜索覆盖版（新品期）/ B 转化表达版（成熟链接）/ C 差异化版（同质化严重）
2. 标题只定义「这是什么产品」，属性、场景、痛点不要重复堆进标题
3. 输出关键词分配：Title / Product Highlights / Bullet / Search Terms 各放哪些词，并说明理由
4. 检查每个标题：是否超 75 字符、是否有词根重复 3 次以上、是否有促销语（free shipping / best seller）、是否有高风险宣称（cure / treat / prevent）
5. 不要写「100%」「最好」「第一」这类绝对化表述

只输出结果，不要解释你在做什么。
```

生成完，再用 `listing_opt.py --input ... ` 跑一遍做合规兜底——AI 数不准字符数是常态，工具数得准。

---

## 七、常见问题

**Q：跑出来字符数超了？**
A：工具按词预算拼，不会截断单词；如果超了是核心词本身太长，把 product_type 换短一点的同义说法。

**Q：关键词分层看起来不对？**
A：分层是启发式（词数、有没有 for、有没有数字单位）。不准就自己按表调整，工具只给起点。

**Q：能直接改后台吗？**
A：不能，也不应该。这个包只出方案，改后台你自己操作。

---

阿波罗宇宙办公室

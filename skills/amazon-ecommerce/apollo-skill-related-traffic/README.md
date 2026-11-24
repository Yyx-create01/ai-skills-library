> 本库维护说明：请先读 [文章与代码核对](references/article-notes.md) 和 [当前调用入口](SKILL.md)。下文保留作者原说明，历史成品/部分原始语料已排除，旧阈值与环境约定不直接用于本账户。

# Listing 关联流量 · 使用说明

**详情页那七个推荐位，是搜索之外的第二大流量入口。这个包告诉你占了几个、缺在哪、下一步做什么。**

---

## 一、环境

- Python 3.9 以上，**不需要装任何第三方库**（纯标准库）
- 在 `apollo-skill-related-traffic` 文件夹里运行

```bash
python3 --version     # ≥3.9 即可
```

---

## 二、30 秒跑通

```bash
python3 related_traffic.py --demo
```

会打印一份完整报告，同时保存到 `out/related_traffic_report.md`。

---

## 三、换成自己的产品

### 1. 复制模板

```bash
cp examples/product_example.json my_product.json
```

### 2. 填字段（重点只有三块）

```json
{
  "main_product": "你卖的东西，一句话",
  "title": "在售标题",
  "bullets": ["五点原文，一条一个"],

  "positions": {
    "Frequently Bought Together": "no",
    "Compare with Similar Items": "yes",
    "Customers Also Bought": "unknown",
    "Customers Also Viewed": "unknown",
    "Sponsored Products related to this item": "no",
    "Related Videos": "unknown",
    "Brand Recommendation": "no"
  },

  "campaigns": {
    "SP_ASIN_targeting": false,
    "SD_competitor": false,
    "SB_collection": false,
    "SBV_video": false
  },

  "backend_closed_loop": {
    "bundle": false,
    "new_model": false,
    "promotion": true,
    "brand_story": false,
    "a_plus_compare": false,
    "add_accessory": false
  }
}
```

- `positions`：打开自己 listing 前台页看一遍，占了写 `yes`，没有写 `no`，不确定写 `unknown`
- `campaigns` / `backend_closed_loop`：按广告后台和品牌后台的真实情况填 `true` / `false`
- `competitors`：填你想拦的 3–5 个对手 ASIN
- `complements`：用户买了你这个之后还会买什么

### 3. 跑

```bash
python3 related_traffic.py --input my_product.json --out out/
```

---

## 四、报告怎么看

| 部分 | 怎么用 |
|---|---|
| 结论 | 三个通过率（分母都写着，可自己核）+ A/B/C/D 分级 |
| 7 个关联位 | unknown 的先去看实机，别在猜的情况下做决策 |
| 三层打法 | 缺哪层补哪层：先抢入口，再养行为，最后做闭环 |
| 四特征 | 决定系统「理不理解你」，缺词就补到指定位置 |
| 动作清单 | 每条有「在哪做 / 怎么做 / 怎么验」，照着做 |
| 竞品拦截名单 | 直接开 SP 商品投放 + SD 商品投放 |

**不要做的事**：三个动作一起上。一次只改一层，7 天看一次数，否则不知道是哪个动作起的作用。

---

## 五、改规则

`rules.json`：

- `feature_lexicon`：四特征的词表（场景 / 人群 / 问题 / 语义），加你自己类目的词
- `positions`：关联位清单，几乎不用改
- `actions`：动作库文案，可以改成你们团队的说法

---

## 六、常见问题

**Q：为什么报告说我的关联位「未知按未占算」？**
A：因为不确认就等于没占。宁可你先去看一眼，也别让工具替你猜。

**Q：跑出来关联位占据率很低，是不是一定很差？**
A：不是。新品、小众类目本来就没有 FBT。这个数字的意义是**趋势**：改完两周再跑一次，看有没有涨。

**Q：能直接改后台吗？**
A：不能，也不应该。这个包出方案，后台你自己点。

**Q：能分析竞品的关联位吗？**
A：不能。竞品的关联位你只能在前台肉眼看到「谁出现在他的详情页」，工具不抓取。

---

阿波罗宇宙办公室

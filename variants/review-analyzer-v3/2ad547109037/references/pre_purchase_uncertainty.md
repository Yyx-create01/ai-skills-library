# 买前不确定性提取方法

## 目的

从评论中提取用户在购买前无法判断的信息，回答：
- 用户在买之前最焦虑什么？
- 什么关键信息只有买到手用了才知道？
- 页面上现在有没有证明这些信息？

## 核心原则

**不依赖 LLM 推理。所有"买前不可判断"必须有评论原文锚定（review_id）。**

## 五类信号源

### 信号①：用户直接说"我以为……但其实……"

用户自己承认了买前判断错误。

**搜索词**：`thought`, `assumed`, `expected`, `should have`, `wish I had known`, `didn't realize`, `figured`, `turns out`

**提取格式**：
```json
{
  "signal_type": "explicit_assumption",
  "review_id": "R120RUW21OAZCA",
  "excerpt": "I assumed all these things are heat shrinkable, these are not.",
  "uncertainty": "是否是热缩管",
  "confidence": "high"
}
```

### 信号②：买了用了才发现不行 → 反向推导

用户没直接说"我以为"，但描述了"买回来用了才发现的问题"。

**搜索词**：`after using`, `tried to`, `when I`, `once I`, `turns out`, `ended up`, `才发现`, `结果`

**提取格式**：
```json
{
  "signal_type": "post_purchase_discovery",
  "review_id": "R2R60YL9Z7WND3",
  "excerpt": "The ID of the 18-22 gauge connector is too large. I cannot get a good crimp on 20 gauge wires!",
  "uncertainty": "端子内径是否匹配标称线径",
  "confidence": "high"
}
```

### 信号③：高星评价里的"但是"

4-5 星用户整体满意，但指出了某个坑。

**搜索词**：`but`, `however`, `only issue`, `downside`, `wish`, `could be better`, `不过`, `就是`, `缺点是`

**提取格式**：
```json
{
  "signal_type": "high_star_caveat",
  "review_id": "R2XUOAL6ZMLP7V",
  "excerpt": "They work quite well, but a strong crimp often tears through the shielding.",
  "uncertainty": "压接时塑料套管是否会撕裂",
  "confidence": "medium"
}
```

### 信号④：专业用户对比

有经验的用户做了品牌/参数对比。

**搜索词**：`compared to`, `vs`, `difference`, `real`, `genuine`, `brand`, `thicker`, `thinner`, `对比`, `差距`

**提取格式**：
```json
{
  "signal_type": "expert_comparison",
  "review_id": "R12VPGUO9XOZR6",
  "excerpt": "In 50% of the crimps on this product, the crimp failed. The Gardner Bender crimps all held solid.",
  "uncertainty": "压接成功率是否与知名品牌相当",
  "confidence": "high"
}
```

### 信号⑤：Listing 宣称 vs 实际体验落差

用户引用了页面上的某个词/参数/图片，然后说实际不符。

**搜索词**：`says`, `claims`, `advertised`, `described as`, `listing`, `product page`, `photo shows`, `标题`, `页面上说`

**提取格式**：
```json
{
  "signal_type": "listing_claim_gap",
  "review_id": "R120RUW21OAZCA",
  "excerpt": "NOT HEAT SHRINK STYLE! I assumed all these things are heat shrinkable.",
  "uncertainty": "Nylon vs Heat-Shrink — Listing 未标注区别",
  "confidence": "high"
}
```

## 输出结构

```jsonc
{
  "product": "产品名 / ASIN",
  "total_reviews_scanned": 367,
  "signals_found": 23,
  "uncertainties": [
    {
      "id": "U1",
      "uncertainty": "用户买前无法判断什么",
      "signal_type": "explicit_assumption | post_purchase_discovery | high_star_caveat | expert_comparison | listing_claim_gap",
      "mentions": 12,
      "review_ids": ["R...", "R..."],
      "sample_quotes": [
        {
          "review_id": "R...",
          "star": "★1",
          "excerpt": "原文",
          "boundary": "只证明该用户单次体验"
        }
      ],
      "current_page_proof": "yes (有什么) | no (缺什么) | partial (有什么但不够)",
      "page_gap_description": "如果页面上缺少证据，具体缺什么",
      "resolved_by": "product_change | page_evidence | boundary_clarification | education"
    }
  ],
  "summary": {
    "page_gaps": 3,
    "product_issues": 2,
    "boundary_issues": 1
  }
}
```

## 操作流程

```
1. 加载打标后的评论 CSV
2. 按五类信号源的关键词过滤评论（不依赖 AI，纯文本匹配）
3. AI 阅读过滤后的评论行，提取每行的 uncertainty 并按信号类型分类
4. 合并同类 uncertainty → 去重 → 统计 mention 次数
5. 对每个 uncertainty → 判断"页面上现在有证据吗？"
6. 输出 pre_purchase_uncertainties.json
```

## 与后续步骤的关系

此步骤的产品输出 `pre_purchase_uncertainties.json` 直接喂养两个下游：

| 下游 | 如何使用 |
|------|---------|
| **运营表达表** (Ch13 附A) | 每个 `page_gap` → 一条"要证明的点" |
| **产品定义表** (Ch13 附B) | 每个 `product_issue` → 一条"产品定义问题" |

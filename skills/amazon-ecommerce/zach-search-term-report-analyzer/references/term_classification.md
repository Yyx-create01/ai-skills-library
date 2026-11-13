# Stage B 语义分类

读取本次商品事实和工作簿，给classification_request.roots_to_classify中每个root填写category、relevance、note；不足则needs_listing_check=true。不要为了降低未决比例补造事实。

category：brand_term（本品牌）、competitor_term（竞品）、core_category_term（核心品类）、attribute_term（规格属性）、scenario_term（使用任务）、irrelevant_term（需求不匹配）、asin_term（商品身份）。relevance取high/medium/low，依本品实际可承接程度，品牌及ASIN身份不自动high。

根级分类供背景和排序。逐词覆盖优先于身份硬标签和根分类；所有否定候选必须逐个核查完整词/商品ASIN。规格已证实不匹配时，即使含核心品类词，也可作为最小精准否定候选；只是Listing未写规格，不等于没有该规格。

```json
{
  "roots": {
    "phone case": {"category":"core_category_term","relevance":"high","note":"本品为已核实机型保护壳","needs_listing_check":false}
  },
  "term_overrides": {
    "phone case for model z": {
      "category":"attribute_term","relevance":"low","note":"机型不匹配",
      "confirmed_mismatch":true,"needs_listing_check":false,
      "evidence":"本次商品规格表compatibility字段仅含model x；该词明确要求model z"
    }
  },
  "phrase_reviews": {}
}
```

`evidence`写清本次文件/页面、位置和事实，不能只写“AI判断”。ASIN需核对实际目标商品；抓不到或身份不明留复核。若要词组否定，phrase_reviews以root_id为键，填写scope_checked=true和evidence，说明已查所有命中词及有单/核心保护，并评估未观察到但合理的未来需求；仅成员无关或成员数够不构成证据。

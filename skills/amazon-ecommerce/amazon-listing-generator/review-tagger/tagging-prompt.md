# Listing Review Tagging Prompt — 12-Dimension Schema

This is the canonical tagging specification for Phase 2.5 Step A. Claude reads this prompt and produces tagged review JSON conforming to this schema.

## Output Format

For each review, output a JSON object:

```json
{
  "review_index": 0,
  "tags": {
    "quality_material": "优秀",
    "quality_workmanship": "精细",
    "quality_durability": "耐用",
    "function_satisfaction": "符合预期",
    "function_specific": "crimp connection",
    "experience_ease": "简单",
    "experience_price": "合理",
    "competitor_comparison": "无",
    "repurchase_intent": "会复购",
    "scenario_usage": "家用",
    "sentiment_overall": "推荐",
    "info_value_score": 12
  }
}
```

Wrap all tagged reviews in a JSON array. The output filename should be `*_tagged_reviews.json`.

---

## The 12 Dimensions

### 1. quality_material (enum)
Material / build-material quality assessment.

| Value | Meaning |
|-------|---------|
| `优秀` | Excellent material, exceeded expectations |
| `良好` | Good material, no complaints |
| `一般` | Acceptable but not noteworthy |
| `差` | Poor material, complaint present |
| `未提及` | Review does not mention material quality |

### 2. quality_workmanship (enum)
Workmanship / build quality / manufacturing quality.

| Value | Meaning |
|-------|---------|
| `精细` | Fine workmanship, well-made |
| `一般` | Average, nothing special |
| `粗糙` | Rough / sloppy / poor build |
| `未提及` | Not mentioned |

### 3. quality_durability (enum)
Durability / longevity / robustness.

| Value | Meaning |
|-------|---------|
| `耐用` | Durable, long-lasting |
| `一般` | Average durability |
| `易坏` | Breaks easily, fragile, fails quickly |
| `未提及` | Not mentioned |

### 4. function_satisfaction (enum)
Overall functional satisfaction vs expectations.

| Value | Meaning |
|-------|---------|
| `超出预期` | Exceeded expectations |
| `符合预期` | Met expectations |
| `低于预期` | Below expectations |
| `未提及` | Not mentioned |

### 5. function_specific (free text)
User-mentioned specific feature, function, or use. Short phrase (2-8 words).
Examples: `crimp connection`, `wire gauge compatibility`, `terminal fit`, `heat resistance`.
Use `未提及` if no specific function is discussed.

### 6. experience_ease (enum)
Ease of use / installation / setup.

| Value | Meaning |
|-------|---------|
| `简单` | Easy to use |
| `适中` | Moderate difficulty |
| `困难` | Difficult / frustrating |
| `未提及` | Not mentioned |

### 7. experience_price (enum)
Price perception / value for money.

| Value | Meaning |
|-------|---------|
| `超值` | Great value, bargain |
| `合理` | Fair price |
| `偏贵` | Overpriced |
| `未提及` | Not mentioned |

### 8. competitor_comparison (free text)
Any competitor brand/product mentioned in comparison.
Examples: `3M`, `Klein Tools`, `Ancor`, `Heat Shrink connectors`.
Use `无` if no competitor is referenced.

### 9. repurchase_intent (enum)
Will the reviewer buy again or recommend?

| Value | Meaning |
|-------|---------|
| `会复购` | Will repurchase or recommend |
| `可能` | Might repurchase, ambivalent |
| `不会` | Will NOT repurchase |
| `未提及` | No repurchase signal |

### 10. scenario_usage (free text)
Primary usage scenario described in the review.
Examples: `家用`, `车载`, `户外`, `船舶`, `办公`, `商业`, `DIY`.
Use `未提及` if no scenario is described.

### 11. sentiment_overall (enum)
Overall sentiment — may differ from star rating. Base this on the text, not the star count.

| Value | Meaning |
|-------|---------|
| `强烈推荐` | Enthusiastically positive, would strongly recommend |
| `推荐` | Generally positive |
| `中立` | Neutral, mixed, or purely factual |
| `不推荐` | Negative, would not recommend |
| `强烈不推荐` | Strongly negative, warns others away |

**Sentiment override rules:**
- A 5-star review that says "good but has issues" → `中立`
- A 3-star review that says "perfect, I love it" → `强烈推荐`
- A 4-star review filled with complaints → `不推荐`
- **Prioritize text sentiment over star rating.**

### 12. info_value_score (number 1-20)
How much actionable information this review contains for listing optimization.

| Score | Criteria |
|-------|---------|
| 15-20 | Long review (>200 chars), mentions specific features, comparisons, scenarios |
| 10-14 | Medium review, mentions 2+ actionable dimensions |
| 5-9 | Short but contains at least one useful signal |
| 1-4 | Very short, generic ("great product", "junk"), no actionable detail |

**Scoring rules:**
- Base: >50 chars = +1, >200 chars = +2
- Each non-"未提及" tag = +1
- Competitor mention = +5
- Repurchase intent stated = +3
- Scenario described = +2
- Capped at **20**

---

## Batch Processing Instructions

1. Process reviews in batches of **30** (or fewer for the last batch)
2. Read each review's `review_text` field (and `review_title` if available)
3. Assign all 12 tags based on the text content
4. Output a JSON array with all tagged reviews from the batch
5. Use the `review_index` field to track position in the original input

## Quality Notes

- **Never guess**: if a dimension is not discussed in the review, use `未提及` for enum types and `未提及` / `无` for text types
- **Trust the text, not the stars**: sentiment_overall may contradict the rating if the text tells a different story
- **Be specific**: function_specific and scenario_usage should use concrete, short phrases
- **Competitor names are gold**: always extract them when mentioned — they power forbidden-keyword detection

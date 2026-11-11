# Frozen Output Schemas

**Version:** 1.0.0  
**Frozen:** 2026-06-16  
**Policy:** Field names, types, and structure are LOCKED. Changes require a version bump in all downstream consumers (listing-generator SKILL.md, data-formatter.js, background.js).

---

## Files

| File | Purpose |
|------|---------|
| `search_results.schema.json` | JSON Schema — search page output (Layer 1) |
| `product_detail.schema.json` | JSON Schema — detail page + review lite output (Layer 2 + 2.5) |
| `search_results.example.json` | Example output for `heat shrink ring terminals` |
| `product_detail.example.json` | Example output for ASIN `B0D41FPLY2` |

---

## Data Flow

```
Extension scrapes
      │
      ├─→ search_results.json        (one per keyword)
      │     keyword, marketplace, captured_at, items[]
      │
      └─→ product_detail_{ASIN}.json (one per ASIN)
            asin, title, bullet_points[], product_details{},
            a_plus{text_blocks[], image_urls[]},
            review_lite{customers_say, top_reviews[], qa[], ...}

      ↓

listing-generator Phase 1 reads both files
      ↓
  SKILL.md §二 数据采集层
```

## Downstream Consumers

| Consumer | Reads | Uses |
|----------|-------|------|
| SKILL.md §1.1 | `search_results.items[]` | 搜索意图判断、产品类型分布 |
| SKILL.md §1.2 | `product_detail_{ASIN}.json` | 硬参数提取、五点分析、A+ 文案 |
| SKILL.md §1.3 | `review_lite` | 买家在乎度分级、竞品筛选辅助 |
| SKILL.md §3 (Visual Lite) | `images[]` + `a_plus.image_urls[]` | Claude OCR 规格表提取 |

## Field Naming Conventions

- `is_*` — boolean flags (is_sponsored, is_prime, is_best_seller, is_amazon_choice, is_verified_purchase, is_available)
- `*_count` — integer counts (review_count, helpful_count)
- `*_url` — full URLs (image_url, product_url)
- `*_path` — array of strings (category_path)
- Snake_case in nested objects matches DOM extraction names for traceability

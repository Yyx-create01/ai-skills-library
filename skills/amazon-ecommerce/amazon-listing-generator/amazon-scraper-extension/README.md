# Amazon Listing Scraper — Chrome Extension

## Install

1. Open Chrome → `chrome://extensions`
2. Enable **Developer mode** (top-right toggle)
3. Click **Load unpacked**
4. Select this folder (`amazon-scraper-extension/`)

## Usage

1. Click the extension icon in the toolbar
2. Choose a mode:
   - **Mode A** — enter a keyword (e.g. `yoga mat`)
   - **Mode B** — keyword + attribute filters (e.g. `yoga mat, natural rubber, 8mm`)
   - **Mode C** — enter an anchor ASIN
3. Set search result target (24–60) and detail page target (10–30)
4. Select marketplace
5. Click **Start Scraping**
6. Wait for completion (progress bar shows real-time status)
7. Click **Download JSON**

## Output JSON Structure

```json
{
  "_meta": {
    "version": "1.0.0",
    "generated_at": "ISO timestamp",
    "keyword": "yoga mat",
    "marketplace": "amazon.com",
    "search_results_count": 48,
    "detail_pages_count": 15,
    "review_lite_count": 12,
    "elapsed_seconds": 120
  },
  "keyword": "yoga mat",
  "search_results": [
    {
      "rank": 1,
      "asin": "B0XXXXX",
      "title": "...",
      "image_url": "...",
      "price": "29.99",
      "rating": 4.5,
      "review_count": 2400,
      "sponsored": false,
      "prime": true,
      "coupon": "",
      "best_seller": false,
      "amazon_choice": true,
      "category_hint": "...",
      "delivery_info": "..."
    }
  ],
  "detail_pages": [
    {
      "asin": "B0XXXXX",
      "title": "...",
      "bullets": ["...", "..."],
      "product_details": { "Material": "...", "Size": "..." },
      "technical_details": {},
      "aplus_text": "...",
      "variations": [],
      "bsr": [{ "rank": 123, "category": "..." }],
      "category": ["Sports", "Yoga", "Mats"],
      "price": "29.99",
      "pack_quantity": 1,
      "material": "Natural Rubber",
      "image_urls": ["...", "..."],
      "rating": 4.5,
      "review_count": 2400
    }
  ],
  "review_lite": [
    {
      "asin": "B0XXXXX",
      "customers_say": "Customers like the thickness and grip...",
      "review_keywords": ["thick", "comfortable", "non-slip"],
      "rating_distribution": { "5": 65, "4": 15, "3": 10, "2": 5, "1": 5 },
      "top_reviews": [
        {
          "rating": 5,
          "title": "Great mat!",
          "body": "...",
          "verified_purchase": true,
          "helpful_count": 12
        }
      ],
      "critical_reviews": [
        {
          "rating": 1,
          "title": "Too slippery",
          "body": "..."
        }
      ]
    }
  ]
}
```

## Feeds Into

[../SKILL.md](../SKILL.md) — Phase 1 (Market Analysis & Product Anchoring)

The JSON output matches the data contract defined in SKILL.md:
- `search_results[]` → Layer 1: Search Page × 48-60
- `detail_pages[]` → Layer 2: Detail Page × 15-30
- `review_lite[]` → Layer 2.5: Review Lite

## Architecture

```
popup.html + popup.js     → User config & progress display
background.js             → Orchestration (open tabs, paginate, queue)
content.js                → Message router (listens for extract commands)
utils/dom-parser.js       → Amazon DOM scraping (all selectors + fallbacks)
utils/data-formatter.js   → JSON normalization + filters
```

## Safety Features

- Random delays between requests (1.2s–4s) to avoid rate limiting
- CAPTCHA / block detection before extraction
- Retry logic on content script load failures
- 30s per-tab timeout, 15s per-message timeout
- Cancel button to abort mid-scrape
- Error logging with layer attribution (L1/L2)

## Limitations (non-MVP)

- Does not solve CAPTCHAs (will report and stop)
- No proxy rotation
- No cookie/session persistence
- Does not OCR images (image spec tables noted but not extracted)
- Review Deep (Layer 3) requires third-party CSV — not covered

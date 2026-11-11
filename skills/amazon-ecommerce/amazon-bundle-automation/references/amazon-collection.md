# Amazon product-page collection

Use sources in this order:

1. A job-provided `prefetched-source-products.json` file with a matching ASIN, non-empty source title, source bullets, structured overview, and an existing local main-image path
2. The persistent local source catalog under `webapp/data`, which contains previously verified Amazon evidence or SellerSprite MCP evidence captured on a cache miss
3. The Browser workflow below only when neither approved local source is complete

The web service owns SellerSprite credentials and never passes them to the Codex worker. Treat SellerSprite listing fields as product-specific source evidence: verify the returned ASIN, preserve the returned title, features, variation facts, overview, image URL, provider, and collection timestamp. Exclude price, ratings, rankings, coupons, sales estimates, and promotional badges from Bundle copy. A cached local image must remain unchanged apart from the deterministic background-edge removal performed by the composer.

Do not revisit Amazon when complete cached evidence exists. This prevents repeated requests for the same ASIN and avoids making CAPTCHA handling part of the normal job flow. Do not use search-result thumbnails when a product detail-page image or approved local source image is available.

## Per-ASIN procedure

1. Validate the ASIN as exactly 10 uppercase letters/digits.
2. Build one canonical URL from the row marketplace: `https://www.<marketplace>/dp/<ASIN>`.
3. Open that URL directly. Do not fan out guessed URLs or repeatedly reload.
4. Verify that the page is a product detail page and that the page URL or product data matches the requested ASIN.
5. Capture only visible, product-specific evidence:
   - canonical URL and ASIN
   - product title
   - brand/byline if visible
   - displayed feature bullets
   - size, count, color, material, or compatibility only when explicitly shown
6. Find the primary gallery image, normally `#landingImage` or the first visible image in the main product gallery. Prefer `data-old-hires`; otherwise parse `data-a-dynamic-image` and select the URL with the largest declared pixel area; otherwise use `src`.
7. Use the current tab's `pageAssets` capability to inventory observed image assets, match the chosen gallery image URL, and bundle only that asset into a temporary local artifact directory. Copy the exported image into the row evidence folder and preserve it unchanged. Do not navigate directly to the image CDN URL just to fetch it.
8. Record the source URL, selected image URL, local path, and collection timestamp in `source-products.json`.

## Quality checks

- The selected image must depict the requested sellable product, not a video poster, swatch, review image, lifestyle image, comparison chart, or sponsored item.
- Reject obviously tiny images, broken placeholders, and images whose product identity conflicts with the page title.
- Do not collect customer photos or review content for the bundle main image.
- If multiple variants are present, use only the variant represented by the requested ASIN/page state. Do not choose a preferred color or size on the user's behalf.

## Access boundaries

- CAPTCHA, robot checks, and access-denied pages are blockers. Ask the user to take over; never solve or bypass them automatically.
- Do not inspect cookies, local storage, passwords, or browser profiles.
- Keep collection bounded. The default batch is 10 Base rows and one detail-page visit per ASIN, with at most one retry for a transient failure.
- If Amazon changes its DOM, inspect the visible page and identify the main gallery semantically instead of relying only on selectors.

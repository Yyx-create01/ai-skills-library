# Amazon product-page collection

Use the Browser plugin because Amazon pages are interactive and may rely on an existing browser session. Prefer an authorized product-data API when the user provides one. Do not use search-result thumbnails when a product detail-page image is available.

For an unattended local web job launched by `webapp/app.py`, Browser may not be attached to the child Codex process. In that mode, a bounded HTTP collection helper or the existing `自己ASIN监控` parser may be used to retrieve the same canonical detail page, visible title, bullets, structured overview, and `#landingImage` high-resolution asset. Preserve the returned page URL and raw evidence, reject CAPTCHA/robot/access-denied responses, and do not fall back to search-result thumbnails. If the HTTP page lacks enough product-specific evidence, mark the row blocked instead of guessing.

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

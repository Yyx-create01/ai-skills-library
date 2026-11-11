#!/usr/bin/env python3
"""Patch background.js to add webclaw mode branch for detail page scraping."""
from pathlib import Path

file_path = Path(r"c:\Users\Administrator\Desktop\项目文件\listing-generator\amazon-scraper-extension\background.js")
content = file_path.read_text(encoding="utf-8")

# --- 1. Add WEBCLAW_SERVER constant ---
content = content.replace(
    "importScripts('vendor/jszip.min.js');",
    "importScripts('vendor/jszip.min.js');\n\n// Webclaw scraper-server endpoint\nconst WEBCLAW_SERVER = 'http://localhost:9401';"
)

# --- 2. Insert webclaw mode branch ---
# The insertion: wrap the existing Chrome tab loop in an if/else
# Key marker before the loop:
old_marker = """    // Track scraped ASINs to avoid duplicates
    const scrapedASINs = new Set(scrapState.detail_pages.map(d => d.asin).filter(Boolean));

    for (let i = 0; i < detailCount; i++) {"""

webclaw_branch = """    // Track scraped ASINs to avoid duplicates
    const scrapedASINs = new Set(scrapState.detail_pages.map(d => d.asin).filter(Boolean));

    // ── Branch: webclaw mode vs Chrome tab mode ──
    if (config.webclaw_mode) {
      // ═══ Webclaw Mode: HTTP to local scraper-server ═══
      reportProgress('detailing', 0, detailCount,
        `[Webclaw] Scraping ${detailCount} detail pages via proxy...`);

      for (let i = 0; i < detailCount; i++) {
        if (scrapState.status === 'cancelled') break;

        const item = relevant[i];
        if (scrapedASINs.has(item.asin)) {
          reportProgress('detailing', i + 1, detailCount,
            `[${i + 1}/${detailCount}] ${item.asin} — already scraped, skipping`);
          continue;
        }
        scrapedASINs.add(item.asin);

        reportProgress('detailing', i, detailCount,
          `[Webclaw ${i + 1}/${detailCount}] ASIN: ${item.asin}`);

        try {
          const resp = await fetch(`${WEBCLAW_SERVER}/scrape/detail`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              asin: item.asin,
              marketplace: scrapState.marketplace,
              extract_review_lite: true,
              extract_aplus: true,
            }),
          });

          if (!resp.ok) {
            const errData = await resp.json().catch(() => ({ error: resp.statusText }));
            throw new Error(errData.error || `Server returned ${resp.status}`);
          }

          const detailData = await resp.json();
          const detailUrl = buildDetailUrl(item.asin, scrapState.marketplace);
          detailData.product_url = detailUrl;

          // Log server warnings
          if (detailData._meta && detailData._meta.warnings) {
            detailData._meta.warnings.forEach(w => console.log(`[Webclaw] ${item.asin}: ${w}`));
          }

          // Review lite data (partial from static HTML — rating_distribution only)
          if (detailData.review_lite) {
            scrapState.review_lite.push(detailData.review_lite);
            const csStatus = detailData.review_lite.customers_say?.status || '?';
            const kwStatus = detailData.review_lite.review_keywords?.status || '?';
            console.log(`[Webclaw] Review lite ${item.asin}: cs=${csStatus}, kw=${kwStatus}`);
          }

          // ── Screenshots: still captured via Chrome tab ──
          if (scrapState.enable_screenshots) {
            const screenshotLog = {
              enabled: true,
              attempted: 0,
              success: 0,
              failed: 0,
              failure_reason: '',
              items: [],
            };

            try {
              // Open a Chrome tab purely for screenshot capture
              const ssTab = await openTab(detailUrl);
              await waitForTabLoad(ssTab.id);
              await sleep(1500);

              const screenshots = await captureDetailScreenshots(ssTab.id, screenshotLog);
              screenshotLog.success = screenshots.filter(function(s) { return !s.error; }).length;
              screenshotLog.failed = screenshots.filter(function(s) { return s.error; }).length;
              detailData._screenshots = screenshots;
              detailData._screenshot_log = screenshotLog;

              await chrome.tabs.remove(ssTab.id);
              console.log(`[Webclaw] Screenshots ${item.asin}: ${screenshotLog.success} ok, ${screenshotLog.failed} failed`);
            } catch (ssErr) {
              screenshotLog.failure_reason = `capture_fatal: ${ssErr.message}`;
              screenshotLog.failed = screenshotLog.attempted;
              detailData._screenshots = [];
              detailData._screenshot_log = screenshotLog;
              console.error(`[Webclaw] Screenshot failed for ${item.asin}:`, ssErr.message);
            }
          } else {
            detailData._screenshots = [];
            detailData._screenshot_log = { enabled: false, failure_reason: 'disabled_by_config' };
          }

          scrapState.detail_pages.push(detailData);
          onDetailProgress();
        } catch (err) {
          console.error(`[Webclaw] Error on ${item.asin}:`, err.message);
          reportError(err, 'L2');
          scrapState.detail_pages.push({ asin: item.asin, error: err.message });
        }

        // Server already handles delays, but small buffer for screenshot tab overhead
        if (i < detailCount - 1) {
          await sleep(randomBetween(1000, 2000));
        }
      }
    } else {
      // ═══ Existing Chrome Tab Mode (unchanged) ═══
      for (let i = 0; i < detailCount; i++) {"""

content = content.replace(old_marker, webclaw_branch)

# Close the else block after the existing Chrome tab loop ends
# The loop ends before "console.log(`[Scraper] Detail pages:...`)"
# We need to find and close the block
old_ending = """    console.log(`[Scraper] Detail pages: ${scrapState.detail_pages.length}`);
    console.log(`[Scraper] Review lite: ${scrapState.review_lite.length}`);"""

new_ending = """    } // end if (config.webclaw_mode)

    console.log(`[Scraper] Detail pages: ${scrapState.detail_pages.length}`);
    console.log(`[Scraper] Review lite: ${scrapState.review_lite.length}`);"""

content = content.replace(old_ending, new_ending)

file_path.write_text(content, encoding="utf-8")
print("Done: background.js updated")

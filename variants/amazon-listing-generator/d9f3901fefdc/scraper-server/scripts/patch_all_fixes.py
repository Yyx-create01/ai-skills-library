#!/usr/bin/env python3
"""Apply all 3 fixes to background.js:
1. Search phase through webclaw
2. Review Lite supplement pass in Chrome tab
3. Merge screenshots + review lite into single Chrome tab
"""
from pathlib import Path

path = Path(r"c:\Users\Administrator\Desktop\项目文件\listing-generator\amazon-scraper-extension\background.js")
content = path.read_text(encoding="utf-8")

# ═══════════════════════════════════════════════════════════════════
# FIX 1: Search phase — add webclaw mode branch
# ═══════════════════════════════════════════════════════════════════

# Insert webclaw search branch before "buildSearchUrl"
search_branch = """    // ── Branch: webclaw search vs Chrome tab search ──
    if (config.webclaw_mode) {
      // ═══ Webclaw Search Mode ═══
      reportProgress('searching', 0, scrapState.search_target,
        `[Webclaw] Searching: "${scrapState.keyword}"...`);

      try {
        const searchResp = await fetch(`${WEBCLAW_SERVER}/scrape/search`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            keyword: scrapState.keyword,
            marketplace: scrapState.marketplace,
            max_pages: 4,
            target_count: scrapState.search_target,
          }),
        });

        if (!searchResp.ok) {
          throw new Error(`Search server returned ${searchResp.status}`);
        }

        const searchData = await searchResp.json();
        const searchItems = searchData.items || [];

        const asinIndex = {};
        for (const r of searchItems) {
          const asin = (r.asin || '').trim().toUpperCase();
          if (!asin) continue;
          if (asinIndex[asin] !== undefined) {
            scrapState.duplicate_results.push({ ...r, asin, duplicate_of: asin, page: 1 });
          } else {
            asinIndex[asin] = scrapState.search_results.length;
            scrapState.search_results.push({ ...r, asin, page: 1 });
          }
        }

        console.log(`[Webclaw] Search: ${searchItems.length} results, ${scrapState.search_results.length} unique`);
        reportProgress('searching', scrapState.search_results.length, scrapState.search_target,
          `[Webclaw] Layer 1 done — ${scrapState.search_results.length} search results`);

      } catch (searchErr) {
        console.error('[Webclaw] Search phase failed:', searchErr.message);
        reportError(searchErr, 'L1');
        scrapState.status = 'error';
        reportDone();
        return getResults();
      }

    } else {
    // ═══ Chrome Tab Search Mode (existing) ═══

"""

# Insert the branch at the right spot — before the search URL build
old_search = """    reportProgress('searching', 0, scrapState.search_target, `Searching: "${scrapState.keyword}"...`);

    const searchUrl = buildSearchUrl(scrapState.keyword, scrapState.marketplace);"""

content = content.replace(old_search, search_branch + old_search)

# Close the search branch after the pagination loop ends and search tab is closed
# Find: the "Close search tab" + persistence save block
old_search_end = """    // Close search tab
    await chrome.tabs.remove(searchTab.id);

    const totalSearch = scrapState.search_results.length;
    console.log(`[Scraper] Layer 1 complete: ${totalSearch} search results`);
    reportProgress('searching', totalSearch, scrapState.search_target,
      `Layer 1 done — ${totalSearch} search results collected`);

    // Persist search results to storage
    onSearchPhaseDone();

    if (totalSearch < 5) {
      reportError('Too few search results (< 5). Try a different keyword.', 'L1');
      reportDone();
      return getResults();
    }"""

new_search_end = """    // Close search tab
    await chrome.tabs.remove(searchTab.id);
    } // end if (config.webclaw_mode) — search phase

    const totalSearch = scrapState.search_results.length;
    console.log(`[Scraper] Layer 1 complete: ${totalSearch} search results`);
    reportProgress('searching', totalSearch, scrapState.search_target,
      `Layer 1 done — ${totalSearch} search results collected`);

    // Persist search results to storage
    onSearchPhaseDone();

    if (totalSearch < 5) {
      reportError('Too few search results (< 5). Try a different keyword.', 'L1');
      reportDone();
      return getResults();
    }"""

content = content.replace(old_search_end, new_search_end)

# ═══════════════════════════════════════════════════════════════════
# FIX 2+3: Merge screenshots + review lite + alexa into single Chrome tab pass
# ═══════════════════════════════════════════════════════════════════

# Replace the screenshot-only block in webclaw mode with a combined pass
old_ss_block = """          // ── Screenshots: still captured via Chrome tab ──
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
          }"""

combined_pass = """          // ── Chrome Tab Pass: screenshots + review lite + alexa (single tab) ──
          // Open one Chrome tab per ASIN to do all JS-rendered work at once
          const needsTab = scrapState.enable_screenshots;
          if (needsTab) {
            const tabLog = {
              enabled: true,
              screenshot_ok: 0,
              screenshot_failed: 0,
              review_lite_ok: false,
              alexa_ok: false,
              failure_reason: '',
            };
            const screenshotLog = {
              enabled: true, attempted: 0, success: 0, failed: 0,
              failure_reason: '', items: [],
            };

            try {
              const tab = await openTab(detailUrl);
              await waitForTabLoad(tab.id);
              await sleep(2000); // Extra settle for JS rendering

              // ── Step 1: Screenshots (page at top) ──
              if (scrapState.enable_screenshots) {
                try {
                  const screenshots = await captureDetailScreenshots(tab.id, screenshotLog);
                  screenshotLog.success = screenshots.filter(function(s) { return !s.error; }).length;
                  screenshotLog.failed = screenshots.filter(function(s) { return s.error; }).length;
                  detailData._screenshots = screenshots;
                  detailData._screenshot_log = screenshotLog;
                  tabLog.screenshot_ok = screenshotLog.success;
                  tabLog.screenshot_failed = screenshotLog.failed;
                } catch (ssErr) {
                  tabLog.failure_reason = 'screenshot: ' + ssErr.message;
                  detailData._screenshots = [];
                  detailData._screenshot_log = { enabled: true, failure_reason: ssErr.message };
                }
              }

              // ── Step 2: Review Lite (scroll to reviews, wait for JS) ──
              // Only needed if server-side review data is incomplete
              const serverReview = detailData.review_lite || {};
              const csIncomplete = !serverReview.customers_say ||
                serverReview.customers_say.status === 'unavailable_from_static_html' ||
                (serverReview.customers_say.text || '').length < 15;
              const kwIncomplete = !serverReview.review_keywords ||
                serverReview.review_keywords.status === 'unavailable_from_static_html' ||
                (serverReview.review_keywords.items || []).length === 0;

              if (csIncomplete || kwIncomplete) {
                try {
                  const reviewData = await sendToTab(tab.id, {
                    action: 'extract_review_lite_async',
                    options: { timeout: 10000 },
                  });
                  if (reviewData) {
                    // Merge: prefer live data, keep server data as fallback
                    if (reviewData.customers_say && (reviewData.customers_say.text || '').length > 15) {
                      detailData.review_lite.customers_say = reviewData.customers_say;
                    }
                    if (reviewData.review_keywords && (reviewData.review_keywords.items || []).length > 0) {
                      detailData.review_lite.review_keywords = reviewData.review_keywords;
                    }
                    if (reviewData.rating_distribution && Object.values(reviewData.rating_distribution).some(function(v) { return v > 0; })) {
                      detailData.review_lite.rating_distribution = reviewData.rating_distribution;
                    }
                    if (reviewData.top_reviews && reviewData.top_reviews.length > 0) {
                      detailData.review_lite.top_reviews = reviewData.top_reviews;
                    }
                    if (reviewData.critical_reviews && reviewData.critical_reviews.length > 0) {
                      detailData.review_lite.critical_reviews = reviewData.critical_reviews;
                    }
                    if (reviewData.extraction_log) {
                      detailData.review_lite.extraction_log = (detailData.review_lite.extraction_log || []).concat(reviewData.extraction_log);
                    }
                    tabLog.review_lite_ok = true;
                    // Update the review_lite array in scrapState
                    var rlIdx = scrapState.review_lite.findIndex(function(r) {
                      return r.customers_say && r.customers_say.status === 'unavailable_from_static_html';
                    });
                    if (rlIdx >= 0) scrapState.review_lite[rlIdx] = detailData.review_lite;
                    console.log(`[Webclaw] Review lite enriched: cs=${reviewData.customers_say?.status}, kw=${(reviewData.review_keywords?.items || []).length} keywords`);
                  }
                } catch (reviewErr) {
                  console.log(`[Webclaw] Review lite supplement failed for ${item.asin}:`, reviewErr.message);
                }
              }

              // ── Step 3: Alexa/Rufus questions (JS-rendered, login-gated) ──
              try {
                const alexaResult = await sendToTab(tab.id, { action: 'extract_alexa' });
                if (alexaResult && alexaResult.questions && alexaResult.questions.length > 0) {
                  detailData.alexa_questions = alexaResult.questions;
                  tabLog.alexa_ok = true;
                  console.log(`[Webclaw] Alexa questions: ${alexaResult.questions.length} found`);
                }
              } catch (alexaErr) {
                // Alexa content may not be present on all pages — not an error
              }

              await chrome.tabs.remove(tab.id);
              console.log(`[Webclaw] Tab pass ${item.asin}: ss=${tabLog.screenshot_ok}/${tabLog.screenshot_failed} rev=${tabLog.review_lite_ok} alexa=${tabLog.alexa_ok}`);
            } catch (tabErr) {
              console.error(`[Webclaw] Tab pass failed for ${item.asin}:`, tabErr.message);
              detailData._screenshots = [];
              detailData._screenshot_log = { enabled: true, failure_reason: tabErr.message };
            }
          } else {
            detailData._screenshots = [];
            detailData._screenshot_log = { enabled: false, failure_reason: 'disabled_by_config' };
          }"""

content = content.replace(old_ss_block, combined_pass)

path.write_text(content, encoding="utf-8")
print("All 3 fixes applied to background.js")

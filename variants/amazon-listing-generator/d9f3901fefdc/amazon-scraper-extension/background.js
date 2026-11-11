/**
 * Amazon Scraper — Background Service Worker
 *
 * Orchestrates the multi-layer scraping workflow:
 *
 *   Layer 1  — Search pages (paginate, extract 48-60 results)
 *   Layer 2  — Detail pages (open tabs, extract 15-30 products)
 *   Layer 2.5 — Review Lite (on detail pages, low extra cost)
 *
 * Communicates with content scripts via chrome.tabs.sendMessage.
 * Reports progress to the popup via chrome.runtime.sendMessage.
 * Persists state to chrome.storage.local for crash recovery.
 *
 * The full flow:
 *   1. Open Amazon search URL for keyword
 *   2. Extract search results from page 1
 *   3. Paginate to page 2+ until target count reached
 *   4. Rank and select top candidates for detail extraction
 *   5. Open each detail page in sequence, extract detail + review lite
 *   6. Save to storage → Compile final JSON/CSV/ZIP
 */

importScripts('vendor/jszip.min.js');

// Webclaw scraper-server endpoint
const WEBCLAW_SERVER = 'http://localhost:9401';

// ─── State ──────────────────────────────────────────────────────────

let scrapState = {
  status: 'idle',          // idle | searching | detailing | done | error | cancelled
  keyword: '',
  marketplace: 'amazon.com',
  search_target: 48,
  detail_target: 15,
  search_results: [],
  duplicate_results: [],   // E7: duplicates stored for logging, excluded from analysis
  detail_pages: [],
  review_lite: [],
  progress: {
    phase: '',
    current: 0,
    total: 0,
    message: '',
  },
  errors: [],
  start_time: null,
  auto_exported: false,
};

// ─── Message Router ─────────────────────────────────────────────────

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  switch (message.action) {
    case 'start_scrape':
      handleStartScrape(message.config).then(result => sendResponse(result));
      return true; // async

    case 'cancel_scrape':
      cancelScrape();
      sendResponse({ cancelled: true });
      break;

    case 'get_status':
      sendResponse(getStatus());
      break;

    case 'get_results':
      sendResponse(getResults());
      break;

    case 'get_csv_data':
      sendResponse(buildCSVContent());
      break;

    case 'get_zip_blob':
      // ZIP now built in popup (service workers lack URL.createObjectURL)
      sendResponse({ blob_url: null, error: 'ZIP must be built in popup context' });
      break;

    case 'get_filename':
      sendResponse({
        filename: buildDownloadFilename(message.ext || 'json', message.suffix || ''),
      });
      break;

    case 'restore_session':
      restoreSession().then(session => sendResponse(session));
      return true; // async

    case 'auto_export':
      autoExportAll().then(() => sendResponse({ exported: true }));
      return true; // async

    case 'clear_storage':
      clearStorage().then(() => sendResponse({ cleared: true }));
      return true;

    case 'reset':
      resetState();
      sendResponse({ reset: true });
      break;

    default:
      sendResponse({ error: 'Unknown action' });
  }
});

// ─── Progress Reporting ─────────────────────────────────────────────

function reportProgress(phase, current, total, message) {
  scrapState.progress = { phase, current, total, message };
  scrapState.status = phase;

  chrome.runtime.sendMessage({
    action: 'progress_update',
    progress: scrapState.progress,
    status: scrapState.status,
  }).catch(() => {
    // Popup may not be open — that's fine
  });
}

function reportError(error, layer) {
  const errEntry = {
    time: new Date().toISOString(),
    layer: layer,
    message: typeof error === 'string' ? error : error.message,
  };
  scrapState.errors.push(errEntry);

  chrome.runtime.sendMessage({
    action: 'error_report',
    error: errEntry,
  }).catch(() => {});
}

function reportDone() {
  scrapState.status = 'done';
  scrapState.progress.phase = 'done';

  // Save results to storage for persistence
  saveToStorage();

  chrome.runtime.sendMessage({
    action: 'scrape_complete',
    summary: getSummary(),
  }).catch(() => {});
}

async function autoExportAll() {
  if (scrapState.auto_exported) {
    console.log('[Scraper] Already auto-exported — skipping');
    return;
  }
  scrapState.auto_exported = true;

  const keyword = sanitizeFilename(scrapState.keyword).substring(0, 25);
  const ts = new Date().toISOString().replace(/[:.]/g, '-').substring(0, 19);

  try {
    // 1. JSON via data URL (URL.createObjectURL unavailable in service worker)
    const json = JSON.stringify(getResults(), null, 2);
    const jsonUrl = 'data:application/json;base64,' + btoa(unescape(encodeURIComponent(json)));
    await chrome.downloads.download({
      url: jsonUrl,
      filename: `listing-generator/data/${keyword}_${ts}.json`,
      saveAs: false,
    });
    console.log('[Scraper] Auto-exported JSON');
  } catch (e) { console.error('[Scraper] JSON export failed:', e); }

  try {
    // 2. CSV (merged) via data URL
    const csvs = buildCSVContent();
    const merged = csvs.search_csv + '\n\n--- Detail Pages ---\n\n' + (csvs.detail_csv || '');
    const csvUrl = 'data:text/csv;base64,' + btoa(unescape(encodeURIComponent(merged)));
    await chrome.downloads.download({
      url: csvUrl,
      filename: `listing-generator/data/${keyword}_${ts}.csv`,
      saveAs: false,
    });
    console.log('[Scraper] Auto-exported CSV');
  } catch (e) { console.error('[Scraper] CSV export failed:', e); }

  // Note: ZIP not auto-exported from background (requires blob URLs).
  // User can click [ZIP] button in popup — it builds the ZIP client-side.
}

// ─── Main Flow ──────────────────────────────────────────────────────

async function handleStartScrape(config) {
  // Reset state
  resetState();

  scrapState.keyword = config.keyword;
  scrapState.marketplace = config.marketplace || 'amazon.com';
  scrapState.search_target = config.search_target || 48;
  scrapState.detail_target = config.detail_target || 15;
  scrapState.enable_screenshots = config.enable_screenshots !== false; // default ON
  scrapState.start_time = Date.now();

  try {
    // ═══════════════════════════════════════════════
    // Mode C: ASIN → extract product info → derive search keyword
    // ═══════════════════════════════════════════════
    if (config.mode === 'C' && /^B0[A-Z0-9]{8}$/i.test(config.keyword)) {
      reportProgress('searching', 0, 1, 'Mode C: extracting ASIN detail page first...');

      const asinUrl = buildDetailUrl(config.keyword, scrapState.marketplace);
      const asinTab = await openTab(asinUrl);
      await waitForTabLoad(asinTab.id);

      const blockCheck = await sendToTab(asinTab.id, { action: 'detect_block' });
      if (blockCheck && blockCheck.blocked) {
        reportError(blockCheck.message, 'L1');
        await chrome.tabs.remove(asinTab.id);
        scrapState.status = 'error';
        reportDone();
        return getResults();
      }

      await sleep(1500);
      const anchorDetail = await sendToTab(asinTab.id, { action: 'extract_detail' });
      await chrome.tabs.remove(asinTab.id);

      // Derive search keyword from ASIN title + category
      if (anchorDetail && anchorDetail.title) {
        // Extract the core category/descriptor from the title
        // e.g. "Brand Extra Thick Yoga Mat 8mm Non-Slip" → "yoga mat"
        const words = anchorDetail.title.replace(/[^a-zA-Z0-9\s]/g, '').split(/\s+/);
        const stopWords = new Set(['and','or','the','a','an','in','on','at','to','for','of','with',
          'by','from','is','are','was','were','be','been','being','have','has','had','do','does',
          'did','will','would','could','should','may','might','can','shall','you','your','its']);
        const significant = words.filter(w => w.length > 2 && !stopWords.has(w.toLowerCase()));

        // Truncate to first 8 significant words as search keyword
        scrapState.keyword = significant.slice(0, 8).join(' ');
        if (!scrapState.keyword) scrapState.keyword = anchorDetail.title.split(' ').slice(0, 6).join(' ');

        // Store the anchor ASIN's detail page as the first entry
        scrapState.detail_pages.push(anchorDetail);

        console.log(`[Scraper] Mode C: derived keyword "${scrapState.keyword}" from ASIN ${config.keyword}`);
        reportProgress('searching', 0, scrapState.search_target,
          `Mode C: searching with "${scrapState.keyword}"`);
      } else {
        reportError('Could not extract data from ASIN page. The listing may be unavailable.', 'L1');
        scrapState.status = 'error';
        reportDone();
        return getResults();
      }
    }

    // ═══════════════════════════════════════════════
    // Phase 1: Search Page Extraction
    // ═══════════════════════════════════════════════
    // ── Branch: webclaw search vs Chrome tab search ──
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

    reportProgress('searching', 0, scrapState.search_target, `Searching: "${scrapState.keyword}"...`);

    const searchUrl = buildSearchUrl(scrapState.keyword, scrapState.marketplace);
    console.log('[Scraper] Search URL:', searchUrl);

    // Open search page
    const searchTab = await openTab(searchUrl);
    await waitForTabLoad(searchTab.id);

    // Check for CAPTCHA / block
    const blockCheck = await sendToTab(searchTab.id, { action: 'detect_block' });
    if (blockCheck && blockCheck.blocked) {
      reportError(blockCheck.message, 'L1');
      await chrome.tabs.remove(searchTab.id);
      scrapState.status = 'error';
      reportDone();
      return getResults();
    }

    // Scroll to load lazy content
    await sendToTab(searchTab.id, { action: 'scroll_for_results' });
    await sleep(1500);

    // Extract page 1
    let pageData = await sendToTab(searchTab.id, { action: 'extract_search' });
    const asinIndex = {}; // Record<string, number> — ASIN → index in search_results
    let rawCount = 0;

    for (const r of pageData.results) {
      rawCount++;
      const asin = (r.asin || '').trim().toUpperCase();
      if (!asin) continue;
      if (asinIndex[asin] !== undefined) {
        scrapState.duplicate_results.push({ ...r, asin, duplicate_of: asin, page: 1 });
      } else {
        asinIndex[asin] = scrapState.search_results.length;
        scrapState.search_results.push({ ...r, asin, page: 1 });
      }
    }
    console.log(`[Scraper] Page 1: ${pageData.results.length} raw, ${scrapState.search_results.length} unique, ${scrapState.duplicate_results.length} dupes`);

    reportProgress('searching', scrapState.search_results.length, scrapState.search_target,
      `Extracted ${scrapState.search_results.length} search results...`);

    // Paginate to subsequent pages
    let pageNum = 1;
    while (scrapState.search_results.length < scrapState.search_target && pageData.next_page_url) {
      pageNum++;
      if (pageNum > 4) break; // Max 4 search pages

      await sleep(randomBetween(1200, 2500)); // Respectful delay

      await chrome.tabs.update(searchTab.id, { url: pageData.next_page_url });
      await waitForTabLoad(searchTab.id);
      await sleep(1000);

      // Scroll for lazy load
      await sendToTab(searchTab.id, { action: 'scroll_for_results' });
      await sleep(1000);

      pageData = await sendToTab(searchTab.id, { action: 'extract_search' });
      let newCount = 0;
      for (const r of pageData.results) {
        rawCount++;
        const asin = (r.asin || '').trim().toUpperCase();
        if (!asin) continue;
        if (asinIndex[asin] !== undefined) {
          scrapState.duplicate_results.push({ ...r, asin, duplicate_of: asin, page: pageNum });
        } else {
          asinIndex[asin] = scrapState.search_results.length;
          scrapState.search_results.push({ ...r, asin, page: pageNum });
          newCount++;
        }
      }

      console.log(`[Scraper] Page ${pageNum}: ${pageData.results.length} raw, ${newCount} new, ${scrapState.search_results.length} total unique`);
      reportProgress('searching', scrapState.search_results.length, scrapState.search_target,
        `Page ${pageNum}: ${scrapState.search_results.length} total unique results`);
    }

    // Close search tab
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
    }

    // ═══════════════════════════════════════════════
    // Phase 2, 2.5 & 5: Detail Pages + Review Lite + Screenshots
    // ═══════════════════════════════════════════════

    // ── Pre-filter: score search results for relevance ──
    const keyword = scrapState.keyword;
    const scored = scrapState.search_results.map(item => {
      const result = scoreRelevance(keyword, item.title || '');
      return { ...item, _relevance: result };
    });

    const relevant = scored.filter(item => item._relevance.pass);
    const excluded = scored.filter(item => !item._relevance.pass);

    console.log(`[Scraper] Relevance filter: ${relevant.length} passed, ${excluded.length} excluded`);
    for (const ex of excluded) {
      console.log(`[Scraper]   ✗ ${ex.asin}: ${ex._relevance.exclusion_reason} (score: ${ex._relevance.score}) — "${(ex.title || '').substring(0, 80)}..."`);
    }
    for (const r of relevant.slice(0, 5)) {
      console.log(`[Scraper]   ✓ ${r.asin}: score ${r._relevance.score} — "${(r.title || '').substring(0, 80)}..."`);
    }

    // Use relevant results for detail page scraping
    const detailCount = Math.min(scrapState.detail_target, relevant.length);
    reportProgress('detailing', 0, detailCount,
      `Opening ${detailCount} detail pages (${excluded.length} irrelevant skipped)...`);

    // Track scraped ASINs to avoid duplicates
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

          // ── Chrome Tab Pass: screenshots + review lite + alexa (single tab) ──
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
      for (let i = 0; i < detailCount; i++) {
      if (scrapState.status === 'cancelled') break;

      const item = relevant[i];
      // Skip if already scraped (e.g., Mode C anchor ASIN)
      if (scrapedASINs.has(item.asin)) {
        reportProgress('detailing', i + 1, detailCount,
          `[${i + 1}/${detailCount}] ASIN: ${item.asin} — (already scraped, skipping)`);
        continue;
      }
      scrapedASINs.add(item.asin);

      const detailUrl = buildDetailUrl(item.asin, scrapState.marketplace);

      reportProgress('detailing', i, detailCount,
        `[${i + 1}/${detailCount}] ASIN: ${item.asin} — ${(item.title || '').substring(0, 50)}...`);

      try {
        const detailTab = await openTab(detailUrl);
        await waitForTabLoad(detailTab.id);

        // Check for block on detail page
        const detailBlock = await sendToTab(detailTab.id, { action: 'detect_block' });
        if (detailBlock && detailBlock.blocked) {
          reportError(`ASIN ${item.asin}: ${detailBlock.message}`, 'L2');
          scrapState.detail_pages.push({ asin: item.asin, error: detailBlock.message, blocked_type: detailBlock.type });
          await chrome.tabs.remove(detailTab.id);
          continue;
        }

        await sleep(randomBetween(1500, 3000));

        // ── Stage 5: Screenshots FIRST (page at top, before any scrolling) ──
        const screenshotLog = {
          enabled: scrapState.enable_screenshots,
          attempted: 0,
          success: 0,
          failed: 0,
          failure_reason: '',
          items: [],
        };

        let screenshots = [];
        if (scrapState.enable_screenshots) {
          try {
            screenshots = await captureDetailScreenshots(detailTab.id, screenshotLog);
            screenshotLog.success = screenshots.filter(function(s) { return !s.error; }).length;
            screenshotLog.failed = screenshots.filter(function(s) { return s.error; }).length;
            console.log(`[Scraper] Screenshots ${item.asin}: ${screenshotLog.success} ok, ${screenshotLog.failed} failed`);
          } catch (ssErr) {
            screenshotLog.failure_reason = `capture_fatal: ${ssErr.message}`;
            screenshotLog.failed = screenshotLog.attempted;
            console.error(`[Scraper] Screenshot fatal for ${item.asin}:`, ssErr.message);
          }
        } else {
          screenshotLog.failure_reason = 'disabled_by_config';
        }

        // Extract detail page data (page still at top from screenshots)
        const detailData = await sendToTab(detailTab.id, { action: 'extract_detail' });
        detailData.product_url = detailUrl;
        detailData._screenshots = screenshots;
        detailData._screenshot_log = screenshotLog;

        // Extract review lite — async: scrolls to review area, waits for lazy-loaded content
        let reviewData = null;
        try {
          reviewData = await sendToTab(detailTab.id, {
            action: 'extract_review_lite_async',
            options: { timeout: 8000 },
          });
        } catch (reviewErr) {
          console.log(`[Scraper] Review lite async failed for ${item.asin}:`, reviewErr.message);
          try {
            reviewData = await sendToTab(detailTab.id, { action: 'extract_review_lite' });
          } catch (syncErr) { reviewData = null; }
        }

        if (reviewData) {
          try {
            const qaResult = await sendToTab(detailTab.id, { action: 'extract_qa' });
            if (qaResult && qaResult.qa) reviewData.qa = qaResult.qa;
          } catch (qaErr) { reviewData.qa = []; }
          // Extract Alexa/Rufus AI suggested questions (2026)
          try {
            const alexaResult = await sendToTab(detailTab.id, { action: 'extract_alexa' });
            if (alexaResult && alexaResult.questions) detailData._alexa_questions = alexaResult.questions;
          } catch (alexaErr) { detailData._alexa_questions = []; }
          // Extract Alexa/Rufus AI suggested questions (2026)
          try {
            const alexaResult = await sendToTab(detailTab.id, { action: 'extract_alexa' });
            if (alexaResult && alexaResult.questions) detailData._alexa_questions = alexaResult.questions;
          } catch (alexaErr) { detailData._alexa_questions = []; }
          detailData._review_lite = reviewData;
          scrapState.review_lite.push(reviewData);
          const csStatus = reviewData.customers_say?.status || 'legacy';
          const kwStatus = reviewData.review_keywords?.status || 'legacy';
          console.log(`[Scraper] Review lite ${item.asin}: cs=${csStatus}, kw=${kwStatus}, wait=${reviewData.total_wait_ms || '?'}ms`);
        }

        scrapState.detail_pages.push(detailData);

        await chrome.tabs.remove(detailTab.id);
        onDetailProgress();
      } catch (err) {
        console.error(`[Scraper] Error on ${item.asin}:`, err.message);
        reportError(err, 'L2');
        // Push a partial entry so we track the failure
        scrapState.detail_pages.push({ asin: item.asin, error: err.message });
      }

      // Respectful delay between detail page requests
      if (i < detailCount - 1) {
        await sleep(randomBetween(2000, 4000));
      }
    }

    } // end if (config.webclaw_mode)

    console.log(`[Scraper] Detail pages: ${scrapState.detail_pages.length}`);
    console.log(`[Scraper] Review lite: ${scrapState.review_lite.length}`);

    // ═══════════════════════════════════════════════
    // Done
    // �══════════════════════════════════════════════
    reportProgress('detailing', detailCount, detailCount,
      `Complete — ${scrapState.detail_pages.length} details, ${scrapState.review_lite.length} reviews`);
    reportDone();

  } catch (err) {
    console.error('[Scraper] Fatal error:', err);
    reportError(err, 'global');
    scrapState.status = 'error';
  }

  return getResults();
}

// ─── Tab Management ─────────────────────────────────────────────────

async function openTab(url) {
  return new Promise((resolve, reject) => {
    chrome.tabs.create({ url: url, active: false }, tab => {
      if (chrome.runtime.lastError) {
        reject(new Error(chrome.runtime.lastError.message));
      } else {
        resolve(tab);
      }
    });
  });
}

async function waitForTabLoad(tabId) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => {
      chrome.tabs.onUpdated.removeListener(listener);
      reject(new Error(`Tab ${tabId} load timeout`));
    }, 30000); // 30s timeout

    const listener = (updatedTabId, changeInfo) => {
      if (updatedTabId === tabId && changeInfo.status === 'complete') {
        clearTimeout(timeout);
        chrome.tabs.onUpdated.removeListener(listener);
        // Additional settling time for JS-rendered content
        setTimeout(resolve, 1500);
      }
    };

    chrome.tabs.onUpdated.addListener(listener);
  });
}

async function sendToTab(tabId, message, retries = 3) {
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await new Promise((resolve, reject) => {
        const timeout = setTimeout(() => {
          reject(new Error(`Tab ${tabId} message timeout: ${message.action}`));
        }, 15000);

        chrome.tabs.sendMessage(tabId, message, response => {
          clearTimeout(timeout);
          if (chrome.runtime.lastError) {
            reject(new Error(chrome.runtime.lastError.message));
          } else if (response && response.error) {
            reject(new Error(response.error));
          } else {
            resolve(response);
          }
        });
      });
    } catch (err) {
      if (attempt < retries && (
        err.message.includes('receiving end does not exist') ||
        err.message.includes('Could not establish connection')
      )) {
        // Content script may not be loaded yet — wait and retry
        console.log(`[Scraper] Retry ${attempt + 1}/${retries} for ${message.action} on tab ${tabId}`);
        await sleep(1000 * (attempt + 1));
        continue;
      }
      throw err;
    }
  }
}

// ─── Stage 5: Screenshot / Visual Sampling ───────────────────────────

/**
 * Capture 3 categories of screenshots from a detail page:
 *   1. product_above_fold  — hero image + title + price (viewport top)
 *   2. image_gallery       — alt images / thumbnail strip area
 *   3. a_plus              — A+ content (if present)
 *
 * Takes screenshots BEFORE DOM extraction so the page is unscrolled.
 * Each attempt is logged to screenshotLog for export transparency.
 */
async function captureDetailScreenshots(tabId, screenshotLog) {
  const screenshots = [];

  // Remember current active tab to restore later
  let previousTabId = null;
  try {
    const [currentTab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (currentTab && currentTab.id) previousTabId = currentTab.id;
  } catch (e) { /* best effort */ }

  // Activate scrape tab — required for captureVisibleTab
  screenshotLog.attempted++;
  try {
    await chrome.tabs.update(tabId, { active: true });
    await sleep(1000);
  } catch (err) {
    screenshotLog.items.push({ label: 'activate_tab', success: false, error: err.message });
    screenshotLog.failure_reason = 'tab_activation_failed: ' + err.message;
    return screenshots;
  }

  // ── 1. product_above_fold screenshot ──
  screenshotLog.attempted++;
  try {
    await sendToTab(tabId, { action: 'scroll_to_top' });
    await sleep(800);
    var heroDataUrl = await chrome.tabs.captureVisibleTab(null, { format: 'jpeg', quality: 80 });
    screenshots.push({
      label: 'product_above_fold',
      description: 'Main image + title + price + buy box area (viewport top)',
      format: 'jpeg',
      data_url: heroDataUrl,
    });
    screenshotLog.items.push({ label: 'product_above_fold', success: true });
  } catch (err) {
    screenshotLog.items.push({ label: 'product_above_fold', success: false, error: err.message });
    console.error('[Screenshot] product_above_fold failed:', err.message);
  }

  // ── 2. image_gallery screenshot — scroll to alt images area ──
  screenshotLog.attempted++;
  try {
    await sendToTab(tabId, { action: 'scroll_to_gallery' });
    await sleep(800);
    var galleryDataUrl = await chrome.tabs.captureVisibleTab(null, { format: 'jpeg', quality: 75 });
    screenshots.push({
      label: 'image_gallery',
      description: 'Alt images / thumbnail strip area',
      format: 'jpeg',
      data_url: galleryDataUrl,
    });
    screenshotLog.items.push({ label: 'image_gallery', success: true });
  } catch (err) {
    screenshotLog.items.push({ label: 'image_gallery', success: false, error: err.message });
    console.log('[Screenshot] image_gallery skipped:', err.message);
  }

  // ── 3. a_plus screenshot — scroll to A+ content area ──
  screenshotLog.attempted++;
  try {
    await sendToTab(tabId, { action: 'scroll_to_aplus' });
    await sleep(1000);
    var aplusDataUrl = await chrome.tabs.captureVisibleTab(null, { format: 'jpeg', quality: 75 });
    screenshots.push({
      label: 'a_plus',
      description: 'A+ Content / Enhanced Brand Content area',
      format: 'jpeg',
      data_url: aplusDataUrl,
    });
    screenshotLog.items.push({ label: 'a_plus', success: true });
  } catch (err) {
    screenshotLog.items.push({ label: 'a_plus', success: false, error: err.message });
    console.log('[Screenshot] a_plus skipped:', err.message);
  }

  // Scroll back to top for subsequent DOM extraction
  try {
    await sendToTab(tabId, { action: 'scroll_to_top' });
    await sleep(300);
  } catch (e) { /* ignore */ }

  // Restore user's original tab
  if (previousTabId && previousTabId !== tabId) {
    try {
      await chrome.tabs.update(previousTabId, { active: true });
    } catch (e) { /* best effort */ }
  }

  return screenshots;
}

// ─── Data Quality Report ────────────────────────────────────────────

function buildDataQuality(detailItems, state) {
  const quality = {
    search_results: {
      raw_count: state.search_results.length + state.duplicate_results.length,
      unique_asin_count: state.search_results.length,
      duplicate_count: state.duplicate_results.length,
      relevance_filtered_count: 0, // computed below
    },
    detail_pages: {
      total: detailItems.length,
      with_bullets: 0,
      with_images: 0,
      with_aplus_text: 0,
      with_review_lite: 0,
      errors: 0,
    },
    a_plus: {
      total_attempted: detailItems.length,
      css_noise_detected: false,
      extraction_issues: 0,
    },
    review_lite: {
      customers_say: { success: 0, unavailable: 0, timeout: 0, partial: 0, empty: 0 },
      review_keywords: { success: 0, unavailable: 0, timeout: 0, partial: 0, empty: 0 },
      top_reviews: { with_content: 0, empty: 0 },
    },
    screenshots: {
      enabled: false,
      attempted: 0,
      success: 0,
      failed: 0,
      failure_reason: '',
    },
    async_loading: {
      capture_mode: 'unknown',
      customers_say_status: 'unknown',
      review_keywords_status: 'unknown',
      extraction_issues: 0,
    },
  };

  // Aggregate from detail pages
  for (const d of detailItems) {
    // Bullets
    if (d.bullet_points && d.bullet_points.length > 0) quality.detail_pages.with_bullets++;
    // Images
    if (d.images && d.images.length > 0) quality.detail_pages.with_images++;
    // A+
    const aplus = d.a_plus || {};
    if (aplus.text_blocks && aplus.text_blocks.length > 0) quality.detail_pages.with_aplus_text++;
    if (aplus.noise_removed_count > 0) quality.a_plus.css_noise_detected = true;
    if (aplus.extraction_status === 'partial' || aplus.extraction_status === 'empty') quality.a_plus.extraction_issues++;

    // Review Lite
    const rl = d.review_lite || {};
    if (Object.keys(rl).length > 1) quality.detail_pages.with_review_lite++;
    const csStatus = (rl.customers_say && rl.customers_say.status) ? rl.customers_say.status : 'empty';
    quality.review_lite.customers_say[csStatus] = (quality.review_lite.customers_say[csStatus] || 0) + 1;
    const kwStatus = (rl.review_keywords && rl.review_keywords.status) ? rl.review_keywords.status : 'empty';
    quality.review_lite.review_keywords[kwStatus] = (quality.review_lite.review_keywords[kwStatus] || 0) + 1;
    if (rl.top_reviews && rl.top_reviews.length > 0) {
      const hasContent = rl.top_reviews.some(function(r) { return r.body && r.body.length > 10; });
      if (hasContent) quality.review_lite.top_reviews.with_content++;
      else quality.review_lite.top_reviews.empty++;
    }
    if (rl.total_wait_ms > 0) {
      quality.async_loading.capture_mode = 'active_tab';
      quality.async_loading.customers_say_status = csStatus;
      quality.async_loading.review_keywords_status = kwStatus;
    }
    if (rl.extraction_log && rl.extraction_log.length > 0) {
      for (var i = 0; i < rl.extraction_log.length; i++) {
        if (rl.extraction_log[i].indexOf('timeout') >= 0 || rl.extraction_log[i].indexOf('background') >= 0) {
          quality.async_loading.extraction_issues++;
        }
      }
    }

    // Screenshots
    if (d.screenshots && d.screenshots.enabled !== undefined) {
      quality.screenshots.enabled = d.screenshots.enabled;
      quality.screenshots.attempted += d.screenshots.attempted || 0;
      quality.screenshots.success += d.screenshots.success || 0;
      quality.screenshots.failed += d.screenshots.failed || 0;
      if (d.screenshots.failure_reason) quality.screenshots.failure_reason = d.screenshots.failure_reason;
    }

    // Errors
    if (d.error) quality.detail_pages.errors++;
  }

  // Relevance filter
  quality.search_results.relevance_filtered_count = state.search_results.filter(function(r) {
    return r._relevance && !r._relevance.pass;
  }).length;

  return quality;
}

// ─── URL Builders ───────────────────────────────────────────────────

function buildSearchUrl(keyword, marketplace) {
  const domain = marketplace || 'amazon.com';
  const encoded = encodeURIComponent(keyword);
  return `https://www.${domain}/s?k=${encoded}&ref=nb_sb_noss`;
}

function buildDetailUrl(asin, marketplace) {
  const domain = marketplace || 'amazon.com';
  return `https://www.${domain}/dp/${asin}`;
}

// ─── State Management ───────────────────────────────────────────────

function getStatus() {
  return {
    status: scrapState.status,
    keyword: scrapState.keyword,
    progress: scrapState.progress,
    search_count: scrapState.search_results.length,
    detail_count: scrapState.detail_pages.length,
    review_count: scrapState.review_lite.length,
    errors: scrapState.errors.length,
    elapsed_seconds: scrapState.start_time
      ? Math.round((Date.now() - scrapState.start_time) / 1000)
      : 0,
  };
}

function getResults() {
  // Schema version pinned at 1.0.0
  // Matches: schema/search_results.schema.json + schema/product_detail.schema.json

  const marketplace = scrapState.marketplace || 'amazon.com';
  const ts = new Date().toISOString();

  // Normalize search results to frozen schema
  const searchItems = scrapState.search_results.map(r => ({
    rank: r.rank || null,
    asin: r.asin || '',
    title: (r.title || '').replace(/\s+/g, ' ').trim(),
    price: cleanPriceStr(r.price),
    original_price: cleanPriceStr(r.original_price),
    rating: r.rating || null,
    review_count: r.review_count || 0,
    is_sponsored: !!r.sponsored,
    image_url: r.image_url || '',
    product_url: r.product_url || `https://www.${marketplace}/dp/${r.asin}`,
    coupon: r.coupon || '',
    is_prime: !!r.prime,
    is_best_seller: !!r.best_seller,
    is_amazon_choice: !!r.amazon_choice,
    category_hint: r.category_hint || '',
    delivery_info: r.delivery_info || '',
    _relevance: r._relevance || null,
  }));

  // Normalize detail pages to frozen schema (merged with review_lite)
  const detailItems = scrapState.detail_pages.map(d => {
    const rl = d._review_lite || scrapState.review_lite.find(r => r.asin === d.asin) || {};
    return buildDetailItem(d, rl, marketplace, ts);
  });

  // Separate excluded items (pre-filtered out)
  const excludedItems = [];
  const relevantItems = [];
  for (const item of searchItems) {
    if (item._relevance && !item._relevance.pass) {
      excludedItems.push(item);
    } else {
      relevantItems.push(item);
    }
  }

  return {
    _meta: {
      schema_version: '1.0.0',
      generated_at: ts,
      keyword: scrapState.keyword,
      marketplace: marketplace,
      search_results_count: searchItems.length,
      relevant_count: relevantItems.length,
      excluded_count: excludedItems.length,
      duplicate_asin_count: scrapState.duplicate_results.length,
      detail_pages_count: detailItems.length,
      errors_count: scrapState.errors.length,
      elapsed_seconds: scrapState.start_time
        ? Math.round((Date.now() - scrapState.start_time) / 1000)
        : 0,
    },
    search_results: {
      keyword: scrapState.keyword,
      marketplace: marketplace,
      captured_at: scrapState.start_time
        ? new Date(scrapState.start_time).toISOString()
        : ts,
      items: searchItems,
      duplicates: scrapState.duplicate_results.map(r => ({
        asin: r.asin || '',
        title: (r.title || '').substring(0, 120),
        page: r.page || '?',
        duplicate_of: r.duplicate_of || r.asin,
      })),
      summary: {
        raw_count: searchItems.length + scrapState.duplicate_results.length,
        unique_asin_count: searchItems.length,
        duplicate_count: scrapState.duplicate_results.length,
      },
      excluded: excludedItems,
    },
    detail_pages: detailItems,
    errors: scrapState.errors,
    data_quality: buildDataQuality(detailItems, scrapState),
  };
}

function buildDetailItem(d, rl, marketplace, ts) {
  const aplusText = cleanStr(d.aplus_text);
  const aplusImages = extractAPlusImages(d.aplus_html);
  const screenshots = normalizeScreenshots(d._screenshots, d._screenshot_log);

  return {
    asin: d.asin || '',
    marketplace: marketplace,
    captured_at: ts,
    title: cleanStr(d.title),
    brand: d.brand || '',
    price: cleanPriceStr(d.price),
    original_price: cleanPriceStr(d.original_price),
    rating: d.rating || null,
    review_count: d.review_count || 0,
    bullet_points: (d.bullets || []).map(cleanStr).filter(Boolean),
    product_details: d.product_details || {},
    technical_details: d.technical_details || {},
    images: (d.image_urls || []).filter(Boolean),
    a_plus: {
      text_blocks: aplusText
        ? aplusText.split(/\n{2,}|\n(?=[A-Z][a-z])/).map(cleanStr).filter(b => b.length > 5)
        : [],
      html_blocks_clean: (d.aplus_html || '').replace(/<(div|section|table)[^>]*>/gi, '\n<$1>').split(/\n/).filter(b => b.trim().length > 10),
      html_blocks_raw: (d.aplus_html_raw || d.aplus_html || ''),
      image_urls: aplusImages,
      extraction_status: d.aplus_extraction_status || 'empty',
      extraction_notes: d.aplus_extraction_notes || [],
      noise_removed_count: d.aplus_noise_removed || 0,
      raw_block_count: d.aplus_raw_block_count || 0,
      clean_block_count: d.aplus_clean_block_count || 0,
    },
    screenshots: screenshots,
    variations: (d.variations || []).map(v => ({
      asin: v.asin || '',
      label: cleanStr(v.label),
      is_available: v.available !== false,
    })),
    bsr: d.bsr || [],
    category_path: d.category || [],
    pack_quantity: d.pack_quantity || 1,
    material: d.material || '',
    size: d.size || '',
    color: d.color || '',
    item_weight: d.item_weight || '',
    dimensions: d.dimensions || '',
    model_number: d.model_number || '',
    country_of_origin: d.country_of_origin || '',
    availability: d.availability || '',
    coupon: d.coupon || '',
    answered_questions: d.answered_questions || 0,
    alexa_questions: d._alexa_questions || [],
    review_lite: {
      // Handle both legacy (flat string) and new (structured {status, text}) formats
      customers_say: typeof rl.customers_say === 'object'
        ? {
            status: rl.customers_say.status || 'legacy',
            text: cleanStr(rl.customers_say.text || ''),
            wait_ms: rl.customers_say.wait_ms || 0,
          }
        : {
            status: (rl.customers_say && rl.customers_say.length > 0) ? 'success' : 'empty',
            text: cleanStr(rl.customers_say || ''),
            wait_ms: 0,
          },
      review_keywords: typeof rl.review_keywords === 'object'
        ? {
            status: rl.review_keywords.status || 'legacy',
            items: rl.review_keywords.items || [],
            wait_ms: rl.review_keywords.wait_ms || 0,
          }
        : {
            status: (rl.review_keywords && rl.review_keywords.length > 0) ? 'success' : 'empty',
            items: rl.review_keywords || [],
            wait_ms: 0,
          },
      rating_distribution: {
        '5': (rl.rating_distribution || {})['5'] || 0,
        '4': (rl.rating_distribution || {})['4'] || 0,
        '3': (rl.rating_distribution || {})['3'] || 0,
        '2': (rl.rating_distribution || {})['2'] || 0,
        '1': (rl.rating_distribution || {})['1'] || 0,
      },
      top_reviews: (rl.top_reviews || []).map(r => ({
        rating: r.rating,
        title: cleanStr(r.title),
        body: cleanStr(r.body),
        author: r.author || '',
        date: r.date || '',
        is_verified_purchase: !!r.verified_purchase,
        helpful_count: r.helpful_count || 0,
      })),
      critical_reviews: (rl.critical_reviews || []).map(r => ({
        rating: r.rating,
        title: cleanStr(r.title),
        body: cleanStr(r.body),
        date: r.date || '',
      })),
      qa: (rl.qa || []).map(q => ({
        question: cleanStr(q.question),
        answer: cleanStr(q.answer),
        votes: q.votes || 0,
      })),
      extraction_log: rl.extraction_log || [],
      total_wait_ms: rl.total_wait_ms || 0,
    },
  };
}

function normalizeScreenshots(raw, screenshotLog) {
  const items = (!raw || !Array.isArray(raw)) ? [] : raw.map(s => ({
    label: s.label || '',
    description: s.description || '',
    format: s.format || 'jpeg',
    data_url: s.data_url || '',
    error: s.error || '',
  }));

  return {
    screenshots: items,
    enabled: screenshotLog?.enabled ?? true,
    attempted: screenshotLog?.attempted ?? 0,
    success: items.filter(s => !s.error).length,
    failed: items.filter(s => s.error).length,
    failure_reason: screenshotLog?.failure_reason || '',
    items_log: screenshotLog?.items || [],
  };
}

function cleanStr(s) {
  if (!s) return '';
  return String(s).replace(/\s+/g, ' ').replace(/​/g, '').replace(/ /g, ' ').trim();
}

function cleanPriceStr(s) {
  if (!s) return '';
  const cleaned = String(s).replace(/[^0-9.]/g, '');
  return cleaned || String(s).trim();
}

function extractAPlusImages(html) {
  if (!html) return [];
  const urls = [];
  const matches = html.matchAll(/<img[^>]+src=["']([^"']+)["']/gi);
  for (const m of matches) {
    if (m[1] && !urls.includes(m[1])) urls.push(m[1]);
  }
  return urls;
}

function getSummary() {
  const sr = scrapState.search_results;
  const organic = sr.filter(r => !r.sponsored);

  return {
    total_search_results: sr.length,
    organic_count: organic.length,
    sponsored_count: sr.length - organic.length,
    detail_pages_extracted: scrapState.detail_pages.length,
    review_lite_extracted: scrapState.review_lite.length,
    errors: scrapState.errors.length,
    elapsed_seconds: scrapState.start_time
      ? Math.round((Date.now() - scrapState.start_time) / 1000)
      : 0,
  };
}

function buildDownloadFilename(ext, suffix = '') {
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').substring(0, 19);
  const keyword = sanitizeFilename(scrapState.keyword).substring(0, 30);
  return `listing-generator/amazon-scrape_${keyword}${suffix}_${timestamp}.${ext}`;
}

// ─── CSV Generation ─────────────────────────────────────────────────

function buildCSVContent() {
  // CSV 1: Search Results — matches schema/search_results.schema.json
  const searchHeaders = [
    'rank', 'asin', 'is_sponsored', 'title', 'price', 'original_price',
    'rating', 'review_count', 'coupon', 'is_prime', 'is_best_seller',
    'is_amazon_choice', 'category_hint', 'delivery_info', 'image_url', 'product_url'
  ];
  const searchRows = scrapState.search_results.map(r => [
    r.rank || '',
    r.asin || '',
    r.sponsored ? 'Yes' : 'No',
    csvEscape(r.title || ''),
    cleanPriceStr(r.price),
    cleanPriceStr(r.original_price),
    r.rating || '',
    r.review_count || 0,
    csvEscape(r.coupon || ''),
    r.prime ? 'Yes' : 'No',
    r.best_seller ? 'Yes' : 'No',
    r.amazon_choice ? 'Yes' : 'No',
    csvEscape(r.category_hint || ''),
    csvEscape(r.delivery_info || ''),
    r.image_url || '',
    r.product_url || `https://www.${scrapState.marketplace}/dp/${r.asin}`,
  ]);

  const searchCSV = [searchHeaders.join(','), ...searchRows.map(r => r.join(','))].join('\n');

  // CSV 2: Detail Pages — matches schema/product_detail.schema.json
  const detailHeaders = [
    'asin', 'title', 'brand', 'price', 'original_price', 'rating',
    'review_count', 'pack_quantity', 'material', 'size', 'color',
    'dimensions', 'item_weight', 'model_number', 'country_of_origin',
    'bsr_rank', 'bsr_category', 'availability', 'coupon',
    'bullet_1', 'bullet_2', 'bullet_3', 'bullet_4', 'bullet_5',
    'customers_say', 'review_keywords', 'rating_5star_pct', 'rating_1star_pct',
    'aplus_text_blocks', 'image_urls', 'qa_count'
  ];
  const detailRows = scrapState.detail_pages.map(d => {
    const bsr = (d.bsr && d.bsr.length > 0) ? d.bsr[0] : null;
    const rl = d._review_lite || scrapState.review_lite.find(r => r.asin === d.asin) || {};
    const aplusBlocks = d.aplus_text
      ? d.aplus_text.split(/\n{2,}|\n(?=[A-Z][a-z])/).map(cleanStr).filter(b => b.length > 5).join(' | ')
      : '';
    return [
      d.asin || '',
      csvEscape(d.title || ''),
      csvEscape(d.brand || ''),
      cleanPriceStr(d.price),
      cleanPriceStr(d.original_price),
      d.rating || '',
      d.review_count || 0,
      d.pack_quantity || 1,
      csvEscape(d.material || ''),
      csvEscape(d.size || ''),
      csvEscape(d.color || ''),
      csvEscape(d.dimensions || ''),
      csvEscape(d.item_weight || ''),
      csvEscape(d.model_number || ''),
      csvEscape(d.country_of_origin || ''),
      bsr ? bsr.rank : '',
      bsr ? csvEscape(bsr.category) : '',
      csvEscape(d.availability || ''),
      csvEscape(d.coupon || ''),
      csvEscape((d.bullets || [])[0] || ''),
      csvEscape((d.bullets || [])[1] || ''),
      csvEscape((d.bullets || [])[2] || ''),
      csvEscape((d.bullets || [])[3] || ''),
      csvEscape((d.bullets || [])[4] || ''),
      csvEscape(rl.customers_say || ''),
      (rl.review_keywords || []).join('; '),
      (rl.rating_distribution || {})[5] || '',
      (rl.rating_distribution || {})[1] || '',
      aplusBlocks,
      (d.image_urls || []).join('; '),
      (rl.qa || []).length,
    ];
  });

  const detailCSV = [detailHeaders.join(','), ...detailRows.map(r => r.join(','))].join('\n');

  return { search_csv: searchCSV, detail_csv: detailCSV };
}

function csvEscape(str) {
  if (!str) return '';
  const s = String(str).replace(/"/g, '""');
  return /[,"\n\r]/.test(s) ? `"${s}"` : s;
}

// ─── Storage Persistence ────────────────────────────────────────────

const STORAGE_KEY = 'amazon_scraper_session';

async function saveToStorage() {
  try {
    await chrome.storage.local.set({
      [STORAGE_KEY]: {
        keyword: scrapState.keyword,
        marketplace: scrapState.marketplace,
        search_target: scrapState.search_target,
        detail_target: scrapState.detail_target,
        enable_screenshots: scrapState.enable_screenshots,
        search_results: scrapState.search_results,
        duplicate_results: scrapState.duplicate_results,
        detail_pages: scrapState.detail_pages,
        review_lite: scrapState.review_lite,
        errors: scrapState.errors,
        start_time: scrapState.start_time,
        saved_at: Date.now(),
      }
    });
    console.log('[Scraper] Session saved to storage');
  } catch (err) {
    console.error('[Scraper] Storage save failed:', err);
  }
}

async function restoreSession() {
  try {
    const result = await chrome.storage.local.get([STORAGE_KEY]);
    const saved = result[STORAGE_KEY];
    if (!saved) return { restored: false, message: 'No saved session found.' };

    // Check if session is fresh enough (< 2 hours old)
    const age = Date.now() - (saved.saved_at || 0);
    if (age > 2 * 60 * 60 * 1000) {
      return { restored: false, message: 'Saved session is too old (>2h). Start a new scrape.' };
    }

    scrapState.keyword = saved.keyword || '';
    scrapState.marketplace = saved.marketplace || 'amazon.com';
    scrapState.search_target = saved.search_target || 48;
    scrapState.detail_target = saved.detail_target || 15;
    scrapState.search_results = saved.search_results || [];
    scrapState.detail_pages = saved.detail_pages || [];
    scrapState.review_lite = saved.review_lite || [];
    scrapState.errors = saved.errors || [];
    scrapState.start_time = saved.start_time || Date.now();
    scrapState.status = 'done';
    scrapState.progress = {
      phase: 'done',
      current: scrapState.detail_pages.length,
      total: scrapState.detail_pages.length,
      message: 'Restored from saved session',
    };

    return {
      restored: true,
      keyword: scrapState.keyword,
      search_count: scrapState.search_results.length,
      detail_count: scrapState.detail_pages.length,
      review_count: scrapState.review_lite.length,
      message: `Restored: ${scrapState.search_results.length} search, ${scrapState.detail_pages.length} detail`,
    };
  } catch (err) {
    console.error('[Scraper] Storage restore failed:', err);
    return { restored: false, message: err.message };
  }
}

async function clearStorage() {
  await chrome.storage.local.remove([STORAGE_KEY]);
  console.log('[Scraper] Storage cleared');
}

// ─── Session-level save points ──────────────────────────────────────

// Call after search phase completes
function onSearchPhaseDone() {
  saveToStorage();
}

// Call after each detail page batch
function onDetailProgress() {
  // Save every 5 detail pages to avoid excessive writes
  if (scrapState.detail_pages.length % 5 === 0) {
    saveToStorage();
  }
}

function cancelScrape() {
  scrapState.status = 'cancelled';
  scrapState.progress.phase = 'cancelled';
  scrapState.progress.message = 'Scraping cancelled by user';
  saveToStorage(); // Save partial data on cancel
}

function resetState() {
  scrapState = {
    status: 'idle',
    keyword: '',
    marketplace: 'amazon.com',
    search_target: 48,
    detail_target: 15,
    enable_screenshots: true,
    search_results: [],
    duplicate_results: [],
    detail_pages: [],
    review_lite: [],
    progress: { phase: '', current: 0, total: 0, message: '' },
    errors: [],
    start_time: null,
    auto_exported: false,
  };
  // Don't clear storage here — user might want to restore
}

// ─── Relevance Scoring: Search Result Pre-Filter ─────────────────────

/**
 * Score a search result title against the target keyword.
 * Filters out false positives BEFORE opening detail pages.
 *
 * Returns { score: 0-100, pass: boolean, reason: string }
 */
function scoreRelevance(keyword, title) {
  const kw = keyword.toLowerCase();
  const t = title.toLowerCase();
  const kwTokens = kw.split(/\s+/).filter(w => w.length > 2);
  const reasons = [];

  // ── Must-have: core identity term match (0-50 pts) ──
  let mustHaveScore = 0;
  const mustHaveMax = 50;
  let matchedTokens = 0;

  for (const token of kwTokens) {
    if (t.includes(token)) {
      matchedTokens++;
      mustHaveScore += Math.floor(mustHaveMax / Math.max(kwTokens.length, 1));
    }
  }

  // ── Should-have: category-specific expected attributes (0-30 pts) ──
  let shouldHaveScore = 0;
  const shouldHaveMax = 30;

  if (kw.includes('spade') || kw.includes('connector') || kw.includes('terminal')) {
    const ruleSets = [
      { terms: ['spade', 'quick disconnect', 'male', 'female'], weight: 10 },
      { terms: ['nylon', 'insulated', 'pvc'], weight: 8 },
      { terms: ['awg', 'gauge', '22-10', '22-18', '16-14', '12-10', '22-16'], weight: 6 },
      { terms: ['crimp', 'crimping'], weight: 6 },
    ];
    for (const rule of ruleSets) {
      for (const term of rule.terms) {
        if (t.includes(term)) {
          shouldHaveScore += rule.weight;
          break;
        }
      }
    }
  }
  shouldHaveScore = Math.min(shouldHaveScore, shouldHaveMax);

  // ── Supporting signals (0-20 pts) ──
  let supportScore = 0;
  const supportMax = 20;
  const supportTerms = ['kit', 'assortment', 'pack', 'set', 'box',
    'automotive', 'marine', 'electrical', 'wire', 'wiring',
    'terminal', 'copper', 'tin', 'brass', 'ul listed'];
  for (const term of supportTerms) {
    if (t.includes(term)) {
      supportScore += 3;
      if (supportScore >= supportMax) break;
    }
  }

  // ── Hard exclusions: definitely not this product (instant cap at 40) ──
  const hardExclusions = [
    { term: 'heat shrink', reason: 'different insulation: heat shrink ≠ nylon' },
    { term: 'flag spade', reason: 'different form factor: flag/right-angle ≠ straight spade' },
    { term: 'fork terminal', reason: 'different terminal type: fork ≠ spade' },
    { term: 'ring terminal', reason: 'different terminal type: ring ≠ spade' },
    { term: 'butt connector', reason: 'different connector type: butt ≠ spade' },
    { term: 'crimping tool', reason: 'tool, not a connector kit' },
    { term: 'wire stripper', reason: 'tool, not a connector kit' },
    { term: 'ferrule', reason: 'different connector type: ferrule ≠ spade' },
    { term: 'bullet connector', reason: 'different connector type: bullet ≠ spade' },
    { term: 'pin connector', reason: 'different connector type: pin ≠ spade' },
  ];

  let excluded = null;
  for (const ex of hardExclusions) {
    if (t.includes(ex.term)) {
      excluded = ex;
      break;
    }
  }

  // ── Final score ──
  let totalScore = mustHaveScore + shouldHaveScore + supportScore;
  if (excluded) {
    totalScore = Math.min(totalScore, 40);
  }
  totalScore = Math.min(totalScore, 100);

  const pass = excluded ? false : totalScore >= 30;

  return {
    score: totalScore,
    pass: pass,
    must_have: mustHaveScore,
    should_have: shouldHaveScore,
    supporting: supportScore,
    excluded: !!excluded,
    exclusion_reason: excluded ? excluded.reason : '',
  };
}

// ─── Utilities ──────────────────────────────────────────────────────

function sanitizeFilename(str) {
  return (str || 'export').replace(/[^a-zA-Z0-9_\-]/g, '_').replace(/_+/g, '_');
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function randomBetween(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

console.log('[Amazon Scraper] Background service worker ready');

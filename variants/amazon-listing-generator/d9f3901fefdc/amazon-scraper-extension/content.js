/**
 * Amazon Scraper — Content Script
 *
 * Injected into Amazon pages (search, dp, reviews).
 * Listens for messages from the background service worker and runs the
 * appropriate extraction functions from utils/dom-parser.js.
 *
 * Communication protocol:
 *   { action: "extract_search" }        → returns search_results[]
 *   { action: "extract_detail" }        → returns detail page object
 *   { action: "extract_review_lite" }   → returns review lite object
 *   { action: "extract_full_reviews" }  → returns full review page data
 *   { action: "get_next_search_url" }   → returns next page URL or null
 *   { action: "get_page_info" }         → returns page type + metadata
 *   { action: "ping" }                  → returns { ready: true }
 *   { action: "scroll_for_results" }    → scrolls to load lazy content, returns count
 */

// ─── Message Router ─────────────────────────────────────────────────

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  try {
    switch (message.action) {
      case 'ping':
        sendResponse({ ready: true, url: window.location.href });
        break;

      case 'get_page_info':
        sendResponse(getPageInfo());
        break;

      case 'extract_search':
        sendResponse(handleExtractSearch());
        break;

      case 'extract_detail':
        sendResponse(handleExtractDetail());
        break;

      case 'extract_review_lite':
        sendResponse(handleExtractReviewLite());
        break;

      case 'extract_review_lite_async':
        handleExtractReviewLiteAsync(message.options).then(result => sendResponse(result));
        return true; // async — keep message channel open

      case 'extract_full_reviews':
        sendResponse(handleExtractFullReviews());
        break;

      case 'extract_qa':
        sendResponse({ qa: extractQA() });
        break;

      case 'extract_alexa':
        sendResponse(extractAlexaQuestions());
        break;

      case 'get_next_search_url':
        sendResponse({ next_url: getNextSearchPageUrl() || null });
        break;

      case 'scroll_for_results':
        handleScrollForResults().then(count => sendResponse({ loaded: count }));
        return true; // async response

      case 'detect_block':
        sendResponse(detectBlock());
        break;

      case 'scroll_to_aplus':
        scrollToSection('#aplus_feature_div, #aplus, .aplus-v2, #aplusBrandStory_feature_div');
        sendResponse({ scrolled: true });
        break;

      case 'scroll_to_gallery':
        scrollToSection('#altImages, #imageBlock, #imageBlock_feature_div, .imageThumbnailStrip, [data-hook="image-block"]');
        sendResponse({ scrolled: true });
        break;

      case 'diagnose_review_lite':
        sendResponse(diagnoseReviewLite());
        break;

      case 'diagnose_aplus':
        sendResponse(diagnoseAPlus());
        break;

      case 'scroll_to_top':
        window.scrollTo({ top: 0, behavior: 'instant' });
        sendResponse({ scrolled: true });
        break;

      default:
        sendResponse({ error: `Unknown action: ${message.action}` });
    }
  } catch (err) {
    sendResponse({ error: err.message, stack: err.stack });
  }

  return false; // sync response
});

// ─── Handlers ───────────────────────────────────────────────────────

function getPageInfo() {
  return {
    url: window.location.href,
    is_search: isSearchPage(),
    is_detail: isDetailPage(),
    is_review: isReviewPage(),
    title: document.title,
  };
}

function handleExtractSearch() {
  const results = extractSearchResults();
  const total = getSearchResultCount();
  const nextUrl = getNextSearchPageUrl();
  return {
    results: results,
    count: results.length,
    total_results_claimed: total,
    next_page_url: nextUrl || null,
    url: window.location.href,
  };
}

function handleExtractDetail() {
  const detail = extractDetailPage();
  return detail;
}

function handleExtractReviewLite() {
  // Synchronous fallback — wraps result in structured format for consistency
  var reviewLite = extractReviewLite();
  return {
    customers_say: {
      status: reviewLite.customers_say && reviewLite.customers_say.length > 15 ? 'success' : 'unavailable',
      text: reviewLite.customers_say || '',
      wait_ms: 0,
    },
    review_keywords: {
      status: reviewLite.review_keywords && reviewLite.review_keywords.length > 0 ? 'success' : 'unavailable',
      items: reviewLite.review_keywords || [],
      wait_ms: 0,
    },
    rating_distribution: reviewLite.rating_distribution || { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 },
    top_reviews: reviewLite.top_reviews || [],
    critical_reviews: reviewLite.critical_reviews || [],
    extraction_log: ['sync_fallback'],
    total_wait_ms: 0,
  };
}

function handleExtractFullReviews() {
  const reviews = extractFullReviewPage();
  const nextPage = getNextReviewPageUrl();
  return {
    reviews: reviews,
    count: reviews.length,
    next_page_url: nextPage,
  };
}

/**
 * Async Review Lite extraction with scroll + wait + observe.
 * Used by background.js to reliably capture lazy-loaded review content.
 */
async function handleExtractReviewLiteAsync(options = {}) {
  const timeout = options.timeout || 8000;
  const startTime = Date.now();
  const log = [];

  // ── Step 1: Scroll to review area to trigger lazy loading ──
  scrollToReviewSection();
  await sleep(800); // Initial scroll settle
  log.push('scrolled_to_review_area');

  // ── Step 2: Wait for Customers Say element ──
  const csSelectors = [
    '[data-hook="cr-summarization-widget"]',
    '#cr-summary-ai-text',
    '#cr-summary-ai',
    '#cr-ai-summary',
    '.cr-summarization-widget',
    '[data-hook*="cr-summarization"]',
  ];
  const csResult = await waitForAnySelector(csSelectors, timeout);
  const csWaitMs = Date.now() - startTime;
  log.push('customers_say_wait: ' + csWaitMs + 'ms, found: ' + csResult.found + ', mode: ' + (csResult.mode || 'unknown'));

  // ── Step 3: Scroll further to trigger keyword cloud ──
  if (csResult.found) {
    // Customers Say found — scroll a bit more for keywords
    window.scrollBy(0, 400);
    await sleep(600);
  }

  // ── Step 4: Wait for Review Keywords element ──
  const kwSelectors = [
    '#cr-summarization-attributes-list',
    '[data-hook="cr-summarization-attributes"]',
    '.cr-summarization-attributes',
    '.cr-lighthouse-termblock',
    '[data-hook*="summarization-attributes"]',
  ];
  const kwResult = await waitForAnySelector(kwSelectors, Math.floor(timeout * 0.6), 400);
  const kwWaitMs = Date.now() - startTime - csWaitMs;
  log.push(`keywords_wait: ${kwWaitMs}ms, found: ${kwResult.found}`);

  // ── Step 5: Scroll down more to trigger embedded reviews ──
  window.scrollBy(0, 500);
  await sleep(500);

  // ── Step 6: Wait for review cards ──
  const reviewSelectors = [
    '[data-hook="review"]',
    '.a-section.review',
    '[data-hook="cr-summarization-review-list"] [data-hook="review"]',
  ];
  const reviewResult = await waitForAnySelector(reviewSelectors, Math.floor(timeout * 0.5), 500);
  log.push(`review_cards_wait: found: ${reviewResult.found}`);

  // ── Step 7: Extract ──
  const customersSayText = extractCustomersSay();
  const keywords = extractReviewKeywords();
  const ratingDist = extractRatingDistribution();
  const topReviews = extractTopReviews(8);
  const criticalReviews = extractCriticalReviews(3);

  const totalMs = Date.now() - startTime;

  return {
    customers_say: {
      status: buildStatus(csResult.found, customersSayText.length > 15, csResult.mode),
      text: customersSayText,
      wait_ms: csWaitMs,
    },
    review_keywords: {
      status: buildStatus(kwResult.found, keywords.length > 0, kwResult.mode),
      items: keywords,
      wait_ms: kwWaitMs,
    },
    rating_distribution: ratingDist,
    top_reviews: topReviews,
    critical_reviews: criticalReviews,
    extraction_log: log,
    total_wait_ms: totalMs,
  };
}

/**
 * Status helper: maps (elementFound, dataExtracted) to status enum.
 */
function buildStatus(selectorFound, dataValid, mode) {
  if (dataValid) return 'success';
  if (mode === 'background_timeout' || mode === 'active_timeout') return 'timeout';
  if (mode === 'background_degraded') return 'degraded_background';
  if (selectorFound) return 'partial';
  return 'unavailable';
}

// ─── Scroll to review section ───────────────────────────────────

function scrollToReviewSection() {
  const targets = [
    '#customerReviews',
    '#reviewsMedley',
    '[data-hook="reviews-medley"]',
    '#cr-summarization-widget',
    '#cm-cr-dp-review-list',
    // 2026: aui-primitive "Customers say" section
    'h3.aui-primitive',
  ];
  for (const sel of targets) {
    try {
      const el = document.querySelector(sel);
      if (el) {
        el.scrollIntoView({ behavior: 'instant', block: 'center' });
        return;
      }
    } catch (e) { /* skip */ }
  }
  // Fallback: scroll to ~65% of page where reviews typically live
  window.scrollTo({ top: document.body.scrollHeight * 0.65, behavior: 'instant' });
}

// ─── waitForSelector: MutationObserver + rAF + timeout ──────────

/**
 * Wait for ANY of the given selectors to match a non-empty element.
 * Uses MutationObserver + requestAnimationFrame + fallback timeout.
 *
 * Active tab:  observer fires on DOM mutations → fast detection
 * Background tab: observer may be throttled → timeout fallback
 *
 * Returns { found: boolean, selector: string | null, elapsed: number, mode: string }
 */
async function waitForAnySelector(selectors, timeoutMs = 6000) {
  const startTime = Date.now();
  const isBackground = document.hidden;

  // Quick check: already in DOM?
  const findAny = function(selList) {
    for (var i = 0; i < selList.length; i++) {
      try {
        var el = document.querySelector(selList[i]);
        if (el && el.textContent.trim().length > 3) return { el: el, selector: selList[i] };
      } catch (e) { /* invalid selector */ }
    }
    return null;
  };

  var found = findAny(selectors);
  if (found) {
    return { found: true, selector: found.selector, elapsed: 0, mode: isBackground ? 'background' : 'active' };
  }

  // If background tab: skip MutationObserver (unreliable), go straight to timeout fallback
  if (isBackground) {
    return new Promise(function(resolve) {
      var rAFid;
      var deadline = startTime + Math.min(timeoutMs, 4000); // shorter timeout for background

      function tick() {
        var f = findAny(selectors);
        if (f) {
          resolve({ found: true, selector: f.selector, elapsed: Date.now() - startTime, mode: 'background_degraded' });
          return;
        }
        if (Date.now() < deadline) {
          rAFid = requestAnimationFrame(tick);
        } else {
          resolve({ found: false, selector: null, elapsed: Date.now() - startTime, mode: 'background_timeout' });
        }
      }
      rAFid = requestAnimationFrame(tick);
    });
  }

  // Active tab: MutationObserver + timeout
  return new Promise(function(resolve) {
    var resolved = false;

    var observer = new MutationObserver(function() {
      if (resolved) return;
      var f = findAny(selectors);
      if (f) {
        resolved = true;
        observer.disconnect();
        resolve({ found: true, selector: f.selector, elapsed: Date.now() - startTime, mode: 'active' });
      }
    });

    try {
      observer.observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) {
      // Observer failed — fall through to timeout
    }

    window.setTimeout(function() {
      if (resolved) return;
      observer.disconnect();
      // Last-chance check
      var f = findAny(selectors);
      if (f) {
        resolve({ found: true, selector: f.selector, elapsed: Date.now() - startTime, mode: 'active_timeout_retry' });
      } else {
        resolve({ found: false, selector: null, elapsed: Date.now() - startTime, mode: 'active_timeout' });
      }
    }, timeoutMs);
  });
}

// ─── Review Lite Diagnostic ───────────────────────────────────────

/**
 * Self-test: checks which review selectors are present on the current page.
 * User runs this on any Amazon product page to validate selector coverage.
 * Scrolls to the review area first to trigger lazy loading.
 */
function diagnoseReviewLite() {
  scrollToReviewSection();

  var results = {
    url: window.location.href,
    asin: extractDetailASIN(),
    timestamp: new Date().toISOString(),
    checks: {},
    summary: { total: 0, present: 0, missing: 0 },
    suggestions: [],
  };

  // Call ACTUAL extract functions from dom-parser.js — always in sync
  var csText = extractCustomersSay();
  var kwItems = extractReviewKeywords();
  var ratingDist = extractRatingDistribution();
  var topReviews = extractTopReviews(8);

  var csFound = csText.length > 15;
  var kwFound = kwItems.length > 0;
  var rdFound = Object.values(ratingDist).some(function(v) { return v > 0; });
  var rvFound = topReviews.length > 0;

  results.checks['customers_say (live)'] = { found: csFound, text_sample: csText.substring(0, 80) || '(empty — module unavailable)' };
  results.checks['review_keywords (live)'] = { found: kwFound, text_sample: kwItems.slice(0, 5).join(', ') || '(empty — module unavailable)' };
  results.checks['rating_distribution (live)'] = { found: rdFound, text_sample: JSON.stringify(ratingDist) };
  results.checks['top_reviews (live)'] = { found: rvFound, text_sample: topReviews.length + ' reviews, first title: ' + (topReviews[0] && topReviews[0].title ? topReviews[0].title.substring(0, 60) : 'N/A') };

  results.summary.total = 4;
  results.summary.present = [csFound, kwFound, rdFound, rvFound].filter(Boolean).length;
  results.summary.missing = results.summary.total - results.summary.present;

  if (!csFound) results.suggestions.push('Customers Say: module not present on this ASIN (not all products have AI summary)');
  if (!kwFound) results.suggestions.push('Review Keywords: module not present on this ASIN');
  if (!rdFound) results.suggestions.push('Rating Distribution: histogram not found');
  if (!rvFound) results.suggestions.push('Top Reviews: no review cards found');

  // DOM dump for debugging — include text content previews
  if (results.summary.present < 4) {
    var reviewArea = document.querySelector('#customerReviews, #reviewsMedley, [data-hook="reviews-medley"]') || document.body;

    // Deep text dump: every element with id or data-hook, with its tag + text preview
    var elements = [];
    var all = reviewArea.querySelectorAll('[id], [data-hook], h1, h2, h3, h4, [class*="title"], [class*="heading"], [class*="summary"]');
    all.forEach(function(el) {
      var text = el.textContent.trim().substring(0, 80).replace(/\s+/g, ' ');
      if (text.length < 3) return;
      var id = el.id ? '#' + el.id : '';
      var hook = el.dataset && el.dataset.hook ? '[data-hook="' + el.dataset.hook + '"]' : '';
      var tag = el.tagName.toLowerCase();
      var cls = el.className && typeof el.className === 'string' ? '.' + el.className.split(/\s+/).slice(0, 3).join('.') : '';
      elements.push(tag + id + hook + cls + ' → ' + text);
    });
    results._text_dump = elements.slice(0, 50);
  }

  return results;
}

// ─── Scroll Helper ──────────────────────────────────────────────────

async function handleScrollForResults() {
  const before = document.querySelectorAll('[data-component-type="s-search-result"]').length;

  // Scroll to bottom in steps to trigger lazy loading
  const scrollStep = window.innerHeight * 0.8;
  const maxScrolls = 8;
  for (let i = 0; i < maxScrolls; i++) {
    window.scrollBy(0, scrollStep);
    await sleep(600);
  }

  // Scroll back to top
  window.scrollTo(0, 0);
  await sleep(300);

  const after = document.querySelectorAll('[data-component-type="s-search-result"]').length;
  return after;
}

// ─── Review Page Pagination ─────────────────────────────────────────

function getNextReviewPageUrl() {
  const sel = firstMatch(
    '.a-pagination .a-last a',
    '.a-last a:not(.a-disabled)',
    'li.a-last a'
  );
  if (sel) {
    const href = sel.getAttribute('href');
    if (href) return href.startsWith('http') ? href : `https://www.amazon.com${href}`;
  }
  return null;
}

// ─── Block / CAPTCHA Detection ────────────────────────────────────

function detectBlock() {
  const url = window.location.href;
  const title = document.title || '';
  const bodyText = (document.body?.textContent || '').substring(0, 2000);

  // CAPTCHA page
  if (/Robot Check|Type the characters|enter the characters| captcha/i.test(bodyText)) {
    return {
      blocked: true,
      type: 'captcha',
      message: 'Amazon CAPTCHA detected. Try again later or reduce request frequency.',
    };
  }

  // 404 / Not Found
  if (/sorry, we couldn't find|not found|page not found|404/i.test(bodyText) ||
      /404|notfound/i.test(url)) {
    return {
      blocked: true,
      type: 'not_found',
      message: 'Page not found. The ASIN may be unavailable.',
    };
  }

  // Dog page (Amazon's "Sorry" page)
  if (document.querySelector('#s-dog-pic, .a-spacing-top-large img[src*="404"]')) {
    return {
      blocked: true,
      type: 'dog_page',
      message: 'Amazon "sorry" page. The listing may have been removed.',
    };
  }

  // Rate limiting
  if (/too many requests|rate limit/i.test(bodyText)) {
    return {
      blocked: true,
      type: 'rate_limit',
      message: 'Rate limited by Amazon. Wait and try again.',
    };
  }

  // Access denied
  if (/access denied|accessdenied/i.test(bodyText) || title.includes('Access Denied')) {
    return {
      blocked: true,
      type: 'access_denied',
      message: 'Access denied. The page may require login or be geo-restricted.',
    };
  }

  return { blocked: false, type: 'ok', message: '' };
}

// ─── Scroll Helpers for Screenshots ──────────────────────────────

function scrollToSection(selector) {
  const el = document.querySelector(selector);
  if (el) {
    el.scrollIntoView({ behavior: 'instant', block: 'start' });
  } else {
    // Fallback: scroll to ~60% of page where A+ usually lives
    window.scrollTo({ top: document.body.scrollHeight * 0.55, behavior: 'instant' });
  }
}

// ─── Mini Utilities ─────────────────────────────────────────────────

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// ═══ Review Lite Diagnostic — trigger from page F12 Console ═══
// Usage: just paste the 3 lines shown in the popup hint
document.addEventListener('__diagnoseReviewLite', () => {
  const result = diagnoseReviewLite();
  console.log('═══════════════════════════════════════');
  console.log('  Review Lite Selector Diagnostic');
  console.log('═══════════════════════════════════════');
  console.log('ASIN:', result.asin);
  console.log('Present:', result.summary.present, '/', result.summary.total);
  console.log('Missing:', result.summary.missing);
  for (const [key, check] of Object.entries(result.checks)) {
    console.log(check.found ? '✅' : '❌', key);
    if (check.found) console.log('   →', check.text_sample.substring(0, 100));
  }
  if (result.suggestions.length > 0) {
    console.log('💡', result.suggestions.join(' | '));
  }
});

/**
 * DOM dump: lists all IDs, data-hooks, and class prefixes in the review area.
 * Helps identify new selectors when Amazon changes their DOM.
 */
document.addEventListener('__dumpReviewDOM', () => {
  // Scroll to review area first
  scrollToReviewSection();
  setTimeout(() => {
    const reviewArea = document.querySelector('#customerReviews, #reviewsMedley, [data-hook="reviews-medley"]') || document.body;
    const ids = [];
    const dataHooks = [];
    const classes = new Set();

    const all = reviewArea.querySelectorAll('[id], [data-hook], [class]');
    all.forEach((el) => {
      if (el.id && el.id.length > 3) ids.push(el.id);
      if (el.dataset?.hook) dataHooks.push(el.dataset.hook);
      if (el.className && typeof el.className === 'string') {
        el.className.split(/\s+/).filter(function(c) { return c.length > 4 && !c.startsWith('a-'); }).forEach(function(c) { classes.add(c); });
      }
    });

    console.log('═══════════════════════════════════════');
    console.log('  Review Area DOM Dump');
    console.log('═══════════════════════════════════════');
    console.log('IDs:', [...new Set(ids)].slice(0, 40));
    console.log('data-hooks:', [...new Set(dataHooks)].slice(0, 40));
    console.log('Classes (non-a-prefixed):', [...classes].slice(0, 40));

    // Also try to find review-related elements by text content hint
    const headings = reviewArea.querySelectorAll('h1, h2, h3, h4, [class*="title"], [class*="heading"]');
    console.log('Headings in review area:');
    headings.forEach((h) => {
      const text = h.textContent.trim().substring(0, 80);
      if (text.length > 2 && /review|customer|rating|stars?/i.test(text)) console.log('  →', text);
    });
    console.log('');
  }, 1000);
});

// Trigger via extension popup "🔍 Diagnose Review" button — no console needed

// Signal ready on load
console.log('[Amazon Scraper] Content script loaded on:', window.location.href);

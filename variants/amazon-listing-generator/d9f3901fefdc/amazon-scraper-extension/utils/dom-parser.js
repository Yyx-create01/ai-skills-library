/**
 * Amazon DOM Parser Utilities
 *
 * Contains all CSS selectors and extraction logic for:
 *   Layer 1  — Search Results Page
 *   Layer 2  — Product Detail Page
 *   Layer 2.5 — Review Lite (on-page review data)
 *
 * Amazon frequently A/B tests their DOM. All selectors use fallback chains.
 */

// ─── Generic Helpers ───────────────────────────────────────────────

function safeText(el, selector) {
  const found = el ? el.querySelector(selector) : null;
  return found ? found.textContent.trim() : '';
}

function safeAttr(el, selector, attr) {
  const found = el ? el.querySelector(selector) : null;
  return found ? (found.getAttribute(attr) || '').trim() : '';
}

function safeTextAll(el, selector) {
  const found = el ? el.querySelectorAll(selector) : null;
  return found ? Array.from(found).map(n => n.textContent.trim()).filter(Boolean) : [];
}

function firstMatch(...selectors) {
  for (const sel of selectors) {
    try {
      const el = document.querySelector(sel);
      if (el) return el;
    } catch (e) {
      // Invalid selector (e.g. :contains) → skip
      console.debug('[dom-parser] Skipping invalid selector:', sel);
    }
  }
  return null;
}

function textFromSelectors(doc, selectors) {
  for (const sel of selectors) {
    try {
      const el = doc.querySelector(sel);
      if (el && el.textContent.trim()) return el.textContent.trim();
    } catch (e) {
      console.debug('[dom-parser] Skipping invalid selector:', sel);
    }
  }
  return '';
}

// ─── Layer 1: Search Results Page ──────────────────────────────────

/**
 * Extract all product cards from an Amazon search results page.
 * Returns an array of raw card objects with extracted fields.
 */
function extractSearchResults() {
  const results = [];

  // Multiple possible selectors for search result cards
  const cardSelectors = [
    '[data-component-type="s-search-result"]',
    'div.s-result-item[data-asin]',
    '.s-result-item[data-asin]',
    'div[data-asin]:not([data-asin=""])',
  ];

  let cards = [];
  for (const sel of cardSelectors) {
    cards = document.querySelectorAll(sel);
    if (cards.length > 0) break;
  }

  cards.forEach((card, index) => {
    const asin = card.getAttribute('data-asin');
    // Skip rows without a valid ASIN (e.g., "Shop by category" interstitials)
    if (!asin || asin.length < 10 || asin === 'null') return;

    const result = {
      rank: index + 1,
      asin: asin,
      sponsored: isSponsored(card),
      title: extractSearchTitle(card),
      image_url: extractSearchImage(card),
      price: extractSearchPrice(card),
      original_price: extractSearchOriginalPrice(card),
      rating: extractSearchRating(card),
      review_count: extractSearchReviewCount(card),
      coupon: extractSearchCoupon(card),
      prime: hasPrime(card),
      category_hint: extractSearchCategoryHint(card),
      delivery_info: extractSearchDelivery(card),
      badge: extractSearchBadge(card),
      best_seller: hasBestSeller(card),
      amazon_choice: hasAmazonChoice(card),
    };

    results.push(result);
  });

  return results;
}

function isSponsored(card) {
  const sponsoredSel = [
    '.s-label-popover-default .a-text-lowercase',
    '.puis-sponsored-label-text',
    '.s-sponsored-label-text',
    '[data-component-type="sp-sponsored-result"]',
    '.a-row .a-color-secondary',
  ];
  for (const sel of sponsoredSel) {
    const el = card.querySelector(sel);
    if (el && /sponsor/i.test(el.textContent)) return true;
  }
  // Fallback: check if card itself is a sponsored result component
  const parentSponsored = card.closest('[data-component-type="sp-sponsored-result"]');
  if (parentSponsored) return true;
  // Check for Sponsored label span
  const spans = card.querySelectorAll('span');
  for (const span of spans) {
    if (span.textContent.trim().toLowerCase() === 'sponsored') return true;
  }
  return false;
}

function extractSearchTitle(card) {
  const selectors = [
    'h2 a span',
    'h2 .a-link-normal span',
    '.a-size-medium.a-color-base.a-text-normal',
    '.a-size-base-plus.a-color-base.a-text-normal',
    'h2 .a-text-normal',
    '.s-title-instructions-style',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) {
      const text = el.textContent.trim();
      if (text.length > 5) return text;
    }
  }
  // Last resort: any h2
  const h2 = card.querySelector('h2');
  return h2 ? h2.textContent.trim() : '';
}

function extractSearchImage(card) {
  const selectors = [
    '.s-image',
    'img.s-image',
    '.a-dynamic-image',
    'img[data-image-latency="s-product-image"]',
  ];
  for (const sel of selectors) {
    const img = card.querySelector(sel);
    if (img) {
      return img.getAttribute('src') || img.getAttribute('data-src') || '';
    }
  }
  return '';
}

function extractSearchPrice(card) {
  const selectors = [
    '.a-price .a-offscreen',
    '.a-price[data-a-price] .a-offscreen',
    '.a-price-amount',
    '.a-color-base .a-price .a-offscreen',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) {
      const text = el.textContent.trim();
      // Some offscreen elements store "$12.99"
      if (text.match(/^\$?\d/)) return text.replace(/^\$/, '');
    }
  }
  // Try the whole price block
  const priceBlock = card.querySelector('.a-price');
  if (priceBlock) {
    const whole = priceBlock.querySelector('.a-price-whole');
    const fraction = priceBlock.querySelector('.a-price-fraction');
    if (whole && fraction) {
      return `${whole.textContent.trim()}.${fraction.textContent.trim()}`;
    }
    if (whole) return whole.textContent.trim();
  }
  return '';
}

function extractSearchOriginalPrice(card) {
  const selectors = [
    '.a-price[data-a-strike="true"] .a-offscreen',
    '.a-text-price .a-offscreen',
    'span.a-text-price .a-offscreen',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) return el.textContent.trim().replace(/^\$/, '');
  }
  return '';
}

function extractSearchRating(card) {
  const selectors = [
    '.a-icon-star-small .a-icon-alt',
    '.a-icon-star .a-icon-alt',
    '.a-icon-alt',
    'i[data-cy="reviews-ratings-slot"] .a-icon-alt',
    '.a-icon-row .a-icon-alt',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) {
      const match = el.textContent.match(/(\d+\.?\d*)/);
      if (match) return parseFloat(match[1]);
    }
  }
  // aria-label on the star icon
  const starIcon = card.querySelector('[class*="a-icon-star"]');
  if (starIcon) {
    const label = starIcon.getAttribute('aria-label');
    if (label) {
      const match = label.match(/(\d+\.?\d*)/);
      if (match) return parseFloat(match[1]);
    }
  }
  return null;
}

function extractSearchReviewCount(card) {
  const selectors = [
    '.a-size-base.s-underline-text',
    '.a-link-normal .a-size-base',
    'span.a-size-base.a-link-normal',
    '[data-cy="reviews-block"] .a-size-base',
    '.a-spacing-top-micro .a-size-base',
    '.s-csa-instrumented-wrapper .a-size-base',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) {
      const text = el.textContent.trim();
      // Extract the number: "3,456" → 3456
      const cleaned = text.replace(/,/g, '');
      const match = cleaned.match(/(\d+)/);
      if (match && parseInt(match[1]) > 0) return parseInt(match[1]);
    }
  }
  return 0;
}

function extractSearchCoupon(card) {
  const selectors = [
    '.s-coupon-highlight-color',
    '.s-coupon-unclipped',
    '.s-highlighted-coupon',
    '[class*="coupon"] .a-color-base',
    '.a-badge-text',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) {
      const text = el.textContent.trim();
      if (text && (text.includes('%') || text.includes('$') || text.includes('off'))) {
        return text;
      }
    }
  }
  return '';
}

function hasPrime(card) {
  const selectors = [
    '.a-icon-prime',
    'i.a-icon-prime',
    '.s-prime',
    '[class*="prime-icon"]',
    '.s-align-children-center .a-icon-prime',
  ];
  for (const sel of selectors) {
    if (card.querySelector(sel)) return true;
  }
  return false;
}

function extractSearchCategoryHint(card) {
  // Amazon sometimes shows breadcrumb/category hints on search cards
  const selectors = [
    '.a-color-secondary .a-size-base',
    '.s-product-category',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) return el.textContent.trim();
  }
  return '';
}

function extractSearchDelivery(card) {
  const selectors = [
    '[data-cy="delivery-recipe"] .a-color-base',
    '.a-text-normal.a-color-base:not(:empty)',
  ];
  for (const sel of selectors) {
    const els = card.querySelectorAll(sel);
    for (const el of els) {
      const text = el.textContent.trim();
      if (/free|delivery|ship|prime/i.test(text)) return text;
    }
  }
  // Fallback: look for delivery mention in any aria-label
  const allEls = card.querySelectorAll('[aria-label]');
  for (const el of allEls) {
    const label = el.getAttribute('aria-label');
    if (label && /free.*delivery|prime.*delivery/i.test(label)) {
      return label;
    }
  }
  return '';
}

function extractSearchBadge(card) {
  const selectors = [
    '.a-badge .a-badge-label',
    '.a-badge-text',
    '.s-badge',
  ];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el) return el.textContent.trim();
  }
  return '';
}

function hasBestSeller(card) {
  const selectors = ['.a-badge-supplementary', '.a-badge[data-badge-type="bestseller"]'];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el && /best.?seller/i.test(el.textContent)) return true;
  }
  return false;
}

function hasAmazonChoice(card) {
  const selectors = ['.ac-badge', '.a-badge-label', '[data-a-badge-type="ac"]'];
  for (const sel of selectors) {
    const el = card.querySelector(sel);
    if (el && /amazon.?choice|overall.?pick/i.test(el.textContent)) return true;
  }
  return false;
}

// ─── Layer 2: Product Detail Page ──────────────────────────────────

/**
 * Extract structured data from an Amazon product detail page (dp).
 */
function extractDetailPage() {
  const asin = extractDetailASIN();
  const aplusText = extractAPlusText();
  const aplusStructured = extractAPlusStructured();

  return {
    asin: asin,
    title: extractDetailTitle(),
    bullets: extractDetailBullets(),
    product_details: extractProductDetails(),
    technical_details: extractTechnicalDetails(),
    aplus_text: String(aplusText),
    aplus_html: aplusStructured.clean,
    aplus_html_raw: aplusStructured.raw,
    aplus_extraction_notes: aplusStructured.extraction_notes,
    aplus_noise_removed: (aplusText._noiseRemoved || 0),
    aplus_extraction_status: (aplusText._extractionStatus || 'empty'),
    aplus_raw_block_count: (aplusText._rawBlockCount || 0),
    aplus_clean_block_count: (aplusText._cleanBlockCount || 0),
    variations: extractVariations(),
    bsr: extractBSR(),
    category: extractCategory(),
    price: extractDetailPrice(),
    original_price: extractDetailOriginalPrice(),
    coupon: extractDetailCoupon(),
    availability: extractAvailability(),
    pack_quantity: extractPackQuantity(),
    material: extractFieldFromDetails('Material'),
    size: extractFieldFromDetails('Size'),
    color: extractFieldFromDetails('Color'),
    item_weight: extractFieldFromDetails('Item Weight'),
    dimensions: extractFieldFromDetails('Product Dimensions'),
    brand: extractDetailBrand(),
    manufacturer: extractFieldFromDetails('Manufacturer'),
    model_number: extractFieldFromDetails('Item model number'),
    date_first_available: extractFieldFromDetails('Date First Available'),
    country_of_origin: extractFieldFromDetails('Country of Origin'),
    image_urls: extractDetailImages(),
    image_count: extractDetailImageCount(),
    rating: extractDetailRating(),
    review_count: extractDetailReviewCount(),
    answered_questions: extractAnsweredQuestionsCount(),
  };
}

function extractDetailASIN() {
  // From URL
  const urlMatch = window.location.href.match(/\/dp\/([A-Z0-9]{10})/);
  if (urlMatch) return urlMatch[1];

  // From DOM
  const selectors = [
    'input[name="ASIN"]',
    '[data-asin]',
    '#ASIN',
    'input[value][name="asin"]',
  ];
  for (const sel of selectors) {
    const el = document.querySelector(sel);
    const val = el ? (el.value || el.getAttribute('data-asin')) : '';
    if (val && val.length >= 10) return val;
  }
  return '';
}

function extractDetailTitle() {
  return textFromSelectors(document, [
    '#productTitle',
    '#title',
    '.product-title-word-break',
    'h1[data-automation-id="title"]',
    '#title_feature_div h1',
  ]);
}

function extractDetailBullets() {
  const bullets = [];

  // Wide net — try all known bullet containers, then firstMatch dedup
  const containerSelectors = [
    // Current Amazon patterns (2024-2026)
    '#feature-bullets',
    '#feature-bullets ul',
    '#featurebullets_feature_div',
    '#featurebullets_feature_div ul',
    '[data-feature-name="featureBullets"]',
    '[data-hook="about-this-product"]',
    // Older patterns
    '.a-unordered-list.a-vertical.a-spacing-mini',
    '#productOverview_feature_div',
    '#productOverview_feature_div ul',
    // Generic: search for UL inside any feature div
    '[id*="feature"] ul.a-unordered-list',
    '[id*="feature"] ul',
    // About this item section
    '[data-hook="product-detail-bullets"]',
    // Mobile / adaptive layouts
    '#feature-bullets-mobile',
  ];

  let container = null;
  for (const sel of containerSelectors) {
    try {
      container = document.querySelector(sel);
      if (container) break;
    } catch (e) { /* skip invalid */ }
  }

  if (container) {
    // Try LI elements first
    const items = container.querySelectorAll('li:not(.aok-hidden)');
    items.forEach(li => {
      // Skip hidden spans inside
      const clone = li.cloneNode(true);
      clone.querySelectorAll('.aok-hidden, [style*="display:none"], [style*="display: none"]')
        .forEach(el => el.remove());
      const text = clone.textContent.trim();
      if (text && text.length > 3) bullets.push(text);
    });

    // If no LIs found, try spans with a-list-item or similar
    if (bullets.length === 0) {
      const spans = container.querySelectorAll('[class*="a-list-item"], .a-spacing-small');
      spans.forEach(s => {
        const text = s.textContent.trim();
        if (text && text.length > 3 && !bullets.includes(text)) bullets.push(text);
      });
    }
  }

  // Fallback 2: Try the "About this item" section explicitly
  if (bullets.length === 0) {
    const aboutContainers = [
      '#productOverview_feature_div',
      '#productOverview_feature_div .a-spacing-small',
      '#productOverview_feature_div .a-row',
      '[data-hook="product-detail-bullets"] li',
    ];
    for (const sel of aboutContainers) {
      try {
        const els = document.querySelectorAll(sel);
        els.forEach(el => {
          const text = el.textContent.trim();
          if (text && text.length > 3) bullets.push(text);
        });
        if (bullets.length > 0) break;
      } catch (e) { /* skip */ }
    }
  }

  // Fallback 3: Search entire page for typical bullet-like list items
  if (bullets.length === 0) {
    const allFeatureDivs = document.querySelectorAll('[id*="feature"]');
    for (const div of allFeatureDivs) {
      const lis = div.querySelectorAll('li:not(.aok-hidden)');
      lis.forEach(li => {
        const text = li.textContent.trim();
        if (text && text.length > 5 && text.length < 500) bullets.push(text);
      });
      if (bullets.length >= 3) break; // Found enough
    }
  }

  return bullets;
}

function extractProductDetails() {
  const details = {};
  // Primary: the "Product Details" section table
  const containers = [
    '#productDetails_detailBullets_sections1',
    '#productDetails_techSpec_section_1',
    '#productDetails_techSpec_section_2',
    '#detailBullets_feature_div',
    '#detailBulletsWrapper_feature_div',
    '#prodDetails',
    '.pdTab table',
    '#productDetails_db_sections',
    '#productDetails_feature_div',
  ];

  for (const containerId of containers) {
    const container = document.querySelector(containerId);
    if (!container) continue;

    // Table rows (th = key, td = value)
    const rows = container.querySelectorAll('tr');
    rows.forEach(row => {
      const th = row.querySelector('th');
      const td = row.querySelector('td');
      if (th && td) {
        const key = th.textContent.trim().replace(/\s+/g, ' ').replace(/[^\w\s/-]/g, '').trim();
        const value = td.textContent.trim().replace(/\s+/g, ' ').trim();
        if (key && value && key.length < 60) {
          details[key] = value;
        }
      }
    });

    if (Object.keys(details).length > 0) break;
  }

  // Fallback: bullet-style divs
  if (Object.keys(details).length === 0) {
    const bulletContainers = document.querySelectorAll('#detailBullets_feature_div li');
    bulletContainers.forEach(li => {
      const spans = li.querySelectorAll('span');
      if (spans.length >= 2) {
        const key = spans[0].textContent.trim().replace(/[\n\r\t:]+$/, '').trim();
        const value = spans[1].textContent.trim();
        if (key && value && key.length < 60) {
          details[key] = value;
        }
      }
    });
  }

  return details;
}

function extractTechnicalDetails() {
  const tech = {};
  const container = firstMatch(
    '#productDetails_techSpec_section_1',
    '#technicalSpecifications_feature_div',
    '.tech-specs',
    '#tech-specs'
  );
  if (container) {
    const rows = container.querySelectorAll('tr');
    rows.forEach(row => {
      const cells = row.querySelectorAll('td, th');
      if (cells.length >= 2) {
        const key = cells[0].textContent.trim().replace(/\s+/g, ' ').trim();
        const value = cells[1].textContent.trim().replace(/\s+/g, ' ').trim();
        if (key && value && key.length < 60) {
          tech[key] = value;
        }
      }
    });
  }
  return tech;
}

function extractAPlusText() {
  const container = firstMatch(
    '#aplus_feature_div',
    '#aplus',
    '#aplusBrandStory_feature_div',
    '.aplus-v2',
    '[cel_widget_id=\"aplus\"]',
    '.premium-aplus-module-2'
  );
  if (!container) return '';

  const clone = container.cloneNode(true);
  let noiseRemoved = 0;

  // ── Layer 1: Remove non-content elements ──
  const removeSelectors = [
    'style', 'script', 'link', 'noscript', 'svg', 'canvas',
    'iframe', 'video', 'audio', 'source', 'track',
    'input', 'button', 'select', 'textarea',
    '[style*="display:none"]', '[style*="display: none"]',
    '[aria-hidden="true"]', '.aok-hidden', '.hidden',
  ];
  for (const sel of removeSelectors) {
    try {
      const els = clone.querySelectorAll(sel);
      noiseRemoved += els.length;
      els.forEach(el => el.remove());
    } catch (e) { /* invalid selector — skip */ }
  }

  // ── Layer 2: Extract text from structured A+ modules ──
  const modules = clone.querySelectorAll(
    // 2026 confirmed: aplus-module + apm-brand-story-* cards
    '.aplus-module',
    '[class*="apm-brand-story-card"]',
    '[class*="aplus-content-wrapper"]',
    '.aplus-module-wrapper',
    // Premium aplus (for products that have it)
    '[class*="premium-aplus-module"]',
    // Fallback
    '.aplus-v2 .a-section',
    '[data-cel-widget*="aplus"]'
  );
  const rawBlocks = [];

  if (modules.length > 0) {
    modules.forEach(mod => {
      const headings = mod.querySelectorAll('h1, h2, h3, h4, h5, h6, .aplus-h1, .aplus-h2, .aplus-h3');
      headings.forEach(h => {
        const text = h.textContent.trim();
        if (text && text.length > 2) rawBlocks.push(text);
      });

      const paragraphs = mod.querySelectorAll('p, [class*=\"apm-brand-story-text\"], [class*=\"aplus-module-2-description\"], [class*=\"aplus-module-2-topic\"], .aplus-p, .aplus-paragraph, .a-spacing-base, .premium-intro-background');
      paragraphs.forEach(p => {
        const text = p.textContent.trim();
        if (text && text.length > 4) rawBlocks.push(text);
      });

      const listItems = mod.querySelectorAll('li:not(.aok-hidden), .aplus-list-item');
      listItems.forEach(li => {
        const text = li.textContent.trim();
        if (text && text.length > 4) rawBlocks.push(text);
      });
    });
  }

  // ── Layer 3: Fallback — textContent of entire cleaned container ──
  if (rawBlocks.length === 0) {
    const fullText = clone.textContent.replace(/\s+/g, ' ').trim();
    if (fullText.length > 20) {
      // Split on sentence boundaries to get blocks
      const sentences = fullText.split(/(?<=[.!?])\s+/);
      for (const s of sentences) {
        const trimmed = s.trim();
        if (trimmed.length > 5) rawBlocks.push(trimmed);
      }
    }
  }

  // ── Layer 4: CSS noise filtering ────────────────────────────────
  const cssNoisePatterns = [
    // CSS property lines
    /^\s*(display|font-size|font-weight|font-family|margin|padding|color|background|border|width|height|position|top|left|right|bottom|z-index|overflow|opacity|transform|transition|animation|box-shadow|text-align|line-height|letter-spacing|white-space|flex|grid|gap)\s*:\s*[^;]+;?\s*$/i,
    // CSS at-rules
    /^\s*@(media|import|keyframes|supports|font-face|charset)\b/i,
    // CSS class/selector lines
    /^\s*\.[a-zA-Z0-9_-]+\s*\{?/,
    /^\s*#?[a-zA-Z]+\s*\{/,
    // CSS value-only lines
    /^\s*[0-9.]+(px|em|rem|%|vh|vw|pt|cm|mm)\s*!?(important)?\s*;?\s*$/i,
    // Purely structural (no semantic content)
    /^\s*[{}();]\s*$/,
    // Empty braces
    /^\s*\{[^}]*\}\s*$/,
  ];

  const blocks = [];
  let cssFiltered = 0;

  for (const raw of rawBlocks) {
    let isNoise = false;

    // Check against CSS noise patterns
    for (const pattern of cssNoisePatterns) {
      if (pattern.test(raw)) {
        isNoise = true;
        break;
      }
    }

    // Additional heuristic checks
    if (!isNoise) {
      const lowerRaw = raw.toLowerCase();

      // Lines dominated by CSS-like tokens
      const cssTokenCount = (lowerRaw.match(/[.:;{}#@]|px|em|rem|vh|vw|\d+%/g) || []).length;
      const wordCount = (raw.match(/[a-zA-Z]{3,}/g) || []).length;
      if (cssTokenCount > wordCount + 2 && wordCount < 4) {
        isNoise = true;
      }

      // Lines that are just a CSS selector
      if (/^[a-zA-Z0-9_.\-#\s>+~[\]]+$/.test(raw) && !/\s{2,}/.test(raw) && wordCount < 5) {
        isNoise = true;
      }

      // Lines containing inline style fragments
      if (/\bstyle\s*=\s*["'][^"']+["']/i.test(raw)) {
        isNoise = true;
      }

      // Pure number or measurement
      if (/^\s*\d+(\.\d+)?\s*(px|em|rem|%)?\s*$/.test(raw)) {
        isNoise = true;
      }
    }

    if (isNoise) {
      cssFiltered++;
    } else {
      // Clean and normalize
      let cleaned = raw.replace(/\s+/g, ' ').trim();
      // Remove leftover HTML entities
      cleaned = cleaned.replace(/&[a-z]+;/gi, '');
      // Remove stray CSS fragments within text
      cleaned = cleaned.replace(/\b[a-z-]+:\s*[^;]+;/gi, '');
      if (cleaned.length > 5) {
        blocks.push(cleaned);
      }
    }
  }

  noiseRemoved += cssFiltered;

  // ── Layer 5: Deduplicate near-identical blocks ──
  const deduped = [];
  const seen = new Set();
  for (const block of blocks) {
    const normalized = block.toLowerCase().replace(/[^a-z0-9]/g, '');
    if (normalized.length < 4) continue;
    let isDup = false;
    for (const key of seen) {
      if (key.includes(normalized) || normalized.includes(key)) {
        isDup = true;
        noiseRemoved++;
        break;
      }
    }
    if (!isDup) {
      seen.add(normalized);
      deduped.push(block);
    }
  }

  // ── Store stats for downstream use ──
  const result = deduped.join('\n\n');
  const extractionStatus = result.length > 0 ? 'success' : (rawBlocks.length > 0 ? 'partial' : 'empty');

  // Attach metadata as non-enumerable or hidden properties
  // (safe — doesn't break existing string-based callers)
  result._noiseRemoved = noiseRemoved;
  result._extractionStatus = extractionStatus;
  result._rawBlockCount = rawBlocks.length;
  result._cleanBlockCount = deduped.length;

  return result;
}

/**
 * A+ HTML — structured extraction with three layers:
 *   raw:   preserved HTML for debug/regression (all tags, all styles)
 *   clean: structural HTML for Phase 4 analysis (no script/style, safe attrs)
 */
function extractAPlusStructured() {
  const container = firstMatch(
    '#aplus_feature_div',
    '#aplus',
    '#aplusBrandStory_feature_div',
    '.aplus-v2',
    '[cel_widget_id=\"aplus\"]'
  );
  if (!container) return { raw: '', clean: '', extraction_notes: ['A+ container not found'] };

  const notes = [];

  // ── Raw snapshot ──
  const rawClone = container.cloneNode(true);
  rawClone.querySelectorAll('[style*="display:none"], [style*="display: none"], .aok-hidden, [aria-hidden="true"]').forEach(el => el.remove());
  const raw = rawClone.innerHTML.trim();
  notes.push('raw: hidden elements removed, all style/script/svg preserved for debug');

  // ── Clean HTML for analysis ──
  const cleanClone = container.cloneNode(true);
  // Remove non-content elements
  cleanClone.querySelectorAll(
    'style, script, noscript, svg, canvas, iframe, video, audio, ' +
    'input, button, select, textarea, ' +
    '[style*="display:none"], [style*="display: none"], .aok-hidden, ' +
    '[aria-hidden="true"]'
  ).forEach(el => el.remove());
  notes.push('clean: style/script/svg/iframe/hidden removed');

  let clean = cleanClone.innerHTML.trim();

  // Strip dangerous inline styles but keep structural ones (width, display for layout)
  clean = clean.replace(
    /\s*style\s*=\s*["'][^"']*["']/gi,
    function(match) {
      // Keep only layout-safe properties
      var kept = match.match(/(width|height|display|flex|grid|gap|text-align)\s*:[^;"]+/gi);
      if (kept && kept.length > 0) {
        return ' style="' + kept.join('; ') + '"';
      }
      return ''; // strip entirely
    }
  );

  // Remove on* event handlers
  clean = clean.replace(/\s*on\w+\s*=\s*["'][^"']*["']/gi, '');

  notes.push('clean: inline styles stripped; only width/height/display/flex/gap/text-align preserved');

  return { raw, clean, extraction_notes: notes };
}

/** Diagnostic: dump all class prefixes found in A+ modules */
function diagnoseAPlus() {
  var container = firstMatch('#aplus_feature_div, #aplus, #aplusBrandStory_feature_div, .aplus-v2');
  if (!container) return { found: false, classes: [], headings: [] };
  var classes = new Set();
  var headings = [];
  var all = container.querySelectorAll('[class]');
  all.forEach(function(el) {
    if (el.className && typeof el.className === 'string') {
      el.className.split(/\s+/).forEach(function(c) { if (c.length > 5 && !c.startsWith('a-')) classes.add(c); });
    }
    if (/^H[1-4]$/.test(el.tagName)) headings.push(el.textContent.trim().substring(0, 60));
  });
  return { found: true, classes: Array.from(classes).sort().slice(0, 50), headings: headings.slice(0, 10) };
}

/** Legacy: returns clean HTML only (backward compat) */
function extractAPlusHTML() {
  return extractAPlusStructured().clean;
}

function extractVariations() {
  const variations = [];
  const container = firstMatch(
    '#variation_size_name',
    '#variation_color_name',
    '#twister_feature_div',
    '.twister-plus'
  );
  if (!container) return variations;

  // Look for variation swatches/buttons
  const swatches = container.querySelectorAll('li[data-asin], .swatchAvailable, [data-defaultasin], .a-declarative li');
  swatches.forEach(sw => {
    const asin = sw.getAttribute('data-asin') || sw.getAttribute('data-defaultasin') || '';
    const title = sw.getAttribute('title') || sw.textContent.trim() || '';
    if (asin && asin.length >= 10) {
      variations.push({
        asin: asin,
        label: title.substring(0, 100),
        available: !sw.classList.contains('swatchUnavailable') && !sw.classList.contains('a-declarative'),
      });
    }
  });

  // Also check dimension-based variations
  const dimSwatches = container.querySelectorAll('li[data-csa-c-item-id]');
  dimSwatches.forEach(sw => {
    const id = sw.getAttribute('data-csa-c-item-id') || '';
    if (id.includes('asin')) {
      const match = id.match(/asin[=:]([A-Z0-9]{10})/i);
      if (match) {
        const existing = variations.find(v => v.asin === match[1]);
        if (!existing) {
          variations.push({
            asin: match[1],
            label: sw.textContent.trim().substring(0, 100),
            available: !sw.classList.contains('swatchUnavailable'),
          });
        }
      }
    }
  });

  return variations;
}

function extractBSR() {
  // Try the dedicated SalesRank element first
  const salesRankEl = document.querySelector('#SalesRank');
  if (salesRankEl) {
    return parseBSR(salesRankEl.textContent.trim());
  }

  // Search product details tables / lists for "Best Sellers Rank" row
  const tableContainers = [
    '#productDetails_detailBullets_sections1',
    '#detailBullets_feature_div',
    '#productDetails_db_sections',
    '#prodDetails',
    '.pdTab table',
    '#productDetails_feature_div',
  ];

  for (const containerSel of tableContainers) {
    const container = document.querySelector(containerSel);
    if (!container) continue;

    // Check <tr> rows (th=key, td=value)
    const rows = container.querySelectorAll('tr');
    for (const row of rows) {
      const th = row.querySelector('th');
      if (th && /best sellers rank/i.test(th.textContent)) {
        const td = row.querySelector('td');
        if (td && td.textContent.trim()) {
          return parseBSR(td.textContent.trim());
        }
      }
    }

    // Check <li> items (bullet-style)
    const lis = container.querySelectorAll('li');
    for (const li of lis) {
      if (/best sellers rank/i.test(li.textContent)) {
        const text = li.textContent.replace(/^.*?Best Sellers Rank[:\s]*/i, '').trim();
        if (text) return parseBSR(text);
      }
    }
  }

  return null;
}

function parseBSR(text) {
  if (!text) return null;
  const ranks = [];
  // Pattern: #123 in Category, #456 in SubCategory
  const matches = text.matchAll(/#([\d,]+)\s*(?:in|en)\s*([^(]+?)(?:\(|$)/g);
  for (const match of matches) {
    ranks.push({
      rank: parseInt(match[1].replace(/,/g, '')),
      category: match[2].trim(),
    });
  }
  return ranks.length > 0 ? ranks : null;
}

function extractCategory() {
  // Breadcrumb
  const breadcrumb = document.querySelector('#wayfinding-breadcrumbs_feature_div');
  if (breadcrumb) {
    const items = breadcrumb.querySelectorAll('li:not(.a-breadcrumb-divider) a');
    return Array.from(items).map(a => a.textContent.trim()).filter(Boolean);
  }
  // Alternative
  const alt = document.querySelector('#dp-container');
  if (alt) {
    const bc = alt.querySelector('[class*="breadcrumb"] a');
    if (bc) return [bc.textContent.trim()];
  }
  return [];
}

function extractDetailPrice() {
  const priceBlock = firstMatch(
    '.a-price.a-text-price span.a-offscreen',
    '#price_inside_buybox',
    '.a-price .a-offscreen',
    '#corePrice_desktop .a-price .a-offscreen',
    '#corePrice_feature_div .a-price .a-offscreen',
    '.a-price[data-a-size="xl"] .a-offscreen'
  );

  if (priceBlock) return priceBlock.textContent.trim().replace(/^\$/, '');

  // Try whole+fraction approach
  const container = firstMatch('#corePrice_desktop', '#corePrice_feature_div', '.a-price');
  if (container) {
    const whole = container.querySelector('.a-price-whole');
    const fraction = container.querySelector('.a-price-fraction');
    const symbol = container.querySelector('.a-price-symbol');
    if (whole) {
      let price = whole.textContent.trim();
      if (fraction) price += '.' + fraction.textContent.trim();
      return price;
    }
  }

  return '';
}

function extractDetailOriginalPrice() {
  const el = firstMatch(
    '.a-text-price .a-offscreen',
    'span.a-text-price span.a-offscreen',
    '[data-a-strike="true"] .a-offscreen',
    '.basisPrice .a-price .a-offscreen'
  );
  return el ? el.textContent.trim().replace(/^\$/, '') : '';
}

function extractDetailCoupon() {
  const el = firstMatch(
    '.promoPriceBlockMessage',
    '#couponText',
    '[class*="coupon"]',
    '.a-badge-text'
  );
  if (el) {
    const text = el.textContent.trim();
    if (text && (text.includes('%') || text.includes('$') || text.includes('off') || text.includes('Save'))) {
      return text;
    }
  }
  return '';
}

function extractAvailability() {
  return textFromSelectors(document, [
    '#availability span',
    '#availability',
    '.a-size-medium.a-color-success',
    '#outOfStock',
    '#deliveryBlockMessage',
  ]);
}

function extractFieldFromDetails(fieldName) {
  const details = extractProductDetails();
  for (const [key, value] of Object.entries(details)) {
    if (key.toLowerCase().includes(fieldName.toLowerCase())) {
      return value;
    }
  }
  return '';
}

function extractPackQuantity() {
  const title = extractDetailTitle();
  // Check for patterns like "3 Pack", "3-Pack", "3 Count", "Pack of 3"
  const match = title.match(/(\d+)\s*[-]\s*(?:Pack|Count|Piece|Set|Pcs)/i)
    || title.match(/(?:Pack|Set)\s*of\s*(\d+)/i);
  if (match) return parseInt(match[1]);

  // Try product details
  const qty = extractFieldFromDetails('Number of Items') || extractFieldFromDetails('Package Quantity');
  if (qty) {
    const num = qty.match(/(\d+)/);
    if (num) return parseInt(num[1]);
  }
  return 1;
}

function extractDetailBrand() {
  // Brand is often shown near the title
  let brand = textFromSelectors(document, [
    '#bylineInfo',
    '#brandsRefinements',
    '.a-link-normal[href*="brand"]',
  ]);

  if (!brand) {
    // Search product details table rows for Brand row
    brand = extractFieldFromDetails('Brand');
  }

  // Clean up "Brand: XXX" or "Visit the XXX Store"
  brand = brand.replace(/^Brand:\s*/i, '').replace(/^Visit the\s+/i, '').replace(/\s+Store$/i, '').trim();
  return brand;
}

function extractDetailImages() {
  const images = [];
  const seen = new Set();

  function addImage(src) {
    if (!src) return;
    // Strip protocol for dedup (http vs https)
    const normalized = src.replace(/^https?:/, '');
    if (seen.has(normalized)) return;
    if (/^(data:|blob:|about:|javascript:)/i.test(src)) return;
    if (/no-image|placeholder|1x1|spacer|pixel|transparent\.gif|blank\.(gif|png)/i.test(src)) return;

    // Convert to hi-res
    let hires = src
      .replace(/\._US40_/, '._SL1500_')
      .replace(/\._US75_/, '._SL1500_')
      .replace(/\._SX38_SY50_/, '._SL1500_')
      .replace(/\._SY\d+_/, '._SL1500_')
      .replace(/\._SX\d+_/, '._SL1500_')
      .replace(/\._CR\d+,\d+,\d+,\d+_/, '._SL1500_')
      .replace(/\._[A-Z]{2}\d+_/, '._SL1500_');

    seen.add(normalized);
    images.push(hires);
  }

  // ── Strategy 1: altImages container (classic thumbnails) ──
  const altImagesContainer = document.querySelector('#altImages');
  if (altImagesContainer) {
    const imgs = altImagesContainer.querySelectorAll('img');
    imgs.forEach(img => {
      // Try src, data-src, data-old-hires in order
      addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
    });
  }

  // ── Strategy 2: imageBlock container ──
  if (images.length === 0) {
    const imageBlock = document.querySelector('#imageBlock, #imageBlock_feature_div, [data-hook="image-block"]');
    if (imageBlock) {
      const imgs = imageBlock.querySelectorAll('img');
      imgs.forEach(img => {
        addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
      });
    }
  }

  // ── Strategy 3: thumbnail strip (newer Amazon layout) ──
  if (images.length === 0) {
    const thumbContainers = [
      '.imageThumbnailStrip',
      '[class*="thumbnail"]',
      '[id*="thumbnail"]',
      '[data-hook="thumbnail-strip"]',
      'ul[class*="image"]',
      '[class*="alt-image"]',
      '[data-hook="product-image"]',
    ];
    for (const sel of thumbContainers) {
      try {
        const container = document.querySelector(sel);
        if (container) {
          const imgs = container.querySelectorAll('img');
          imgs.forEach(img => {
            addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
          });
          if (images.length > 0) break;
        }
      } catch (e) { /* skip */ }
    }
  }

  // ── Strategy 4: Main image fallback ──
  if (images.length === 0) {
    const mainImgSelectors = [
      '#landingImage',
      '#imgTagWrapperId img',
      '#main-image',
      '[data-hook="main-image"] img',
      '.main-image img',
      '#mainImg',
    ];
    for (const sel of mainImgSelectors) {
      try {
        const img = document.querySelector(sel);
        if (img) {
          addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
          break;
        }
      } catch (e) { /* skip */ }
    }
  }

  // ── Strategy 5: Broad sweep — ALL product images on page ──
  if (images.length === 0) {
    // Search for image elements near the product title
    const titleEl = document.querySelector('#productTitle, #title, ' +
      '[data-hook="product-title"], h1');
    if (titleEl) {
      const parentSection = titleEl.closest('#dp-container, ' +
        '#ppd, #centerCol, .product-detail-page');
      const scope = parentSection || document;
      const imgs = scope.querySelectorAll('#imageBlock img, ' +
        '[class*="product-image"] img, ' +
        '[class*="main-image"] img, ' +
        '.imgTagWrapper img, ' +
        '#main-image-container img');
      imgs.forEach(img => {
        addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
      });
    }
  }

  // ── Strategy 6: Scrape ALL img tags in the product area for anything
  //    that looks like a product image URL pattern ──
  if (images.length === 0) {
    const allImgs = document.querySelectorAll('img[src*="images-amazon"], ' +
      'img[src*="media-amazon"], ' +
      'img[src*="amazon.com/images/I/"], ' +
      'img[data-src*="amazon.com/images/I/"], ' +
      'img[data-old-hires*="amazon.com/images/I/"]');
    allImgs.forEach(img => {
      addImage(img.getAttribute('data-old-hires') || img.getAttribute('data-src') || img.getAttribute('src'));
    });
    // Deduplicate — keep only unique image IDs
    const uniqueByBase = new Map();
    const filtered = [];
    for (const url of images) {
      // Extract the image base ID: e.g. "71Js9os90VL" from the URL
      const match = url.match(/\/images\/I\/([A-Za-z0-9._%-]+)/);
      const base = match ? match[1].replace(/\._[A-Z]{2}\d+_/, '').replace(/\.[a-z]+$/i, '') : url;
      if (!uniqueByBase.has(base)) {
        uniqueByBase.set(base, true);
        filtered.push(url);
      }
    }
    return filtered;
  }

  return images;
}

function extractDetailImageCount() {
  const container = firstMatch('#altImages', '.imageThumbnailStrip');
  if (container) {
    const items = container.querySelectorAll('li.imageThumbnail, [class*="thumbnail"], .a-declarative[data-csa-c-type="image"]');
    return items.length || container.querySelectorAll('img').length;
  }
  return 0;
}

function extractDetailRating() {
  const el = firstMatch(
    '#acrPopover .a-icon-alt',
    '.a-icon-star .a-icon-alt',
    '#averageCustomerReviews .a-icon-alt',
    '[data-hook="rating-out-of-text"]',
    '.a-star-4-5 .a-icon-alt'
  );
  if (el) {
    const match = el.textContent.match(/(\d+\.?\d*)/);
    if (match) return parseFloat(match[1]);
  }
  return null;
}

function extractDetailReviewCount() {
  const el = firstMatch(
    '#acrCustomerReviewText',
    '#acrCustomerReviewLink .a-size-base',
    '[data-hook="total-review-count"]',
    '#customerReviews .a-size-base'
  );
  if (el) {
    const match = el.textContent.trim().replace(/,/g, '').match(/(\d+)/);
    if (match) return parseInt(match[1]);
  }
  return 0;
}

function extractAnsweredQuestionsCount() {
  const el = firstMatch('#askATFLink .a-size-base', '#ask-btf .a-size-base');
  if (el) {
    const match = el.textContent.match(/(\d+)/);
    if (match) return parseInt(match[1]);
  }
  return 0;
}

// ─── Layer 2.5: Review Lite ────────────────────────────────────────

/**
 * Extract review data visible on the product detail page (before clicking
 * into the full review page). We extract what's available in the review
 * carousel/summary section.
 */
function extractReviewLite() {
  return {
    asin: extractDetailASIN(),
    customers_say: extractCustomersSay(),
    review_keywords: extractReviewKeywords(),
    rating_distribution: extractRatingDistribution(),
    top_reviews: extractTopReviews(8),
    critical_reviews: extractCriticalReviews(3),
    review_summary: extractReviewSummary(),
  };
}

function extractCustomersSay() {
  // 2026 Amazon: "Customers say" uses aui-primitive h3 without data-hook
  var h3s = document.querySelectorAll('#reviewsMedley h3, [data-hook="reviews-medley"] h3, h3.aui-primitive');
  for (var i = 0; i < h3s.length; i++) {
    if (h3s[i].textContent.trim().toLowerCase().indexOf('customers say') >= 0) {
      var container = h3s[i].closest('div');
      if (container) {
        var text = container.textContent.trim();
        if (text.length > 30) return text;
      }
      var next = h3s[i].nextElementSibling;
      if (next) {
        var text = next.textContent.trim();
        if (text.length > 15) return text;
      }
    }
  }
  // Legacy fallbacks
  var legacy = ['[data-hook="cr-summarization-widget"] .a-expander-content', '#cr-summary-ai-text', '#cr-summary-ai', '.cr-summarization-widget'];
  for (var j = 0; j < legacy.length; j++) {
    try { var el = document.querySelector(legacy[j]); if (el) { var t = el.textContent.trim(); if (t && t.length > 15 && !/loading/i.test(t)) return t; } } catch(e) {}
  }
  return '';
}

function extractReviewKeywords() {
  // 2026 Amazon: review keywords use #rh_controls_aspect_N divs (no data-hook)
  var keywords = [];
  var aspects = document.querySelectorAll('[id^="rh_controls_aspect_"]');
  aspects.forEach(function(el) {
    var text = el.textContent.trim();
    if (text && text.length > 5) {
      // Extract the attribute name: "91 customers mention quality, 77 positive, 14 negative" -> "quality"
      var match = text.match(/customers mention\s+(.+?),?\s*\d+\s*positive/);
      if (match && match[1]) {
        keywords.push(match[1].trim());
      }
    }
  });
  // Legacy fallbacks
  if (keywords.length === 0) {
    var legacyContainers = [
      '[data-hook="genome-widget"]',
      '[data-hook="cr-summarization-attributes"]',
      '#cr-summarization-attributes-list',
      '.cr-summarization-attributes',
      '.cr-lighthouse-termblock',
    ];
    for (var j = 0; j < legacyContainers.length; j++) {
      try {
        var container = document.querySelector(legacyContainers[j]);
        if (container) {
          var buttons = container.querySelectorAll('button, span[data-hook], .a-size-base');
          buttons.forEach(function(btn) {
            var text = btn.textContent.trim();
            if (text && text.length > 2 && text.length < 50) keywords.push(text);
          });
          if (keywords.length > 0) break;
        }
      } catch(e) {}
    }
  }
  return [...new Set(keywords)];
}

function extractRatingDistribution() {
  const distribution = { 5: 0, 4: 0, 3: 0, 2: 0, 1: 0 };

  // Strategy 1: Rating histogram table
  const tableSelectors = [
    '#histogramTable',
    '#productDetails_rating-table',
    '#reviewsMedley [data-hook="cr-ratings-histogram"]',
    '#reviewsMedley [data-hook="ratings-histogram"]',
    '[data-hook="cr-ratings-explanation-expand"]',
    '[id*="histogram"]',
    '[id*="rating-table"]',
  ];

  for (const tableSel of tableSelectors) {
    try {
      const table = document.querySelector(tableSel);
      if (!table) continue;

      const rows = table.querySelectorAll('tr');
      rows.forEach(row => {
        const starsEl = row.querySelector('.aok-nowrap, .a-text-left, [class*="star"], a.a-link-normal');
        const percentEl = row.querySelector('.a-text-right, [class*="percentage"]');
        if (starsEl && percentEl) {
          const starMatch = starsEl.textContent.match(/(\d)\s*star/i);
          const pctMatch = percentEl.textContent.match(/(\d+)%/);
          if (starMatch && pctMatch) {
            distribution[parseInt(starMatch[1])] = parseInt(pctMatch[1]);
          }
        }
      });

      if (Object.values(distribution).some(v => v > 0)) break;
    } catch (e) { /* skip */ }
  }

  // Strategy 2: Inline meter bars
  if (Object.values(distribution).every(v => v === 0)) {
    try {
      const ratingEls = document.querySelectorAll(
        '[data-hook="cr-ratings-histogram"] .a-meter, ' +
        '#reviewsMedley .a-meter, ' +
        '.cr-ratings-histogram .a-meter'
      );
      ratingEls.forEach((el, i) => {
        const width = el.getAttribute('style') || '';
        const match = width.match(/width:\s*(\d+)%/);
        if (match && (5 - i) >= 1) {
          distribution[5 - i] = parseInt(match[1]);
        }
      });
    } catch (e) { /* skip */ }
  }

  // Strategy 3: Data from aria-label on meter bars
  if (Object.values(distribution).every(v => v === 0)) {
    try {
      const bars = document.querySelectorAll(
        '#histogramTable .a-meter, [data-hook="cr-ratings-histogram"] .a-meter'
      );
      bars.forEach((bar, i) => {
        const ariaLabel = bar.getAttribute('aria-label');
        if (ariaLabel) {
          const pctMatch = ariaLabel.match(/(\d+)%/);
          if (pctMatch && (5 - i) >= 1) {
            distribution[5 - i] = parseInt(pctMatch[1]);
          }
        }
      });
    } catch (e) { /* skip */ }
  }

  // Strategy 4: Check review summary section for percentage text
  if (Object.values(distribution).every(v => v === 0)) {
    try {
      const summaryEl = document.querySelector('#reviewsMedley, [data-hook="reviews-medley"]');
      if (summaryEl) {
        const text = summaryEl.textContent;
        // Try to extract "5 star 65%" patterns
        for (let star = 5; star >= 1; star--) {
          const regex = new RegExp(`${star}\\s*star[^0-9]*(\\d+)%`, 'i');
          const match = text.match(regex);
          if (match) distribution[star] = parseInt(match[1]);
        }
      }
    } catch (e) { /* skip */ }
  }

  return distribution;
}

function extractTopReviews(count = 8) {
  const reviews = [];

  // Strategy 1: Embedded review cards on the detail page
  const containerSelectors = [
    // 2026 confirmed
    '[data-hook="review"]',
    '[data-hook="reviewContainer"]',
    '[data-hook="cr-summarization-review-list"]',
    '#cm-cr-dp-review-list',
    '#cr-summarization-reviews',
    '.cr-embedded-reviews',
    // Inside reviews medley
    '#reviewsMedley [data-hook="review"]',
    '#reviewsMedley [data-hook="reviewContainer"]',
    // Fallback
    '[id*="customer-review"] [data-hook="review"]',
    '[data-hook*="review"]',
  ];

  let cards = [];
  for (const sel of containerSelectors) {
    try {
      const found = document.querySelectorAll(sel);
      if (found.length > 0) {
        cards = found;
        break;
      }
    } catch (e) { /* skip */ }
  }

  // Strategy 2: Look in the reviews medley section
  if (cards.length === 0) {
    const medley = document.querySelector('#reviewsMedley, [data-hook="reviews-medley"], #customer-reviews_feature_div');
    if (medley) {
      cards = medley.querySelectorAll('[data-hook="review"], .a-section.review, div[data-hook]');
    }
  }

  cards.forEach((card, i) => {
    if (i >= count) return;

    // Extract rating (2026 confirmed selectors)
    let rating = null;
    const ratingEl = card.querySelector(
      '[data-hook="review-star-rating"], ' +
      '.a-icon-star .a-icon-alt, ' +
      '.a-icon-alt, ' +
      'i[data-hook*="star"] .a-icon-alt'
    );
    if (ratingEl) {
      const text = ratingEl.textContent || ratingEl.getAttribute('aria-label') || '';
      const match = text.match(/(\d+\.?\d*)/);
      if (match) rating = parseFloat(match[1]);
    }

    // Extract review title (2026: data-hook="review-title")
    const titleEl = card.querySelector(
      '[data-hook="review-title"], ' +
      '[data-hook="reviewTitle"], ' +
      '.review-title'
    );
    const title = titleEl ? titleEl.textContent.trim() : '';

    // Extract review body (2026: reviewTextContainer → reviewText)
    const bodyEl = card.querySelector(
      '[data-hook="review-text"], ' +
      '[data-hook="reviewTextContainer"], ' +
      '[data-hook="reviewText"], ' +
      '.review-text'
    );
    const body = bodyEl ? bodyEl.textContent.trim().substring(0, 2000) : '';

    // Extract reviewer name
    const authorEl = card.querySelector(
      '[data-hook="review-by-line"], ' +
      '.a-profile-name'
    );
    const author = authorEl ? authorEl.textContent.trim() : '';

    // Extract date (2026: data-hook="review-date")
    const dateEl = card.querySelector(
      '[data-hook="review-date"], ' +
      '.review-date'
    );
    const date = dateEl ? dateEl.textContent.trim().replace(/Reviewed in (the )?/, '') : '';

    // Verified purchase badge (2026: data-hook="avp-badge")
    const verified = !!card.querySelector(
      '[data-hook="avp-badge"], ' +
      '.a-verified-purchase'
    );

    // Helpful count
    let helpfulCount = 0;
    const helpEl = card.querySelector(
      '[data-hook="helpful-vote-button"], ' +
      '[data-hook="helpfulVoteButton"], ' +
      '.cr-helpful-button'
    );
    if (helpEl) {
      const match = helpEl.textContent.match(/(\d[\d,]*)/);
      if (match) helpfulCount = parseInt(match[1].replace(/,/g, ''));
    }

    reviews.push({
      rating: rating,
      title: title,
      body: body,
      author: author,
      date: date,
      verified_purchase: verified,
      helpful_count: helpfulCount,
    });
  });

  return reviews;
}

function extractCriticalReviews(count = 3) {
  // Return low-rating reviews (1-2 stars) from the embedded review cards
  // First try to get reviews from the main extract function and filter
  const allReviews = extractTopReviews(20);
  const critical = allReviews.filter(r => r.rating !== null && r.rating <= 2);
  return critical.slice(0, count).map(r => ({
    rating: r.rating,
    title: r.title,
    body: r.body.substring(0, 1500),
    date: r.date,
  }));
}

function extractReviewSummary() {
  // Overall review sentiment summary
  return {
    total_ratings: extractDetailReviewCount(),
    global_rating: extractDetailRating(),
    five_star_pct: 0,
    four_star_pct: 0,
    three_star_pct: 0,
    two_star_pct: 0,
    one_star_pct: 0,
  };
}

// ─── Q&A Extraction ───────────────────────────────────────────────

/**
 * Extract visible Q&A from the detail page.
 * Amazon shows a few questions above the fold; the full QA list
 * requires pagination and is out of scope for Review Lite.
 */
function extractQA() {
  const qaList = [];

  // QA section selectors
  const containers = [
    '#qa_feature_div',
    '#ask-btf',
    '#askQuestion_feature_div',
    '.a-section.qa-block',
    '[data-csa-c-type="qa"]',
  ];

  let container = null;
  for (const sel of containers) {
    container = document.querySelector(sel);
    if (container) break;
  }

  if (!container) return qaList;

  // Individual QA pairs
  const qaCards = container.querySelectorAll(
    '.a-section.qa-block, [data-hook="qa-block"], .aqg-qa-block, .a-spacing-base.qa-item'
  );

  qaCards.forEach(card => {
    const questionEl = card.querySelector(
      '.a-size-base.qa-question, [data-hook="qa-question"], .aqg-question-text, .a-text-bold'
    );
    const answerEl = card.querySelector(
      '.a-size-base.qa-answer, [data-hook="qa-answer"], .aqg-answer-text'
    );
    const votesEl = card.querySelector(
      '.a-size-small.qa-vote-count, [data-hook="qa-vote-count"], .count'
    );

    const question = questionEl ? questionEl.textContent.trim().replace(/^Question:\s*/i, '') : '';
    const answer = answerEl ? answerEl.textContent.trim().replace(/^Answer:\s*/i, '') : '';
    let votes = 0;
    if (votesEl) {
      const match = votesEl.textContent.match(/(\d+)/);
      if (match) votes = parseInt(match[1]);
    }

    if (question) {
      qaList.push({ question, answer, votes });
    }
  });

  // Fallback: try a simpler structure
  if (qaList.length === 0) {
    const allQuestions = container.querySelectorAll('.a-size-base-plus, .askInlineWidget .a-size-base');
    allQuestions.forEach(el => {
      const text = el.textContent.trim();
      if (text && text.length > 5 && text.endsWith('?')) {
        // Try to find the adjacent answer
        const parent = el.closest('.a-section, .a-row');
        const answerText = parent ? parent.querySelector('.a-expander-content, .a-size-base') : null;
        qaList.push({
          question: text,
          answer: answerText ? answerText.textContent.trim() : '',
          votes: 0,
        });
      }
    });
  }

  return qaList;
}


// ─── Alexa / Rufus AI Questions ───────────────────────────────────

/**
 * Extract Rufus/Alexa AI suggested questions from the product detail page.
 * These are buyer-intent questions surfaced by Amazon's AI — each one is
 * a signal of what real buyers care about.
 *
 * Selectors confirmed on 2026-06-26 (ASIN B0B2JBC8XF).
 *
 * Returns { questions: [{text, type}], container_found: boolean }
 */
function extractAlexaQuestions() {
  var questions = [];

  // ── Strategy 1: Rufus pills (suggested questions) ──
  // These are the main Rufus AI suggested questions shown as clickable pills
  var rufusPills = document.querySelectorAll('button.rufus-pill span.rufus-font-size-base');
  rufusPills.forEach(function(pill) {
    var text = pill.textContent.trim();
    if (text && text.length > 3) {
      questions.push({
        question: text,
        type: 'rufus_suggested',
      });
    }
  });

  // ── Strategy 2: Broader — any button with rufus-pill-color-alexa ──
  if (questions.length === 0) {
    var alexaPills = document.querySelectorAll(
      'button.rufus-pill-color-alexa span.rufus-color-alexa-blue-900, ' +
      'button[class*="rufus-pill"] span'
    );
    alexaPills.forEach(function(pill) {
      var text = pill.textContent.trim();
      if (text && text.length > 3 && text !== 'Compare with similar' && text !== 'Show price history') {
        questions.push({
          question: text,
          type: 'rufus_suggested',
        });
      }
    });
  }

  // ── Strategy 3: Traditional Q&A from #ask-answer-container ──
  try {
    var askContainer = document.querySelector('#ask-answer-container, #ask_feature_div');
    if (askContainer) {
      var qaItems = askContainer.querySelectorAll('[data-hook="qa-block"], .aqg-qa-block, .a-section.qa-block');
      qaItems.forEach(function(item) {
        var qEl = item.querySelector('[data-hook="qa-question"], .aqg-question-text, .a-text-bold');
        var aEl = item.querySelector('[data-hook="qa-answer"], .aqg-answer-text');
        var q = qEl ? qEl.textContent.trim().replace(/^Question:\s*/i, '') : '';
        var a = aEl ? aEl.textContent.trim().replace(/^Answer:\s*/i, '') : '';
        if (q && q.length > 5) {
          questions.push({
            question: q,
            answer: a || '',
            type: 'qa_traditional',
          });
        }
      });
    }
  } catch(e) { /* skip */ }

  // ── Strategy 4: #dpx-anywhere-ask container ──
  try {
    var dpxAsk = document.querySelector('#dpx-anywhere-ask-dp-searchSubContainerA');
    if (dpxAsk && dpxAsk.textContent.trim().length > 10 && questions.length === 0) {
      // Try to find any question-like text
      var texts = dpxAsk.querySelectorAll('button, span, a, [class*="question"], [class*="ask"]');
      texts.forEach(function(el) {
        var text = el.textContent.trim();
        if (text && text.length > 5 && text.endsWith('?') && !questions.find(function(q) { return q.question === text; })) {
          questions.push({ question: text, type: 'dpx_ask' });
        }
      });
    }
  } catch(e) { /* skip */ }

  return {
    questions: questions,
    container_found: questions.length > 0,
    count: questions.length,
  };
}
// ─── Navigation / Pagination ────────────────────────────────────────

/**
 * Check if there is a next page of search results and return its URL.
 */
function getNextSearchPageUrl() {
  const selectors = [
    '.s-pagination-next:not(.s-pagination-disabled)',
    '.a-last a:not(.a-disabled)',
    'a[aria-label="Next page"]',
    '.a-pagination .a-last a',
  ];

  for (const sel of selectors) {
    const el = document.querySelector(sel);
    if (el) {
      const href = el.getAttribute('href');
      if (href) {
        return href.startsWith('http') ? href : `https://www.amazon.com${href}`;
      }
    }
  }
  return null;
}

/**
 * Get the total number of search results shown
 */
function getSearchResultCount() {
  const text = textFromSelectors(document, [
    '.a-section .a-spacing-top-small span.a-color-state',
    '.a-size-medium.a-text-normal',
    '.s-desktop-toolbar .a-size-base',
    '.sg-col-14-of-20 .a-size-base',
  ]);

  if (text) {
    // "1-48 of over 3,000 results"
    const match = text.match(/of\s*(?:over\s*)?([\d,]+)\s*results/i);
    if (match) return parseInt(match[1].replace(/,/g, ''));
  }
  return 0;
}

// ─── Page Type Detection ────────────────────────────────────────────

function isSearchPage() {
  return window.location.pathname.startsWith('/s') ||
         !!document.querySelector('[data-component-type="s-search-result"]');
}

function isDetailPage() {
  return window.location.pathname.includes('/dp/') ||
         !!document.querySelector('#productTitle');
}

function isReviewPage() {
  return window.location.pathname.includes('/product-reviews/');
}

// ─── Full Review Page Extraction (deeper than Review Lite) ─────────

function extractFullReviewPage() {
  const reviews = [];
  const cards = document.querySelectorAll('[data-hook="review"], .a-section.review');

  cards.forEach(card => {
    const ratingEl = card.querySelector('[data-hook="review-star-rating"], .a-icon-star .a-icon-alt');
    let rating = null;
    if (ratingEl) {
      const match = ratingEl.textContent.match(/(\d+\.?\d*)/);
      if (match) rating = parseFloat(match[1]);
    }

    reviews.push({
      rating: rating,
      title: safeText(card, '[data-hook="review-title"]') || safeText(card, '.review-title'),
      body: (safeText(card, '[data-hook="review-body"]') || safeText(card, '.review-text')).substring(0, 5000),
      author: safeText(card, '.a-profile-name'),
      date: (safeText(card, '[data-hook="review-date"]') || safeText(card, '.review-date')).replace(/Reviewed in (the )?/, ''),
      verified_purchase: !!card.querySelector('[data-hook="avp-badge"]'),
      helpful_count: parseInt((safeText(card, '.cr-vote-text').match(/\d+/) || [0])[0]) || 0,
      images: Array.from(card.querySelectorAll('.review-image-tile img, img.review-image'))
        .map(img => img.getAttribute('src') || '')
        .filter(Boolean),
    });
  });

  return reviews;
}

// ─── Relevance Scoring: Search Result Filtering ────────────────────

/**
 * Score a search result title against the target keyword.
 * Used to filter out false positives BEFORE opening detail pages.
 *
 * Returns { score: 0-100, pass: boolean, reasons: string[] }
 *
 * Scoring logic:
 *   + Must-have terms (50% of score): core product identity words
 *   + Should-have terms (30%): expected attributes for this keyword
 *   + Supporting terms (20%): related signals
 *   – Exclusion terms: instant fail at any confidence level
 */
function scoreRelevance(keyword, title) {
  const kw = keyword.toLowerCase();
  const t = title.toLowerCase();
  const reasons = [];

  // ── Parse keyword into tokens ──
  const kwTokens = kw.split(/\s+/).filter(w => w.length > 2);
  const kwPairs = [];
  for (let i = 0; i < kwTokens.length - 1; i++) {
    kwPairs.push(kwTokens[i] + ' ' + kwTokens[i + 1]);
  }

  // ── Must-have: at least one core identity term from keyword ──
  let mustHaveScore = 0;
  const mustHaveMax = 50;

  // Check if title contains keyword tokens or their direct synonyms
  for (const token of kwTokens) {
    if (t.includes(token)) {
      mustHaveScore += Math.floor(mustHaveMax / kwTokens.length);
      reasons.push(`+ core token match: "${token}"`);
    }
  }
  for (const pair of kwPairs) {
    if (t.includes(pair)) {
      mustHaveScore += 10;
      reasons.push(`+ core phrase match: "${pair}"`);
    }
  }

  // ── Should-have: expected attributes implied by the keyword ──
  let shouldHaveScore = 0;
  const shouldHaveMax = 30;

  // Category-specific rule sets (expandable)
  const shouldRules = [];

  if (kw.includes('spade') || kw.includes('connector') || kw.includes('terminal')) {
    shouldRules.push(
      { terms: ['spade', 'quick disconnect', 'male', 'female'], weight: 10, label: 'spade identity' },
      { terms: ['nylon', 'insulated', 'pvc'], weight: 8, label: 'insulation type' },
      { terms: ['awg', 'gauge', '22-10', '22-18', '16-14', '12-10', '22-16'], weight: 6, label: 'wire gauge' },
      { terms: ['crimp', ' crimp ', 'crimping'], weight: 6, label: 'crimp connection' }
    );
  }

  for (const rule of shouldRules) {
    for (const term of rule.terms) {
      if (t.includes(term)) {
        shouldHaveScore += rule.weight;
        reasons.push(`+ should-have: ${rule.label} ("${term}")`);
        break; // one match per rule
      }
    }
  }
  shouldHaveScore = Math.min(shouldHaveScore, shouldHaveMax);

  // ── Supporting signals ──
  let supportScore = 0;
  const supportMax = 20;

  const supportTerms = ['kit', 'assortment', 'piece', 'pack', 'set', 'box',
    'automotive', 'marine', 'electrical', 'wire', 'wiring', 'connect',
    'terminal', 'copper', 'tin', 'brass', 'ul listed', 'rohs'];
  for (const term of supportTerms) {
    if (t.includes(term)) {
      supportScore += 3;
      if (supportScore >= supportMax) break;
    }
  }
  supportScore = Math.min(supportScore, supportMax);
  if (supportScore > 0) reasons.push(`+ supporting terms: ${supportScore}/${supportMax}`);

  // ── Exclusion: instant fail ──
  // High-confidence exclusions — definitely not this product type
  const hardExclusions = {
    'heat shrink': { confidence: 'high', reason: 'different insulation type (heat shrink ≠ nylon)' },
    'flag spade': { confidence: 'high', reason: 'different form factor (flag/right-angle ≠ straight spade)' },
    'fork terminal': { confidence: 'high', reason: 'different terminal type (fork ≠ spade)' },
    'ring terminal': { confidence: 'high', reason: 'different terminal type (ring ≠ spade)' },
    'butt connector': { confidence: 'high', reason: 'different connector type (butt ≠ spade)' },
    'crimping tool': { confidence: 'high', reason: 'tool, not a connector kit' },
    'wire stripper': { confidence: 'high', reason: 'tool, not a connector kit' },
  };

  // Medium-confidence exclusions — might be a mixed/variant product
  const softExclusions = {
    'ferrule': { confidence: 'medium', reason: 'different connector type (ferrule ≠ spade)' },
    'solder': { confidence: 'medium', reason: 'solder connector ≠ crimp spade' },
    'bullet connector': { confidence: 'medium', reason: 'different connector type (bullet ≠ spade)' },
    'pin connector': { confidence: 'medium', reason: 'different connector type (pin ≠ spade)' },
    'splice': { confidence: 'medium', reason: 'splice connector ≠ disconnect spade' },
  };

  let excluded = null;
  for (const [term, rule] of Object.entries(hardExclusions)) {
    if (t.includes(term)) {
      excluded = { term, ...rule };
      break;
    }
  }
  if (!excluded) {
    for (const [term, rule] of Object.entries(softExclusions)) {
      if (t.includes(term)) {
        excluded = { term, ...rule };
        break;
      }
    }
  }

  if (excluded) {
    reasons.push(`✗ EXCLUDED: "${excluded.term}" — ${excluded.reason} [${excluded.confidence}]`);
  }

  // ── Final score ──
  const totalScore = excluded
    ? Math.min(mustHaveScore + shouldHaveScore + supportScore, 40) // cap excluded items
    : mustHaveScore + shouldHaveScore + supportScore;

  const pass = excluded
    ? (excluded.confidence === 'medium' && totalScore >= 40) // medium-confidence can pass if high enough score
    : totalScore >= 40;

  return {
    score: Math.min(totalScore, 100),
    pass: pass,
    must_have: mustHaveScore,
    should_have: shouldHaveScore,
    supporting: supportScore,
    excluded_by: excluded,
    reasons: reasons,
  };
}

// Export for use by content.js
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    extractSearchResults,
    extractDetailPage,
    extractReviewLite,
    extractFullReviewPage,
    getNextSearchPageUrl,
    getSearchResultCount,
    isSearchPage,
    isDetailPage,
    isReviewPage,
    extractDetailASIN,
    scoreRelevance,
  };
}

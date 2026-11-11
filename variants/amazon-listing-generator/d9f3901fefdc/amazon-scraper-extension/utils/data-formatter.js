/**
 * Amazon Scraper — Data Formatter
 *
 * Formats raw DOM-extracted data into the frozen JSON schemas:
 *   schema/search_results.schema.json  (Layer 1)
 *   schema/product_detail.schema.json  (Layer 2 + 2.5 merged)
 *
 * Field names, types, and structure are LOCKED.
 * Changes to this file require a schema version bump.
 *
 * Schema Version: 1.0.0
 * Frozen: 2026-06-16
 */

const SCHEMA_VERSION = '1.0.0';

/**
 * Build the search_results output object (one per keyword).
 */
function buildSearchResultsJSON(keyword, marketplace, items) {
  return {
    keyword: keyword,
    marketplace: marketplace || 'amazon.com',
    captured_at: new Date().toISOString(),
    items: items.map(normalizeSearchItem),
  };
}

/**
 * Build the product_detail output object (one per ASIN).
 * Merges detail page + review lite data.
 */
function buildProductDetailJSON(rawDetail, rawReview, marketplace) {
  const review = rawReview || {};

  return {
    asin: rawDetail.asin || '',
    marketplace: marketplace || 'amazon.com',
    captured_at: new Date().toISOString(),
    title: cleanText(rawDetail.title),
    brand: rawDetail.brand || '',
    price: parsePrice(rawDetail.price),
    original_price: parsePrice(rawDetail.original_price),
    rating: rawDetail.rating || null,
    review_count: rawDetail.review_count || 0,
    bullet_points: (rawDetail.bullets || []).map(cleanText).filter(Boolean),
    product_details: rawDetail.product_details || {},
    technical_details: rawDetail.technical_details || {},
    images: (rawDetail.image_urls || []).map(u => u || '').filter(Boolean),
    a_plus: normalizeAPlus(rawDetail),
    variations: (rawDetail.variations || []).map(v => ({
      asin: v.asin || '',
      label: cleanText(v.label),
      is_available: v.available !== false,
    })),
    bsr: rawDetail.bsr || [],
    category_path: rawDetail.category || [],
    pack_quantity: rawDetail.pack_quantity || 1,
    material: rawDetail.material || '',
    size: rawDetail.size || '',
    color: rawDetail.color || '',
    item_weight: rawDetail.item_weight || '',
    dimensions: rawDetail.dimensions || '',
    model_number: rawDetail.model_number || '',
    country_of_origin: rawDetail.country_of_origin || '',
    availability: rawDetail.availability || '',
    coupon: rawDetail.coupon || '',
    answered_questions: rawDetail.answered_questions || 0,
    review_lite: normalizeReviewLite(review),
  };
}

// ─── Normalizers ────────────────────────────────────────────────────

function normalizeSearchItem(raw) {
  return {
    rank: raw.rank || null,
    asin: raw.asin || '',
    title: cleanText(raw.title),
    price: parsePrice(raw.price),
    original_price: parsePrice(raw.original_price),
    rating: raw.rating || null,
    review_count: raw.review_count || 0,
    is_sponsored: !!raw.sponsored,
    image_url: raw.image_url || '',
    product_url: raw.product_url || buildProductURL(raw.asin),
    coupon: raw.coupon || '',
    is_prime: !!raw.prime,
    is_best_seller: !!raw.best_seller,
    is_amazon_choice: !!raw.amazon_choice,
    category_hint: raw.category_hint || '',
    delivery_info: raw.delivery_info || '',
  };
}

function normalizeAPlus(raw) {
  let textBlocks = [];
  let imageUrls = [];

  // Split A+ text into blocks (separated by headings, double newlines, or module boundaries)
  if (raw.aplus_text) {
    textBlocks = raw.aplus_text
      .split(/\n{2,}|\n(?=[A-Z][a-z])/)
      .map(b => cleanText(b))
      .filter(b => b.length > 5);
  }

  // Extract A+ images from HTML
  if (raw.aplus_html) {
    const imgMatches = raw.aplus_html.matchAll(/<img[^>]+src=["']([^"']+)["']/gi);
    for (const m of imgMatches) {
      if (m[1] && !imageUrls.includes(m[1])) {
        imageUrls.push(m[1]);
      }
    }
  }

  return {
    text_blocks: textBlocks,
    html_blocks_clean: (raw.aplus_html || '').replace(/<(div|section|table)[^>]*>/gi, '\n<$1>').split(/\n/).filter(function(b) { return b.trim().length > 10; }),
    html_blocks_raw: raw.aplus_html_raw || raw.aplus_html || '',
    image_urls: imageUrls,
    extraction_status: raw.aplus_extraction_status || 'empty',
    extraction_notes: raw.aplus_extraction_notes || [],
    noise_removed_count: raw.aplus_noise_removed || 0,
    raw_block_count: raw.aplus_raw_block_count || 0,
    clean_block_count: raw.aplus_clean_block_count || 0,
  };
}

function normalizeReviewLite(raw) {
  return {
    // Handle both legacy (flat) and new (structured) customers_say format
    customers_say: typeof raw.customers_say === 'object'
      ? {
          status: raw.customers_say.status || 'legacy',
          text: cleanText(raw.customers_say.text || ''),
          wait_ms: raw.customers_say.wait_ms || 0,
        }
      : {
          status: (raw.customers_say && raw.customers_say.length > 0) ? 'success' : 'empty',
          text: cleanText(raw.customers_say || ''),
          wait_ms: 0,
        },
    // Handle both legacy (array) and new (structured) review_keywords format
    review_keywords: typeof raw.review_keywords === 'object' && raw.review_keywords.status
      ? {
          status: raw.review_keywords.status || 'legacy',
          items: raw.review_keywords.items || [],
          wait_ms: raw.review_keywords.wait_ms || 0,
        }
      : {
          status: (raw.review_keywords && raw.review_keywords.length > 0) ? 'success' : 'empty',
          items: raw.review_keywords || [],
          wait_ms: 0,
        },
    rating_distribution: {
      '5': (raw.rating_distribution || {})['5'] || 0,
      '4': (raw.rating_distribution || {})['4'] || 0,
      '3': (raw.rating_distribution || {})['3'] || 0,
      '2': (raw.rating_distribution || {})['2'] || 0,
      '1': (raw.rating_distribution || {})['1'] || 0,
    },
    top_reviews: (raw.top_reviews || []).map(r => ({
      rating: r.rating,
      title: cleanText(r.title),
      body: cleanText(r.body),
      author: r.author || '',
      date: r.date || '',
      is_verified_purchase: !!r.verified_purchase,
      helpful_count: r.helpful_count || 0,
    })),
    critical_reviews: (raw.critical_reviews || []).map(r => ({
      rating: r.rating,
      title: cleanText(r.title),
      body: cleanText(r.body),
      date: r.date || '',
    })),
    qa: (raw.qa || []).map(q => ({
      question: cleanText(q.question),
      answer: cleanText(q.answer),
      votes: q.votes || 0,
    })),
    extraction_log: raw.extraction_log || [],
    total_wait_ms: raw.total_wait_ms || 0,
  };
}

// ─── Legacy: combined output (for backward compat during transition) ─

function buildLegacyBundle(keyword, marketplace, searchResults, detailPages, reviewLite) {
  const ts = new Date().toISOString();
  return {
    _meta: {
      schema_version: SCHEMA_VERSION,
      generated_at: ts,
      keyword: keyword,
      marketplace: marketplace,
      search_results_count: searchResults.length,
      detail_pages_count: detailPages.length,
    },
    keyword: keyword,
    search_results: searchResults.map(normalizeSearchItem),
    detail_pages: detailPages.map((d, i) =>
      buildProductDetailJSON(d, reviewLite.find(r => r.asin === d.asin), marketplace)
    ),
  };
}

// ─── Helpers ────────────────────────────────────────────────────────

function cleanText(text) {
  if (!text) return '';
  return text
    .replace(/\s+/g, ' ')
    .replace(/​/g, '')   // zero-width space
    .replace(/ /g, ' ')  // non-breaking space
    .trim();
}

function parsePrice(priceStr) {
  if (!priceStr) return '';
  const cleaned = String(priceStr).replace(/[^0-9.]/g, '');
  return cleaned || String(priceStr).trim();
}

function parsePriceNumeric(priceStr) {
  if (!priceStr) return null;
  const cleaned = String(priceStr).replace(/[^0-9.]/g, '');
  const num = parseFloat(cleaned);
  return isNaN(num) ? null : num;
}

function buildProductURL(asin, marketplace = 'amazon.com') {
  if (!asin) return '';
  return `https://www.${marketplace}/dp/${asin}`;
}

// ─── Filter / Sort Helpers ──────────────────────────────────────────

function filterSearchResults(results, criteria = {}) {
  return results.filter(r => {
    if (!r.asin || r.asin.length < 10) return false;
    if (!r.title || r.title.length < 5) return false;
    if (criteria.exclude_keywords) {
      for (const kw of criteria.exclude_keywords) {
        if (r.title.toLowerCase().includes(kw.toLowerCase())) return false;
      }
    }
    return true;
  });
}

function rankForDetailExtraction(results, targetCount = 15) {
  const scored = results.map(r => {
    let score = 0;
    if (!r.sponsored) score += 30;
    score += Math.min((r.review_count || 0) / 100, 50);
    score += (r.rating || 0) * 4;
    if (r.best_seller) score += 15;
    if (r.amazon_choice) score += 10;
    if (r.prime) score += 5;
    if (!r.price) score -= 20;
    return { ...r, _score: score };
  });
  scored.sort((a, b) => b._score - a._score);
  return scored.slice(0, targetCount).map(({ _score, ...r }) => r);
}

function generateSummary(searchResults, detailPages) {
  const prices = searchResults
    .map(r => parsePriceNumeric(r.price))
    .filter(p => p !== null && p > 0);
  const ratings = searchResults.map(r => r.rating).filter(r => r !== null && r > 0);
  const reviewCounts = searchResults.map(r => r.review_count).filter(c => c > 0);

  return {
    total_search_results: searchResults.length,
    sponsored_count: searchResults.filter(r => r.sponsored || r.is_sponsored).length,
    organic_count: searchResults.filter(r => !r.sponsored && !r.is_sponsored).length,
    prime_count: searchResults.filter(r => r.prime || r.is_prime).length,
    best_seller_count: searchResults.filter(r => r.best_seller || r.is_best_seller).length,
    amazon_choice_count: searchResults.filter(r => r.amazon_choice || r.is_amazon_choice).length,
    price_range: prices.length > 0
      ? { min: Math.min(...prices), max: Math.max(...prices), avg: avg(prices) }
      : null,
    avg_rating: ratings.length > 0 ? avg(ratings) : null,
    avg_review_count: reviewCounts.length > 0 ? Math.round(avg(reviewCounts)) : null,
    detail_pages_extracted: detailPages.length,
  };
}

function avg(arr) {
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

// Module exports
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    SCHEMA_VERSION,
    buildSearchResultsJSON,
    buildProductDetailJSON,
    buildLegacyBundle,
    normalizeSearchItem,
    normalizeReviewLite,
    filterSearchResults,
    rankForDetailExtraction,
    generateSummary,
    cleanText,
    parsePrice,
  };
}

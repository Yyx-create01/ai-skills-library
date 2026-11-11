// Canonical data schema — all report generators expect these field names.
// Data parsers (build_data.js) normalize source Excel data into this schema.

// ── Parent-level fields ──
const PARENT_FIELDS = [
  'parent',        // string — parent ASIN
  'brand',         // string
  'title',         // string — product title
  'parentUnits',   // number — total monthly units (all children)
  'parentRevenue', // number — total monthly revenue (all children)
  'mainBsr',       // number — main category BSR
  'mainCategory',  // string — main category name
  'subCategory',   // string — subcategory name
  'subBsr',        // number — subcategory BSR
  'price',         // number — representative price
  'rating',        // number — star rating (0-5)
  'ratings',       // number — total rating count
  'listingDate',   // string — ISO date or date string
  'node',          // string — 'Tools' | 'Industrial'
];

// ── Child-level fields ──
const CHILD_FIELDS = [
  'asin',          // string
  'name',          // string — variant title/name
  'sku',           // string — seller SKU (may contain variant attributes)
  'price',         // number
  'units',         // number — monthly units
  'sales',         // number — monthly sales $$
  'fba',           // number — FBA fee
  'rating',        // number — star rating
  'ratings',       // number — rating count
  'bsr',           // number — best seller rank
  'imageUrl',      // string — product image URL
  'date',          // string — listing date
  'subCategory',   // string
  'subBsr',        // number
  // Optional enriched fields
  'color',         // string | null — parsed color (e.g. '黑色', '银色')
  'material',      // string | null — parsed material (e.g. '碳钢', '不锈钢')
  'sizeMm',        // string | null — parsed size
  'pieceCount',    // number | null — piece count
  'hasPliers',     // boolean
  'variantAttr',   // string — raw variant attribute text
];

// ── Keyword (market-level) fields ──
const KEYWORD_FIELDS = [
  'keyword',       // string
  'searches',      // number — monthly search volume
  'purchases',     // number — monthly purchases
  'purchaseRate',  // number — purchase rate (0-1)
  'abaRank',       // number — ABA search frequency rank
  'spr',           // number — SellerSprite SPR score
  'bid',           // number — suggested bid ($)
  'competition',   // string — competition description
  'topBrands',     // string — top brands in this keyword
  'cpr',           // number — competition/product ratio
];

// ── ASIN keyword fields ──
const ASIN_KW_FIELDS = [
  'keyword',       // string
  'searches',      // number — monthly search volume
  'orgRank',       // number | null — organic rank position
  'adRank',        // number | null — ad rank position
  'trafficPct',    // number — traffic percentage (0-1)
  'clicks',        // number — click count
];

// ── Review summary fields ──
const REVIEW_FIELDS = ['good', 'bad', 'scene', 'audience'];

// ── Normalize: remap legacy field names → canonical ──
// fieldMap = { legacyName: canonicalName }
// Only renames keys present in the map; leaves others unchanged.

function remap(obj, fieldMap) {
  if (!obj || !fieldMap) return obj;
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const target = fieldMap[k] || k;
    out[target] = v;
  }
  return out;
}

function normalizeGroups(rawGroups, parentFieldMap, childFieldMap) {
  return rawGroups.map(g => {
    const parent = remap(g, parentFieldMap);
    if (parent.children && childFieldMap) {
      parent.children = parent.children.map(c => remap(c, childFieldMap));
    }
    return parent;
  });
}

module.exports = {
  PARENT_FIELDS, CHILD_FIELDS, KEYWORD_FIELDS, ASIN_KW_FIELDS, REVIEW_FIELDS,
  remap, normalizeGroups,
};

// Product Configuration Template
// Copy this file, rename to <your_product_key>.js, and customize.
//
// Quick start:
//   1. Replace all "YOUR_KEY" / "Your Product" placeholders below
//   2. Update calcSkuCost() with actual 1688 costs
//   3. Add product-specific columns in buildColumns() if needed
//   4. Run: node run_all.js --src "SellerSprite.xlsx" --product your_product_key
//
// The buildSkuPlans / buildCompetitorComparison / strategy helpers are
// data-driven by default — they auto-adapt based on competitor data.
// Override any function for custom logic.

const path = require('path');
const { buildEntryScores, buildRecommendedSkuPlan, buildDataDrivenComparison, analyzeMarketPositioning } = require('../engine/helpers');

const RATE = 7.25; // USD-CNY exchange rate

// ── Cost model — UPDATE with actual 1688 costs ──
function calcSkuCost(pcs) {
  return pcs * 2.0; // TODO: replace with real 1688 quotes
}

// ── Product-specific helpers (customize per product) ──
function extractPieceCount(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  const m = t.match(/(\d+)\s*(pcs|pack|piece|pcs\.|pieces)/i);
  return m ? parseInt(m[1]) : '-';
}

function extractSize(row) {
  const combined = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  const inchMatch = combined.match(/(\d+\.?\d*)\s*["″″in]{1,2}/i);
  const mmMatch = combined.match(/(\d+\.?\d*)\s*mm/i);
  if (inchMatch) return inchMatch[1] + '"';
  if (mmMatch) return mmMatch[1] + 'mm';
  return '-';
}

function extractColor(row) {
  const t = ((row.variantAttr || '') + ' ' + (row.name || row.sku || '')).toLowerCase();
  if (t.includes('black')) return '黑色';
  if (t.includes('silver')) return '银色';
  if (t.includes('red')) return '红色';
  if (t.includes('blue')) return '蓝色';
  return '-';
}

function classifyType(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  if (t.includes('kit') || t.includes('set') || t.match(/d+s*pc/)) return '套装/多件套';
  if (t.includes('pro')) return '专业款';
  if (t.includes('heavy')) return '重载型';
  return '标准型';
}

// ── Optional: Custom BSR product filter ──
// Return true if a BSR-scanned product title matches your target category.
// If not provided, a generic token-based matcher is used (works for most categories).
// Provide this only if you need precise filtering (like spring hose clamp vs ear clamp).
//
// function bsrFilter(title) {
//   const t = title.toLowerCase();
//   return t.includes('your keyword') && !t.includes('exclude this');
// }

// ── Section 1: Column definitions ──
function buildColumns() {
  const H = require('../engine/helpers');
  return [
    { header: '#', width: 4, type: 'seq' },
    { header: '主图', width: 8, type: 'image' },
    { header: '品牌', width: 10, type: 'brand' },
    { header: '子ASIN', width: 14, type: 'asinLink' },
    { header: '变体名称', width: 12, render: (r) => (r.variantAttr || r.name || '').slice(0, 45) },
    { header: '数量', width: 6, render: (r) => extractPieceCount(r) },
    { header: '尺寸', width: 8, render: (r) => extractSize(r) },
    { header: '颜色', width: 6, render: (r) => extractColor(r) },
    { header: '价格', width: 8, render: (r) => H.$P(r.price), align: 'right' },
    { header: '单价', width: 6, render: (r) => {
      const pc = extractPieceCount(r);
      return (typeof pc === 'number' && pc > 0 && r.price > 0) ? '$' + (r.price / pc).toFixed(2) : '-';
    }, align: 'right' },
    { header: '上架日期', width: 10, render: (r) => H.$D(r.date || r.parentListingDate) },
    { header: 'BSR排名', width: 14, type: 'bsr' },
    { header: '父体月销', width: 10, type: 'parentUnits', align: 'right' },
    { header: '子体月销', width: 8, render: (r) => r.units || '-', align: 'right' },
    { header: '子体月销额', width: 10, render: (r) => r.sales ? '$' + H.$N(r.sales) : '-', align: 'right' },
    { header: 'FBA费', width: 7, render: (r) => (r.fba || 2.93).toFixed(2), align: 'right' },
    { header: '评分/评价', width: 10, render: (r) => (r.rating || '-') + ' / ' + H.$N(r.ratings) },
    { header: '好评总结', width: 12, type: 'reviewGood' },
    { header: '差评总结', width: 12, type: 'reviewBad' },
    { header: '使用场景', width: 10, type: 'reviewScene' },
    { header: '目标人群', width: 10, type: 'reviewAudience' },
    { header: '关键词#1', width: 14, type: 'keyword', kwIndex: 0 },
    { header: '关键词#2', width: 14, type: 'keyword', kwIndex: 1 },
    { header: '关键词#3', width: 14, type: 'keyword', kwIndex: 2 },
  ];
}

// ── Section 6: Competitor comparison (data-driven) ──
// Uses actual competitor data to generate weaknesses and counter-strategies.
// Override if you need custom analysis logic.
function buildCompetitorComparison(allGroups) {
  return buildDataDrivenComparison(allGroups);
}

// ── Section 7: SKU plans (data-driven with fallback) ──
// Auto-generates pricing/positioning from competitor price distribution.
// Reads all_groups_data_*.json for live market data.
// Override with hardcoded plans if the auto-generated recommendations don't fit.
function buildSkuPlans() {
  const fs = require('fs');
  const dataDir = path.join(__dirname, '..');
  const groupsFile = path.join(dataDir, module.exports.data.allGroupsFile);

  let allGroups = [];
  try { allGroups = JSON.parse(fs.readFileSync(groupsFile, 'utf8')); } catch (_) {}

  const totalUnits = allGroups.reduce((s, g) => s + g.parentUnits, 0);
  const plan = buildRecommendedSkuPlan(allGroups, totalUnits, calcSkuCost);

  if (plan && plan.recommendations.length > 0) {
    const parents = plan.recommendations;
    const flat = [];
    parents.forEach(p => {
      p.children.forEach(c => {
        const w = c.w || 0.5;
        const fba = 3.0;
        const platformFee = c.price * 0.15;
        const returnLoss = c.price * 0.03;
        const storageFee = c.price * 0.03;
        const ship = w * 0.454 * 10 / RATE;
        const profit = c.price - platformFee - returnLoss - storageFee - fba - ship - c.cost;
        flat.push({ ...c, fba, platformFee, returnLoss, storageFee, ship, profit,
          margin: profit / c.price });
      });
    });
    return { parents, flat };
  }

  // Fallback — update with your product's SKU structure
  const parents = [
    {
      parent: '父体一', name: '入门基础款',
      compBenchmark: '对标头部竞品基础款',
      compAdvantage: '品牌包装 + A+内容 + 视频教程',
      targetAudience: '价格敏感型买家', positioning: '性价比入门', bgColor: '#f0f4ff',
      children: [
        { sku: 'SKU-01a', name: '基础款单品', price: 12.99, w: 0.5, pcs: 1, cost: calcSkuCost(1), estSales: 40, desc: '基础单品 + 品牌包装 + 说明书' },
      ],
    },
  ];
  const flat = [];
  parents.forEach(p => {
    p.children.forEach(c => {
      const w = c.w || 0.5;
      flat.push({ ...c, fba: 3.0,
        platformFee: c.price * 0.15, returnLoss: c.price * 0.03, storageFee: c.price * 0.03,
        ship: w * 0.454 * 10 / RATE,
        profit: c.price - c.price * 0.15 - c.price * 0.03 - c.price * 0.03 - 3.0 - (w * 0.454 * 10 / RATE) - c.cost,
        margin: (c.price - c.price * 0.15 - c.price * 0.03 - c.price * 0.03 - 3.0 - (w * 0.454 * 10 / RATE) - c.cost) / c.price
      });
    });
  });
  return { parents, flat };
}

// ── Strategy helpers (data-driven by default) ──
// Override if you have product-specific strategy knowledge.
function getNewProductStrategy(st, allGroups, totalUnits) {
  // st param preserved for backward compatibility — market analysis is data-driven
  const analysis = analyzeMarketPositioning(allGroups, totalUnits);
  return analysis.primaryStrategy + '：' + analysis.strategyReason;
}
function getNewProductInsight(childCount, allGroups) {
  const groupCount = allGroups ? allGroups.length : 0;
  if (childCount >= 4) return '多变体策略覆盖更多长尾搜索词，最大化搜索曝光；每个变体单独投放广告组。';
  if (childCount >= 2) return '适量变体覆盖核心价格带，集中资源打造1-2个主力SKU。';
  return '单品切入，集中资源打造1个爆款SKU，积累评论后再扩展变体。';
}

// ── Product type/category analysis ──
function buildTypeRows(allGroups, totalUnits) {
  const catMap = {
    industrial: 'Industrial & Scientific', automotive: 'Automotive',
    hi: 'Tools & Home Improvement', beauty: 'Beauty & Personal Care',
    sports: 'Sports & Outdoors', garden: 'Garden & Outdoor',
    pet: 'Pet Supplies', kitchen: 'Kitchen & Dining',
    office: 'Office Products', electronics: 'Electronics'
  };
  function catName(url) {
    if (!url) return '通用';
    const slug = url.replace('https://www.amazon.com/gp/bestsellers/', '').replace(/\/$/, '');
    return catMap[slug] || (slug.charAt(0).toUpperCase() + slug.slice(1));
  }
  const typeMap = {};
  allGroups.forEach(g => {
    const t = catName(g.mainCategory);
    if (!typeMap[t]) typeMap[t] = { count: 0, units: 0, brands: new Set(), prices: [] };
    typeMap[t].count++; typeMap[t].units += g.parentUnits; typeMap[t].brands.add(g.brand); typeMap[t].prices.push(g.price);
  });
  return Object.entries(typeMap).sort((a, b) => b[1].units - a[1].units).slice(0, 8).map(([t, d]) => ({
    type: t, count: d.count, brands: [...d.brands].slice(0, 3).join(', '),
    priceRange: '$' + Math.min(...d.prices.filter(Boolean)).toFixed(2) + '-$' + Math.max(...d.prices.filter(Boolean)).toFixed(2),
    share: '~' + (d.units / totalUnits * 100).toFixed(1) + '%',
    feature: d.count >= 5 ? '竞争激烈，品牌众多' : d.count >= 3 ? '中等竞争' : '竞争较少，切入机会大'
  }));
}

// ── Keyword list — UPDATE for your product ──
const KEYWORD_LIST = ['your seed keyword'];
const SEED_KEYWORD = 'your seed keyword';
const MARKET_KEYWORD_META = {};

module.exports = {
  name: 'Your Product Name',          // UPDATE
  productKey: 'your_product_key',     // UPDATE: snake_case
  outputName: 'Amazon Your Product 竞品调研报告', // UPDATE
  reportDate: new Date().toISOString().slice(0, 10),
  reportDesc: '数据来源：Seller Sprite MCP API | 站点：Amazon US | 月份：近30天',
  rate: RATE,
  data: {
    allGroupsFile: 'all_groups_data_YOUR_KEY.json',   // UPDATE
    reviewFile: 'review_summaries_YOUR_KEY.json',     // UPDATE
    asinKeywordsFile: 'asin_keywords_YOUR_KEY.json',   // UPDATE
    keywordDataFile: 'keyword_data_YOUR_KEY.json',     // UPDATE
    cacheDir: 'img_cache_YOUR_KEY',                    // UPDATE
  },
  parentFieldMap: {},
  childFieldMap: {},
  helpers: { extractPieceCount, extractSize, extractColor, calcSkuCost, classifyType },
  buildColumns, buildEntryScores, buildSkuPlans, buildCompetitorComparison,
  buildTypeRows, getNewProductStrategy, getNewProductInsight,
  newProductFilter: { minUnits: 100, maxAgeMonths: 12 },
  seedKeyword: SEED_KEYWORD,
  keywordList: KEYWORD_LIST,
  marketKeywordMeta: MARKET_KEYWORD_META,
  // bsrFilter: bsrFilter,  // Uncomment if you define a custom BSR filter above
  section1: {
    title: '市场概览 — Your Product 品类全景',  // UPDATE
    intro: 'Your Product 品类竞品调研报告。本报告覆盖 Amazon US 站该品类下所有相关产品，通过关键词搜索+BSR类目交叉验证确保竞品无遗漏。',
  },
  section6: {
    phases: [
      { name: 'Phase 1 上线', time: '第1-4周', action: '核心SKU上线+Vine评论+基础广告', goal: '快速占位', color: '#fef2f2' },
      { name: 'Phase 2 优化', time: '第5-8周', action: 'A+内容+品牌包装+关键词优化', goal: '提升转化', color: '#fffbeb' },
      { name: 'Phase 3 扩量', time: '第9-16周', action: '新增变体+广告扩量+促销活动', goal: '稳定出单', color: '#f0fdf4' },
      { name: 'Phase 4 品牌化', time: '第17-24周', action: '品牌旗舰店+产品线扩展', goal: '建立品牌', color: '#e3f2fd' },
    ],
  },
  keywordSummaryTemplate: function(kwData) {
    const H = require('../engine/helpers');
    if (kwData.length === 0) return '暂无关键词数据。建议运行 fetch_keywords_aba.js 通过卖家精灵 MCP 获取关键词搜索量和 ABA 排名。';
    const blu = kwData.filter(k => k.competition && (k.competition.includes('蓝海') || k.competition.includes('中低'))).length;
    const lowCpr = kwData.filter(k => k.cpr && k.cpr <= 10).length;
    return '【总结】共分析 ' + kwData.length + ' 个核心关键词，其中 ' + H.HR(blu + '个') + ' 低竞争词（蓝海/中低分散），' + H.HR(lowCpr + '个') + ' CPR≤10（好转化）。核心关键词 "' + kwData[0].keyword + '" 月搜索 ' + H.HR(H.$N(kwData[0].searches)) + '，ABA排名 #' + H.HR(H.$N(kwData[0].abaRank)) + '。建议优先布局低竞争长尾词，逐步拓展核心大词。';
  },
};

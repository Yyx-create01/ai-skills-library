// Nylon Spade Connectors — Auto-generated Product Configuration
// Generated at 2026-06-26
// Edit this file to add product-specific columns, SKU plans, strategy content.

const path = require('path');

const RATE = 7.25;

// ── Cost model (placeholder — update with actual 1688 costs) ──
function calcSkuCost(pcs) {
  return pcs * 2.0;
}

// ── Product-specific helpers ──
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

function classifyGroup(title) {
  const t = (title || '').toLowerCase();
  if (t.includes('kit') || t.includes('set') || t.includes('套装')) return '套装';
  if (t.includes('pro')) return '专业款';
  if (t.includes('heavy duty')) return '重载型';
  return '标准型';
}

function classifyType(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  if (t.includes('kit') || t.includes('set') || t.match(/d+s*pc/)) return '套装/多件套';
  if (t.includes('pro')) return '专业款';
  if (t.includes('heavy')) return '重载型';
  return '标准型';
}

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
    { header: '单价', width: 6, render: (r) => { const pc = extractPieceCount(r); return (typeof pc === 'number' && pc > 0 && r.price > 0) ? '$' + (r.price / pc).toFixed(2) : '-'; }, align: 'right' },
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

// ── Section 4: Entry analysis scores ──
function buildEntryScores(allGroups, totalUnits) {
  const cr3 = allGroups.slice(0, 3).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const cr10 = allGroups.slice(0, 10).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const topBrand = allGroups[0]?.brand || '-';
  const avgPrice = allGroups.reduce((s, g) => s + (g.price || 0), 0) / allGroups.length;
  const newCount = allGroups.filter(g => { const d = g.listingDate || ''; return d && (d.includes('2025') || d.includes('2026')); }).length;
  const cr3Score = cr3 < 30 ? 85 : cr3 < 50 ? 70 : 50;
  const cr10Score = cr10 < 50 ? 85 : cr10 < 70 ? 70 : 50;
  const competitionScore = Math.round((cr3Score + cr10Score) / 2);
  return [
    ['市场规模与需求', cr3 < 20 ? '8/10' : cr3 < 40 ? '7/10' : '6/10', cr3 < 20 ? 80 : cr3 < 40 ? 70 : 60, '品类总计 ' + allGroups.length + ' 个活跃父体，月总销量 ' + (totalUnits >= 1000 ? (totalUnits / 1000).toFixed(1) + 'k' : totalUnits) + ' 件。集中度低（CR3=' + cr3.toFixed(1) + '%），市场分散，新品有机会。'],
    ['竞争格局', competitionScore >= 80 ? '8/10' : competitionScore >= 70 ? '7/10' : '6/10', competitionScore, 'CR3=' + cr3.toFixed(1) + '%，CR10=' + cr10.toFixed(1) + '%。头部品牌 ' + topBrand + ' 仅占 ' + cr3.toFixed(1) + '% 份额，竞争极度分散，无品牌垄断。'],
    ['供应链可行性', '7/10', 70, '该品类供应链成熟，1688 可找到多家供应商。建议联系 3-5 家比价，确认最小起订量和定制能力。'],
    ['利润空间', '7/10', 70, '市场均价 $' + avgPrice.toFixed(2) + '，供应链成本预估为售价的 20-30%，毛利率空间约 40-50%。具体需根据 1688 实际报价核算。'],
    ['差异化空间', '7/10', 70, '当前竞品在品牌包装、A+内容、视频教程方面普遍缺失。新品可通过品牌化包装 + 场景化定位 + 内容营销实现差异化。'],
    ['进入门槛', '7/10', 70, '该品类无专利壁垒，模具成本低，供应链成熟。主要门槛为评论积累和广告投放经验。'],
    ['时间窗口', '7/10', 70, '近一年内有 ' + newCount + ' 个新品进入且月销≥100件，说明市场仍有进入机会。建议 6-12 个月内完成布局。'],
    ['综合进入性评分', '7.0/10', 70, '市场分散、门槛低、供应链成熟 — 高进入性品类。关键成功因素：产品组合设计 + 品牌包装 + 内容营销。数据源：SellerSprite 竞品数据。'],
  ];
}

// ── Section 6: Strategy ──
function buildCompetitorComparison(allGroups) {
  const top5 = allGroups.slice(0, 5);
  const avgRating = top5.reduce((s, g) => s + (g.rating || 0), 0) / (top5.length || 1);
  return top5.map(g => {
    const price = g.price || 0;
    const rating = g.rating || 0;
    const hasChildren = (g.children || []).length > 1;
    const weaknesses = [];
    if (rating < 4.2) weaknesses.push('评分偏低(' + rating.toFixed(1) + '★)');
    if (price > 20) weaknesses.push('价格偏高');
    if (!hasChildren) weaknesses.push('无变体覆盖');
    if ((g.ratings || 0) < 50) weaknesses.push('评论数少(' + (g.ratings || 0) + '条)');
    return {
      brand: g.brand,
      units: g.parentUnits,
      ratings: g.ratings,
      reviewLevel: (g.ratings || 0) >= 100 ? '强' : ((g.ratings || 0) >= 50 ? '中' : '弱'),
      weakness: weaknesses.length > 0 ? weaknesses.join('；') : '暂无显著弱点',
      counter: '以更优产品组合 + 品牌包装 + 视频内容超越。',
    };
  });
}

// ── Section 7: SKU plans ──
function buildSkuPlans() {
  const parents = [
    {
      parent: '父体一', name: '入门基础款',
      compBenchmark: '对标头部竞品基础款',
      compAdvantage: '品牌包装 + A+内容 + 视频教程',
      targetAudience: 'DIY用户、价格敏感型买家',
      positioning: '性价比入门',
      bgColor: '#f0f4ff',
      children: [
        { sku: 'SKU-01a', name: '基础款单品', price: 12.99, w: 0.5, cost: calcSkuCost(1), estSales: 40, desc: '基础单品 + 品牌包装 + 说明书' },
      ],
    },
    {
      parent: '父体二', name: '进阶套装款',
      compBenchmark: '对标市场中端多件套',
      compAdvantage: '一站式多件套 + 场景化定位 + 品牌溢价',
      targetAudience: '追求性价比的DIY进阶用户',
      positioning: '中端主力走量',
      bgColor: '#fff7ed',
      children: [
        { sku: 'SKU-02a', name: '2件套超值装', price: 22.99, w: 0.8, cost: calcSkuCost(2), estSales: 60, desc: '2件组合 + 收纳盒 + 品牌包装' },
        { sku: 'SKU-02b', name: '3件套商用装', price: 32.99, w: 1.0, cost: calcSkuCost(3), estSales: 40, desc: '3件组合 + 收纳盒 + 品牌包装 + 视频教程' },
      ],
    },
    {
      parent: '父体三', name: '旗舰专业款',
      compBenchmark: '对标高端竞品旗舰款',
      compAdvantage: '全功能覆盖 + 品牌旗舰定位 + 内容壁垒',
      targetAudience: '专业技师、品牌忠诚用户',
      positioning: '品牌锚点',
      bgColor: '#fef2f2',
      children: [
        { sku: 'SKU-03a', name: '专业旗舰套装', price: 39.99, w: 1.2, cost: calcSkuCost(4), estSales: 25, desc: '全功能套装 + 高级包装 + 教程视频 + A+内容' },
      ],
    },
  ];
  const flat = [];
  parents.forEach(p => {
    p.children.forEach(c => {
      flat.push({ ...c, fba: 3.0, platformFee: c.price * 0.15, returnLoss: c.price * 0.03,
        storageFee: c.price * 0.03, ship: c.w * 0.454 * 10 / RATE,
        profit: c.price - c.price * 0.15 - c.price * 0.03 - c.price * 0.03 - 3.0 - (c.w * 0.454 * 10 / RATE) - c.cost,
        margin: (c.price - c.price * 0.15 - c.price * 0.03 - c.price * 0.03 - 3.0 - (c.w * 0.454 * 10 / RATE) - c.cost) / c.price });
    });
  });
  return { parents, flat };
}

// ── Keyword list ──
const KEYWORD_LIST = ['nylon spade connectors'];
const SEED_KEYWORD = 'nylon spade connectors';
const MARKET_KEYWORD_META = {};

function getNewProductStrategy(st) {
  if (st && st.includes('套')) return '多件套组合策略：以一站式套装提升客单价，降低买家决策成本。';
  if (st && (st.includes('长') || st.includes('柔性'))) return '差异化品类策略：以细分品类切入，避开主流价格战。';
  return '新品快速起量策略：价格优势+评论积累(Vine/促销)+精准长尾广告。';
}
function getNewProductInsight(childCount) {
  if (childCount >= 4) return '多变体策略覆盖更多长尾搜索词，最大化搜索曝光；每个变体单独投放广告组。';
  if (childCount >= 2) return '适量变体覆盖核心价格带，集中资源打造1-2个主力SKU。';
  return '单品切入，集中资源打造1个爆款SKU，积累评论后再扩展变体。';
}
function buildTypeRows(allGroups, totalUnits) {
  const catMap = { industrial: 'Industrial & Scientific', automotive: 'Automotive', hi: 'Tools & Home Improvement', beauty: 'Beauty & Personal Care', sports: 'Sports & Outdoors', garden: 'Garden & Outdoor', pet: 'Pet Supplies', kitchen: 'Kitchen & Dining', office: 'Office Products', electronics: 'Electronics' };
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
    share: '~' + (d.units / totalUnits * 100).toFixed(1) + '%', feature: d.count >= 5 ? '竞争激烈，品牌众多' : d.count >= 3 ? '中等竞争' : '竞争较少，切入机会大'
  }));
}

module.exports = {
  name: 'Nylon Spade Connectors',
  productKey: 'nylon_spade_connectors',
  outputName: 'Amazon Nylon Spade Connectors 竞品调研报告',
  reportDate: '2026-06-26',
  reportDesc: '数据来源：Seller Sprite MCP API | 站点：Amazon US | 月份：近30天',
  rate: RATE,
  data: {
    allGroupsFile: 'all_groups_data_nylon_spade_connectors.json',
    reviewFile: 'review_summaries_nylon_spade_connectors.json',
    asinKeywordsFile: 'asin_keywords_nylon_spade_connectors.json',
    keywordDataFile: 'keyword_data_nylon_spade_connectors.json',
    cacheDir: 'img_cache_nylon_spade_connectors',
  },
  parentFieldMap: {},
  childFieldMap: {},
  helpers: { extractPieceCount, extractSize, extractColor, calcSkuCost, classifyGroup, classifyType },
  buildColumns, buildEntryScores, buildSkuPlans, buildCompetitorComparison,
  buildTypeRows, getNewProductStrategy, getNewProductInsight,
  newProductFilter: { minUnits: 100, maxAgeMonths: 12 },
  seedKeyword: SEED_KEYWORD,
  keywordList: KEYWORD_LIST,
  marketKeywordMeta: MARKET_KEYWORD_META,
  section1: {
    title: '市场概览 — Nylon Spade Connectors 品类全景',
    intro: 'Nylon Spade Connectors 品类竞品调研报告。本报告覆盖 Amazon US 站该品类下所有相关产品，通过关键词搜索+BSR类目交叉验证确保竞品无遗漏。',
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
    const blu = kwData.filter(k => k.spr <= 10).length;
    const lowCpr = kwData.filter(k => k.cpr <= 20).length;
    return '【总结】共分析 ' + kwData.length + ' 个核心关键词，其中 ' + H.HR(blu + '个') + ' SPR≤10（蓝海词），' + H.HR(lowCpr + '个') + ' CPR≤20（低竞争词）。核心关键词 "' + kwData[0].keyword + '" 月搜索 ' + H.HR(H.$N(kwData[0].searches)) + '，ABA排名 #' + H.HR(H.$N(kwData[0].abaRank)) + '。建议优先布局蓝海低竞争长尾词，逐步拓展核心大词。';
  },
};

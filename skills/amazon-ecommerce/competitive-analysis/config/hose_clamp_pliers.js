// Hose Clamp Pliers — Product Configuration
// All product-specific logic lives here. The engine reads this and renders identically.

const path = require('path');

const RATE = 7.25;

// ── Cost model ──
const COST = { plierBasic: 1.50, plierLongReach: 2.50, plierPro: 3.50, packaging: 0.15, plasticBox: 0.80, manual: 0.10 };
function calcSkuCost(pcs, longReach, pro, box, manual) {
  let c = 0;
  if (longReach) c += COST.plierLongReach;
  else if (pro) c += COST.plierPro;
  else c += COST.plierBasic * Math.max(1, pcs);
  if (box) c += COST.plasticBox;
  if (manual) c += COST.manual;
  c += COST.packaging;
  return c;
}

// ── Product-specific helpers ──
function classifyGroup(title) {
  const t = (title || '').toLowerCase();
  if (t.includes('pinch off') || t.includes('pinch plier')) return 'Pinch-Off Pliers';
  if (t.includes('ear clamp') || t.includes('crimping tool')) return 'Ear Clamp Pliers';
  if (t.includes('cv boot') || t.includes('cv joint') || t.includes('axle boot')) return 'CV Boot Clamp Pliers';
  if (t.includes('spring clamp') && t.includes('plier')) return 'Spring Clamp + Plier Kit';
  if (t.includes('long reach') || t.includes('flexible wire')) return 'Long Reach Pliers Set';
  if (t.match(/\d+\s*pc.*plier/) || t.match(/plier.*\d+\s*pc/)) return 'Multi-Piece Pliers Set';
  if (t.includes('flat band')) return 'Flat Band Pliers';
  if (t.includes('radiator') || t.includes('coolant')) return 'Radiator Hose Pliers';
  if (t.includes('washer hose')) return 'Washer Hose Pliers';
  if (t.includes('clic')) return 'Clic-R Pliers';
  return 'General Hose Clamp Pliers';
}

function extractColor(row) {
  const combined = ((row.variantAttr || '') + ' ' + (row.name || row.sku || '')).toLowerCase();
  if (combined.includes('black') || combined.includes('黑色')) return '黑色';
  if (combined.includes('gold') || combined.includes('金色')) return '金色';
  if (combined.includes('silver') || combined.includes('银色')) return '银色';
  if (combined.includes('red') || combined.includes('红色')) return '红色';
  if (combined.includes('blue') || combined.includes('蓝色')) return '蓝色';
  if (combined.includes('orange') || combined.includes('橙色')) return '橙色';
  return '-';
}

function extractPieceCount(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  const m = t.match(/(\d+)\s*(pcs|pack|piece|pcs\.|pieces)/i);
  if (m) return parseInt(m[1]);
  const m2 = t.match(/(\d+)[\s-]+(pcs|pack|piece)/i);
  if (m2) return parseInt(m2[1]);
  return '-';
}

function extractSize(row) {
  const combined = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  const inchMatch = combined.match(/(\d+\.?\d*)\s*["″″in]{1,2}/i);
  const mmMatch = combined.match(/(\d+\.?\d*)\s*mm/i);
  if (inchMatch) return inchMatch[1] + '"';
  if (mmMatch) return mmMatch[1] + 'mm';
  return '-';
}

function classifyType(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  if (t.includes('long reach') || t.includes('flexible')) return '长距离柔性';
  if (t.includes('pinch off')) return 'Pinch-Off';
  if (t.includes('cv boot') || t.includes('axle')) return 'CV Boot';
  if (t.includes('ear clamp') || t.includes('crimping')) return '耳夹型';
  if (t.includes('flat band')) return '平带夹';
  if (t.includes('spring clamp') && t.includes('plier')) return '弹簧夹+钳子';
  if (t.match(/\d+\s*pc.*plier/) || t.match(/plier.*\d+\s*pc/)) return '多件套';
  if (t.includes('radiator') || t.includes('coolant')) return '散热器专用';
  return '通用型';
}

// ── Section 4: Entry analysis scores ──
function buildEntryScores(allGroups, totalUnits) {
  const cr3 = allGroups.slice(0, 3).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const cr10 = allGroups.slice(0, 10).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const top1Share = ((allGroups[0]?.parentUnits || 0) / totalUnits * 100).toFixed(1);
  return [
    ['市场规模与需求', '6/10', 60, '核心词"hose clamp pliers"月搜索46.6K，Top 20总月销约' + (totalUnits || 0).toLocaleString() + '件。市场偏中小但稳定增长，DIY汽修和工业维护双需求驱动。'],
    ['竞争格局', '8/10', 80, '极度分散，CR3=' + cr3.toFixed(1) + '%，CR10=' + cr10.toFixed(1) + '%。Top 1仅占' + top1Share + '%份额。无品牌护城河。'],
    ['供应链可行性', '8/10', 80, '钳子制造技术成熟（中国阳江/永康/义乌），起订量500-1000件，单件出厂价$1.5-$5。OEM门槛极低。'],
    ['利润空间', '7/10', 70, '售价$12-$50，制造成本$3-$16，FBA$3-$4。毛利率40-60%，净利率15-30%。多件套利润率优于单品。'],
    ['差异化空间', '7/10', 70, '品类同质化严重（均为红黑配色+D形手柄），但品牌包装、视频教程、场景化套装和专利设计可形成壁垒。'],
    ['进入门槛', '8/10', 80, '无专利风险，无合规壁垒（非食品接触/非带电），启动资金$3,000-8,000可完成首批备货+FBA。'],
    ['时间窗口', '7/10', 70, '品类尚无品牌化趋势，头部品牌未做A+内容。建议3-6个月内完成上架和首批Vine评论积累。'],
    ['综合进入性评分', '7.3/10', 73, '高进入性 · 低风险 · 低投入。核心竞争力：多件套组合+品牌包装+场景化视频内容+精准关键词矩阵。'],
  ];
}

// ── Section 5: New product filter ──
const NEW_PRODUCT_FILTER = { minUnits: 100, maxAgeMonths: 12 };

// ── Section 6: Strategy ──
function buildCompetitorComparison(allGroups) {
  return allGroups.slice(0, 5).map(g => {
    const rl = (g.ratings || 0) >= 100 ? '强' : (g.ratings || 0) >= 50 ? '中' : '弱';
    let weakness = '无A+、无视频、品牌辨识度低';
    if ((g.children || []).length < 2) weakness = '单品无变体，流量获取受限';
    let counter = '多件套+视频+A+内容超越';
    if ((g.subType || '').includes('Pinch-Off')) counter = '金属+塑料双材质覆盖';
    return { brand: g.brand, units: g.parentUnits, ratings: g.ratings, reviewLevel: rl, weakness, counter };
  });
}

// ── Section 7: SKU plans ──
function buildSkuPlans() {
  const parents = [
    {
      parent: '父体一', name: '多件套夹钳套装（对标 Toolwiz/jiouxip）',
      compBenchmark: 'Toolwiz 3Pcs $26.99(月销600+) / jiouxip 9PCS $29.98(月销400+)',
      compAdvantage: '同价多件+品牌包装+A+内容，一站式解决方案降低决策成本',
      targetAudience: 'DIY车主 / 汽车维修爱好者 / 家庭工具备货',
      positioning: '品质替代 · 同价高配', bgColor: '#f0f4ff',
      children: [
        { sku: 'SP-PL-02', name: '2Pcs 基础夹钳套装', price: 12.99, w: 0.8, cost: calcSkuCost(2, false, false, true, false), estSales: 120, desc: '入门引流款，弹簧夹钳+平带夹钳+收纳袋' },
        { sku: 'SP-PL-04', name: '4Pcs 多件套夹钳套装 ★', price: 24.99, w: 1.5, cost: calcSkuCost(4, true, false, true, true), estSales: 200, desc: '核心冲量款，长距离+弹簧夹+平带夹+Clic-R+吹塑盒' },
        { sku: 'SP-PL-06', name: '6Pcs 专业级夹钳套装 ★', price: 39.99, w: 2.5, cost: calcSkuCost(6, true, true, true, true), estSales: 80, desc: '高客单利润款，全系列+收纳盒+教程卡' },
      ],
    },
    {
      parent: '父体二', name: '长距离柔性夹钳（对标 WORKPRO/Orion）',
      compBenchmark: 'WORKPRO 27" $29.99 / Orion Motor Tech $37.99',
      compAdvantage: '同功能价格低40%，柔性轴+360°旋转头差异化',
      targetAudience: '发动机舱深处维修需求 / 专业技师',
      positioning: '差异化爆品 · 低价高配', bgColor: '#fff7ed',
      children: [
        { sku: 'SP-PL-LR', name: '27" 长距离柔性夹钳 ★', price: 18.99, w: 0.6, cost: calcSkuCost(1, true, false, false, false), estSales: 100, desc: '柔性轴+360°旋转头+弹簧夹专用' },
        { sku: 'SP-PL-LR2', name: '11" 标准长距离夹钳', price: 12.99, w: 0.5, cost: calcSkuCost(1, false, false, false, false), estSales: 80, desc: '短款入门长距离，补充低价位' },
      ],
    },
    {
      parent: '父体三', name: '场景化维修工具包（对标 Orion Motor Tech）',
      compBenchmark: 'Orion Motor Tech 34pc套装 / The Little Green Change 散热器套件',
      compAdvantage: '场景化定位+教程视频+品牌包装，精准匹配搜索词',
      targetAudience: 'DIY汽车冷却系统维修 / 燃油管更换用户',
      positioning: '场景溢价 · 精准转化', bgColor: '#f5f3ff',
      children: [
        { sku: 'SP-PL-CS', name: '散热器维修工具包 ★', price: 34.99, w: 2.0, cost: calcSkuCost(4, true, false, true, true), estSales: 60, desc: '夹钳+温度计+漏斗+测试纸+收纳箱' },
        { sku: 'SP-PL-FL', name: '燃油管维修工具包', price: 29.99, w: 1.8, cost: calcSkuCost(3, false, false, true, true), estSales: 50, desc: '燃油管夹钳+接头拆卸工具+收纳盒' },
      ],
    },
    {
      parent: '父体四', name: '品牌旗舰套装（无直接对标）',
      compBenchmark: '无直接对标（品类品牌化空白）',
      compAdvantage: '品牌锚点+全套解决方案+视频教程，拉高品牌认知',
      targetAudience: '品牌忠诚用户 / 送礼 / 专业工坊采购',
      positioning: '品牌旗舰 · 锚定高端', bgColor: '#fffbeb',
      children: [
        { sku: 'SP-PL-09', name: '9Pcs 终极软管维修套装 ★', price: 49.99, w: 3.5, cost: calcSkuCost(9, true, true, true, true), estSales: 40, desc: '全系夹钳+视频教程+品牌证书+收纳箱' },
      ],
    },
  ];

  // Compute profit metrics
  const { getFbaFee } = require('../engine/helpers');
  const flat = [];
  parents.forEach(p => {
    p.children.forEach(c => {
      const fba = getFbaFee(c.w);
      const platformFee = c.price * 0.15;
      const returnLoss = c.price * 0.03;
      const storageFee = c.price * 0.03;
      const ship = c.w * 0.454 * 10 / RATE;
      const profit = c.price - platformFee - returnLoss - storageFee - fba - ship - c.cost;
      flat.push({ ...c, fba, platformFee, returnLoss, storageFee, ship, profit, margin: profit / c.price });
    });
  });
  return { parents, flat };
}

// ── Section 1: Column definitions ──
// Each column: { header, width, render(row, ctx) }
// ctx provides: $N, $P, $D, helpers, asinKeywords, reviewSummaries, parentColorMap, config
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
    { header: '类型', width: 10, render: (r) => classifyType(r) },
    { header: '价格', width: 8, render: (r) => H.$P(r.price), align: 'right' },
    { header: '单价', width: 6, render: (r) => { const pc = extractPieceCount(r); return (typeof pc === 'number' && pc > 0 && r.price > 0) ? '$' + (r.price / pc).toFixed(2) : '-'; }, align: 'right' },
    { header: '上架日期', width: 10, render: (r) => H.$D(r.date || r.parentListingDate) },
    { header: 'BSR排名', width: 14, type: 'bsr' },
    { header: '父体月销', width: 10, type: 'parentUnits', align: 'right' },
    { header: '子体月销', width: 8, render: (r) => r.units || '-', align: 'right' },
    { header: '子体月销额', width: 10, render: (r) => r.sales ? '$' + H.$N(r.sales) : '-', align: 'right' },
    { header: 'FBA费', width: 7, render: (r) => (r.fba || 2.93).toFixed(2), align: 'right' },
    { header: '评分/评价', width: 10, render: (r) => (r.rating || '-') + ' / ' + H.$N(r.ratings) },
    { header: '颜色', width: 6, render: (r) => extractColor(r) },
    { header: '好评总结', width: 12, type: 'reviewGood' },
    { header: '差评总结', width: 12, type: 'reviewBad' },
    { header: '使用场景', width: 10, type: 'reviewScene' },
    { header: '目标人群', width: 10, type: 'reviewAudience' },
    { header: '关键词#1', width: 14, type: 'keyword', kwIndex: 0 },
    { header: '关键词#2', width: 14, type: 'keyword', kwIndex: 1 },
    { header: '关键词#3', width: 14, type: 'keyword', kwIndex: 2 },
  ];
}

// ── Section 2: Category Landscape ──
function buildTypeRows(allGroups, totalUnits) {
  const typeMap = {};
  allGroups.forEach(g => {
    const t = g.subType || classifyGroup(g.title);
    if (!typeMap[t]) typeMap[t] = { count: 0, units: 0, brands: new Set(), prices: [] };
    typeMap[t].count++; typeMap[t].units += g.parentUnits; typeMap[t].brands.add(g.brand); typeMap[t].prices.push(g.price);
  });
  return Object.entries(typeMap).sort((a, b) => b[1].units - a[1].units).slice(0, 8).map(([t, d]) => {
    const share = (d.units / totalUnits * 100).toFixed(1);
    const pMin = Math.min(...d.prices.filter(Boolean));
    const pMax = Math.max(...d.prices.filter(Boolean));
    let feat = '基础品类';
    if (t.includes('Multi-Piece')) feat = '主力品类，竞争最激烈';
    else if (t.includes('Long Reach')) feat = '差异化品类，高利润';
    else if (t.includes('Spring Clamp')) feat = '捆绑销售，高客单价';
    else if (t.includes('Pinch-Off')) feat = '低价走量，入门级';
    else if (t.includes('Ear Clamp')) feat = '垂直细分，蓝海';
    else if (t.includes('CV Boot')) feat = '场景专属，小众高粘性';
    return { type: t, count: d.count, brands: [...d.brands].slice(0, 3).join(', '), priceRange: '$' + pMin.toFixed(2) + '-$' + pMax.toFixed(2), share: '~' + share + '%', feature: feat };
  });
}

// ── New product card strategies ──
function getNewProductStrategy(st) {
  if (st.includes('Long Reach')) return '长距离柔性设计解决发动机舱深处夹钳拆装痛点，差异化功能支撑溢价。';
  if (st.includes('Pinch-Off')) return '低价走量策略，塑料夹钳制造成本极低，$10以下吸引DIY入门用户。';
  if (st.includes('Ear Clamp')) return '耳夹专用工具垂直深耕，精准匹配特定维修场景需求。';
  return '多件套组合提供一站式解决方案，降低买家决策成本。';
}
function getNewProductInsight(childCount) {
  if (childCount >= 3) return '多变体策略通过多价格点覆盖不同消费层级，比单变体获得更多搜索曝光和交叉销售。';
  return '证明多件套+精准场景定位+快速评论积累是新品成长的核心公式。';
}

// ── Seed keyword for auto-discovery (used by fetch_keywords_aba.js --seed) ──
// The keyword_research MCP tool discovers related keywords from this seed,
// eliminating the need to maintain a hardcoded keyword list.
const SEED_KEYWORD = 'hose clamp pliers';

// ── Keyword list for Section 3 (fallback if auto-discovery unavailable) ──
const KEYWORD_LIST = [
  'hose clamp pliers', 'hose clamp tool', 'hose clamp pliers set',
  'hose pinch off pliers', 'long reach hose clamp pliers', 'spring clamp pliers',
  'radiator hose clamp pliers', 'hose clamp removal tool', 'ear clamp pliers',
  'cv boot clamp pliers', 'fuel line clamp pliers', 'hose clamp crimping tool',
];

// ── Market keyword competition metadata (fallback, now auto-derived from keyword_research) ──
const MARKET_KEYWORD_META = {
  'hose clamp pliers':            { spr: 28, bid: 1.15, competition: '中高 · 分散',     topBrands: 'Toolwiz, DURATECH, jiouxip',       cpr: 28 },
  'hose clamp tool':              { spr: 22, bid: 1.08, competition: '中 · 多品牌',       topBrands: 'Orion Motor Tech, WORKPRO, BETOOLL', cpr: 22 },
  'hose clamp pliers set':        { spr: 15, bid: 1.25, competition: '中 · 套装为主',     topBrands: 'jiouxip, ppkbbeb, Saker',           cpr: 15 },
  'hose pinch off pliers':        { spr: 11, bid: 0.82, competition: '中低 · 长尾',       topBrands: 'BILITOOLS, OBTANIM, LIBRATON',     cpr: 11 },
  'long reach hose clamp pliers': { spr: 9,  bid: 1.32, competition: '中低 · 专业需求',   topBrands: 'Toolwiz, Orion Motor Tech, WORKPRO', cpr: 9  },
  'spring clamp pliers':          { spr: 6,  bid: 1.28, competition: '低 · 蓝海',         topBrands: 'Toolwiz, SEKSUALA',                 cpr: 6  },
  'radiator hose clamp pliers':   { spr: 8,  bid: 0.98, competition: '中低 · 场景细分',   topBrands: 'The Little Green Change, Orion Motor Tech', cpr: 8 },
  'hose clamp removal tool':      { spr: 10, bid: 0.95, competition: '中低 · 功能搜索',   topBrands: 'Alkrsxi, Aleric, DURATECH',         cpr: 10 },
  'ear clamp pliers':             { spr: 7,  bid: 0.78, competition: '低 · 蓝海',         topBrands: 'AKIHISA, SPEEDWOX, Seept',          cpr: 7  },
  'cv boot clamp pliers':         { spr: 8,  bid: 0.88, competition: '中低 · 垂直场景',   topBrands: 'Alpha Rider, ReluxGo',              cpr: 8  },
  'fuel line clamp pliers':       { spr: 6,  bid: 0.92, competition: '低 · 蓝海',         topBrands: 'TOOLEAGUE, ESreake',                cpr: 6  },
  'hose clamp crimping tool':     { spr: 5,  bid: 0.75, competition: '低 · 蓝海',         topBrands: 'SPEEDWOX, AKIHISA',                 cpr: 5  },
};

module.exports = {
  // ── Metadata ──
  name: 'Hose Clamp Pliers',
  productKey: 'hose_clamp_pliers',
  outputName: 'Amazon Hose Clamp Pliers 竞品调研报告',
  reportDate: '2026-06-17',
  reportDesc: '数据来源：Seller Sprite MCP API | 站点：Amazon US | 月份：近30天 | BSR类目交叉验证',
  rate: RATE,

  // ── Data sources (relative to Competitive Analysis dir) ──
  data: {
    allGroupsFile: 'all_groups_data_hose_clamp_pliers.json',
    reviewFile: 'review_summaries_hose_clamp_pliers.json',
    asinKeywordsFile: 'asin_keywords_hose_clamp_pliers.json',
    keywordDataFile: 'keyword_data_hose_clamp_pliers.json',
    cacheDir: 'img_cache_hose_clamp_pliers',
  },

  // ── Field mappings (legacy → canonical, if any) ──
  // Hose clamp pliers data already uses canonical names, so no remapping needed
  parentFieldMap: {},
  childFieldMap: {},

  // ── Product-specific helpers ──
  helpers: {
    classifyGroup,
    classifyType,
    extractColor,
    extractPieceCount,
    extractSize,
    calcSkuCost,
  },

  // ── Section generators (functions called by engine) ──
  buildColumns,
  buildEntryScores,
  buildSkuPlans,
  buildCompetitorComparison,
  buildTypeRows,
  getNewProductStrategy,
  getNewProductInsight,

  // ── Section configs ──
  newProductFilter: NEW_PRODUCT_FILTER,
  seedKeyword: SEED_KEYWORD,
  keywordList: KEYWORD_LIST,
  marketKeywordMeta: MARKET_KEYWORD_META,

  // ── Section descriptions ──
  section1: {
    title: '市场概览 — Hose Clamp Pliers 品类全景',
    intro: 'Hose Clamp Pliers（软管夹钳）是汽车维修、水管维护和工业管道领域的专用工具，用于安装/拆卸各类软管夹（弹簧夹、耳夹、扁平带夹、卡环等）。本报告覆盖 Amazon US 站该品类下所有相关产品类型，通过关键词搜索+BSR类目交叉验证确保竞品无遗漏。',
  },

  section6: {
    phases: [
      { name: 'Phase 1 上线', time: '第1-2周', action: '4-5 SKU核心款（多件套+长距离+入门+场景化），价格$12.99-$49.99', goal: '快速占位，月销50-100', color: '#fef2f2' },
      { name: 'Phase 2 差异化', time: '第3-6周', action: '品牌包装+A+视频+Vine评论+精准关键词广告', goal: '建立品牌辨识度，溢价15-25%', color: '#fffbeb' },
      { name: 'Phase 3 扩量', time: '第7-12周', action: '场景化套装（冷却系统工具包等）+ 新增2-3个专利款', goal: '覆盖蓝海长尾词，月销300+', color: '#f0fdf4' },
      { name: 'Phase 4 品牌化', time: '第13-24周', action: '品牌旗舰店+多品类矩阵（夹钳+扳手+检测工具）', goal: '建立品牌护城河，月销1000+', color: '#e3f2fd' },
    ],
  },

  // ── Section 3 keyword summary template ──
  keywordSummaryTemplate: function(kwData, blueKwCount, lowCprCount) {
    const H = require('../engine/helpers');
    return '【总结】"hose clamp pliers" 月搜索 ' + H.HR(H.$N(kwData[0].searches)) + '，ABA排名 #' + H.HR(H.$N(kwData[0].abaRank)) + '，SPR=' + H.HR('28') + ' 进入难度中等，是品类核心大词。"spring clamp pliers" SPR=' + H.HG('6') + ' 是蓝海机会。整体 CPC $0.75-1.32，广告成本可控。蓝海关键词（SPR<10）有 ' + H.HR(blueKwCount + '个') + '，CPR<10 的有 ' + H.HR(lowCprCount + '个') + '，适合新品低成本切入。建议优先布局 "spring clamp pliers"、"fuel line clamp pliers"、"ear clamp pliers" 三个蓝海长尾词。';
  },
};

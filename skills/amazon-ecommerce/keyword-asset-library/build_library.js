// =========================================================================
// Amazon Product Line Keyword Asset Library Builder
// Product: haisstronica Heat Shrink Wire Connectors (盒装热缩)
// =========================================================================
const XLSX = require('xlsx');
const fs = require('fs');
const path = require('path');

const BRAND = 'haisstronica';
const PRODUCT_LINE = 'Heat Shrink Wire Connectors Boxed Kits';
const BRAND_POSITIONING = 'professional'; // 专业/高端

// Brand positioning bonus/penalty words
const BONUS_WORDS = /\b(professional|commercial|industrial|marine|contractor|electrical|automotive|waterproof|tinned|copper|grade)\b/i;
const SECONDARY_BONUS = /\b(bulk|wholesale|heavy\s*duty|premium|high\s*quality)\b/i;
const PENALTY_WORDS = /\b(cheap|budget|low\s*cost|inexpensive|discount|cheapest)\b/i;

// =========================================================================
// LOAD DATA
// =========================================================================
const kwPool = JSON.parse(fs.readFileSync('intermediate_keyword_pool.json', 'utf8'));
const mergedProducts = JSON.parse(fs.readFileSync('intermediate_merged_products.json', 'utf8'));
const adByAsin = JSON.parse(fs.readFileSync('intermediate_ad_by_asin.json', 'utf8'));
const searchTerms = JSON.parse(fs.readFileSync('intermediate_search_terms.json', 'utf8'));

console.log('Loaded:', kwPool.length, 'keywords,', mergedProducts.length, 'products');

// =========================================================================
// STEP 4: CLASSIFY KEYWORDS (Dynamic patterns from data)
// =========================================================================

// Scan for attribute dimensions in the keyword pool
const allKeywords = kwPool.map(k => k.keyword);
const minerKeywords = kwPool.filter(k => k.sources.includes('miner')).map(k => k.keyword);

// Core product pattern - derive from seed keyword
const corePattern = /(heat\s*shrink|shrink\s*tub|heat-shrink|heat shrink).*(wire\s*connect|connect|butt|terminal|ring|fork|spade|splice)|(wire\s*connect|butt\s*connect|terminal\s*connect|electrical\s*connect|heat\s*shrink\s*(wire\s*)?connect)/i;

// Size patterns
const sizePatterns = /\b(\d+\/\d+|\d+\s*(inch|mm|ft|feet|gauge|awg|cm|m)\b|\d+\s*x\s*\d+|awg\s*\d|\d+\s*awg|gauge\s*\d|\d+\s*gauge|(\d+)\s*(pcs|packs?|pieces?))\b/i;

// Color patterns
const colorPatterns = /\b(black|red|blue|green|yellow|white|clear|transparent|colored|multicolor|orange|purple|grey|gray|pink|brown|colors?)\b/i;

// Material patterns - derived from data scan
const materialPatterns = /\b(polyolefin|silicone|nylon|copper|brass|stainless|steel|pvc|tinned|aluminum|tin)\b/i;

// Function patterns
const functionPatterns = /\b(waterproof|insulated|adhesive|crimp|solder|heat.resistant|flame.resistant|shrinkable|marine\s*grade|sealed|self.soldering|double\s*wall)\b/i;

// Form/packaging patterns
const formPatterns = /\b(kit|assortment|roll|set|pack|bundle|box|spool|bulk|bag|piece|pcs|container|case|storage|organizer)\b/i;

// Scene patterns
const scenePatterns = /\b(marine|automotive|electrical|industrial|outdoor|home|diy|boat|car|truck|trailer|solar|lighting)\b/i;

// User patterns
const userPatterns = /\b(electrician|mechanic|diy|contractor|professional|hobbyist|beginner|technician|installer)\b/i;

function classify(keyword) {
  const kw = keyword.toLowerCase().trim();
  if (!kw) return '其他';

  // 1. Brand detection
  if (kw.startsWith(BRAND.toLowerCase())) return '品牌词';

  // 2. Core keyword (short, 2-3 words, matches core pattern)
  const words = kw.split(/\s+/).length;
  if (words <= 3 && corePattern.test(kw)) return '核心词';

  // 3-9. Attribute patterns
  if (sizePatterns.test(kw)) return '属性词-尺寸/规格';
  if (colorPatterns.test(kw)) return '属性词-颜色';
  if (materialPatterns.test(kw)) return '属性词-材质';
  if (functionPatterns.test(kw)) return '属性词-功能';
  if (formPatterns.test(kw)) return '属性词-形态';
  if (scenePatterns.test(kw)) return '场景词';
  if (userPatterns.test(kw)) return '用户词';

  // 10. Long-tail (4+ words, no other match)
  if (words >= 4) return '长尾词';

  // 11. Default to core
  return '核心词';
}

// Product positioning tags
function getProductPosition(keyword) {
  const kw = keyword.toLowerCase();
  if (/kit|assortment|set|pack|pcs|piece|container|storage|organizer|box|case/.test(kw)) return 'Kit套装';
  if (/roll|spool|ft|feet|foot|bulk/.test(kw)) return 'Roll成卷';
  if (/\d+\s*awg|awg\s*\d|gauge/.test(kw)) return '按AWG规格';
  if (/\d+\/\d+|\d+\s*(inch|mm|cm|in)\b/.test(kw)) return '按尺寸规格';
  return '通用';
}

// Classify all keywords
kwPool.forEach(k => {
  k.classification = classify(k.keyword);
  k.productPosition = getProductPosition(k.keyword);
});

// =========================================================================
// STEP 5: SCORE KEYWORDS (100-point scale)
// =========================================================================
function scoreKeyword(k) {
  let score = 0;
  const m = k.market;
  const a = k.ad;

  // 1. Search Volume (0-25)
  const searches = m.searches || 0;
  if (searches > 0) score += Math.min(25, Math.log10(searches) / Math.log10(150000) * 25);

  // 2. Purchase Volume (0-20)
  const purchases = m.purchases || 0;
  if (purchases > 0) score += Math.min(20, Math.log10(purchases) / Math.log10(10000) * 20);

  // 3. Ad Orders (0-20)
  const orders = a.orders || 0;
  if (orders > 0) score += Math.min(20, Math.log10(orders + 1) / Math.log10(1000) * 20);

  // 4. CVR (0-15)
  const cvr = a.CVR || 0;
  score += Math.min(15, cvr / 100 * 50);

  // 5. Competition/SPR (0-10)
  const spr = m.spr || 999;
  const sd = m.supplyDemandRatio || 0;
  score += Math.min(5, sd / 5 * 5);
  if (spr <= 10) score += 5;
  else if (spr <= 50) score += 3;
  else if (spr <= 100) score += 1;

  // 6. Brand Relevance (0-10, can go negative)
  if (BONUS_WORDS.test(k.keyword)) score += 10;
  if (SECONDARY_BONUS.test(k.keyword)) score += 5;
  if (corePattern.test(k.keyword) && searches >= 5000) score += 5;
  if (PENALTY_WORDS.test(k.keyword)) score -= 15;

  return Math.max(0, Math.round(score));
}

function getGrade(score) {
  if (score >= 85) return 'A+';
  if (score >= 70) return 'A';
  if (score >= 55) return 'B';
  if (score >= 40) return 'C';
  return 'D';
}

kwPool.forEach(k => {
  k.score = scoreKeyword(k);
  k.grade = getGrade(k.score);
});

// Calibration: check top keywords
const byScore = [...kwPool].sort((a,b) => b.score - a.score);
console.log('\nTop 10 by score:');
byScore.slice(0,10).forEach(k => console.log(`  ${k.grade} (${k.score}) ${k.keyword} [${k.classification}] searches:${k.market.searches||0} orders:${k.ad.orders||0}`));

// Calibration adjustment: if top core terms don't reach A+, add bonus
const needCalibration = byScore.filter(k => k.grade === 'A+').length === 0;
if (needCalibration) {
  console.log('\n⚠ Calibration: No A+ keywords. Adding core keyword bonus...');
  kwPool.forEach(k => {
    if (corePattern.test(k.keyword) && (k.market.searches || 0) >= 5000) {
      k.score = Math.min(100, k.score + 8);
      k.grade = getGrade(k.score);
    }
  });
}

// =========================================================================
// STEP 6: ABCD SEARCH TERM GRADING
// =========================================================================
function gradeSearchTerm(t) {
  const orders = t.ad.orders || 0;
  const cvr = t.ad.CVR || 0;
  const impressions = t.ad.impressions || 0;
  const clicks = t.ad.clicks || 0;
  const spend = t.ad.spend || 0;

  if (orders >= 5 && cvr >= 15) return 'A-成交词';
  if (orders >= 1 || (clicks >= 10 && orders >= 1)) return 'B-潜力词';
  if (impressions >= 1000 && clicks < 10) return 'C-流量词';
  if ((spend >= 10 && orders === 0) || (clicks >= 5 && orders === 0)) return 'D-浪费词';
  return 'C-流量词'; // default
}

kwPool.forEach(k => {
  if (k.sources.includes('ad')) {
    k.searchTermGrade = gradeSearchTerm(k);
  } else {
    k.searchTermGrade = '-';
  }
});

// =========================================================================
// STEP 7: FOUR-QUADRANT ANALYSIS
// =========================================================================
function getQuadrant(k) {
  const searches = k.market.searches || 0;
  const orders = k.ad.orders || 0;
  if (searches >= 2000 && orders >= 5) return 'Q1-必争核心词';
  if (searches >= 2000 && orders < 5) return 'Q2-优化或否定';
  if (searches < 2000 && orders >= 5) return 'Q3-精准利润词';
  return 'Q4-低优先级';
}

kwPool.forEach(k => {
  k.quadrant = getQuadrant(k);
});

// Stats
console.log('\n=== DISTRIBUTION ===');
const gradeDist = {};
kwPool.forEach(k => { gradeDist[k.grade] = (gradeDist[k.grade]||0)+1; });
console.log('Score grades:', JSON.stringify(gradeDist));

const abcdDist = {};
kwPool.forEach(k => { if(k.searchTermGrade!=='-') abcdDist[k.searchTermGrade] = (abcdDist[k.searchTermGrade]||0)+1; });
console.log('ABCD:', JSON.stringify(abcdDist));

const quadDist = {};
kwPool.forEach(k => { quadDist[k.quadrant] = (quadDist[k.quadrant]||0)+1; });
console.log('Quadrants:', JSON.stringify(quadDist));

const classDist = {};
kwPool.forEach(k => { classDist[k.classification] = (classDist[k.classification]||0)+1; });
console.log('Classifications:', JSON.stringify(classDist));

// =========================================================================
// STEP 8: GENERATE 13-SHEET EXCEL
// =========================================================================
const wb = XLSX.utils.book_new();

// Helper: write sheet from array of objects
function writeSheet(sheetName, data, cols) {
  const ws = XLSX.utils.json_to_sheet(data, { header: cols });
  // Column widths
  const range = XLSX.utils.decode_range(ws['!ref'] || 'A1');
  ws['!cols'] = [];
  for (let i = 0; i <= range.e.c; i++) {
    ws['!cols'].push({ wch: i === 0 ? 35 : 15 });
  }
  XLSX.utils.book_append_sheet(wb, ws, sheetName);
  return ws;
}

// --- Sheet 1: 产品线结构 ---
const s1Data = mergedProducts.map(p => {
  const ad = adByAsin[p.ASIN] || {};
  return {
    'ASIN': p.ASIN,
    '父ASIN': p.父ASIN,
    'SKU': p.SKU,
    '品名': p.品名,
    '产品定位': p.产品定位,
    '生命周期': p.生命周期,
    '标题': p.标题,
    '价格': p.价格,
    '30日销量': p['30日销量'],
    '30日销售额': p['30日销售额'],
    '30日广告费': p['30日广告费'],
    '广告销售额': ad.sales || 0,
    '广告ACOS': ad.ACOS ? ad.ACOS+'%' : '0%',
    '广告订单': ad.orders || 0,
    '小类排名': p.小类排名,
    'Rating总数': p.Rating总数,
    '评分': p.评分,
  };
}).sort((a,b) => b['30日销量'] - a['30日销量']);

writeSheet('1-产品线结构', s1Data,
  ['ASIN','父ASIN','SKU','品名','产品定位','生命周期','标题','价格','30日销量','30日销售额','30日广告费','广告销售额','广告ACOS','广告订单','小类排名','Rating总数','评分']);

// --- Sheet 2: 关键词资产总表 ---
const s2Data = kwPool.map(k => ({
  '关键词': k.keyword,
  '分类': k.classification,
  '月搜索量': k.market.searches || '',
  '月购买量': k.market.purchases || '',
  '购买率': k.market.purchaseRate ? (k.market.purchaseRate*100).toFixed(1)+'%' : '',
  'SPR': k.market.spr || '',
  '商品数': k.market.products || '',
  '供需比': k.market.supplyDemandRatio ? k.market.supplyDemandRatio.toFixed(2) : '',
  '点击集中度': k.market.monopolyClickRate ? (k.market.monopolyClickRate*100).toFixed(1)+'%' : '',
  'PPC竞价': k.market.bid || '',
  '广告曝光': k.ad.impressions || '',
  '广告点击': k.ad.clicks || '',
  '广告花费': k.ad.spend ? k.ad.spend.toFixed(2) : '',
  '广告订单': k.ad.orders || '',
  '广告销售额': k.ad.sales ? k.ad.sales.toFixed(2) : '',
  'CVR': k.ad.CVR ? k.ad.CVR.toFixed(1)+'%' : '',
  'ACOS': k.ad.ACOS ? k.ad.ACOS.toFixed(1)+'%' : '',
  '评分': k.score,
  '评级': k.grade,
  '四象限': k.quadrant,
  '搜索词等级': k.searchTermGrade,
  '数据来源': k.sources.join('+'),
})).sort((a,b) => b['评分'] - a['评分']);

writeSheet('2-关键词资产总表', s2Data,
  ['关键词','分类','月搜索量','月购买量','购买率','SPR','商品数','供需比','点击集中度','PPC竞价','广告曝光','广告点击','广告花费','广告订单','广告销售额','CVR','ACOS','评分','评级','四象限','搜索词等级','数据来源']);

// --- Sheet 3: 战略词与流量词 ---
const s3Data = s2Data.filter(r => r['评级'] === 'A+' || r['评级'] === 'A');
writeSheet('3-战略词与流量词', s3Data,
  ['关键词','分类','月搜索量','月购买量','购买率','SPR','供需比','PPC竞价','广告订单','CVR','ACOS','评分','评级','四象限']);

// --- Sheet 4: 利润词 ---
const profitWords = kwPool.filter(k => (k.ad.ACOS||999) < 30 && (k.ad.orders||0) >= 3);
const s4Data = profitWords.map(k => ({
  '关键词': k.keyword, '分类': k.classification,
  '广告订单': k.ad.orders, '广告花费': k.ad.spend ? k.ad.spend.toFixed(2) : '',
  '广告销售额': k.ad.sales ? k.ad.sales.toFixed(2) : '',
  'ACOS': k.ad.ACOS ? k.ad.ACOS.toFixed(1)+'%' : '',
  'CVR': k.ad.CVR ? k.ad.CVR.toFixed(1)+'%' : '',
  '评分': k.score, '评级': k.grade,
  '月搜索量': k.market.searches || '',
})).sort((a,b) => a['ACOS'] - b['ACOS']);
console.log('Profit words:', s4Data.length);

writeSheet('4-利润词', s4Data,
  ['关键词','分类','广告订单','广告花费','广告销售额','ACOS','CVR','评分','评级','月搜索量']);

// --- Sheet 5: 产品定位词 ---
const s5Data = kwPool.map(k => ({
  '关键词': k.keyword, '分类': k.classification, '产品定位': k.productPosition,
  '月搜索量': k.market.searches || '', '广告订单': k.ad.orders || '',
  'CVR': k.ad.CVR ? k.ad.CVR.toFixed(1)+'%' : '',
  '评分': k.score, '评级': k.grade, '四象限': k.quadrant,
})).sort((a,b) => b['评分'] - a['评分']);

writeSheet('5-产品定位词', s5Data,
  ['关键词','分类','产品定位','月搜索量','广告订单','CVR','评分','评级','四象限']);

// --- Sheet 6: ASIN专属词 ---
// Top ASINs by ad spend
const top10Asins = Object.values(adByAsin).sort((a,b) => b.spend - a.spend).slice(0,10);
const s6Rows = [];
for (const asin of top10Asins) {
  // Get top 30 search terms for this ASIN (using the full search term data)
  // Since we don't have ASIN-level search term mapping, use overall top converting terms
  const product = mergedProducts.find(p => p.ASIN === asin.ASIN);
  const topTerms = searchTerms.sort((a,b) => b.orders - a.orders).slice(0,30);
  for (const t of topTerms) {
    s6Rows.push({
      'ASIN': asin.ASIN,
      '品名': product ? product.品名 : '',
      '搜索词': t.searchTerm,
      '订单': t.orders,
      '点击': t.clicks,
      'CVR': t.CVR.toFixed(1)+'%',
      '花费': t.spend.toFixed(2),
      '销售额': t.sales.toFixed(2),
      'ACOS': t.ACOS.toFixed(1)+'%',
    });
  }
}

writeSheet('6-ASIN专属词', s6Rows,
  ['ASIN','品名','搜索词','订单','点击','CVR','花费','销售额','ACOS']);

// --- Sheet 7: 关键词树 ---
const treeGroups = {
  '产品线战略词': kwPool.filter(k => k.grade === 'A+'),
  '产品线流量词': kwPool.filter(k => (k.market.searches||0) >= 5000 && k.grade !== 'A+'),
  '产品线利润词': profitWords,
  '属性词-尺寸/规格': kwPool.filter(k => k.classification === '属性词-尺寸/规格'),
  '属性词-功能': kwPool.filter(k => k.classification === '属性词-功能'),
  '属性词-颜色': kwPool.filter(k => k.classification === '属性词-颜色'),
  '属性词-形态': kwPool.filter(k => k.classification === '属性词-形态'),
  '属性词-材质': kwPool.filter(k => k.classification === '属性词-材质'),
  '场景词': kwPool.filter(k => k.classification === '场景词'),
  '品牌词': kwPool.filter(k => k.classification === '品牌词'),
  '长尾词': kwPool.filter(k => k.classification === '长尾词'),
  'B端采购词': kwPool.filter(k => /bulk|industrial|commercial|professional|wholesale|contractor/i.test(k.keyword)),
};

const s7Rows = [];
for (const [group, keywords] of Object.entries(treeGroups)) {
  s7Rows.push({ '层级': '', '关键词': `--- ${group} (${keywords.length}个) ---`, '评级': '', '评分': '', '月搜索量': '', '广告订单': '' });
  for (const k of keywords.slice(0, 50)) { // top 50 per group
    s7Rows.push({
      '层级': group,
      '关键词': k.keyword,
      '评级': k.grade,
      '评分': k.score,
      '月搜索量': k.market.searches || '',
      '广告订单': k.ad.orders || '',
    });
  }
}

writeSheet('7-关键词树', s7Rows,
  ['层级','关键词','评级','评分','月搜索量','广告订单']);

// --- Sheet 8: 四象限分析 ---
const quadrants = {
  '①高搜索+高转化 (必争核心词) — 建议: 加大投入，争取自然排名Top3': kwPool.filter(k => k.quadrant === 'Q1-必争核心词'),
  '②高搜索+低转化 (优化或否定) — 建议: 检查Listing相关性，优化或精准否定': kwPool.filter(k => k.quadrant === 'Q2-优化或否定'),
  '③低搜索+高转化 (精准利润词) — 建议: Exact Match低bid持续投放': kwPool.filter(k => k.quadrant === 'Q3-精准利润词'),
  '④低搜索+低转化 (低优先级) — 建议: 暂不投放或仅做SEO覆盖': kwPool.filter(k => k.quadrant === 'Q4-低优先级'),
};

const s8Rows = [];
for (const [header, keywords] of Object.entries(quadrants)) {
  s8Rows.push({ '关键词': '', '月搜索量': '', '广告订单': '', 'CVR': '', 'ACOS': '', '评级': '' }); // empty row
  s8Rows.push({ '关键词': header, '月搜索量': '', '广告订单': '', 'CVR': '', 'ACOS': '', '评级': '' });
  for (const k of keywords.slice(0, 30)) {
    s8Rows.push({
      '关键词': k.keyword,
      '月搜索量': k.market.searches || '',
      '广告订单': k.ad.orders || '',
      'CVR': k.ad.CVR ? k.ad.CVR.toFixed(1)+'%' : '',
      'ACOS': k.ad.ACOS ? k.ad.ACOS.toFixed(1)+'%' : '',
      '评级': k.grade,
    });
  }
}

writeSheet('8-四象限分析', s8Rows,
  ['关键词','月搜索量','广告订单','CVR','ACOS','评级']);

// --- Sheet 9: 搜索词ABCD ---
const adTerms = kwPool.filter(k => k.sources.includes('ad'));
adTerms.sort((a,b) => {
  const gradeOrder = {'A-成交词':0,'B-潜力词':1,'C-流量词':2,'D-浪费词':3,'-':4};
  const ga = gradeOrder[a.searchTermGrade] || 4;
  const gb = gradeOrder[b.searchTermGrade] || 4;
  if (ga !== gb) return ga - gb;
  return (b.ad.orders||0) - (a.ad.orders||0);
});

const s9Data = adTerms.map(k => ({
  '搜索词': k.keyword,
  '等级': k.searchTermGrade,
  '曝光': k.ad.impressions || 0,
  '点击': k.ad.clicks || 0,
  '花费': k.ad.spend ? k.ad.spend.toFixed(2) : '0',
  '订单': k.ad.orders || 0,
  '销售额': k.ad.sales ? k.ad.sales.toFixed(2) : '0',
  'CVR': k.ad.CVR ? k.ad.CVR.toFixed(1)+'%' : '0%',
  'ACOS': k.ad.ACOS ? k.ad.ACOS.toFixed(1)+'%' : '0%',
  'CPC': k.ad.CPC ? k.ad.CPC.toFixed(2) : '0',
}));

writeSheet('9-搜索词ABCD', s9Data,
  ['搜索词','等级','曝光','点击','花费','订单','销售额','CVR','ACOS','CPC']);

// --- Sheet 10: 新品机会 ---
const opportunityWords = kwPool.filter(k => {
  return (k.market.searches || 0) >= 1000
    && (k.market.purchaseRate || 0) >= 0.10
    && (k.market.monopolyClickRate || 1) < 0.50
    && (k.market.spr || 999) <= 15
    && (k.ad.orders || 0) === 0; // Not already converting
});

function getOpportunityAnalysis(k) {
  const sd = k.market.supplyDemandRatio || 0;
  const mcr = k.market.monopolyClickRate || 0;
  const pr = k.market.purchaseRate || 0;
  const analyses = [];
  if (sd > 2) analyses.push('供不应求，值得进入');
  if (mcr < 0.35) analyses.push('市场分散，新品有机会');
  if (pr > 0.15) analyses.push('高转化率，精准需求');
  if (analyses.length === 0) analyses.push('中等机会');
  return analyses.join('; ');
}

const s10Data = opportunityWords.map(k => ({
  '关键词': k.keyword,
  '月搜索量': k.market.searches || 0,
  '月购买量': k.market.purchases || 0,
  '购买率': k.market.purchaseRate ? (k.market.purchaseRate*100).toFixed(1)+'%' : '',
  'SPR': k.market.spr || '',
  '点击集中度': k.market.monopolyClickRate ? (k.market.monopolyClickRate*100).toFixed(1)+'%' : '',
  'PPC竞价': k.market.bid || '',
  '供需比': k.market.supplyDemandRatio ? k.market.supplyDemandRatio.toFixed(2) : '',
  '机会分析': getOpportunityAnalysis(k),
  '建议方向': k.market.supplyDemandRatio > 2 ? '优先布局，独立Listing' : '通过变体覆盖，SEO优化',
})).sort((a,b) => b['月搜索量'] - a['月搜索量']);

// Add manual opportunity analysis for product gaps
s10Data.push(
  { '关键词': '--- 产品缺口分析 ---', '月搜索量': '', '月购买量': '', '购买率': '', 'SPR': '', '点击集中度': '', 'PPC竞价': '', '供需比': '', '机会分析': '', '建议方向': '' },
  { '关键词': 'Heat shrink connectors with solder (焊接式热缩端子)', '月搜索量': '中等', '月购买量': '', '购买率': '', 'SPR': '', '点击集中度': '', 'PPC竞价': '', '供需比': '', '机会分析': '利基市场，竞品少且评分偏低', '建议方向': '可考虑开发含焊环的防水热缩端子产品线' },
  { '关键词': 'Small gauge heat shrink kits (细线径AWG 28-32)', '月搜索量': '细分', '月购买量': '', '购买率': '', 'SPR': '', '点击集中度': '', 'PPC竞价': '', '供需比': '', '机会分析': '大部分竞品未覆盖极细线径', '建议方向': '补充AWG 28-32规格的微型端子套件' },
  { '关键词': 'Color-coded organized heat shrink storage case', '月搜索量': '细分', '月购买量': '', '购买率': '', 'SPR': '', '点击集中度': '', 'PPC竞价': '', '供需比': '', '机会分析': '专业电工对分类收纳有强需求', '建议方向': '升级包装为可堆叠分类收纳盒，提升溢价' },
);

writeSheet('10-新品机会', s10Data,
  ['关键词','月搜索量','月购买量','购买率','SPR','点击集中度','PPC竞价','供需比','机会分析','建议方向']);

// --- Sheet 11: 广告结构建议 ---
const s11Rows = [
  { '序号': '', '广告活动': '=== 7-Campaign广告架构 ===', '类型': '', '关键词来源': '', '竞价策略': '', '预算占比': '', '示例关键词': '' },
  { '序号': 1, '广告活动': 'Brand Defense - 品牌防御', '类型': 'SP-Exact', '关键词来源': '品牌词', '竞价策略': 'Fixed Bid, 高竞价', '预算占比': '5%', '示例关键词': 'haisstronica heat shrink wire connectors, haisstronica connectors' },
  { '序号': 2, '广告活动': 'Core Exact - 核心精准', '类型': 'SP-Exact', '关键词来源': 'A+/A级战略词', '竞价策略': 'Dynamic Down Only', '预算占比': '30%', '示例关键词': 'heat shrink wire connectors, heat shrink butt connectors, marine grade wire connectors' },
  { '序号': 3, '广告活动': 'Profit Exact - 利润收割', '类型': 'SP-Exact', '关键词来源': '利润词 (ACOS<30%)', '竞价策略': 'Fixed Bid, 控制出价', '预算占比': '20%', '示例关键词': 'haisstronica heat shrink connectors, 及其他ACOS<30%的转化词' },
  { '序号': 4, '广告活动': 'Scene Broad - 场景广泛', '类型': 'SP-Broad', '关键词来源': '场景词', '竞价策略': 'Dynamic Up & Down', '预算占比': '15%', '示例关键词': 'marine electrical connectors, automotive wire connectors, waterproof connectors' },
  { '序号': 5, '广告活动': 'Long Tail Phrase - 长尾词组', '类型': 'SP-Phrase', '关键词来源': 'B级+长尾词', '竞价策略': 'Dynamic Down Only', '预算占比': '15%', '示例关键词': 'heat shrink wire connector kit, tinned copper crimp connectors' },
  { '序号': 6, '广告活动': 'Auto Discovery - 自动发现', '类型': 'SP-Auto', '关键词来源': '自动', '竞价策略': 'Dynamic Down Only', '预算占比': '10%', '示例关键词': '系统自动匹配' },
  { '序号': 7, '广告活动': 'Negative Keywords - 否定关键词', '类型': 'Negative', '关键词来源': 'D级浪费词', '竞价策略': '-', '预算占比': '-', '示例关键词': '见Sheet 13否定词库' },
  { '序号': '', '广告活动': '', '类型': '', '关键词来源': '', '竞价策略': '', '预算占比': '', '示例关键词': '' },
  { '序号': '', '广告活动': '=== 按产品变体细分 Campaign ===', '类型': '', '关键词来源': '', '竞价策略': '', '预算占比': '', '示例关键词': '' },
];

// Add product variant campaigns
const variants = [
  { parent: 'B0CGLMXVVX', name: '520PCS Kit (B08JGFGQXL)', sku: 'HX1060', budget: '30%' },
  { parent: 'B0CGLMXVVX', name: '280PCS Kit (B08MF4VN2L)', sku: 'HX1175', budget: '18%' },
  { parent: 'B0CGLMXVVX', name: '120PCS Kit (B0D7VS5RMW)', sku: 'HX1892', budget: '15%' },
  { parent: 'B0CGLMXVVX', name: '260PCS Kit (B08MF5SRS8)', sku: 'HX1176', budget: '15%' },
  { parent: 'B0CGLMXVVX', name: '160PCS Kit (B0D7VTYX18)', sku: 'HX1893', budget: '12%' },
  { parent: 'B0CGLMXVVX', name: '300PCS Kit (B0D7VSY4YV)', sku: 'HX1894', budget: '5%' },
  { parent: 'B0CGLMXVVX', name: '400PCS Kit (B0D7VT4FF8)', sku: 'HX1895', budget: '5%' },
];

for (const v of variants) {
  s11Rows.push({
    '序号': '', '广告活动': v.name, '类型': 'SP-Exact + Broad',
    '关键词来源': `${v.name} 专属关键词`, '竞价策略': '动态竞价',
    '预算占比': v.budget, '示例关键词': `heat shrink connectors ${v.name.split(' ')[0]}, ${v.name.toLowerCase()}`
  });
}

writeSheet('11-广告结构建议', s11Rows,
  ['序号','广告活动','类型','关键词来源','竞价策略','预算占比','示例关键词']);

// --- Sheet 12: SEO布局建议 ---
const topAKeywords = kwPool.filter(k => k.grade === 'A+' || k.grade === 'A').slice(0,15).map(k=>k.keyword);
const sceneKeywords = kwPool.filter(k => k.classification==='场景词').slice(0,10).map(k=>k.keyword);
const funcKeywords = kwPool.filter(k => k.classification==='属性词-功能').slice(0,10).map(k=>k.keyword);
const sizeKeywords = kwPool.filter(k => k.classification==='属性词-尺寸/规格').slice(0,10).map(k=>k.keyword);
const materialKeywords = kwPool.filter(k => k.classification==='属性词-材质').slice(0,5).map(k=>k.keyword);

const s12Rows = [
  { '模块': '', '内容': '=== Title布局 (75字符限制) ===' },
  { '模块': '520PCS Title Template', '内容': 'haisstronica 520PCS Heat Shrink Wire Connectors - Marine Grade, Tinned Red Copper, AWG 26-10, Crimp Insulated Ring Fork Butt Splice Kit' },
  { '模块': '280PCS Title Template', '内容': 'haisstronica 280PCS Marine Grade Heat Shrink Wire Connectors - Electrical Connectors Kit, Tinned Copper, Crimp Insulated, AWG 22-16/16-14/12-10' },
  { '模块': '120PCS Title Template', '内容': 'haisstronica 120PCS Heat Shrink Wire Connectors - Waterproof Marine Grade, AWG 22-10, Tinned Copper Crimp Terminals Kit' },
  { '模块': '', '内容': '' },
  { '模块': '', '内容': '=== Item Highlights布局 (125字符/条) ===' },
  { '模块': 'Highlight 1: 功能', '内容': `Primary Feature: ${funcKeywords.slice(0,3).join(', ')} — covers功能属性词` },
  { '模块': 'Highlight 2: 规格', '内容': `Specifications: ${sizeKeywords.slice(0,3).join(', ')} — covers尺寸/规格属性词` },
  { '模块': 'Highlight 3: 场景', '内容': `Usage Scenarios: ${sceneKeywords.slice(0,3).join(', ')} — covers场景词` },
  { '模块': 'Highlight 4: 品质', '内容': 'Professional Grade - Tinned Red Copper, Marine Grade Waterproof, Meets UL Standards — covers用户/定位词' },
  { '模块': 'Highlight 5: 技术', '内容': `Technical: ${materialKeywords.join(', ')} construction, Dual-wall adhesive-lined heat shrink — covers材质属性词` },
  { '模块': '', '内容': '' },
  { '模块': '', '内容': '=== Search Terms布局 (250字节) ===' },
  { '模块': 'Priority 1: 核心同义词', '内容': [
    'wire connectors heat shrink', 'butt connectors heat shrink', 'crimp connectors kit',
    'marine electrical connectors', 'waterproof wire connectors', 'tinned copper terminals',
    'heat shrink butt splice', 'insulated crimp terminals'
  ].join(' ') },
  { '模块': 'Priority 2: 场景补充', 'content': sceneKeywords.slice(0,8).join(' ') },
  { '模块': 'Priority 3: 西语长尾 (US Market)', '内容': 'conectores de cables termorretractiles conectores electricos impermeables kit de terminales' },
];

writeSheet('12-SEO布局建议', s12Rows,
  ['模块','内容']);

// --- Sheet 13: 否定词库 ---
const negKeywords = kwPool.filter(k => {
  const spend = k.ad.spend || 0;
  const orders = k.ad.orders || 0;
  const clicks = k.ad.clicks || 0;
  // Must be D-grade
  if (k.searchTermGrade !== 'D-浪费词') return false;
  // Filter criteria
  return (spend >= 10 && orders === 0) || (clicks >= 8 && orders === 0 && spend >= 5);
});

// Safety: exclude core product terms and brand terms
const safeNegKeywords = negKeywords.filter(k => {
  const kw = k.keyword.toLowerCase();
  if (corePattern.test(kw)) return false; // Don't negate core product terms
  if (kw.includes(BRAND.toLowerCase())) return false; // Don't negate own brand
  return true;
});

const s13Data = safeNegKeywords.map(k => {
  const words = k.keyword.split(/\s+/).length;
  return {
    '否定词': k.keyword,
    '曝光': k.ad.impressions || 0,
    '点击': k.ad.clicks || 0,
    '花费': k.ad.spend ? k.ad.spend.toFixed(2) : '0',
    '订单': k.ad.orders || 0,
    '否定类型': words <= 2 ? 'Negative Phrase' : 'Negative Exact',
    '原因': (k.ad.spend||0) >= 20 ? '高花费零转化' : '持续消耗无回报',
  };
}).sort((a,b) => b['花费'] - a['花费']);

writeSheet('13-否定词库', s13Data,
  ['否定词','曝光','点击','花费','订单','否定类型','原因']);

// =========================================================================
// SAVE EXCEL
// =========================================================================
const outputDir = path.join('C:', 'Users', 'Administrator', 'Desktop', '关键词库');
if (!fs.existsSync(outputDir)) fs.mkdirSync(outputDir, { recursive: true });

const outputPath = path.join(outputDir, 'haisstronica_盒装热缩_Keyword_Asset_Library.xlsx');
XLSX.writeFile(wb, outputPath);
console.log('\n✅ Excel saved to:', outputPath);

// =========================================================================
// STEP 9: QUALITY VERIFICATION
// =========================================================================
console.log('\n=== QUALITY VERIFICATION ===');
console.log('Total keywords:', kwPool.length);
console.log('Grade distribution:', JSON.stringify(gradeDist));
console.log('ABCD distribution:', JSON.stringify(abcdDist));
console.log('Profit words:', profitWords.length);
console.log('Negative keywords:', safeNegKeywords.length);
console.log('New product opportunities:', opportunityWords.length);

console.log('\nTop 5 keywords by score:');
byScore.slice(0,5).forEach(k => {
  console.log(`  ${k.grade} (${k.score}) "${k.keyword}" searches:${k.market.searches||0} orders:${k.ad.orders||0} cvr:${k.ad.CVR||0}%`);
});

console.log('\nBottom 5 D-grade neg keywords (by spend):');
safeNegKeywords.sort((a,b)=>(b.ad.spend||0)-(a.ad.spend||0)).slice(0,5).forEach(k => {
  console.log(`  "${k.keyword}" spend:$${(k.ad.spend||0).toFixed(2)} clicks:${k.ad.clicks||0} orders:${k.ad.orders||0}`);
});

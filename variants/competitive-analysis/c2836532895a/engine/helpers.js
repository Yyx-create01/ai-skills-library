// Shared utilities for all report generators
const fs = require('fs');
const path = require('path');
const https = require('https');

// ── Output directory resolver ──
// Priority: --out-dir CLI arg > COMPETITIVE_ANALYSIS_OUT_DIR env > ./output
function resolveOutDir(cliOutDir) {
  if (cliOutDir) return cliOutDir;
  if (process.env.COMPETITIVE_ANALYSIS_OUT_DIR) return process.env.COMPETITIVE_ANALYSIS_OUT_DIR;
  return path.join(__dirname, '..', 'output');
}

// ── Number formatting ──
function $N(n) { return n != null ? n.toLocaleString() : '0'; }
function $P(n) { return n != null ? '$' + n.toFixed(2) : '-'; }
function $D(d) { return d || '-'; }

// ── FBA fee estimation ──
function estFba(price) {
  if (price <= 5) return 2.93; if (price <= 10) return 3.08;
  if (price <= 20) return 3.27; if (price <= 30) return 3.50; return 4.11;
}
function getFbaFee(w) {
  if (w <= 0.25) return 2.93; if (w <= 0.5) return 3.08;
  if (w <= 0.75) return 3.27; if (w <= 1) return 3.50; return 4.11;
}

// ── HTML helpers ──
function HL(text, color) { return '<span style="color:' + color + ';font-weight:bold">' + text + '</span>'; }
function HR(text) { return HL(text, '#c62828'); }
function HG(text) { return HL(text, '#16a34a'); }
function HB(text) { return HL(text, '#1565c0'); }

// ── ExcelJS rich text ──
function RT(text, bold, color) { return { text: text, font: { bold: bold !== false, size: 11, color: { argb: color || 'FF000000' } } }; }
function RTRed(text) { return RT(text, true, 'FFC62828'); }
function RTGrn(text) { return RT(text, true, 'FF16A34A'); }
function RTBlue(text) { return RT(text, true, 'FF1565C0'); }
function RTOrg(text) { return RT(text, true, 'FFE65100'); }
function RTNorm(text) { return RT(text, false, 'FF1E3A5F'); }
function RTBold(text) { return RT(text, true, 'FF1E3A5F'); }
function makeRT(arr) { return { richText: arr }; }

// ── ExcelJS styles ──
const hdr = { font: { bold: true, size: 9, color: { argb: 'FFFFFFFF' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FF1E3A5F' } }, alignment: { horizontal: 'center', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const cel = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const celNum = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { horizontal: 'center', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const celNumRight = { font: { size: 9, color: { argb: 'FF000000' } }, alignment: { horizontal: 'right', vertical: 'middle', wrapText: true }, border: { top: { style: 'thin' }, bottom: { style: 'thin' }, left: { style: 'thin' }, right: { style: 'thin' } } };
const con = { font: { bold: true, size: 11, color: { argb: 'FF000000' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFC5CAE9' } }, alignment: { vertical: 'middle', wrapText: true }, border: { top: { style: 'medium' }, bottom: { style: 'medium' }, left: { style: 'medium' }, right: { style: 'medium' } } };
const tit = { font: { bold: true, size: 14, color: { argb: 'FF1E40AF' } }, fill: { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFDBEAFE' } }, alignment: { horizontal: 'left', vertical: 'middle' }, border: { left: { style: 'medium', color: { argb: 'FF1E40AF' } } } };
const grn = { font: { size: 10, color: { argb: 'FF16A34A' }, bold: true }, alignment: { horizontal: 'center' } };
const org = { font: { size: 10, color: { argb: 'FFEA580C' }, bold: true }, alignment: { horizontal: 'center' } };
const red = { font: { size: 10, color: { argb: 'FFDC2626' }, bold: true }, alignment: { horizontal: 'center' } };
const hlCell = { font: { bold: true, size: 10, color: { argb: 'FFC62828' } } };

function writeHeader(ws, row, headers) {
  headers.forEach((h, i) => { ws.getCell(row, i + 1).value = h; ws.getCell(row, i + 1).style = hdr; });
  ws.getRow(row).height = 24;
}

// ── Image download with caching ──
function downloadImage(url, asin, cacheDir) {
  return new Promise((resolve) => {
    const fpath = path.join(cacheDir, asin + '.jpg');
    if (fs.existsSync(fpath)) { resolve(fpath); return; }
    if (!url || !url.includes('http')) { resolve(null); return; }
    const req = https.get(url, { timeout: 5000 }, (res) => {
      if (res.statusCode === 200) {
        const chunks = [];
        res.on('data', c => chunks.push(c));
        res.on('end', () => { fs.writeFileSync(fpath, Buffer.concat(chunks)); resolve(fpath); });
      } else { resolve(null); }
    });
    req.on('error', () => resolve(null));
    req.on('timeout', () => { req.destroy(); resolve(null); });
  });
}

function ensureDir(dir) { if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true }); }

// ── Data-driven entry analysis scores ──
// Returns 7-dimension score rows, all calculated from actual competitor data.
// Each row: [dimension, label, scoreNum, detailHtml]
function buildEntryScores(allGroups, totalUnits) {
  const groupCount = allGroups.length;
  const cr3 = allGroups.slice(0, 3).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const cr10 = allGroups.slice(0, 10).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const topBrand = allGroups[0]?.brand || '-';
  const avgPrice = allGroups.reduce((s, g) => s + (g.price || 0), 0) / groupCount;
  const prices = allGroups.map(g => g.price).filter(Boolean);
  const priceMin = Math.min(...prices);
  const priceMax = Math.max(...prices);
  const currentYear = new Date().getFullYear();
  const prevYear = currentYear - 1;
  const newCount = allGroups.filter(g => {
    const d = g.listingDate || '';
    return d && (d.includes(String(currentYear)) || d.includes(String(prevYear)));
  }).length;
  const newPct = groupCount > 0 ? (newCount / groupCount * 100) : 0;
  const top10AvgReviews = allGroups.slice(0, 10).reduce((s, g) => s + (g.ratings || 0), 0) / Math.min(10, groupCount);
  const allAvgReviews = allGroups.reduce((s, g) => s + (g.ratings || 0), 0) / groupCount;
  const brands = new Set(allGroups.map(g => g.brand).filter(Boolean));
  const brandDiversity = groupCount > 0 ? brands.size / groupCount : 0;

  let marketScore, marketLabel, marketDetail;
  if (totalUnits >= 20000) { marketScore = 85; marketLabel = '8.5';
    marketDetail = '品类月总销量 ' + (totalUnits / 1000).toFixed(1) + 'k 件，市场规模充足。' + groupCount + ' 个活跃父体，集中度低（CR3=' + cr3.toFixed(1) + '%），市场分散，新品有进入机会。'; }
  else if (totalUnits >= 10000) { marketScore = 78; marketLabel = '7.8';
    marketDetail = '品类月总销量 ' + (totalUnits / 1000).toFixed(1) + 'k 件，中等规模。' + groupCount + ' 个活跃父体，集中度低（CR3=' + cr3.toFixed(1) + '%），细分品类仍有增长空间。'; }
  else if (totalUnits >= 5000) { marketScore = 70; marketLabel = '7.0';
    marketDetail = '品类月总销量 ' + totalUnits.toLocaleString() + ' 件，属于中小品类。' + groupCount + ' 个活跃父体，集中度低（CR3=' + cr3.toFixed(1) + '%），头部天花板有限，需差异化切入。'; }
  else { marketScore = 62; marketLabel = '6.2';
    marketDetail = '品类月总销量仅 ' + totalUnits.toLocaleString() + ' 件，市场较小。' + groupCount + ' 个活跃父体，务必评估扩张可能性。'; }

  let compScore, compLabel, compDetail;
  if (cr3 < 20) { compScore = 85; compLabel = '8.5';
    compDetail = 'CR3=' + cr3.toFixed(1) + '%（头部集中度极低），CR10=' + cr10.toFixed(1) + '%。' + brands.size + ' 个品牌竞争，品牌高度分散，无垄断者。'; }
  else if (cr3 < 35) { compScore = 75; compLabel = '7.5';
    compDetail = 'CR3=' + cr3.toFixed(1) + '%，CR10=' + cr10.toFixed(1) + '%。' + brands.size + ' 个品牌竞争，头部有初步集中但未形成垄断。'; }
  else if (cr3 < 50) { compScore = 65; compLabel = '6.5';
    compDetail = 'CR3=' + cr3.toFixed(1) + '%，CR10=' + cr10.toFixed(1) + '%。头部品牌 ' + topBrand + ' 占 ' + cr3.toFixed(1) + '% 份额，竞争格局中等集中。'; }
  else { compScore = 50; compLabel = '5.0';
    compDetail = 'CR3=' + cr3.toFixed(1) + '%（高度集中），CR10=' + cr10.toFixed(1) + '%。头部品牌 ' + topBrand + ' 主导市场，新进入者需强力差异化。'; }

  let supplyScore, supplyLabel, supplyDetail;
  if (groupCount >= 20) { supplyScore = 80; supplyLabel = '8.0';
    supplyDetail = groupCount + ' 个活跃竞品证明供应链成熟，1688 可找到多家供应商。建议联系 3-5 家比价确认 MOQ 和定制能力。'; }
  else if (groupCount >= 10) { supplyScore = 72; supplyLabel = '7.2';
    supplyDetail = groupCount + ' 个竞品表明供应链可行。建议通过 1688 多渠道比价，确认供应商产能和品控能力。'; }
  else { supplyScore = 65; supplyLabel = '6.5';
    supplyDetail = '仅 ' + groupCount + ' 个竞品，供应链可能不够透明。需花更多精力寻找和验证供应商。'; }

  let profitScore, profitLabel, profitDetail;
  const priceSpread = priceMax / Math.max(priceMin, 1);
  if (avgPrice >= 20 && priceSpread >= 2.5) { profitScore = 80; profitLabel = '8.0';
    profitDetail = '市场均价 $' + avgPrice.toFixed(2) + '，价格带 $' + priceMin.toFixed(2) + '-$' + priceMax.toFixed(2) + '（' + priceSpread.toFixed(1) + 'x 价差），利润空间充足，多价格带可布局。'; }
  else if (avgPrice >= 12) { profitScore = 73; profitLabel = '7.3';
    profitDetail = '市场均价 $' + avgPrice.toFixed(2) + '，价格带 $' + priceMin.toFixed(2) + '-$' + priceMax.toFixed(2) + '。毛利率预估 40-55%，具体需根据 1688 实际报价核算。'; }
  else { profitScore = 62; profitLabel = '6.2';
    profitDetail = '市场均价仅 $' + avgPrice.toFixed(2) + '（$' + priceMin.toFixed(2) + '-$' + priceMax.toFixed(2) + '），低客单价品类需走量取胜，单品毛利空间有限。'; }

  let diffScore, diffLabel, diffDetail;
  const lowReviewPct = allGroups.filter(g => (g.ratings || 0) < 100).length / groupCount * 100;
  if (allAvgReviews < 100 && brandDiversity > 0.6) { diffScore = 82; diffLabel = '8.2';
    diffDetail = Math.round(lowReviewPct) + '% 竞品评论数 < 100，评论壁垒低。品牌高度分散（' + brands.size + ' 个品牌/' + groupCount + ' 个父体），品牌包装+A+内容+场景化定位有明确差异化空间。'; }
  else if (allAvgReviews < 300) { diffScore = 72; diffLabel = '7.2';
    diffDetail = Math.round(lowReviewPct) + '% 竞品评论数 < 100。品牌较分散，新品通过品牌化包装+内容营销可获得差异化优势。'; }
  else { diffScore = 60; diffLabel = '6.0';
    diffDetail = '平均评论数 ' + Math.round(allAvgReviews) + ' 条，部分竞品已建立评论壁垒。差异化需更深入的产品创新而非仅包装优化。'; }

  let barrierScore, barrierLabel, barrierDetail;
  if (top10AvgReviews < 200) { barrierScore = 82; barrierLabel = '8.2';
    barrierDetail = 'Top 10 竞品平均仅 ' + Math.round(top10AvgReviews) + ' 条评论，评论壁垒低。无已知专利风险，供应链成熟，进入门槛低。'; }
  else if (top10AvgReviews < 500) { barrierScore = 72; barrierLabel = '7.2';
    barrierDetail = 'Top 10 竞品平均 ' + Math.round(top10AvgReviews) + ' 条评论，存在一定评论壁垒但可通过 Vine+促销在 6 个月内追赶。'; }
  else if (top10AvgReviews < 1000) { barrierScore = 60; barrierLabel = '6.0';
    barrierDetail = 'Top 10 竞品平均 ' + Math.round(top10AvgReviews) + ' 条评论（中度壁垒）。需计划 Vine+促销快速积累评论，预计 6-12 个月可达到竞争水平。'; }
  else { barrierScore = 45; barrierLabel = '4.5';
    barrierDetail = 'Top 10 竞品平均 ' + Math.round(top10AvgReviews) + ' 条评论（高度壁垒）。新品需较长时间和较高预算建立评论基础。'; }

  let windowScore, windowLabel, windowDetail;
  const newWithSales = allGroups.filter(g => {
    const d = g.listingDate || '';
    const isNew = d && (d.includes(String(currentYear)) || d.includes(String(prevYear)));
    return isNew && g.parentUnits >= 100;
  }).length;
  if (newPct >= 30 && newWithSales >= 5) { windowScore = 78; windowLabel = '7.8';
    windowDetail = '近 18 个月有 ' + newCount + ' 个新品进入（' + Math.round(newPct) + '%），其中 ' + newWithSales + ' 个月销≥100件，市场仍有活跃进入机会。建议 6-12 个月内完成布局。'; }
  else if (newCount >= 3) { windowScore = 70; windowLabel = '7.0';
    windowDetail = '近 18 个月有 ' + newCount + ' 个新品进入（' + Math.round(newPct) + '%），其中 ' + newWithSales + ' 个达标。市场仍有窗口但竞争在加大。'; }
  else { windowScore = 60; windowLabel = '6.0';
    windowDetail = '近 18 个月仅 ' + newCount + ' 个新品，可能市场趋于饱和或进入较难。需仔细评估差异化切入点。'; }

  const compAvg = Math.round((marketScore + compScore + supplyScore + profitScore + diffScore + barrierScore + windowScore) / 7);
  const compLabel2 = (compAvg / 10).toFixed(1);
  let compDetail2;
  if (compAvg >= 75) compDetail2 = '高进入性品类 — ' + compAvg + '/100 综合评分。市场分散、门槛低、利润空间充足，建议 6 个月内启动。';
  else if (compAvg >= 65) compDetail2 = '中高进入性品类 — ' + compAvg + '/100 综合评分。有条件进入，需关注评论积累和差异化定位。';
  else compDetail2 = '中等进入性品类 — ' + compAvg + '/100 综合评分。进入需谨慎评估，建议先小批量试水验证市场反应。';

  return [
    ['市场规模与需求', marketLabel + '/10', marketScore, marketDetail],
    ['竞争格局', compLabel + '/10', compScore, compDetail],
    ['供应链可行性', supplyLabel + '/10', supplyScore, supplyDetail],
    ['利润空间', profitLabel + '/10', profitScore, profitDetail],
    ['差异化空间', diffLabel + '/10', diffScore, diffDetail],
    ['进入门槛', barrierLabel + '/10', barrierScore, barrierDetail],
    ['时间窗口', windowLabel + '/10', windowScore, windowDetail],
    ['综合进入性评分', compLabel2 + '/10', compAvg, compDetail2 + ' 关键成功因素：产品组合设计 + 品牌包装 + 内容营销。数据源：SellerSprite 竞品数据。'],
  ];
}

// ── Data-driven SKU plan recommendations ──
// Uses competitor price distribution to suggest entry price points.
// Returns { recommendations, priceStats } or null if insufficient data.
function buildRecommendedSkuPlan(allGroups, totalUnits, calcSkuCostFn) {
  const prices = allGroups.map(g => g.price).filter(p => p > 0).sort((a, b) => a - b);
  if (prices.length < 5) return null;

  const groupCount = allGroups.length;
  const avgChildren = allGroups.reduce((s, g) => s + (g.children || []).length, 0) / groupCount;
  const p10 = prices[Math.floor(prices.length * 0.1)];
  const p25 = prices[Math.floor(prices.length * 0.25)];
  const p50 = prices[Math.floor(prices.length * 0.5)];
  const p75 = prices[Math.floor(prices.length * 0.75)];
  const p90 = prices[Math.floor(prices.length * 0.9)];

  const economyPrice = Math.round(p25 * 0.9 * 100) / 100;
  const mainstreamPrice = Math.round(p50 * 100) / 100;
  const premiumPrice = Math.round(p75 * 1.05 * 100) / 100;

  // Determine if multi-pack strategy makes sense based on competitor behavior
  const hasMultiPacks = allGroups.some(g => {
    const t = (g.title || '').toLowerCase();
    return t.includes('pack') || t.includes('pcs') || t.includes('kit') || t.includes('set');
  });
  const suggestMultiPack = hasMultiPacks || avgChildren >= 2;

  const cost = calcSkuCostFn || ((pcs) => pcs * economyPrice * 0.2);
  const marketSharePct = 1 / (groupCount + 3); // conservative estimate

  const recommendations = [
    {
      parent: '父体一', name: '入门基础款',
      price: economyPrice,
      positioning: '性价比入门',
      compBenchmark: '对标市场中位数以下产品 ($' + p25.toFixed(2) + '-$' + p50.toFixed(2) + ')',
      compAdvantage: '价格优势 + 品牌包装 + A+内容',
      targetAudience: '价格敏感型买家',
      bgColor: '#f0f4ff',
      children: [
        { sku: 'SKU-01a', name: '基础款单品', price: economyPrice, w: 0.5, pcs: 1,
          cost: cost(1), estSales: Math.round(totalUnits * marketSharePct * 0.5),
          desc: '基础单品 + 品牌包装 + 说明书' }
      ],
    },
  ];

  if (suggestMultiPack) {
    recommendations.push({
      parent: '父体二', name: '进阶套装款',
      price: mainstreamPrice,
      positioning: '中端主力走量',
      compBenchmark: '对标市场中位数产品 ($' + p25.toFixed(2) + '-$' + p75.toFixed(2) + ')',
      compAdvantage: '一站式套装 + 场景化定位 + 品牌溢价',
      targetAudience: '追求性价比的进阶用户',
      bgColor: '#fff7ed',
      children: [
        { sku: 'SKU-02a', name: '2件套超值装', price: Math.round(mainstreamPrice * 1.15 * 100) / 100,
          w: 0.8, pcs: 2, cost: cost(2),
          estSales: Math.round(totalUnits * marketSharePct * 0.3),
          desc: '2件组合 + 收纳盒 + 品牌包装' },
        { sku: 'SKU-02b', name: '3件套商用装', price: Math.round(mainstreamPrice * 1.35 * 100) / 100,
          w: 1.0, pcs: 3, cost: cost(3),
          estSales: Math.round(totalUnits * marketSharePct * 0.2),
          desc: '3件组合 + 品牌包装 + 视频教程' },
      ],
    });
  }

  recommendations.push({
    parent: suggestMultiPack ? '父体三' : '父体二', name: '旗舰专业款',
    price: premiumPrice,
    positioning: '品牌锚点',
    compBenchmark: '对标市场高端产品 ($' + p75.toFixed(2) + '-$' + p90.toFixed(2) + ')',
    compAdvantage: '全功能覆盖 + 品牌旗舰定位 + 内容壁垒',
    targetAudience: '专业用户、品牌忠诚用户',
    bgColor: '#fef2f2',
    children: [
      { sku: suggestMultiPack ? 'SKU-03a' : 'SKU-02a', name: '专业旗舰套装',
        price: premiumPrice, w: 1.2, pcs: 4, cost: cost(4),
        estSales: Math.round(totalUnits * marketSharePct * 0.15),
        desc: '全功能套装 + 高级包装 + 教程视频 + A+内容' },
    ],
  });

  return {
    priceStats: { p10, p25, p50, p75, p90, avgChildren: avgChildren.toFixed(1), groupCount },
    recommendations,
    hasMultiPacks: suggestMultiPack,
    marketSharePct: (marketSharePct * 100).toFixed(1),
  };
}

// ── Data-driven competitor comparison ──
// Generates weaknesses and counter-strategies based on actual competitor data.
function buildDataDrivenComparison(allGroups) {
  const top5 = allGroups.slice(0, 5);
  const avgRating = top5.reduce((s, g) => s + (g.rating || 0), 0) / (top5.length || 1);
  const allReviews = allGroups.reduce((s, g) => s + (g.ratings || 0), 0);
  const avgReviews = allReviews / (allGroups.length || 1);
  const brandCount = new Set(allGroups.map(g => g.brand).filter(Boolean)).size;

  return top5.map((g, i) => {
    const price = g.price || 0;
    const rating = g.rating || 0;
    const ratings = g.ratings || 0;
    const hasChildren = (g.children || []).length > 1;
    const weaknesses = [];
    if (rating < 4.0) weaknesses.push('评分偏低(' + rating.toFixed(1) + '★)，可通过品质提升+售后跟进超越');
    else if (rating < 4.2) weaknesses.push('评分一般(' + rating.toFixed(1) + '★)，存在品质提升空间');
    if (price > 20 && i < 3) weaknesses.push('头部定价偏高($' + price.toFixed(2) + ')，存在性价比切入机会');
    if (!hasChildren) weaknesses.push('无变体覆盖，可通过多规格/套装扩展抢占长尾搜索');
    if (ratings < 50) weaknesses.push('评论量低(' + ratings + '条)，可通过Vine+促销快速追赶');
    else if (ratings < 100 && avgReviews > 200) weaknesses.push('评论量(' + ratings + '条)低于品类均值(' + Math.round(avgReviews) + '条)');

    // Tailored counter based on actual weaknesses
    const counters = [];
    if (rating < 4.2) counters.push('以更高品质产品+视频展示超越其评分');
    if (!hasChildren) counters.push('通过多规格变体覆盖其未触达的搜索词');
    if (ratings < 100) counters.push('6个月内通过Vine+促销在评论数上超越');
    if (price > 15 && i < 3) counters.push('以更有竞争力的价格切入，配合品牌包装建立溢价');
    if (counters.length === 0) counters.push('通过品牌包装+A+内容+视频教程建立差异化认知');

    return {
      brand: g.brand,
      units: g.parentUnits,
      ratings: ratings,
      reviewLevel: ratings >= 500 ? '强' : (ratings >= 100 ? '中' : (ratings >= 50 ? '薄弱' : '弱')),
      weakness: weaknesses.length > 0 ? weaknesses.join('；') : '暂无显著数据弱点',
      counter: counters.join('；') + '。',
    };
  });
}

// ── Data-driven new product strategy ──
// Analyzes competitive landscape and returns evidence-based strategy text.
function analyzeMarketPositioning(allGroups, totalUnits) {
  const groupCount = allGroups.length;
  const cr3 = allGroups.slice(0, 3).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const brandCount = new Set(allGroups.map(g => g.brand).filter(Boolean)).size;
  const prices = allGroups.map(g => g.price).filter(Boolean);
  const avgPrice = prices.reduce((s, p) => s + p, 0) / prices.length;
  const hasMultiPacks = allGroups.some(g => {
    const t = (g.title || '').toLowerCase();
    return t.includes('pack') || t.includes('pcs') || t.includes('kit') || t.includes('set');
  });
  const top10AvgReviews = allGroups.slice(0, 10).reduce((s, g) => s + (g.ratings || 0), 0) / Math.min(10, groupCount);

  // Determine primary strategy
  let primaryStrategy, strategyReason;
  if (cr3 < 25 && top10AvgReviews < 200) {
    primaryStrategy = '快速占位策略';
    strategyReason = 'CR3仅' + cr3.toFixed(1) + '%，Top10均评' + Math.round(top10AvgReviews) + '条，市场分散且进入壁垒低，应快速上线抢占先发优势。';
  } else if (hasMultiPacks && avgPrice > 15) {
    primaryStrategy = '多件套组合策略';
    strategyReason = '市场均价$' + avgPrice.toFixed(2) + '，' + (hasMultiPacks ? '存在' : '较少') + '套装产品，通过一站式多件套提升客单价，降低买家决策成本。';
  } else if (brandCount >= 10) {
    primaryStrategy = '差异化品牌策略';
    strategyReason = brandCount + '个品牌竞争但均未形成品牌认知，通过品牌包装+A+内容+视频建立品牌壁垒。';
  } else {
    primaryStrategy = '性价比切入策略';
    strategyReason = '市场均价$' + avgPrice.toFixed(2) + '，以价格优势+评论积累(Vine/促销)+精准长尾广告快速起量。';
  }

  return {
    primaryStrategy,
    strategyReason,
    cr3: cr3.toFixed(1),
    brandCount,
    avgPrice: avgPrice.toFixed(2),
    top10AvgReviews: Math.round(top10AvgReviews),
    recommendedTimeline: top10AvgReviews < 200 ? '6个月' : (top10AvgReviews < 500 ? '9个月' : '12个月'),
    insight: groupCount >= 20
      ? '竞争激烈但市场成熟，建议' + (hasMultiPacks ? '多件套+品牌化' : '性价比+品质') + '组合切入。'
      : groupCount >= 10
        ? '中等竞争密度，集中资源打造1-2个主力SKU，积累评论后再扩展。'
        : '竞争较少，单品切入，快速积累评论建立先发优势。',
  };
}

module.exports = {
  $N, $P, $D, estFba, getFbaFee,
  HL, HR, HG, HB,
  RT, RTRed, RTGrn, RTBlue, RTOrg, RTNorm, RTBold, makeRT,
  hdr, cel, celNum, celNumRight, con, tit, grn, org, red, hlCell,
  writeHeader, downloadImage, ensureDir, resolveOutDir,
  buildEntryScores, buildRecommendedSkuPlan, buildDataDrivenComparison,
  analyzeMarketPositioning,
};

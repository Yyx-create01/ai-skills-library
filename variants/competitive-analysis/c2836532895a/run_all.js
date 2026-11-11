// Full Pipeline Orchestrator — one command from raw data to final report
// Usage:
//   node run_all.js --src "Competitor-US-xxx.xlsx" --review-src "reviews.xlsx" --product hose_clamp_pliers
//   node run_all.js --src "data.xlsx" --review-src "reviews.xlsx" --product new_product --name "New Product" --seed "new product keyword"
//
// Flow:
//   1. Parse Excel → all_groups_data_{product}.json
//   2. Build review summaries → review_summaries_{product}.json
//   3. Discover keywords via MCP → keyword_data_{product}.json
//   4. Fetch ASIN keywords via MCP → asin_keywords_{product}.json
//   5. BSR cross-validation → bsr_new_competitors.json (finds keyword-missed competitors)
//   6. Generate HTML + Excel reports
//
// Options:
//   --src <path>          SellerSprite Excel export (required)
//   --review-src <path>   Review Excel file (optional — skips review section if omitted)
//   --product <key>       Product key, e.g. hose_clamp_pliers (required)
//   --name <string>       Product display name (for new products without config)
//   --seed <keyword>      Seed keyword for discovery (default: from config or --name)
//   --skip-keywords       Skip MCP keyword fetching (use existing JSON files)
//   --skip-reviews        Skip review summarization (use existing JSON files)
//   --skip-bsr            Skip BSR category cross-validation
//   --data-dir <dir>      Working directory (default: script dir)

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const { resolveOutDir, buildEntryScores } = require('./engine/helpers');

const DATA_DIR = __dirname;

// ── CLI args ──
function parseArgs() {
  const args = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--src' && argv[i + 1]) { args.src = argv[++i]; }
    else if (argv[i] === '--review-src' && argv[i + 1]) { args.reviewSrc = argv[++i]; }
    else if (argv[i] === '--product' && argv[i + 1]) { args.product = argv[++i]; }
    else if (argv[i] === '--name' && argv[i + 1]) { args.name = argv[++i]; }
    else if (argv[i] === '--seed' && argv[i + 1]) { args.seed = argv[++i]; }
    else if (argv[i] === '--skip-keywords') { args.skipKeywords = true; }
    else if (argv[i] === '--skip-reviews') { args.skipReviews = true; }
    else if (argv[i] === '--skip-bsr') { args.skipBsr = true; }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
    else if (argv[i] === '--out-dir' && argv[i + 1]) { args.outDir = argv[++i]; }
    else if (argv[i] === '--skip-bsr') { args.skipBsr = true; }
  }
  return args;
}

function run(cmd, label) {
  console.log(`\n${'='.repeat(60)}`);
  console.log(`  ${label}`);
  console.log(`${'='.repeat(60)}`);
  console.log(`  > ${cmd}`);
  try {
    execSync(cmd, { cwd: DATA_DIR, stdio: 'inherit', timeout: 600000 });
  } catch (e) {
    console.error(`\n  ERROR in "${label}": ${e.message}`);
    throw e;
  }
}

// ── Auto-create minimal config for new products ──
function createMinimalConfig(productKey, productName, seedKeyword) {
  const configPath = path.join(DATA_DIR, 'config', productKey + '.js');
  if (fs.existsSync(configPath)) return configPath;

  const slug = productKey.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  const configContent = `// ${slug} — Auto-generated Product Configuration
// Generated at ${new Date().toISOString().slice(0, 10)}
// Edit this file to add product-specific columns, SKU plans, strategy content.

const path = require('path');
const { buildEntryScores } = require('../engine/helpers');

const RATE = 7.25;

// ── Cost model (placeholder — update with actual 1688 costs) ──
function calcSkuCost(pcs) {
  return pcs * 2.0;
}

// ── Product-specific helpers ──
function extractPieceCount(row) {
  const t = ((row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  const m = t.match(/(\\d+)\\s*(pcs|pack|piece|pcs\\.|pieces)/i);
  return m ? parseInt(m[1]) : '-';
}

function extractSize(row) {
  const combined = ((row.name || row.sku || '') + ' ' + (row.title || '') + ' ' + (row.variantAttr || '')).toLowerCase();
  const inchMatch = combined.match(/(\\d+\\.?\\d*)\\s*["″″in]{1,2}/i);
  const mmMatch = combined.match(/(\\d+\\.?\\d*)\\s*mm/i);
  if (inchMatch) return inchMatch[1] + '"';
  if (mmMatch) return mmMatch[1] + 'mm';
  // Fallback: extract from variant attribute like "Size: 9 Inch" or "9 Inch"
  const varSize = combined.match(/(?:size[:\\s]*)?(\\d+\\.?\\d*)\\s*(?:inch|in\\.?|\\")?\\s*(?:[,\\)]|$)/i);
  if (varSize && varSize[1]) return varSize[1] + '"';
  return '-';
}

function extractColor(row) {
  const t = ((row.variantAttr || '') + ' ' + (row.name || row.sku || '') + ' ' + (row.title || '')).toLowerCase();
  // Common Amazon color map
  const colorMap = [
    ['black', '黑色'], ['silver', '银色'], ['red', '红色'], ['blue', '蓝色'],
    ['white', '白色'], ['green', '绿色'], ['gold', '金色'], ['yellow', '黄色'],
    ['orange', '橙色'], ['purple', '紫色'], ['pink', '粉色'], ['grey', '灰色'],
    ['gray', '灰色'], ['brown', '棕色'], ['chrome', '镀铬色'], ['zinc', '镀锌色'],
    ['clear', '透明'], ['stainless', '不锈钢色'], ['carbon', '碳钢色'],
  ];
  for (const [en, zh] of colorMap) {
    if (t.includes(en)) return zh;
  }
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
  if (t.includes('kit') || t.includes('set') || t.match(/\d+\s*pc/)) return '套装/多件套';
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
const KEYWORD_LIST = ['${seedKeyword}'];
const SEED_KEYWORD = '${seedKeyword}';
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
    const slug = url.replace('https://www.amazon.com/gp/bestsellers/', '').replace(/\\/$/, '');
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
  name: '${productName}',
  productKey: '${productKey}',
  outputName: 'Amazon ${productName} 竞品调研报告',
  reportDate: '${new Date().toISOString().slice(0, 10)}',
  reportDesc: '数据来源：Seller Sprite MCP API | 站点：Amazon US | 月份：近30天',
  rate: RATE,
  data: {
    allGroupsFile: 'all_groups_data_${productKey}.json',
    reviewFile: 'review_summaries_${productKey}.json',
    asinKeywordsFile: 'asin_keywords_${productKey}.json',
    keywordDataFile: 'keyword_data_${productKey}.json',
    cacheDir: 'img_cache_${productKey}',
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
    title: '市场概览 — ${productName} 品类全景',
    intro: '${productName} 品类竞品调研报告。本报告覆盖 Amazon US 站该品类下所有相关产品，通过关键词搜索+BSR类目交叉验证确保竞品无遗漏。',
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
`;

  const dir = path.dirname(configPath);
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(configPath, configContent, 'utf8');
  console.log(`\n  Created minimal config: ${configPath}`);
  console.log('  Edit this file to add product-specific columns, SKU plans, and strategy content.');
  return configPath;
}

// ── Main ──
async function main() {
  const cli = parseArgs();

  if (!cli.src || !cli.product) {
    console.error('Usage: node run_all.js --src <excel_path> --product <product_key> [options]');
    console.error('');
    console.error('Required:');
    console.error('  --src <path>          SellerSprite Excel export');
    console.error('  --product <key>       Product key (e.g. hose_clamp_pliers)');
    console.error('');
    console.error('Optional:');
    console.error('  --review-src <path>   Review Excel file');
    console.error('  --name <string>       Display name (for new products)');
    console.error('  --seed <keyword>      Seed keyword for MCP discovery');
    console.error('  --skip-keywords       Skip MCP keyword fetching');
    console.error('  --skip-reviews        Skip review summarization');
    console.error('  --data-dir <dir>      Working directory');
    process.exit(1);
  }

  const productKey = cli.product;
  const dataDir = cli.dataDir || DATA_DIR;
  const OUT_DIR = resolveOutDir(cli.outDir);
  const srcPath = path.resolve(cli.src);

  // Ensure source files exist
  if (!fs.existsSync(srcPath)) {
    console.error('Source Excel not found: ' + srcPath);
    process.exit(1);
  }
  if (cli.reviewSrc && !fs.existsSync(cli.reviewSrc)) {
    console.error('Review Excel not found: ' + cli.reviewSrc);
    process.exit(1);
  }

  // Load or create config
  let configPath = path.join(dataDir, 'config', productKey + '.js');
  if (!fs.existsSync(configPath)) {
    const productName = cli.name || productKey.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    const seedKeyword = cli.seed || productName.toLowerCase();
    console.log(`\nConfig not found for "${productKey}". Creating minimal config...`);
    configPath = createMinimalConfig(productKey, productName, seedKeyword);
  }

  const config = require(configPath);
  console.log(`\nProduct: ${config.name} (${config.productKey})`);
  console.log(`Config: ${configPath}`);
  console.log(`Source: ${srcPath}`);
  if (cli.reviewSrc) console.log(`Reviews: ${cli.reviewSrc}`);

  if (!fs.existsSync(OUT_DIR)) fs.mkdirSync(OUT_DIR, { recursive: true });

  // ═══════════════════════════════════════════════════════════
  // Step 1: Parse Excel data
  // ═══════════════════════════════════════════════════════════
  const groupsFile = path.join(dataDir, config.data.allGroupsFile);
  run(`node "${dataDir}\\build_data.js" --src "${srcPath}" --product ${productKey} --data-dir "${dataDir}"`,
    'Step 1/5: Parsing Excel data');

  // ═══════════════════════════════════════════════════════════
  // Step 2: Build review summaries
  // ═══════════════════════════════════════════════════════════
  if (cli.skipReviews) {
    console.log('\n  Skipping review summarization (--skip-reviews)');
  } else if (cli.reviewSrc) {
    const reviewFile = path.join(dataDir, config.data.reviewFile);
    run(`node "${dataDir}\\build_review_summaries.js" --review-src "${cli.reviewSrc}" --product ${productKey} --data-dir "${dataDir}"`,
      'Step 2/5: Building review summaries');
  } else {
    console.log('\n  No review source provided. Skipping review summarization.');
    console.log('  Review counts and ratings will be pulled from existing competitor data.');
    // Create minimal review file from competitor data (not hardcoded zeros)
    const reviewFile = path.join(dataDir, config.data.reviewFile);
    if (!fs.existsSync(reviewFile)) {
      const groups = JSON.parse(fs.readFileSync(groupsFile, 'utf8'));
      const emptyReviews = {};
      groups.forEach(g => {
        // Smart-detect: rating field may contain review count or star rating depending on Excel format
        // If rating > 10, it's likely a review count (star ratings are 1-5)
        const ratingVal = g.rating || 0;
        const ratingsVal = g.ratings || 0;
        let reviewCount, avgStar;
        if (ratingVal > 10) {
          // rating field contains review count (common when Excel column "评分" actually holds count)
          reviewCount = ratingVal;
          avgStar = ratingsVal > 0 && ratingsVal <= 5 ? String(ratingsVal) : 'N/A';
        } else if (ratingsVal > 10) {
          // ratings field contains review count
          reviewCount = ratingsVal;
          avgStar = ratingVal > 0 && ratingVal <= 5 ? String(ratingVal) : 'N/A';
        } else if (ratingVal > 0 && ratingVal <= 5 && ratingsVal > 0) {
          reviewCount = ratingsVal;
          avgStar = String(ratingVal);
        } else {
          reviewCount = 0;
          avgStar = 'N/A';
        }
        emptyReviews[g.parent] = {
          good: ['暂无评价数据——请提供评论数据源运行 build_review_summaries.js'],
          bad: ['暂无评价数据——请提供评论数据源运行 build_review_summaries.js'],
          scene: '未提取——需评论数据',
          audience: '未提取——需评论数据',
          reviewCount: reviewCount,
          positiveCount: 0,
          negativeCount: 0,
          avgStars: avgStar,
          childAsins: []
        };
      });
      fs.writeFileSync(reviewFile, JSON.stringify(emptyReviews, null, 2), 'utf8');
      const hasCounts = Object.values(emptyReviews).filter(r => r.reviewCount > 0).length;
      console.log(`  Created review placeholder: ${reviewFile} (${hasCounts}/${groups.length} parents have review counts from competitor data)`);
    }
  }

  // ═══════════════════════════════════════════════════════════
  // Step 3: Discover keywords via MCP
  // ═══════════════════════════════════════════════════════════
  if (cli.skipKeywords) {
    console.log('\n  Skipping keyword fetching (--skip-keywords)');
  } else {
    const seed = cli.seed || config.seedKeyword || config.name.toLowerCase();
    const kwOutFile = path.join(dataDir, config.data.keywordDataFile);
    // Auto-detect dominant category node from competitor data
    // Maps Amazon BSR URL slugs to human-readable category names for node resolution
    const SLUG_TO_NAME = {
      'hi': 'Tools & Home Improvement', 'automotive': 'Automotive',
      'industrial': 'Industrial & Scientific', 'sporting-goods': 'Sports & Outdoors',
      'garden': 'Garden & Outdoor', 'kitchen': 'Kitchen & Dining',
      'office-products': 'Office Products', 'electronics': 'Electronics',
      'beauty': 'Beauty & Personal Care', 'pet-supplies': 'Pet Supplies',
      'toys-and-games': 'Toys & Games', 'baby-products': 'Baby',
      'health-personal-care': 'Health & Personal Care', 'home-garden': 'Home & Garden',
      'lawn-garden': 'Patio, Lawn & Garden', 'arts-crafts': 'Arts, Crafts & Sewing',
      'sports-outdoors': 'Sports & Outdoors',
    };
    let nodeHint = '';
    const groupsFile = path.join(dataDir, config.data.allGroupsFile);
    if (fs.existsSync(groupsFile)) {
      try {
        const groups = JSON.parse(fs.readFileSync(groupsFile, 'utf8'));
        const catCounts = {};
        groups.forEach(g => {
          const slug = (g.mainCategory || '').replace('https://www.amazon.com/gp/bestsellers/', '');
          if (slug) catCounts[slug] = (catCounts[slug] || 0) + 1;
        });
        const dominantSlug = Object.entries(catCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || '';
        nodeHint = SLUG_TO_NAME[dominantSlug] || dominantSlug;
        if (dominantSlug) console.log('  Detected dominant category: ' + dominantSlug + (nodeHint !== dominantSlug ? ' → ' + nodeHint : '') + ' (' + catCounts[dominantSlug] + ' of ' + groups.length + ' competitors)');
      } catch (_) {}
    }
    // Always pass --node hint — fetch_keywords_aba.js resolves it to a proper nodeIdPath via product_node
    const nodeArg = ` --node "${nodeHint || seed}"`;
    const kwCmd = `node "${dataDir}\\fetch_keywords_aba.js" --seed "${seed}" --out "${kwOutFile}" --data-dir "${dataDir}" --groups-file "${groupsFile}"` + nodeArg;
    try {
      run(kwCmd, 'Step 3/5: Discovering keywords via MCP');
    } catch (e) {
      console.log('\n  MCP keyword discovery failed. Using fallback keyword list from config.');
      // Create fallback keyword data from config
      const fallback = (config.keywordList || [seed]).map(kw => {
        const meta = (config.marketKeywordMeta || {})[kw] || {};
        return {
          keyword: kw,
          searches: 0, purchases: 0, purchaseRate: 0, abaRank: 9999999,
          bid: meta.bid || null, competition: meta.competition || '-', topBrands: meta.topBrands || '-', cpr: meta.cpr || null,
        };
      });
      fs.writeFileSync(kwOutFile, JSON.stringify(fallback, null, 2), 'utf8');
      console.log(`  Created fallback keyword data: ${kwOutFile}`);
    }
  }

  // ═══════════════════════════════════════════════════════════
  // Step 4: Fetch ASIN keywords
  // ═══════════════════════════════════════════════════════════
  if (cli.skipKeywords) {
    console.log('\n  Skipping ASIN keyword fetching (--skip-keywords)');
  } else {
    // Create top_asin_list.json from groups data
    const groups = JSON.parse(fs.readFileSync(groupsFile, 'utf8'));
    const topAsinList = groups.map(g => {
      const best = g.children.reduce((a, b) => (b.units || 0) > (a.units || 0) ? b : a, g.children[0]);
      return { parent: g.parent, asin: best?.asin, brand: g.brand, units: best?.units || 0 };
    });
    const topAsinFile = path.join(dataDir, 'top_asin_list.json');
    fs.writeFileSync(topAsinFile, JSON.stringify(topAsinList, null, 2), 'utf8');

    const asinKwCmd = `node "${dataDir}\\fetch_asin_keywords.js" --product ${productKey} --data-dir "${dataDir}"`;
    try {
      run(asinKwCmd, 'Step 4/5: Fetching ASIN traffic keywords');
    } catch (e) {
      console.log('\n  ASIN keyword fetching failed. Keywords section will use placeholder data.');
      // Create minimal asin keywords file
      const asinKwFile = path.join(dataDir, config.data.asinKeywordsFile);
      const emptyKw = {};
      topAsinList.forEach(t => {
        emptyKw[t.parent] = { asin: t.asin, brand: t.brand, units: t.units || 0, keywords: [] };
      });
      fs.writeFileSync(asinKwFile, JSON.stringify(emptyKw, null, 2), 'utf8');
      console.log(`  Created placeholder: ${asinKwFile}`);
    }
  }

  // ═══════════════════════════════════════════════════════════
  // Step 5: BSR Category Cross-Validation
  // ═══════════════════════════════════════════════════════════
  if (cli.skipBsr) {
    console.log('\n  Skipping BSR cross-validation (--skip-bsr)');
  } else {
    console.log(`\n${'='.repeat(60)}`);
    console.log('  Step 5/6: BSR Category Cross-Validation');
    console.log(`${'='.repeat(60)}`);
    try {
      const { crossValidateBsr } = require('./bsr_cross_validate');
      const seed = cli.seed || config.seedKeyword || config.name.toLowerCase();
      const bsrResult = await crossValidateBsr({
        categoryKeyword: seed,
        marketplace: 'US',
        minUnits: config.newProductFilter?.minUnits || 50,
        competitorsFile: groupsFile,
        filterTitle: config.bsrFilter || null,
        dataDir
      });
      if (bsrResult.newCompetitors.length > 0) {
        const bsrOutFile = path.join(dataDir, 'bsr_new_competitors.json');
        fs.writeFileSync(bsrOutFile, JSON.stringify(bsrResult.newCompetitors, null, 2), 'utf8');
        console.log(`\n  BSR found ${bsrResult.newCompetitors.length} new competitors not in keyword results.`);
        console.log(`  Saved to: ${bsrOutFile}`);

        // Merge new competitors into groups data via MCP competitor_lookup
        console.log(`\n  Fetching child ASIN details for ${bsrResult.newCompetitors.length} new parents...`);
        const { mcpCall } = require('./mcp_helper');
        const groups = JSON.parse(fs.readFileSync(groupsFile, 'utf8'));
        const existingParents = new Set(groups.map(g => g.parent));
        let mergedCount = 0;

        for (let i = 0; i < bsrResult.newCompetitors.length; i++) {
          const c = bsrResult.newCompetitors[i];
          const parentAsin = c.asin;
          if (existingParents.has(parentAsin)) continue;

          console.log(`    [${i + 1}/${bsrResult.newCompetitors.length}] ${parentAsin} (${c.brand}, ${c.units}u)`);
          try {
            const resp = await mcpCall('competitor_lookup', {
              marketplace: 'US',
              asin: parentAsin,
              variation: true
            });
            const lookupData = resp?.data || resp;
            // competitor_lookup returns parent-level data + children array
            const parentData = lookupData.parent || lookupData;
            const children = parentData.children || parentData.variations || [];

            if (children.length === 0) {
              // No children — create minimal group from BSR data
              groups.push({
                parent: parentAsin,
                brand: c.brand || parentData.brand || '',
                title: c.title || parentData.title || '',
                mainCategory: '',
                category: '',
                bsr: c.rank || null,
                mainBsr: c.rank || null,
                price: c.price || parentData.price || 0,
                rating: c.rating || parentData.rating || null,
                ratings: c.ratings || parentData.ratings || 0,
                parentUnits: c.units || parentData.units || 0,
                parentRevenue: 0,
                listingDate: '',
                children: [{
                  asin: parentAsin,
                  name: c.title || parentData.title || '',
                  price: c.price || parentData.price || 0,
                  units: c.units || parentData.units || 0,
                  sales: 0,
                  fba: null,
                  rating: c.rating || parentData.rating || null,
                  ratings: c.ratings || parentData.ratings || 0,
                  bsr: c.rank || null,
                  date: '',
                  imageUrl: '',
                  sourceNode: c.sourceNode
                }]
              });
              mergedCount++;
            } else {
              // Build group from children data
              const units = children.reduce((s, ch) => s + ((ch.monthlySales || ch.units || ch.sales || 0)), 0);
              const revenue = children.reduce((s, ch) => s + ((ch.monthlyRevenue || ch.revenue || ch.sales || 0)), 0);
              const maxPrice = Math.max(...children.map(ch => ch.price || 0));
              const ratings = children.reduce((s, ch) => s + ((ch.ratings || ch.reviews || 0)), 0);
              const avgRating = children.filter(ch => ch.rating).reduce((s, ch, _, a) => s + (ch.rating || 0) / a.length, 0);

              groups.push({
                parent: parentAsin,
                brand: c.brand || parentData.brand || children[0]?.brand || '',
                title: c.title || parentData.title || children[0]?.title || '',
                mainCategory: '',
                category: '',
                bsr: c.rank || null,
                mainBsr: c.rank || null,
                price: maxPrice || c.price || 0,
                rating: avgRating || c.rating || null,
                ratings: ratings || c.ratings || 0,
                parentUnits: c.units || units || 0,
                parentRevenue: revenue || 0,
                listingDate: children[0]?.listingDate || '',
                children: children.map(ch => ({
                  asin: ch.asin || ch.childAsin || '',
                  name: ch.title || ch.name || '',
                  price: ch.price || 0,
                  units: ch.monthlySales || ch.units || ch.sales || 0,
                  sales: ch.monthlyRevenue || ch.revenue || ch.sales || 0,
                  fba: ch.fbaFee || ch.fba || null,
                  rating: ch.rating || null,
                  ratings: ch.ratings || ch.reviews || 0,
                  bsr: ch.bsr || ch.rank || null,
                  date: ch.listingDate || ch.date || '',
                  imageUrl: ch.imageUrl || ch.image || '',
                  sourceNode: c.sourceNode
                }))
              });
              mergedCount++;
            }
            existingParents.add(parentAsin);
          } catch (e) {
            console.log(`      ERROR fetching details: ${e.message} — adding from BSR data only`);
            // Fallback: add minimal group from BSR data
            groups.push({
              parent: parentAsin,
              brand: c.brand || '',
              title: c.title || '',
              mainCategory: '',
              category: '',
              bsr: c.rank || null,
              mainBsr: c.rank || null,
              price: c.price || 0,
              rating: c.rating || null,
              ratings: c.ratings || 0,
              parentUnits: c.units || 0,
              parentRevenue: 0,
              listingDate: '',
              children: [{
                asin: parentAsin, name: c.title || '', price: c.price || 0,
                units: c.units || 0, sales: 0, fba: null,
                rating: c.rating || null, ratings: c.ratings || 0, bsr: c.rank || null,
                date: '', imageUrl: '', sourceNode: c.sourceNode
              }]
            });
            mergedCount++;
            existingParents.add(parentAsin);
          }
        }

        if (mergedCount > 0) {
          // Resort by parent units descending
          groups.sort((a, b) => b.parentUnits - a.parentUnits);
          fs.writeFileSync(groupsFile, JSON.stringify(groups, null, 2), 'utf8');
          console.log(`\n  Merged ${mergedCount} new competitors into groups data (${groups.length} total).`);
          console.log(`  Updated: ${groupsFile}`);
        }
      } else {
        console.log('\n  No new competitors found via BSR — keyword coverage looks complete.');
      }
    } catch (e) {
      console.log(`\n  BSR cross-validation failed: ${e.message}`);
      console.log('  Continuing with existing competitor data. Report may miss some competitors.');
    }
  }

  // ═══════════════════════════════════════════════════════════
  // Step 6: Generate reports
  // ═══════════════════════════════════════════════════════════
  run(`node "${dataDir}\\run_report.js" ${productKey} --out-dir "${OUT_DIR}"`,
    'Step 6/6: Generating HTML + Excel reports');

  // Done
  const htmlPath = path.join(OUT_DIR, config.outputName + '.html');
  console.log(`\n${'='.repeat(60)}`);
  console.log(`  ALL DONE!`);
  console.log(`${'='.repeat(60)}`);
  console.log(`  HTML:  ${htmlPath}`);
  console.log(`  Excel: ${OUT_DIR}\\${config.outputName}_*.xlsx`);
  console.log(`\n  Next steps:`);
  console.log(`    1. Review the report in browser`);
  console.log(`    2. Edit config: ${configPath}`);
  console.log(`    3. Re-run: node run_all.js --product ${productKey} --skip-keywords`);
}

main().catch(e => { console.error(e); process.exit(1); });

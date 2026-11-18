// Unified data parser — converts any SellerSprite Excel export to canonical groups JSON
// Usage:
//   node build_data.js --src "E:/报告数据源/Competitor-US-xxx.xlsx" --product hose_clamp_pliers
//   node build_data.js --src "E:/报告数据源/spring hose clamps.xlsx" --product spring_hose_clamps
// Options:
//   --src <path>       SellerSprite Excel file (required)
//   --product <key>    Product config key for filtering (required)
//   --min-units <N>    Minimum parent monthly sales to keep (default: 50)
//   --data-dir <dir>   Output directory (default: script dir)

const ExcelJS = require('exceljs');
const fs = require('fs');
const path = require('path');

// ── CLI args ──
function parseArgs() {
  const args = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--src' && argv[i + 1]) { args.src = argv[++i]; }
    else if (argv[i] === '--product' && argv[i + 1]) { args.product = argv[++i]; }
    else if (argv[i] === '--min-units' && argv[i + 1]) { args.minUnits = parseInt(argv[++i]); }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
  }
  return args;
}

// ── Cell value extractors ──
function extractAsin(val) {
  if (val == null) return '';
  if (val instanceof Date) return val.toISOString().slice(0, 10);
  if (typeof val === 'string') return val.trim();
  if (typeof val === 'number') return String(val);
  if (typeof val === 'object') {
    if (val.hyperlink) {
      const m = (val.hyperlink || '').match(/\/dp\/([A-Z0-9]{10})/);
      return m ? m[1] : '';
    }
    if (val.richText) return val.richText.map(t => t.text || '').join('').trim();
  }
  return String(val);
}

function safeStr(val) {
  if (val == null) return '';
  if (val instanceof Date) return val.toISOString().slice(0, 10);
  if (typeof val === 'string') return val.trim();
  if (typeof val === 'number') return String(val);
  if (typeof val === 'object') {
    if (val.richText) return val.richText.map(t => t.text || '').join('').trim();
    if (val.hyperlink) return val.hyperlink;
    return String(val);
  }
  return String(val);
}

function safeNum(val) {
  if (val == null) return null;
  if (typeof val === 'number') return val;
  const s = String(val).replace(/[,，$¥\s]/g, '');
  const n = parseFloat(s);
  return isNaN(n) ? null : n;
}

// ── Auto-detect column positions from header row ──
function detectColumns(headerRow) {
  const map = {};
  const colNames = {
    asin: ['asin', 'asin码'],
    sku: ['sku', 'seller sku'],
    brand: ['brand', '品牌'],
    title: ['title', '标题', '商品名称'],
    imageUrl: ['image', '图片', '主图', '图片链接', 'image url'],
    parentAsin: ['parent', 'parent asin', '父asin', '父体asin'],
    categoryPath: ['category', 'category path', '类目路径', '节点路径'],
    mainCategory: ['main category', '主类目', '一级类目', '大类'],
    mainBsr: ['main bsr', 'bsr', '大类bsr', 'bsr排名'],
    subCategory: ['sub category', '子类目', '二级类目', '小类'],
    subBsr: ['sub bsr', '小类bsr'],
    monthlySales: ['monthly sales', '月销量', 'monthly_sales', '月销量(父体)', '销量'],
    monthlyRevenue: ['monthly revenue', '月销售额', 'monthly_revenue', '月销售额(父体)', '销售额'],
    childSales: ['child sales', '子体月销量', '子体销量', 'child_sales'],
    childRevenue: ['child revenue', '子体月销售额', '子体销售额', 'child_revenue'],
    price: ['price', '价格', '售价'],
    ratings: ['ratings', '评论数', '评论', 'reviews'],
    rating: ['rating', '评分', '星级'],
    fbaFee: ['fba fee', 'fba费', 'fba', 'fba配送费'],
    listingDate: ['listing date', '上架日期', '上架时间', '日期', 'date'],
    listingDays: ['listing days', '上架天数', '天数'],
    variationCount: ['variation', '变体数', 'variations', 'variation count'],
    delivery: ['delivery', '发货方式', '配送方式'],
    aPlus: ['a+', 'aplus', 'a+页面'],
    video: ['video', '视频'],
    weight: ['weight', '重量'],
    dimensions: ['dimensions', '尺寸', '体积'],
  };

  const normalize = value => safeStr(value).toLowerCase().replace(/[\s_（）()\-]/g, '');
  const aliases = new Map();
  for (const [field, names] of Object.entries(colNames)) {
    for (const name of names) {
      const key = normalize(name);
      if (aliases.has(key) && aliases.get(key) !== field) throw new Error('Ambiguous alias: ' + name);
      aliases.set(key, field);
    }
  }
  for (let col = 1; col <= headerRow.cellCount; col++) {
    const field = aliases.get(normalize(headerRow.getCell(col).value));
    if (!field) continue;
    if (map[field]) throw new Error('Duplicate/ambiguous column: ' + field);
    map[field] = col;
  }
  return map;
}

// ── Parse raw row into canonical object ──
function parseRow(row, cols) {
  const asin = extractAsin(row.getCell(cols.asin).value);
  if (!asin) return null;
  if (!/^[A-Z0-9]{10}$/.test(asin)) throw new Error('Invalid child ASIN: ' + asin);

  return {
    asin,
    sku: cols.sku ? safeStr(row.getCell(cols.sku).value) : '',
    brand: cols.brand ? safeStr(row.getCell(cols.brand).value) : '',
    title: cols.title ? safeStr(row.getCell(cols.title).value) : '',
    imageUrl: cols.imageUrl ? safeStr(row.getCell(cols.imageUrl).value) : '',
    parentAsin: cols.parentAsin ? extractAsin(row.getCell(cols.parentAsin).value) : '',
    categoryPath: cols.categoryPath ? safeStr(row.getCell(cols.categoryPath).value) : '',
    mainCategory: cols.mainCategory ? safeStr(row.getCell(cols.mainCategory).value) : '',
    mainBsr: cols.mainBsr ? safeNum(row.getCell(cols.mainBsr).value) : null,
    subCategory: cols.subCategory ? safeStr(row.getCell(cols.subCategory).value) : '',
    subBsr: cols.subBsr ? safeStr(row.getCell(cols.subBsr).value) : '',
    monthlySales: cols.monthlySales ? (safeNum(row.getCell(cols.monthlySales).value) || 0) : 0,
    monthlyRevenue: cols.monthlyRevenue ? safeNum(row.getCell(cols.monthlyRevenue).value) : null,
    childSales: cols.childSales ? safeNum(row.getCell(cols.childSales).value) : null,
    childRevenue: cols.childRevenue ? safeNum(row.getCell(cols.childRevenue).value) : null,
    price: cols.price ? safeNum(row.getCell(cols.price).value) : null,
    ratings: cols.ratings ? safeNum(row.getCell(cols.ratings).value) : null,
    rating: cols.rating ? safeNum(row.getCell(cols.rating).value) : null,
    fbaFee: cols.fbaFee ? safeNum(row.getCell(cols.fbaFee).value) : null,
    listingDate: cols.listingDate ? safeStr(row.getCell(cols.listingDate).value) : '',
    listingDays: cols.listingDays ? safeNum(row.getCell(cols.listingDays).value) : null,
    variationCount: cols.variationCount ? safeNum(row.getCell(cols.variationCount).value) : null,
    delivery: cols.delivery ? safeStr(row.getCell(cols.delivery).value) : '',
    aPlus: cols.aPlus ? safeStr(row.getCell(cols.aPlus).value) : '',
    video: cols.video ? safeStr(row.getCell(cols.video).value) : '',
    weight: cols.weight ? safeStr(row.getCell(cols.weight).value) : '',
    dimensions: cols.dimensions ? safeStr(row.getCell(cols.dimensions).value) : '',
  };
}

// ── Build parent groups from parsed rows ──
function buildGroups(rows, minUnits) {
  const groups = {};
  rows.forEach(r => {
    const parent = r.parentAsin || r.asin;
    if (!groups[parent]) {
      groups[parent] = {
        parent,
        brand: r.brand,
        title: r.title,
        mainCategory: r.mainCategory || '',
        category: r.categoryPath || '',
        bsr: r.mainBsr,
        mainBsr: r.mainBsr,
        price: r.price,
        rating: r.rating,
        ratings: r.ratings,
        listingDate: r.listingDate,
        parentUnits: 0,
        parentRevenue: 0,
        subCategory: r.subCategory || '',
        subBsr: r.subBsr || '',
        children: []
      };
    }
    const g = groups[parent];
    g.parentUnits = Math.max(g.parentUnits, r.monthlySales || 0);
    g.parentRevenue = Math.max(g.parentRevenue || 0, r.monthlyRevenue || 0);
    if (r.price && (!g.price || r.price > g.price)) g.price = r.price;
    if (r.mainBsr && (!g.bsr || r.mainBsr < g.bsr)) g.bsr = r.mainBsr;
    if (r.rating && !g.rating) g.rating = r.rating;
    if (r.ratings && !g.ratings) g.ratings = r.ratings;
    if (r.listingDate && !g.listingDate) g.listingDate = r.listingDate;

    g.children.push({
      asin: r.asin,
      sku: r.sku,
      name: r.title,
      price: r.price,
      units: (r.childSales != null) ? r.childSales : 0,
      sales: (r.childRevenue != null) ? r.childRevenue : 0,
      fba: r.fbaFee,
      rating: r.rating,
      ratings: r.ratings,
      bsr: r.mainBsr,
      weight: r.weight,
      imageUrl: r.imageUrl,
      date: r.listingDate,
      listingDays: r.listingDays,
      dimensions: r.dimensions,
      subCategory: r.subCategory,
      subBsr: r.subBsr,
      variationCount: r.variationCount,
      aPlus: r.aPlus,
      video: r.video,
    });
  });

  let groupList = Object.values(groups).sort((a, b) => b.parentUnits - a.parentUnits);
  groupList = groupList.filter(g => g.parentUnits > minUnits);
  return require('./engine/analysis').normalizeGroups(groupList);
}

// ── Main ──
async function main() {
  const cli = parseArgs();

  if (!cli.src || !cli.product) {
    console.error('Usage: node build_data.js --src <excel_path> --product <product_key> [--min-units 50]');
    console.error('');
    console.error('Example:');
    console.error('  node build_data.js --src "E:/报告数据源/Competitor-US-xxx.xlsx" --product hose_clamp_pliers');
    process.exit(1);
  }

  const minUnits = cli.minUnits ?? 50;
  if (!Number.isFinite(minUnits) || minUnits < 0) throw new Error('Invalid min-units');
  if (!/^[a-z][a-z0-9_]{0,63}$/.test(cli.product)) throw new Error('Invalid product key');
  const dataDir = cli.dataDir || __dirname;
  const productKey = cli.product;

  if (!fs.existsSync(cli.src)) {
    console.error('Source file not found: ' + cli.src);
    process.exit(1);
  }

  console.log(`Product: ${productKey}`);
  console.log(`Source: ${cli.src}`);
  console.log(`Min units: ${minUnits}`);

  // Load product config for filtering
  const configPath = path.join(__dirname, 'config', productKey + '.js');
  let config = null;
  if (fs.existsSync(configPath)) {
    config = require(configPath);
    console.log(`Config loaded: ${config.name}`);
  } else {
    console.log('No config found — using generic filter only');
  }

  // Read Excel
  console.log('\nReading Excel...');
  const wb = new ExcelJS.Workbook();
  await wb.xlsx.readFile(cli.src);
  const ws = wb.getWorksheet(1);
  console.log(`Sheet: ${ws.name}, rows: ${ws.rowCount}`);

  // Detect columns from header
  const headerRow = ws.getRow(1);
  const cols = detectColumns(headerRow);
  console.log('Detected columns:', JSON.stringify(cols, null, 2));

  if (!cols.asin) {
    console.error('ERROR: Could not detect ASIN column. Check Excel format.');
    process.exit(1);
  }

  if (!cols.monthlySales) throw new Error('Missing parent monthly sales column; map the source explicitly');

  // Parse all rows
  const rows = [];
  for (let r = 2; r <= ws.rowCount; r++) {
    const parsed = parseRow(ws.getRow(r), cols);
    if (parsed) {
      const rawSales = safeNum(ws.getRow(r).getCell(cols.monthlySales).value);
      if (rawSales == null || rawSales < 0) throw new Error('Missing or invalid parent sales at row ' + r);
      rows.push(parsed);
    }
  }
  console.log(`\nParsed ${rows.length} valid rows`);

  // Build parent groups
  let groups = buildGroups(rows, 0); // Don't filter yet — let analyzer run first
  console.log(`Built ${groups.length} parent groups (${rows.length} children)`);

  // Apply product-specific filtering if available
  let filtered = rows;
  if (config && config.helpers && config.helpers.filterGroup) {
    console.log('\nApplying product-specific filter...');
    const before = groups.length;
    groups = groups.filter(g => config.helpers.filterGroup(g));
    console.log(`  ${before} → ${groups.length} groups after product filter`);
    const keepAsins = new Set(groups.map(g => g.parent));
    filtered = rows.filter(r => keepAsins.has(r.parentAsin || r.asin));
  }

  // If analyze_competitors is configured, use it
  if (config && config.data && config.data.useAnalyzer) {
    try {
      const { analyzeAll } = require('./analyze_competitors');
      const category = config.productKey.replace(/_/g, ' ');
      const { results } = analyzeAll(groups, category);
      groups = results.keep;
      console.log(`  Analyzer: ${groups.length} keep, ${results.exclude.length} excluded, ${results.borderline.length} borderline`);
      const keepAsins = new Set(groups.map(g => g.parent));
      filtered = rows.filter(r => keepAsins.has(r.parentAsin || r.asin));
    } catch (e) {
      console.log('  Analyzer not available, skipping: ' + e.message);
    }
  }

  // Apply min units filter
  const before = groups.length;
  groups = groups.filter(g => g.parentUnits > minUnits);
  console.log(`  Min units (>${minUnits}): ${before} → ${groups.length}`);

  // Sort
  groups.sort((a, b) => b.parentUnits - a.parentUnits);

  const finalParents = new Set(groups.map(g => g.parent));
  const seenChildren = new Set();
  filtered = filtered.filter(r => {
    if (!finalParents.has(r.parentAsin || r.asin) || seenChildren.has(r.asin)) return false;
    seenChildren.add(r.asin); return true;
  });

  // Save
  const outGroups = path.join(dataDir, `all_groups_data_${productKey}.json`);
  const outCompetitors = path.join(dataDir, `all_competitors_data_${productKey}.json`);

  if (!fs.existsSync(dataDir)) fs.mkdirSync(dataDir, { recursive: true });
  fs.writeFileSync(outGroups, JSON.stringify(groups, null, 2), 'utf8');
  console.log(`\nSaved: ${outGroups} (${groups.length} groups)`);
  fs.writeFileSync(outCompetitors, JSON.stringify(filtered, null, 2), 'utf8');
  console.log(`Saved: ${outCompetitors} (${filtered.length} competitors)`);

  // Summary
  const totalUnits = groups.reduce((s, g) => s + g.parentUnits, 0);
  console.log(`\n=== SUMMARY ===`);
  console.log(`  Groups: ${groups.length}, Children: ${filtered.length}`);
  console.log(`  Total monthly units: ${totalUnits.toLocaleString()}`);
  console.log(`  Top 5 brands:`);
  const brandStats = {};
  filtered.forEach(r => {
    if (!brandStats[r.brand]) brandStats[r.brand] = { units: 0, count: 0 };
    brandStats[r.brand].units += r.monthlySales;
    brandStats[r.brand].count++;
  });
  Object.entries(brandStats).sort((a, b) => b[1].units - a[1].units).slice(0, 5).forEach(([b, s], i) => {
    console.log(`    ${i + 1}. ${b}: ${s.units} units, ${s.count} ASINs`);
  });
}

module.exports = {detectColumns, parseRow, buildGroups, safeNum, safeStr, extractAsin};
if (require.main === module) main().catch(e => { console.error(e.message); process.exitCode = 1; });

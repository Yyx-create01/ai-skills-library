// Unified Report CLI — one command for all products
// Usage: node run_report.js <product_key>
//   node run_report.js hose_clamp_pliers
//   node run_report.js spring_hose_clamps
//   node run_report.js grease_gun_coupler

const fs = require('fs');
const path = require('path');

const DATA_DIR = __dirname;

const { downloadImage, ensureDir, resolveOutDir } = require('./engine/helpers');
const { generateHTML } = require('./engine/gen_html');
const { buildExcel } = require('./engine/gen_excel');

// Parse --out-dir from CLI
function parseArgs(argv) {
  const args = { productKey: null, outDir: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--out-dir' && argv[i + 1]) { args.outDir = argv[++i]; }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
    else if (argv[i] === '--as-of' && argv[i + 1]) { args.asOfDate = argv[++i]; }
    else if (argv[i] === '--skip-images') { args.skipImages = true; }
    else if (!argv[i].startsWith('--')) { args.productKey = argv[i]; }
  }
  return args;
}

async function main() {
  const cli = parseArgs(process.argv.slice(2));
  const productKey = cli.productKey;
  const OUT_DIR = resolveOutDir(cli.outDir);

  if (!productKey) {
    console.error('Usage: node run_report.js <product_key> [--out-dir <dir>]');
    console.error('Available: hose_clamp_pliers, spring_hose_clamps, grease_gun_coupler');
    process.exit(1);
  }

  if (!/^[a-z][a-z0-9_]{0,63}$/.test(productKey)) throw new Error('Invalid product key');
  const dataDir = path.resolve(cli.dataDir || DATA_DIR);

  // Load config
  const configPath = path.join(__dirname, 'config', productKey + '.js');
  if (!fs.existsSync(configPath)) {
    console.error('Config not found: ' + configPath);
    process.exit(1);
  }
  const config = require(configPath);
  console.log('Product: ' + config.name + ' (' + config.productKey + ')');

  // Load data
  const { loadData } = require('./engine/gen_html');
  const data = loadData(config, dataDir);
  data.asOfDate = require('./engine/helpers').resolveAsOf({asOfDate:cli.asOfDate});
  const { allGroups, reviewSummaries, asinKeywords, keywordData } = data;
  console.log('Data loaded: ' + allGroups.length + ' parents, ' +
    allGroups.reduce((s, g) => s + (g.children || []).length, 0) + ' children, ' +
    keywordData.length + ' keywords');

  // Image cache dir
  const cacheDir = path.join(dataDir, config.data.cacheDir || 'img_cache');
  ensureDir(cacheDir);
  ensureDir(OUT_DIR);

  // ── Download images ──
  console.log('Downloading images...');
  const imgCache = {};
  const tasks = [];
  allGroups.forEach(g => {
    g.children.forEach(c => {
      if (c.imageUrl && c.imageUrl.includes('http')) {
        tasks.push({ asin: c.asin, url: c.imageUrl });
      }
    });
  });
  // Also download images for new products (best child per group)
  const newProducts = require('./engine/helpers').selectNewProducts(allGroups,config.newProductFilter,data.asOfDate);
  newProducts.forEach(np => {
    const bestChild = np.children[0];
    if (bestChild && bestChild.imageUrl && bestChild.imageUrl.includes('http')) {
      if (!tasks.find(t => t.asin === bestChild.asin)) {
        tasks.push({ asin: bestChild.asin, url: bestChild.imageUrl });
      }
    }
  });

  console.log('Total images to download: ' + tasks.length);
  const BATCH = 20;
  for (let i = 0; !cli.skipImages && i < tasks.length; i += BATCH) {
    const batch = tasks.slice(i, i + BATCH);
    const results = await Promise.all(batch.map(t => downloadImage(t.url, t.asin, cacheDir)));
    results.forEach((fp, j) => { if (fp) imgCache[batch[j].asin] = fp; });
    if (i + BATCH < tasks.length) console.log('  Downloaded ' + Math.min(i + BATCH, tasks.length) + '/' + tasks.length + ' images...');
  }
  console.log('Downloaded ' + Object.keys(imgCache).length + ' images total');

  // ── Generate HTML ──
  console.log('Generating HTML...');
  const html = generateHTML(config, data, imgCache);
  const htmlPath = path.join(OUT_DIR, config.outputName + '.html');
  fs.writeFileSync(htmlPath, html, 'utf8');
  console.log('HTML saved: ' + htmlPath);

  // ── Generate Excel ──
  console.log('Generating Excel...');
  const ts = new Date().toISOString().slice(0, 16).replace('T', 'T').replace(/:/g, '');
  const excelPath = path.join(OUT_DIR, config.outputName + '_' + ts + '.xlsx');
  await buildExcel(config, data, imgCache, excelPath);

  console.log('\nDone!');
  console.log('  HTML:  ' + htmlPath);
  console.log('  Excel: ' + excelPath);
}

if (require.main === module) main().catch(e => { console.error(e.message); process.exitCode=1; });

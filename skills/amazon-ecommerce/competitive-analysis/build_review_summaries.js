// Build review summaries from Excel review data
// Usage:
//   node build_review_summaries.js --review-src "reviews.xlsx" --groups all_groups_data_pliers.json --out review_summaries_pliers.json
//   node build_review_summaries.js --review-src "reviews.xlsx" --product hose_clamp_pliers
// Options:
//   --review-src <path>  Review Excel file (required)
//   --groups <path>      Groups JSON from build_data.js (required unless --product)
//   --product <key>      Product key — auto-resolves groups/out paths from config
//   --out <path>         Output JSON path
//   --data-dir <dir>     Working directory (default: script dir)

var ExcelJS = require('exceljs');
var fs = require('fs');
var path = require('path');

// ── CLI args ──
function parseArgs() {
  var args = {};
  var argv = process.argv.slice(2);
  for (var i = 0; i < argv.length; i++) {
    if (argv[i] === '--review-src' && argv[i + 1]) { args.reviewSrc = argv[++i]; }
    else if (argv[i] === '--groups' && argv[i + 1]) { args.groups = argv[++i]; }
    else if (argv[i] === '--product' && argv[i + 1]) { args.product = argv[++i]; }
    else if (argv[i] === '--out' && argv[i + 1]) { args.out = argv[++i]; }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
  }
  return args;
}

// ── Default scene detection patterns (generic, works for most products) ──
var DEFAULT_SCENE_MAP = {
  'radiator|radiator hose|coolant|cooling system': { scene: '汽车散热器/冷却系统', audience: '汽车维修工/DIY' },
  'fuel line|fuel hose|fuel filter|gas line|gas tank': { scene: '汽车油管/燃油系统', audience: '汽车维修工/DIY' },
  'brake|brake line|brake hose': { scene: '汽车刹车系统', audience: '汽车维修工/DIY' },
  'vacuum|vacuum line|vacuum hose|intake': { scene: '汽车真空管/进气系统', audience: '汽车维修工/DIY' },
  'heater|heater hose|heater core': { scene: '汽车暖风系统', audience: '汽车维修工/DIY' },
  'transmission|cooler line|transmission line|oil cooler': { scene: '变速箱/油冷系统', audience: '汽车维修工' },
  'lawn mower|lawnmower|mower|tractor|small engine': { scene: '园林机械/割草机', audience: '园林工人/DIY' },
  'motorcycle|atv|utv|bike|dirt bike|snowmobile': { scene: '摩托车/ATV/UTV', audience: '摩托车/ATV爱好者' },
  'boat|marine|outboard|inboard|bilge': { scene: '船舶/海洋', audience: '船舶维修/船主' },
  'plumb|pex|pipe|plumbing|toilet|sink|faucet|water line': { scene: '管道/卫浴', audience: '管道工/DIY' },
  'aquarium|fish tank|pond|pool|spa|hot tub': { scene: '水族/浴缸/泳池', audience: '家庭DIY/水族爱好者' },
  'sprinkler|irrigation|garden hose|garden|drip': { scene: '园林灌溉', audience: '园林工人/家庭DIY' },
  'rv|camper|trailer': { scene: '房车/拖车', audience: '房车爱好者/DIY' },
  'industrial|pneumatic|air line|air hose|compressor': { scene: '工业气动', audience: '工业技工' },
  'diesel|truck|heavy duty|fleet': { scene: '柴油/卡车/重载', audience: '卡车/重型设备维修工' },
  'turbo|turbocharger|intercooler|boost': { scene: '涡轮增压', audience: '汽车改装/性能爱好者' },
  'fleet|commercial|shop|mechanic|professional|pro': { scene: '专业维修店', audience: '专业技师' },
  'diy|home|hobby|weekend|garage': { scene: '家庭DIY', audience: '家庭DIY爱好者' },
};

// ── Theme detection patterns (generic) ──
var DEFAULT_THEMES = {
  positive: [
    { pattern: /work(s|ed)?\s*(great|well|perfect|good|fine|amazing|flawless)/i, label: '使用效果好' },
    { pattern: /easy\s*(to\s*)?use|simple|convenient|straightforward/i, label: '使用简便' },
    { pattern: /sturdy|solid|strong|durable|heavy\s*duty|well\s*(made|built)|quality/i, label: '做工扎实耐用' },
    { pattern: /good\s*(value|price|deal)|worth\s*(it|the|money)|affordable|cheap|inexpensive/i, label: '性价比高' },
    { pattern: /grip|comfortable|ergonomic|handle|feel/i, label: '握持舒适' },
    { pattern: /time\s*saver|save\s*time|fast|quick|speed/i, label: '省时高效' },
    { pattern: /recommend|would\s*buy|happy|pleased|satisfied|love|impressed/i, label: '值得推荐' },
    { pattern: /professional|mechanic|shop|pro|commercial/i, label: '专业级品质' },
    { pattern: /no\s*damage|without\s*damag|no\s*slip|non\s*slip/i, label: '不损伤工件' },
  ],
  negative: [
    { pattern: /flimsy|cheap|thin|break|broke|broken|bend|bent|snap/i, label: '材质单薄易损坏' },
    { pattern: /rust|rusty|corrosion|corrode/i, label: '易生锈' },
    { pattern: /slip|slide|grip|loose|won'?t\s*(hold|stay|grip)/i, label: '夹持力不足/打滑' },
    { pattern: /small|too\s*small|tiny|short/i, label: '尺寸偏小/力度不够' },
    { pattern: /sharp|edge|burr|cut|scratch|hurt/i, label: '边缘锋利/做工粗糙' },
    { pattern: /return|refund|waste|garbage|junk|useless|disappoint/i, label: '退货/失望' },
    { pattern: /plastic|nylon|flimsy|not\s*metal/i, label: '塑料材质不耐用' },
    { pattern: /pin|rivet|pivot|loose|fall\s*apart|come\s*apart/i, label: '转轴/连接件松动' },
    { pattern: /spring|lock|mechanism|ratchet|fail|stuck|jammed/i, label: '机构卡滞/失效' },
  ]
};

function detectScenes(allReviewText, sceneMap) {
  var text = allReviewText.join(' ').toLowerCase();
  var scenes = [];
  var audiences = [];
  var map = sceneMap || DEFAULT_SCENE_MAP;

  for (var key in map) {
    if (new RegExp(key, 'i').test(text)) {
      var info = map[key];
      if (scenes.indexOf(info.scene) < 0) scenes.push(info.scene);
      if (audiences.indexOf(info.audience) < 0) audiences.push(info.audience);
    }
  }

  if (scenes.length === 0) scenes.push('通用场景');
  if (audiences.length === 0) audiences.push('通用用户');

  return {
    scene: scenes.slice(0, 4).join(' / '),
    audience: audiences.slice(0, 3).join(' / ')
  };
}

function extractKeyThemes(reviews, sentiment, maxThemes, themeMap) {
  var texts = [];
  reviews.forEach(function(r) {
    if (r.sentiment === sentiment) {
      texts.push((r.title || '') + ' ' + (r.content || ''));
    }
  });

  if (texts.length === 0) return ['无足够评价数据'];

  var combined = texts.join(' ').toLowerCase();
  var themes = (themeMap || DEFAULT_THEMES)[sentiment] || [];
  var matches = [];

  themes.forEach(function(t) {
    if (t.pattern.test(combined)) {
      matches.push(t.label);
    }
  });

  if (matches.length === 0) {
    return sentiment === 'positive' ? ['用户总体满意'] : ['部分用户反馈问题'];
  }

  return matches.slice(0, maxThemes || 3);
}

async function main() {
  var cli = parseArgs();
  var dataDir = cli.dataDir || __dirname;

  if (!cli.reviewSrc) {
    console.error('Usage: node build_review_summaries.js --review-src <path> --groups <groups.json> --out <out.json>');
    console.error('       node build_review_summaries.js --review-src <path> --product <product_key>');
    process.exit(1);
  }

  // Resolve paths from --product if provided
  var groupsPath, outPath, sceneMap, themeMap;
  if (cli.product) {
    var configPath = path.join(dataDir, 'config', cli.product + '.js');
    if (fs.existsSync(configPath)) {
      var config = require(configPath);
      groupsPath = cli.groups || path.join(dataDir, config.data.allGroupsFile);
      outPath = cli.out || path.join(dataDir, config.data.reviewFile);
      sceneMap = config.reviewSceneMap || null;
      themeMap = config.reviewThemeMap || null;
      console.log('Product: ' + config.name);
    } else {
      console.error('Config not found: ' + configPath);
      process.exit(1);
    }
  } else {
    groupsPath = cli.groups;
    outPath = cli.out;
  }

  if (!groupsPath || !outPath) {
    console.error('Must specify --groups and --out, or --product');
    process.exit(1);
  }
  if (!fs.existsSync(cli.reviewSrc)) {
    console.error('Review file not found: ' + cli.reviewSrc);
    process.exit(1);
  }
  if (!fs.existsSync(groupsPath)) {
    console.error('Groups file not found: ' + groupsPath);
    process.exit(1);
  }

  console.log('Review source: ' + cli.reviewSrc);
  console.log('Groups: ' + groupsPath);
  console.log('Output: ' + outPath);

  // Read review Excel
  console.log('\nReading review Excel...');
  var wb = new ExcelJS.Workbook();
  await wb.xlsx.readFile(cli.reviewSrc);
  var ws = wb.worksheets[0];
  console.log('Total review rows: ' + (ws.rowCount - 1));

  // Collect all reviews by ASIN
  var reviewsByAsin = {};
  for (var r = 2; r <= ws.rowCount; r++) {
    var row = ws.getRow(r);
    var asin = String(row.getCell(3).value || '').trim();
    if (!asin) continue;

    var sentiment = String(row.getCell(5).value || '');
    var isNeg = sentiment.includes('负向');
    var isPos = sentiment.includes('正向');
    if (!isNeg && !isPos) continue;

    if (!reviewsByAsin[asin]) reviewsByAsin[asin] = [];
    reviewsByAsin[asin].push({
      asin: asin,
      sentiment: isPos ? 'positive' : 'negative',
      stars: parseInt(row.getCell(6).value) || 0,
      title: String(row.getCell(11).value || ''),
      content: String(row.getCell(12).value || ''),
      date: String(row.getCell(19).value || ''),
      helpful: parseInt(row.getCell(18).value) || 0,
    });
  }

  var totalAsins = Object.keys(reviewsByAsin).length;
  var totalReviews = Object.values(reviewsByAsin).reduce(function(s, a) { return s + a.length; }, 0);
  console.log('Parsed ' + totalReviews + ' reviews across ' + totalAsins + ' ASINs');

  // Load parent groups
  var groups = JSON.parse(fs.readFileSync(groupsPath, 'utf8'));

  // Build child-to-parent mapping
  var childToParent = {};
  groups.forEach(function(g) {
    g.children.forEach(function(c) {
      childToParent[c.asin] = g.parent;
    });
  });

  // Aggregate reviews by parent
  var summaries = {};
  for (var asin in reviewsByAsin) {
    var parent = childToParent[asin];
    if (!parent) continue;

    if (!summaries[parent]) {
      summaries[parent] = { reviews: [], asins: [] };
    }
    summaries[parent].reviews = summaries[parent].reviews.concat(reviewsByAsin[asin]);
    if (summaries[parent].asins.indexOf(asin) < 0) {
      summaries[parent].asins.push(asin);
    }
  }

  console.log('Matched ' + Object.keys(summaries).length + ' parent groups with reviews');

  // Generate summaries for each parent
  var output = {};
  for (var parent in summaries) {
    var sum = summaries[parent];
    var posReviews = sum.reviews.filter(function(r) { return r.sentiment === 'positive'; });
    var negReviews = sum.reviews.filter(function(r) { return r.sentiment === 'negative'; });
    var allText = sum.reviews.map(function(r) { return r.title + ' ' + r.content; });

    var sceneInfo = detectScenes(allText, sceneMap);
    var goodPoints = extractKeyThemes(sum.reviews, 'positive', 3, themeMap);
    var badPoints = extractKeyThemes(sum.reviews, 'negative', 3, themeMap);

    output[parent] = {
      good: goodPoints,
      bad: badPoints,
      scene: sceneInfo.scene,
      audience: sceneInfo.audience,
      reviewCount: sum.reviews.length,
      positiveCount: posReviews.length,
      negativeCount: negReviews.length,
      avgStars: (sum.reviews.reduce(function(s, r) { return s + r.stars; }, 0) / sum.reviews.length).toFixed(1),
      childAsins: sum.asins
    };
  }

  // Fill in missing parents with defaults
  groups.forEach(function(g) {
    if (!output[g.parent]) {
      output[g.parent] = {
        good: ['暂无足够评价数据'],
        bad: ['暂无足够评价数据'],
        scene: '待分析',
        audience: '待分析',
        reviewCount: 0,
        positiveCount: 0,
        negativeCount: 0,
        avgStars: 'N/A',
        childAsins: []
      };
    }
  });

  var outDir = path.dirname(outPath);
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(output, null, 2), 'utf8');
  console.log('\nSaved: ' + outPath);

  var withReviews = Object.values(output).filter(function(s) { return s.reviewCount > 0; });
  console.log('Parents with reviews: ' + withReviews.length + ' / ' + Object.keys(output).length);

  // Show a few examples
  console.log('\n=== SAMPLE SUMMARIES ===');
  Object.entries(output).slice(0, 3).forEach(function(e) {
    var s = e[1];
    console.log('\nParent: ' + e[0] + ' (' + s.reviewCount + ' reviews, ' + s.avgStars + ')');
    console.log('  Good: ' + s.good.join(' | '));
    console.log('  Bad: ' + s.bad.join(' | '));
    console.log('  Scene: ' + s.scene);
    console.log('  Audience: ' + s.audience);
  });
}

main().catch(function(e) { console.error(e); process.exit(1); });

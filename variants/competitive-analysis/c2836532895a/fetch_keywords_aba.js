// Fetch keyword data from SellerSprite MCP with auto-discovery
// Usage:
//   node fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json
//   node fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json --limit 15
//
// Flow:
//   1. keyword_miner(seed) → discover related keywords + get searches/purchases/CPC/SPR/bid
//   2. For each discovered keyword → aba_research_trend → ABA rank
//   3. Filter relevance by seed terms, sort, output to JSON
//
// NOTE: keyword_miner is used instead of keyword_research because keyword_research
// returns Amazon-wide trending keywords (unrelated to seed) for niche search terms.
// keyword_miner returns category-scoped keywords with proper bid/products/spr fields.

const fs = require('fs');
const path = require('path');
const { mcpCall, MCP_URL } = require('./mcp_helper');

// ── CLI args ──
function parseArgs() {
  const args = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--seed' && argv[i + 1]) { args.seed = argv[++i]; }
    else if (argv[i] === '--out' && argv[i + 1]) { args.out = argv[++i]; }
    else if (argv[i] === '--limit' && argv[i + 1]) { args.limit = parseInt(argv[++i]); }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
    else if (argv[i] === '--node' && argv[i + 1]) { args.node = argv[++i]; }
    else if (argv[i] === '--groups-file' && argv[i + 1]) { args.groupsFile = argv[++i]; }
  }
  return args;
}

// mcpCall is provided by mcp_helper.js — it handles JSON-RPC wrapping + key management

function delay(ms) { return new Promise((r) => setTimeout(r, ms)); }

// ── keyword_miner → discover related keywords ──
// keyword_miner returns category-scoped keywords (unlike keyword_research which
// returns Amazon-wide trending keywords for niche seeds).
async function discoverKeywords(seedKeyword, limit, nodeHint) {
  console.log(`Discovering keywords from seed: "${seedKeyword}"` + (nodeHint ? ` (node: ${nodeHint})` : '') + '...');

  // Fetch 4 pages × 50 = 200 keywords from keyword_miner
  const allItems = [];
  for (let page = 1; page <= 4; page++) {
    const params = {
      marketplace: 'US',
      keyword: seedKeyword,
      page: page,
      size: 50,
      order: { field: 'searches', desc: true }
    };
    if (nodeHint) params.nodeIdPath = nodeHint;
    const resp = await mcpCall('keyword_miner', params);
    const items = resp?.data?.items || [];
    allItems.push(...items);
    if (items.length < 50) break;
  }

  console.log(`  Got ${allItems.length} keywords from keyword_miner`);

  // Filter: keep keywords containing seed terms (pipe/cutter/inside etc.)
  const seedTerms = seedKeyword.toLowerCase().split(/\s+/).filter(t => t.length > 2);
  const relevant = allItems.filter(item => {
    const kw = (item.keyword || '').toLowerCase();
    if (!kw) return false;
    // Must contain at least one seed term
    const hasSeedTerm = seedTerms.some(t => kw.includes(t) || t.includes(kw));
    if (hasSeedTerm) return true;
    // Also keep if it's a 2+ word product keyword (not a single generic word)
    const wordCount = kw.split(/\s+/).length;
    return wordCount >= 2 && !/^\d+$/.test(kw);
  });

  // Deduplicate by keyword
  const seen = new Set();
  const deduped = relevant.filter(item => {
    const kw = (item.keyword || '').toLowerCase();
    if (seen.has(kw)) return false;
    seen.add(kw);
    return true;
  });

  // Sort by search volume descending, take top N
  deduped.sort((a, b) => (b.searches || 0) - (a.searches || 0));
  const top = deduped.slice(0, limit);

  console.log(`  After filtering: ${top.length} relevant keywords kept (limit: ${limit})`);
  top.forEach((kw, i) => {
    console.log(`    ${i + 1}. ${kw.keyword} — searches: ${(kw.searches || 0).toLocaleString()}, purchases: ${(kw.purchases || 0).toLocaleString()}, products: ${(kw.products || 0).toLocaleString()}`);
  });

  return top;
}

// ── aba_research_trend → ABA rank ──
async function fetchAbaRank(keyword) {
  try {
    const resp = await mcpCall('aba_research_trend', { marketplace: 'US', keyword });
    const data = resp?.data || [];
    const latest = data.slice(-1)[0];
    if (latest) return latest.rank || null;
  } catch (e) {
    console.error(`    ABA fetch error for "${keyword}": ${e.message}`);
  }
  return null;
}

// ── Build competition metadata from keyword_miner data ──
// keyword_miner returns: keyword, searches, purchases, purchaseRate, products,
//   adProducts, supplyDemandRatio, bid, bidMin, bidMax, monopolyClickRate, avgPrice
// NOTE: bid = suggested bid (建议竞价), bidMax = upper range more representative of actual CPC.
//   For broad keywords (e.g. "hvac tools" 1.4% purchase rate), suggested bid can be very low ($0.20).
//   Use bidMax as the conservative CPC estimate.
function buildCompetitionMeta(kwItem, topBrandsMap) {
  const searches = kwItem.searches || 0;
  const products = Math.max(kwItem.products || 1, 1);
  const purchases = kwItem.purchases || 0;
  // SPR = Searches / Products (越高越蓝海)
  const spr = Math.round(searches / products);
  // CPR = Products / Purchases (越低越好)
  const cpr = purchases > 0 ? Math.round(products / purchases) : null;
  // Use bidMax as more representative CPC; fallback to bid
  const bid = kwItem.bidMax || kwItem.bid || 0;
  const bidMin = kwItem.bidMin || 0;
  const bidMax = kwItem.bidMax || 0;

  // Derive competition level from SPR (standard industry thresholds)
  let competition;
  if (spr <= 5) competition = '高 · 垄断';
  else if (spr <= 10) competition = '中 · 品牌集中';
  else if (spr <= 20) competition = '中低 · 分散';
  else competition = '低 · 蓝海';

  // Top brands from competitor data cross-reference, fallback to '-'
  const topBrands = topBrandsMap ? (topBrandsMap[kwItem.keyword] || '-') : '-';

  return { spr, bid, bidMin, bidMax, competition, topBrands, cpr };
}

// ── Derive top brands per keyword from competitor data ──
function deriveTopBrands(keywords, groupsFile) {
  const topBrandsMap = {};
  if (!groupsFile || !fs.existsSync(groupsFile)) return topBrandsMap;

  try {
    const groups = JSON.parse(fs.readFileSync(groupsFile, 'utf8'));
    keywords.forEach(kwObj => {
      const kw = (kwObj.keyword || '').toLowerCase();
      if (!kw) return;
      const terms = kw.split(/\s+/);
      // Find competitors whose title matches keyword terms
      const brandUnits = {};
      groups.forEach(g => {
        const title = (g.title || '').toLowerCase();
        // Match if title contains the keyword or most terms
        const matchCount = terms.filter(t => title.includes(t)).length;
        if (title.includes(kw) || matchCount >= terms.length * 0.6) {
          brandUnits[g.brand] = (brandUnits[g.brand] || 0) + (g.parentUnits || 0);
        }
      });
      // Top 3 brands by units
      const top = Object.entries(brandUnits)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 3)
        .map(([brand, units]) => brand + '(' + units + 'u)')
        .join(', ');
      if (top) topBrandsMap[kwObj.keyword] = top;
    });
  } catch (e) { console.error('  Derive top brands error: ' + e.message); }
  return topBrandsMap;
}

// ── Main ──
async function main() {
  const cli = parseArgs();

  if (!cli.seed) {
    console.error('Usage: node fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json [--limit 12]');
    console.error('');
    console.error('Options:');
    console.error('  --seed <keyword>   Seed keyword for discovery (required)');
    console.error('  --out <filename>   Output JSON file path (required)');
    console.error('  --limit <N>        Max keywords to fetch (default: 12)');
    console.error('  --data-dir <dir>   Output directory (default: script dir)');
    process.exit(1);
  }

  const limit = cli.limit || 12;
  const dataDir = cli.dataDir || __dirname;
  const outFile = path.isAbsolute(cli.out) ? cli.out : path.join(dataDir, cli.out);

  console.log(`Seed keyword: "${cli.seed}"`);
  console.log(`Output: ${outFile}`);
  console.log(`Limit: ${limit}`);
  console.log('');

  // Step 1: Discover keywords via keyword_miner
  const discovered = await discoverKeywords(cli.seed, limit, cli.node);

  if (discovered.length === 0) {
    console.error('No keywords discovered. Check seed keyword or MCP availability.');
    process.exit(1);
  }

  // Step 2: Derive top brands from competitor data (if available)
  const groupsFile = cli.groupsFile || path.join(dataDir, 'all_groups_data_' + (cli.out || '').replace('keyword_data_', '').replace('.json', '') + '.json');
  const topBrandsMap = deriveTopBrands(discovered, groupsFile);
  if (Object.keys(topBrandsMap).length > 0) {
    console.log(`  Derived top brands for ${Object.keys(topBrandsMap).length} keywords from competitor data`);
  }

  // Step 3: Fetch ABA rank for each keyword
  console.log(`\nFetching ABA ranks for ${discovered.length} keywords...`);
  const results = [];
  for (let i = 0; i < discovered.length; i++) {
    const item = discovered[i];
    const keyword = item.keyword;
    console.log(`  [${i + 1}/${discovered.length}] ${keyword}...`);

    const abaRank = await fetchAbaRank(keyword);
    const meta = buildCompetitionMeta(item, topBrandsMap);

    const entry = {
      keyword,
      searches: item.searches || 0,
      purchases: item.purchases || 0,
      purchaseRate: item.purchaseRate || 0,
      abaRank: abaRank || 9999999,
      spr: meta.spr,
      bid: meta.bid,
      bidMin: meta.bidMin,
      bidMax: meta.bidMax,
      competition: meta.competition,
      topBrands: meta.topBrands,
      cpr: meta.cpr,
    };
    results.push(entry);
    console.log(`    ABA: #${entry.abaRank}, searches: ${entry.searches.toLocaleString()}, purchases: ${entry.purchases.toLocaleString()}, SPR: ${entry.spr}, bid: $${entry.bid}, brands: ${entry.topBrands}`);

    if (i < discovered.length - 1) await delay(300);
  }

  // Sort by search volume descending
  results.sort((a, b) => b.searches - a.searches);

  fs.writeFileSync(outFile, JSON.stringify(results, null, 2), 'utf8');
  console.log(`\nSaved ${results.length} keywords to: ${outFile}`);

  // Print summary
  console.log('\n── Summary ──');
  results.forEach((r, i) => {
    console.log(`  ${i + 1}. ${r.keyword} — searches: ${r.searches.toLocaleString()}, ABA: #${r.abaRank}, SPR: ${r.spr}, CPR: ${r.cpr}`);
  });
}

main().catch((e) => { console.error(e); process.exit(1); });

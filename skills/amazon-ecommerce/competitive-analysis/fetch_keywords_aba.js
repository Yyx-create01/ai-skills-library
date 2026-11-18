// Fetch keyword data from SellerSprite MCP with auto-discovery
// Usage:
//   node fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json
//   node fetch_keywords_aba.js --seed "hose clamp pliers" --out keyword_data_pliers.json --limit 15
//
// Flow:
//   1. keyword_research(seed) → discover related keywords + get searches/purchases/CPC/SPR/brands
//   2. For each discovered keyword → aba_research_trend → ABA rank
//   3. Filter, sort, output to JSON
//
// This eliminates the need for hardcoded keyword lists and COMPETITION_META.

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
  }
  return args;
}

// mcpCall is provided by mcp_helper.js — it handles JSON-RPC wrapping + key management

function delay(ms) { return new Promise((r) => setTimeout(r, ms)); }

// ── keyword_research → discover related keywords ──
async function discoverKeywords(seedKeyword, limit) {
  console.log(`Discovering keywords from seed: "${seedKeyword}"...`);
  const resp = await mcpCall('keyword_research', {
    marketplace: 'US',
    keyword: seedKeyword,
    page: 1,
    size: Math.min(limit * 4, 60),
    order: { field: 'searches', desc: true }
  });

  let items = resp?.data?.items || resp?.items || [];
  if (resp?.code != null && resp.code !== 'OK') throw new Error('Keyword research returned a business error');
  if (!Array.isArray(items)) throw new Error('Unsupported keyword response schema');

  console.log(`  Got ${items.length} related keywords from MCP`);

  // Filter: extract core terms from seed to check relevance
  const seedTerms = seedKeyword.toLowerCase().split(/\s+/).filter(t => t.length > 2);
  const relevant = items.filter(item => {
    const kw = (item.keywords || item.keyword || '').toLowerCase();
    if (!kw) return false;
    // Must contain at least one seed term OR be a clear variant
    const hasSeedTerm = seedTerms.some(t => kw.includes(t));
    if (hasSeedTerm) return true;
    // Keep if it looks like a product keyword (has 2+ words and isn't pure noise)
    const wordCount = kw.split(/\s+/).length;
    return wordCount >= 2 && !kw.match(/^\d+$/);
  });

  // Sort by search volume descending, take top N
  relevant.sort((a, b) => (b.searches || 0) - (a.searches || 0));
  const top = relevant.slice(0, limit);

  console.log(`  After filtering: ${top.length} relevant keywords kept (limit: ${limit})`);
  top.forEach((kw, i) => {
    console.log(`    ${i + 1}. ${kw.keywords || kw.keyword} — searches: ${(kw.searches || 0).toLocaleString()}, purchases: ${(kw.purchases || 0).toLocaleString()}`);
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

// ── Build competition metadata from keyword_research data ──
function buildCompetitionMeta(item) {
  const valid = v => typeof v === 'number' && Number.isFinite(v) && v >= 0;
  const spr = valid(item.searches) && valid(item.products) && item.products > 0 ? item.searches/item.products : null;
  const cpr = valid(item.products) && valid(item.purchases) && item.purchases > 0 ? item.products/item.purchases : null;
  return {spr,cpr,bid:valid(item.bid) ? item.bid : null,competition:'需结合品牌、产品与广告证据判断',
    topBrands:Array.isArray(item.brands) ? item.brands.slice(0,3).join(', ') : '-'};
}

// ── Main ──
async function main() {
  const cli = parseArgs();

  if (!cli.seed || !cli.out) {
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

  // Step 1: Discover keywords via keyword_research
  const discovered = await discoverKeywords(cli.seed, limit);

  if (discovered.length === 0) {
    console.error('No keywords discovered. Check seed keyword or MCP availability.');
    process.exit(1);
  }

  // Step 2: Fetch ABA rank for each keyword
  console.log(`\nFetching ABA ranks for ${discovered.length} keywords...`);
  const results = [];
  for (let i = 0; i < discovered.length; i++) {
    const item = discovered[i];
    const keyword = item.keywords || item.keyword;
    console.log(`  [${i + 1}/${discovered.length}] ${keyword}...`);

    const abaRank = await fetchAbaRank(keyword);
    const meta = buildCompetitionMeta(item);

    const entry = {
      keyword,
      source: 'SellerSprite MCP keyword_research',
      sourcePeriod: 'provider_period_requires_verification',
      collectedAt: new Date().toISOString(),
      metricBasis: 'spr=searches/products;cpr=products/purchases;bid=suggested_bid_not_actual_cpc',
      abaStatus: abaRank == null ? 'unverified' : 'available',
      searches: item.searches ?? null,
      purchases: item.purchases ?? null,
      purchaseRate: item.purchaseRate ?? null,
      abaRank: abaRank,
      spr: meta.spr,
      bid: meta.bid,
      competition: meta.competition,
      topBrands: meta.topBrands,
      cpr: meta.cpr,
    };
    results.push(entry);
    console.log(`    ABA: #${entry.abaRank}, searches: ${(entry.searches == null ? '未知' : entry.searches.toLocaleString())}, purchases: ${(entry.purchases == null ? '未知' : entry.purchases.toLocaleString())}, SPR: ${entry.spr}, bid: ${entry.bid}, brands: ${entry.topBrands}`);

    if (i < discovered.length - 1) await delay(300);
  }

  // Sort by search volume descending
  results.sort((a, b) => b.searches - a.searches);

  fs.writeFileSync(outFile, JSON.stringify(results, null, 2), 'utf8');
  console.log(`\nSaved ${results.length} keywords to: ${outFile}`);

  // Print summary
  console.log('\n── Summary ──');
  results.forEach((r, i) => {
    console.log(`  ${i + 1}. ${r.keyword} — searches: ${(r.searches == null ? '未知' : r.searches.toLocaleString())}, ABA: #${r.abaRank}, SPR: ${r.spr}, CPR: ${r.cpr}`);
  });
}

main().catch((e) => { console.error(e); process.exit(1); });

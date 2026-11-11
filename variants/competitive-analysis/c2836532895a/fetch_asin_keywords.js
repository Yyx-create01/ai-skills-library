// Fetch real keyword data from SellerSprite MCP for top-selling child ASINs
// Usage:
//   node fetch_asin_keywords.js --product hose_clamp_pliers
//   node fetch_asin_keywords.js --groups all_groups_data.json --out asin_keywords.json
// Options:
//   --product <key>    Product key — auto-resolves paths from config
//   --groups <file>    Groups JSON file (default: all_groups_data_pliers.json)
//   --top-asin <file>  Top ASIN list file (default: top_asin_list.json)
//   --out <file>       Output JSON file (default: asin_keywords_pliers.json)
//   --data-dir <dir>   Working directory (default: script dir)
// Output: { parentASIN: { asin, brand, units, keywords[] } }

const fs = require('fs');
const path = require('path');
const { mcpCall, MCP_URL } = require('./mcp_helper');

// ── CLI args ──
function parseArgs() {
  const args = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--product' && argv[i + 1]) { args.product = argv[++i]; }
    else if (argv[i] === '--groups' && argv[i + 1]) { args.groups = argv[++i]; }
    else if (argv[i] === '--top-asin' && argv[i + 1]) { args.topAsin = argv[++i]; }
    else if (argv[i] === '--out' && argv[i + 1]) { args.out = argv[++i]; }
    else if (argv[i] === '--data-dir' && argv[i + 1]) { args.dataDir = argv[++i]; }
  }
  return args;
}

const cli = parseArgs();
const DATA_DIR = cli.dataDir || __dirname;

// Resolve paths from --product if provided
let GROUPS_FILE, TOP_ASIN_FILE, OUT_FILE;
if (cli.product) {
  const configPath = path.join(DATA_DIR, 'config', cli.product + '.js');
  if (fs.existsSync(configPath)) {
    const config = require(configPath);
    GROUPS_FILE = cli.groups || path.join(DATA_DIR, config.data.allGroupsFile);
    OUT_FILE = cli.out || path.join(DATA_DIR, config.data.asinKeywordsFile);
    TOP_ASIN_FILE = cli.topAsin || path.join(DATA_DIR, 'top_asin_list.json');
  } else {
    console.error('Config not found: ' + configPath);
    process.exit(1);
  }
} else {
  GROUPS_FILE = cli.groups || path.join(DATA_DIR, 'all_groups_data_pliers.json');
  TOP_ASIN_FILE = cli.topAsin || path.join(DATA_DIR, 'top_asin_list.json');
  OUT_FILE = cli.out || path.join(DATA_DIR, 'asin_keywords_pliers.json');
}

// mcpCall is provided by mcp_helper.js — it handles JSON-RPC wrapping + key management

function delay(ms) { return new Promise((r) => setTimeout(r, ms)); }

async function fetchAsinKeywords(asin, brand) {
  const resp = await mcpCall('traffic_keyword', { marketplace: 'US', asin });

  if (!resp || resp.code !== 'OK' || !resp.data || !resp.data.items) {
    console.log('    No data' + (resp?.message ? ': ' + resp.message : ''));
    return [];
  }

  const items = resp.data.items || [];

  // Robust badge check — handles array, string, null/undefined, and case variations
  function hasBadge(item, badge) {
    const b = item.badges;
    if (!b) return false;
    if (Array.isArray(b)) return b.some(x => String(x).toLowerCase() === badge.toLowerCase());
    if (typeof b === 'string') return b.toLowerCase().includes(badge.toLowerCase());
    return false;
  }

  // Filter for organic-search keywords, sort by traffic percentage (desc), take top 3
  let organic = items
    .filter(item => hasBadge(item, 'naturalSearching'))
    .sort((a, b) => (b.trafficPercentage || 0) - (a.trafficPercentage || 0))
    .slice(0, 3)
    .map(item => ({
      keyword: item.keyword,
      searches: item.searches || 0,
      searchesRank: item.searchesRank || null,
      orgRank: item.rankPosition ? item.rankPosition.position : null,
      adRank: item.adPosition ? item.adPosition.position : null,
      trafficPct: item.trafficPercentage || 0,
      clicks: item.clicks || 0,
      type: item.trafficKeywordType || '',
    }));

  // Fallback: if badge filtering yields 0 results, take top 3 by traffic (no badge filter)
  if (organic.length === 0 && items.length > 0) {
    console.log(`    (no naturalSearching badges in ${items.length} items, falling back to top by traffic)`);
    organic = items
      .sort((a, b) => (b.trafficPercentage || 0) - (a.trafficPercentage || 0))
      .slice(0, 3)
      .map(item => ({
        keyword: item.keyword,
        searches: item.searches || 0,
        searchesRank: item.searchesRank || null,
        orgRank: item.rankPosition ? item.rankPosition.position : null,
        adRank: item.adPosition ? item.adPosition.position : null,
        trafficPct: item.trafficPercentage || 0,
        clicks: item.clicks || 0,
        type: item.trafficKeywordType || '',
      }));
  }

  // If fewer than 3, supplement with remaining items (no badge filter for supplement)
  if (organic.length < 3) {
    const ads = items
      .filter(item => !organic.find(o => o.keyword === item.keyword))
      .sort((a, b) => (b.trafficPercentage || 0) - (a.trafficPercentage || 0))
      .slice(0, 3 - organic.length)
      .map(item => ({
        keyword: item.keyword,
        searches: item.searches || 0,
        searchesRank: item.searchesRank || null,
        orgRank: item.rankPosition ? item.rankPosition.position : null,
        adRank: item.adPosition ? item.adPosition.position : null,
        trafficPct: item.trafficPercentage || 0,
        clicks: item.clicks || 0,
        type: item.trafficKeywordType || '',
      }));
    organic.push(...ads);
  }

  return organic;
}

async function main() {
  if (!fs.existsSync(TOP_ASIN_FILE)) {
    // Build from groups
    const groups = JSON.parse(fs.readFileSync(GROUPS_FILE, 'utf8'));
    const topAsins = groups.map(g => {
      const top = g.children.slice().sort((a, b) => (b.units || 0) - (a.units || 0))[0];
      return { parent: g.parent, brand: g.brand, asin: top.asin, units: top.units, name: (top.name || '').substring(0, 60) };
    });
    topAsins.sort((a, b) => b.units - a.units);
    fs.writeFileSync(TOP_ASIN_FILE, JSON.stringify(topAsins, null, 2));
  }

  const topAsins = JSON.parse(fs.readFileSync(TOP_ASIN_FILE, 'utf8'));
  console.log(`Fetching keywords for ${topAsins.length} ASINs from SellerSprite MCP...\n`);

  const output = {};
  let done = 0;
  const active = topAsins.filter(t => t.units > 0);

  for (let i = 0; i < active.length; i++) {
    const t = active[i];
    const pct = ((i + 1) / active.length * 100).toFixed(0);
    process.stdout.write(`  [${i + 1}/${active.length} ${pct}%] ${t.asin} (${t.brand}, ${t.units}u)... `);
    try {
      const keywords = await fetchAsinKeywords(t.asin, t.brand);
      output[t.parent] = {
        asin: t.asin,
        brand: t.brand,
        units: t.units,
        keywords: keywords,
      };
      console.log(keywords.length + ' keywords');
      if (keywords.length > 0) {
        keywords.forEach(k => console.log(`      ${k.keyword}: searches=${k.searches} org#=${k.orgRank||'-'} ad#=${k.adRank||'-'} traffic=${(k.trafficPct*100).toFixed(1)}%`));
      }
    } catch (e) {
      console.log('ERROR: ' + e.message);
      output[t.parent] = { asin: t.asin, brand: t.brand, units: t.units, keywords: [] };
    }
    done++;

    // Rate limit: 300ms between calls
    if (i < active.length - 1) await delay(300);
  }

  // Fill in zero-unit ASINs with empty data
  topAsins.filter(t => t.units === 0).forEach(t => {
    output[t.parent] = { asin: t.asin, brand: t.brand, units: 0, keywords: [] };
  });

  fs.writeFileSync(OUT_FILE, JSON.stringify(output, null, 2), 'utf8');
  const totalParents = Object.keys(output).length;
  const withKeywords = Object.values(output).filter(o => o.keywords.length > 0).length;
  console.log(`\nSaved to: ${OUT_FILE}`);
  console.log(`Total parents: ${totalParents}`);
  console.log(`With keywords: ${withKeywords}`);

  // Diagnostic: warn if ALL keywords are empty (likely MCP config issue)
  if (withKeywords === 0 && totalParents > 0) {
    console.log(`\n  ⚠️  WARNING: All ${totalParents} parents have empty traffic keywords!`);
    console.log('  Possible causes:');
    console.log('    1. SellerSprite MCP key is not configured or invalid');
    console.log('       → Check mcp_config.json or SELLERSPRITE_MCP_KEY env var');
    console.log('    2. Your SellerSprite plan does not include the "traffic_keyword" tool');
    console.log('       → Run without --skip-keywords to use placeholder data');
    console.log('    3. MCP API returned data but with unexpected format');
    console.log('       → Check the "No data" messages above for details');
    console.log('  Report will show "-" for all traffic keyword columns.');
  }
  if (withKeywords > 0 && withKeywords < totalParents * 0.5) {
    console.log(`\n  ⚠️  NOTE: Only ${withKeywords}/${totalParents} parents have keywords.`);
    console.log('  Parents with 0 units were skipped (no traffic data available).');
  }
}

main().catch((e) => { console.error(e); process.exit(1); });

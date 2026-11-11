// BSR Category Cross-Validation Script v3 — Multi-Node Top 100
// Usage: node bsr_cross_validate.js --keyword "Grease Guns"
// Finds competitors missed by keyword-based approach via BSR Top 10 in ALL relevant category nodes
//
// v3: product_research pagination per node (Top 100), replacing market_product_concentration (Top 10)
//     Filters nodes by relevance to the target product, then merges BSR results.
//
// Prerequisites:
//   all_competitors_data.json — existing keyword-discovered competitors
// Output:
//   Deep-scans Top 100 from ALL relevant nodes, reports new competitors found vs existing list

const https = require('https');
const fs = require('fs');
const path = require('path');
const XLSX = require('xlsx');

const MCP_URL = 'https://mcp.sellersprite.com/mcp?secret-key=06594abb126c497aa42ccb9286ec6b66';
const OUT_DIR = 'C:\\Users\\1\\.claude\\Competitive Analysis';

// Parse CLI args
const args = {};
process.argv.slice(2).forEach((arg, i, arr) => {
  if (arg.startsWith('--')) {
    const key = arg.slice(2);
    const val = arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : 'true';
    args[key] = val;
  }
});

const CATEGORY_KEYWORD = args.keyword || 'Grease Guns';
const MARKETPLACE = args.marketplace || 'US';
const MIN_UNITS = parseInt(args.minUnits) || 50;
const COMPETITORS_FILE = args.competitors || path.join(OUT_DIR, '竞品调研数据源', 'spring hose clamps.xlsx');

function mcpCall(toolName, toolArgs) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({ jsonrpc: '2.0', id: Date.now(), method: 'tools/call', params: { name: toolName, arguments: toolArgs } });
    const url = new URL(MCP_URL);
    const options = {
      hostname: url.hostname, port: 443, path: url.pathname + url.search, method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'Content-Length': Buffer.byteLength(payload) },
      timeout: 60000
    };
    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const result = JSON.parse(data);
          if (result.error) { reject(new Error(JSON.stringify(result.error))); }
          else if (result.result && result.result.content && result.result.content[0]) {
            resolve(JSON.parse(result.result.content[0].text));
          } else { resolve(result); }
        } catch (e) { reject(new Error(e.message)); }
      });
    });
    req.on('error', reject);
    req.on('timeout', () => { req.destroy(); reject(new Error('Timeout')); });
    req.write(payload);
    req.end();
  });
}

// ======================== NODE RELEVANCE FILTER ========================
// Returns true if the node path is relevant to the target product category.
// Customize this per category — the default checks for keyword overlap.
function isRelevantNode(node, keywordTokens) {
  const path = (node.nodeLabelPath || '').toLowerCase();
  const locale = (node.nodeLabelPathLocale || '').toLowerCase();
  const combined = path + ' ' + locale;

  // At least 2 keyword tokens should match the node path or the path
  // should contain the category keyword substring
  const matchCount = keywordTokens.filter(t => combined.includes(t)).length;
  const exactMatch = combined.includes(CATEGORY_KEYWORD.toLowerCase());

  // Exclude clearly unrelated top-level categories
  const excludePatterns = [
    'office products', 'patio, lawn', 'grocery', 'beauty', 'clothing',
    'toys', 'baby', 'video games', 'books', 'cds', 'music', 'cell phone',
    'electronics', 'pet supplies', 'home & kitchen'
  ];
  const hasExclude = excludePatterns.some(p => path.startsWith(p));

  return !hasExclude && (exactMatch || matchCount >= 2);
}

// ======================== PRODUCT TYPE FILTER ========================
// Tiered exclusion matching build_data_from_excel.js

function isSpringHoseClamp(title) {
  if (!title) return false;
  const t = title.toLowerCase();
  const includePatterns = [
    'spring band hose clamp', 'spring band clamp', 'spring hose clamp',
    'spring hose clip', 'spring band type', 'spring type hose clamp',
    'spring clamp', 'spring clip', 'spring band clip',
    'constant tension hose clamp', 'constant tension clamp',
    'spring steel hose clamp', 'spring steel clamp',
    'spring band hose clip'
  ];
  if (!includePatterns.some(p => t.includes(p))) return false;
  const hardExcludes = [
    't-bolt', 't bolt', 'tbolt', 'worm gear', 'wormgear',
    'quick release', 'quick-release', 'nylon', 'snap grip', 'snap-grip',
    'ear clamp', 'ear clamps', 'v band', 'v-band',
    'cable clamp', 'wire clamp', 'rope clamp',
    'dishwasher', 'garbage disposal', 'inlet connector',
    'woodwork', 'backdrop', 'photography', 'balloon',
    'pool cover', 'tarp', 'craft',
    'radiator hose clamp tool', 'clamp tool', 'plier tool',
    'hose clamp tool', 'hose removal tool'
  ];
  if (hardExcludes.some(p => t.includes(p))) return false;
  const toolWords = ['plier', 'pliers', 'remover', 'removal tool'];
  const kitWords = ['kit', 'assortment', 'pcs', 'pack', 'sizes', 'piece', 'set'];
  if (toolWords.some(w => t.includes(w)) && !kitWords.some(w => t.includes(w))) return false;
  const hoseContext = ['hose', 'fuel line', 'water pipe', 'vacuum hose', 'air hose', 'silicone', 'tube', 'pipe'];
  const hasHoseContext = hoseContext.some(h => t.includes(h));
  if (!hasHoseContext) {
    const contextExcludes = ['hump hose', 'intercooler', 'diesel', 'exhaust clamp', 'grease gun', 'grease coupler', 'fuel filter', 'brake bleed'];
    if (contextExcludes.some(p => t.includes(p))) return false;
  }
  if (!hasHoseContext) return false;
  return true;
}

function isTargetProduct(title) {
  const kw = CATEGORY_KEYWORD.toLowerCase();
  if (kw.includes('spring') && (kw.includes('clamp') || kw.includes('hose'))) {
    return isSpringHoseClamp(title);
  }
  // Other categories: use simple keyword matching
  const t = title.toLowerCase();
  return t.includes(kw);
}

async function main() {
  console.log('=== BSR Category Cross-Validation v3 (Multi-Node Top 100) ===');
  console.log('Category keyword: ' + CATEGORY_KEYWORD);
  console.log('Min units: ' + MIN_UNITS);
  console.log('');

  // Step 1: Find ALL category nodes
  console.log('[1/5] Finding all category nodes for: ' + CATEGORY_KEYWORD);
  const nodeResult = await mcpCall('product_node', {
    marketplace: MARKETPLACE,
    keyword: CATEGORY_KEYWORD
  });
  const allNodes = nodeResult?.data || [];
  if (allNodes.length === 0) {
    console.error('ERROR: No category nodes found for "' + CATEGORY_KEYWORD + '"');
    process.exit(1);
  }
  console.log('  Total nodes returned: ' + allNodes.length);

  // Tokenize keyword for relevance matching
  const keywordTokens = CATEGORY_KEYWORD.toLowerCase().split(/\s+/);

  // Filter relevant nodes
  const relevantNodes = allNodes.filter(n => isRelevantNode(n, keywordTokens));
  console.log('  Relevant nodes after filtering: ' + relevantNodes.length);
  relevantNodes.forEach((n, i) => {
    console.log('    [' + (i + 1) + '] ' + n.nodeLabelPath + ' (' + n.products + ' products)');
  });
  console.log('');

  // Step 2: Fetch Top 100 from EACH relevant node using product_research (2 pages × 50)
  // market_product_concentration caps at 10 results → always use product_research instead
  console.log('[2/5] Scanning Top 100 from each relevant node via product_research...');
  const allBsrItems = [];
  const seenAsins = new Set();

  for (let i = 0; i < relevantNodes.length; i++) {
    const node = relevantNodes[i];
    const nodeIdPath = node.nodeIdPath;
    const nodeLabelPath = node.nodeLabelPath;
    console.log('  Node ' + (i + 1) + '/' + relevantNodes.length + ': ' + nodeLabelPath + ' (id=' + node.nodeId + ')');

    let nodeAdded = 0;
    try {
      // Paginate through up to 2 pages (50 per page = top 100)
      for (let page = 1; page <= 2; page++) {
        const prResult = await mcpCall('product_research', {
          marketplace: MARKETPLACE,
          keyword: '',  // empty keyword — browse node by rank
          nodeIdPath: nodeIdPath,
          page: page,
          size: 50
        });

        const items = prResult?.data?.items || prResult?.data || prResult?.items || [];
        if (items.length === 0) break;

        let addedThisPage = 0;
        items.forEach(item => {
          const asin = item.asin || item.childAsin;
          if (!asin || seenAsins.has(asin)) return;

          seenAsins.add(asin);
          allBsrItems.push({
            asin: asin,
            brand: item.brand || item.seller || '',
            totalUnits: item.totalUnits || item.units || 0,
            ranking: item.ranking || item.rank || 0,
            price: item.price || 0,
            title: item.title || '',
            sourceNode: nodeLabelPath + ' (p' + page + ')',
            ratings: item.ratings || 0,
            rating: item.rating || 0,
            variations: item.variations || 0,
            parent: item.parentAsin || asin
          });
          addedThisPage++;
          nodeAdded++;
        });

        console.log('    Page ' + page + ': ' + items.length + ' returned, ' + addedThisPage + ' new unique');

        // If fewer than 50 returned, no more pages
        if (items.length < 50) break;
      }
    } catch (e) {
      console.log('    ERROR: ' + e.message);
    }
    console.log('    Total new from node: ' + nodeAdded);
  }

  console.log('');
  console.log('  Total unique items across all nodes: ' + allBsrItems.length);
  console.log('');
  // Step 3: Filter for target products
  console.log('[3/5] Filtering for target products with units > ' + MIN_UNITS + '...');
  const targetItems = [];
  const skippedItems = [];
  allBsrItems.forEach(item => {
    const ok = isTargetProduct(item.title || '');
    if (ok && item.totalUnits > MIN_UNITS) {
      targetItems.push({
        asin: item.asin, brand: item.brand, units: item.totalUnits,
        rank: item.ranking, price: item.price, title: item.title,
        sourceNode: item.sourceNode, ratings: item.ratings, rating: item.rating
      });
    } else {
      skippedItems.push({ asin: item.asin, title: item.title, units: item.totalUnits, reason: !ok ? 'not-target' : 'low-units', sourceNode: item.sourceNode });
    }
  });

  console.log('  Target products: ' + targetItems.length);
  console.log('  Skipped: ' + skippedItems.length);
  if (skippedItems.length > 0 && skippedItems.length <= 20) {
    skippedItems.forEach(s => {
      console.log('    SKIP: ' + s.asin + ' | ' + s.reason + ' | units=' + s.units + ' | ' + s.title.substring(0, 80));
    });
  }
  console.log('');

  // Step 4: Cross-reference with existing competitors (from Excel export)
  console.log('[4/5] Cross-referencing with existing competitor list...');
  let existingData = { parentASINs: new Set(), allASINs: new Set() };
  try {
    const wb = XLSX.readFile(COMPETITORS_FILE);
    const ws = wb.Sheets[wb.SheetNames[0]];
    const rows = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
    // Row 0 = header, data starts row 1
    // col 0 = ASIN, col 8 = 父ASIN (parent)
    for (let i = 1; i < rows.length; i++) {
      const asin = rows[i][0];
      const parent = rows[i][8];
      if (asin) existingData.allASINs.add(asin);
      if (parent) {
        existingData.parentASINs.add(parent);
        existingData.allASINs.add(parent);
      }
    }
    console.log('  Existing parents: ' + existingData.parentASINs.size);
    console.log('  Existing ASINs (parents+children): ' + existingData.allASINs.size);
  } catch (e) {
    console.log('  WARNING: Cannot read competitor file: ' + e.message);
  }

  console.log('');
  console.log('=== RESULTS ===');

  const newCompetitors = targetItems.filter(item =>
    !existingData.allASINs.has(item.asin) && !existingData.parentASINs.has(item.asin)
  );
  const existingCompetitors = targetItems.filter(item =>
    existingData.allASINs.has(item.asin) || existingData.parentASINs.has(item.asin)
  );

  console.log('');
  console.log('--- Already in competitor list (' + existingCompetitors.length + ') ---');
  existingCompetitors.forEach(c => {
    console.log('  #' + c.rank + ' | ' + c.asin + ' | ' + c.brand + ' | units=' + c.units + ' | $' + c.price + ' | from: ' + c.sourceNode);
  });

  console.log('');
  console.log('--- NEW competitors found via BSR (' + newCompetitors.length + ') ---');
  if (newCompetitors.length > 0) {
    newCompetitors.forEach(c => {
      console.log('  #' + c.rank + ' | ' + c.asin + ' | ' + c.brand + ' | units=' + c.units + ' | $' + c.price + ' | rating=' + c.rating + ' | ratings=' + c.ratings);
      console.log('    ' + c.title);
      console.log('    Source node: ' + c.sourceNode);
    });
    const outFile = path.join(OUT_DIR, 'bsr_new_competitors.json');
    fs.writeFileSync(outFile, JSON.stringify(newCompetitors, null, 2));
    console.log('');
    console.log('  Saved to bsr_new_competitors.json — run competitor_lookup on these to get children.');
  } else {
    console.log('  (none — all BSR Top 10 target products already covered)');
  }

  console.log('');
  console.log('=== SUMMARY ===');
  console.log('Nodes checked: ' + relevantNodes.length);
  console.log('Total unique BSR items: ' + allBsrItems.length);
  console.log('Target products >' + MIN_UNITS + ' units: ' + targetItems.length);
  console.log('Already in competitor list: ' + existingCompetitors.length);
  console.log('New from BSR: ' + newCompetitors.length);
  console.log('');
  console.log('Node sources breakdown:');
  const nodeSummary = {};
  allBsrItems.forEach(item => {
    const key = item.sourceNode || 'unknown';
    nodeSummary[key] = (nodeSummary[key] || 0) + 1;
  });
  Object.entries(nodeSummary).forEach(([node, count]) => {
    console.log('  ' + node + ': ' + count + ' items');
  });
}

main().catch(e => { console.error('FATAL:', e.message); process.exit(1); });

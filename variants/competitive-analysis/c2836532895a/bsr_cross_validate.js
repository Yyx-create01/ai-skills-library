// BSR Category Cross-Validation Script v4 — Multi-Node Top 100
// Usage:
//   node bsr_cross_validate.js --keyword "Grease Guns" [--minUnits 50] [--competitors "file.xlsx"]
//   node bsr_cross_validate.js --keyword "Grease Guns" --groups "all_groups_data_xxx.json"
//
// Finds competitors missed by keyword-based approach via BSR Top 100 in ALL relevant category nodes.
// Uses product_research pagination per node (2 pages × 50 = Top 100).
//
// Exported: { crossValidateBsr } — usable as module by run_all.js

const fs = require('fs');
const path = require('path');
const XLSX = require('xlsx');
const { mcpCall } = require('./mcp_helper');

// Parse CLI args
function parseArgs(argv) {
  const args = {};
  argv.slice(2).forEach((arg, i, arr) => {
    if (arg.startsWith('--')) {
      const key = arg.slice(2);
      const val = arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : 'true';
      args[key] = val;
    }
  });
  return args;
}

// ======================== NODE RELEVANCE FILTER ========================
// Returns true if the node path is relevant to the target product category.
function isRelevantNode(node, keywordTokens, categoryKeyword) {
  const path = (node.nodeLabelPath || '').toLowerCase();
  const locale = (node.nodeLabelPathLocale || '').toLowerCase();
  const combined = path + ' ' + locale;

  const matchCount = keywordTokens.filter(t => combined.includes(t)).length;
  const exactMatch = combined.includes(categoryKeyword.toLowerCase());

  const excludePatterns = [
    'office products', 'patio, lawn', 'grocery', 'beauty', 'clothing',
    'toys', 'baby', 'video games', 'books', 'cds', 'music', 'cell phone',
    'electronics', 'pet supplies', 'home & kitchen'
  ];
  const hasExclude = excludePatterns.some(p => path.startsWith(p));

  return !hasExclude && (exactMatch || matchCount >= 2);
}

// ======================== PRODUCT TYPE FILTER ========================
// Token-based generic filter with specialized overrides for complex categories.
//
// Generic algorithm:
//   1. Exact keyword phrase match → accept (fast path, most reliable)
//   2. Split keyword into tokens, identify "main noun" (last token)
//   3. Main noun MUST be present in title (filters category-level noise)
//   4. At least 50% of remaining tokens must also match
//   5. Single-token keywords: exact match only (too ambiguous otherwise)
//
// Specialized filters (spring hose clamp, grease gun coupler) are auto-detected
// from keyword content. Products can also provide a custom filter via config.
function isTargetProduct(title, categoryKeyword, strictFilter) {
  if (!title) return false;
  const t = title.toLowerCase();
  const kw = categoryKeyword.toLowerCase();

  // Custom filter provided by product config takes priority
  if (typeof strictFilter === 'function') {
    return strictFilter(title);
  }

  // Spring hose clamp / constant tension clamp — specialized matching
  if (kw.includes('spring') && (kw.includes('clamp') || kw.includes('hose'))) {
    return isSpringHoseClamp(title);
  }

  // Grease gun coupler — specialized matching
  if (kw.includes('grease') && (kw.includes('gun') || kw.includes('coupler'))) {
    return isGreaseGunCoupler(title);
  }

  // Generic token-based matching
  // 1. Exact phrase match (fast path, most reliable)
  if (t.includes(kw)) return true;

  // 2. Tokenize — filter out very short tokens (<2 chars)
  const tokens = kw.split(/\s+/).filter(tok => tok.length >= 2);
  if (tokens.length === 0) return false;

  // 3. Single token: require exact match (too ambiguous for partial)
  if (tokens.length === 1) return t.includes(tokens[0]);

  // 4. Multi-token: main noun (last token) MUST match
  const mainNoun = tokens[tokens.length - 1];
  if (!t.includes(mainNoun)) return false;

  // 5. At least 50% of other tokens must also match
  const otherTokens = tokens.slice(0, -1);
  if (otherTokens.length === 0) return true;
  const otherMatch = otherTokens.filter(tok => t.includes(tok)).length;
  return otherMatch >= Math.ceil(otherTokens.length / 2);
}

function isSpringHoseClamp(title) {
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

function isGreaseGunCoupler(title) {
  const t = title.toLowerCase();
  if (!t.includes('grease') || (!t.includes('coupler') && !t.includes('connector') && !t.includes('adapter') && !t.includes('fitting'))) return false;
  const excludes = ['grease gun', 'grease pump', 'grease hose', 'grease tube', 'grease cartridge'];
  // Allow "grease gun coupler" (exact match to category)
  if (t.includes('grease gun coupler') || t.includes('grease coupler')) return true;
  if (excludes.some(p => t.includes(p)) && !t.includes('coupler')) return false;
  return true;
}

// ======================== EXISTING COMPETITOR LOADING ========================
function loadExistingAsins(competitorsPath) {
  const data = { parentASINs: new Set(), allASINs: new Set() };
  try {
    if (!competitorsPath || !fs.existsSync(competitorsPath)) return data;
    const ext = path.extname(competitorsPath).toLowerCase();
    if (ext === '.json') {
      const groups = JSON.parse(fs.readFileSync(competitorsPath, 'utf8'));
      (Array.isArray(groups) ? groups : []).forEach(g => {
        if (g.parent) data.parentASINs.add(g.parent);
        if (g.parent) data.allASINs.add(g.parent);
        (g.children || []).forEach(c => { if (c.asin) data.allASINs.add(c.asin); });
      });
    } else if (ext === '.xlsx') {
      const wb = XLSX.readFile(competitorsPath);
      const ws = wb.Sheets[wb.SheetNames[0]];
      const rows = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
      for (let i = 1; i < rows.length; i++) {
        const asin = rows[i][0];
        const parent = rows[i][8];
        if (asin) data.allASINs.add(asin);
        if (parent) { data.parentASINs.add(parent); data.allASINs.add(parent); }
      }
    }
    return data;
  } catch (_) { return data; }
}

// ======================== MAIN LOGIC (exported for run_all.js) ========================
async function crossValidateBsr({
  categoryKeyword, marketplace = 'US', minUnits = 50,
  competitorsFile = null, dataDir = null, log = console.log,
  filterTitle = null  // optional: (title) => boolean for custom product matching
}) {
  log('=== BSR Category Cross-Validation ===');
  log('Category keyword: ' + categoryKeyword);
  log('Min units: ' + minUnits);
  log('');

  // Step 1: Find ALL category nodes
  log('[1/4] Finding category nodes for: ' + categoryKeyword);
  const nodeResult = await mcpCall('product_node', {
    marketplace, keyword: categoryKeyword
  });
  const allNodes = nodeResult?.data || [];
  if (allNodes.length === 0) {
    log('WARNING: No category nodes found. Skipping BSR cross-validation.');
    return { newCompetitors: [], existingCompetitors: [], allBsrItems: [], relevantNodes: [] };
  }
  log('  Total nodes returned: ' + allNodes.length);

  const keywordTokens = categoryKeyword.toLowerCase().split(/\s+/);
  const relevantNodes = allNodes.filter(n => isRelevantNode(n, keywordTokens, categoryKeyword));
  log('  Relevant nodes after filtering: ' + relevantNodes.length);
  relevantNodes.forEach((n, i) => {
    log('    [' + (i + 1) + '] ' + n.nodeLabelPath + ' (' + n.products + ' products)');
  });
  log('');

  // Step 2: Fetch Top 100 from each relevant node
  log('[2/4] Scanning Top 100 from each relevant node via product_research...');
  const allBsrItems = [];
  const seenAsins = new Set();

  for (let i = 0; i < relevantNodes.length; i++) {
    const node = relevantNodes[i];
    const nodeIdPath = node.nodeIdPath;
    const nodeLabelPath = node.nodeLabelPath;
    log('  Node ' + (i + 1) + '/' + relevantNodes.length + ': ' + nodeLabelPath + ' (id=' + node.nodeId + ')');

    let nodeAdded = 0;
    try {
      for (let page = 1; page <= 2; page++) {
        const prResult = await mcpCall('product_research', {
          marketplace,
          keyword: '',
          nodeIdPath,
          page,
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
            asin,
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

        log('    Page ' + page + ': ' + items.length + ' returned, ' + addedThisPage + ' new unique');
        if (items.length < 50) break;
      }
    } catch (e) {
      log('    ERROR: ' + e.message);
    }
    log('    Total new from node: ' + nodeAdded);
  }

  log('');
  log('  Total unique items across all nodes: ' + allBsrItems.length);
  log('');

  // Step 3: Filter for target products
  log('[3/4] Filtering for target products with units > ' + minUnits + '...');
  const targetItems = [];
  allBsrItems.forEach(item => {
    const ok = isTargetProduct(item.title || '', categoryKeyword, filterTitle);
    if (ok && item.totalUnits > minUnits) {
      targetItems.push({
        asin: item.asin, brand: item.brand, units: item.totalUnits,
        rank: item.ranking, price: item.price, title: item.title,
        sourceNode: item.sourceNode, ratings: item.ratings, rating: item.rating
      });
    }
  });

  log('  Target products: ' + targetItems.length);
  log('');

  // Step 4: Cross-reference with existing competitors
  log('[4/4] Cross-referencing with existing competitor list...');
  const existingData = loadExistingAsins(competitorsFile);
  log('  Existing parents: ' + existingData.parentASINs.size);
  log('  Existing ASINs (parents+children): ' + existingData.allASINs.size);

  const newCompetitors = targetItems.filter(item =>
    !existingData.allASINs.has(item.asin) && !existingData.parentASINs.has(item.asin)
  );
  const existingCompetitors = targetItems.filter(item =>
    existingData.allASINs.has(item.asin) || existingData.parentASINs.has(item.asin)
  );

  log('');
  log('=== BSR RESULTS ===');
  log('Already in competitor list: ' + existingCompetitors.length);
  log('New from BSR: ' + newCompetitors.length);

  if (newCompetitors.length > 0) {
    log('');
    log('--- NEW competitors found via BSR ---');
    newCompetitors.forEach(c => {
      log('  #' + c.rank + ' | ' + c.asin + ' | ' + c.brand + ' | units=' + c.units + ' | $' + c.price);
      log('    ' + (c.title || '').substring(0, 100));
      log('    Source: ' + c.sourceNode);
    });
  }

  return { newCompetitors, existingCompetitors, allBsrItems, relevantNodes };
}

// ======================== CLI ========================
async function main() {
  const args = parseArgs(process.argv);

  const categoryKeyword = args.keyword || 'Grease Guns';
  const marketplace = args.marketplace || 'US';
  const minUnits = parseInt(args.minUnits) || 50;
  const dataDir = args.dataDir || __dirname;
  const competitorsFile = args.competitors || args.groups || null;

  const result = await crossValidateBsr({
    categoryKeyword, marketplace, minUnits,
    competitorsFile, dataDir
  });

  // Save results
  if (result.newCompetitors.length > 0 && dataDir) {
    const outFile = args.out || path.join(dataDir, 'bsr_new_competitors.json');
    fs.writeFileSync(outFile, JSON.stringify(result.newCompetitors, null, 2));
    console.log('');
    console.log('Saved new competitors to: ' + outFile);
  }

  console.log('');
  console.log('=== SUMMARY ===');
  console.log('Nodes checked: ' + result.relevantNodes.length);
  console.log('Total unique BSR items: ' + result.allBsrItems.length);
  console.log('New from BSR: ' + result.newCompetitors.length);
}

// Allow require() from run_all.js
module.exports = { crossValidateBsr, isTargetProduct, isRelevantNode, loadExistingAsins };

// Run CLI if called directly
if (require.main === module) {
  main().catch(e => { console.error('FATAL:', e.message); process.exit(1); });
}

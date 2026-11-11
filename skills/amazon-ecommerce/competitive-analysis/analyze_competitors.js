// Universal competitor relevance analyzer
// Automatically detects and flags irrelevant products from any category data source
// Usage: node analyze_competitors.js <groups_json> <category_definition>
// Integrated into parse scripts via module exports

const fs = require('fs');

// ============================================================
// CATEGORY DEFINITIONS — add new categories here
// ============================================================
function getCategoryConfig(categoryName) {
  const configs = {
    'hose clamp pliers': {
      coreProductNouns: ['plier', 'pliers', 'clamp tool', 'removal tool', 'clamp plier'],
      coreFunctions: ['remove', 'install', 'release', 'grip', 'clamp removal', 'clamp installation'],
      confusionCategories: [
        {
          name: 'Pinch-Off Pliers',
          signals: {
            titlePatterns: ['pinch off', 'pinch-off', 'pinch clamp', 'line clamp', 'pinch plier', 'fluid line pinch', 'pinch tool'],
            materialFlags: ['plastic', 'nylon'],
            excludeIf: 'onlyPinchOff'
          },
          reason: '夹断软管工具（pinch hose），非安装/拆卸管夹'
        },
        {
          name: 'Ear Clamp Kits',
          signals: {
            titlePatterns: ['single ear', 'ear clamp'],
            kitIndicators: ['pcs', 'pc', 'sizes', 'assortment', 'kit'],
            primaryProduct: 'clamps',
            excludeAlways: true
          },
          reason: '主产品是耳夹卡箍（ear clamps），钳子只是配件'
        },
        {
          name: 'Spring/Band Clamp Kits',
          signals: {
            titlePatterns: ['spring band hose clamp', 'spring hose clamps', 'hose clamp assortment', 'band hose clamp kit', 'spring band clamp'],
            kitIndicators: ['pcs', 'pc', 'sizes', 'assortment', 'kit'],
            primaryProduct: 'clamps',
            excludeAlways: true
          },
          reason: '主产品是弹簧夹/卡箍套件，钳子只是配件'
        },
        {
          name: 'CV Boot / Axle Boot Tools',
          signals: { titlePatterns: ['cv boot', 'cv joint', 'axle boot'], excludeAlways: true },
          reason: 'CV 防尘套专用工具，不同品类'
        },
        {
          name: 'Fuel Line Disconnect Tools',
          signals: {
            titlePatterns: ['fuel line disconnect', 'disconnect tool', 'disconnect set', 'fuel line plier',
              'fuel line tool', 'disconnect plier', 'disconnecting plier', 'fuel line set', 'fuel filter caliper'],
            excludeAlways: true
          },
          reason: '主要功能是油管断开/拆卸，不是管夹操作'
        },
        {
          name: 'Electrical / Wire Tools',
          signals: {
            titlePatterns: ['electrical disconnect', 'electrical connector', 'wire connector',
              'wire stripper', 'terminal', 'crimping tool', 'spark plug', 'ignition'],
            excludeAlways: true
          },
          reason: '电气/接线工具，完全不同品类'
        },
        {
          name: 'Pneumatic / Plumbing Tools',
          signals: { titlePatterns: ['pex clamp', 'push to connect', 'pneumatic tube', 'air line'], excludeAlways: true },
          reason: '气动/管道工具，完全不同品类'
        },
        {
          name: 'Diagnostic / Pressure Testers',
          signals: { titlePatterns: ['pressure tester', 'coolant tester', 'vacuum refill', 'pressure test kit'], excludeAlways: true },
          reason: '诊断/测试仪器，不是手动工具'
        },
        {
          name: 'T-Bolt / Worm Gear / Hardware Clamps',
          signals: {
            titlePatterns: ['t-bolt hose clamp', 't bolt clamp', 'worm gear clamp', 'worm drive clamp',
              't-bolt clamp', 'heavy duty clamp', 'hose clamp stainless steel', 'hose clamps stainless steel'],
            excludeAlways: true
          },
          reason: '主产品是卡箍硬件（T型螺栓/蜗杆式），不是管夹钳工具'
        },
        {
          name: 'Plastic / Nylon Tools',
          signals: { materialFlags: ['plastic', 'nylon'], requirePliers: true },
          reason: '塑料/尼龙材质夹钳，不是金属管夹钳'
        }
      ],
      requiredKeywords: ['plier', 'clamp tool', 'clamp plier', 'hose clamp'],
      minParentUnits: 50
    }
  };

  for (const [key, config] of Object.entries(configs)) {
    if (categoryName.toLowerCase().includes(key) || key.includes(categoryName.toLowerCase())) {
      return { name: key, ...config };
    }
  }
  return null;
}

// ============================================================
// PRODUCT ANALYSIS
// ============================================================
function analyzeProduct(product, config) {
  const title = ((product.title || '') + ' ' + (product.sku || '')).toLowerCase();
  const signals = {
    hasPliers: /plier/i.test(title),
    hasClamp: /clamp/i.test(title),
    hasKit: /kit|assortment|set/i.test(title),
    hasQuantity: /\d+\s*(pc|pcs|piece|pack|sizes)/i.test(title),
    hasSizeRange: /\d+-\d+\s*(mm|in)/i.test(title),
    materials: [],
    functions: [],
    flags: [],
    confusionMatches: []
  };

  // Detect materials
  if (title.includes('plastic')) signals.materials.push('plastic');
  if (title.includes('nylon')) signals.materials.push('nylon');
  if (title.includes('carbon steel') || title.includes('碳钢')) signals.materials.push('carbon-steel');
  if (title.includes('stainless') || title.includes('304') || title.includes('不锈钢')) signals.materials.push('stainless');
  if (title.includes('chrome vanadium') || title.includes('cr-v')) signals.materials.push('cr-v');

  // Detect functions
  if (/pinch\s*(off|off|clamp)/i.test(title)) signals.functions.push('pinch-off');
  if (/remove|removal|remover/i.test(title)) signals.functions.push('removal');
  if (/install/i.test(title)) signals.functions.push('installation');
  if (/disconnect/i.test(title)) signals.functions.push('disconnect');
  if (/test|tester|pressure|vacuum/i.test(title)) signals.functions.push('testing');
  if (/crimp/i.test(title)) signals.functions.push('crimping');
  if (/lock/i.test(title)) signals.functions.push('locking');

  // Check against confusion categories
  for (const cc of config.confusionCategories) {
    let matchScore = 0;
    let reasons = [];

    // Check title patterns
    if (cc.signals.titlePatterns) {
      for (const pat of cc.signals.titlePatterns) {
        if (title.includes(pat)) {
          matchScore += 2;
          reasons.push('标题含 "' + pat + '"');
        }
      }
    }

    // Check material flags
    if (cc.signals.materialFlags) {
      for (const mat of cc.signals.materialFlags) {
        if (signals.materials.includes(mat)) {
          matchScore += 2;
          reasons.push('材质: ' + mat);
        }
      }
    }

    // Check primary product indicators (clamp kits where clamps are the product, pliers is accessory)
    if (cc.signals.primaryProduct === 'clamps' && cc.signals.kitIndicators) {
      const hasKitIndicator = cc.signals.kitIndicators.some(function(k) {
        return (new RegExp('\\d+\\s*' + k, 'i')).test(title);
      });
      if (hasKitIndicator && /(spring|band|ear|hose)\s*(hose\s*)?clamp/i.test(title)) {
        matchScore += 3;
        reasons.push('主产品是卡箍套件（非钳子）');
      }
    }

    // Guard: if title is about pliers and clamp patterns appear in application context
    // ("for spring band hose clamps"), down-weight clamp-kit signals
    if (cc.signals.primaryProduct === 'clamps' && signals.hasPliers && matchScore >= 2) {
      var clampIdx = title.search(/(spring|band|ear)\s*(hose\s*)?clamp/i);
      if (clampIdx >= 0) {
        var beforeClamp = title.substring(0, clampIdx);
        // If "plier/tool" appears before "clamp" with a preposition connecting them
        // → clamps are APPLICATION, not product (e.g., "Pliers for Spring Band Hose Clamps")
        if (/\b(for|to|of|remov|install)\s*$/i.test(beforeClamp)) {
          matchScore = Math.max(0, matchScore - 4);
          reasons = reasons.filter(function(r) { return !r.includes('主产品是卡箍'); });
        }
      }
    }

    // Determine exclusion threshold
    // Clamp-kit categories need BOTH pattern + kit indicator → score >= 5
    // Other excludeAlways categories only need a single pattern → score >= 2
    var minScore = 2;
    if (cc.signals.excludeAlways && cc.signals.primaryProduct === 'clamps') {
      minScore = 5;
    }

    // Check exclude conditions
    if (cc.signals.excludeAlways && matchScore >= minScore) {
      signals.flags.push({ type: cc.name, score: matchScore, reasons: reasons, exclude: true });
    } else if (cc.signals.excludeIf === 'onlyPinchOff' && matchScore >= 2) {
      // Only exclude if NO genuinely different pliers types co-exist
      // These indicate a multi-tool set that includes pinch-off as one component
      var otherPliersTypes = ['spring clamp plier', 'flat band plier', 'ear clamp plier', 'clic-r', 'cv boot', 'fuel line disconnect plier'];
      var hasOtherPliersType = otherPliersTypes.some(function(t) { return title.includes(t); });
      var isPlasticOrNylon = signals.materials.includes('plastic') || signals.materials.includes('nylon');

      if (isPlasticOrNylon) {
        // Plastic/nylon pinch-off = always exclude (not metal hose clamp pliers)
        signals.flags.push({ type: cc.name, score: matchScore, reasons: reasons.concat(['塑料/尼龙材质']), exclude: true });
      } else if (!hasOtherPliersType) {
        // No other pliers types mentioned = pure pinch-off
        signals.flags.push({ type: cc.name, score: matchScore, reasons: reasons.concat(['纯夹断功能，无其他管夹钳类型']), exclude: true });
      }
      // If hasOtherPliersType: multi-tool set → keep
    }
  }

  // Auto-detect: product where quantity describes clamps, not pliers
  // Pattern 1: "130 PCS Spring Band Hose Clamp Kit/Assortment/Set..."
  var ppm = title.match(/(\d+)\s*(pc|pcs|piece|pack)\s+(.+?)(\s+(kit|set|assortment|with|includes))/i);
  if (ppm) {
    var productDesc = ppm[3];
    if (/spring|band|ear|hose\s*clamp/i.test(productDesc) && !/plier/i.test(productDesc)) {
      signals.flags.push({ type: 'Clamp Kit (Auto-detected)', score: 4,
        reasons: ['数量修饰的是卡箍（' + productDesc + '）而非钳子'], exclude: true });
    }
  }

  // Pattern 2: "N Pack/Pcs T-Bolt/Worm Gear Hose Clamp" — clamps are the product
  // Stricter: clamps keyword must appear BEFORE "plier" in the title
  var clampFirstMatch = title.match(/(\d+)\s*(pc|pcs|piece|pack|count)\s+(.{5,80}?)\b(t-bolt|t bolt|worm gear|worm drive|pipe clamp|exhaust clamp|marman clamp|v-band clamp|heavy duty clamp)\b/i);
  if (clampFirstMatch && !signals.flags.some(function(f) { return f.exclude; })) {
    var clampDesc = clampFirstMatch[3] + ' ' + clampFirstMatch[4];
    var pliersIdx = title.indexOf('plier');
    var clampIdx = clampFirstMatch.index;
    // Only exclude if clamp quantity appears before any pliers mention (clamps are primary)
    if (pliersIdx < 0 || clampIdx < pliersIdx) {
      signals.flags.push({ type: 'Clamps Product (Auto-detected)', score: 4,
        reasons: ['主产品是卡箍硬件（' + clampDesc.trim().substring(0, 60) + '），钳子仅为关键词堆砌'], exclude: true });
    }
  }

  // Auto-detect: fuel line + clamps combo (e.g., "Fuel Line with Hose Clamp Pliers & 50Pcs Clamps")
  if (title.includes('fuel line') && title.includes('clamp') && /\d+\s*pcs\s*clamp/i.test(title)) {
    if (!signals.flags.some(function(f) { return f.exclude; })) {
      signals.flags.push({ type: 'Fuel Line + Clamps Kit (Auto-detected)', score: 4,
        reasons: ['油管+卡箍套装，钳子只是配件'], exclude: true });
    }
  }

  return signals;
}

// ============================================================
// MAIN ANALYSIS
// ============================================================
function analyzeAll(groupsData, categoryName) {
  var config = getCategoryConfig(categoryName);
  if (!config) {
    console.error('ERROR: No category config found for "' + categoryName + '".');
    console.error('Available categories: hose clamp pliers');
    console.error('Add new category definitions in getCategoryConfig().');
    process.exit(1);
  }

  console.log('=== Category: ' + config.name + ' ===');
  console.log('Core product nouns: ' + config.coreProductNouns.join(', '));
  console.log('Core functions: ' + config.coreFunctions.join(', '));
  console.log('Confusion categories to detect: ' + config.confusionCategories.map(function(c) { return c.name; }).join(', '));
  console.log('');

  var results = { keep: [], exclude: [], borderline: [] };

  for (var gi = 0; gi < groupsData.length; gi++) {
    var group = groupsData[gi];
    var allChildrenIrrelevant = true;
    var anyChildRelevant = false;

    for (var ci = 0; ci < (group.children || []).length; ci++) {
      var child = group.children[ci];
      var signals = analyzeProduct({ title: child.name || child.sku || '', sku: child.sku || '' }, config);

      if (signals.flags.some(function(f) { return f.exclude; })) {
        child._signals = signals;
      } else {
        anyChildRelevant = true;
        allChildrenIrrelevant = false;
      }
    }

    // Also check parent-level title
    var parentSignals = analyzeProduct({ title: group.title || '', sku: '' }, config);

    if (allChildrenIrrelevant && group.children.length > 0) {
      // ALL children are irrelevant
      var allReasons = [];
      group.children.forEach(function(c) {
        if (c._signals) {
          c._signals.flags.filter(function(f) { return f.exclude; }).forEach(function(f) { allReasons.push.apply(allReasons, f.reasons); });
        }
      });
      results.exclude.push({
        brand: group.brand,
        parent: group.parent,
        title: group.title,
        parentUnits: group.parentUnits,
        price: group.price,
        childCount: group.children.length,
        reasons: Array.from(new Set(allReasons))
      });
    } else if (parentSignals.flags.some(function(f) { return f.exclude; }) && !anyChildRelevant) {
      results.exclude.push({
        brand: group.brand,
        parent: group.parent,
        title: group.title,
        parentUnits: group.parentUnits,
        price: group.price,
        childCount: group.children.length,
        reasons: parentSignals.flags.filter(function(f) { return f.exclude; }).reduce(function(acc, f) { return acc.concat(f.reasons); }, [])
      });
    } else if (parentSignals.flags.length > 0 && anyChildRelevant) {
      // Some children relevant, some not → borderline for user review
      results.borderline.push({
        brand: group.brand,
        parent: group.parent,
        title: group.title,
        parentUnits: group.parentUnits,
        price: group.price,
        signals: parentSignals
      });
    } else {
      results.keep.push(group);
    }
  }

  return { config: config, results: results };
}

// ============================================================
// REPORT GENERATION
// ============================================================
function printReport(config, results) {
  var total = results.keep.length + results.exclude.length + results.borderline.length;

  console.log('');
  console.log('═══════════════════════════════════════════════');
  console.log('  AUTO-ANALYSIS RESULTS: ' + config.name.toUpperCase());
  console.log('═══════════════════════════════════════════════');
  console.log('  Total groups analyzed: ' + total);
  console.log('  AUTO-KEEP:   ' + results.keep.length + ' (confident)');
  console.log('  AUTO-EXCLUDE: ' + results.exclude.length + ' (confident)');
  console.log('  BORDERLINE:  ' + results.borderline.length + ' (needs review)');
  console.log('');

  if (results.exclude.length > 0) {
    console.log('--- AUTO-EXCLUDED (' + results.exclude.length + ' groups) ---');
    results.exclude.sort(function(a, b) { return b.parentUnits - a.parentUnits; }).forEach(function(g, i) {
      console.log((i + 1) + '. ' + g.brand + ' | ' + g.parent + ' | ' + g.parentUnits + 'u | $' + (g.price || 0));
      console.log('   Reasons: ' + g.reasons.join('; '));
      console.log('   Title: ' + g.title.substring(0, 120));
    });
  }

  if (results.borderline.length > 0) {
    console.log('');
    console.log('--- BORDERLINE — NEEDS USER REVIEW (' + results.borderline.length + ' groups) ---');
    results.borderline.sort(function(a, b) { return b.parentUnits - a.parentUnits; }).forEach(function(g, i) {
      console.log((i + 1) + '. ' + g.brand + ' | ' + g.parent + ' | ' + g.parentUnits + 'u | $' + (g.price || 0));
      console.log('   Title: ' + g.title.substring(0, 120));
    });
  }

  if (results.keep.length > 0) {
    console.log('');
    console.log('--- KEPT (' + results.keep.length + ' groups) ---');
    results.keep.sort(function(a, b) { return b.parentUnits - a.parentUnits; }).slice(0, 10).forEach(function(g, i) {
      console.log((i + 1) + '. ' + g.brand + ' | ' + g.parent + ' | ' + g.parentUnits + 'u | $' + (g.price || 0));
    });
    if (results.keep.length > 10) console.log('  ... and ' + (results.keep.length - 10) + ' more');
  }

  return results;
}

// ============================================================
// CLI
// ============================================================
function main() {
  var args = process.argv.slice(2);
  if (args.length < 2) {
    console.log('Usage: node analyze_competitors.js <groups_json_file> <category_name>');
    console.log('Example: node analyze_competitors.js all_groups_data_pliers.json "hose clamp pliers"');
    console.log('');
    console.log('Available categories:');
    console.log('  - hose clamp pliers');
    process.exit(1);
  }

  var jsonFile = args[0];
  var categoryName = args.slice(1).join(' ');

  if (!fs.existsSync(jsonFile)) {
    console.error('File not found: ' + jsonFile);
    process.exit(1);
  }

  var groupsData = JSON.parse(fs.readFileSync(jsonFile, 'utf8'));
  var result = analyzeAll(groupsData, categoryName);
  printReport(result.config, result.results);

  // Output exclusion summary
  if (result.results.exclude.length > 0) {
    console.log('');
    console.log('=== EXCLUSION SUMMARY ===');
    console.log('const excludeParents = new Set([');
    result.results.exclude.sort(function(a, b) { return b.parentUnits - a.parentUnits; }).forEach(function(g) {
      console.log("  '" + g.parent + "',   // " + g.brand + ' — ' + g.reasons.join('; '));
    });
    console.log(']);');
  }
}

// Module exports for use in parse scripts
module.exports = { getCategoryConfig: getCategoryConfig, analyzeAll: analyzeAll, analyzeProduct: analyzeProduct, printReport: printReport };

// Run as CLI if invoked directly
if (require.main === module) {
  main();
}

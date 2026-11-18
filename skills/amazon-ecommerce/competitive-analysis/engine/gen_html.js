// Unified HTML Report Generator — config-driven, product-agnostic
// Reads a product config + data files, outputs a complete HTML report.

const fs = require('fs');
const path = require('path');
const H = require('./helpers');

// ── Data loading ──
function loadData(config, dataDir) {
  const allGroups = H.normalizeGroups(JSON.parse(fs.readFileSync(path.join(dataDir, config.data.allGroupsFile), 'utf8')));
  const dataStatuses = {};
  const statusPath = path.join(dataDir, 'pipeline_status_' + config.productKey + '.json');
  const recorded = fs.existsSync(statusPath) ? JSON.parse(fs.readFileSync(statusPath, 'utf8')) : {};
  dataStatuses.bsr = recorded.bsr || 'not_recorded';
  function optional(field, fallback) {
    const file = config.data[field];
    if (!file || !fs.existsSync(path.join(dataDir, file))) {
      dataStatuses[field] = recorded[field] || 'missing'; return fallback;
    }
    const value = JSON.parse(fs.readFileSync(path.join(dataDir, file), 'utf8'));
    dataStatuses[field] = recorded[field] || (Object.keys(value).length ? 'available' : 'empty');
    return value;
  }
  const reviewSummaries = optional('reviewFile', {});
  const asinKeywords = optional('asinKeywordsFile', {});
  const keywordData = optional('keywordDataFile', []);
  allGroups.forEach(g => {
    g.subType = g.subType || (config.helpers?.classifyGroup || (() => '标准型'))(g.title);
    g._subCat = g.subCategory || (g.children || []).find(c => c.subCategory)?.subCategory || '';
    g.children.forEach(c => {
      // An unknown fee remains unknown; the old price-based fee estimator is not used.
      if (c.sales == null && Number.isFinite(c.price) && Number.isFinite(c.units)) c.sales = c.price * c.units;
      if (c.rating == null) c.rating = g.rating;
      if (c.ratings == null) c.ratings = g.ratings;
      if (!c.date) c.date = g.listingDate || '';
    });
  });
  return {allGroups, reviewSummaries, asinKeywords, keywordData, dataStatuses};
}

// ── Build child-per-row model ──
function buildRows(allGroups) {
  const rows = [];
  allGroups.forEach(group => {
    (group.children || []).forEach(child => {
      rows.push({
        ...child,
        parentAsin: group.parent,
        brand: group.brand,
        parentUnits: group.parentUnits,
        parentRevenue: group.parentRevenue || 0,
        mainBsr: group.mainBsr || group.bsr,
        mainCategory: group.mainCategory || '',
        subBsr: child.subBsr || group.subBsr || '',
        subCatName: group.category || '',
        subCategory: group.subCategory || '',
        parentListingDate: group.listingDate,
        childCount: (group.children || []).length,
        imageUrl: child.imageUrl || '',
        fba: child.fba ?? null,
        rating: child.rating || group.rating,
        ratings: child.ratings || group.ratings,
        date: child.date || group.listingDate,
        variantAttr: child.sku || child.name || '',
      });
    });
  });
  return rows;
}

// ── Parent color mapping ──
function buildParentColorMap(allGroups) {
  const colors = ['f0f4ff', 'fff7ed', 'f0fdf4', 'fef2f2', 'f5f3ff', 'fffbeb', 'ecfeff', 'fdf2f8', 'f0fdfa', 'fff1f2', 'f0f8ff'];
  const map = {};
  allGroups.forEach((g, i) => { map[g.parent] = '#' + colors[i % colors.length]; });
  return map;
}

// ── Section 1: competitor grid cell rendering ──
function renderCell(row, col, ctx) {
  const cfg = ctx.config;
  switch (col.type) {
    case 'seq': return ''; // handled by rowspan logic
    case 'image': {
      const localImg = ctx.imgCache[row.asin] ? 'file:///' + ctx.imgCache[row.asin].replace(/\\/g, '/') : '';
      return localImg
        ? '<img src="' + localImg + '" style="width:40px;height:40px;object-fit:contain" loading="lazy">'
        : '<span style="font-size:8px;color:#999">无图</span>';
    }
    case 'brand': return ''; // handled by rowspan
    case 'asinLink':
      return '<a href="https://www.amazon.com/dp/' + row.asin + '" target="_blank">' + row.asin + '</a>';
    case 'bsr': return ''; // handled by rowspan — multi-line BSR
    case 'parentUnits': return ''; // handled by rowspan
    case 'reviewGood': return ''; // handled by rowspan
    case 'reviewBad': return ''; // handled by rowspan
    case 'reviewScene': return ''; // handled by rowspan
    case 'reviewAudience': return ''; // handled by rowspan
    case 'keyword': {
      const parentKw = ctx.asinKeywords[row.parentAsin];
      const isTopChild = parentKw && row.asin === parentKw.asin;
      const kwi = col.kwIndex || 0;
      if (!isTopChild || !parentKw || !parentKw.keywords || !parentKw.keywords[kwi]) {
        return '<div style="font-size:8px;line-height:1.3">-</div>';
      }
      const k = parentKw.keywords[kwi];
      const orgStr = k.orgRank != null ? '自然#' + k.orgRank : '自然# -';
      const adStr = k.adRank != null ? '广告#' + k.adRank : '广告# -';
      return '<div style="font-size:8px;line-height:1.3"><b>' + k.keyword + '</b><br><span style="color:#555">流量占比 ' + (k.trafficPct * 100).toFixed(1) + '% | 流量值 ' + H.$N(k.clicks) + '</span><br><span style="color:#1565c0">' + orgStr + ' | ' + adStr + '</span></div>';
    }
    default:
      if (col.render) return col.render(row, ctx);
      return row[col.field] != null ? String(row[col.field]) : '-';
  }
}

// ── Main HTML generation ──
function generateHTML(config, data, imgCache = {}) {
  const asOfDate = H.resolveAsOf(config, data);
  config = {...config, reportDate: asOfDate, reportDesc: data.sourceSummary || '本次导入竞品样本；提供方与统计周期按来源记录核对'};
  // Escape only data text; trusted configuration templates may contain intentional markup.
  function escapeData(v) {
    if (typeof v === 'string') return H.escapeHtml(v);
    if (Array.isArray(v)) return v.map(escapeData);
    if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k,x]) => [k,escapeData(x)]));
    return v;
  }
  data = {...data, allGroups: H.normalizeGroups(data.allGroups)};
  const market = H.marketMetrics(data.allGroups);
  const marketText = H.marketConclusion(market);
  const statusText = Object.entries(data.dataStatuses || {}).map(([k,v]) => k + '=' + v).join('；') || '来自传入数据；采集状态未记录';
  data = escapeData(data);
  const { allGroups, reviewSummaries, asinKeywords, keywordData } = data;
  const allRows = buildRows(allGroups);
  const parentColorMap = buildParentColorMap(allGroups);

  const totalUnits = allGroups.reduce((s, g) => s + g.parentUnits, 0);
  const totalRevenue = allGroups.reduce((s, g) => s + (g.parentRevenue || 0), 0);
  const avgPrice = allGroups.reduce((s, g) => s + (g.price || 0), 0) / (allGroups.length || 1);
  const cr3 = market.cr3;
  const cr10 = market.cr10;
  const totalBrands = [...new Set(allRows.map(r => r.brand))].filter(Boolean).length;

  const columns = config.buildColumns();
  const ctx = { config, imgCache, asinKeywords, reviewSummaries, parentColorMap, $N: H.$N, $P: H.$P, $D: H.$D };

  // ── Section 1: Competitor table rows ──
  let seqNum = 0;
  const rowsHTML = allRows.map((r, i) => {
    const bg = parentColorMap[r.parentAsin] || '#FFF';
    const isFirst = i === 0 || allRows[i - 1].parentAsin !== r.parentAsin;
    const rs = isFirst ? r.childCount : 0;

    // Rowspan cells (only rendered for first child in parent)
    let spanCells = '';
    if (isFirst) {
      seqNum++;
      spanCells += '<td rowspan="' + rs + '" data-col="1" style="text-align:center;vertical-align:middle;background:' + bg + ';font-size:9px">' + seqNum + '</td>';
    }

    // Per-column rendering
    let cellHTML = '';
    columns.forEach((col, ci) => {
      const dataCol = ci + 1;
      if (col.type === 'seq') return;
      if (col.type === 'image') {
        cellHTML += '<td data-col="' + dataCol + '" style="text-align:center;background:' + bg + ';padding:1px">' + renderCell(r, col, ctx) + '</td>';
        return;
      }
      if (col.type === 'brand' && !isFirst) return; // skip non-first brand
      if (['brand', 'bsr', 'parentUnits', 'reviewGood', 'reviewBad', 'reviewScene', 'reviewAudience'].includes(col.type)) {
        if (!isFirst) return;
      }

      let val;
      if (col.type === 'brand') {
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-weight:bold;white-space:nowrap;font-size:10px;vertical-align:middle;background:' + bg + '">' + (r.brand || '-') + '</td>';
      } else if (col.type === 'bsr') {
        const mainCatSlug = (r.mainCategory || '').replace('https://www.amazon.com/gp/bestsellers/', '');
        const catMap = { industrial: 'Industrial & Scientific', automotive: 'Automotive', hi: 'Tools & Home Improvement' };
        const bigCatName = catMap[mainCatSlug] || mainCatSlug || 'Automotive';
        const subCatLines = (r.subCategory || '').split('\n');
        const subBsrLines = String(r.subBsr || '').split('\n');
        const subCatFirst = subCatLines[0]?.trim() || '';
        const subBsrFirst = subBsrLines[0]?.trim() || '';
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:8px;text-align:left;vertical-align:middle;background:' + bg + ';line-height:1.35;max-width:110px"><span style="color:#555">#' + H.$N(r.mainBsr) + ' in ' + bigCatName + '</span><br><span style="color:#1a237e;font-weight:bold">' + (subCatFirst && subBsrFirst ? '#' + subBsrFirst + ' in ' + subCatFirst : '-') + '</span></td>';
      } else if (col.type === 'parentUnits') {
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:9px;white-space:nowrap;max-width:70px;vertical-align:middle;background:' + bg + '">' + H.$N(r.parentUnits) + '件/月</td>';
      } else if (col.type === 'reviewGood') {
        const rv = reviewSummaries[r.parentAsin] || { good: ['-'], bad: ['-'], scene: '-', audience: '-' };
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:8px;max-width:100px;vertical-align:middle;background:' + bg + ';color:#2e7d32">' + (rv.good || ['-']).join('<br>') + '</td>';
      } else if (col.type === 'reviewBad') {
        const rv = reviewSummaries[r.parentAsin] || { good: ['-'], bad: ['-'], scene: '-', audience: '-' };
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:8px;max-width:100px;vertical-align:middle;background:' + bg + ';color:#c62828">' + (rv.bad || ['-']).join('<br>') + '</td>';
      } else if (col.type === 'reviewScene') {
        const rv = reviewSummaries[r.parentAsin] || { good: ['-'], bad: ['-'], scene: '-', audience: '-' };
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:8px;max-width:80px;vertical-align:middle;background:' + bg + '">' + (rv.scene || '-') + '</td>';
      } else if (col.type === 'reviewAudience') {
        const rv = reviewSummaries[r.parentAsin] || { good: ['-'], bad: ['-'], scene: '-', audience: '-' };
        val = '<td rowspan="' + rs + '" data-col="' + dataCol + '" style="font-size:8px;max-width:80px;vertical-align:middle;background:' + bg + '">' + (rv.audience || '-') + '</td>';
      } else if (col.type === 'keyword') {
        val = '<td data-col="' + dataCol + '" style="font-size:8px;max-width:100px">' + renderCell(r, col, ctx) + '</td>';
      } else {
        const rendered = renderCell(r, col, ctx);
        const alignStyle = col.align === 'right' ? 'text-align:right;' : '';
        const pxW = Math.max((col.width || 8) * 9, 50);
        const sizeStyle = 'max-width:' + pxW + 'px;overflow:hidden;text-overflow:ellipsis;';
        val = '<td data-col="' + dataCol + '" style="font-size:9px;' + alignStyle + sizeStyle + '">' + rendered + '</td>';
      }
      cellHTML += val;
    });

    return '<tr data-parent="' + r.parentAsin + '" data-brand="' + r.brand + '" data-price="' + (r.price ?? '') + '" data-parentunits="' + (r.parentUnits ?? '') + '" data-childunits="' + (r.units ?? '') + '" data-sales="' + (r.sales ?? '') + '" data-date="' + (r.date || '') + '" style="background:' + bg + '">' + spanCells + cellHTML + '</tr>';
  }).join('\n');

  // ── Section 1: Column headers ──
  const headerHTML = columns.map((col, ci) => {
    const dataCol = ci + 1;
    const w = col.header === '#' ? 32 : col.header === '主图' ? 48 : Math.max(col.width * 7, 40);
    return '<th data-col="' + dataCol + '" style="min-width:' + w + 'px">' + col.header + '</th>';
  }).join('');

  // ── Section 1: Brand ranking ──
  const brandMap = new Map();
  allGroups.forEach(g => {
    const b = g.brand || 'Unknown';
    if (!brandMap.has(b)) brandMap.set(b, { u: 0, p: 0, c: 0, r: 0 });
    const e = brandMap.get(b); e.u += g.parentUnits || 0; e.p += 1; e.c += (g.children || []).length; e.r += g.parentRevenue || 0;
  });
  const brandRows = [...brandMap.entries()].sort((a, b) => b[1].u - a[1].u).slice(0, 30).map(([b, d], i) =>
    '<tr><td>' + (i + 1) + '</td><td><b>' + b + '</b></td><td style="text-align:right">' + H.$N(d.u) + '</td><td style="text-align:right">' + d.p + '</td><td style="text-align:right">' + d.c + '</td><td style="text-align:right">' + (d.r ? '$' + H.$N(d.r) : '-') + '</td></tr>'
  ).join('\n');

  // ── Section 1: product type distribution ──
  const typeRows = H.buildTypeRows(allGroups);
  const typeRowsHTML = typeRows.map(t =>
    '<tr><td>' + t.type + '</td><td style="text-align:center">' + t.count + '</td><td style="font-size:10px">' + t.brands + '</td><td>' + t.priceRange + '</td><td style="text-align:right">' + t.share + '</td><td style="font-size:10px">' + t.feature + '</td></tr>'
  ).join('\n');

  // ── Section 3: Keyword rows ──
  const kwRows = keywordData.map((k, i) =>
    '<tr><td>' + (i + 1) + '</td><td><b>' + k.keyword + '</b></td><td style="text-align:right">#' + H.$N(k.abaRank) + '</td><td style="text-align:right">' + H.$N(k.searches) + '</td><td style="text-align:right">' + H.$N(k.purchases) + '</td><td style="text-align:right">' + (Number.isFinite(k.purchaseRate) ? (k.purchaseRate * 100).toFixed(1) : '未知') + '%</td><td style="text-align:right">' + H.$P(k.bid) + '</td><td style="text-align:right">' + k.spr + '</td><td>' + k.competition + '</td><td style="font-size:10px">' + k.topBrands + '</td><td style="text-align:right">' + k.cpr + '</td></tr>'
  ).join('');

  const blueKwCount = keywordData.filter(k => Number.isFinite(k.spr) && k.spr <= 10).length;
  const lowCprCount = keywordData.filter(k => Number.isFinite(k.cpr) && k.cpr <= 10).length;

  // ── Section 4: Entry scores ──
  const scores = H.buildEntryScores(allGroups);
  const scoreRows = scores.map(s =>
    '<tr><td>' + s[0] + '</td><td style="text-align:center;font-weight:bold;color:' + (s[2] >= 80 ? '#16a34a' : s[2] >= 60 ? '#ea580c' : '#dc2626') + '">' + s[1] + '</td><td><div class="score-bg"><div class="score-bar" style="width:' + s[2] + '%;background:' + (s[2] >= 80 ? '#16a34a' : s[2] >= 60 ? '#ea580c' : '#dc2626') + '"></div></div></td><td style="font-size:12px">' + s[3] + '</td></tr>'
  ).join('\n');

  // ── Review Insights (aggregated from all review summaries) ──
  const reviewInsights = (function() {
    const allGood = [], allBad = [], allScenes = [], allAudiences = [];
    let totalWithReviews = 0, noDataCount = 0;
    Object.entries(reviewSummaries).forEach(([parent, rv]) => {
      if (!rv || !rv.good || !rv.good[0] || rv.good[0] === '-' || rv.good[0].includes('暂无') || rv.good[0].includes('待分析')) {
        noDataCount++;
        return;
      }
      totalWithReviews++;
      (rv.good || []).forEach(g => { if (g !== '-') allGood.push(g); });
      (rv.bad || []).forEach(b => { if (b !== '-') allBad.push(b); });
      if (rv.scene && rv.scene !== '-' && !rv.scene.includes('未提取') && !rv.scene.includes('待分析')) allScenes.push(rv.scene);
      if (rv.audience && rv.audience !== '-' && !rv.audience.includes('未提取') && !rv.audience.includes('待分析')) allAudiences.push(rv.audience);
    });

    if (totalWithReviews === 0) {
      const topBrands = allGroups.slice(0, 5).map(g => g.brand).join('、');
      const avgRt = allGroups.reduce((s, g) => s + (g.rating || 0), 0) / (allGroups.length || 1);
      return {
        hasData: false,
        html: '<div style="margin-top:16px;background:linear-gradient(135deg,#fff8e1,#fff3e0);border-left:4px solid #f59e0b;padding:14px 18px;border-radius:0 8px 8px 0;font-size:12px;line-height:1.8">'
          + '<strong style="color:#e65100">★ 评论数据缺失 (共 ' + allGroups.length + ' 个竞品父体，0 个有评论摘要)</strong><br>'
          + '<span style="color:#555">建议提供评论数据源，通过卖家精灵 MCP 拉取竞品评论进行分析。评论洞察可揭示：</span><br>'
          + '<span style="color:#555">① 买家核心好评点 → 指导产品卖点提炼和 A+ 内容方向</span><br>'
          + '<span style="color:#555">② 买家核心痛点 → 指导产品改进和新品组套设计</span><br>'
          + '<span style="color:#555">③ 高频使用场景 → 指导标题关键词和广告投放场景定位</span><br>'
          + '<span style="color:#555">④ 目标人群画像 → 指导 listing 文案语调和营销素材风格</span><br>'
          + '<span style="color:#1a237e;margin-top:4px">当前仅基于竞品数据推断：市场均价 $' + avgPrice.toFixed(2) + '，均分 ' + avgRt.toFixed(1) + '★，头部品牌 ' + topBrands + '。建议优先拉取评论数据以获得准确洞察。</span>'
          + '</div>'
      };
    }

    // Count top themes
    function countThemes(list) {
      const m = {};
      list.forEach(s => {
        const kw = s.substring(0, 40);
        if (!m[kw]) m[kw] = 0;
        m[kw]++;
      });
      return Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 6);
    }
    const topGood = countThemes(allGood);
    const topBad = countThemes(allBad);

    // Scene frequency
    const sceneFreq = {};
    allScenes.forEach(s => { s.split(/[,，、]/).forEach(p => { const t = p.trim(); if (t) sceneFreq[t] = (sceneFreq[t] || 0) + 1; }); });
    const topScenes = Object.entries(sceneFreq).sort((a, b) => b[1] - a[1]).slice(0, 6);

    // Audience frequency
    const audienceFreq = {};
    allAudiences.forEach(s => { s.split(/[,，、]/).forEach(p => { const t = p.trim(); if (t) audienceFreq[t] = (audienceFreq[t] || 0) + 1; }); });
    const topAudiences = Object.entries(audienceFreq).sort((a, b) => b[1] - a[1]).slice(0, 6);

    // Generate recommendations
    // Filter out generic/vague praise that doesn't provide actionable listing guidance
    const genericPraise = ['使用效果好', '效果好', '好用', '实用', '质量好', '质量不错', '做工好', '做工不错',
      '产品不错', '值得购买', '值得推荐', '推荐购买', '价格合理', '价格实惠', '实惠', '性价比',
      '送货快', '物流快', '包装好', '包装不错', '满意', '很喜欢', '不错', '很好', '完美',
      'works well', 'works great', 'good product', 'great product', 'nice product',
      'good quality', 'great quality', 'high quality', 'well made', 'durable',
      'good price', 'great price', 'good value', 'great value', 'worth the money',
      'fast shipping', 'quick delivery', 'easy to use', 'recommend', 'recommended',
      'good', 'great', 'excellent', 'perfect', 'love it', 'happy'];
    function isGenericPraise(text) {
      const t = text.toLowerCase().trim();
      return genericPraise.some(g => t.includes(g));
    }
    const specificGood = topGood.filter(t => !isGenericPraise(t[0]));
    const specificBad = topBad.filter(t => !isGenericPraise(t[0]));

    const listingTips = [];
    if (specificGood.length > 0) {
      listingTips.push('标题突出「' + specificGood[0][0].slice(0, 25) + '」等买家明确好评的产品特性');
    }
    if (topScenes.length > 0) listingTips.push('五点描述覆盖 ' + topScenes.slice(0, 3).map(s => s[0]).join('、') + ' 等高频场景');
    if (specificBad.length > 0) {
      listingTips.push('A+ 内容针对「' + specificBad[0][0].slice(0, 25) + '」痛点做对比说明，展示解决方案');
    }
    if (topAudiences.length > 0) listingTips.push('图片风格针对 ' + topAudiences.slice(0, 2).map(a => a[0]).join('、') + ' 用户偏好设计');
    // Fallback: no specific praise → use scenes + audiences only, no generic "突出XX"
    if (listingTips.length === 0 && topScenes.length > 0) {
      listingTips.push('listing 内容以场景化描述为主，重点呈现 ' + topScenes.slice(0, 3).map(s => s[0]).join('、') + ' 等实际使用场景');
    }

    const bundleTips = [];
    if (specificBad.length > 0) bundleTips.push('针对差评高频问题「' + specificBad[0][0].slice(0, 25) + '」优化产品设计/配件配置');
    if (topScenes.length >= 3) bundleTips.push('基于高频场景 ' + topScenes.slice(0, 3).map(s => s[0]).join('、') + ' 设计场景化套装组合');
    if (allGroups.length > 10) bundleTips.push('结合各价格带竞品缺失配置，补充差异化组套方案');

    return {
      hasData: true,
      totalWithReviews, allGood, allBad, topGood, topBad, specificGood, specificBad, topScenes, topAudiences, listingTips, bundleTips,
      html: '<div style="margin-top:16px">'
        + '<h3 style="color:#e65100;font-size:16px;margin-bottom:12px">★ 评论洞察与新品建议</h3>'
        + '<p style="font-size:11px;color:#888;margin-bottom:12px">基于 ' + totalWithReviews + '/' + allGroups.length + ' 个竞品父体的评论综合分析（父体摘要标签数：' + allGood.length + ' 个正面标签 + ' + allBad.length + ' 个负面标签；非独立评论数）</p>'
        + '<div class="section-conclusion"><strong>一句话总结：</strong>' + (function() {
          const parts = [];
          if (specificGood.length > 0) parts.push('买家核心认可「' + specificGood[0][0].slice(0, 30) + '」');
          if (specificBad.length > 0) parts.push('核心痛点「' + specificBad[0][0].slice(0, 30) + '」');
          if (topScenes.length > 0) parts.push('高频场景 ' + topScenes.slice(0, 2).map(s => s[0]).join('/'));
          if (parts.length === 0 && topScenes.length > 0) parts.push('场景集中在 ' + topScenes.slice(0, 3).map(s => s[0]).join('、'));
          if (parts.length === 0) parts.push('评论数据不足，建议拉取竞品评论后补充洞察');
          return parts.join('；') + '。';
        })() + '</div>'
        + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px">'
        + '<div style="background:#f1f8e9;border-radius:8px;padding:12px"><b style="color:#2e7d32;font-size:13px">正面摘要标签 (Top ' + topGood.length + ')</b><ul style="margin:6px 0 0;padding-left:16px;font-size:11px;line-height:2">' + topGood.map(t => '<li>' + t[0] + ' (' + t[1] + '次)</li>').join('') + '</ul></div>'
        + '<div style="background:#fbe9e7;border-radius:8px;padding:12px"><b style="color:#c62828;font-size:13px">负面摘要标签 (Top ' + topBad.length + ')</b><ul style="margin:6px 0 0;padding-left:16px;font-size:11px;line-height:2">' + topBad.map(t => '<li>' + t[0] + ' (' + t[1] + '次)</li>').join('') + '</ul></div>'
        + '</div>'
        + (topScenes.length > 0 ? '<div style="margin-bottom:8px"><b style="font-size:12px;color:#1a237e">高频使用场景：</b><span style="font-size:11px">' + topScenes.map(s => '<span style="display:inline-block;background:#e8eaf6;padding:2px 8px;border-radius:4px;margin:2px">' + s[0] + ' (' + s[1] + '次)</span>').join(' ') + '</span></div>' : '')
        + (topAudiences.length > 0 ? '<div style="margin-bottom:12px"><b style="font-size:12px;color:#1a237e">目标人群画像：</b><span style="font-size:11px">' + topAudiences.map(a => '<span style="display:inline-block;background:#fff3e0;padding:2px 8px;border-radius:4px;margin:2px">' + a[0] + ' (' + a[1] + '次)</span>').join(' ') + '</span></div>' : '')
        + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">'
        + '<div style="background:#fff8e1;border-left:3px solid #f59e0b;padding:10px 14px;border-radius:0 8px 8px 0;font-size:11px;line-height:1.8"><b style="color:#e65100;font-size:12px">新品组套建议</b><br>' + bundleTips.map((t, i) => (i + 1) + '. ' + t).join('<br>') + '</div>'
        + '<div style="background:#e3f2fd;border-left:3px solid #1565c0;padding:10px 14px;border-radius:0 8px 8px 0;font-size:11px;line-height:1.8"><b style="color:#0d47a1;font-size:12px">新品 Listing 内容建议</b><br>' + listingTips.map((t, i) => (i + 1) + '. ' + t).join('<br>') + '</div>'
        + '</div></div>'
    };
  })();

  // ── Section 5: New product cards ──
  const newProducts = H.selectNewProducts(allGroups, config.newProductFilter, asOfDate).slice(0, 8);

  const npCards = newProducts.map((np, idx) => {
    const monthsAgo = Math.floor(H.monthsSince(np.listingDate, asOfDate));
    const st = np.subType || '';
    const bestChild = np.children[0] || {};
    const npColors = ['#c62828', '#1a237e', '#e65100', '#16a34a', '#7b1fa2', '#00695c', '#0277bd', '#78909c'];
    const strategy = config.getNewProductStrategy(st);
    const insight = config.getNewProductInsight(np.children.length);

    return '<div class="np-card"><div class="np-header"><span class="np-rank">#' + (idx + 1) + '</span><span class="np-brand">' + np.brand + (bestChild.asin ? ' <a href="https://www.amazon.com/dp/' + bestChild.asin + '" target="_blank" style="font-size:10px;color:#1565c0;text-decoration:none;font-weight:normal">' + bestChild.asin + '</a>' : '') + '</span></div><div class="np-img">' + (imgCache[bestChild.asin] ? '<img src="file:///' + imgCache[bestChild.asin].replace(/\\/g, '/') + '" loading="lazy">' : '<div style="padding:20px;color:#999">无图</div>') + '</div><div class="np-info"><div class="np-row"><span>上架</span><span>' + H.$D(np.listingDate) + '（' + monthsAgo + '个月）</span></div><div class="np-row"><span>月销</span><span style="color:#c62828;font-weight:bold">' + H.$N(np.parentUnits) + '件</span></div><div class="np-row"><span>价格</span><span>' + H.$P(np.price) + '</span></div><div class="np-row"><span>评分</span><span>' + H.$D(np.rating) + '★ / ' + H.$N(np.ratings) + '评</span></div><div class="np-row"><span>变体</span><span>' + np.children.length + '变体</span></div><div class="np-row"><span>类型</span><span>' + st + '</span></div></div><div class="np-strategy"><b>策略：</b>' + strategy + '</div><div class="np-insight"><b>启示：</b>' + insight + '</div></div>';
  }).join('\n');

  // ── Section 6: Competitor comparison ──
  const compData = allGroups.slice(0,5).map(g=>({brand:g.brand,units:g.parentUnits,ratings:g.ratings,reviewLevel:'样本描述',weakness:'需原文与实测验证',counter:'按任务证据确定改进方向'}));
  const compRows = compData.map(c =>
    '<tr><td><b>' + c.brand + '</b></td><td style="text-align:right">' + H.$N(c.units) + '</td><td>' + H.$N(c.ratings) + ' 评论 (' + c.reviewLevel + ')</td><td>' + c.weakness + '</td><td style="font-size:11px">' + c.counter + '</td></tr>'
  ).join('\n');

  // ── Section 7: SKU plan ──
  const skuPlan = H.normalizeSkuPlan(config.buildSkuPlans());
  const totalEstMonthly = skuPlan.flat.reduce((s, x) => s + (x.estSales || 0), 0);

  let skuRows = '';
  skuPlan.parents.forEach(p => {
    p.children.forEach((s, si) => {
      const isFirst = si === 0;
      const orderQty = '待测算';
      // Look up flat entry for computed fields (fba, ship, profit, etc.)
      const f = skuPlan.flat.find(x => x.sku === s.sku) || {};
      skuRows += '<tr style="background:' + (p.bgColor || '#f0f4ff') + '">'
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:9px;vertical-align:middle;font-weight:bold;border-right:3px solid #1a237e">' + p.parent + '</td>' : '')
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:9px;vertical-align:middle;max-width:120px">' + p.name + '</td>' : '')
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:8px;vertical-align:middle;color:#555;max-width:140px">' + p.compBenchmark + '</td>' : '')
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:8px;vertical-align:middle;color:#16a34a;max-width:160px">' + p.compAdvantage + '</td>' : '')
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:8px;vertical-align:middle;max-width:100px">' + (p.targetAudience || '') + '</td>' : '')
        + (isFirst ? '<td rowspan="' + p.children.length + '" style="font-size:9px;vertical-align:middle;font-weight:bold;color:#1a237e">' + p.positioning + '</td>' : '')
        + '<td style="font-size:9px;white-space:nowrap">' + s.sku + '</td>'
        + '<td style="font-size:9px">' + s.name + '</td>'
        + '<td style="font-size:8px;color:#888">' + s.desc + '</td>'
        + '<td style="text-align:right;font-size:9px">$' + (s.price || 0).toFixed(2) + '</td>'
        + '<td style="text-align:right;font-size:9px">¥' + ((s.cost || 0) * config.rate).toFixed(2) + '</td>'
        + '<td style="text-align:right;font-size:9px">$' + (s.cost || 0).toFixed(2) + '</td>'
        + '<td style="text-align:right;font-size:9px">' + H.$P(f.fba) + '</td>'
        + '<td style="text-align:right;font-size:9px">' + H.$P(f.ship) + '</td>'
        + '<td style="text-align:right;font-size:9px">' + H.$P(f.platformFee) + '</td>'
        + '<td style="text-align:right;font-size:9px">' + H.$P(f.returnLoss) + '</td>'
        + '<td style="text-align:right;font-size:9px">' + H.$P(f.storageFee) + '</td>'
        + '<td style="text-align:right;font-weight:bold;font-size:9px">' + H.$P(f.profit) + '</td>'
        + '<td style="text-align:right;font-weight:bold;font-size:9px;color:' + ((f.margin || 0) >= 0.25 ? '#16a34a' : (f.margin || 0) >= 0.1 ? '#ea8c00' : '#dc2626') + '">' + (f.margin == null ? '待核实' : (f.margin * 100).toFixed(0)) + '%</td>'
        + '<td style="text-align:right;font-size:10px;font-weight:bold;color:#1a237e">' + (s.estSales || 0) + '<span style="font-size:8px;color:#888"> 件/月</span></td>'
        + '<td style="text-align:right;font-size:10px;font-weight:bold;color:#c62828">' + H.$N(orderQty) + '<span style="font-size:8px;color:#888"> 件</span></td>'
        + '</tr>';
    });
  });

  const weighted = H.weightedSkuMetrics(skuPlan.flat);
  const wpr = weighted.price, wp = weighted.profit, wm = weighted.margin;

  const top1Share = ((allGroups[0]?.parentUnits || 0) / totalUnits * 100).toFixed(1);

  // ═══════════════════════════════════════════
  // ASSEMBLE HTML
  // ═══════════════════════════════════════════
  let Hout = '';
  Hout += '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>' + config.outputName + '</title><style>'
    + '*{margin:0;padding:0;box-sizing:border-box}'
    + 'body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei",sans-serif;background:#f5f7fa;color:#1a1a2e;line-height:1.6}'
    + '.container{max-width:1500px;margin:0 auto;padding:20px}'
    + '.header{background:linear-gradient(135deg,#1a237e,#283593,#3949ab);color:#fff;padding:40px;border-radius:12px;margin-bottom:24px}'
    + '.header h1{font-size:28px;margin-bottom:8px}'
    + '.header p{opacity:.85;font-size:14px}'
    + '.kpi-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-bottom:20px}'
    + '.kpi-card{background:#fff;border-radius:10px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)}'
    + '.kpi-card .v{font-size:24px;font-weight:700;color:#1a237e}'
    + '.kpi-card .l{font-size:11px;color:#666;margin-top:4px}'
    + '.section{background:#fff;border-radius:12px;padding:28px;margin-bottom:20px;box-shadow:0 2px 8px rgba(0,0,0,.06)}'
    + '.section h2{font-size:20px;color:#1a237e;border-bottom:3px solid #3949ab;padding-bottom:10px;margin-bottom:16px}'
    + '.section h3{font-size:16px;color:#283593;margin:16px 0 10px}'
    + '.section-conclusion{background:linear-gradient(135deg,#e8eaf6,#f5f7ff);border-left:4px solid #3949ab;padding:14px 18px;margin:16px 0;border-radius:0 8px 8px 0;font-size:13px;line-height:1.7}'
    + 'table{width:100%;border-collapse:collapse;font-size:13px;margin-bottom:16px}'
    + 'th{background:#1e3a5f;color:#fff;padding:8px 6px;text-align:left;font-weight:600;white-space:nowrap;font-size:10px;position:sticky;top:0;z-index:2}'
    + 'td{padding:6px;border-bottom:1px solid #e8eaf6;vertical-align:top}'
    + 'tr:hover td{background:#f5f7ff}'
    + '.score-bg{background:#e8eaf6;height:8px;border-radius:4px;width:100%;margin:4px 0}'
    + '.score-bar{height:8px;border-radius:4px}'
    + '.success-factor{display:inline-block;background:#e8f5e9;color:#2e7d32;padding:2px 8px;border-radius:4px;font-size:10px;font-weight:600;margin:2px}'
    + '.new-product-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px;margin:16px 0}'
    + '.np-card{border:1px solid #e0e0e0;border-radius:12px;overflow:hidden;transition:box-shadow .2s;background:#fff}'
    + '.np-card:hover{box-shadow:0 4px 16px rgba(0,0,0,.1)}'
    + '.np-header{background:#f5f5f5;padding:10px 14px;display:flex;align-items:center;gap:10px;border-bottom:1px solid #e0e0e0}'
    + '.np-rank{background:#1a237e;color:#fff;width:28px;height:28px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;flex-shrink:0}'
    + '.np-brand{font-weight:700;font-size:14px}'
    + '.np-img{height:120px;display:flex;align-items:center;justify-content:center;background:#fafafa;border-bottom:1px solid #eee}'
    + '.np-img img{max-height:100px;max-width:90%;object-fit:contain}'
    + '.np-info{padding:10px 14px;display:grid;grid-template-columns:1fr 1fr;gap:4px 12px;font-size:11px}'
    + '.np-row{display:flex;justify-content:space-between}'
    + '.np-row span:first-child{color:#888}'
    + '.np-strategy{padding:10px 14px;font-size:11px;color:#1a237e;background:#f8fafc;line-height:1.5}'
    + '.np-insight{padding:10px 14px;font-size:11px;color:#16a34a;background:#f1f8e9;line-height:1.5;border-top:1px solid #e0e0e0}'
    + '.top-scroll{position:sticky;top:0;z-index:10;background:#e2e8f0;height:8px;border-radius:4px;overflow-x:auto;margin-bottom:2px}'
    + '.top-scroll div{height:1px}'
    + '#mainTableWrap{overflow-x:auto;max-height:70vh}'
    + (function() {
        // Compute sticky left offsets from configured column widths
        const stickyCols = [0, 1, 2, 3]; // first 4 columns: #, 主图, 品牌, 子ASIN
        let cssRules = '';
        let offset = 0;
        stickyCols.forEach((ci, i) => {
          const col = columns[ci];
          if (!col) return;
          const w = col.header === '#' ? 32 : col.header === '主图' ? 48 : Math.max(col.width * 7, 40);
          const dc = ci + 1;
          cssRules += '#competitorTable th:nth-child(' + dc + '),#competitorTable td[data-col="' + dc + '"]{position:sticky;left:' + offset + 'px;z-index:' + (i === 0 ? 3 : 2) + '}';
          offset += w;
        });
        return cssRules;
      })()
    + '.filter-row{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;align-items:center;font-size:12px}'
    + '.filter-row select{padding:4px 8px;border:1px solid #ccc;border-radius:4px;font-size:11px}'
    + '.filter-row button{padding:4px 12px;background:#1a237e;color:#fff;border:none;border-radius:4px;cursor:pointer;font-size:11px}'
    + '.filter-row button:hover{background:#283593}'
    + '@media print{body{background:#fff}.section{box-shadow:none;break-inside:avoid}}'
    + '</style></head><body><div class="container">';

  // HEADER
  Hout += '<div class="header"><h1>' + config.outputName + '</h1><p>' + config.reportDesc + ' | 共 ' + allGroups.length + ' 父体、' + allRows.length + ' 子ASIN | 报告日期：' + config.reportDate + '</p></div>';

  // KPI CARDS
  Hout += '<div class="kpi-cards"><div class="kpi-card"><div class="v">' + allGroups.length + '</div><div class="l">竞争品牌/父体数</div></div><div class="kpi-card"><div class="v">' + H.$N(totalUnits) + '</div><div class="l">月总销量(件)</div></div><div class="kpi-card"><div class="v">$' + (totalRevenue / 10000).toFixed(1) + '万</div><div class="l">月总销售额</div></div><div class="kpi-card"><div class="v">$' + avgPrice.toFixed(2) + '</div><div class="l">市场均价</div></div><div class="kpi-card"><div class="v">' + (cr3 == null ? '待核实' : cr3.toFixed(1)) + '%</div><div class="l">CR3 集中度</div></div><div class="kpi-card"><div class="v">' + (cr10 == null ? '待核实' : cr10.toFixed(1)) + '%</div><div class="l">CR10 集中度</div></div></div>';

  // ===== SECTION 1: Market Overview =====
  Hout += '<div class="section"><h2>一、' + config.section1.title + '</h2><h3>1.1 品类定义与范围</h3><p>' + '当前报告只覆盖本次导入并通过筛选的竞品样本；不保证覆盖全类目。采集状态：' + H.escapeHtml(statusText) + '</p><h3>1.2 市场规模</h3><div class="kpi-cards"><div class="kpi-card"><div class="v">$' + (totalRevenue / 10000).toFixed(1) + '万</div><div class="l">月销售额</div></div><div class="kpi-card"><div class="v">' + H.$N(totalUnits) + '</div><div class="l">月销量(件)</div></div><div class="kpi-card"><div class="v">' + allGroups.length + '</div><div class="l">活跃竞品(父体)</div></div><div class="kpi-card"><div class="v">$' + avgPrice.toFixed(2) + '</div><div class="l">平均售价</div></div></div><h3>1.3 品牌排名 Top 20</h3><table><thead><tr><th>#</th><th>品牌</th><th>月销量</th><th>父体数</th><th>子ASIN</th><th>月销售额</th></tr></thead><tbody>' + brandRows + '</tbody></table><h3>1.4 产品类型分布</h3><table><thead><tr><th>产品类型</th><th>品牌数</th><th>代表品牌</th><th>价格带</th><th>月销占比</th><th>特征</th></tr></thead><tbody>' + typeRowsHTML + '</tbody></table><div class="section-conclusion"><strong>市场特征总结：</strong>' + H.escapeHtml(marketText) + '</div></div>';

  // ===== SECTION 2: Competitor Grid =====
  Hout += '<div class="section"><h2>二、全量竞品对比表 — ' + allGroups.length + ' 父体 · ' + allRows.length + ' 子ASIN</h2><div class="filter-row"><select onchange="filterByBrand(this.value)"><option value="">全部品牌</option></select><select onchange="filterByPriceRange(this.value)"><option value="">全部价格</option><option value=",10">Under $10</option><option value="10,20">$10-$20</option><option value="20,30">$20-$30</option><option value="30,50">$30-$50</option><option value="50,">$50+</option></select><select onchange="filterByParentUnits(this.value)"><option value="">全部父体月销</option><option value="500">≥500件</option><option value="300">≥300件</option><option value="100">≥100件</option></select><select onchange="filterByChildUnits(this.value)"><option value="">全部子体月销</option><option value="200">≥200件</option><option value="100">≥100件</option><option value="50">≥50件</option></select><select onchange="filterBySales(this.value)"><option value="">全部月销额</option><option value="5000">≥$5,000</option><option value="2000">≥$2,000</option><option value="1000">≥$1,000</option></select><select onchange="filterByDate(this.value)"><option value="">全部上架日期</option><option value="2025">2025年起</option><option value="2026">2026年起</option></select><button onclick="resetFilters()">重置</button></div><div class="top-scroll" id="topScrollBar"><div id="topScrollInner"></div></div><div id="mainTableWrap"><table id="competitorTable"><thead><tr>' + headerHTML + '</tr></thead><tbody>' + rowsHTML + '</tbody></table></div><div class="section-conclusion"><strong>竞品对比总结：</strong>' + H.escapeHtml(marketText) + '</div>' + reviewInsights.html + '</div>';

  // ===== SECTION 3: Keyword Traffic =====
  Hout += '<div class="section"><h2>三、关键词流量全景</h2><h3>3.1 核心关键词分析（' + keywordData.length + '个关键词）</h3><table><thead><tr><th>#</th><th>关键词</th><th>ABA排名</th><th>搜索量(周期见源)</th><th>购买量(周期见源)</th><th>购买率</th><th>建议竞价($)</th><th>搜索/商品比</th><th>竞争强度</th><th>头部品牌</th><th>商品/购买比(派生)</th></tr></thead><tbody>' + kwRows + '</tbody></table><p style="font-size:10px;color:#94a3b8;margin-top:2px">来源与时间窗口以原始记录为准；当前采集状态：' + H.escapeHtml(statusText) + '</p><div class="section-conclusion"><strong>关键词策略总结：</strong>' + H.escapeHtml(keywordData.length + '条关键词记录；搜索量、购买量及竞价指标仅按来源周期解释，不能直接推成本品广告CVR或实际CPC。') + '</div></div>';

  // ===== SECTION 4: Entry Analysis =====
  Hout += '<div class="section"><h2>四、市场进入性分析</h2><h3>4.1 进入性评估</h3><table><thead><tr><th>评估维度</th><th>评分</th><th>可视化</th><th>分析</th></tr></thead><tbody>' + scoreRows + '</tbody></table><div class="section-conclusion"><strong>进入策略总结：</strong>' + H.escapeHtml(H.entrySummary()) + '</div></div>';

  // ===== SECTION 5: New Products =====
  Hout += '<div class="section"><h2>五、新品样本 — 截至 ' + asOfDate + ' 的近 ' + (config.newProductFilter.maxAgeMonths ?? 12) + ' 个月上架产品</h2><p>月销门槛≥' + config.newProductFilter.minUnits + '件；共' + newProducts.length + '个符合条件的样本。当前月销不是历史增长曲线，不能据此判断投放、Vine、包装或起量原因。卡片策略仅为待验证假设。</p><div class="new-product-grid">' + npCards + '</div></div>';


  // ===== SECTION 6: Strategy =====
  Hout += '<div class="section"><h2>六、差异化竞争策略与执行路线图</h2><h3>6.1 核心竞品对标</h3><table><thead><tr><th>竞品品牌</th><th>月销</th><th>评论壁垒</th><th>核心弱点</th><th>应对策略</th></tr></thead><tbody>' + compRows + '</tbody></table><h3>6.2 待验证方向</h3><p>直接复用现有VOC的需求、任务失败与产品定义证据，转成规格、报价与样品测试。尚未验证的溢价、转化提升和销量不得写成既成事实。</p><h3>6.3 执行路线图</h3><table><thead><tr><th>阶段</th><th>时间</th><th>动作</th><th>目标</th></tr></thead><tbody>';

  (config.section6.phases || []).forEach(ph => {
    Hout += '<tr style="background:' + ph.color + '"><td><b>' + ph.name + '</b></td><td>' + ph.time + '</td><td>' + ph.action + '</td><td>' + ph.goal + '</td></tr>';
  });

  Hout += '</tbody></table><div class="section-conclusion"><strong>总结：</strong>路线图为候选安排，需结合需求、有效报价、实际测试与预算确定；时间窗口、溢价、转化提升和投入规模均待验证。</div></div>';

  // ===== SECTION 7: SKU Plan =====
  Hout += '<div class="section"><h2>七、建议组套方案与利润模型</h2><p style="color:#64748b;font-size:12px;margin-bottom:8px">以下保留品类配置中的估算情景，不代表已询价或官方费率；成本、FBA、退货、仓储及销量假设须逐项验证。表内贡献利润未扣广告与开发摊销；首批数量与现金需求请用 amazon-product-economics 测算。汇率假设：1 USD = ' + config.rate.toFixed(2) + ' RMB</p><div style="margin:10px 0;padding:12px;background:#f8fafc;border-radius:8px;font-size:11px;line-height:1.8"><b>组套逻辑与定位：</b><br>' + skuPlan.parents.map((p, i) => { const colors = ['#1a237e','#c62828','#ea8c00','#d4a017']; const labels = ['主力品类','高利润差异化','场景化扩展','品牌锚点']; return '<span style="color:' + (colors[i] || '#555') + ';font-weight:bold">' + (i+1) + '. ' + p.name + ' (' + p.parent + ')</span> — ' + (labels[i] || '产品线') + '，对标 ' + p.compBenchmark + '。' + p.compAdvantage + '。'; }).join('<br>') + (reviewInsights.hasData ? '<br><span style="color:#e65100">★ 评论驱动建议：</span>组套配置可针对性强化「' + (reviewInsights.specificGood.length > 0 ? reviewInsights.specificGood.slice(0, 2).map(t => t[0].slice(0, 20)).join('」「') : reviewInsights.topGood.slice(0, 2).map(t => t[0].slice(0, 20)).join('」「')) + '」等好评特性，同时通过配件/材质升级解决「' + (reviewInsights.specificBad.length > 0 ? reviewInsights.specificBad.slice(0, 2).map(t => t[0].slice(0, 20)).join('」「') : reviewInsights.topBad.slice(0, 2).map(t => t[0].slice(0, 20)).join('」「')) + '」等高频差评痛点。' : '') + '</div><table><thead><tr><th>父体</th><th>父体名称</th><th>竞品对标</th><th>竞争优势</th><th>目标人群</th><th>定位</th><th>子SKU</th><th>子体名称</th><th>产品说明</th><th>售价</th><th>采购成本(¥)</th><th>采购成本($)</th><th>FBA</th><th>头程</th><th>平台费(情景)</th><th>退货准备(情景)</th><th>仓储摊额(情景)</th><th>广告前贡献利润<br>(估算)</th><th>贡献率</th><th>预估月销</th><th>首批数量<br>(待测算)</th></tr></thead><tbody>' + skuRows + '</tbody></table><div style="margin:12px 0;padding:12px;background:#f8fafc;border-radius:8px;font-size:13px"><b>全矩阵汇总：</b> ' + skuPlan.flat.length + ' SKU 多线矩阵覆盖 $' + (skuPlan.flat.length ? Math.min(...skuPlan.flat.map(x=>x.price)) : 0).toFixed(2) + '-$' + skuPlan.flat.reduce((s, x) => Math.max(s, x.price), 0).toFixed(2) + ' 价格带 | 加权均价 $' + (wpr == null ? '待核实' : wpr.toFixed(2)) + ' | 情景加权贡献利润 $' + (wp == null ? '待核实' : wp.toFixed(2)) + ' | 情景加权贡献率 ' + (wm == null ? '待核实' : (wm * 100).toFixed(0)) + '% | 预估总月销 ' + totalEstMonthly + ' 件 | 首批数量待验证</div><div class="section-conclusion"><strong>总结：</strong>SKU组合和数量仍为概念假设。复用现有VOC证据验证任务与规格，再按实际报价、MOQ、预算、交期及样品结果决定小批量；不默认备三个月货。</div>';

  // Filtering includes the whole parent group if any child matches.
  Hout += '<p>筛选保留含匹配子体的整个父体组。采集状态：' + H.escapeHtml(statusText) + '</p></div><script>' + "(function(){\nvar rows=Array.from(document.querySelectorAll('#competitorTable tbody tr'));\nvar filters={};\nvar select=document.querySelector('.filter-row select');\nif(select){Array.from(new Set(rows.map(r=>r.dataset.brand))).sort().forEach(b=>{var o=document.createElement('option');o.value=b;o.textContent=b;select.appendChild(o);});}\nfunction numberAtLeast(v,n){return v!=='' && Number.isFinite(Number(v)) && Number(v)>=n;}\nfunction apply(){var groups=new Map();rows.forEach(r=>{var d=r.dataset;var ok=(!filters.brand||d.brand===filters.brand);\nif(filters.priceMin!==undefined)ok=ok&&numberAtLeast(d.price,filters.priceMin);\nif(filters.priceMax!==undefined)ok=ok&&d.price!==''&&Number(d.price)<=filters.priceMax;\nif(filters.parentMin!==undefined)ok=ok&&numberAtLeast(d.parentunits,filters.parentMin);\nif(filters.childMin!==undefined)ok=ok&&numberAtLeast(d.childunits,filters.childMin);\nif(filters.salesMin!==undefined)ok=ok&&numberAtLeast(d.sales,filters.salesMin);\nif(filters.dateMin)ok=ok&&d.date!==''&&d.date>=filters.dateMin;\ngroups.set(d.parent,(groups.get(d.parent)||false)||ok);});rows.forEach(r=>r.style.display=groups.get(r.dataset.parent)?'':'none');}\nwindow.filterByBrand=v=>{filters.brand=v;apply();};\nwindow.filterByPriceRange=v=>{var p=v.split(',');filters.priceMin=p[0]?Number(p[0]):undefined;filters.priceMax=p[1]?Number(p[1]):undefined;apply();};\nwindow.filterByParentUnits=v=>{filters.parentMin=v?Number(v):undefined;apply();};\nwindow.filterByChildUnits=v=>{filters.childMin=v?Number(v):undefined;apply();};\nwindow.filterBySales=v=>{filters.salesMin=v?Number(v):undefined;apply();};\nwindow.filterByDate=v=>{filters.dateMin=v;apply();};\nwindow.resetFilters=()=>{filters={};document.querySelectorAll('.filter-row select').forEach(s=>s.selectedIndex=0);apply();};\nvar top=document.getElementById('topScrollBar'),inner=document.getElementById('topScrollInner'),wrap=document.getElementById('mainTableWrap'),table=document.getElementById('competitorTable');\nfunction resize(){if(inner&&table)inner.style.width=table.scrollWidth+'px';}\nif(top&&wrap){top.onscroll=()=>wrap.scrollLeft=top.scrollLeft;wrap.onscroll=()=>top.scrollLeft=wrap.scrollLeft;window.addEventListener('resize',resize);resize();}\n})();" + '</script></body></html>';

  return Hout;
}

module.exports = { loadData, buildRows, buildParentColorMap, generateHTML };

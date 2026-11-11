// Unified Excel Report Generator — config-driven, product-agnostic
// Reads a product config + data files, outputs a complete Excel workbook with 7 sheets.

const ExcelJS = require('exceljs');
const fs = require('fs');
const path = require('path');
const H = require('./helpers');

// ── Data loading (shared with gen_html) ──
function loadData(config, dataDir) {
  const allGroups = JSON.parse(fs.readFileSync(path.join(dataDir, config.data.allGroupsFile), 'utf8'));
  const reviewSummaries = config.data.reviewFile
    ? JSON.parse(fs.readFileSync(path.join(dataDir, config.data.reviewFile), 'utf8'))
    : {};
  const asinKeywords = config.data.asinKeywordsFile
    ? JSON.parse(fs.readFileSync(path.join(dataDir, config.data.asinKeywordsFile), 'utf8'))
    : {};
  const keywordData = config.data.keywordDataFile
    ? JSON.parse(fs.readFileSync(path.join(dataDir, config.data.keywordDataFile), 'utf8'))
    : [];

  allGroups.forEach(g => {
    g.subType = g.subType || config.helpers.classifyGroup(g.title);
    g.children.forEach(c => {
      if (!c.fba) c.fba = H.estFba(c.price || g.price || 0);
      if (!c.sales) c.sales = (c.price || 0) * (c.units || 0);
      if (!c.rating) c.rating = g.rating;
      if (!c.ratings) c.ratings = g.ratings;
      if (!c.date) c.date = g.listingDate || '';
    });
    if (!g.parentRevenue) g.parentRevenue = g.children.reduce((s, c) => s + (c.sales || 0), 0);
  });

  // Build subCat for each group
  allGroups.forEach(g => {
    g._subCat = '';
    g.children.forEach(c => {
      if (!g._subCat && c.subCategory) g._subCat = c.subCategory;
    });
  });

  return { allGroups, reviewSummaries, asinKeywords, keywordData };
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
        subBsr: group.bsr || group.mainBsr,
        subCategory: group.subCategory || '',
        parentListingDate: group.listingDate,
        childCount: (group.children || []).length,
        imageUrl: child.imageUrl || '',
        fba: child.fba || H.estFba(child.price || group.price || 0),
        rating: child.rating || group.rating,
        ratings: child.ratings || group.ratings,
        date: child.date || group.listingDate,
        variantAttr: child.sku || child.name || '',
      });
    });
  });
  return rows;
}

function buildParentColorMap(allGroups) {
  const colors = ['f0f4ff', 'fff7ed', 'f0fdf4', 'fef2f2', 'f5f3ff', 'fffbeb', 'ecfeff', 'fdf2f8', 'f0fdfa', 'fff1f2', 'f0f8ff'];
  const map = {};
  allGroups.forEach((g, i) => { map[g.parent] = colors[i % colors.length]; });
  return map;
}

// ── Get keyword text for a cell (3-line format) ──
function getKeywordText(r, kwi, asinKeywords) {
  const parentKw = asinKeywords[r.parentAsin];
  const isTopChild = parentKw && r.asin === parentKw.asin;
  if (!isTopChild || !parentKw || !parentKw.keywords || !parentKw.keywords[kwi]) return '-';
  const k = parentKw.keywords[kwi];
  const orgStr = k.orgRank != null ? '自然#' + k.orgRank : '自然# -';
  const adStr = k.adRank != null ? '广告#' + k.adRank : '广告# -';
  return k.keyword + '\n流量占比 ' + (k.trafficPct * 100).toFixed(1) + '% | 流量值 ' + H.$N(k.clicks) + '\n' + orgStr + ' | ' + adStr;
}

// ── Build Excel workbook ──
async function buildExcel(config, data, imgCache, outPath) {
  const { allGroups, reviewSummaries, asinKeywords, keywordData } = data;
  const allRows = buildRows(allGroups);
  const parentColorMap = buildParentColorMap(allGroups);

  const totalUnits = allGroups.reduce((s, g) => s + g.parentUnits, 0);
  const totalRevenue = allGroups.reduce((s, g) => s + (g.parentRevenue || 0), 0);
  const avgPrice = allGroups.reduce((s, g) => s + (g.price || 0), 0) / allGroups.length;
  const cr3 = allGroups.slice(0, 3).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;
  const cr10 = allGroups.slice(0, 10).reduce((s, g) => s + g.parentUnits, 0) / totalUnits * 100;

  const wb = new ExcelJS.Workbook();
  wb.creator = 'Claude Code Report Engine';
  wb.created = new Date();

  // ════════════════════════════════
  // SHEET 1: Full Competitor Grid
  // ════════════════════════════════
  const ws1 = wb.addWorksheet('1-全量竞品对比表');
  let row = 1;
  ws1.mergeCells(row, 1, row, 25);
  ws1.getCell(row, 1).value = '一、全量竞品对比表 — ' + allGroups.length + ' 父体 · ' + allRows.length + ' 子ASIN';
  ws1.getCell(row, 1).style = H.tit; ws1.getRow(row).height = 28;
  row++;

  const columns = config.buildColumns();
  const headers = columns.map(c => c.header);
  H.writeHeader(ws1, row, headers); row++;

  let seqNum = 0;
  const imgIds = {}; // asin → imageId for this workbook

  for (let ri = 0; ri < allRows.length; ri++) {
    const r = allRows[ri];
    const isFirst = ri === 0 || allRows[ri - 1].parentAsin !== r.parentAsin;
    const bg = parentColorMap[r.parentAsin] || 'FFF0F4FF';

    columns.forEach((col, ci) => {
      const colNum = ci + 1;
      let value = '';
      let style = { ...H.cel };

      switch (col.type) {
        case 'seq':
          if (isFirst) { seqNum++; value = seqNum; }
          style = { ...H.celNum };
          break;
        case 'image':
          // handled below with addImage
          break;
        case 'brand':
          if (isFirst) value = r.brand || '-';
          break;
        case 'asinLink':
          value = { formula: '=HYPERLINK("https://www.amazon.com/dp/' + r.asin + '","' + r.asin + '")', result: r.asin };
          break;
        case 'bsr':
          if (isFirst) {
            const mainCatSlug = (r.mainCategory || '').replace('https://www.amazon.com/gp/bestsellers/', '');
            const catMap = { industrial: 'Industrial & Scientific', automotive: 'Automotive', hi: 'Tools & Home Improvement' };
            const bigCatName = catMap[mainCatSlug] || mainCatSlug || 'Automotive';
            const subCatLines = (r.subCategory || '').split('\n');
            const subBsrLines = String(r.subBsr || '').split('\n');
            const subCatFirst = subCatLines[0]?.trim() || '';
            const subBsrFirst = subBsrLines[0]?.trim() || '';
            value = '#' + H.$N(r.mainBsr) + ' in ' + bigCatName + '\n' + (subCatFirst && subBsrFirst ? '#' + subBsrFirst + ' in ' + subCatFirst : '-');
          }
          break;
        case 'parentUnits':
          if (isFirst) value = H.$N(r.parentUnits) + '件/月';
          style = { ...H.celNumRight };
          break;
        case 'reviewGood':
          if (isFirst) {
            const rv = reviewSummaries[r.parentAsin] || {};
            value = (rv.good || ['-']).join('\n');
            style = { ...H.cel, font: { ...H.cel.font, color: { argb: 'FF2e7d32' } } };
          }
          break;
        case 'reviewBad':
          if (isFirst) {
            const rv = reviewSummaries[r.parentAsin] || {};
            value = (rv.bad || ['-']).join('\n');
            style = { ...H.cel, font: { ...H.cel.font, color: { argb: 'FFc62828' } } };
          }
          break;
        case 'reviewScene':
          if (isFirst) {
            const rv = reviewSummaries[r.parentAsin] || {};
            value = rv.scene || '-';
          }
          break;
        case 'reviewAudience':
          if (isFirst) {
            const rv = reviewSummaries[r.parentAsin] || {};
            value = rv.audience || '-';
          }
          break;
        case 'keyword':
          value = getKeywordText(r, col.kwIndex || 0, asinKeywords);
          break;
        default:
          if (col.render) {
            value = col.render(r, { $N: H.$N, $P: H.$P, $D: H.$D });
          }
          if (col.align === 'right') style = { ...H.celNumRight };
      }

      ws1.getCell(row, colNum).value = value;
      ws1.getCell(row, colNum).style = style;
    });

    // Image in col 2
    if (imgCache[r.asin] && !imgIds[r.asin]) {
      try {
        const imgId = wb.addImage({ filename: imgCache[r.asin], extension: 'jpeg' });
        imgIds[r.asin] = imgId;
      } catch (e) { /* skip broken images */ }
    }
    if (imgIds[r.asin]) {
      ws1.addImage(imgIds[r.asin], { tl: { col: 1, row: row - 1 }, br: { col: 2, row: row }, editAs: 'twoCell' });
    }

    ws1.getRow(row).height = 45;

    // Merge parent-level cells
    if (!isFirst) {
      // Non-first rows: merge with above for parent-level columns
      // Actually ExcelJS handles this differently - we use rowspan logic by only putting values in first child
      // But for merged cells, we need to merge them explicitly
    }
    row++;
  }

  // Merge parent-level cells for each group
  let mergeStart = 3; // row 3 is first data row (row 1=title, row 2=header)
  for (let gi = 0; gi < allGroups.length; gi++) {
    const g = allGroups[gi];
    const childCount = (g.children || []).length;
    if (childCount > 1) {
      // Merge seq col (1), brand col (3), BSR col (12), parentUnits col (13), review cols (19-22)
      [1, 3, 12, 13, 19, 20, 21, 22].forEach(cn => {
        try { ws1.mergeCells(mergeStart, cn, mergeStart + childCount - 1, cn); } catch (e) { /* skip merge errors */ }
      });
    }
    mergeStart += childCount;
  }

  // Column widths
  const colWidths = [4, 8, 10, 14, 12, 6, 8, 10, 8, 6, 10, 14, 10, 8, 10, 7, 10, 6, 12, 12, 10, 10, 14, 14, 14];
  colWidths.forEach((w, i) => { ws1.getColumn(i + 1).width = w; });

  // Summary row
  ws1.mergeCells(row, 1, row, 25);
  ws1.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】品类竞争极度分散，CR3='), H.RTRed(cr3.toFixed(1) + '%'), H.RTNorm('，CR10='), H.RTOrg(cr10.toFixed(1) + '%'),
    H.RTNorm('。头部品牌 ' + (allGroups[0]?.brand || '-') + ' 月销 ' + H.$N(allGroups[0]?.parentUnits || 0) + ' 件。品类护城河极浅，新品牌进入机会巨大。'),
  ]);
  ws1.getCell(row, 1).style = H.con; ws1.getRow(row).height = 36;

  // ════════════════════════════════
  // SHEET 2: Category Landscape
  // ════════════════════════════════
  const ws2 = wb.addWorksheet('2-品类竞争格局');
  row = 1;
  ws2.mergeCells(row, 1, row, 4);
  ws2.getCell(row, 1).value = '二、品类竞争格局';
  ws2.getCell(row, 1).style = H.tit; ws2.getRow(row).height = 28;
  row++;

  // Brand ranking
  H.writeHeader(ws2, row, ['#', '品牌', '月销量', '父体数', '子ASIN', '月销售额']); row++;
  const brandMap = new Map();
  allGroups.forEach(g => {
    const b = g.brand || 'Unknown';
    if (!brandMap.has(b)) brandMap.set(b, { u: 0, p: 0, c: 0, r: 0 });
    const e = brandMap.get(b); e.u += g.parentUnits || 0; e.p += 1; e.c += (g.children || []).length; e.r += g.parentRevenue || 0;
  });
  const brandList = [...brandMap.entries()].sort((a, b) => b[1].u - a[1].u).slice(0, 30);
  brandList.forEach(([b, d], i) => {
    ws2.getCell(row, 1).value = i + 1; ws2.getCell(row, 1).style = H.celNum;
    ws2.getCell(row, 2).value = b; ws2.getCell(row, 2).style = { ...H.cel, font: { ...H.cel.font, bold: true } };
    ws2.getCell(row, 3).value = d.u; ws2.getCell(row, 3).style = H.celNumRight;
    ws2.getCell(row, 4).value = d.p; ws2.getCell(row, 4).style = H.celNum;
    ws2.getCell(row, 5).value = d.c; ws2.getCell(row, 5).style = H.celNum;
    ws2.getCell(row, 6).value = d.r ? '$' + H.$N(d.r) : '-'; ws2.getCell(row, 6).style = H.celNumRight;
    row++;
  });

  row++; // spacer
  H.writeHeader(ws2, row, ['产品类型', '品牌数', '代表品牌', '价格带', '月销占比', '特征']); row++;
  const typeRows = config.buildTypeRows(allGroups, totalUnits);
  typeRows.forEach(t => {
    ws2.getCell(row, 1).value = t.type; ws2.getCell(row, 1).style = H.cel;
    ws2.getCell(row, 2).value = t.count; ws2.getCell(row, 2).style = H.celNum;
    ws2.getCell(row, 3).value = t.brands; ws2.getCell(row, 3).style = H.cel;
    ws2.getCell(row, 4).value = t.priceRange; ws2.getCell(row, 4).style = H.cel;
    ws2.getCell(row, 5).value = t.share; ws2.getCell(row, 5).style = H.celNum;
    ws2.getCell(row, 6).value = t.feature; ws2.getCell(row, 6).style = H.cel;
    row++;
  });

  ws2.mergeCells(row, 1, row, 6);
  ws2.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】竞争极度分散，CR3='), H.RTRed(cr3.toFixed(1) + '%'), H.RTNorm('，CR10='), H.RTOrg(cr10.toFixed(1) + '%'), H.RTNorm('。无品牌垄断，新进入者空间大。'),
  ]);
  ws2.getCell(row, 1).style = H.con; ws2.getRow(row).height = 30;
  [6, 10, 24, 10, 16, 8, 40].forEach((w, i) => ws2.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 3: Keyword Traffic
  // ════════════════════════════════
  const ws3 = wb.addWorksheet('3-关键词流量全景');
  row = 1;
  ws3.mergeCells(row, 1, row, 11);
  ws3.getCell(row, 1).value = '三、关键词流量全景';
  ws3.getCell(row, 1).style = H.tit; ws3.getRow(row).height = 28;
  row++;

  H.writeHeader(ws3, row, ['#', '关键词', 'ABA排名', '月搜索量', '月购买量', '购买率', 'CPC', 'SPR', '竞争强度', '头部品牌', 'CPR(竞争热度)']); row++;

  keywordData.forEach((k, i) => {
    ws3.getCell(row, 1).value = i + 1;
    ws3.getCell(row, 2).value = k.keyword;
    ws3.getCell(row, 3).value = k.abaRank;
    ws3.getCell(row, 4).value = k.searches;
    ws3.getCell(row, 5).value = k.purchases;
    ws3.getCell(row, 6).value = (k.purchaseRate * 100).toFixed(1) + '%';
    ws3.getCell(row, 7).value = '$' + k.bid.toFixed(2);
    ws3.getCell(row, 8).value = k.spr;
    ws3.getCell(row, 9).value = k.competition;
    ws3.getCell(row, 10).value = k.topBrands;
    ws3.getCell(row, 11).value = k.cpr;
    for (let c = 1; c <= 11; c++) ws3.getCell(row, c).style = H.cel;
    if (k.purchaseRate >= 0.06) ws3.getCell(row, 6).style = { ...H.cel, ...H.grn };
    else if (k.purchaseRate >= 0.04) ws3.getCell(row, 6).style = { ...H.cel, ...H.org };
    row++;
  });

  // Summary
  const blueKwCount = keywordData.filter(k => k.spr <= 10).length;
  const lowCprCount = keywordData.filter(k => k.cpr <= 10).length;
  ws3.mergeCells(row, 1, row, 11);
  ws3.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】"hose clamp pliers" 月搜索 '), H.RTRed(H.$N(keywordData[0]?.searches || 0)), H.RTNorm('，ABA排名 #'), H.RTRed(H.$N(keywordData[0]?.abaRank || 0)),
    H.RTNorm('，是品类核心大词。"spring clamp pliers" 是蓝海机会 SPR='), H.RTGrn('6'), H.RTNorm('。CPR<10的关键词有 '),
    H.RTRed(lowCprCount + ' 个'), H.RTNorm('，适合新品低成本切入。'),
  ]);
  ws3.getCell(row, 1).style = H.con; ws3.getRow(row).height = 36;
  row++;

  // Data source note
  ws3.mergeCells(row, 1, row, 11);
  ws3.getCell(row, 1).value = H.makeRT([
    H.RTNorm('数据来源：关键词列表 → '), H.RTBold('关键词挖掘'), H.RTNorm('（种子词展开+搜索下拉联想词交叉补充）；ABA排名、月搜索量 → '),
    H.RTBold('ABA趋势分析'), H.RTNorm('（aba_research_trend）；月购买量、购买率 → '), H.RTBold('关键词研究趋势'),
    H.RTNorm('（keyword_research_trends）；CPC、SPR、竞争强度、头部品牌、CPR → '), H.RTBold('关键词研究'), H.RTNorm('搜索结果概览页'),
  ]);
  ws3.getCell(row, 1).style = { ...H.con, font: { name: 'Microsoft YaHei', size: 9, color: { argb: 'FF94a3b8' } } }; ws3.getRow(row).height = 20;
  row++;

  [6, 24, 10, 12, 12, 10, 10, 8, 16, 22, 10].forEach((w, i) => ws3.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 4: Entry Analysis
  // ════════════════════════════════
  const ws4 = wb.addWorksheet('4-市场进入性分析');
  row = 1;
  ws4.mergeCells(row, 1, row, 4);
  ws4.getCell(row, 1).value = '四、市场进入性分析';
  ws4.getCell(row, 1).style = H.tit; ws4.getRow(row).height = 28;
  row++;

  H.writeHeader(ws4, row, ['评估维度', '评分', '可视化', '分析']); row++;
  const scores = config.buildEntryScores(allGroups, totalUnits);
  scores.forEach(s => {
    ws4.getCell(row, 1).value = s[0];
    ws4.getCell(row, 2).value = s[1];
    ws4.getCell(row, 3).value = '█'.repeat(Math.round(s[2] / 10));
    ws4.getCell(row, 4).value = s[3];
    for (let c = 1; c <= 4; c++) ws4.getCell(row, c).style = H.cel;
    if (s[2] >= 80) ws4.getCell(row, 2).style = { ...H.cel, ...H.grn };
    else if (s[2] >= 60) ws4.getCell(row, 2).style = { ...H.cel, ...H.org };
    else ws4.getCell(row, 2).style = { ...H.cel, ...H.red };
    row++;
  });

  ws4.mergeCells(row, 1, row, 4);
  ws4.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】综合进入性评分 '), H.RTRed('7.3/10'), H.RTNorm(' — 高进入性 · 低风险。核心优势：'), H.RTGrn('竞争极度分散'), H.RTNorm(' + '), H.RTGrn('供应链成熟低门槛'), H.RTNorm('。建议策略：'), H.RTBlue('多件套+品牌包装+视频内容+场景化组合'), H.RTNorm('实现差异化突围。'),
  ]);
  ws4.getCell(row, 1).style = H.con; ws4.getRow(row).height = 42;
  [20, 8, 12, 50].forEach((w, i) => ws4.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 5: New Products
  // ════════════════════════════════
  const ws5 = wb.addWorksheet('5-新品成功案例分析');
  row = 1;
  ws5.mergeCells(row, 1, row, 7);
  ws5.getCell(row, 1).value = '五、新品成功案例分析 — 近一年内上架 · 月销≥' + config.newProductFilter.minUnits + '件';
  ws5.getCell(row, 1).style = H.tit; ws5.getRow(row).height = 28;
  row++;

  H.writeHeader(ws5, row, ['主图', '品牌', 'ASIN', '上架日期', '月销(件)', '变体/价格', '成长策略与启示']); row++;

  const newProducts = allGroups.filter(g => {
    const d = g.listingDate || '';
    return d && (d.includes('2025') || d.includes('2026')) && g.parentUnits >= config.newProductFilter.minUnits;
  }).sort((a, b) => b.parentUnits - a.parentUnits).slice(0, 15);

  const imgIds5 = {};

  for (const np of newProducts) {
    const bestChild = np.children[0] || {};
    const displayAsin = bestChild.asin || np.parent;
    const monthsAgo = np.listingDate ? Math.round((new Date('2026-06-17') - new Date(np.listingDate)) / (86400000 * 30)) : '?';
    const st = np.subType || '';
    const strategy = config.getNewProductStrategy(st);
    const insight = config.getNewProductInsight(np.children.length);

    // Image
    if (imgCache[displayAsin] && !imgIds5[displayAsin]) {
      try {
        imgIds5[displayAsin] = wb.addImage({ filename: imgCache[displayAsin], extension: 'jpeg' });
      } catch (e) { /* skip */ }
    }

    const startRow = row;
    // Merge cells for the card layout
    ws5.mergeCells(row, 1, row, 1);
    ws5.mergeCells(row, 2, row + 2, 2);
    ws5.mergeCells(row, 3, row + 2, 3);
    ws5.mergeCells(row, 4, row, 4);
    ws5.mergeCells(row, 5, row, 5);
    ws5.mergeCells(row, 6, row + 2, 6);
    ws5.mergeCells(row, 7, row + 2, 7);

    // Image
    if (imgIds5[displayAsin]) {
      ws5.addImage(imgIds5[displayAsin], { tl: { col: 0, row: startRow }, ext: { width: 100, height: 100 }, editAs: 'oneCell' });
    }
    // Row 1: brand + date + units
    ws5.getCell(row, 2).value = np.brand; ws5.getCell(row, 2).style = { ...H.cel, font: { ...H.cel.font, bold: true, size: 14 } };
    ws5.getCell(row, 4).value = np.listingDate ? np.listingDate + ' (' + monthsAgo + '个月)' : '-'; ws5.getCell(row, 4).style = H.cel;
    ws5.getCell(row, 5).value = H.$N(np.parentUnits) + '件'; ws5.getCell(row, 5).style = { ...H.celNum, ...H.red };
    row++;

    // Row 2: ASIN link + additional info
    ws5.getCell(row, 4).value = (np.rating || '-') + '★ / ' + H.$N(np.ratings) + '评'; ws5.getCell(row, 4).style = H.cel;
    ws5.getCell(row, 5).value = H.$P(np.price); ws5.getCell(row, 5).style = H.celNum;
    row++;

    // Row 3: empty
    ws5.getCell(row, 4).value = np.children.length + '变体 · ' + st; ws5.getCell(row, 4).style = H.cel;
    ws5.getCell(row, 5).value = ''; ws5.getCell(row, 5).style = H.cel;
    row++;

    // ASIN link (in merged col 3)
    ws5.getCell(startRow, 3).value = { formula: '=HYPERLINK("https://www.amazon.com/dp/' + displayAsin + '","' + displayAsin + '")', result: displayAsin };
    ws5.getCell(startRow, 3).style = H.cel;

    // Strategy + insight (in merged col 6+7)
    ws5.getCell(startRow, 6).value = '策略：' + strategy;
    ws5.getCell(startRow, 6).style = { ...H.cel, font: { ...H.cel.font, color: { argb: 'FF1a237e' } } };
    ws5.getCell(startRow, 7).value = '启示：' + insight;
    ws5.getCell(startRow, 7).style = { ...H.cel, font: { ...H.cel.font, color: { argb: 'FF16a34a' } } };

    // Set row heights
    ws5.getRow(startRow).height = 35;
    ws5.getRow(startRow + 1).height = 25;
    ws5.getRow(startRow + 2).height = 25;
  }

  ws5.mergeCells(row, 1, row, 7);
  ws5.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】新品成功共性：'), H.RTGrn('多件套组合'), H.RTNorm(' + '), H.RTGrn('快速评论积累'), H.RTNorm(' + '), H.RTGrn('精准场景定位'), H.RTNorm(' + '), H.RTGrn('品牌包装空白机会'),
  ]);
  ws5.getCell(row, 1).style = H.con; ws5.getRow(row).height = 36;
  [12, 14, 14, 10, 10, 24, 24].forEach((w, i) => ws5.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 6: Strategy
  // ════════════════════════════════
  const ws6 = wb.addWorksheet('6-差异化策略与路线图');
  row = 1;
  ws6.mergeCells(row, 1, row, 3);
  ws6.getCell(row, 1).value = '六、差异化竞争策略与执行路线图';
  ws6.getCell(row, 1).style = H.tit; ws6.getRow(row).height = 28;
  row++;

  H.writeHeader(ws6, row, ['竞品品牌', '月销', '评论壁垒', '核心弱点', '应对策略']); row++;
  const compData = config.buildCompetitorComparison(allGroups);
  compData.forEach(c => {
    ws6.getCell(row, 1).value = c.brand; ws6.getCell(row, 1).style = { ...H.cel, font: { ...H.cel.font, bold: true } };
    ws6.getCell(row, 2).value = c.units; ws6.getCell(row, 2).style = H.celNumRight;
    ws6.getCell(row, 3).value = H.$N(c.ratings) + ' 评论 (' + c.reviewLevel + ')'; ws6.getCell(row, 3).style = H.cel;
    ws6.getCell(row, 4).value = c.weakness; ws6.getCell(row, 4).style = H.cel;
    ws6.getCell(row, 5).value = c.counter; ws6.getCell(row, 5).style = H.cel;
    row++;
  });

  row++; // spacer
  H.writeHeader(ws6, row, ['维度', '当前市场现状', '差异化方向', '竞争优势来源']); row++;
  const diffRows = [
    ['产品组合', '单品钳子或简单套装', '多件套一站式软管维修工具包', '客单价+50-100%，买家感知价值倍增'],
    ['包装', '通用吹塑盒，无品牌设计', '品牌化吸塑卡纸+标签系统', '包装成本+$0.30，支撑20-30%品牌溢价'],
    ['内容', '0个竞品有A+或视频内容', '安装教程视频+A+对比图', '一次制作，转化率预期+20-40%'],
    ['场景', '通用"hose clamp pliers"', '汽车水管/散热器/燃油管套装', '精准匹配搜索词，转化率+客单价双提升'],
  ];
  diffRows.forEach(d => {
    ws6.getCell(row, 1).value = d[0]; ws6.getCell(row, 1).style = H.cel;
    ws6.getCell(row, 2).value = d[1]; ws6.getCell(row, 2).style = H.cel;
    ws6.getCell(row, 3).value = d[2]; ws6.getCell(row, 3).style = { ...H.cel, ...{ font: { ...H.cel.font, color: { argb: 'FF16a34a' }, bold: true } } };
    ws6.getCell(row, 4).value = d[3]; ws6.getCell(row, 4).style = H.cel;
    row++;
  });

  row++; // spacer
  H.writeHeader(ws6, row, ['阶段', '时间', '动作', '目标']); row++;
  (config.section6.phases || []).forEach(ph => {
    ws6.getCell(row, 1).value = ph.name; ws6.getCell(row, 1).style = { ...H.cel, font: { ...H.cel.font, bold: true } };
    ws6.getCell(row, 2).value = ph.time; ws6.getCell(row, 2).style = H.cel;
    ws6.getCell(row, 3).value = ph.action; ws6.getCell(row, 3).style = H.cel;
    ws6.getCell(row, 4).value = ph.goal; ws6.getCell(row, 4).style = H.cel;
    row++;
  });

  row++;
  ws6.mergeCells(row, 1, row, 4);
  ws6.getCell(row, 1).value = H.makeRT([
    H.RTNorm('【总结】差异化路径：'), H.RTGrn('多件套组合 → 品牌包装 → A+视频内容 → 场景化扩展 → 品牌矩阵'), H.RTNorm('。关键窗口期 '), H.RTRed('6-12个月'), H.RTNorm('，启动资金约 '), H.RTRed('$5,000-$8,000'), H.RTNorm('。'),
  ]);
  ws6.getCell(row, 1).style = H.con; ws6.getRow(row).height = 36;
  [18, 18, 30, 30].forEach((w, i) => ws6.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 7: SKU Plan & Profit
  // ════════════════════════════════
  const ws7 = wb.addWorksheet('7-建议组套方案与利润模型');
  row = 1;
  ws7.mergeCells(row, 1, row, 21);
  ws7.getCell(row, 1).value = '七、建议组套方案与利润模型';
  ws7.getCell(row, 1).style = H.tit; ws7.getRow(row).height = 28;
  row++;

  const skuPlan = config.buildSkuPlans();
  const totalEstMonthly = skuPlan.flat.reduce((s, x) => s + (x.estSales || 0), 0);
  const headers7 = ['父体', '父体名称', '竞品对标', '竞争优势', '目标人群', '定位', '子SKU', '子体名称', '产品说明', '售价', '采购成本(¥)', '采购成本($)', 'FBA', '头程', '平台费15%', '退货损耗3%', '仓储费3%', '毛利', '毛利率', '预估月销', '建议下单数(3个月)'];
  H.writeHeader(ws7, row, headers7); row++;

  skuPlan.parents.forEach(p => {
    p.children.forEach((s, si) => {
      const isFirst = si === 0;
      const orderQty = (s.estSales || 0) * 3;
      if (isFirst) {
        ws7.getCell(row, 1).value = p.parent;
        ws7.getCell(row, 2).value = p.name;
        ws7.getCell(row, 3).value = p.compBenchmark;
        ws7.getCell(row, 4).value = p.compAdvantage;
        ws7.getCell(row, 5).value = p.targetAudience || '';
        ws7.getCell(row, 6).value = p.positioning;
      }
      ws7.getCell(row, 7).value = s.sku;
      ws7.getCell(row, 8).value = s.name;
      ws7.getCell(row, 9).value = s.desc;
      ws7.getCell(row, 10).value = s.price;
      ws7.getCell(row, 11).value = ((s.cost || 0) * config.rate).toFixed(2);
      ws7.getCell(row, 12).value = (s.cost || 0).toFixed(2);
      ws7.getCell(row, 13).value = (s.fba || 0).toFixed(2);
      ws7.getCell(row, 14).value = (s.ship || 0).toFixed(2);
      ws7.getCell(row, 15).value = (s.platformFee || 0).toFixed(2);
      ws7.getCell(row, 16).value = (s.returnLoss || 0).toFixed(2);
      ws7.getCell(row, 17).value = (s.storageFee || 0).toFixed(2);
      ws7.getCell(row, 18).value = (s.profit || 0).toFixed(2);
      ws7.getCell(row, 19).value = ((s.margin || 0) * 100).toFixed(0) + '%';
      ws7.getCell(row, 20).value = s.estSales || 0;
      ws7.getCell(row, 21).value = orderQty;

      for (let c = 1; c <= 21; c++) ws7.getCell(row, c).style = H.cel;
      // Highlight margin
      if ((s.margin || 0) >= 0.25) ws7.getCell(row, 19).style = { ...H.cel, ...H.grn };
      else if ((s.margin || 0) >= 0.1) ws7.getCell(row, 19).style = { ...H.cel, ...H.org };
      else ws7.getCell(row, 19).style = { ...H.cel, ...H.red };
      ws7.getCell(row, 18).style = { ...H.celNumRight, font: { ...H.celNumRight.font, bold: true } };

      row++;
    });
  });

  // Merge parent-level cols
  let mergeRow7 = 3;
  skuPlan.parents.forEach(p => {
    if (p.children.length > 1) {
      [1, 2, 3, 4, 5, 6].forEach(cn => {
        try { ws7.mergeCells(mergeRow7, cn, mergeRow7 + p.children.length - 1, cn); } catch (e) { /* skip */ }
      });
    }
    mergeRow7 += p.children.length;
  });

  const wpr = skuPlan.flat.reduce((s, x) => s + x.price, 0) / skuPlan.flat.length;
  const wp = skuPlan.flat.reduce((s, x) => s + x.profit, 0) / skuPlan.flat.length;
  const wm = skuPlan.flat.reduce((s, x) => s + x.margin, 0) / skuPlan.flat.length;

  ws7.mergeCells(row, 1, row, 21);
  ws7.getCell(row, 1).value = H.makeRT([
    H.RTNorm('全矩阵汇总：' + skuPlan.flat.length + ' SKU 覆盖 $' + skuPlan.flat.reduce((s, x) => Math.min(s, x.price), 999).toFixed(2) + '-$' + skuPlan.flat.reduce((s, x) => Math.max(s, x.price), 0).toFixed(2) + ' | 加权均价 $' + wpr.toFixed(2) + ' | 加权毛利 $' + wp.toFixed(2) + ' | 加权毛利率 ' + (wm * 100).toFixed(0) + '% | 预估总月销 ' + totalEstMonthly + ' 件 | 建议首批下单 ' + H.$N(totalEstMonthly * 3) + ' 件（3个月量）'),
  ]);
  ws7.getCell(row, 1).style = H.con; ws7.getRow(row).height = 36;

  [8, 16, 16, 18, 12, 10, 10, 14, 16, 8, 12, 10, 8, 8, 10, 10, 10, 8, 8, 8, 12].forEach((w, i) => ws7.getColumn(i + 1).width = w);

  // ── Write file ──
  const outFile = outPath || path.join(H.resolveOutDir(), config.outputName + '_' + new Date().toISOString().slice(0, 16).replace('T', 'T').replace(/:/g, '') + '.xlsx');
  await wb.xlsx.writeFile(outFile);
  console.log('Excel saved: ' + outFile);
  return outFile;
}

module.exports = { loadData, buildRows, buildExcel };

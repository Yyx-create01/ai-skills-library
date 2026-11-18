// Unified Excel Report Generator — config-driven, product-agnostic
// Reads a product config + data files, outputs a complete Excel workbook with 7 sheets.

const ExcelJS = require('exceljs');
const fs = require('fs');
const path = require('path');
const H = require('./helpers');

// ── Data loading (shared with gen_html) ──
function loadData(config, dataDir) { return require('./gen_html').loadData(config, dataDir); }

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
  const asOfDate = H.resolveAsOf(config, data);
  config = {...config, reportDate: asOfDate};
  data = {...data, allGroups: H.normalizeGroups(data.allGroups)};
  const market = H.marketMetrics(data.allGroups);
  const marketText = H.marketConclusion(market);
  const { allGroups, reviewSummaries, asinKeywords, keywordData } = data;
  const allRows = buildRows(allGroups);
  const parentColorMap = buildParentColorMap(allGroups);

  const totalUnits = allGroups.reduce((s, g) => s + g.parentUnits, 0);
  const totalRevenue = allGroups.reduce((s, g) => s + (g.parentRevenue || 0), 0);
  const avgPrice = allGroups.reduce((s, g) => s + (g.price || 0), 0) / (allGroups.length || 1);
  const cr3 = market.cr3;
  const cr10 = market.cr10;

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
  ws1.getCell(row, 1).value = '【总结】' + marketText;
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
  const typeRows = H.buildTypeRows(allGroups);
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
  ws2.getCell(row, 1).value = '【总结】' + marketText;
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

  H.writeHeader(ws3, row, ['#', '关键词', 'ABA排名', '搜索量(周期见源)', '购买量(周期见源)', '购买率', '建议竞价', '搜索/商品比', '竞争强度', '头部品牌', '商品/购买比(派生)']); row++;

  keywordData.forEach((k, i) => {
    ws3.getCell(row, 1).value = i + 1;
    ws3.getCell(row, 2).value = k.keyword;
    ws3.getCell(row, 3).value = k.abaRank;
    ws3.getCell(row, 4).value = k.searches;
    ws3.getCell(row, 5).value = k.purchases;
    ws3.getCell(row, 6).value = (Number.isFinite(k.purchaseRate) ? (k.purchaseRate * 100).toFixed(1) : '未知') + '%';
    ws3.getCell(row, 7).value = H.$P(k.bid);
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
  const blueKwCount = keywordData.filter(k => Number.isFinite(k.spr) && k.spr <= 10).length;
  const lowCprCount = keywordData.filter(k => Number.isFinite(k.cpr) && k.cpr <= 10).length;
  ws3.mergeCells(row, 1, row, 11);
  ws3.getCell(row, 1).value = keywordData.length + '条关键词记录；各指标按原始来源和周期解释，不能推断本品广告CVR或实际CPC。';
  ws3.getCell(row, 1).style = H.con; ws3.getRow(row).height = 36;
  row++;

  // Data source note
  ws3.mergeCells(row, 1, row, 11);
  ws3.getCell(row, 1).value = H.makeRT([
    H.RTNorm('数据来源：关键词列表 → '), H.RTBold('关键词挖掘'), H.RTNorm('（种子词展开+搜索下拉联想词交叉补充）；ABA排名、搜索量(周期见源) → '),
    H.RTBold('ABA趋势分析'), H.RTNorm('（aba_research_trend）；购买量(周期见源)、购买率 → '), H.RTBold('关键词研究趋势'),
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
  const scores = H.buildEntryScores(allGroups);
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
  ws4.getCell(row, 1).value = '【总结】' + H.entrySummary();
  ws4.getCell(row, 1).style = H.con; ws4.getRow(row).height = 42;
  [20, 8, 12, 50].forEach((w, i) => ws4.getColumn(i + 1).width = w);

  // ════════════════════════════════
  // SHEET 5: New Products
  // ════════════════════════════════
  const ws5 = wb.addWorksheet('5-新品样本');
  row = 1;
  ws5.mergeCells(row, 1, row, 7);
  ws5.getCell(row, 1).value = '五、新品样本 — 按报告日期与配置窗口筛选 · 月销≥' + config.newProductFilter.minUnits + '件';
  ws5.getCell(row, 1).style = H.tit; ws5.getRow(row).height = 28;
  row++;

  H.writeHeader(ws5, row, ['主图', '品牌', 'ASIN', '上架日期', '月销(件)', '变体/价格', '成长策略与启示']); row++;

  const newProducts = H.selectNewProducts(allGroups, config.newProductFilter, asOfDate).slice(0, 8);
  const imgIds5 = {};

  for (const np of newProducts) {
    const bestChild = np.children[0] || {};
    const displayAsin = bestChild.asin || np.parent;
    const monthsAgo = Math.floor(H.monthsSince(np.listingDate, asOfDate));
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
  ws5.getCell(row, 1).value = '当前快照不能证明新品增长、Vine使用或起量原因；策略保留为待验证假设。';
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
  const compData = allGroups.slice(0,5).map(g=>({brand:g.brand,units:g.parentUnits,ratings:g.ratings,reviewLevel:'样本描述',weakness:'需原文与实测验证',counter:'按任务证据确定改进方向'}));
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
  const diffRows = [['产品任务','复用现有VOC证据','明确规格与不支持边界','待任务测试'],['成本与价格','供应商同规格报价','愿付溢价与经济测算','待价格验证'],['质量与兼容性','竞品样品与候选样品','对照测试和整改记录','待实测验收']];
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
  ws6.getCell(row, 1).value = '按VOC证据定义产品，完成报价和任务测试后决定投入；启动资金与时间窗口均待核实。';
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

  const skuPlan = H.normalizeSkuPlan(config.buildSkuPlans());
  const totalEstMonthly = skuPlan.flat.reduce((s, x) => s + (x.estSales || 0), 0);
  const headers7 = ['父体', '父体名称', '竞品对标', '竞争优势', '目标人群', '定位', '子SKU', '子体名称', '产品说明', '售价', '采购成本(¥)', '采购成本($)', 'FBA', '头程', '平台费(情景)', '退货准备(情景)', '仓储摊额(情景)', '广告前贡献利润(估算)', '贡献率', '预估月销', '首批数量(待测算)'];
  H.writeHeader(ws7, row, headers7); row++;

  skuPlan.parents.forEach(p => {
    p.children.forEach((s, si) => {
      const isFirst = si === 0;
      const orderQty = '待测算';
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
      ws7.getCell(row, 13).value = (s.fba == null ? '待核实' : s.fba.toFixed(2));
      ws7.getCell(row, 14).value = (s.ship == null ? '待核实' : s.ship.toFixed(2));
      ws7.getCell(row, 15).value = (s.platformFee == null ? '待核实' : s.platformFee.toFixed(2));
      ws7.getCell(row, 16).value = (s.returnLoss == null ? '待核实' : s.returnLoss.toFixed(2));
      ws7.getCell(row, 17).value = (s.storageFee == null ? '待核实' : s.storageFee.toFixed(2));
      ws7.getCell(row, 18).value = (s.profit == null ? '待核实' : s.profit.toFixed(2));
      ws7.getCell(row, 19).value = (s.margin == null ? '待核实' : (s.margin * 100).toFixed(0)) + '%';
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

  const weighted = H.weightedSkuMetrics(skuPlan.flat);
  const wpr = weighted.price, wp = weighted.profit, wm = weighted.margin;

  ws7.mergeCells(row, 1, row, 21);
  ws7.getCell(row, 1).value = H.makeRT([
    H.RTNorm('全矩阵汇总：' + skuPlan.flat.length + ' SKU 覆盖 $' + (skuPlan.flat.length ? Math.min(...skuPlan.flat.map(x=>x.price)) : 0).toFixed(2) + '-$' + skuPlan.flat.reduce((s, x) => Math.max(s, x.price), 0).toFixed(2) + ' | 加权均价 $' + (wpr == null ? '待核实' : wpr.toFixed(2)) + ' | 情景加权贡献利润 $' + (wp == null ? '待核实' : wp.toFixed(2)) + ' | 情景加权贡献率 ' + (wm == null ? '待核实' : (wm * 100).toFixed(0)) + '% | 预估总月销 ' + totalEstMonthly + ' 件 | 首批数量待验证'),
  ]);
  ws7.getCell(row, 1).style = H.con; ws7.getRow(row).height = 36;

  [8, 16, 16, 18, 12, 10, 10, 14, 16, 8, 12, 10, 8, 8, 10, 10, 10, 8, 8, 8, 12].forEach((w, i) => ws7.getColumn(i + 1).width = w);

  const notes = wb.addWorksheet('8-来源与口径');
  notes.addRows([
    ['项目', '说明'], ['asOfDate', asOfDate],
    ['范围', '仅为本次竞品样本；CR3/CR10按品牌汇总父体月销量，非全市场份额'],
    ['可用性', JSON.stringify(data.dataStatuses || {status: 'not_recorded'})],
    ['SKU模型', '保留配置估算，非实际询价；广告前贡献利润未扣广告和开发摊销；FBA/退货/仓储均需核实'],
    ['首批数量', '使用经济测算、MOQ、预算与样品结果决定，不自动备3个月货']
  ]);
  notes.getColumn(1).width = 18; notes.getColumn(2).width = 100;

  // ── Write file ──
  const outFile = outPath || path.join(H.resolveOutDir(), config.outputName + '_' + new Date().toISOString().slice(0, 16).replace('T', 'T').replace(/:/g, '') + '.xlsx');
  await wb.xlsx.writeFile(outFile);
  console.log('Excel saved: ' + outFile);
  return outFile;
}

module.exports = { loadData, buildRows, buildExcel };

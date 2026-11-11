const fs = require('fs');
const https = require('https');
const path = require('path');

const ROOT = __dirname;
const PROJECT_ROOT = path.dirname(ROOT);
const ExcelJS = require(path.join(PROJECT_ROOT, '分享', 'competitive-analysis', 'node_modules', 'exceljs'));

const SOURCE_XLSX = path.join(
  ROOT,
  'output',
  'insulated-terminal-competitor-selling-points-20260724',
  '绝缘接线端子竞品_38个ASIN卖点表.xlsx'
);
const CONFIG_PATH = path.join(PROJECT_ROOT, '分享', 'competitive-analysis', '.mcp.json');
const OUTPUT_DIR = path.join(ROOT, 'output', '绝缘接线端子_竞品卖家精灵_20260724');
const OUTPUT_JSON = path.join(OUTPUT_DIR, '绝缘接线端子_38竞品ASIN_卖家精灵流量词.json');

function loadEndpoint() {
  const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
  const server = config.mcpServers && config.mcpServers['seller-sprite'];
  if (!server || !server.url) throw new Error('SellerSprite MCP endpoint is not configured');
  return server.url;
}

function mcpCall(endpoint, toolName, args, timeoutMs = 90000) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      jsonrpc: '2.0',
      id: Date.now(),
      method: 'tools/call',
      params: { name: toolName, arguments: args },
    });
    const url = new URL(endpoint);
    const request = https.request({
      hostname: url.hostname,
      port: 443,
      path: url.pathname + url.search,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json, text/event-stream',
        'Content-Length': Buffer.byteLength(payload),
      },
      timeout: timeoutMs,
    }, (response) => {
      let body = '';
      response.on('data', (chunk) => { body += chunk; });
      response.on('end', () => {
        try {
          const json = JSON.parse(body);
          const text = json.result && json.result.content && json.result.content[0] && json.result.content[0].text;
          resolve(text ? JSON.parse(text) : json);
        } catch (error) {
          reject(new Error(`Invalid MCP response: ${body.slice(0, 240)}`));
        }
      });
    });
    request.on('error', reject);
    request.on('timeout', () => request.destroy(new Error('MCP request timeout')));
    request.write(payload);
    request.end();
  });
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function loadCompetitors() {
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.readFile(SOURCE_XLSX);
  const sheet = workbook.getWorksheet('竞品卖点表');
  if (!sheet) throw new Error('竞品卖点表 sheet not found');
  const headers = {};
  sheet.getRow(1).eachCell((cell, column) => { headers[String(cell.value || '').trim()] = column; });
  const rows = [];
  sheet.eachRow((row, rowNumber) => {
    if (rowNumber === 1) return;
    const asin = String(row.getCell(headers.ASIN).value || '').trim().toUpperCase();
    if (!asin) return;
    rows.push({
      asin,
      brand: String(row.getCell(headers['品牌']).value || '').trim(),
      name: String(row.getCell(headers['品名']).value || '').trim(),
      category: String(row.getCell(headers['品类']).value || '').trim(),
    });
  });
  return rows;
}

function normalizeItem(item) {
  return {
    keyword: item.keyword || '',
    keywordCn: item.keywordCn || null,
    searches: item.searches || 0,
    purchases: item.purchases || 0,
    purchaseRate: item.purchaseRate || 0,
    trafficPercentage: item.trafficPercentage || 0,
    trafficKeywordType: item.trafficKeywordType || null,
    conversionKeywordType: item.conversionKeywordType || null,
    searchesRank: item.searchesRank || null,
    naturalRank: item.rankPosition ? item.rankPosition.position : null,
    adRank: item.adPosition ? item.adPosition.position : null,
    bid: item.bid || 0,
    bidMin: item.bidMin || 0,
    bidMax: item.bidMax || 0,
    products: item.products || 0,
    supplyDemandRatio: item.supplyDemandRatio || 0,
    titleDensity: item.titleDensity || 0,
    monopolyClickRate: item.monopolyClickRate || 0,
    top3ClickingRate: item.top3ClickingRate || 0,
    top3ConversionRate: item.top3ConversionRate || 0,
    badges: item.badges || [],
  };
}

async function fetchWithRetry(endpoint, asin) {
  let lastError;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      return await mcpCall(endpoint, 'traffic_keyword', { marketplace: 'US', asin });
    } catch (error) {
      lastError = error;
      if (attempt < 3) await delay(900 * attempt);
    }
  }
  throw lastError;
}

async function main() {
  const endpoint = loadEndpoint();
  const competitors = await loadCompetitors();
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  const output = {
    generatedAt: new Date().toISOString(),
    marketplace: 'US',
    sourceWorkbook: SOURCE_XLSX,
    totalAsins: competitors.length,
    completedAsins: 0,
    results: {},
  };

  for (let index = 0; index < competitors.length; index++) {
    const competitor = competitors[index];
    process.stdout.write(`[${index + 1}/${competitors.length}] ${competitor.asin} ${competitor.brand}... `);
    try {
      const response = await fetchWithRetry(endpoint, competitor.asin);
      const data = response && response.data ? response.data : {};
      const items = (data.items || [])
        .map(normalizeItem)
        .sort((a, b) => (b.trafficPercentage || 0) - (a.trafficPercentage || 0))
        .slice(0, 30);
      output.results[competitor.asin] = {
        ...competitor,
        status: response && response.code === 'OK' ? 'OK' : 'NO_DATA',
        message: response && response.message ? response.message : '',
        total: data.total || 0,
        items,
      };
      console.log(`${items.length} keywords`);
    } catch (error) {
      output.results[competitor.asin] = {
        ...competitor,
        status: 'ERROR',
        message: error.message,
        total: 0,
        items: [],
      };
      console.log(`ERROR ${error.message}`);
    }
    output.completedAsins = index + 1;
    fs.writeFileSync(OUTPUT_JSON, JSON.stringify(output, null, 2), 'utf8');
    if (index < competitors.length - 1) await delay(350);
  }

  const withKeywords = Object.values(output.results).filter((entry) => entry.items.length > 0).length;
  const keywordCount = Object.values(output.results).reduce((sum, entry) => sum + entry.items.length, 0);
  console.log(`Saved: ${OUTPUT_JSON}`);
  console.log(`Coverage: ${withKeywords}/${competitors.length}; Top30 rows: ${keywordCount}`);
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});

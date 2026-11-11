const fs = require('fs');
const https = require('https');
const path = require('path');

const ROOT = __dirname;
const PROJECT_ROOT = path.dirname(ROOT);
const CONFIG_PATH = path.join(PROJECT_ROOT, '分享', 'competitive-analysis', '.mcp.json');
const OUTPUT_DIR = path.join(ROOT, 'output', '绝缘接线端子_竞品卖家精灵_20260724');
const OUTPUT_JSON = path.join(OUTPUT_DIR, '绝缘接线端子_4品类_卖家精灵ABA.json');

const GROUPS = [
  {
    key: 'open_barrel_spade',
    seed: 'open barrel terminals',
    relevant: (term) => /open[ -]?barrel|spade terminal|spade connector|speaker terminal|car stereo connector/.test(term),
  },
  {
    key: 'wire_ferrules',
    seed: 'wire ferrules',
    relevant: (term) => /ferrule|bootlace/.test(term),
  },
  {
    key: 'boxed_nylon_spade',
    seed: 'spade connector kit',
    relevant: (term) => /spade connector|spade terminal|quick disconnect/.test(term) && /kit|assort|male|female|nylon|insulated/.test(term),
  },
  {
    key: 'refill_nylon_spade',
    seed: 'spade connector',
    relevant: (term) => /spade connector|spade terminal|quick disconnect/.test(term),
  },
];

function loadEndpoint() {
  const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
  const server = config.mcpServers && config.mcpServers['seller-sprite'];
  if (!server || !server.url) throw new Error('SellerSprite MCP endpoint is not configured');
  return server.url;
}

function mcpCall(endpoint, toolName, args, timeoutMs = 90000) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      jsonrpc: '2.0', id: Date.now(), method: 'tools/call',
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

async function callWithRetry(endpoint, toolName, args) {
  let lastError;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      return await mcpCall(endpoint, toolName, args);
    } catch (error) {
      lastError = error;
      if (attempt < 3) await delay(900 * attempt);
    }
  }
  throw lastError;
}

function normalizeKeyword(item) {
  return {
    keyword: item.keyword || '',
    keywordCn: item.keywordCn || null,
    searches: item.searches || 0,
    purchases: item.purchases || 0,
    purchaseRate: item.purchaseRate || 0,
    products: item.products || 0,
    supplyDemandRatio: item.supplyDemandRatio || 0,
    bid: item.bid || 0,
    bidMin: item.bidMin || 0,
    bidMax: item.bidMax || 0,
    titleDensity: item.titleDensity || 0,
    monopolyClickRate: item.monopolyClickRate || 0,
  };
}

async function fetchAbaRank(endpoint, keyword) {
  const response = await callWithRetry(endpoint, 'aba_research_trend', { marketplace: 'US', keyword });
  const data = response && response.data ? response.data : [];
  const latest = Array.isArray(data) && data.length ? data[data.length - 1] : null;
  return latest ? (latest.rank || null) : null;
}

async function main() {
  const endpoint = loadEndpoint();
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const output = {
    generatedAt: new Date().toISOString(),
    marketplace: 'US',
    groups: {},
  };

  for (const group of GROUPS) {
    console.log(`Seed: ${group.seed}`);
    const discovered = [];
    for (let page = 1; page <= 2; page++) {
      const response = await callWithRetry(endpoint, 'keyword_miner', {
        marketplace: 'US',
        keyword: group.seed,
        page,
        size: 50,
        order: { field: 'searches', desc: true },
      });
      const items = response && response.data && response.data.items ? response.data.items : [];
      discovered.push(...items);
      if (items.length < 50) break;
      await delay(350);
    }

    const seen = new Set();
    const relevant = discovered
      .map(normalizeKeyword)
      .filter((item) => {
        const term = item.keyword.toLowerCase();
        if (!term || seen.has(term) || !group.relevant(term)) return false;
        if (/heat shrink|waterproof|marine|ring terminal|fork terminal|butt connector|t tap|solder seal|flag spade|piggyback/.test(term)) return false;
        seen.add(term);
        return true;
      })
      .sort((a, b) => (b.searches || 0) - (a.searches || 0))
      .slice(0, 12);

    for (let index = 0; index < relevant.length; index++) {
      const item = relevant[index];
      process.stdout.write(`  [${index + 1}/${relevant.length}] ${item.keyword}... `);
      try {
        item.abaRank = await fetchAbaRank(endpoint, item.keyword);
        console.log(item.abaRank ? `ABA #${item.abaRank}` : 'no ABA rank');
      } catch (error) {
        item.abaRank = null;
        item.abaError = error.message;
        console.log(`ERROR ${error.message}`);
      }
      if (index < relevant.length - 1) await delay(350);
    }

    output.groups[group.key] = { seed: group.seed, discovered: discovered.length, items: relevant };
    fs.writeFileSync(OUTPUT_JSON, JSON.stringify(output, null, 2), 'utf8');
  }

  console.log(`Saved: ${OUTPUT_JSON}`);
}

main().catch((error) => {
  console.error(error.message);
  process.exit(1);
});

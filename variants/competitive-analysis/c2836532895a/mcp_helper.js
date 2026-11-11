// Shared MCP helper — reads secret key from mcp_config.json or SELLERSPRITE_MCP_KEY env var
// Usage: const { mcpCall, MCP_URL } = require('./mcp_helper');

const https = require('https');
const fs = require('fs');
const path = require('path');

function loadConfig() {
  // 1. Check mcp_config.json in same directory
  const configPath = path.join(__dirname, 'mcp_config.json');
  if (fs.existsSync(configPath)) {
    try {
      const cfg = JSON.parse(fs.readFileSync(configPath, 'utf8'));
      if (cfg.secretKey) return cfg;
    } catch (_) {}
  }
  // 2. Check environment variable
  if (process.env.SELLERSPRITE_MCP_KEY) {
    return { secretKey: process.env.SELLERSPRITE_MCP_KEY, baseUrl: 'https://mcp.sellersprite.com/mcp' };
  }
  // 3. Fallback — warn and use empty key
  console.error('WARNING: No SellerSprite MCP key found.');
  console.error('  Create mcp_config.json: {"secretKey":"your-key"}');
  console.error('  Or set env: SELLERSPRITE_MCP_KEY=your-key');
  return { secretKey: '', baseUrl: 'https://mcp.sellersprite.com/mcp' };
}

const _config = loadConfig();
const MCP_URL = `${_config.baseUrl}?secret-key=${_config.secretKey}`;

function mcpCall(toolName, args, timeoutMs = 60000) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      jsonrpc: '2.0', id: Date.now(), method: 'tools/call',
      params: { name: toolName, arguments: args }
    });
    const url = new URL(MCP_URL);
    const opts = {
      hostname: url.hostname, port: 443, path: url.pathname + url.search, method: 'POST',
      headers: {
        'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
        'Content-Length': Buffer.byteLength(payload)
      },
      timeout: timeoutMs
    };
    const req = https.request(opts, (res) => {
      let data = '';
      res.on('data', c => data += c);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          if (json.result?.content?.[0]) resolve(JSON.parse(json.result.content[0].text));
          else resolve(json);
        } catch(e) { resolve(data); }
      });
    });
    req.on('error', reject);
    req.on('timeout', () => { req.destroy(); reject(new Error('MCP timeout')); });
    req.write(payload); req.end();
  });
}

module.exports = { mcpCall, MCP_URL, loadConfig };

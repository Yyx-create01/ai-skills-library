'use strict';
const https = require('https');
const MCP_URL = 'https://mcp.sellersprite.com/mcp';

function getEndpoint(env = process.env) {
  const base = new URL(env.SELLERSPRITE_MCP_URL || MCP_URL);
  if (base.protocol !== 'https:' || base.username || base.password || base.search || base.hash)
    throw new Error('SELLERSPRITE_MCP_URL must be an HTTPS endpoint without credentials or query');
  const key = env.SELLERSPRITE_SECRET_KEY;
  if (!key || !key.trim()) throw new Error('Missing SELLERSPRITE_SECRET_KEY environment variable');
  base.searchParams.set('secret-key', key);
  return base;
}
function parseRpc(body, statusCode, id) {
  if (statusCode < 200 || statusCode >= 300) throw new Error('MCP HTTP ' + statusCode);
  let messages;
  try {
    messages = [JSON.parse(body)];
  } catch {
    // SSE: parse each complete event, including multiline data fields and keep-alive comments.
    messages = body.replace(/\r\n/g, '\n').split(/\n\n+/).map(event =>
      event.split('\n').filter(line => line.startsWith('data:')).map(line => line.slice(5).trimStart()).join('\n'))
      .filter(Boolean).filter(data => data !== '[DONE]').map(data => {
        try { return JSON.parse(data); } catch { throw new Error('Invalid MCP SSE JSON event'); }
      });
  }
  const rpc = messages.find(m => m.id === id);
  if (!rpc) throw new Error('MCP response ID missing or mismatched');
  if (rpc.error) throw new Error('MCP JSON-RPC error (remote details suppressed)');
  if (rpc.result?.isError) throw new Error('MCP tool reported failure (remote details suppressed)');
  const result = rpc.result;
  if (result == null) throw new Error('MCP result missing');
  if (result.structuredContent != null) return result.structuredContent;
  if (!Array.isArray(result.content)) return result;
  const text = result.content.filter(c => c.type === 'text').map(c => c.text || '').join('\n');
  try { return JSON.parse(text); } catch { throw new Error('MCP tool returned non-JSON content; adapter review required'); }
}
function mcpCall(toolName, toolArgs) {
  const endpoint = getEndpoint();
  const id = Date.now() + '-' + Math.random().toString(36).slice(2);
  const payload = JSON.stringify({jsonrpc: '2.0', id, method: 'tools/call', params: {name: toolName, arguments: toolArgs}});
  return new Promise((resolve, reject) => {
    const req = https.request(endpoint, {method: 'POST', timeout: 60000,
      headers: {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream', 'Content-Length': Buffer.byteLength(payload)}}, res => {
      const chunks = []; let length = 0;
      res.on('data', chunk => {
        length += chunk.length;
        if (length > 8 * 1024 * 1024) { req.destroy(); reject(new Error('MCP response exceeded size limit')); }
        else chunks.push(chunk);
      });
      res.on('end', () => {
        try { resolve(parseRpc(Buffer.concat(chunks).toString('utf8'), res.statusCode, id)); }
        catch(e) { reject(e); }
      });
      res.on('error', () => reject(new Error('MCP response stream failed')));
    });
    // Do not echo request URLs or remote bodies: authentication is in the query string.
    req.on('error', () => reject(new Error('MCP network request failed')));
    req.on('timeout', () => { req.destroy(); reject(new Error('MCP request timed out')); });
    req.end(payload);
  });
}
module.exports = {mcpCall, MCP_URL, getEndpoint, parseRpc};

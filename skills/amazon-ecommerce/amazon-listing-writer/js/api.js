/* ============================================================
   api.js - DeepSeek API Communication Layer
   Handles HTTP requests, retries, error parsing.
   ============================================================ */

const DEEPSEEK_BASE = 'https://api.deepseek.com/v1';
const DEFAULT_MODEL = 'deepseek-chat';
const REQUEST_TIMEOUT = 60000; // 60 seconds

let activeAbortController = null;

// --- Core API Call ---
async function callDeepSeek(promptConfig, options = {}) {
  const apiKey = getApiKey();
  if (!apiKey) {
    throw new ApiError('API Key 未配置', 'api_key_missing');
  }

  const {
    systemPrompt,
    userPrompt,
    temperature = 0.7,
    maxTokens = 2000,
    model = DEFAULT_MODEL
  } = promptConfig;

  const { signal: externalSignal } = options;

  // Abort previous request if still running
  if (activeAbortController) {
    activeAbortController.abort();
  }
  activeAbortController = new AbortController();
  const currentAbortController = activeAbortController;
  const signal = activeAbortController.signal;

  // Merge with external signal if provided
  if (externalSignal) {
    externalSignal.addEventListener('abort', () => activeAbortController.abort());
  }

  // Timeout
  const timeoutId = setTimeout(() => activeAbortController.abort(), REQUEST_TIMEOUT);

  try {
    const body = {
      model,
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userPrompt }
      ],
      temperature,
      max_tokens: maxTokens,
      response_format: { type: 'json_object' }
    };

    const response = await fetch(`${DEEPSEEK_BASE}/chat/completions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${apiKey}`
      },
      body: JSON.stringify(body),
      signal
    });

    clearTimeout(timeoutId);

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      const errorMsg = errorData.error?.message || `HTTP ${response.status}`;

      if (response.status === 401) {
        throw new ApiError('API Key 无效，请重新配置', 'unauthorized');
      } else if (response.status === 402) {
        throw new ApiError('API 额度不足，请检查 DeepSeek 账户余额', 'quota_exceeded');
      } else if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After');
        throw new ApiError(`请求频率限制，请${retryAfter ? `等待 ${retryAfter} 秒后` : '稍后'}重试`, 'rate_limited', { retryAfter });
      } else if (response.status >= 500) {
        throw new ApiError(`DeepSeek 服务器错误 (${response.status})，请稍后重试`, 'server_error');
      }

      throw new ApiError(`API 请求失败: ${errorMsg}`, 'api_error');
    }

    const data = await response.json();
    const content = data.choices?.[0]?.message?.content;

    if (!content) {
      throw new ApiError('API 返回了空内容，请重试', 'empty_response');
    }

    // Parse JSON from response
    return safeParseJSON(content);

  } catch (error) {
    clearTimeout(timeoutId);

    if (error instanceof ApiError) throw error;

    if (error.name === 'AbortError') {
      throw new ApiError('请求已取消或超时', 'timeout');
    }

    if (error.message === 'Failed to fetch') {
      throw new ApiError('网络连接失败，请检查网络', 'network_error');
    }

    throw new ApiError(`请求失败: ${error.message}`, 'unknown');
  } finally {
    if (activeAbortController === currentAbortController) {
      activeAbortController = null;
    }
  }
}

// --- Retry with backoff ---
async function callWithRetry(promptConfig, maxRetries = 3) {
  let lastError;

  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return await callDeepSeek(promptConfig);
    } catch (error) {
      lastError = error;

      // Don't retry auth errors
      if (error.code === 'unauthorized' || error.code === 'api_key_missing') {
        throw error;
      }

      // Retry on rate limit, server error, or timeout
      const canRetry = error.code === 'rate_limited' ||
                       error.code === 'server_error' ||
                       error.code === 'timeout' ||
                       error.code === 'empty_response' ||
                       error.code === 'network_error';

      if (canRetry && attempt < maxRetries) {
        const delay = Math.pow(2, attempt) * 1000 + Math.random() * 1000;
        await new Promise(resolve => setTimeout(resolve, delay));
        continue;
      }

      throw error;
    }
  }

  throw lastError;
}

// --- Cancel current request ---
function cancelRequest() {
  if (activeAbortController) {
    activeAbortController.abort();
    activeAbortController = null;
  }
}

// --- Test API Key ---
async function testApiKey(apiKey) {
  if (!apiKey) return { valid: false, error: 'API Key 为空' };

  try {
    const response = await fetch(`${DEEPSEEK_BASE}/models`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${apiKey}`
      },
      signal: AbortSignal.timeout(10000)
    });

    if (response.ok) return { valid: true };
    if (response.status === 401) return { valid: false, error: 'API Key 无效' };
    return { valid: false, error: `服务器返回 ${response.status}` };
  } catch (e) {
    return { valid: false, error: `连接失败: ${e.message}` };
  }
}

// --- Repair common AI JSON formatting errors ---
function repairJSON(text) {
  let repaired = text;

  // 1. Periods used as commas between key-value pairs: "val"."key" → "val","key"
  //    Match: closing quote of value . opening quote of key
  repaired = repaired.replace(/(["}\]\d])\s*\.\s*(?=")/g, '$1,');

  // 2. Closing brace/bracket followed directly by opening quote without comma
  //    e.g.: }"key" or ]"key" → },"key" or ],"key"
  repaired = repaired.replace(/([}\]])\s*(?=")/g, '$1,');

  // 3. String value followed by another string without comma: "val" "next" → "val", "next"
  //    Only when "next" is followed by : (indicating it's a key)
  repaired = repaired.replace(/("\s*")(?=[^"]*"\s*:)/g, '", "');

  // 4. Trailing commas before } or ]
  repaired = repaired.replace(/,(\s*[}\]])/g, '$1');

  return repaired;
}

// --- Safe JSON Parse (with markdown extraction fallback) ---
function safeParseJSON(content) {
  const attempts = [
    () => JSON.parse(content),
    () => JSON.parse(repairJSON(content)),
    () => {
      const jsonMatch = content.match(/```json\s*([\s\S]*?)\s*```/);
      if (jsonMatch) return JSON.parse(repairJSON(jsonMatch[1]));
      throw new Error('no markdown block');
    },
    () => {
      const braceMatch = content.match(/\{[\s\S]*\}/);
      if (braceMatch) return JSON.parse(repairJSON(braceMatch[0]));
      throw new Error('no brace block');
    }
  ];

  for (const attempt of attempts) {
    try {
      return attempt();
    } catch (e) { /* continue */ }
  }

  throw new ApiError(
    `AI 返回了非 JSON 格式内容。请点击 "重新生成" 按钮重试。\n\n原始返回（前200字符）: ${content.substring(0, 200)}...`,
    'json_parse_error'
  );
}

// --- Custom Error Class ---
class ApiError extends Error {
  constructor(message, code, extra = {}) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    Object.assign(this, extra);
  }
}

// Expose to window for non-module usage
window.callDeepSeek = callDeepSeek;
window.callWithRetry = callWithRetry;
window.cancelRequest = cancelRequest;
window.testApiKey = testApiKey;
window.ApiError = ApiError;

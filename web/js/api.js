// HTTP 层：只跟同源引擎说话。
// 所有 POST 都是 application/x-www-form-urlencoded，返回值是完整的 state JSON。

const DEFAULT_TIMEOUT = 8000;

/**
 * 引擎地址前缀。
 * 页面 URL 带 ?engine=http://192.168.1.5:8787 时用它（去掉结尾的斜杠），
 * 否则用空字符串 = 同源。跨域由引擎的 CORS 头解决，直接 fetch 即可。
 */
export function computeBase(href) {
  try {
    const raw = href || (typeof window !== 'undefined' && window.location && window.location.href) || '';
    const u = new URL(raw);
    const v = u.searchParams.get('engine');
    if (typeof v === 'string' && v.trim()) return v.trim().replace(/\/+$/, '');
  } catch (e) {
    /* URL 解析不了就退回同源 */
  }
  return '';
}

export const BASE = computeBase();

export class ApiError extends Error {
  constructor(kind, message, status) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind; // 'network' | 'http' | 'parse'
    this.status = status || 0;
  }
}

async function request(path, opts) {
  const o = opts || {};
  const method = o.method || 'GET';
  const timeout = o.timeout || DEFAULT_TIMEOUT;
  const url = BASE + path;
  const init = {
    method,
    credentials: 'same-origin',
    cache: 'no-store',
    headers: {},
  };
  if (method === 'POST') {
    init.headers['Content-Type'] = 'application/x-www-form-urlencoded;charset=utf-8';
    init.body = new URLSearchParams(o.params || {}).toString();
  }

  const ctrl = typeof AbortController === 'function' ? new AbortController() : null;
  if (ctrl) init.signal = ctrl.signal;
  const timer = setTimeout(() => { if (ctrl) ctrl.abort(); }, timeout);

  let res;
  try {
    res = await fetch(url, init);
  } catch (e) {
    // 断网、连接被拒、超时都走这里
    throw new ApiError('network', (e && e.message) || 'network error');
  } finally {
    clearTimeout(timer);
  }

  if (!res.ok) throw new ApiError('http', 'HTTP ' + res.status, res.status);

  let text;
  try {
    text = await res.text();
  } catch (e) {
    throw new ApiError('network', (e && e.message) || 'read error');
  }
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch (e) {
    throw new ApiError('parse', 'invalid JSON from ' + url);
  }
}

/** GET /api/state */
export function fetchState() {
  return request('/api/state');
}

/** POST /api/xxx，params 会被编码成 form body */
export function post(path, params) {
  return request(path, { method: 'POST', params: params || {} });
}

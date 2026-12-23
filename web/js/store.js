// 状态仓库：唯一持有 state 的地方。
// 负责发请求、缓存上一份可用状态、断线标记、以及「引擎还没实现某个接口」时的客户端兜底。

import { fetchState, post, ApiError } from './api.js';

const CACHE_KEY = 'diaoxie.rattle.state.v1';

/** 判断一个 JSON 是不是引擎的 state */
export function isState(s) {
  return !!s && typeof s === 'object' && typeof s.screen === 'string';
}

function readCache() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (!raw) return null;
    const s = JSON.parse(raw);
    return isState(s) ? s : null;
  } catch (e) {
    return null;
  }
}

function writeCache(s) {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify(s));
  } catch (e) {
    /* 隐私模式 / 配额满：忽略，缓存只是断线时用的 */
  }
}

export class Store {
  constructor() {
    this.state = null;          // 当前 state（可能为 null：还没连上）
    this.lastGood = readCache();// 上一份可用 state，断线时拿它画 log
    this.offline = false;       // 网络层失败（fetch 抛错 / 超时）
    this.error = '';            // 最近一次错误（网络或 HTTP）
    this.busy = false;          // 有请求在飞
    this.localScreen = null;    // 引擎没有 /api/goto 时的客户端屏幕覆盖
    this.lastPath = '';         // 最近一次请求路径，调试用
  }

  /** 当前应该画哪个屏幕 */
  get screen() {
    return this.localScreen || (this.state && this.state.screen) || null;
  }

  /** 启动：拉一次 state。失败就进入断线态。 */
  async boot() {
    return this.refresh();
  }

  /** 重新拉取 state（断线重试也走这里） */
  async refresh() {
    if (this.busy) return null;
    this.busy = true;
    this.error = '';
    try {
      const s = await fetchState();
      if (isState(s)) {
        this.accept(s);
        return s;
      }
      this.error = 'state is not an object';
      return null;
    } catch (e) {
      this.fail(e);
      return null;
    } finally {
      this.busy = false;
    }
  }

  /** 通用 POST：返回值是 state 就收下，否则原样返回（例如 /api/save 的 {ok,path}） */
  async request(path, params) {
    if (this.busy) return null;
    this.busy = true;
    this.error = '';
    this.lastPath = path;
    try {
      const out = await post(path, params || {});
      if (isState(out)) this.accept(out);
      return out;
    } catch (e) {
      this.fail(e);
      return null;
    } finally {
      this.busy = false;
    }
  }

  accept(s) {
    this.state = s;
    this.lastGood = s;
    this.localScreen = null;
    this.offline = false;
    this.error = '';
    writeCache(s);
  }

  fail(e) {
    if (e instanceof ApiError && e.kind === 'network') {
      this.offline = true;
      this.error = e.message || 'network error';
    } else {
      // HTTP 4xx/5xx、JSON 解析失败：不算断线，只是这次操作失败
      this.error = (e && e.message) || String(e);
    }
  }

  /* ---------- 具体动作 ---------- */

  newGame(mode) {
    return this.request('/api/new', { mode: mode === 'prod' ? 'prod' : 'dev' });
  }

  advance() {
    return this.request('/api/advance', {});
  }

  choose(index) {
    return this.request('/api/choose', { index: index | 0 });
  }

  play(card) {
    return this.request('/api/play', { card: card | 0 });
  }

  endTurn() {
    return this.request('/api/endturn', {});
  }

  /** 设置：引擎要求五个字段一起给，缺的用水位上的当前值补齐 */
  setSettings(patch) {
    const p = patch || {};
    const s = this.state || {};
    const body = {
      lang: p.lang != null ? p.lang : s.lang != null ? s.lang : 0,
      streamer: (p.streamer != null ? p.streamer : !!s.streamer) ? 1 : 0,
      difficulty: p.difficulty != null ? p.difficulty : s.difficulty === 'dev' ? 'dev' : 'prod',
      volume: p.volume != null ? p.volume : s.volume != null ? s.volume : 80,
      fullscreen: (p.fullscreen != null ? p.fullscreen : !!s.fullscreen) ? 1 : 0,
    };
    return this.request('/api/settings', body);
  }

  save() {
    return this.request('/api/save', {});
  }

  load() {
    return this.request('/api/load', {});
  }

  login(name, password) {
    return this.request('/api/login', { name: name || '', password: password || '' });
  }

  logout() {
    return this.request('/api/logout', {});
  }

  join(room) {
    return this.request('/api/online/join', { room: room || '' });
  }

  leave() {
    return this.request('/api/online/leave', {});
  }

  /**
   * 切屏幕。
   * 引擎若提供 POST /api/goto {screen}，就由引擎说了算；
   * 引擎没这个接口（404）时，客户端自己在本地切屏幕——设置/图鉴/成就/联机
   * 的数据本来就在 state 里，本地切屏不影响任何服务端动作。
   */
  async goto(screen) {
    if (!screen || screen === this.screen) return;
    if (this.busy) return; // 有请求在飞：别把「没发出去」误判成「引擎没这个接口」
    const out = await this.request('/api/goto', { screen });
    if (isState(out)) return;          // 引擎认了
    if (this.offline) return;          // 断线：交给断线浮层
    this.localScreen = screen;         // 引擎没有这个接口：本地切
  }
}

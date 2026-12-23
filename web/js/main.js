// 入口：把 store / 渲染 / 输入 / 屏幕接起来。
// 零依赖、零构建：这个文件就是 <script type="module"> 的起点。

import { Renderer, clamp } from './render.js';
import { Store } from './store.js';
import { Input } from './input.js';
import { TextField } from './textfield.js';
import { drawScreen, drawOverlays, bindDispatch } from './screens.js';
import { langTag, t } from './i18n.js';

const canvas = document.getElementById('stage');
const rd = new Renderer(canvas);
const store = new Store();
const tf = new TextField();

/** 纯客户端状态：不来自服务器，只影响呈现 */
const ui = {
  time: 0,
  dt: 0,
  hover: null,
  press: null,
  focus: 0,
  scroll: {},
  tw: null,
  field: null,
  draft: { loginName: '', loginPass: '', room: '' },
  toast: null,
  lastScreen: null,
  dispatchBack: null,
};

bindDispatch(ui, dispatch);

/* ---------------- 提示条 ---------------- */

function toast(text, secs) {
  ui.toast = { text, until: ui.time + (secs || 3.2) };
}

/* ---------------- 音量：本地先动，防抖再发 ---------------- */

let volTimer = 0;

function whenIdle(fn, tries) {
  const n = tries || 0;
  if (!store.busy || n > 25) {
    fn();
    return;
  }
  setTimeout(() => whenIdle(fn, n + 1), 120);
}

function setVolume(v) {
  if (!store.state) return;
  const val = clamp(Math.round(v), 0, 100);
  store.state.volume = val; // 乐观更新，滑块跟手
  clearTimeout(volTimer);
  volTimer = setTimeout(() => {
    whenIdle(() => store.setSettings({ volume: val }));
  }, 260);
}

/* ---------------- 全屏 ---------------- */

async function toggleFullscreen() {
  const want = !(store.state && store.state.fullscreen);
  try {
    if (want && document.documentElement.requestFullscreen) {
      await document.documentElement.requestFullscreen();
    } else if (!want && document.exitFullscreen) {
      await document.exitFullscreen();
    }
  } catch (e) {
    /* 没有用户手势 / 被浏览器拒绝：设置照样发给引擎 */
  }
  await store.setSettings({ fullscreen: want });
}

/* ---------------- 文本输入 ---------------- */

tf.onInput = (v) => {
  if (ui.field) ui.draft[ui.field] = v;
};

tf.onSubmit = () => {
  const id = ui.field;
  if (id === 'loginName' || id === 'loginPass') dispatch('login');
  else if (id === 'room') dispatch('join');
  tf.blur();
};

tf.onBlur = () => {
  ui.field = null;
};

function openField(p) {
  ui.field = p.id;
  const c = rd.toClient(p.x, p.y);
  tf.focus(
    p.id,
    { x: c.x, y: c.y, w: p.w * rd.scale, h: p.h * rd.scale },
    ui.draft[p.id] || '',
    p.secret
  );
}

/* ---------------- 动作分发 ---------------- */

async function dispatch(type, payload) {
  const scr = store.screen;
  switch (type) {
    case 'retry':
      await store.refresh();
      break;
    case 'continue':
      await store.load();
      break;
    case 'new':
      await store.newGame(payload);
      break;
    case 'advance':
      await store.advance();
      break;
    case 'storyAdvance': {
      const tw = ui.tw;
      if (tw && !tw.done) {
        tw.shown = tw.chars.length;
        tw.done = true;
      } else {
        await store.advance();
      }
      break;
    }
    case 'choose':
      await store.choose(payload);
      break;
    case 'play':
      await store.play(payload);
      break;
    case 'endturn':
      if (scr === 'battle') await store.endTurn();
      break;
    case 'settings':
      await store.setSettings(payload || {});
      break;
    case 'volume':
      setVolume(payload);
      return;
    case 'fullscreen':
      await toggleFullscreen();
      return;
    case 'save': {
      const r = await store.save();
      if (r && r.note) toast(r.note);          // 引擎给的已翻译提示
      else if (r && r.path) toast(r.path);
      else if (r && r.ok) toast(t(store.state, 'ui.saved'));
      break;
    }
    case 'load':
      await store.load();
      break;
    case 'login':
      await store.login(ui.draft.loginName, ui.draft.loginPass);
      tf.blur();
      break;
    case 'logout':
      await store.logout();
      break;
    case 'join':
      await store.join(ui.draft.room);
      tf.blur();
      break;
    case 'leave':
      await store.leave();
      break;
    case 'goto':
      await store.goto(payload);
      break;
    case 'back':
      await goBack();
      break;
    case 'activate': {
      const list = rd.focusables;
      if (!list.length) break;
      const r = list[clamp(ui.focus, 0, list.length - 1)];
      if (r && r.onClick) await r.onClick();
      break;
    }
    case 'focusMove':
      moveFocus(payload);
      break;
    case 'digit':
      await onDigit(payload);
      break;
    case 'field':
      openField(payload);
      break;
    case 'blurField':
      tf.blur();
      break;
    default:
      break;
  }
  syncDoc();
}

async function goBack() {
  const scr = store.screen;
  if (
    scr === 'settings' || scr === 'codex' || scr === 'achievements' ||
    scr === 'online' || scr === 'mode' || scr === 'gameover' || scr === 'victory'
  ) {
    await store.goto('title');
  }
}

function moveFocus(dir) {
  const list = rd.focusables;
  if (!list.length) return;
  ui.focus = (ui.focus + dir + list.length) % list.length;
}

async function onDigit(d) {
  const scr = store.screen;
  const s = store.state || {};
  if (scr === 'battle' && s.battle && Array.isArray(s.battle.hand)) {
    const c = s.battle.hand[d - 1];
    if (c && c.canPlay !== false) await store.play(c.index == null ? d - 1 : c.index);
  } else if (scr === 'reward' && s.reward && Array.isArray(s.reward.cards)) {
    if (d - 1 < s.reward.cards.length) await store.choose(d - 1);
  } else if (scr === 'mode') {
    if (d === 1 || d === 2) await store.newGame(d === 1 ? 'dev' : 'prod');
  }
}

/* ---------------- 文档同步 ---------------- */

function syncDoc() {
  const s = store.state;
  const title = s && ((s.scene && s.scene.title) || (Array.isArray(s.news) && s.news[0]));
  document.title = typeof title === 'string' ? title : '';
  document.documentElement.lang = langTag(s ? s.lang : 0);
}

/* ---------------- 主循环 ---------------- */

let last = (typeof performance !== 'undefined' ? performance.now() : Date.now());
let lastPoll = 0;

function maybePoll(now) {
  if (store.screen !== 'online') return;
  const a = store.state && store.state.account;
  if (!a || !a.online) return;
  if (store.busy) return;
  if (now - lastPoll < 3000) return;
  lastPoll = now;
  store.refresh();
}

function frame(now) {
  const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
  last = now;
  ui.dt = dt;
  ui.time += dt;

  const scr = store.screen;
  if (scr !== ui.lastScreen) {
    ui.lastScreen = scr;
    ui.focus = 0;
  }

  rd.begin();
  drawScreen(rd, store, ui, dispatch);
  drawOverlays(rd, store, ui, dispatch);
  rd.end();

  maybePoll(now);
  requestAnimationFrame(frame);
}

/* ---------------- 尺寸 / DPI ---------------- */

window.addEventListener('resize', () => rd.resize());
window.addEventListener('orientationchange', () => setTimeout(() => rd.resize(), 150));

let dprQuery = null;

function onDprChange() {
  rd.resize();
  watchDpr();
}

function watchDpr() {
  if (typeof window.matchMedia !== 'function') return;
  if (dprQuery && dprQuery.removeEventListener) dprQuery.removeEventListener('change', onDprChange);
  dprQuery = window.matchMedia('(resolution: ' + (window.devicePixelRatio || 1) + 'dppx)');
  if (dprQuery.addEventListener) dprQuery.addEventListener('change', onDprChange);
}

watchDpr();

/* ---------------- 启动 ---------------- */

const input = new Input(canvas, rd, store, ui, dispatch);
void input;

store.boot().then(syncDoc).catch(() => {});
requestAnimationFrame(frame);

// 调试句柄：浏览器控制台里可以直接看 store.state、手动 dispatch
if (typeof window !== 'undefined') {
  window.__diaoxie = { store, ui, rd, tf, dispatch, frame };
}

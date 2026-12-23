// 屏幕：每个 state.screen 画什么、哪些地方能点。
// 这里的所有文字都来自 state（见 i18n.js 的解析优先级）。

import { W, H, C, FONT_ZH, FONT_MONO, crabHue } from './theme.js';
import { t, langLabel } from './i18n.js';
import {
  clamp, text, measure, wrapText, drawLines, roundRect, hexA,
  neonPanel, hline, drawProgress, drawScrollbar, drawButton, drawSlider,
  drawCoin, drawShield, drawEnergyPip, drawCheck, drawSword, drawHeart,
  drawKeycap, drawCrab, drawFlag, drawGrid, drawBubbles, drawGlitchText,
} from './render.js';

const PAD = 36;
const HEAD = 58;

/* ============================ 小工具 ============================ */

function hash(str) {
  const s = String(str == null ? '' : str);
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
  return Math.abs(h);
}

function tOf(store, key, index) {
  return t(store.state, key, index);
}

/** 登记一个按钮并画出来 */
function button(rd, ui, o) {
  const r = rd.add({
    id: o.id,
    x: o.x, y: o.y, w: o.w, h: o.h,
    label: o.label, sub: o.sub, style: o.style,
    disabled: !!o.disabled,
    focusable: o.focusable,
    rad: o.rad,
    onClick: o.onClick,
  });
  drawButton(rd.ctx, r, { hover: ui.hover, press: ui.press, focused: ui.focus }, o);
  return r;
}

function newsOf(state, i) {
  const n = state && state.news;
  return Array.isArray(n) && typeof n[i] === 'string' ? n[i] : '';
}

/** 顶栏：logo + 标题 + 章节 / 生命 / 金币 */
function header(rd, ui, store, title) {
  const ctx = rd.ctx;
  const s = store.state || {};
  ctx.save();
  ctx.fillStyle = 'rgba(4,8,16,0.78)';
  ctx.fillRect(0, 0, W, HEAD);
  hline(ctx, 0, HEAD, W, C.cyan, 0.35);

  drawCrab(ctx, PAD + 14, HEAD / 2, 15, { hue: 190, t: ui.time, legs: 3, claw: 0.8 });
  if (title) {
    text(ctx, title, PAD + 40, HEAD / 2 + 1, {
      size: 20, weight: '700', color: C.text, baseline: 'middle', glow: 10, glowColor: C.cyan, maxWidth: 420,
    });
  }

  let x = W - PAD;
  const coins = String(s.coins == null ? 0 : s.coins);
  const cw = measure(ctx, coins, 18, FONT_MONO, '700');
  text(ctx, coins, x, HEAD / 2 + 1, {
    size: 18, font: FONT_MONO, weight: '700', color: C.amber, align: 'right', baseline: 'middle',
  });
  drawCoin(ctx, x - cw - 14, HEAD / 2, 9);
  x -= cw + 46;

  const hpW = 150;
  const hp = s.hp == null ? 0 : s.hp;
  const maxHp = s.maxHp || 1;
  drawProgress(ctx, x - hpW, HEAD / 2 - 9, hpW, 18, hp / maxHp, C.green);
  text(ctx, hp + '/' + maxHp, x - hpW / 2, HEAD / 2 + 1, {
    size: 12, font: FONT_MONO, color: C.text, align: 'center', baseline: 'middle',
  });
  x -= hpW + 26;

  const ch = tOf(store, 'ui.chapter') + ' ' + (s.chapter == null ? 1 : s.chapter);
  const chw = measure(ctx, ch, 14, FONT_ZH, '700') + 22;
  roundRect(ctx, x - chw, HEAD / 2 - 13, chw, 26, 6);
  ctx.fillStyle = hexA(C.violet, 0.15);
  ctx.fill();
  ctx.strokeStyle = hexA(C.violet, 0.6);
  ctx.lineWidth = 1.5;
  ctx.stroke();
  text(ctx, ch, x - chw / 2, HEAD / 2 + 1, {
    size: 14, weight: '700', color: C.violet, align: 'center', baseline: 'middle',
  });
  ctx.restore();
}

/** 键盘提示条（只有键名，没有文案） */
function keyHints(rd, ui, keys) {
  const ctx = rd.ctx;
  let x = PAD;
  const y = H - 34;
  for (const k of keys) {
    x += drawKeycap(ctx, x, y, k, { size: 11 }) + 10;
  }
}

/** 滚动容器：登记命中区 + 画滚动条 */
function scrollArea(rd, ui, o) {
  const ctx = rd.ctx;
  const cur = ui.scroll[o.key] || 0;
  const max = Math.max(0, o.contentH - o.h);
  ui.scroll[o.key] = clamp(cur, 0, max);
  rd.add({
    id: o.id,
    x: o.x, y: o.y, w: o.w, h: o.h,
    focusable: false,
    scrollKey: o.key,
    scrollMax: max,
    onClick: null,
  });
  drawScrollbar(ctx, o.x + o.w + 6, o.y, o.h, o.h, o.contentH, ui.scroll[o.key], o.color);
  return ui.scroll[o.key];
}

function clipRect(ctx, x, y, w, h) {
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
}

/** 旗帜：state.flags / scene.flags 给了就画。streamer 为真时一律纯白旗。 */
function drawFlags(rd, ui, store, flags, area) {
  if (!Array.isArray(flags) || !flags.length) return;
  const ctx = rd.ctx;
  const streamer = !!(store.state && store.state.streamer);
  const fw = 110;
  const fh = 76;
  const gap = 20;
  const totalW = flags.length * fw + (flags.length - 1) * gap;
  let x = area.x + (area.w - totalW) / 2;
  const baseY = area.y + area.h;
  for (const f of flags) {
    // white / name 都是服务器算好的（主播模式已经在引擎那边应用过）
    const white = f && f.white != null ? !!f.white : streamer;
    const id = f && (f.painter || f.id) ? f.painter || f.id : 'white';
    const px = f && typeof f.x === 'number' ? area.x + f.x * area.w : x;
    const py = f && typeof f.y === 'number' ? area.y + f.y * area.h : baseY;
    drawFlag(ctx, px, py, fw, fh, { streamer: white, id, t: ui.time, phase: px * 0.01 });
    if (f && f.name) {
      text(ctx, f.name, px + fw / 2, py + 20, { size: 12, color: C.textDim, align: 'center', maxWidth: fw + 20 });
    }
    x += fw + gap;
  }
}

/* ============================ 各屏幕 ============================ */

function drawTitle(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  drawGrid(ctx, ui.time);
  drawBubbles(ctx, ui.time, 16);

  // 大螃蟹
  const cx = 330;
  const cy = 430;
  ctx.save();
  const g = ctx.createRadialGradient(cx, cy, 20, cx, cy, 240);
  g.addColorStop(0, 'rgba(255,62,165,0.18)');
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(cx - 260, cy - 260, 520, 520);
  ctx.restore();
  drawCrab(ctx, cx, cy, 150, { hue: 8, t: ui.time, legs: 4, claw: 1.15, phase: 0.4 });

  // 标题
  const title = s.title || tOf(store, 'ui.gameTitle');
  drawGlitchText(ctx, title, 780, 290, { size: 64, t: ui.time, align: 'center', spacing: 4 });
  const sub = s.tagline || newsOf(s, 1);
  if (sub) {
    text(ctx, sub, 780, 340, { size: 18, color: C.textDim, align: 'center', maxWidth: 620 });
  }

  // 三个按钮
  const bw = 340;
  const bx = 780 - bw / 2;
  button(rd, ui, {
    id: 'continue', x: bx, y: 396, w: bw, h: 58,
    label: tOf(store, 'ui.continue'), style: 'primary',
    onClick: () => dispatch('continue'),
  });
  button(rd, ui, {
    id: 'newgame', x: bx, y: 466, w: bw, h: 58,
    label: tOf(store, 'ui.newGame'), style: 'amber',
    onClick: () => dispatch('goto', 'mode'),
  });
  button(rd, ui, {
    id: 'titlesettings', x: bx, y: 536, w: bw, h: 58,
    label: tOf(store, 'ui.settings'), style: 'normal',
    onClick: () => dispatch('goto', 'settings'),
  });

  // 底部消息滚动条（服务器给的 news）
  const news = Array.isArray(s.news) ? s.news.filter((x) => typeof x === 'string' && x) : [];
  if (news.length) {
    const line = news.join('   ·   ');
    const w = measure(ctx, line, 14, FONT_MONO);
    const span = W + w;
    const off = (ui.time * 60) % span;
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, H - 80, W, 30);
    ctx.clip();
    text(ctx, line, W - off, H - 60, { size: 14, font: FONT_MONO, color: hexA(C.cyan, 0.55) });
    text(ctx, line, W - off + span, H - 60, { size: 14, font: FONT_MONO, color: hexA(C.cyan, 0.55) });
    ctx.restore();
  }
  keyHints(rd, ui, ['SPACE', 'S']);
}

function drawMode(rd, ui, store, dispatch) {
  const s = store.state || {};
  header(rd, ui, store, tOf(store, 'ui.newGame'));

  const modes = Array.isArray(s.modes) && s.modes.length
    ? s.modes
    : [
        { id: 'dev', name: tOf(store, 'ui.dev'), desc: tOf(store, 'ui.modeDevDesc') },
        { id: 'prod', name: tOf(store, 'ui.prod'), desc: tOf(store, 'ui.modeProdDesc') },
      ];

  const cw = 460;
  const ch = 380;
  const gap = 60;
  const x0 = (W - (cw * modes.length + gap * (modes.length - 1))) / 2;
  const y0 = 180;

  modes.forEach((m, i) => {
    const x = x0 + i * (cw + gap);
    const id = m.id === 'prod' ? 'prod' : 'dev';
    const color = id === 'prod' ? C.amber : C.cyan;
    const hover = ui.hover === 'mode:' + id;

    neonPanel(rd.ctx, x, y0, cw, ch, {
      color, glow: hover ? 24 : 12, lw: hover ? 3 : 2,
      fill: 'rgba(8,18,32,0.9)',
    });

    // 图标：开发环境画终端窗，生产环境画齿轮
    const icx = x + cw / 2;
    const icy = y0 + 110;
    if (id === 'dev') {
      roundRect(rd.ctx, icx - 70, icy - 46, 140, 92, 8);
      rd.ctx.fillStyle = 'rgba(56,245,255,0.08)';
      rd.ctx.fill();
      rd.ctx.strokeStyle = color;
      rd.ctx.lineWidth = 2.5;
      rd.ctx.stroke();
      hline(rd.ctx, icx - 70, icy - 22, 140, color, 0.6);
      for (let k = 0; k < 3; k++) {
        rd.ctx.beginPath();
        rd.ctx.arc(icx - 54 + k * 16, icy - 34, 4, 0, Math.PI * 2);
        rd.ctx.fillStyle = hexA(color, 0.8);
        rd.ctx.fill();
      }
      text(rd.ctx, '> _', icx, icy + 16, { size: 26, font: FONT_MONO, weight: '700', color, align: 'center', baseline: 'middle', glow: 12, glowColor: color });
    } else {
      const r = 46;
      rd.ctx.save();
      rd.ctx.translate(icx, icy);
      rd.ctx.rotate(ui.time * 0.6);
      rd.ctx.beginPath();
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * Math.PI * 2;
        const rr = k % 2 === 0 ? r : r * 0.72;
        const px = Math.cos(a) * rr;
        const py = Math.sin(a) * rr;
        if (k === 0) rd.ctx.moveTo(px, py);
        else rd.ctx.lineTo(px, py);
      }
      rd.ctx.closePath();
      rd.ctx.fillStyle = hexA(color, 0.15);
      rd.ctx.fill();
      rd.ctx.strokeStyle = color;
      rd.ctx.lineWidth = 2.5;
      rd.ctx.stroke();
      rd.ctx.beginPath();
      rd.ctx.arc(0, 0, r * 0.34, 0, Math.PI * 2);
      rd.ctx.stroke();
      rd.ctx.restore();
    }

    text(rd.ctx, m.name || '', x + cw / 2, y0 + 210, {
      size: 28, weight: '700', color: C.text, align: 'center', glow: 12, glowColor: color, maxWidth: cw - 40,
    });
    const desc = m.desc || '';
    const lines = wrapText(rd.ctx, desc, cw - 60, { size: 15 });
    drawLines(rd.ctx, lines.slice(0, 4), x + cw / 2, y0 + 252, 22, {
      size: 15, color: C.textDim, align: 'center',
    });

    const r = rd.add({
      id: 'mode:' + id, x, y: y0, w: cw, h: ch,
      focusable: true, style: id === 'prod' ? 'amber' : 'primary',
      onClick: () => dispatch('new', id),
    });
    // 底部提示条
    roundRect(rd.ctx, x + 40, y0 + ch - 52, cw - 80, 34, 8);
    rd.ctx.fillStyle = hexA(color, hover ? 0.28 : 0.14);
    rd.ctx.fill();
    rd.ctx.strokeStyle = hexA(color, 0.7);
    rd.ctx.lineWidth = 1.5;
    rd.ctx.stroke();
    text(rd.ctx, '▶', x + cw / 2, y0 + ch - 34, {
      size: 16, color, align: 'center', baseline: 'middle', glow: 10, glowColor: color,
    });
    void r;
  });

  keyHints(rd, ui, ['1', '2', 'ESC']);
}

function drawStory(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const sc = s.scene;
  drawGrid(ctx, ui.time * 0.5);

  if (!sc) {
    drawEmpty(rd, ui, store);
    return;
  }
  header(rd, ui, store, sc.title || '');

  const line = sc.line == null ? 0 : sc.line;
  const total = sc.total || 1;
  drawProgress(ctx, PAD, HEAD + 14, W - PAD * 2, 6, (line + 1) / total, C.magenta);
  text(ctx, line + 1 + ' / ' + total, W - PAD, HEAD + 34, {
    size: 13, font: FONT_MONO, color: C.textDim, align: 'right',
  });

  // 舞台上当前说话人
  const cast = Array.isArray(sc.cast) ? sc.cast : [];
  const speaker = cast.find((c) => c && c.id === sc.speaker);
  if (speaker) {
    const hue = crabHue(hash(speaker.id));
    const g = ctx.createRadialGradient(W / 2, 300, 20, W / 2, 300, 260);
    g.addColorStop(0, hexA(hslToHex(hue), 0.16));
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(W / 2 - 280, 40, 560, 520);
    drawCrab(ctx, W / 2, 300, 92, { hue, t: ui.time, legs: 4, claw: 1.05, phase: 0.7 });
  }

  // 对话框
  const dx = PAD;
  const dy = 430;
  const dw = W - PAD * 2;
  const dh = 168;
  neonPanel(ctx, dx, dy, dw, dh, { color: C.cyan, glow: 16, fill: 'rgba(6,14,26,0.9)' });

  if (sc.speakerName) {
    const pw = measure(ctx, sc.speakerName, 18, FONT_ZH, '700') + 44;
    roundRect(ctx, dx + 24, dy - 20, pw, 40, 8);
    ctx.fillStyle = 'rgba(6,14,26,0.98)';
    ctx.fill();
    ctx.strokeStyle = C.cyan;
    ctx.lineWidth = 2;
    ctx.shadowColor = C.cyan;
    ctx.shadowBlur = 12;
    ctx.stroke();
    ctx.shadowBlur = 0;
    text(ctx, sc.speakerName, dx + 24 + pw / 2, dy + 1, {
      size: 18, weight: '700', color: C.cyan, align: 'center', baseline: 'middle',
    });
  }

  // 打字机
  const key = (sc.id || '') + '#' + line;
  if (!ui.tw || ui.tw.key !== key) {
    ui.tw = { key, chars: Array.from(sc.text || ''), shown: 0, done: false, acc: 0 };
  }
  const tw = ui.tw;
  if (!tw.done) {
    tw.acc += (ui.dt || 0) * 46;
    const n = Math.min(tw.chars.length, Math.floor(tw.acc));
    if (n > tw.shown) tw.shown = n;
    if (tw.shown >= tw.chars.length) tw.done = true;
  }
  const shownText = tw.chars.slice(0, tw.shown).join('');
  const lines = wrapText(ctx, shownText, dw - 64, { size: 20 });
  drawLines(ctx, lines.slice(0, 4), dx + 32, dy + 52, 32, { size: 20, color: C.text });

  if (tw.done) {
    const blink = 0.4 + 0.6 * Math.abs(Math.sin(ui.time * 3));
    ctx.save();
    ctx.globalAlpha = blink;
    ctx.beginPath();
    ctx.moveTo(dx + dw - 40, dy + dh - 34);
    ctx.lineTo(dx + dw - 24, dy + dh - 34);
    ctx.lineTo(dx + dw - 32, dy + dh - 22);
    ctx.closePath();
    ctx.fillStyle = C.cyan;
    ctx.shadowColor = C.cyan;
    ctx.shadowBlur = 12;
    ctx.fill();
    ctx.restore();
  }

  // 点对话框 = 推进
  rd.add({
    id: 'dialog', x: dx, y: dy, w: dw, h: dh, focusable: false,
    onClick: () => dispatch('storyAdvance'),
  });

  // cast 列表
  const cw = 200;
  const gap = 14;
  const totalW = cast.length * cw + Math.max(0, cast.length - 1) * gap;
  let cx = (W - totalW) / 2;
  for (const c of cast) {
    if (!c) continue;
    const active = c.id === sc.speaker;
    neonPanel(ctx, cx, 604, cw, 72, {
      color: active ? C.amber : C.cyanDim,
      glow: active ? 16 : 4,
      lw: active ? 2 : 1.5,
      alpha: active ? 1 : 0.7,
      ticks: false,
    });
    drawCrab(ctx, cx + 40, 640, 26, {
      hue: crabHue(hash(c.id)), t: ui.time, silhouette: !active, phase: hash(c.id) % 10,
    });
    text(ctx, c.name || '', cx + 76, 632, {
      size: 16, weight: '700', color: active ? C.amber : C.text, baseline: 'middle', maxWidth: cw - 90,
    });
    if (c.scale != null) {
      text(ctx, 'x' + c.scale, cx + 76, 656, { size: 11, font: FONT_MONO, color: C.textFaint, baseline: 'middle' });
    }
    cx += cw + gap;
  }

  // 墙上的旗子：画在舞台右上角，white / name 都由服务器给
  const sceneId = (sc && sc.id) || '';
  if (sceneId.indexOf('altar') === 0) {
    drawFlags(rd, ui, store, s.flags || sc.flags, { x: W - 560, y: HEAD + 20, w: 540, h: 118 });
  }
  keyHints(rd, ui, ['SPACE', 'ENTER', 'S']);
}

function drawBattle(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const b = s.battle;
  header(rd, ui, store, tOf(store, 'ui.turn') + ' ' + (b ? b.turn : 1));
  if (!b) {
    drawEmpty(rd, ui, store);
    return;
  }

  /* ---- 玩家 ---- */
  const px = 60;
  const py = 110;
  const pw = 360;
  const ph = 300;
  neonPanel(ctx, px, py, pw, ph, { color: C.cyan, glow: 12 });
  drawCrab(ctx, px + pw / 2, py + 110, 62, { hue: 190, t: ui.time, legs: 4, claw: 1.05, phase: 0.2 });
  drawHeart(ctx, px + 15, py + 21, 7, C.red);
  text(ctx, tOf(store, 'ui.hp'), px + 30, py + 26, { size: 14, color: C.textDim });
  drawProgress(ctx, px + 24, py + 40, pw - 48, 22, b.playerHp / (b.playerMax || 1), C.green);
  text(ctx, b.playerHp + '/' + b.playerMax, px + pw / 2, py + 52, {
    size: 14, font: FONT_MONO, weight: '700', color: C.text, align: 'center', baseline: 'middle',
  });
  if (b.playerBlock > 0) {
    drawShield(ctx, px + 40, py + 100, 16, C.cyan);
    text(ctx, String(b.playerBlock), px + 66, py + 101, {
      size: 20, font: FONT_MONO, weight: '700', color: C.cyan, baseline: 'middle',
    });
  }
  // 能量
  text(ctx, tOf(store, 'ui.energy'), px + 24, py + 150, { size: 14, color: C.textDim });
  const maxE = b.maxEnergy || 1;
  for (let i = 0; i < maxE; i++) {
    drawEnergyPip(ctx, px + 40 + i * 34, py + 190, 12, i < b.energy, C.amber);
  }
  text(ctx, b.energy + '/' + b.maxEnergy, px + pw - 24, py + 190, {
    size: 16, font: FONT_MONO, weight: '700', color: C.amber, align: 'right', baseline: 'middle',
  });

  /* ---- 敌人 ---- */
  const ex = W - 60 - 365;
  const ey = 110;
  const ew = 365;
  const eh = 300;
  neonPanel(ctx, ex, ey, ew, eh, { color: C.red, glow: 12 });
  drawCrab(ctx, ex + ew / 2, ey + 110, 62, { hue: 350, t: ui.time, legs: 4, claw: 1.15, phase: 1.3 });
  text(ctx, b.enemyName || '', ex + 24, ey + 26, {
    size: 16, weight: '700', color: C.red, maxWidth: ew - 48,
  });
  drawProgress(ctx, ex + 24, ey + 40, ew - 48, 22, b.enemyHp / (b.enemyMax || 1), C.red);
  text(ctx, b.enemyHp + '/' + b.enemyMax, ex + ew / 2, ey + 52, {
    size: 14, font: FONT_MONO, weight: '700', color: C.text, align: 'center', baseline: 'middle',
  });
  if (b.enemyBlock > 0) {
    drawShield(ctx, ex + 40, ey + 100, 16, C.cyan);
    text(ctx, String(b.enemyBlock), ex + 66, ey + 101, {
      size: 20, font: FONT_MONO, weight: '700', color: C.cyan, baseline: 'middle',
    });
  }
  // 意图
  const intent = String(b.intent || '');
  const iw = measure(ctx, intent, 18, FONT_ZH, '700') + 64;
  roundRect(ctx, ex + ew - 24 - iw, ey + 150, iw, 40, 8);
  ctx.fillStyle = hexA(C.red, 0.16);
  ctx.fill();
  ctx.strokeStyle = hexA(C.red, 0.8);
  ctx.lineWidth = 1.5;
  ctx.stroke();
  if (/attack/i.test(intent)) drawSword(ctx, ex + ew - 24 - iw + 22, ey + 170, 10, C.red);
  else drawShield(ctx, ex + ew - 24 - iw + 22, ey + 170, 10, C.amber);
  text(ctx, intent, ex + ew - 24 - iw + 40, ey + 171, {
    size: 18, weight: '700', color: C.text, baseline: 'middle', maxWidth: iw - 50,
  });

  /* ---- 中间：回合 + 日志 ---- */
  text(ctx, String(b.turn), W / 2, 200, {
    size: 72, font: FONT_MONO, weight: '700', color: hexA(C.cyan, 0.25), align: 'center', baseline: 'middle',
  });
  const log = Array.isArray(s.log) ? s.log.slice(-3) : [];
  drawLines(ctx, log, W / 2, 300, 26, { size: 15, color: C.textDim, align: 'center' });

  /* ---- 手牌 ---- */
  const hand = Array.isArray(b.hand) ? b.hand : [];
  const cw = 186;
  const chh = 180;
  const gap = 12;
  const totalW = hand.length * cw + Math.max(0, hand.length - 1) * gap;
  let cx = 40 + (978 - totalW) / 2;
  const cy = 500;
  hand.forEach((card, i) => {
    const x = cx + i * (cw + gap);
    const hover = ui.hover === 'card:' + i;
    drawCard(ctx, x, cy - (hover ? 14 : 0), cw, chh, card, {
      hover, index: i, time: ui.time, state: s,
    });
    rd.add({
      id: 'card:' + i, x, y: cy - 14, w: cw, h: chh + 14,
      focusable: true,
      disabled: card.canPlay === false,
      onClick: () => dispatch('play', card.index == null ? i : card.index),
    });
  });

  /* ---- 结束回合 ---- */
  button(rd, ui, {
    id: 'endturn', x: 1040, y: 560, w: 200, h: 84,
    label: tOf(store, 'ui.endTurn'), style: 'amber', size: 22,
    onClick: () => dispatch('endturn'),
  });

  keyHints(rd, ui, ['1-9', 'E', 'S']);
}

function drawCard(ctx, x, y, w, h, card, o) {
  const opt = o || {};
  const playable = card.canPlay !== false;
  const color = playable ? C.cyan : C.textDim;
  neonPanel(ctx, x, y, w, h, {
    color,
    glow: opt.hover ? 20 : 8,
    lw: opt.hover ? 2.5 : 1.5,
    alpha: playable ? 1 : 0.55,
    fill: playable ? 'rgba(10,26,42,0.94)' : 'rgba(10,14,22,0.88)',
    ticks: false,
  });

  // 费用
  ctx.save();
  ctx.beginPath();
  ctx.arc(x + 28, y + 28, 18, 0, Math.PI * 2);
  ctx.fillStyle = playable ? hexA(C.amber, 0.92) : 'rgba(255,255,255,0.1)';
  ctx.shadowColor = C.amber;
  ctx.shadowBlur = playable ? 12 : 0;
  ctx.fill();
  ctx.restore();
  text(ctx, String(card.cost == null ? 0 : card.cost), x + 28, y + 29, {
    size: 18, font: FONT_MONO, weight: '700', color: playable ? '#04121a' : C.textDim,
    align: 'center', baseline: 'middle',
  });

  // 名字
  const nameLines = wrapText(ctx, card.name || '', w - 24, { size: 16, weight: '700' });
  drawLines(ctx, nameLines.slice(0, 2), x + 12, y + 66, 20, {
    size: 16, weight: '700', color: playable ? C.text : C.textDim,
  });

  // 描述
  const bodyLines = wrapText(ctx, card.text || '', w - 24, { size: 13 });
  drawLines(ctx, bodyLines.slice(0, 4), x + 12, y + 116, 17, {
    size: 13, color: playable ? C.textDim : C.textFaint,
  });

  // 底部数值
  let ix = x + 18;
  if (card.damage) {
    drawSword(ctx, ix + 8, y + h - 24, 9, playable ? C.red : C.textFaint);
    text(ctx, String(card.damage), ix + 22, y + h - 23, {
      size: 14, font: FONT_MONO, weight: '700', color: playable ? C.red : C.textFaint, baseline: 'middle',
    });
    ix += 58;
  }
  if (card.block) {
    drawShield(ctx, ix + 8, y + h - 24, 9, playable ? C.cyan : C.textFaint);
    text(ctx, String(card.block), ix + 22, y + h - 23, {
      size: 14, font: FONT_MONO, weight: '700', color: playable ? C.cyan : C.textFaint, baseline: 'middle',
    });
  }

  if (!playable) {
    ctx.save();
    ctx.globalAlpha = 0.5;
    ctx.strokeStyle = hexA(C.red, 0.5);
    ctx.lineWidth = 1;
    for (let k = -h; k < w; k += 12) {
      ctx.beginPath();
      ctx.moveTo(x + k, y + h);
      ctx.lineTo(x + k + h, y);
      ctx.stroke();
    }
    ctx.restore();
    text(ctx, t(opt.state, 'ui.cannotPlay'), x + w / 2, y + h - 24, {
      size: 12, color: hexA(C.red, 0.8), align: 'center', baseline: 'middle',
    });
  }
}

function drawReward(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const rw = s.reward;
  header(rd, ui, store, tOf(store, 'ui.reward'));
  if (!rw) {
    drawEmpty(rd, ui, store);
    return;
  }

  drawCoin(ctx, W / 2 - 60, 130, 16);
  text(ctx, String(rw.coins == null ? 0 : rw.coins), W / 2 - 34, 131, {
    size: 28, font: FONT_MONO, weight: '700', color: C.amber, baseline: 'middle', glow: 14, glowColor: C.amber,
  });
  text(ctx, tOf(store, 'ui.pickCard'), W / 2, 180, {
    size: 18, color: C.textDim, align: 'center',
  });

  const cards = Array.isArray(rw.cards) ? rw.cards : [];
  const cw = 280;
  const chh = 360;
  const gap = 40;
  const totalW = cards.length * cw + Math.max(0, cards.length - 1) * gap;
  const x0 = (W - totalW) / 2;
  cards.forEach((card, i) => {
    const x = x0 + i * (cw + gap);
    const y = 220;
    const hover = ui.hover === 'reward:' + i;
    drawCard(ctx, x, y - (hover ? 10 : 0), cw, chh, card, { hover, time: ui.time, state: s });
    rd.add({
      id: 'reward:' + i, x, y: y - 10, w: cw, h: chh + 10,
      focusable: true,
      onClick: () => dispatch('choose', i),
    });
  });

  keyHints(rd, ui, ['1', '2', '3']);
}

function drawCodex(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const cx = s.codex;
  header(rd, ui, store, tOf(store, 'ui.codex'));
  if (!cx) {
    drawEmpty(rd, ui, store);
    return;
  }

  const seen = cx.seen == null ? 0 : cx.seen;
  const caught = cx.caught == null ? 0 : cx.caught;
  const total = cx.total == null ? 0 : cx.total;
  text(ctx, tOf(store, 'ui.seen') + ' ' + seen + '/' + total, PAD, HEAD + 30, {
    size: 15, color: C.textDim,
  });
  text(ctx, tOf(store, 'ui.caught') + ' ' + caught + '/' + total, PAD + 220, HEAD + 30, {
    size: 15, color: C.green,
  });

  const entries = Array.isArray(cx.entries) ? cx.entries : [];
  const cols = 6;
  const cw = 190;
  const chh = 132;
  const gap = 12;
  const rows = Math.max(1, Math.ceil(entries.length / cols));
  const contentH = rows * chh + (rows - 1) * gap;
  const ax = PAD;
  const ay = HEAD + 50;
  const aw = W - PAD * 2;
  const ah = H - ay - 56;

  const off = scrollArea(rd, ui, {
    id: 'codexScroll', key: 'codex', x: ax, y: ay, w: aw, h: ah, contentH, color: C.green,
  });

  clipRect(ctx, ax, ay, aw, ah);
  ctx.translate(0, -off);
  entries.forEach((e, i) => {
    const col = i % cols;
    const row = Math.floor(i / cols);
    const x = ax + col * (cw + gap);
    const y = ay + row * (chh + gap);
    const isSeen = !!e.seen;
    const isCaught = !!e.caught;
    const hue = crabHue(i);
    neonPanel(ctx, x, y, cw, chh, {
      color: isCaught ? C.green : isSeen ? C.cyan : C.textFaint,
      glow: isCaught ? 16 : 6,
      lw: isCaught ? 2 : 1.2,
      alpha: isSeen ? 1 : 0.7,
      ticks: false,
    });
    drawCrab(ctx, x + cw / 2, y + chh * 0.44, 30, {
      hue, t: ui.time, silhouette: !isSeen, alpha: isSeen ? 1 : 0.45, phase: i,
    });
    const name = isSeen ? e.name || '' : tOf(store, 'ui.hidden');
    text(ctx, name, x + cw / 2, y + chh - 26, {
      size: 14, weight: '700', align: 'center', maxWidth: cw - 16,
      color: isCaught ? C.green : isSeen ? C.text : C.textFaint,
    });
    if (isCaught) drawCheck(ctx, x + cw - 20, y + 20, 8, C.green);
  });
  ctx.restore();

  keyHints(rd, ui, ['ESC', 'S']);
}

function drawAchievements(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const ac = s.achievements;
  header(rd, ui, store, tOf(store, 'ui.achievements'));
  if (!ac) {
    drawEmpty(rd, ui, store);
    return;
  }

  const done = ac.done == null ? 0 : ac.done;
  const total = ac.total == null ? 0 : ac.total;
  text(ctx, done + '/' + total, W - PAD, HEAD + 30, {
    size: 15, font: FONT_MONO, color: C.green, align: 'right',
  });

  const entries = Array.isArray(ac.entries) ? ac.entries : [];
  const ax = PAD;
  const ay = HEAD + 50;
  const aw = W - PAD * 2;
  const ah = H - ay - 56;
  const rh = 56;
  const gap = 10;
  const contentH = entries.length * rh + Math.max(0, entries.length - 1) * gap;

  const off = scrollArea(rd, ui, {
    id: 'achScroll', key: 'ach', x: ax, y: ay, w: aw, h: ah, contentH, color: C.green,
  });

  clipRect(ctx, ax, ay, aw, ah);
  ctx.translate(0, -off);
  entries.forEach((e, i) => {
    const y = ay + i * (rh + gap);
    const isDone = !!e.done;
    neonPanel(ctx, ax, y, aw, rh, {
      color: isDone ? C.green : C.textFaint,
      glow: isDone ? 10 : 3,
      lw: 1.5,
      alpha: isDone ? 1 : 0.75,
      ticks: false,
    });
    roundRect(ctx, ax + 16, y + rh / 2 - 11, 22, 22, 5);
    ctx.fillStyle = isDone ? hexA(C.green, 0.25) : 'rgba(255,255,255,0.05)';
    ctx.fill();
    ctx.strokeStyle = isDone ? C.green : hexA(C.textFaint, 0.8);
    ctx.lineWidth = 2;
    ctx.stroke();
    if (isDone) drawCheck(ctx, ax + 27, y + rh / 2, 8, C.green);

    text(ctx, e.name || '', ax + 56, y + 21, {
      size: 16, weight: '700', color: isDone ? C.text : C.textDim, baseline: 'middle', maxWidth: aw - 120,
    });
    text(ctx, e.desc || '', ax + 56, y + 41, {
      size: 13, color: C.textFaint, baseline: 'middle', maxWidth: aw - 120,
    });
  });
  ctx.restore();

  keyHints(rd, ui, ['ESC', 'S']);
}

function drawField(rd, ui, store, dispatch, o) {
  const ctx = rd.ctx;
  const active = ui.field === o.id;
  const val = ui.draft[o.id] || '';
  neonPanel(ctx, o.x, o.y, o.w, o.h, {
    color: active ? C.amber : C.cyan,
    glow: active ? 14 : 4,
    lw: active ? 2 : 1,
    ticks: false,
    fill: 'rgba(4,10,20,0.92)',
  });
  // 空的时候把标签当占位符画在框里，省掉一行竖向空间
  const shown = val ? (o.secret ? '•'.repeat(val.length) : val) : o.label;
  text(ctx, shown, o.x + 12, o.y + o.h / 2 + 1, {
    size: 16, color: val ? C.text : hexA(C.textFaint, 0.85), baseline: 'middle', maxWidth: o.w - 28,
  });
  if (active && Math.sin(ui.time * 6) > -0.2) {
    const caretText = val ? (o.secret ? '•'.repeat(val.length) : val) : '';
    const tw = measure(ctx, caretText, 16, FONT_ZH);
    ctx.save();
    ctx.fillStyle = C.amber;
    ctx.fillRect(o.x + 12 + Math.min(tw, o.w - 30), o.y + 10, 2, o.h - 20);
    ctx.restore();
  }
  rd.add({
    id: o.id, x: o.x, y: o.y, w: o.w, h: o.h, focusable: true,
    onClick: () => dispatch('field', { id: o.id, x: o.x, y: o.y, w: o.w, h: o.h, secret: !!o.secret }),
  });
}

function drawSettings(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  header(rd, ui, store, tOf(store, 'ui.settings'));

  const LX = 60;
  const LW = 560;
  const RX = 660;
  const RW = 560;

  /* ---- 左列 ---- */
  text(ctx, tOf(store, 'ui.lang'), LX, 104, { size: 15, color: C.textDim });
  for (let i = 0; i < 3; i++) {
    button(rd, ui, {
      id: 'lang:' + i, x: LX + i * 188, y: 118, w: 176, h: 48,
      label: langLabel(s, i), style: s.lang === i ? 'primary' : 'ghost', size: 16,
      onClick: () => dispatch('settings', { lang: i }),
    });
  }

  text(ctx, tOf(store, 'ui.streamer'), LX, 200, { size: 15, color: C.textDim });
  button(rd, ui, {
    id: 'streamer', x: LX, y: 214, w: LW, h: 56,
    label: tOf(store, 'ui.streamer') + '：' + (s.streamer ? tOf(store, 'ui.on') : tOf(store, 'ui.off')),
    sub: s.streamer ? tOf(store, 'ui.streamerOn') : tOf(store, 'ui.streamerOff'),
    style: s.streamer ? 'amber' : 'ghost', size: 17, subSize: 12,
    onClick: () => dispatch('settings', { streamer: !s.streamer }),
  });

  text(ctx, tOf(store, 'ui.difficulty'), LX, 330, { size: 15, color: C.textDim });
  button(rd, ui, {
    id: 'diff:dev', x: LX, y: 344, w: 270, h: 48,
    label: tOf(store, 'ui.dev'), style: s.difficulty === 'dev' ? 'primary' : 'ghost', size: 16,
    onClick: () => dispatch('settings', { difficulty: 'dev' }),
  });
  button(rd, ui, {
    id: 'diff:prod', x: LX + 290, y: 344, w: 270, h: 48,
    label: tOf(store, 'ui.prod'), style: s.difficulty === 'prod' ? 'primary' : 'ghost', size: 16,
    onClick: () => dispatch('settings', { difficulty: 'prod' }),
  });

  text(ctx, tOf(store, 'ui.volume'), LX, 424, { size: 15, color: C.textDim });
  const vol = s.volume == null ? 80 : s.volume;
  drawSlider(ctx, LX, 460, 420, vol / 100, { color: C.cyan });
  text(ctx, String(vol), LX + 440, 461, {
    size: 18, font: FONT_MONO, weight: '700', color: C.cyan, baseline: 'middle',
  });
  rd.add({
    id: 'volume', x: LX - 16, y: 436, w: 452, h: 48, focusable: false,
    onDrag: (lx) => {
      const v = Math.round(clamp((lx - LX) / 420, 0, 1) * 100);
      dispatch('volume', v);
    },
    onClick: null,
  });

  text(ctx, tOf(store, 'ui.fullscreen'), LX, 510, { size: 15, color: C.textDim });
  button(rd, ui, {
    id: 'fullscreen', x: LX, y: 524, w: 270, h: 48,
    label: tOf(store, 'ui.fullscreen') + '：' + (s.fullscreen ? tOf(store, 'ui.on') : tOf(store, 'ui.off')),
    style: s.fullscreen ? 'primary' : 'ghost', size: 16,
    onClick: () => dispatch('fullscreen'),
  });

  /* ---- 右列 ---- */
  text(ctx, tOf(store, 'ui.save'), RX, 104, { size: 15, color: C.textDim });
  button(rd, ui, {
    id: 'save', x: RX, y: 118, w: 270, h: 48, label: tOf(store, 'ui.save'), style: 'green', size: 16,
    onClick: () => dispatch('save'),
  });
  button(rd, ui, {
    id: 'load', x: RX + 290, y: 118, w: 270, h: 48, label: tOf(store, 'ui.load'), style: 'normal', size: 16,
    onClick: () => dispatch('load'),
  });

  const acct = s.account || {};
  text(ctx, tOf(store, 'ui.login'), RX, 200, { size: 15, color: C.textDim });
  drawField(rd, ui, store, dispatch, {
    id: 'loginName', x: RX, y: 214, w: RW, h: 44, label: tOf(store, 'ui.name'),
  });
  drawField(rd, ui, store, dispatch, {
    id: 'loginPass', x: RX, y: 288, w: RW, h: 44, label: tOf(store, 'ui.password'), secret: true,
  });
  if (acct.online) {
    button(rd, ui, {
      id: 'logout', x: RX, y: 356, w: 270, h: 48, label: tOf(store, 'ui.logout'), style: 'danger', size: 16,
      onClick: () => dispatch('logout'),
    });
    text(ctx, (acct.name || '') + '  ·  #' + (acct.token == null ? 0 : acct.token), RX + 290, 381, {
      size: 14, font: FONT_MONO, color: C.green, baseline: 'middle', maxWidth: RW - 290,
    });
  } else {
    button(rd, ui, {
      id: 'login', x: RX, y: 356, w: 270, h: 48, label: tOf(store, 'ui.login'), style: 'primary', size: 16,
      onClick: () => dispatch('login'),
    });
  }
  if (acct.error) {
    text(ctx, acct.error, RX, 424, { size: 13, color: C.red, maxWidth: RW });
  }

  text(ctx, tOf(store, 'ui.online'), RX, 456, { size: 15, color: C.textDim });
  drawField(rd, ui, store, dispatch, {
    id: 'room', x: RX, y: 470, w: RW, h: 44, label: tOf(store, 'ui.room'),
  });
  button(rd, ui, {
    id: 'join', x: RX, y: 538, w: 270, h: 48, label: tOf(store, 'ui.join'), style: 'primary', size: 16,
    onClick: () => dispatch('join'),
  });
  button(rd, ui, {
    id: 'leave', x: RX + 290, y: 538, w: 270, h: 48, label: tOf(store, 'ui.leave'), style: 'ghost', size: 16,
    onClick: () => dispatch('leave'),
  });

  // 墙上的旗子：name / white 都由服务器给（主播模式已经在引擎那边应用过）
  const flags = Array.isArray(s.flags) ? s.flags : [];
  if (flags.length) {
    const fw = 84;
    const fh = 60;
    const fgap = 40;
    const totalW = flags.length * fw + (flags.length - 1) * fgap;
    let fx = LX + (940 - totalW) / 2;
    const baseY = 650;
    for (const f of flags) {
      const white = f && f.white != null ? !!f.white : !!s.streamer;
      drawFlag(ctx, fx, baseY, fw, fh, {
        streamer: white,
        id: (f && (f.painter || f.id)) || 'white',
        t: ui.time,
        phase: fx * 0.01,
      });
      if (f && f.name) {
        text(ctx, f.name, fx + fw / 2, baseY + 20, {
          size: 12, color: C.textDim, align: 'center', maxWidth: fw + 30,
        });
      }
      fx += fw + fgap;
    }
  }

  button(rd, ui, {
    id: 'back', x: W - PAD - 180, y: 596, w: 180, h: 52,
    label: tOf(store, 'ui.back'), style: 'normal', size: 16,
    onClick: () => dispatch('back'),
  });

  keyHints(rd, ui, ['ESC', 'S']);
}

function drawOnline(rd, ui, store, dispatch) {
  const ctx = rd.ctx;
  const s = store.state || {};
  const acct = s.account || {};
  header(rd, ui, store, tOf(store, 'ui.online'));

  const w = 720;
  const h = 380;
  const x = (W - w) / 2;
  const y = 150;
  neonPanel(ctx, x, y, w, h, { color: acct.online ? C.green : C.cyan, glow: 18 });

  text(ctx, tOf(store, 'ui.room'), x + 40, y + 50, { size: 15, color: C.textDim });
  text(ctx, acct.room || '-', x + 40, y + 100, {
    size: 40, font: FONT_MONO, weight: '700', color: C.text, glow: 14, glowColor: C.cyan,
  });

  text(ctx, tOf(store, 'ui.status'), x + 40, y + 160, { size: 15, color: C.textDim });
  const status = acct.online ? tOf(store, 'ui.on') : tOf(store, 'ui.off');
  ctx.save();
  ctx.beginPath();
  ctx.arc(x + 52, y + 196, 8, 0, Math.PI * 2);
  ctx.fillStyle = acct.online ? C.green : C.textFaint;
  ctx.shadowColor = acct.online ? C.green : 'transparent';
  ctx.shadowBlur = 12;
  ctx.fill();
  ctx.restore();
  text(ctx, status, x + 72, y + 197, { size: 18, color: acct.online ? C.green : C.textDim, baseline: 'middle' });

  text(ctx, tOf(store, 'ui.peer'), x + 40, y + 240, { size: 15, color: C.textDim });
  text(ctx, acct.peer || '-', x + 40, y + 272, {
    size: 22, font: FONT_MONO, color: C.text, baseline: 'middle', maxWidth: w - 80,
  });

  if (acct.error) {
    text(ctx, acct.error, x + 40, y + 310, { size: 14, color: C.red, maxWidth: w - 80 });
  }

  button(rd, ui, {
    id: 'onlineJoin', x: x + 40, y: y + h - 70, w: 200, h: 48,
    label: tOf(store, 'ui.join'), style: 'primary', size: 16,
    onClick: () => dispatch('join'),
  });
  button(rd, ui, {
    id: 'onlineLeave', x: x + 260, y: y + h - 70, w: 200, h: 48,
    label: tOf(store, 'ui.leave'), style: 'ghost', size: 16,
    onClick: () => dispatch('leave'),
  });
  button(rd, ui, {
    id: 'onlineBack', x: x + w - 240, y: y + h - 70, w: 200, h: 48,
    label: tOf(store, 'ui.back'), style: 'normal', size: 16,
    onClick: () => dispatch('back'),
  });

  keyHints(rd, ui, ['ESC', 'S']);
}

function drawEnd(rd, ui, store, dispatch, kind) {
  const ctx = rd.ctx;
  const s = store.state || {};
  drawGrid(ctx, ui.time * 0.4);
  drawBubbles(ctx, ui.time, 10);

  const win = kind === 'victory';
  const color = win ? C.green : C.red;
  const title = (s.scene && s.scene.title) || newsOf(s, 0) || tOf(store, win ? 'ui.victory' : 'ui.gameover');
  const line = (s.scene && s.scene.text) || newsOf(s, 1);

  drawCrab(ctx, W / 2, 300, 110, {
    hue: win ? 150 : 350, t: ui.time, legs: 4, claw: win ? 1.2 : 0.8, alpha: win ? 1 : 0.75,
  });
  drawGlitchText(ctx, title, W / 2, 470, { size: 52, t: ui.time, align: 'center', spacing: 3 });
  if (line) {
    const lines = wrapText(ctx, line, 900, { size: 18 });
    drawLines(ctx, lines.slice(0, 3), W / 2, 520, 28, { size: 18, color: C.textDim, align: 'center' });
  }

  button(rd, ui, {
    id: 'toTitle', x: W / 2 - 170, y: 600, w: 340, h: 58,
    label: tOf(store, 'ui.toTitle'), style: win ? 'green' : 'danger', size: 20,
    onClick: () => dispatch('goto', 'title'),
  });
  void color;
  keyHints(rd, ui, ['SPACE', 'ESC']);
}

function drawEmpty(rd, ui, store) {
  const ctx = rd.ctx;
  const s = store.state || {};
  drawGrid(ctx, ui.time * 0.4);
  const w = 720;
  const h = 300;
  const x = (W - w) / 2;
  const y = (H - h) / 2;
  neonPanel(ctx, x, y, w, h, { color: C.cyan, glow: 14 });
  const lines = Array.isArray(s.news) ? s.news.slice(0, 5) : [];
  if (lines.length) {
    drawLines(ctx, lines, x + 40, y + 60, 30, { size: 17, color: C.text });
  } else {
    text(ctx, tOf(store, 'ui.loading'), x + w / 2, y + h / 2, {
      size: 20, color: C.textDim, align: 'center', baseline: 'middle',
    });
  }
  button(rd, ui, {
    id: 'emptyBack', x: x + w / 2 - 100, y: y + h - 80, w: 200, h: 48,
    label: tOf(store, 'ui.back'), style: 'normal', size: 16,
    onClick: () => ui.dispatchBack && ui.dispatchBack(),
  });
}

function drawBoot(rd, ui, store) {
  const ctx = rd.ctx;
  drawGrid(ctx, ui.time);
  drawBubbles(ctx, ui.time, 10);
  const cx = W / 2;
  const cy = H / 2 - 20;
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(ui.time * 1.6);
  ctx.beginPath();
  ctx.arc(0, 0, 46, 0.2, Math.PI * 1.5);
  ctx.strokeStyle = C.cyan;
  ctx.lineWidth = 5;
  ctx.shadowColor = C.cyan;
  ctx.shadowBlur = 18;
  ctx.stroke();
  ctx.restore();
  drawCrab(ctx, cx, cy, 34, { hue: 190, t: ui.time, silhouette: true, alpha: 0.8 });
  const dots = '.'.repeat(1 + (Math.floor(ui.time * 2) % 3));
  text(ctx, tOf(store, 'ui.loading') + dots, cx, cy + 110, {
    size: 18, color: C.textDim, align: 'center',
  });
}

/* ============================ 浮层 ============================ */

function drawOffline(rd, store, ui, dispatch) {
  const ctx = rd.ctx;
  ctx.save();
  ctx.fillStyle = 'rgba(2,4,8,0.86)';
  ctx.fillRect(0, 0, W, H);

  // 先盖一块全屏幕的挡板，底下的按钮点不到
  rd.add({ id: 'offlineBlock', x: 0, y: 0, w: W, h: H, focusable: false, onClick: null });

  const w = 780;
  const h = 420;
  const x = (W - w) / 2;
  const y = (H - h) / 2;
  neonPanel(ctx, x, y, w, h, { color: C.red, glow: 22, lw: 2.5 });

  const tx = x + w / 2;
  const ty = y + 96;
  ctx.beginPath();
  ctx.moveTo(tx, ty - 46);
  ctx.lineTo(tx + 48, ty + 34);
  ctx.lineTo(tx - 48, ty + 34);
  ctx.closePath();
  ctx.fillStyle = hexA(C.red, 0.15);
  ctx.fill();
  ctx.strokeStyle = C.red;
  ctx.lineWidth = 3;
  ctx.shadowColor = C.red;
  ctx.shadowBlur = 16;
  ctx.stroke();
  ctx.shadowBlur = 0;
  text(ctx, '!', tx, ty + 18, {
    size: 44, weight: '700', color: C.red, align: 'center', baseline: 'middle', glow: 16, glowColor: C.red,
  });

  text(ctx, tOf(store, 'ui.offline'), tx, y + 196, {
    size: 28, weight: '700', color: C.text, align: 'center', glow: 12, glowColor: C.red,
  });

  // 服务器给的最后几条 log（来自上一份可用 state）
  const log = store.lastGood && Array.isArray(store.lastGood.log) ? store.lastGood.log : [];
  const lines = log.slice(-3);
  if (lines.length) {
    drawLines(ctx, lines, x + 48, y + 236, 26, { size: 15, color: C.textDim });
  } else {
    text(ctx, tOf(store, 'ui.offlineHint'), tx, y + 246, {
      size: 15, color: C.textDim, align: 'center', maxWidth: w - 96,
    });
  }

  if (store.error) {
    text(ctx, store.error, tx, y + 316, {
      size: 12, font: FONT_MONO, color: C.textFaint, align: 'center', maxWidth: w - 96,
    });
  }

  const r = rd.add({
    id: 'retry', x: tx - 110, y: y + h - 92, w: 220, h: 54,
    label: tOf(store, 'ui.retry'), style: 'danger', focusable: true,
    onClick: () => dispatch('retry'),
  });
  drawButton(ctx, r, { hover: ui.hover, press: ui.press, focused: ui.focus }, { size: 20 });
  ctx.restore();
}

function drawToast(rd, ui) {
  if (!ui.toast || ui.time > ui.toast.until) return;
  const ctx = rd.ctx;
  const life = ui.toast.until - ui.time;
  const a = clamp(life, 0, 1);
  const str = ui.toast.text;
  const w = Math.min(W - 120, measure(ctx, str, 16, FONT_ZH, '700') + 60);
  const x = (W - w) / 2;
  const y = H - 96;
  ctx.save();
  ctx.globalAlpha = a;
  neonPanel(ctx, x, y, w, 46, { color: C.green, glow: 14, ticks: false });
  text(ctx, str, W / 2, y + 24, {
    size: 16, weight: '700', color: C.text, align: 'center', baseline: 'middle', maxWidth: w - 30,
  });
  ctx.restore();
}

function drawBusy(rd, ui, store) {
  if (!store.busy) return;
  const ctx = rd.ctx;
  const x = W - 40;
  const y = HEAD + 24;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(ui.time * 4);
  ctx.beginPath();
  ctx.arc(0, 0, 12, 0.2, Math.PI * 1.4);
  ctx.strokeStyle = C.cyan;
  ctx.lineWidth = 3;
  ctx.shadowColor = C.cyan;
  ctx.shadowBlur = 10;
  ctx.stroke();
  ctx.restore();
}

/* ============================ 入口 ============================ */

export function drawScreen(rd, store, ui, dispatch) {
  const scr = store.screen;
  switch (scr) {
    case 'title': drawTitle(rd, ui, store, dispatch); break;
    case 'mode': drawMode(rd, ui, store, dispatch); break;
    case 'story': drawStory(rd, ui, store, dispatch); break;
    case 'battle': drawBattle(rd, ui, store, dispatch); break;
    case 'reward': drawReward(rd, ui, store, dispatch); break;
    case 'codex': drawCodex(rd, ui, store, dispatch); break;
    case 'achievements': drawAchievements(rd, ui, store, dispatch); break;
    case 'settings': drawSettings(rd, ui, store, dispatch); break;
    case 'online': drawOnline(rd, ui, store, dispatch); break;
    case 'gameover': drawEnd(rd, ui, store, dispatch, 'gameover'); break;
    case 'victory': drawEnd(rd, ui, store, dispatch, 'victory'); break;
    default: drawBoot(rd, ui, store); break;
  }
}

export function drawOverlays(rd, store, ui, dispatch) {
  drawBusy(rd, ui, store);
  drawToast(rd, ui);
  if (store.offline) drawOffline(rd, store, ui, dispatch);
}

/** 给 drawEmpty 用的回流：把 dispatch 挂到 ui 上，避免再传一层 */
export function bindDispatch(ui, dispatch) {
  ui.dispatchBack = () => dispatch('back');
}

function hslToHex(h) {
  // 只给径向渐变用，精度无所谓
  const s = 0.9;
  const l = 0.55;
  const c = (1 - Math.abs(2 * l - 1)) * s;
  const hp = (((h % 360) + 360) % 360) / 60;
  const x = c * (1 - Math.abs((hp % 2) - 1));
  let r = 0;
  let g = 0;
  let b = 0;
  if (hp < 1) { r = c; g = x; } else if (hp < 2) { r = x; g = c; } else if (hp < 3) { g = c; b = x; }
  else if (hp < 4) { g = x; b = c; } else if (hp < 5) { r = x; b = c; } else { r = c; b = x; }
  const m = l - c / 2;
  const to = (v) => Math.round((v + m) * 255).toString(16).padStart(2, '0');
  return '#' + to(r) + to(g) + to(b);
}

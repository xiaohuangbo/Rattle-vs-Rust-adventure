// 画布渲染层：逻辑分辨率 1280x720，等比缩放 + letterbox + 高 DPI。
// 这里只有「怎么画」，没有「画什么」；屏幕内容在 screens.js。

import { W, H, C, FONT_ZH, FONT_MONO } from './theme.js';

/* ============================ 基础工具 ============================ */

export function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

export function lerp(a, b, k) {
  return a + (b - a) * k;
}

/** #rrggbb / #rgb → rgba()；其它写法原样返回 */
export function hexA(hex, a) {
  if (typeof hex !== 'string' || hex[0] !== '#') return hex;
  let h = hex.slice(1);
  if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
  const n = parseInt(h, 16);
  if (!isFinite(n)) return hex;
  return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
}

export function hsl(h, s, l, a) {
  return 'hsla(' + h + ',' + s + '%,' + l + '%,' + (a == null ? 1 : a) + ')';
}

export function roundRect(ctx, x, y, w, h, r) {
  const rr = Math.max(0, Math.min(r == null ? 8 : r, w / 2, h / 2));
  ctx.beginPath();
  if (typeof ctx.roundRect === 'function') {
    ctx.roundRect(x, y, w, h, rr);
    return;
  }
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

/* ============================ 文字 ============================ */

export function measure(ctx, str, size, font, weight) {
  ctx.save();
  ctx.font = (weight || '400') + ' ' + (size || 16) + 'px ' + (font || FONT_ZH);
  const w = ctx.measureText(String(str)).width;
  ctx.restore();
  return w;
}

function fillSpaced(ctx, str, x, y, align, spacing) {
  const chars = Array.from(String(str));
  const widths = chars.map((c) => ctx.measureText(c).width);
  let total = 0;
  for (const w of widths) total += w;
  total += spacing * Math.max(0, chars.length - 1);
  let cx = align === 'center' ? x - total / 2 : align === 'right' ? x - total : x;
  const prev = ctx.textAlign;
  ctx.textAlign = 'left';
  for (let i = 0; i < chars.length; i++) {
    ctx.fillText(chars[i], cx, y);
    cx += widths[i] + spacing;
  }
  ctx.textAlign = prev;
}

/**
 * 画一行字。
 * o: size, font, weight, color, align, baseline, glow, glowColor, alpha, spacing, maxWidth, italic
 */
export function text(ctx, str, x, y, o) {
  const opt = o || {};
  const size = opt.size == null ? 16 : opt.size;
  const font = opt.font || FONT_ZH;
  const weight = opt.weight || '400';
  const color = opt.color || C.text;
  const align = opt.align || 'left';
  const baseline = opt.baseline || 'alphabetic';
  ctx.save();
  if (opt.alpha != null) ctx.globalAlpha *= opt.alpha;
  ctx.font = (opt.italic ? 'italic ' : '') + weight + ' ' + size + 'px ' + font;
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.fillStyle = color;
  if (opt.glow) {
    ctx.shadowColor = opt.glowColor || color;
    ctx.shadowBlur = opt.glow;
  }
  const s = String(str == null ? '' : str);
  if (opt.spacing) fillSpaced(ctx, s, x, y, align, opt.spacing);
  else if (opt.maxWidth) ctx.fillText(s, x, y, opt.maxWidth);
  else ctx.fillText(s, x, y);
  ctx.restore();
}

const CJK = /[\u2E80-\u303F\u3040-\u30FF\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\uFE30-\uFE4F\uFF00-\uFFEF]/;

function tokenize(str) {
  const out = [];
  let buf = '';
  for (const ch of String(str)) {
    if (CJK.test(ch)) {
      if (buf) { out.push(buf); buf = ''; }
      out.push(ch);
    } else if (ch === ' ' || ch === '\t') {
      if (buf) { out.push(buf); buf = ''; }
      out.push(' ');
    } else {
      buf += ch;
    }
  }
  if (buf) out.push(buf);
  return out;
}

/** 按宽度折行：CJK 逐字断，拉丁按词断 */
export function wrapText(ctx, str, maxW, o) {
  const opt = o || {};
  const size = opt.size == null ? 14 : opt.size;
  const font = opt.font || FONT_ZH;
  const weight = opt.weight || '400';
  ctx.save();
  ctx.font = weight + ' ' + size + 'px ' + font;
  const lines = [];
  const paras = String(str == null ? '' : str).split('\n');
  for (const para of paras) {
    if (para === '') { lines.push(''); continue; }
    let line = '';
    for (const tk of tokenize(para)) {
      if (tk === ' ') {
        if (line) line += ' ';
        continue;
      }
      const cand = line + tk;
      if (line && ctx.measureText(cand).width > maxW) {
        lines.push(line.replace(/\s+$/, ''));
        line = tk;
      } else {
        line = cand;
      }
    }
    lines.push(line.replace(/\s+$/, ''));
  }
  ctx.restore();
  return lines;
}

/** 画若干行，返回占用的高度 */
export function drawLines(ctx, lines, x, y, lh, o) {
  for (let i = 0; i < lines.length; i++) {
    text(ctx, lines[i], x, y + i * lh, o);
  }
  return lines.length * lh;
}

/* ============================ 面板 / 装饰 ============================ */

export function neonPanel(ctx, x, y, w, h, o) {
  const opt = o || {};
  const color = opt.color || C.cyan;
  const rad = opt.r == null ? 12 : opt.r;
  ctx.save();
  if (opt.alpha != null) ctx.globalAlpha *= opt.alpha;
  roundRect(ctx, x, y, w, h, rad);
  ctx.fillStyle = opt.fill || C.panel;
  ctx.fill();
  if (opt.glow !== 0) {
    ctx.shadowColor = color;
    ctx.shadowBlur = opt.glow == null ? 10 : opt.glow;
  }
  ctx.lineWidth = opt.lw == null ? 2 : opt.lw;
  ctx.strokeStyle = hexA(color, opt.borderAlpha == null ? 0.55 : opt.borderAlpha);
  if (opt.dashed) ctx.setLineDash([7, 7]);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.shadowBlur = 0;

  if (opt.ticks !== false) {
    // 四角短线，终端感
    const L = Math.min(18, w * 0.12, h * 0.3);
    ctx.strokeStyle = hexA(color, 0.9);
    ctx.lineWidth = 2;
    const corners = [
      [x, y, 1, 1],
      [x + w, y, -1, 1],
      [x, y + h, 1, -1],
      [x + w, y + h, -1, -1],
    ];
    for (const [cx, cy, sx, sy] of corners) {
      ctx.beginPath();
      ctx.moveTo(cx + sx * 2, cy + sy * (2 + L));
      ctx.lineTo(cx + sx * 2, cy + sy * 2);
      ctx.lineTo(cx + sx * (2 + L), cy + sy * 2);
      ctx.stroke();
    }
  }
  ctx.restore();
}

export function hline(ctx, x, y, w, color, alpha) {
  ctx.save();
  ctx.strokeStyle = hexA(color || C.cyan, alpha == null ? 0.35 : alpha);
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x, y + 0.5);
  ctx.lineTo(x + w, y + 0.5);
  ctx.stroke();
  ctx.restore();
}

export function drawProgress(ctx, x, y, w, h, p, color) {
  const k = clamp(p, 0, 1);
  ctx.save();
  roundRect(ctx, x, y, w, h, h / 2);
  ctx.fillStyle = 'rgba(255,255,255,0.07)';
  ctx.fill();
  if (k > 0) {
    roundRect(ctx, x, y, Math.max(h, w * k), h, h / 2);
    const g = ctx.createLinearGradient(x, y, x + w, y);
    g.addColorStop(0, hexA(color, 0.55));
    g.addColorStop(1, color);
    ctx.fillStyle = g;
    ctx.shadowColor = color;
    ctx.shadowBlur = 10;
    ctx.fill();
  }
  ctx.restore();
}

export function drawScrollbar(ctx, x, y, h, viewH, contentH, offset, color) {
  if (contentH <= viewH + 1) return;
  const col = color || C.cyan;
  const trackW = 6;
  ctx.save();
  roundRect(ctx, x, y, trackW, h, trackW / 2);
  ctx.fillStyle = 'rgba(255,255,255,0.06)';
  ctx.fill();
  const thumbH = Math.max(28, (h * viewH) / contentH);
  const maxOff = contentH - viewH;
  const k = maxOff > 0 ? clamp(offset / maxOff, 0, 1) : 0;
  const thumbY = y + (h - thumbH) * k;
  roundRect(ctx, x, thumbY, trackW, thumbH, trackW / 2);
  ctx.fillStyle = hexA(col, 0.7);
  ctx.shadowColor = col;
  ctx.shadowBlur = 8;
  ctx.fill();
  ctx.restore();
}

/* ============================ 按钮 / 滑块 ============================ */

const STYLE_COLOR = {
  primary: C.cyan,
  normal: C.cyan,
  amber: C.amber,
  danger: C.red,
  ghost: C.textDim,
  violet: C.violet,
  green: C.green,
};

/**
 * 画一个按钮。r 是渲染层登记的命中区：{id,x,y,w,h,label,sub,style,disabled,focusIndex}
 * st: {hover, press, focused}
 */
export function drawButton(ctx, r, st, o) {
  const opt = o || {};
  const hover = st.hover === r.id;
  const press = st.press === r.id;
  const focused = st.focused != null && st.focused === r.focusIndex;
  const color = r.disabled ? C.textDim : STYLE_COLOR[r.style] || C.cyan;
  const rad = r.rad == null ? 10 : r.rad;
  const dy = press ? 2 : 0;

  ctx.save();
  ctx.translate(0, dy);

  roundRect(ctx, r.x, r.y, r.w, r.h, rad);
  const g = ctx.createLinearGradient(r.x, r.y, r.x, r.y + r.h);
  const a = r.disabled ? 0.04 : hover ? 0.26 : focused ? 0.2 : 0.1;
  g.addColorStop(0, hexA(color, a + 0.06));
  g.addColorStop(1, hexA(color, a * 0.45));
  ctx.fillStyle = g;
  ctx.fill();

  if (!r.disabled) {
    ctx.shadowColor = color;
    ctx.shadowBlur = hover || focused ? 20 : 8;
  }
  ctx.lineWidth = focused ? 3 : 2;
  ctx.strokeStyle = r.disabled ? hexA(C.textDim, 0.35) : hexA(color, hover || focused ? 1 : 0.55);
  ctx.stroke();
  ctx.shadowBlur = 0;

  // 左侧色条
  if (!r.disabled) {
    ctx.fillStyle = hexA(color, hover ? 0.95 : 0.6);
    roundRect(ctx, r.x + 3, r.y + 6, 3, r.h - 12, 2);
    ctx.fill();
  }

  const cx = r.x + r.w / 2 + (opt.labelDx || 0);
  const cy = r.y + r.h / 2 + (r.sub ? -r.h * 0.13 : 0);
  text(ctx, r.label, cx, cy, {
    size: opt.size == null ? 20 : opt.size,
    weight: '700',
    color: r.disabled ? hexA(C.textDim, 0.55) : C.text,
    align: 'center',
    baseline: 'middle',
    glow: hover || focused ? 12 : 0,
    glowColor: color,
    font: opt.font || FONT_ZH,
    maxWidth: r.w - 24,
  });
  if (r.sub) {
    text(ctx, r.sub, cx, r.y + r.h / 2 + r.h * 0.24, {
      size: opt.subSize == null ? 13 : opt.subSize,
      color: r.disabled ? hexA(C.textDim, 0.4) : C.textDim,
      align: 'center',
      baseline: 'middle',
      maxWidth: r.w - 24,
    });
  }
  ctx.restore();
}

/** 滑块：value01 ∈ [0,1] */
export function drawSlider(ctx, x, y, w, value01, o) {
  const opt = o || {};
  const color = opt.color || C.cyan;
  const k = clamp(value01, 0, 1);
  const cy = y;
  ctx.save();
  roundRect(ctx, x, cy - 3, w, 6, 3);
  ctx.fillStyle = 'rgba(255,255,255,0.1)';
  ctx.fill();
  if (k > 0) {
    roundRect(ctx, x, cy - 3, Math.max(6, w * k), 6, 3);
    ctx.fillStyle = color;
    ctx.shadowColor = color;
    ctx.shadowBlur = 12;
    ctx.fill();
    ctx.shadowBlur = 0;
  }
  const hx = x + w * k;
  ctx.beginPath();
  ctx.arc(hx, cy, opt.knob == null ? 11 : opt.knob, 0, Math.PI * 2);
  ctx.fillStyle = '#04121a';
  ctx.fill();
  ctx.lineWidth = 3;
  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 14;
  ctx.stroke();
  ctx.restore();
}

/* ============================ 图标 ============================ */

export function drawCoin(ctx, cx, cy, r) {
  ctx.save();
  const g = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
  g.addColorStop(0, '#fff3c4');
  g.addColorStop(0.6, C.amber);
  g.addColorStop(1, '#b8860b');
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fillStyle = g;
  ctx.shadowColor = C.amber;
  ctx.shadowBlur = r * 0.8;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.62, 0, Math.PI * 2);
  ctx.strokeStyle = 'rgba(0,0,0,0.35)';
  ctx.lineWidth = Math.max(1, r * 0.14);
  ctx.stroke();
  ctx.restore();
}

export function drawShield(ctx, cx, cy, r, color) {
  const col = color || C.cyan;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx, cy - r);
  ctx.lineTo(cx + r * 0.85, cy - r * 0.55);
  ctx.lineTo(cx + r * 0.7, cy + r * 0.5);
  ctx.lineTo(cx, cy + r);
  ctx.lineTo(cx - r * 0.7, cy + r * 0.5);
  ctx.lineTo(cx - r * 0.85, cy - r * 0.55);
  ctx.closePath();
  ctx.fillStyle = hexA(col, 0.22);
  ctx.fill();
  ctx.strokeStyle = col;
  ctx.lineWidth = Math.max(1.5, r * 0.14);
  ctx.shadowColor = col;
  ctx.shadowBlur = r * 0.7;
  ctx.stroke();
  ctx.restore();
}

export function drawEnergyPip(ctx, cx, cy, r, on, color) {
  const col = color || C.amber;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx, cy - r);
  ctx.lineTo(cx + r, cy);
  ctx.lineTo(cx, cy + r);
  ctx.lineTo(cx - r, cy);
  ctx.closePath();
  if (on) {
    ctx.fillStyle = col;
    ctx.shadowColor = col;
    ctx.shadowBlur = r * 1.2;
    ctx.fill();
  } else {
    ctx.fillStyle = 'rgba(255,255,255,0.08)';
    ctx.fill();
    ctx.strokeStyle = hexA(col, 0.4);
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
  ctx.restore();
}

export function drawCheck(ctx, cx, cy, r, color) {
  const col = color || C.green;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx - r * 0.8, cy);
  ctx.lineTo(cx - r * 0.2, cy + r * 0.6);
  ctx.lineTo(cx + r * 0.85, cy - r * 0.65);
  ctx.strokeStyle = col;
  ctx.lineWidth = Math.max(2, r * 0.32);
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.shadowColor = col;
  ctx.shadowBlur = r * 0.9;
  ctx.stroke();
  ctx.restore();
}

export function drawSword(ctx, cx, cy, r, color) {
  const col = color || C.red;
  ctx.save();
  ctx.strokeStyle = col;
  ctx.fillStyle = hexA(col, 0.25);
  ctx.lineWidth = Math.max(1.5, r * 0.16);
  ctx.beginPath();
  ctx.moveTo(cx - r * 0.7, cy + r * 0.7);
  ctx.lineTo(cx + r * 0.55, cy - r * 0.55);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(cx + r * 0.3, cy - r * 0.85);
  ctx.lineTo(cx + r * 0.85, cy - r * 0.3);
  ctx.lineTo(cx + r * 0.55, cy - r * 0.05);
  ctx.lineTo(cx + r * 0.05, cy - r * 0.55);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(cx - r * 0.85, cy + r * 0.35);
  ctx.lineTo(cx - r * 0.35, cy + r * 0.85);
  ctx.stroke();
  ctx.restore();
}

export function drawHeart(ctx, cx, cy, r, color) {
  const col = color || C.red;
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(cx, cy + r * 0.85);
  ctx.bezierCurveTo(cx - r * 1.3, cy - r * 0.1, cx - r * 0.6, cy - r * 1.05, cx, cy - r * 0.35);
  ctx.bezierCurveTo(cx + r * 0.6, cy - r * 1.05, cx + r * 1.3, cy - r * 0.1, cx, cy + r * 0.85);
  ctx.closePath();
  ctx.fillStyle = hexA(col, 0.85);
  ctx.shadowColor = col;
  ctx.shadowBlur = r * 0.8;
  ctx.fill();
  ctx.restore();
}

export function drawKeycap(ctx, x, y, label, o) {
  const opt = o || {};
  const size = opt.size == null ? 12 : opt.size;
  const pad = opt.pad == null ? 7 : opt.pad;
  const w = measure(ctx, label, size, FONT_MONO, '700') + pad * 2;
  const h = size + pad * 1.4;
  ctx.save();
  roundRect(ctx, x, y, w, h, 5);
  ctx.fillStyle = 'rgba(255,255,255,0.06)';
  ctx.fill();
  ctx.strokeStyle = hexA(C.cyan, 0.4);
  ctx.lineWidth = 1;
  ctx.stroke();
  text(ctx, label, x + w / 2, y + h / 2 + 0.5, {
    size,
    font: FONT_MONO,
    weight: '700',
    color: hexA(C.cyan, 0.85),
    align: 'center',
    baseline: 'middle',
  });
  ctx.restore();
  return w;
}

/* ============================ 螃蟹 ============================ */

/**
 * 用 canvas 路径画一只螃蟹（不用任何图片）。
 * o: hue, t, alpha, silhouette, legs, claw, phase
 */
export function drawCrab(ctx, cx, cy, s, o) {
  const opt = o || {};
  const hue = opt.hue == null ? 190 : opt.hue;
  const t = opt.t || 0;
  const sil = !!opt.silhouette;
  const legs = opt.legs == null ? 3 : opt.legs;
  const clawScale = opt.claw == null ? 1 : opt.claw;
  const phase = opt.phase || 0;
  const bob = Math.sin(t * 2 + phase) * s * 0.035;
  const y = cy + bob;
  const line = sil ? hsl(hue, 55, 55, 0.5) : hsl(hue, 95, 62, 1);
  const fill = sil ? 'rgba(5,10,20,0.92)' : hsl(hue, 85, 48, 0.2);

  ctx.save();
  if (opt.alpha != null) ctx.globalAlpha *= opt.alpha;
  ctx.lineWidth = Math.max(1.4, s * 0.05);
  ctx.strokeStyle = line;
  ctx.fillStyle = fill;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  if (!sil) {
    ctx.shadowColor = hsl(hue, 95, 58, 0.9);
    ctx.shadowBlur = s * 0.16;
  }

  // 腿
  for (let side = -1; side <= 1; side += 2) {
    for (let i = 0; i < legs; i++) {
      const f = legs === 1 ? 0 : i / (legs - 1) - 0.5;
      const x0 = cx + side * s * 0.36;
      const y0 = y + s * 0.1 + f * s * 0.3;
      const kx = x0 + side * s * (0.3 + Math.abs(f) * 0.06);
      const ky = y0 + s * (0.16 + f * 0.1);
      const fx = kx + side * s * 0.2;
      const fy = ky + s * (0.22 + f * 0.14);
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.lineTo(kx, ky);
      ctx.lineTo(fx, fy);
      ctx.stroke();
    }
  }

  // 钳子
  const wave = Math.sin(t * 3 + phase) * 0.12;
  for (let side = -1; side <= 1; side++) {
    const ax = cx + side * s * 0.4;
    const ay = y - s * 0.16;
    const ex = ax + side * s * 0.42 * clawScale;
    const ey = ay - s * 0.3 * clawScale + wave * s * side;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(ex, ey);
    ctx.stroke();
    const a = Math.atan2(ey - ay, ex - ax);
    const spread = 0.55;
    const r = s * 0.2 * clawScale;
    ctx.beginPath();
    ctx.arc(ex, ey, r, a - spread, a + spread);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(ex + Math.cos(a - spread) * r, ey + Math.sin(a - spread) * r);
    ctx.lineTo(ex + Math.cos(a) * r * 1.5, ey + Math.sin(a) * r * 1.5);
    ctx.lineTo(ex + Math.cos(a + spread) * r, ey + Math.sin(a + spread) * r);
    ctx.stroke();
  }

  // 身体
  ctx.beginPath();
  ctx.ellipse(cx, y, s * 0.52, s * 0.4, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  // 壳纹
  ctx.save();
  ctx.globalAlpha *= 0.5;
  ctx.beginPath();
  ctx.moveTo(cx - s * 0.3, y - s * 0.1);
  ctx.quadraticCurveTo(cx, y - s * 0.34, cx + s * 0.3, y - s * 0.1);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(cx, y + s * 0.02, s * 0.22, 0.15 * Math.PI, 0.85 * Math.PI);
  ctx.stroke();
  ctx.restore();

  // 眼睛
  const eyeY = y - s * 0.44;
  for (let k = -1; k <= 1; k += 2) {
    const ex = cx + k * s * 0.42;
    ctx.beginPath();
    ctx.moveTo(ex, y - s * 0.3);
    ctx.lineTo(ex, eyeY);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(ex, eyeY, s * 0.075, 0, Math.PI * 2);
    ctx.fillStyle = sil ? line : hsl(hue, 100, 82, 1);
    ctx.fill();
  }

  // 嘴
  ctx.beginPath();
  ctx.moveTo(cx - s * 0.1, y + s * 0.16);
  ctx.lineTo(cx + s * 0.1, y + s * 0.16);
  ctx.stroke();

  ctx.restore();
}

/* ============================ 旗帜 ============================ */

// 非主播模式下用的抽象色块（不画任何具体旗帜图案）
const FLAG_COLORS = {
  prc: '#c0392b',
  cpc: '#d64545',
  roc: '#b03a48',
  dpp: '#2e8b57',
  white: '#ffffff',
};
const FLAG_ACCENTS = {
  prc: 'rgba(255,215,0,0.9)',
  cpc: 'rgba(255,215,0,0.9)',
  roc: 'rgba(255,255,255,0.9)',
  dpp: 'rgba(255,255,255,0.9)',
  white: 'rgba(255,255,255,1)',
};

/**
 * 画一面旗子。x,y 是旗杆底部。
 * o: streamer(纯白旗), id, t, phase
 */
export function drawFlag(ctx, x, y, w, h, o) {
  const opt = o || {};
  const streamer = !!opt.streamer;
  const t = opt.t || 0;
  const poleW = Math.max(3, w * 0.055);
  const clothW = w - poleW;
  const clothH = h * 0.62;
  const top = y - h;
  const wave = Math.sin(t * 2.2 + (opt.phase || 0)) * clothH * 0.05;

  ctx.save();

  // 旗杆
  const g = ctx.createLinearGradient(x, 0, x + poleW, 0);
  g.addColorStop(0, C.flagPoleDark);
  g.addColorStop(0.45, C.flagPole);
  g.addColorStop(1, C.flagPoleDark);
  ctx.fillStyle = g;
  ctx.fillRect(x, top, poleW, h);
  ctx.beginPath();
  ctx.arc(x + poleW / 2, top - poleW * 0.6, poleW * 0.85, 0, Math.PI * 2);
  ctx.fillStyle = C.flagPole;
  ctx.fill();

  // 旗面
  ctx.beginPath();
  ctx.moveTo(x + poleW, top);
  ctx.lineTo(x + poleW + clothW, top + wave);
  ctx.lineTo(x + poleW + clothW * 0.96, top + clothH + wave * 0.6);
  ctx.lineTo(x + poleW, top + clothH);
  ctx.closePath();

  if (streamer) {
    // 主播模式：纯白旗，白底 + 灰旗杆，没有任何图案
    ctx.fillStyle = '#ffffff';
    ctx.fill();
    ctx.lineWidth = Math.max(1, w * 0.012);
    ctx.strokeStyle = '#c9ced8';
    ctx.stroke();
  } else {
    ctx.fillStyle = FLAG_COLORS[opt.id] || '#3a7bd5';
    ctx.fill();
    ctx.save();
    ctx.clip();
    ctx.globalAlpha = 0.5;
    ctx.fillStyle = FLAG_ACCENTS[opt.id] || 'rgba(255,255,255,0.85)';
    ctx.fillRect(x + poleW, top + clothH * 0.3, clothW, clothH * 0.16);
    ctx.globalAlpha = 0.3;
    ctx.fillRect(x + poleW + clothW * 0.55, top, clothW * 0.45, clothH);
    ctx.restore();
    ctx.lineWidth = Math.max(1, w * 0.012);
    ctx.strokeStyle = 'rgba(0,0,0,0.35)';
    ctx.stroke();
  }

  ctx.restore();
}

/* ============================ 背景 / 特效 ============================ */

export function drawGrid(ctx, t) {
  ctx.save();
  ctx.strokeStyle = 'rgba(56,245,255,0.055)';
  ctx.lineWidth = 1;
  const step = 40;
  const off = (t * 8) % step;
  ctx.beginPath();
  for (let x = -step + off; x <= W + step; x += step) {
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
  }
  for (let y = 0; y <= H; y += step) {
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
  }
  ctx.stroke();

  const g = ctx.createRadialGradient(W * 0.5, H * 0.42, 40, W * 0.5, H * 0.42, H * 0.95);
  g.addColorStop(0, 'rgba(56,245,255,0.10)');
  g.addColorStop(0.5, 'rgba(255,62,165,0.045)');
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

export function drawBubbles(ctx, t, n) {
  const count = n == null ? 14 : n;
  ctx.save();
  for (let i = 0; i < count; i++) {
    const seed = i * 97.13;
    const speed = 18 + (i % 5) * 7;
    const x = ((seed * 13.7) % W + Math.sin(t * 0.4 + i) * 24 + W) % W;
    const y = H - (((t * speed + seed * 7.3) % (H + 120)) - 60);
    const r = 2 + (i % 4) * 1.6;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(56,245,255,' + (0.06 + (i % 3) * 0.03) + ')';
    ctx.lineWidth = 1;
    ctx.stroke();
  }
  ctx.restore();
}

/** 标题故障效果：青/品红错位 + 切片 */
export function drawGlitchText(ctx, str, x, y, o) {
  const opt = o || {};
  const t = opt.t || 0;
  const size = opt.size == null ? 64 : opt.size;
  const font = opt.font || FONT_MONO;
  const weight = opt.weight || '700';
  const spacing = opt.spacing == null ? 2 : opt.spacing;
  const jitter = Math.sin(t * 7.3) * 1.6 + Math.sin(t * 13.1) * 0.9;

  ctx.save();
  ctx.globalAlpha = 0.55;
  text(ctx, str, x - 3 - jitter, y, {
    size, font, weight, spacing, color: C.magenta, align: opt.align, baseline: opt.baseline, glow: 18, glowColor: C.magenta,
  });
  text(ctx, str, x + 3 + jitter, y, {
    size, font, weight, spacing, color: C.cyan, align: opt.align, baseline: opt.baseline, glow: 18, glowColor: C.cyan,
  });
  ctx.restore();

  text(ctx, str, x, y, {
    size, font, weight, spacing, color: C.text, align: opt.align, baseline: opt.baseline, glow: 22, glowColor: C.cyan,
  });

  // 偶发的横向切片
  const slice = Math.sin(t * 1.7);
  if (slice > 0.86) {
    const sy = y - size * 0.75 + (slice - 0.86) * size * 3;
    ctx.save();
    ctx.beginPath();
    ctx.rect(x - 400, sy, 800, 5);
    ctx.clip();
    ctx.globalAlpha = 0.8;
    text(ctx, str, x + 6, y, {
      size, font, weight, spacing, color: C.white, align: opt.align, baseline: opt.baseline,
    });
    ctx.restore();
  }
}

/** CRT 扫描线 + 暗角 */
export function drawCrt(ctx) {
  ctx.save();
  ctx.globalAlpha = 0.05;
  ctx.fillStyle = '#000000';
  for (let y = 0; y < H; y += 3) ctx.fillRect(0, y, W, 1);
  ctx.globalAlpha = 1;
  const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.95);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.55)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

/* ============================ 渲染器 ============================ */

export class Renderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { alpha: false });
    this.dpr = 1;
    this.scale = 1;
    this.ox = 0;
    this.oy = 0;
    this.cssW = W;
    this.cssH = H;
    this.regions = [];
    this.focusCount = 0;
    this.resize();
  }

  resize() {
    const dpr = clamp(window.devicePixelRatio || 1, 1, 3);
    const cssW = Math.max(1, window.innerWidth || W);
    const cssH = Math.max(1, window.innerHeight || H);
    this.dpr = dpr;
    this.cssW = cssW;
    this.cssH = cssH;
    this.canvas.width = Math.round(cssW * dpr);
    this.canvas.height = Math.round(cssH * dpr);
    this.canvas.style.width = cssW + 'px';
    this.canvas.style.height = cssH + 'px';
    const s = Math.min(cssW / W, cssH / H);
    this.scale = s;
    this.ox = (cssW - W * s) / 2;
    this.oy = (cssH - H * s) / 2;
  }

  /** 每帧开始：清屏、重置命中区、设好逻辑坐标变换 */
  begin() {
    const ctx = this.ctx;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = C.bg;
    ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    ctx.setTransform(
      this.dpr * this.scale, 0, 0, this.dpr * this.scale,
      this.dpr * this.ox, this.dpr * this.oy
    );
    ctx.imageSmoothingEnabled = false;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    this.regions.length = 0;
    this.focusCount = 0;
  }

  end() {
    drawCrt(this.ctx);
  }

  /** 客户端坐标 → 逻辑坐标；在 letterbox 黑边里返回 null */
  toLogical(clientX, clientY) {
    const x = (clientX - this.ox) / this.scale;
    const y = (clientY - this.oy) / this.scale;
    if (x < 0 || y < 0 || x > W || y > H) return null;
    return { x, y };
  }

  /** 逻辑坐标 → 客户端坐标（给隐藏输入框定位用） */
  toClient(x, y) {
    return { x: this.ox + x * this.scale, y: this.oy + y * this.scale };
  }

  /** 登记一个可点击区域 */
  add(region) {
    const r = region;
    if (r.focusable !== false) {
      r.focusIndex = this.focusCount++;
    } else {
      r.focusIndex = -1;
    }
    this.regions.push(r);
    return r;
  }

  /** 命中测试：后画的优先 */
  hit(x, y) {
    for (let i = this.regions.length - 1; i >= 0; i--) {
      const r = this.regions[i];
      if (r.disabled) continue;
      if (x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h) return r;
    }
    return null;
  }

  get focusables() {
    return this.regions.filter((r) => r.focusIndex >= 0);
  }
}
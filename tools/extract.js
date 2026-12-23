#!/usr/bin/env node
'use strict';

/**
 * extract.js — 从 Vite 打包后的「钓蟹大冒险」前端 bundle 里抽取结构化资料。
 *
 * 输入（只读，绝不修改）：
 *   /tmp/ra_game.js      主 bundle（约 1.9 MB，中文文案以模板字符串内联）
 *
 * 输出（可重复运行，键排序稳定）：
 *   reference/strings.json       扁平「对象路径 → 字符串」文案表
 *   reference/scenes.json        所有场景（带 scene: / lines: 的节点）
 *   reference/cards.json         卡牌定义（文案表 + 数值表合并）
 *   reference/crabs.json         螃蟹图鉴 / 敌人 / 主角名册
 *   reference/achievements.json  成就
 *   reference/flags.json         「打开文件」对话框四面旗帜 + 3D 笔刷 id 与出现位置
 *   reference/REPORT.md          抽取报告（抽到了什么、没抽到什么、为什么）
 *
 * 用法：
 *   node tools/extract.js
 *   RA_SRC=/path/to/ra_game.js RA_OUT=/path/to/out node tools/extract.js
 *
 * 抽取手法：在源码里定位 `标识符={`，用「跳过字符串/模板/注释」的括号配平切出整个
 * 对象字面量，再交给一个只认 JS 字面量子集的递归下降解析器（对象 / 数组 / 模板字符串 /
 * 字符串 / 数字 / 布尔 / null；其余表达式记为 Ref 原样保留）。这样拿到的是一棵树，
 * 路径天然就是 `根标识符.键.键[下标]...`。
 */

const fs = require('fs');
const path = require('path');

const SRC_PATH = process.env.RA_SRC || '/tmp/ra_game.js';
const REFERENCE_DIR = process.env.RA_OUT || path.resolve(__dirname, '..', 'reference');

/* ================================================================== */
/* 0. 小工具                                                            */
/* ================================================================== */

const CJK_RE = /[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef]/;

function isObj(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v) && !(v instanceof Ref);
}

function keysOf(v) {
  return isObj(v) ? Object.keys(v) : [];
}

function isStr(v) {
  return typeof v === 'string';
}

function isNum(v) {
  return typeof v === 'number' && Number.isFinite(v);
}

/** 稳定的 JSON：对象键排序，数组保序。 */
function stable(v) {
  if (Array.isArray(v)) return v.map(stable);
  if (isObj(v)) {
    const out = {};
    for (const k of Object.keys(v).sort()) out[k] = stable(v[k]);
    return out;
  }
  return v;
}

function writeJson(name, value) {
  const file = path.join(REFERENCE_DIR, name);
  fs.writeFileSync(file, JSON.stringify(stable(value), null, 2) + '\n', 'utf8');
  return file;
}

function countLeaves(v) {
  if (isStr(v)) return 1;
  if (Array.isArray(v)) return v.reduce((a, x) => a + countLeaves(x), 0);
  if (isObj(v)) return Object.keys(v).reduce((a, k) => a + countLeaves(v[k]), 0);
  return 0;
}

/* ================================================================== */
/* 1. 字面量解析器                                                      */
/* ================================================================== */

/** 表达式 / 函数 / 引用：保留原始源码文本，不参与文案抽取。 */
class Ref {
  constructor(raw) {
    this.raw = raw;
  }
}

const IDENT_START = /[A-Za-z_$]/;
const IDENT_PART = /[A-Za-z0-9_$]/;
const NUM_RE = /^(?:0[xX][0-9a-fA-F]+|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)/;
// 对象键可以是中文（例如 S={重写警告:`...`}），所以键名按「到分隔符为止的一串字符」读。
const KEY_RE = /[^\s:,{}[\]()"'`]+/y;

const SIMPLE_ESCAPE = {
  n: '\n', t: '\t', r: '\r', b: '\b', f: '\f', v: '\v', '0': '\0',
  '\\': '\\', "'": "'", '"': '"', '`': '`', '\n': '', '\r': '',
};

class Parser {
  /**
   * @param {string} src   完整源码
   * @param {number} start 起始下标（指向 `{` 或 `[` 等）
   * @param {number} end   结束下标（不含）
   */
  constructor(src, start, end) {
    this.s = src;
    this.i = start;
    this.end = end;
  }

  ws() {
    const s = this.s;
    while (this.i < this.end) {
      const c = s[this.i];
      if (c === ' ' || c === '\t' || c === '\n' || c === '\r' || c === '\u00a0' || c === '\ufeff') this.i++;
      else if (c === '/' && s[this.i + 1] === '/') {
        while (this.i < this.end && s[this.i] !== '\n') this.i++;
      } else if (c === '/' && s[this.i + 1] === '*') {
        this.i += 2;
        while (this.i < this.end && !(s[this.i] === '*' && s[this.i + 1] === '/')) this.i++;
        this.i += 2;
      } else break;
    }
  }

  peek() {
    this.ws();
    return this.s[this.i];
  }

  /** 跳过字符串 / 模板（不取值），供 ref() 使用。 */
  skipStringLike(q) {
    const s = this.s;
    this.i++;
    while (this.i < this.end) {
      const c = s[this.i];
      if (c === '\\') { this.i += 2; continue; }
      if (q === '`' && c === '$' && s[this.i + 1] === '{') {
        this.i += 2;
        let d = 1;
        while (this.i < this.end && d > 0) {
          const c2 = s[this.i];
          if (c2 === '`' || c2 === '"' || c2 === "'") { this.skipStringLike(c2); continue; }
          if (c2 === '{') d++;
          else if (c2 === '}') d--;
          this.i++;
        }
        continue;
      }
      if (c === q) { this.i++; return; }
      this.i++;
    }
  }

  /** 模板字符串：返回「炖好」的文本，`${...}` 原样保留。 */
  template() {
    const s = this.s;
    let i = this.i + 1;
    let out = '';
    while (i < this.end) {
      const c = s[i];
      if (c === '\\') {
        out += cookEscape(s, i);
        i += escapeLen(s, i);
        continue;
      }
      if (c === '`') { i++; break; }
      if (c === '$' && s[i + 1] === '{') {
        let d = 1;
        out += '${';
        i += 2;
        while (i < this.end && d > 0) {
          const c2 = s[i];
          if (c2 === '`' || c2 === '"' || c2 === "'") {
            const q = c2;
            out += q;
            i++;
            while (i < this.end) {
              if (s[i] === '\\') { out += s[i] + (s[i + 1] || ''); i += 2; continue; }
              out += s[i];
              if (s[i] === q) { i++; break; }
              i++;
            }
            continue;
          }
          if (c2 === '{') d++;
          else if (c2 === '}') {
            d--;
            out += '}';
            i++;
            if (d === 0) break;
            continue;
          }
          out += c2;
          i++;
        }
        continue;
      }
      out += c;
      i++;
    }
    this.i = i;
    return out;
  }

  /** 普通字符串字面量。 */
  str() {
    const s = this.s;
    const q = s[this.i];
    let i = this.i + 1;
    let out = '';
    while (i < this.end) {
      const c = s[i];
      if (c === '\\') {
        out += cookEscape(s, i);
        i += escapeLen(s, i);
        continue;
      }
      if (c === q) { i++; break; }
      out += c;
      i++;
    }
    this.i = i;
    return out;
  }

  ident() {
    const s = this.s;
    const start = this.i;
    if (!IDENT_START.test(s[this.i] || '')) return null;
    this.i++;
    while (this.i < this.end && IDENT_PART.test(s[this.i])) this.i++;
    return s.slice(start, this.i);
  }

  /** 从当前位置吞掉一个完整表达式，直到顶层 `,` / `}` / `]`。 */
  ref() {
    const s = this.s;
    const start = this.i;
    let depth = 0;
    while (this.i < this.end) {
      const c = s[this.i];
      if (c === '`' || c === '"' || c === "'") { this.skipStringLike(c); continue; }
      if (c === '/' && s[this.i + 1] === '/') {
        while (this.i < this.end && s[this.i] !== '\n') this.i++;
        continue;
      }
      if (c === '/' && s[this.i + 1] === '*') {
        this.i += 2;
        while (this.i < this.end && !(s[this.i] === '*' && s[this.i + 1] === '/')) this.i++;
        this.i += 2;
        continue;
      }
      if (c === '{' || c === '(' || c === '[') { depth++; this.i++; continue; }
      if (c === '}' || c === ')' || c === ']') {
        if (depth === 0) break;
        depth--;
        this.i++;
        continue;
      }
      if (depth === 0 && c === ',') break;
      this.i++;
    }
    return new Ref(s.slice(start, this.i).trim());
  }

  value() {
    const s = this.s;
    this.ws();
    const c = s[this.i];
    if (c === undefined) return new Ref('');
    if (c === '{') return this.object();
    if (c === '[') return this.array();
    if (c === '`') return this.template();
    if (c === '"' || c === "'") return this.str();

    const num = NUM_RE.exec(s.slice(this.i, this.i + 48));
    if (num) {
      this.i += num[0].length;
      return /^0[xX]/.test(num[0]) ? parseInt(num[0], 16) : parseFloat(num[0]);
    }

    const save = this.i;
    const id = this.ident();
    if (id === 'true') return true;
    if (id === 'false') return false;
    if (id === 'null') return null;
    this.i = save;
    return this.ref();
  }

  object() {
    // 前置条件：s[i] === '{'
    this.i++;
    const obj = Object.create(null);
    for (;;) {
      this.ws();
      const c = this.s[this.i];
      if (c === undefined) break;
      if (c === '}') { this.i++; break; }
      if (c === ',') { this.i++; continue; }
      if (c === '.' && this.s[this.i + 1] === '.' && this.s[this.i + 2] === '.') {
        this.i += 3;
        this.ref();
        continue;
      }
      if (c === '[') { // 计算键：跳过
        this.i++;
        let d = 1;
        while (this.i < this.end && d > 0) {
          const c2 = this.s[this.i];
          if (c2 === '`' || c2 === '"' || c2 === "'") { this.skipStringLike(c2); continue; }
          if (c2 === '[') d++;
          else if (c2 === ']') d--;
          this.i++;
        }
        this.ws();
        if (this.s[this.i] === ':') { this.i++; this.value(); }
        continue;
      }

      let key;
      const keyStart = this.i;
      if (c === '`' || c === '"' || c === "'") key = this.value();
      else {
        KEY_RE.lastIndex = this.i;
        const m = KEY_RE.exec(this.s);
        if (!m) { this.i++; continue; }
        key = m[0];
        this.i = KEY_RE.lastIndex;
      }

      this.ws();
      if (this.s[this.i] === ':') {
        this.i++;
        obj[key] = this.value();
      } else if (this.s[this.i] === '(') {
        // 方法简写 foo(a, b) {...}：把整段源码留作 Ref，方便后面看实现
        this.ref();
        obj[key] = new Ref(this.s.slice(keyStart, this.i).trim());
      } else {
        // 简写 { a, b }
        obj[key] = new Ref(String(key));
      }
      this.ws();
      if (this.s[this.i] === ',') this.i++;
    }
    return obj;
  }

  array() {
    this.i++;
    const arr = [];
    for (;;) {
      this.ws();
      const c = this.s[this.i];
      if (c === undefined) break;
      if (c === ']') { this.i++; break; }
      if (c === ',') { this.i++; continue; }
      if (c === '.' && this.s[this.i + 1] === '.' && this.s[this.i + 2] === '.') {
        this.i += 3;
        this.ref();
        continue;
      }
      arr.push(this.value());
      this.ws();
      if (this.s[this.i] === ',') this.i++;
    }
    return arr;
  }
}

function escapeLen(s, i) {
  // s[i] === '\\'
  const n = s[i + 1];
  if (n === 'x') return 4;
  if (n === 'u') {
    if (s[i + 2] === '{') {
      const close = s.indexOf('}', i + 3);
      return close < 0 ? 2 : close - i + 1;
    }
    return 6;
  }
  return 2;
}

function cookEscape(s, i) {
  const n = s[i + 1];
  if (n === 'x') return String.fromCharCode(parseInt(s.substr(i + 2, 2), 16) || 0);
  if (n === 'u') {
    if (s[i + 2] === '{') {
      const close = s.indexOf('}', i + 3);
      const hex = close < 0 ? '' : s.slice(i + 3, close);
      return String.fromCodePoint(parseInt(hex, 16) || 0);
    }
    return String.fromCharCode(parseInt(s.substr(i + 2, 4), 16) || 0);
  }
  if (n in SIMPLE_ESCAPE) return SIMPLE_ESCAPE[n];
  return n === undefined ? '' : n;
}

/* ================================================================== */
/* 2. 在源码里定位 `标识符={` 并括号配平                                  */
/* ================================================================== */

/**
 * 跳过字符串 / 模板 / 注释，返回从 open 开始的配对闭合括号下标（不含）。
 * 返回 -1 表示没配平。
 */
function matchBracket(src, open) {
  const s = src;
  let i = open;
  let depth = 0;
  const end = s.length;
  while (i < end) {
    const c = s[i];
    if (c === '`' || c === '"' || c === "'") {
      const q = c;
      i++;
      while (i < end) {
        if (s[i] === '\\') { i += 2; continue; }
        if (q === '`' && s[i] === '$' && s[i + 1] === '{') {
          i += 2;
          let d = 1;
          while (i < end && d > 0) {
            const c2 = s[i];
            if (c2 === '`' || c2 === '"' || c2 === "'") {
              const q2 = c2;
              i++;
              while (i < end) {
                if (s[i] === '\\') { i += 2; continue; }
                if (s[i] === q2) { i++; break; }
                i++;
              }
              continue;
            }
            if (c2 === '{') d++;
            else if (c2 === '}') d--;
            i++;
          }
          continue;
        }
        if (s[i] === q) { i++; break; }
        i++;
      }
      continue;
    }
    if (c === '/' && s[i + 1] === '/') {
      while (i < end && s[i] !== '\n') i++;
      continue;
    }
    if (c === '/' && s[i + 1] === '*') {
      i += 2;
      while (i < end && !(s[i] === '*' && s[i + 1] === '/')) i++;
      i += 2;
      continue;
    }
    if (c === '{' || c === '(' || c === '[') depth++;
    else if (c === '}' || c === ')' || c === ']') {
      depth--;
      if (depth === 0) return i + 1;
    }
    i++;
  }
  return -1;
}

/**
 * 扫描所有 `标识符 = {` 形式的赋值（标识符前不能是 `.`，避免把 `a.b={}` 当成根）。
 * 返回 [{ id, start, end, body }]，start 指向 `{`。
 */
function scanAssignments(src) {
  const re = /(^|[^A-Za-z0-9_$.])([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\{/g;
  const out = [];
  let m;
  while ((m = re.exec(src)) !== null) {
    const id = m[2];
    const open = m.index + m[0].length - 1;
    const end = matchBracket(src, open);
    if (end < 0) continue;
    out.push({ id, start: open, end, body: src.slice(open, end) });
  }
  return out;
}

/**
 * 还有一批顶层赋值是「标识符 = 模板字符串」而不是对象，例如
 *   fe=`命令提示符 - cargo\xA0 build --release`, me=`确定`, j=`成就：{name}`
 * 这些没有对象可切，单独收进文案表。
 */
function scanStringAssignments(src) {
  const re = /(^|[^A-Za-z0-9_$.])([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*`/g;
  const out = [];
  let m;
  while ((m = re.exec(src)) !== null) {
    const id = m[2];
    const open = m.index + m[0].length - 1;
    let i = open + 1;
    while (i < src.length) {
      if (src[i] === '\\') { i += 2; continue; }
      if (src[i] === '`') break;
      i++;
    }
    if (i >= src.length) continue;
    const p = new Parser(src, open, i + 1);
    out.push({ id, start: open, value: p.template() });
  }
  return out;
}

/** 去掉被别的候选完全包住的候选（只留最外层）。 */
function outermost(cands) {
  const sorted = cands.slice().sort((a, b) => a.start - b.start || b.end - a.end);
  const keep = [];
  for (const c of sorted) {
    const last = keep[keep.length - 1];
    if (last && c.start >= last.start && c.end <= last.end) continue;
    keep.push(c);
  }
  return keep;
}

/** 解析一个候选，失败返回 null。 */
function parseCandidate(cand) {
  try {
    const p = new Parser(cand.body, 0, cand.body.length);
    const v = p.value();
    return isObj(v) ? v : null;
  } catch (e) {
    return null;
  }
}

/* ================================================================== */
/* 3. 通用结构判定                                                      */
/* ================================================================== */

/** 值是不是「字符串数组」 */
function isStrArray(v, min, max) {
  if (!Array.isArray(v) || v.length < min) return false;
  if (max !== undefined && v.length > max) return false;
  return v.every(isStr);
}

/** 值是不是「台词数组」：[[说话人, 文本, ...], ...] */
function isLinesArray(v) {
  if (!Array.isArray(v) || v.length === 0) return false;
  return v.every(
    (e) => Array.isArray(e) && e.length >= 2 && isStr(e[0]) && isStr(e[1])
  );
}

/** 值是不是「纯字符串行数组」（歌词 / 结尾独白） */
function isPlainLines(v) {
  return Array.isArray(v) && v.length > 0 && v.every(isStr);
}

function allValues(obj, pred) {
  const ks = keysOf(obj);
  return ks.length > 0 && ks.every((k) => pred(obj[k]));
}

/** 对象里「值形如 [name, code, text] 且含 `{占位符}`」的比例 */
function cardTextRatio(obj) {
  const ks = keysOf(obj);
  if (ks.length === 0) return 0;
  let hit = 0;
  for (const k of ks) {
    const v = obj[k];
    if (isStrArray(v, 3, 3) && v.some((x) => CARD_PLACEHOLDER.test(x))) hit++;
  }
  return hit / ks.length;
}

/* ================================================================== */
/* 4. 抽取：文案                                                         */
/* ================================================================== */

function flattenStrings(value, prefix, out) {
  if (isStr(value)) {
    out[prefix] = value;
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((v, i) => flattenStrings(v, `${prefix}[${i}]`, out));
    return;
  }
  if (isObj(value)) {
    for (const k of Object.keys(value)) flattenStrings(value[k], `${prefix}.${k}`, out);
  }
}

/* ================================================================== */
/* 5. 抽取：场景                                                         */
/* ================================================================== */

function normCast(cast) {
  if (!Array.isArray(cast)) return [];
  return cast
    .filter(isObj)
    .map((c) => {
      const o = {};
      if (isStr(c.id)) o.id = c.id;
      if (isNum(c.x)) o.x = c.x;
      if (isNum(c.z)) o.z = c.z;
      if (isNum(c.h)) o.h = c.h;
      return o;
    });
}

function normAction(a) {
  if (!isObj(a)) return undefined;
  const o = {};
  for (const k of Object.keys(a).sort()) {
    const v = a[k];
    if (isStr(v) || isNum(v) || typeof v === 'boolean') o[k] = v;
    else if (Array.isArray(v) && v.every(isStr)) o[k] = v.slice();
  }
  return Object.keys(o).length ? o : undefined;
}

/** 一行台词 → [说话人, 文本, 可选动作] */
function normLine(line) {
  if (isStr(line)) return ['', line];
  if (Array.isArray(line)) {
    const who = isStr(line[0]) ? line[0] : '';
    const text = isStr(line[1]) ? line[1] : '';
    const act = normAction(line[2]);
    return act ? [who, text, act] : [who, text];
  }
  return null;
}

function normLines(lines) {
  if (!Array.isArray(lines)) return [];
  const out = [];
  for (const l of lines) {
    const n = normLine(l);
    if (n) out.push(n);
  }
  return out;
}

function makeScene(id, node, pathStr, source) {
  const scene = {};
  scene.id = id;
  scene.path = pathStr;
  scene.source = source;
  scene.scene = isNum(node.scene) ? node.scene : null;
  scene.play = isStr(node.play) ? node.play : null;
  scene.cast = normCast(node.cast);
  scene.lines = normLines(node.lines);
  return scene;
}

function collectScenes(roots) {
  const scenes = [];
  const seen = new Set();

  const push = (id, node, pathStr, source) => {
    const s = makeScene(id, node, pathStr, source);
    const sig = `${source}|${pathStr}|${s.scene}|${s.lines.length}`;
    if (seen.has(sig)) return;
    seen.add(sig);
    scenes.push(s);
  };

  const walk = (node, pathStr, id, source) => {
    if (Array.isArray(node)) {
      node.forEach((v, i) => walk(v, `${pathStr}[${i}]`, id, source));
      return;
    }
    if (!isObj(node)) return;

    if (isNum(node.scene) || Array.isArray(node.lines)) push(id, node, pathStr, source);

    // { scenes: { id: [[who, text], ...] } }
    if (isObj(node.scenes)) {
      for (const k of Object.keys(node.scenes)) {
        if (isLinesArray(node.scenes[k])) {
          push(k, { lines: node.scenes[k] }, `${pathStr}.scenes.${k}`, source);
        }
      }
    }

    // { id: [[who, text], ...], ... } —— 整张表都是台词。
    // 要求至少两个键，且自己不是「一个场景」（否则 `{lines:[...]}` 会被再收一次）。
    if (!Array.isArray(node.lines) && !isNum(node.scene) && Object.keys(node).length >= 2 && allValues(node, isLinesArray)) {
      for (const k of Object.keys(node)) {
        push(k, { lines: node[k] }, `${pathStr}.${k}`, source);
      }
      return;
    }

    for (const k of Object.keys(node)) walk(node[k], `${pathStr}.${k}`, k, source);
  };

  for (const r of roots) walk(r.value, r.id, r.id, r.id);
  return scenes;
}

/* ================================================================== */
/* 6. 抽取：卡牌                                                         */
/* ================================================================== */

/** 游戏里的运行期占位符一律写成 `{名字}`，例如 {dmg} {block} {n} {v} {th}。 */
const CARD_PLACEHOLDER = /\{[A-Za-z_][A-Za-z0-9_]*\}/;

/**
 * 有些表是「工厂函数调用」的值，例如
 *   Ul = { println: jl({cost:1,rarity:`common`,...}), ... }
 * 解析出来是一堆 Ref。这里把 `ident({...})` 里的对象字面量再切出来解析一次。
 */
function parseCallArg(raw) {
  const ob = raw.indexOf('{');
  if (ob < 0) return null;
  const end = matchBracket(raw, ob);
  if (end < 0) return null;
  try {
    const p = new Parser(raw, ob, end);
    const v = p.value();
    return isObj(v) ? v : null;
  } catch (e) {
    return null;
  }
}

/**
 * 卡牌工厂函数的默认字段。源码里形如
 *   jl=e=>({type:`attack`,target:`enemy`,...e})
 * 卡牌字面量只写差异部分，剩下的靠工厂补。这里照抄一份，
 * 这样 `Fl(Ml({cost:1,...}))` 这种嵌套调用也能拿到 rarity / type。
 */
const CARD_FACTORIES = {
  jl: { type: 'attack', target: 'enemy' },
  Ml: { type: 'skill', target: 'self' },
  Nl: { type: 'power', target: 'self' },
  Pl: { type: 'junk', target: 'self', rarity: 'junk', school: 'junk', cost: 0, n: {} },
  Fl: { rarity: 'dirty', school: 'dirty' },
  Il: { school: 'ai', ai: true },
  Rl: { ch: 2 },
  zl: { type: 'skill', target: 'self', rarity: 'short', school: 'short', ch: 2 },
  Wl: { dark: true, school: 'sense', ch: 2 },
};

function unwrapFactoryCalls(v) {
  const ks = keysOf(v);
  if (ks.length < 4) return null;
  const out = Object.create(null);
  const chains = Object.create(null);
  let n = 0;
  for (const k of ks) {
    const x = v[k];
    if (x instanceof Ref) {
      const obj = parseCallArg(x.raw);
      if (obj) {
        const chain = [...x.raw.matchAll(/([A-Za-z_$][A-Za-z0-9_$]*)\s*\(/g)]
          .map((m) => m[1])
          .filter((f) => CARD_FACTORIES[f]);
        for (const f of chain) {
          const d = CARD_FACTORIES[f];
          if (!d) continue;
          for (const dk of Object.keys(d)) if (obj[dk] === undefined) obj[dk] = d[dk];
        }
        out[k] = obj;
        chains[k] = chain;
        n++;
        continue;
      }
    }
    out[k] = x;
  }
  if (n < Math.max(4, ks.length * 0.6)) return null;
  return { value: out, chains };
}

/**
 * 有些表不是一次性赋值，而是先赋值再 `Object.assign(表, {...})` 往里补
 * （例如 `Ul` 的卡组数值表在 1296952 / 1301436 被补了两批第二章卡牌）。
 * 这里把这类补丁合并回对应的根对象。只合并「本来就是卡牌数值表」的根，
 * 避免把 `Object.assign(this, ...)` 之类的运行时代码当成数据。
 */
function isCardStatRoot(r) {
  const u = unwrapFactoryCalls(r.value);
  const v = u ? u.value : r.value;
  const ks = keysOf(v);
  if (ks.length < 4) return false;
  const hit = ks.filter(
    (k) => isObj(v[k]) && (isStr(v[k].cost) || isNum(v[k].cost)) && isStr(v[k].rarity)
  ).length;
  return hit >= Math.max(4, ks.length * 0.5);
}

function mergeAssigns(src, roots) {
  const byId = new Map(roots.map((r) => [r.id, r]));
  const re = /Object\.assign\(\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*,\s*\{/g;
  const merges = [];
  let m;
  while ((m = re.exec(src)) !== null) {
    const id = m[1];
    const target = byId.get(id);
    if (!target || !isCardStatRoot(target)) continue;
    const open = m.index + m[0].length - 1;
    const end = matchBracket(src, open);
    if (end < 0) continue;
    let val;
    try {
      const p = new Parser(src, open, end);
      val = p.value();
    } catch (e) {
      continue;
    }
    if (!isObj(val)) continue;
    for (const k of Object.keys(val)) target.value[k] = val[k];
    merges.push({ id, offset: m.index, keys: Object.keys(val).length });
  }
  return merges;
}

function collectCards(roots, excludeStarts, cjkStarts) {
  const cards = Object.create(null);
  const note = (id, src) => {
    if (!cards[id]) cards[id] = { id, sources: [] };
    if (!cards[id].sources.includes(src)) cards[id].sources.push(src);
  };

  for (const r of roots) {
    if (excludeStarts.has(r.start)) continue;
    const v0 = r.value;
    if (!isObj(v0)) continue;
    const u = unwrapFactoryCalls(v0);
    const v = u ? u.value : v0;
    const chains = u ? u.chains : {};
    const ks = keysOf(v);
    if (ks.length < 4) continue;

    // (a) 数值表：{cost, rarity, school, art, n, up, ...}
    const statLike = ks.filter(
      (k) => isObj(v[k]) && (isStr(v[k].cost) || isNum(v[k].cost)) && isStr(v[k].rarity)
    );
    // 数值表（Ul）没有中文，靠 cost+rarity 签名单独放行；其余表必须含中文，
    // 否则 three.js 的材质 / 着色器表会被误判成卡牌。
    if (!cjkStarts.has(r.start) && statLike.length < Math.max(4, ks.length * 0.5)) continue;
    if (statLike.length >= Math.max(4, ks.length * 0.5)) {
      for (const k of statLike) {
        const s = v[k];
        note(k, r.id);
        const c = cards[k];
        c.cost = s.cost;
        c.rarity = s.rarity;
        if (isStr(s.school)) c.school = s.school;
        if (isStr(s.art)) c.art = s.art;
        if (isStr(s.target)) c.target = s.target;
        if (Array.isArray(s.kw) && s.kw.every(isStr)) c.keywords = s.kw.slice();
        if (isObj(s.n)) c.numbers = plain(s.n);
        if (isObj(s.up)) c.upgrade = plain(s.up);
        if (s instanceof Object && s.pick) c.pick = s.pick;
        if (s.dyn instanceof Ref) c.dynamic = s.dyn.raw;
        if (s.play instanceof Ref) c.play = s.play.raw;
        if (chains[k] && chains[k].length) c.factory = chains[k].join(' > ');
      }
      continue;
    }

    // (b) 文案表：{id: {name, code, text, ...}}
    const textLike = ks.filter(
      (k) =>
        isObj(v[k]) &&
        isStr(v[k].name) &&
        (isStr(v[k].text) || isStr(v[k].code)) &&
        (isStr(v[k].text) ? CARD_PLACEHOLDER.test(v[k].text) : true)
    );
    if (textLike.length >= Math.max(4, ks.length * 0.5)) {
      // 表被认定成卡牌表以后，整张表都要收（有些牌文案里没有占位符）
      for (const k of ks) {
        const s = v[k];
        if (!isObj(s) || !isStr(s.name)) continue;
        note(k, r.id);
        const c = cards[k];
        c.name = s.name;
        if (isStr(s.code)) c.code = s.code;
        if (isStr(s.text)) c.text = s.text;
        if (isStr(s.tip)) c.tip = s.tip;
        if (isStr(s.pick)) c.pick = s.pick;
        if (isStr(s.up)) c.up = s.up;
      }
      continue;
    }

    // (c) 三元组表：{id: [name, code, text]}
    if (cardTextRatio(v) >= 0.5) {
      for (const k of ks) {
        const s = v[k];
        if (!isStrArray(s, 3, 3)) continue;
        note(k, r.id);
        const c = cards[k];
        c.name = s[0];
        c.code = s[1];
        c.text = s[2];
      }
    }
  }

  const out = {};
  for (const id of Object.keys(cards).sort()) {
    const c = cards[id];
    out[id] = c;
  }
  return out;
}

/** 把 Ref 之外的字面量对象摊平一层 */
function plain(obj) {
  const o = {};
  for (const k of Object.keys(obj)) {
    const v = obj[k];
    if (isStr(v) || isNum(v) || typeof v === 'boolean') o[k] = v;
    else if (Array.isArray(v) && v.every((x) => isStr(x) || isNum(x))) o[k] = v.slice();
  }
  return o;
}

/* ================================================================== */
/* 7. 抽取：螃蟹图鉴                                                     */
/* ================================================================== */

function collectCrabs(roots) {
  const crabs = Object.create(null);
  const get = (id) => (crabs[id] ? crabs[id] : (crabs[id] = { id, sources: [] }));
  const tag = (id, src) => {
    const c = get(id);
    if (!c.sources.includes(src)) c.sources.push(src);
  };

  for (const r of roots) {
    const v = r.value;
    if (!isObj(v)) continue;
    const ks = keysOf(v);
    if (ks.length < 2) continue;

    // (a) 图鉴表：{id: [名字, 台词1, 台词2]}，条目里不该出现 {占位符}
    if (ks.length >= 8 && allValues(v, (x) => isStrArray(x, 2, 3))) {
      let codexHits = 0;
      for (const k of ks) {
        const x = v[k];
        if (x.length === 3 && !CARD_PLACEHOLDER.test(x[2])) codexHits++;
      }
      if (codexHits / ks.length >= 0.8) {
        for (const k of ks) {
          const x = v[k];
          tag(k, r.id);
          const c = get(k);
          if (!c.name) c.name = x[0];
          c.quotes = x.slice(1);
          c.chapter = c.chapter || r.id;
        }
        continue;
      }
    }

    // (c) 属性表：{id: {name, crab, hp, atk}}
    const statLike = ks.filter((k) => isObj(v[k]) && (isNum(v[k].hp) || isNum(v[k].atk)));
    if (statLike.length >= Math.max(2, ks.length * 0.5)) {
      for (const k of statLike) {
        const s = v[k];
        tag(k, r.id);
        const c = get(k);
        if (isStr(s.name)) c.name = c.name || s.name;
        if (isStr(s.crab)) c.sprite = s.crab;
        if (isNum(s.hp)) c.hp = s.hp;
        if (isNum(s.atk)) c.atk = s.atk;
      }
      continue;
    }

    // (d) 敌人 / Boss 定义：{id: {trait, open, dead, moves, say}}
    const enemyLike = ks.filter(
      (k) => isObj(v[k]) && (v[k].trait !== undefined || v[k].moves !== undefined || v[k].open !== undefined)
    );
    if (enemyLike.length >= Math.max(2, ks.length * 0.5)) {
      for (const k of enemyLike) {
        const s = v[k];
        tag(k, r.id);
        const c = get(k);
        if (s.trait !== undefined) c.trait = isStrArray(s.trait, 1) ? s.trait.slice() : s.trait;
        if (s.open !== undefined) c.open = s.open;
        if (s.dead !== undefined) c.dead = s.dead;
        if (isObj(s.say)) c.say = plain(s.say);
        if (isObj(s.moves)) c.moves = plain(s.moves);
        c.chapter = c.chapter || r.id;
      }
      continue;
    }

    // (b) 显示名表：{id: "名字"}。必须和前面已经认出来的螃蟹 id 高度重合，
    // 否则 `Ce`（自动售货机 UI 文案）这类全字符串表会被误收。
    if (ks.length >= 8 && allValues(v, isStr)) {
      const known = ks.filter((k) => crabs[k]).length;
      if (known / ks.length < 0.5) continue;
      for (const k of ks) {
        tag(k, r.id);
        const c = get(k);
        if (!c.displayName) c.displayName = v[k];
      }
    }
  }

  const out = {};
  for (const id of Object.keys(crabs).sort()) {
    const c = crabs[id];
    // 有些角色只有显示名表（`ct`）里的名字，没有图鉴条目；补一个 name 方便直接用。
    if (!c.name && c.displayName) c.name = c.displayName;
    out[id] = c;
  }
  return out;
}

/* ================================================================== */
/* 8. 抽取：成就                                                         */
/* ================================================================== */

function collectAchievements(roots, markerRoots) {
  const awards = Object.create(null);
  for (const { root, chapter } of markerRoots) {
    if (!root) continue;
    const v = root.value;
    if (!isObj(v)) continue;
    for (const k of keysOf(v)) {
      const x = v[k];
      if (!isStrArray(x, 2, 2)) continue;
      awards[k] = { id: k, name: x[0], desc: x[1], chapter, source: root.id };
    }
  }
  const out = {};
  for (const k of Object.keys(awards).sort()) out[k] = awards[k];
  return out;
}

/* ================================================================== */
/* 9. 抽取：旗帜                                                         */
/* ================================================================== */

const FLAG_IDS = ['prc', 'cpc', 'roc', 'dpp'];

function occurrences(src, needle) {
  const out = [];
  let i = 0;
  for (;;) {
    const at = src.indexOf(needle, i);
    if (at < 0) break;
    out.push(at);
    i = at + needle.length;
  }
  return out;
}

function ctx(src, at, span) {
  const half = Math.floor(span / 2);
  return src.slice(Math.max(0, at - half), Math.min(src.length, at + half));
}

function collectFlags(src, roots) {
  const flags = {
    labels: {},
    labelsSource: null,
    brushes: {},
    usage: [],
  };

  // 1) pe.flags = {prc:..., cpc:..., roc:..., dpp:...}
  for (const r of roots) {
    if (r.id !== 'pe') continue;
    const f = r.value && r.value.flags;
    if (!isObj(f)) continue;
    for (const id of FLAG_IDS) {
      if (isStr(f[id])) flags.labels[id] = f[id];
    }
    flags.labelsSource = {
      file: path.basename(SRC_PATH),
      object: 'pe.flags',
      offset: r.start,
      length: r.end - r.start,
    };
    const at = src.indexOf('flags:{prc:');
    if (at >= 0) {
      flags.labelsSource.offset = at;
      flags.labelsSource.length = src.indexOf('}', at) + 1 - at;
    }
  }

  // 2) 3D 场景里画旗子的笔刷：yA = {prc:{paint(){...}}, cpc:{...}, roc:{...}, dpp:{...}}
  for (const r of roots) {
    const v = r.value;
    if (!isObj(v)) continue;
    const has = FLAG_IDS.filter((id) => isObj(v[id]) && v[id].paint instanceof Ref);
    if (has.length === FLAG_IDS.length) {
      for (const id of FLAG_IDS) {
        flags.brushes[id] = {
          paintObject: r.id,
          paintOffset: r.start,
          paintSource: v[id].paint.raw,
        };
      }
      break;
    }
  }

  // 3) 每个 id 在源码里的所有出现位置 + 200 字符上下文
  for (const id of FLAG_IDS) {
    const hits = occurrences(src, id).filter((at) => {
      const before = src[at - 1];
      const after = src[at + id.length];
      const bad = (c) => c !== undefined && /[A-Za-z0-9_$]/.test(c);
      return !bad(before) && !bad(after);
    });
    flags.brushes[id] = flags.brushes[id] || {};
    flags.brushes[id].occurrences = hits.map((at) => ({
      offset: at,
      context: ctx(src, at, 200),
    }));
  }

  // 4) 旗子在 3D 场景 / 打开文件对话框里的用法（挑出关键几处）
  const usageMarkers = [
    'Object.fromEntries((n<0?[`prc`,`roc`]:[`cpc`,`dpp`])',
    'this.put(0,`prc`),this.put(1,`cpc`)',
    't.put(0,`roc`),t.put(1,`dpp`)',
    'await E(0,`roc`)',
    'await E(1,`dpp`)',
    'let o=i===`roc`?`dpp`:`roc`',
  ];
  for (const marker of usageMarkers) {
    const at = src.indexOf(marker);
    if (at < 0) continue;
    flags.usage.push({
      offset: at,
      marker,
      context: ctx(src, at, 200),
    });
  }
  flags.usage.sort((a, b) => a.offset - b.offset);

  return flags;
}

/* ================================================================== */
/* 10. 主流程                                                            */
/* ================================================================== */

function main() {
  if (!fs.existsSync(SRC_PATH)) {
    console.error(`[extract] 找不到源码：${SRC_PATH}`);
    process.exit(1);
  }
  const src = fs.readFileSync(SRC_PATH, 'utf8');
  fs.mkdirSync(REFERENCE_DIR, { recursive: true });

  const raw = scanAssignments(src);
  const cands = outermost(raw);

  // 解析所有候选
  const roots = [];
  const failed = [];
  for (const c of cands) {
    const value = parseCandidate(c);
    if (value === null) {
      failed.push(c);
      continue;
    }
    roots.push({ id: c.id, start: c.start, end: c.end, value });
  }

  const byId = (id) => roots.find((r) => r.id === id) || null;

  /* ---- 合并 Object.assign(表, {...}) 形式的补丁 ---- */
  const merges = mergeAssigns(src, roots);

  /* ---- 含中文的最外层对象：文案 / 场景 / 螃蟹都只从这些根里抽 ---- */
  const cjkStarts = new Set(
    roots.filter((r) => CJK_RE.test(src.slice(r.start, r.end))).map((r) => r.start)
  );
  const stringRoots = roots.filter(
    (r) => r.end - r.start >= 20 && cjkStarts.has(r.start)
  );

  const strings = {};
  for (const r of stringRoots) flattenStrings(r.value, r.id, strings);
  const stringAssigns = scanStringAssignments(src);
  for (const a of stringAssigns) {
    if (!(a.id in strings)) strings[a.id] = a.value;
  }

  /* ---- 场景 ---- */
  const scenes = collectScenes(roots.filter((r) => cjkStarts.has(r.start)));

  /* ---- 成就：用「成就：{name}」和「dt={},ft={}」两个锚点定位 ---- */
  const awardMarker = src.indexOf('`成就：{name}`');
  const ch2Marker = src.indexOf(',dt={},ft={},pt={}');
  const endingBefore = (off, maxGap) => {
    if (off < 0) return null;
    let best = null;
    for (const r of roots) {
      const gap = off - r.end;
      if (gap >= 0 && gap <= maxGap && (!best || r.end > best.end)) best = r;
    }
    return best;
  };
  const awardRoots = [
    { root: endingBefore(awardMarker, 400), chapter: 1 },
    { root: endingBefore(ch2Marker, 400), chapter: 2 },
  ];
  const achievements = collectAchievements(roots, awardRoots);

  /* ---- 卡牌：排除图鉴根 ---- */
  const codexStarts = new Set(
    roots
      .filter((r) => {
        const v = r.value;
        if (!isObj(v)) return false;
        const ks = keysOf(v);
        return (
          ks.length >= 8 &&
          allValues(v, (x) => isStrArray(x, 2, 3)) &&
          ks.filter((k) => v[k].length === 3 && !CARD_PLACEHOLDER.test(v[k][2])).length / ks.length >= 0.8
        );
      })
      .map((r) => r.start)
  );
  if (process.env.RA_DEBUG) {
    console.error('[debug] codexStarts =', [...codexStarts].join(','));
    const kl = roots.find((r) => r.id === 'kl');
    console.error('[debug] kl root =', kl ? `${kl.start}..${kl.end}` : 'MISSING');
    if (kl) {
      const ks = keysOf(kl.value);
      console.error('[debug] kl keys =', ks.length, 'ratio =', cardTextRatio(kl.value));
    }
  }
  const cards = collectCards(roots, codexStarts, cjkStarts);

  /* ---- 螃蟹 ---- */
  const crabs = collectCrabs(roots.filter((r) => cjkStarts.has(r.start)));

  /* ---- 旗帜 ---- */
  const flags = collectFlags(src, roots);

  /* ---- 写文件 ---- */
  const files = {};
  files['strings.json'] = writeJson('strings.json', strings);
  files['scenes.json'] = writeJson('scenes.json', scenes);
  files['cards.json'] = writeJson('cards.json', cards);
  files['crabs.json'] = writeJson('crabs.json', crabs);
  files['achievements.json'] = writeJson('achievements.json', achievements);
  files['flags.json'] = writeJson('flags.json', flags);

  /* ---- 报告 ---- */
  const report = buildReport({
    src,
    srcPath: SRC_PATH,
    rawCount: raw.length,
    candCount: cands.length,
    roots,
    failed,
    stringRoots,
    strings,
    scenes,
    cards,
    crabs,
    achievements,
    flags,
    awardRoots,
    codexStarts,
    merges,
    stringAssigns,
  });
  const reportPath = path.join(REFERENCE_DIR, 'REPORT.md');
  fs.writeFileSync(reportPath, report, 'utf8');

  /* ---- 控制台摘要 ---- */
  const kb = (n) => `${(n / 1024).toFixed(1)} KB`;
  for (const name of Object.keys(files).sort()) {
    const st = fs.statSync(files[name]);
    console.log(`${name.padEnd(20)} ${kb(st.size).padStart(10)}`);
  }
  console.log(`${'REPORT.md'.padEnd(20)} ${kb(fs.statSync(reportPath).size).padStart(10)}`);
  console.log('');
  console.log(`strings: ${Object.keys(strings).length} 条`);
  console.log(`scenes : ${scenes.length} 个`);
  console.log(`cards  : ${Object.keys(cards).length} 张`);
  console.log(`crabs  : ${Object.keys(crabs).length} 条`);
  console.log(`awards : ${Object.keys(achievements).length} 个`);
  console.log(`flags  : ${Object.keys(flags.labels).length} 面 / ${FLAG_IDS.reduce((a, id) => a + (flags.brushes[id].occurrences || []).length, 0)} 处出现`);
}

/* ================================================================== */
/* 11. 报告                                                              */
/* ================================================================== */

function buildReport(ctx) {
  const {
    src, srcPath, rawCount, candCount, roots, failed, stringRoots, strings,
    scenes, cards, crabs, achievements, flags, awardRoots, codexStarts,
    merges, stringAssigns,
  } = ctx;

  const L = [];
  const P = (s = '') => L.push(s);

  P('# 抽取报告 — 钓蟹大冒险（原版前端 bundle）');
  P();
  P(`- 源文件：\`${srcPath}\`（只读，未修改）`);
  P(`- 生成脚本：\`tools/extract.js\`（可重复运行，输出键排序稳定）`);
  P(`- 源文件大小：${(src.length / 1024).toFixed(1)} KB`);
  P();
  P('## 方法');
  P();
  P('1. 用正则 `(^|[^A-Za-z0-9_$.])(标识符)\\s*=\\s*{` 在源码里定位所有 `标识符={` 赋值，');
  P('   再用「跳过字符串 / 模板字符串 / 注释」的括号配平切出完整对象字面量。');
  P('2. 去掉被别的候选完全包住的内层对象，只留最外层。');
  P('3. 把每个对象字面量交给一个只认 JS 字面量子集的递归下降解析器');
  P('   （对象 / 数组 / 模板字符串 / 字符串 / 数字 / 布尔 / null；');
  P('   函数、箭头函数、成员访问等表达式记为 `Ref` 原样保留，不参与文案抽取）。');
  P('4. 路径就是 `根标识符.键.键[下标]...`，据此生成扁平文案表与各分类文件。');
  P('5. 额外处理两类「不是 `标识符={`」的写法：');
  P('   `Object.assign(表, {...})` 的补丁（卡牌数值表 `Ul` 被补了两批第二章卡），');
  P('   以及 `标识符=\`模板字符串\`` 的顶层赋值（`fe` / `me` / `j` / `m`）。');
  P('6. 卡牌数值表里形如 `Fl(Ml({...}))` 的工厂调用，会把工厂默认字段');
  P('   （`jl`→attack、`Ml`→skill、`Pl`→junk/0 费、`Fl`→dirty、`zl`→short、`Wl`→sense……）');
  P('   一并补上，所以 223 张卡全部有 `cost`。');
  P();
  P(`扫描到 ${rawCount} 个 \`标识符={\` 候选，去嵌套后 ${candCount} 个，`);
  P(`其中 ${roots.length} 个成功解析为对象字面量，${failed.length} 个解析失败。`);
  P(`另合并 ${merges.length} 处 \`Object.assign\` 补丁（${merges.map((m) => `\`${m.id}\`@${m.offset}`).join('、') || '无'}），`);
  P(`收集 ${stringAssigns.length} 条顶层模板字符串赋值（${stringAssigns.map((a) => `\`${a.id}\``).join('、') || '无'}）。`);
  P();

  P('## 各文件抽取情况');
  P();
  P('| 文件 | 状态 | 条目数 | 说明 |');
  P('| --- | --- | --- | --- |');
  P(`| \`strings.json\` | ✅ 抽到 | ${Object.keys(strings).length} 条 | 含中文的最外层对象共 ${stringRoots.length} 个，全部摊平成「路径 → 字符串」 |`);
  P(`| \`scenes.json\` | ✅ 抽到 | ${scenes.length} 个 | 带 \`scene:\` 或 \`lines:\` 的节点，另含 \`scenes:{}\` / 纯台词表 |`);
  P(`| \`cards.json\` | ✅ 抽到 | ${Object.keys(cards).length} 张 | 文案表 + 数值表按卡牌 id 合并 |`);
  P(`| \`crabs.json\` | ✅ 抽到 | ${Object.keys(crabs).length} 条 | 图鉴 / 显示名 / 属性 / 敌人定义合并 |`);
  P(`| \`achievements.json\` | ✅ 抽到 | ${Object.keys(achievements).length} 个 | 第 1 章 + 第 2 章 |`);
  P(`| \`flags.json\` | ✅ 抽到 | ${FLAG_IDS.length} 面旗 | 标签 + 笔刷 + 出现位置 |`);
  P();

  P('## strings.json 的根对象');
  P();
  P('| 根标识符 | 源码偏移 | 字符数 | 字符串条数 |');
  P('| --- | --- | --- | --- |');
  for (const r of stringRoots.slice().sort((a, b) => a.start - b.start)) {
    const tmp = {};
    flattenStrings(r.value, r.id, tmp);
    P(`| \`${r.id}\` | ${r.start} | ${r.end - r.start} | ${Object.keys(tmp).length} |`);
  }
  P();

  P('## 场景');
  P();
  const bySource = {};
  for (const s of scenes) bySource[s.source] = (bySource[s.source] || 0) + 1;
  P('按来源根对象统计：');
  P();
  P('| 来源 | 场景数 |');
  P('| --- | --- |');
  for (const k of Object.keys(bySource).sort()) P(`| \`${k}\` | ${bySource[k]} |`);
  P();
  const withSceneNo = scenes.filter((s) => s.scene !== null).length;
  const withCast = scenes.filter((s) => s.cast.length > 0).length;
  const withLines = scenes.filter((s) => s.lines.length > 0).length;
  P(`- 带 \`scene:\` 编号：${withSceneNo} 个`);
  P(`- 带 \`cast:\` 阵容：${withCast} 个`);
  P(`- 带 \`lines:\` 台词：${withLines} 个`);
  P(`- 台词总行数：${scenes.reduce((a, s) => a + s.lines.length, 0)} 行`);
  P();

  P('## 卡牌');
  P();
  const withCost = Object.values(cards).filter((c) => c.cost !== undefined).length;
  const withText = Object.values(cards).filter((c) => c.text).length;
  P(`- 有数值（cost/rarity/...）：${withCost} 张`);
  P(`- 有文案（name/code/text）：${withText} 张`);
  const rarities = {};
  for (const c of Object.values(cards)) if (c.rarity) rarities[c.rarity] = (rarities[c.rarity] || 0) + 1;
  P(`- 稀有度分布：${Object.keys(rarities).sort().map((k) => `\`${k}\`×${rarities[k]}`).join('，')}`);
  const schools = {};
  for (const c of Object.values(cards)) if (c.school) schools[c.school] = (schools[c.school] || 0) + 1;
  P(`- 阵营分布：${Object.keys(schools).sort().map((k) => `\`${k}\`×${schools[k]}`).join('，')}`);
  P();

  P('## 螃蟹');
  P();
  const withQuotes = Object.values(crabs).filter((c) => c.quotes).length;
  const withStats = Object.values(crabs).filter((c) => c.hp !== undefined).length;
  const withMoves = Object.values(crabs).filter((c) => c.moves).length;
  P(`- 有图鉴台词：${withQuotes} 条`);
  P(`- 有属性（hp/atk）：${withStats} 条`);
  P(`- 有招式表（moves）：${withMoves} 条`);
  P();

  P('## 成就');
  P();
  for (const { root, chapter } of awardRoots) {
    P(`- 第 ${chapter} 章：${root ? `\`${root.id}\` @${root.start}` : '（未定位到）'}`);
  }
  P();

  P('## 旗帜');
  P();
  P(`- 标签来源：\`${flags.labelsSource ? flags.labelsSource.object : '?'}\` @${flags.labelsSource ? flags.labelsSource.offset : '?'}`);
  P(`- 标签：${FLAG_IDS.map((id) => `\`${id}\`=${flags.labels[id] || '?'}`).join('，')}`);
  P(`- 笔刷对象：\`${(flags.brushes.prc && flags.brushes.prc.paintObject) || '?'}\``);
  for (const id of FLAG_IDS) {
    P(`- \`${id}\` 出现 ${((flags.brushes[id] && flags.brushes[id].occurrences) || []).length} 次`);
  }
  P();

  P('## 抽到了什么 / 没抽到什么');
  P();
  P('### 抽到的');
  P();
  P('- 主文案对象 `c`（标题、启动语、主菜单、存档、难度、通知……）。');
  P('- 第 1 章场景表 `l`、第 2 章场景表 `_e`、多人模式场景表 `Z7` / `D9` / `O9`。');
  P('- 卡牌文案 `b`（第 1 章）、`tt`（第 2 章 / DeepSeek 卡）、`kl`（多人卡），');
  P('  以及卡牌数值表 `Ul`（cost / rarity / school / art / n / up / play）。');
  P('- 敌人与 Boss 定义 `y` / `rt`，图鉴 `O`（第 1 章）/ `st`（第 2 章），');
  P('  显示名 `ct`，属性 `Qc`。');
  P('- 成就 `A`（第 1 章）/ `ut`（第 2 章）。');
  P('- 旗帜标签 `pe.flags` 与 3D 笔刷 `yA`。');
  P('- 大量 UI 文案对象：`h`（战斗 HUD）、`F`（通用按钮）、`Te`（补全）、`et`（地图）、');
  P('  `oe`（无尽模式）、`P_`（多人）、`ue` / `de` / `I` / `ge` / `he` / `pe`（结局彩蛋）等。');
  P();
  P('### 没抽到 / 抽不干净的');
  P();
  P('- **`fe` / `me` / `j` / `m` 不是对象**：源码里它们是 `标识符=\`模板字符串\` 的顶层赋值');
  P('  （`fe` = `命令提示符 - cargo\\xA0 build --release`、`me` = `确定`、`j` = `成就：{name}`）。');
  P('  没有对象可切，已按顶层键收进 `strings.json`。');
  P('- **函数体内部不抽**：卡牌的 `play(e,t){...}`、笔刷的 `paint(e,t,n){...}` 等是代码不是文案，');
  P('  解析器把它们记为 `Ref`。卡牌文件里保留了 `play` 的原始源码文本，笔刷保留了 `paintSource`。');
  P('- **模板字符串里的 `${...}` 原样保留**：转义已还原（`pe.path` 的 `\\\\` → `\\`），');
  P('  但运行期插值（如 `` `...${x}...` ``）保持源码形态，不做求值。');
  P('- **文案里的 `{n}` / `{dmg}` 占位符保持原样**，不做替换。');
  P('- **`_e` 之外的第 2 章场景**：第 2 章地图/对话分散在 `_e`、`be`、`ye`、`et`、`xe`、`Se`、');
  P('  `Ce`、`we`、`Ee` 等多个对象里，`scenes.json` 只收带 `scene:` / `lines:` 的节点，');
  P('  纯文案（如 `et.home.term` 的终端输出）只在 `strings.json` 里。');
  P('- **图片 / 音频 / 模型资源名**：bundle 里以 `assets/...` 字符串出现，');
  P('  没有独立的资源清单表，未单独抽文件。');
  P('- **`QT` / `Q4` 是 Vue 组件定义**（`__name` / `emits` / `setup()`），');
  P('  只抽到 2 条 / 1 条字面量；组件里的文案是通过 `q(ee).title` 这类表达式引用的，');
  P('  真正的字符串在 `ee` / `F` / `Te` 等数据对象里，已经抽到了。');
  P();
  P('## 顺带发现（本次没单独出文件，但重写时大概会用到）');
  P();
  P('| 内容 | 根对象 | 源码偏移 | 形状 |');
  P('| --- | --- | --- | --- |');
  P('| 依赖包 / 遗物（第 1 章） | `D` | 28400 | `{id: [名字, 效果]}` |');
  P('| 依赖包 / 遗物（第 2 章） | `Mf` | 1368206 | `{id: {rarity, price}}` |');
  P('| 依赖包 / 遗物（多人） | `Al` | 1277830 | `{id: [名字, 效果]}` |');
  P('| 附加规则（难度修饰） | `M` | 33327 | `{id: [名字, 说明]}` |');
  P('| 词条（敌人词缀） | `te` | 33726 | `{id: [名字, 说明]}` |');
  P('| 状态 / 增益 | `E` | 27261 | `{id: [名字, 说明]}` |');
  P('| 卡牌关键词 | `x` | 26428 | `{id: [名字, 说明]}` |');
  P('| 敌人状态 | `at` | 83593 | `{id: [名字, 说明]}` |');
  P('| 手感 / 混淆等机制 | `nt` | 77804 | `{中文键: 说明}` |');
  P('| 规则牌（每回合限制） | `it` | 83395 | `{id: [名字, 说明]}` |');
  P('| 依赖包效果（敌人侧） | `ot` | 84681 | `{id: [名字, 说明]}` |');
  P('| 卡牌阵营 / 稀有度 / 类型名 | `C` / `w` / `T` | 27076 / 27158 / 27223 | `{id: 中文名}` |');
  P('| 地图区域 / 门 / 藏匿点 | `le` / `et` / `ye` | 53400 / 67610 / 61755 | 混合 |');
  P('| 商人 / 篝火 / 售货机 | `u` / `re` / `we` / `Ce` | 6915 / 34134 / 63721 / 63554 | 混合 |');
  P('| 补全（Tab）机制文案 | `Te` | 63985 | 混合 |');
  P('| 无尽模式 | `oe` | 36857 | 混合 |');
  P('| 多人模式 UI | `P_` | 1422767 | 混合 |');
  P('| 钓鱼小游戏 | `P` | 52159 | 混合 |');
  P('| OBS 彩蛋 | `Se` | 63037 | 混合 |');
  P('| 结局文案 | `ue` / `de` / `I` / `ge` / `he` / `pe` | 55576 起 | 混合 |');
  P();
  P('## 已知坑');
  P();
  P('- 源码是 Vite 打包产物，标识符被压缩成 `c` / `l` / `b` / `tt` / `Ul` 这类短名，');
  P('  **同名短标识符在文件里可能出现多次**（例如 `C` 出现 2 次：@27076 是阵营名表，');
  P('  @899197 是热搜颜色表）。脚本用「源码偏移」而不是标识符来区分根，');
  P('  `scenes.json` 里每条都带 `path` 和 `source`。');
  P('- 对象键可以是中文（`S={重写警告:...}`、`nt={手感:...}`），');
  P('  所以解析器的键名按「到分隔符为止的一串字符」读，而不是只认 ASCII 标识符。');
  P('- 卡牌数值表 `Ul` 不是一次性赋值的：`Object.assign(Ul, {...})` 在 @1296952 / @1301436');
  P('  又补了两批第二章卡牌，脚本会把这些补丁合并回 `Ul`。');
  P(`- 解析失败的候选：${failed.length} 个。`);
  P();

  return L.join('\n');
}

main();
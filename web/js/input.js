// 输入：鼠标 / 触摸 / 键盘。
// 命中区由渲染层每帧登记，这里只做坐标换算和事件分发。

import { clamp } from './render.js';

export class Input {
  constructor(canvas, rd, store, ui, dispatch) {
    this.canvas = canvas;
    this.rd = rd;
    this.store = store;
    this.ui = ui;
    this.dispatch = dispatch;
    this.pressId = null;
    this.drag = null;
    this.bind();
  }

  bind() {
    const c = this.canvas;
    c.addEventListener('pointerdown', (e) => this.onDown(e));
    c.addEventListener('pointermove', (e) => this.onMove(e));
    c.addEventListener('pointerup', (e) => this.onUp(e));
    c.addEventListener('pointercancel', () => this.cancel());
    c.addEventListener('pointerleave', () => {
      this.ui.hover = null;
      this.setCursor(null);
    });
    c.addEventListener('wheel', (e) => this.onWheel(e), { passive: false });
    c.addEventListener('contextmenu', (e) => e.preventDefault());
    window.addEventListener('keydown', (e) => this.onKey(e));
  }

  local(e) {
    const rect = this.canvas.getBoundingClientRect();
    return this.rd.toLogical(e.clientX - rect.left, e.clientY - rect.top);
  }

  setCursor(region) {
    const c = this.canvas;
    c.classList.remove('is-pointer', 'is-grab', 'is-grabbing');
    if (!region) return;
    if (region.scrollKey) c.classList.add('is-grab');
    else if (region.onClick || region.onDrag) c.classList.add('is-pointer');
  }

  onDown(e) {
    const p = this.local(e);
    if (!p) return;
    const ui = this.ui;

    // 点别处时先收起输入框
    if (ui.field) {
      const hit0 = this.rd.hit(p.x, p.y);
      if (!hit0 || hit0.id !== ui.field) this.dispatch('blurField');
    }

    const hit = this.rd.hit(p.x, p.y);
    if (!hit) return;
    e.preventDefault();

    if (hit.scrollKey || hit.onDrag) {
      this.drag = { region: hit, lastX: p.x, lastY: p.y, x0: p.x, y0: p.y, moved: false };
      this.setCursor(hit);
      try {
        this.canvas.setPointerCapture(e.pointerId);
      } catch (err) {
        /* 忽略 */
      }
      return;
    }
    if (hit.onClick) {
      this.pressId = hit.id;
      ui.press = hit.id;
    }
  }

  onMove(e) {
    const p = this.local(e);
    if (!p) {
      this.ui.hover = null;
      return;
    }
    const ui = this.ui;

    if (this.drag) {
      const d = this.drag;
      const dx = p.x - d.lastX;
      const dy = p.y - d.lastY;
      d.lastX = p.x;
      d.lastY = p.y;
      if (Math.abs(p.x - d.x0) + Math.abs(p.y - d.y0) > 4) d.moved = true;
      if (d.region.scrollKey) {
        const key = d.region.scrollKey;
        const max = d.region.scrollMax || 0;
        ui.scroll[key] = clamp((ui.scroll[key] || 0) - dy, 0, max);
      } else if (d.region.onDrag) {
        d.region.onDrag(p.x, p.y);
      }
      return;
    }

    const hit = this.rd.hit(p.x, p.y);
    ui.hover = hit ? hit.id : null;
    this.setCursor(hit);
  }

  onUp(e) {
    const p = this.local(e);
    const ui = this.ui;

    if (this.drag) {
      const d = this.drag;
      this.drag = null;
      this.setCursor(null);
      if (!d.moved && d.region.onClick && p) {
        const hit = this.rd.hit(p.x, p.y);
        if (hit === d.region) d.region.onClick();
      }
      return;
    }

    const pressed = this.pressId;
    this.pressId = null;
    ui.press = null;
    if (!pressed || !p) return;
    const hit = this.rd.hit(p.x, p.y);
    if (hit && hit.id === pressed && hit.onClick) hit.onClick();
  }

  cancel() {
    this.drag = null;
    this.pressId = null;
    this.ui.press = null;
  }

  onWheel(e) {
    const p = this.local(e);
    if (!p) return;
    const hit = this.rd.hit(p.x, p.y);
    if (!hit || !hit.scrollKey) return;
    e.preventDefault();
    const key = hit.scrollKey;
    const max = hit.scrollMax || 0;
    const step = e.deltaMode === 1 ? e.deltaY * 40 : e.deltaY;
    this.ui.scroll[key] = clamp((this.ui.scroll[key] || 0) + step, 0, max);
  }

  onKey(e) {
    const ui = this.ui;
    // 输入框活着的时候，键盘全部交给它
    if (ui.field) return;

    const k = e.key;
    const scr = this.store.screen;

    if (k === 'Escape') {
      e.preventDefault();
      this.dispatch('back');
      return;
    }
    if (k === 's' || k === 'S') {
      e.preventDefault();
      this.dispatch('goto', 'settings');
      return;
    }
    if (scr === 'story' && (k === ' ' || k === 'Enter')) {
      e.preventDefault();
      this.dispatch('storyAdvance');
      return;
    }
    if (k === ' ' || k === 'Spacebar' || k === 'Enter') {
      e.preventDefault();
      this.dispatch('activate');
      return;
    }
    if (k >= '1' && k <= '9' && k.length === 1) {
      e.preventDefault();
      this.dispatch('digit', Number(k));
      return;
    }
    if (k === 'e' || k === 'E') {
      e.preventDefault();
      this.dispatch('endturn');
      return;
    }
    if (k === 'Tab' || k === 'ArrowRight' || k === 'ArrowDown') {
      e.preventDefault();
      this.dispatch('focusMove', 1);
      return;
    }
    if (k === 'ArrowLeft' || k === 'ArrowUp') {
      e.preventDefault();
      this.dispatch('focusMove', -1);
    }
  }
}
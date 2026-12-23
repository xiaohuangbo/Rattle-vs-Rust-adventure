// 隐藏输入框：画布负责显示，这个 <input> 只负责取键盘输入。
// 移动端软键盘只有在真实 input 获得焦点时才会弹出来，所以必须用它。

export class TextField {
  constructor() {
    this.el = null;
    this.activeId = null;
    this.onInput = null;   // (value) => void
    this.onSubmit = null;  // () => void
    this.onBlur = null;    // () => void
  }

  ensure() {
    if (this.el) return this.el;
    const el = document.createElement('input');
    el.type = 'text';
    el.className = 'field-input';
    el.autocomplete = 'off';
    el.autocapitalize = 'off';
    el.spellcheck = false;
    el.setAttribute('aria-hidden', 'true');
    el.tabIndex = -1;
    document.body.appendChild(el);

    el.addEventListener('input', () => {
      if (this.onInput) this.onInput(el.value);
    });
    el.addEventListener('keydown', (e) => {
      // 输入框活着的时候，游戏快捷键全部让位
      e.stopPropagation();
      if (e.key === 'Enter') {
        e.preventDefault();
        if (this.onSubmit) this.onSubmit();
      } else if (e.key === 'Escape') {
        e.preventDefault();
        this.blur();
      }
    });
    el.addEventListener('blur', () => {
      if (this.activeId == null) return; // blur() 已经处理过，别重复回调
      const cb = this.onBlur;
      this.activeId = null;
      el.style.display = 'none';
      if (cb) cb();
    });
    this.el = el;
    return el;
  }

  /** rect 是客户端像素坐标（已经乘过 scale / 加过 letterbox 偏移） */
  focus(id, rect, value, secret) {
    const el = this.ensure();
    this.activeId = id;
    el.type = secret ? 'password' : 'text';
    el.value = value || '';
    el.style.left = Math.round(rect.x) + 'px';
    el.style.top = Math.round(rect.y) + 'px';
    el.style.width = Math.max(40, Math.round(rect.w)) + 'px';
    el.style.height = Math.max(24, Math.round(rect.h)) + 'px';
    el.style.display = 'block';
    try {
      el.focus({ preventScroll: true });
    } catch (e) {
      el.focus();
    }
    const n = el.value.length;
    try {
      el.setSelectionRange(n, n);
    } catch (e) {
      /* 某些输入法下会抛，忽略 */
    }
  }

  setValue(v) {
    if (this.el && this.activeId) this.el.value = v;
  }

  blur() {
    const wasActive = this.activeId != null;
    this.activeId = null;
    if (this.el) {
      this.el.style.display = 'none';
      this.el.blur();
    }
    if (wasActive && this.onBlur) this.onBlur();
  }

  get value() {
    return this.el ? this.el.value : '';
  }
}

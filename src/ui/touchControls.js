import { abs, hypot, min, ss } from '../core/math.js';

const KM = {
  KeyW: 'u',
  ArrowUp: 'u',
  KeyS: 'd',
  ArrowDown: 'd',
  KeyA: 'l',
  ArrowLeft: 'l',
  KeyD: 'r',
  ArrowRight: 'r'
};

export class TouchAndInputController {
  constructor(canvas, game) {
    this.canvas = canvas;
    this.game = game;

    this.touchUI = window.matchMedia('(pointer:coarse)').matches;
    this.joy = null;
    this.drag = null;
    this.joyEl = document.getElementById('joy');
    this.joyK = this.joyEl.querySelector('i');
    this._tq = null;
    this._tqTime = -1e4;

    this.setTouchMode(this.touchUI);
    this._bindKeyboard();
    this._bindCanvasPointers();
    this._bindTouchButtons();
    this._bindMobileButtonFix();
  }

  setTouchMode(enabled) {
    this.touchUI = !!enabled;
    document.body.classList.toggle('touch', this.touchUI);
  }

  isTouchUI() {
    return this.touchUI;
  }

  isDraggingCamera() {
    return !!this.drag;
  }

  resetTouchVisuals() {
    this.joy = null;
    this.drag = null;
    this.joyK.style.transform = '';
    this.joyEl.style.cssText = '';
  }

  _bindKeyboard() {
    window.addEventListener('keydown', (e) => {
      const game = this.game;
      if (game.mode === 'title') {
        const d = KM[e.code];
        if (d === 'l' || d === 'r') {
          e.preventDefault();
          game.escolhe(d === 'l' ? 'bilili' : 'zilu');
          if (document.activeElement?.classList.contains('av')) {
            document.querySelector('.av[aria-checked="true"]')?.focus();
          }
        } else if (
          (e.code === 'Enter' || e.code === 'Space') &&
          !e.repeat &&
          game.ui.isReady() &&
          (document.activeElement?.tagName !== 'BUTTON' ||
            (e.code === 'Enter' && document.activeElement.matches('.av[aria-checked="true"]')))
        ) {
          e.preventDefault();
          game.startGame();
        }
        return;
      }

      if (e.code === 'Escape' || e.code === 'KeyP') {
        if (game.mode === 'play') game.setMode('paused');
        else if (game.mode === 'paused') game.setMode('play');
        return;
      }

      if (game.mode !== 'play') return;
      if (KM[e.code] || ['Space', 'ShiftLeft', 'ShiftRight'].includes(e.code)) {
        e.preventDefault();
      }
      if (e.repeat) return;

      game.keys.add(e.code);
      switch (e.code) {
        case 'Space':
          game.inp.jump = 1;
          break;
        case 'KeyJ':
          game.inp.claw = 1;
          break;
        case 'KeyK':
        case 'ShiftLeft':
        case 'ShiftRight':
          game.inp.slam = 1;
          break;
        case 'KeyM':
          game.inp.meow = 1;
          break;
        case 'KeyF':
          game.inp.use = 1;
          break;
        case 'KeyE':
          if (game.useNow) {
            game.inp.use = 1;
            game.keys.delete('KeyE');
          }
          break;
      }
    });

    window.addEventListener('keyup', (e) => this.game.keys.delete(e.code));
    window.addEventListener('blur', () => {
      this.game.keys.clear();
      if (this.game.mode === 'play') this.game.setMode('paused');
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && this.game.mode === 'play') this.game.setMode('paused');
    });
    window.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  _bindCanvasPointers() {
    this.canvas.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'touch' && !this.touchUI) this.setTouchMode(true);
      if (this.game.mode !== 'play') return;
      e.preventDefault();
      this.canvas.setPointerCapture(e.pointerId);

      if (e.pointerType === 'touch' && e.clientX < window.innerWidth * 0.45 && !this.joy) {
        this.joy = { id: e.pointerId, x: e.clientX, y: e.clientY };
        this.joyEl.style.left = `${e.clientX}px`;
        this.joyEl.style.top = `${e.clientY}px`;
        this.joyEl.style.opacity = '1';
      } else if (!this.drag) {
        this.drag = {
          id: e.pointerId,
          x: e.clientX,
          y: e.clientY,
          m: 0,
          t: performance.now(),
          b: e.button,
          mouse: e.pointerType !== 'touch'
        };
      } else if (e.pointerType !== 'touch') {
        if (e.button === 0) this.game.inp.claw = 1;
        if (e.button === 2) this.game.inp.slam = 1;
      }
    });

    this.canvas.addEventListener('pointermove', (e) => {
      if (this.joy && e.pointerId === this.joy.id) {
        let x = e.clientX - this.joy.x;
        let y = e.clientY - this.joy.y;
        const l = hypot(x, y);
        const m = 52;
        if (l > m) {
          this.joy.x += x * (1 - m / l);
          this.joy.y += y * (1 - m / l);
          x *= m / l;
          y *= m / l;
          this.joyEl.style.left = `${this.joy.x}px`;
          this.joyEl.style.top = `${this.joy.y}px`;
        }
        this.joyK.style.transform = `translate(${x}px,${y}px)`;
        const n = min(l, m) || 1;
        const f = l < 7 ? 0 : ss(0.08, 0.92, n / m);
        this.game.inp.x = (x / n) * f;
        this.game.inp.y = (-y / n) * f;
      } else if (this.drag && e.pointerId === this.drag.id) {
        const dx = e.clientX - this.drag.x;
        const dy = e.clientY - this.drag.y;
        this.drag.x = e.clientX;
        this.drag.y = e.clientY;
        this.drag.m += abs(dx) + abs(dy);
        this.game.camCtrl.turn(dx, dy, this.drag.mouse ? 0.0056 : 0.0075);
      }
    });

    const onUp = (e) => {
      if (this.joy && e.pointerId === this.joy.id) {
        this.joy = null;
        this.game.inp.x = 0;
        this.game.inp.y = 0;
        this.joyK.style.transform = '';
        this.joyEl.style.cssText = '';
      } else if (this.drag && e.pointerId === this.drag.id) {
        if (this.drag.mouse && this.drag.m < 9 && performance.now() - this.drag.t < 260 && e.type === 'pointerup') {
          if (this.drag.b === 0) this.game.inp.claw = 1;
          if (this.drag.b === 2) this.game.inp.slam = 1;
        }
        this.drag = null;
      }
    };
    for (const evt of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      this.canvas.addEventListener(evt, onUp);
    }

    this.canvas.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        this.game.camCtrl.zoomWheel(e.deltaY);
      },
      { passive: false }
    );
  }

  _bindTouchButtons() {
    for (const [id, key] of [
      ['bS', 'slam'],
      ['bC', 'claw'],
      ['bJ', 'jump'],
      ['bM', 'meow'],
      ['bU', 'use']
    ]) {
      const btn = document.getElementById(id);
      if (!btn) continue;
      btn.addEventListener('pointerdown', (e) => {
        e.preventDefault();
        this.game.inp[key] = 1;
        btn.classList.add('dn');
        navigator.vibrate?.(8);
      });
      for (const t of ['pointerup', 'pointercancel', 'pointerleave']) {
        btn.addEventListener(t, () => btn.classList.remove('dn'));
      }
    }
  }

  _bindMobileButtonFix() {
    window.addEventListener(
      'pointerdown',
      (e) => {
        if (e.pointerType !== 'touch') return;
        const b = e.target.closest?.('.ov button, #sub button');
        if (b && !b.disabled) {
          this._tq = { b, id: e.pointerId, x: e.clientX, y: e.clientY };
        }
      },
      true
    );
    window.addEventListener(
      'pointerup',
      (e) => {
        if (!this._tq || e.pointerId !== this._tq.id) return;
        const q = this._tq;
        this._tq = null;
        if (hypot(e.clientX - q.x, e.clientY - q.y) < 16) {
          this._tqTime = performance.now();
          q.b.click();
        }
      },
      true
    );
    window.addEventListener(
      'click',
      (e) => {
        if (e.isTrusted && performance.now() - this._tqTime < 600) {
          e.preventDefault();
          e.stopPropagation();
        }
      },
      true
    );
  }
}

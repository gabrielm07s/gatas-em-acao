import { abs } from '../core/math.js';

export class TitleScreenController {
  constructor(game, touchCtrl) {
    this.game = game;
    this.touchCtrl = touchCtrl;
    this.el = document.getElementById('title');
    this.ficha = document.getElementById('ficha');
    this.nomeEl = document.getElementById('nome');
    this.lemaEl = document.getElementById('lema');
    this.espTEl = document.getElementById('espT');
    this.attrEl = document.getElementById('attr');
    this.goBtn = document.getElementById('go');
    this.avBtns = [...document.querySelectorAll('.av')];
    this._desl = null;
    this._bindEvents();
  }

  _bindEvents() {
    this.avBtns.forEach((b) => {
      b.onclick = () => this.game.escolhe(b.dataset.g);
    });

    this.goBtn.onclick = () => this.game.startGame();

    this.el.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'touch') this.touchCtrl.setTouchMode(true);
      this._desl = {
        id: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        t: e.pointerType === 'touch'
      };
    });

    this.el.addEventListener('pointermove', (e) => {
      if (this._desl && !this._desl.t && e.buttons && e.pointerId === this._desl.id) {
        this.game.camCtrl.palcoG -= (e.clientX - this._desl.x) * 0.008;
        this._desl.x = e.clientX;
      }
    });

    const endSwipe = (e) => {
      if (this._desl?.t && e.pointerId === this._desl.id) {
        const dx = e.clientX - this._desl.x;
        const dy = e.clientY - this._desl.y;
        if (abs(dx) > 42 && abs(dx) > abs(dy) * 1.3) {
          this.game.escolhe(dx < 0 ? 'zilu' : 'bilili');
        }
      }
      this._desl = null;
    };
    this.el.addEventListener('pointerup', endSwipe);
    this.el.addEventListener('pointercancel', () => {
      this._desl = null;
    });
  }

  setLoadingText(text) {
    this.goBtn.textContent = text;
  }

  setReady(cat) {
    document.body.classList.remove('carrega');
    this.goBtn.disabled = false;
    this.goBtn.textContent = `Jogar com ${cat.nome}`;
    this.avBtns.forEach((b) => {
      b.disabled = false;
    });
  }

  isReady() {
    return !this.goBtn.disabled;
  }

  updateCat(g) {
    document.body.dataset.gata = g.id;
    this.nomeEl.textContent = g.nome;
    this.lemaEl.textContent = g.lema;
    this.espTEl.textContent = g.espT;
    document.getElementById('pnl').textContent = g.barra;

    for (const el of document.querySelectorAll('.nEsp')) {
      el.textContent = el.id === 'bSt' ? g.esp : g.esp.toLowerCase();
    }

    g.attr.forEach(([name, val, label], i) => {
      const r = this.attrEl.children;
      r[i * 3].textContent = name;
      r[i * 3 + 1].firstChild.style.transform = `scaleX(${val})`;
      r[i * 3 + 2].textContent = label;
    });

    for (const b of this.avBtns) {
      const selected = b.dataset.g === g.id;
      b.setAttribute('aria-checked', String(selected));
      b.tabIndex = selected ? 0 : -1;
    }

    if (!this.goBtn.disabled) {
      this.goBtn.textContent = `Jogar com ${g.nome}`;
    }
    const metaTheme = document.querySelector('meta[name=theme-color]');
    if (metaTheme) metaTheme.content = g.id === 'zilu' ? '#07130f' : '#ffdfe4';
  }

  animateName() {
    this.nomeEl.classList.remove('in');
    void this.nomeEl.offsetWidth;
    this.nomeEl.classList.add('in');
  }
}

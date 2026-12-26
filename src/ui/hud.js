import { ceil, mmss } from '../core/math.js';

export class HudController {
  constructor(game, touchCtrl) {
    this.game = game;
    this.touchCtrl = touchCtrl;
    this.el = {
      hp: document.getElementById('hp'),
      pn: document.getElementById('pn'),
      hpt: document.getElementById('hpt'),
      pnb: document.getElementById('pnb'),
      k: document.getElementById('k'),
      tot: document.getElementById('tot'),
      flr: document.getElementById('flr'),
      cmp: document.getElementById('cmp'),
      arw: document.getElementById('arw'),
      cmt: document.getElementById('cmt'),
      buff: document.getElementById('buff'),
      msg: document.getElementById('msg'),
      pr: document.getElementById('prompt'),
      bU: document.getElementById('bU'),
      hurt: document.getElementById('hurt'),
      vit: document.getElementById('vit'),
      cnt: document.getElementById('cnt'),
      snd: document.getElementById('snd'),
      mute: document.getElementById('mute'),
      qual: document.getElementById('qual'),
      over: document.getElementById('over'),
      ovt: document.getElementById('ovt'),
      ovp: document.getElementById('ovp'),
      stats: document.getElementById('stats'),
      again: document.getElementById('again')
    };
    this.last = {};
    this._bindButtons();
  }

  _bindButtons() {
    document.getElementById('again').onclick = () => this.game.startGame();
    document.getElementById('again2').onclick = () => this.game.startGame();
    document.getElementById('sel1').onclick = () => this.game.goToTitle();
    document.getElementById('sel2').onclick = () => this.game.goToTitle();
    document.getElementById('res').onclick = () => this.game.setMode('play');
    document.getElementById('pz').onclick = () => this.game.setMode('paused');

    this.el.mute.onclick = (e) => {
      this.game.setMute(!this.game.audio.mute);
      e.currentTarget.blur();
    };
    this.el.qual.onclick = (e) => {
      this.game.toggleQuality();
      e.currentTarget.blur();
    };
  }

  _put(k, v, fn) {
    if (this.last[k] !== v) {
      this.last[k] = v;
      fn(v);
    }
  }

  setMode(mode) {
    for (const cls of ['title', 'play', 'paused', 'over']) {
      document.body.classList.toggle(cls, cls === mode);
    }
  }

  setTotalRoaches(n) {
    this.el.tot.textContent = String(n);
  }

  showBanner(text) {
    this.el.msg.textContent = text;
    this.el.msg.classList.add('on');
  }

  hideBanner() {
    this.el.msg.classList.remove('on');
  }

  popCounter() {
    this.el.cnt.classList.remove('pop');
    void this.el.cnt.offsetWidth;
    this.el.cnt.classList.add('pop');
  }

  pulseHurtPanel() {
    this.el.vit.classList.remove('ouch');
    void this.el.vit.offsetWidth;
    this.el.vit.classList.add('ouch');
  }

  updateMute(muted) {
    this.el.snd.setAttribute('d', muted ? 'm16 9 6 6m0-6-6 6' : 'M16.5 9a4 4 0 0 1 0 6m2.5-9a8 8 0 0 1 0 12');
    this.el.mute.setAttribute('aria-pressed', String(muted));
  }

  updateQualityButton(tier) {
    this.el.qual.disabled = false;
    this.el.qual.textContent = `Qualidade: ${tier === 'mobile' ? 'Mobile' : 'Alta'}`;
  }

  setQualityBusy(nextTier) {
    this.el.qual.disabled = true;
    this.el.qual.textContent = `Carregando ${nextTier === 'mobile' ? 'Mobile' : 'Alta'}…`;
  }

  update({ hp, en, kills, floor, zoom, useNow, compass, hurtAlpha }) {
    this._put('hp', Math.round(hp), (v) => {
      this.el.hp.style.transform = `scaleX(${v / 100})`;
      this.el.hpt.textContent = `Vida ${v}`;
    });
    this._put('en', Math.round(en), (v) => {
      this.el.pn.style.transform = `scaleX(${v / 100})`;
      this.el.pnb.classList.toggle('low', v < 20);
    });
    this._put('k', kills, (v) => {
      this.el.k.textContent = String(v);
    });
    this._put('fl', floor, (v) => {
      this.el.flr.textContent = `${v}º andar`;
    });
    this._put('bf', ceil(zoom), (v) => {
      this.el.buff.hidden = !v;
      this.el.buff.textContent = `Zoomies ${v}`;
    });

    const isTouch = this.touchCtrl.isTouchUI();
    this._put('us', (useNow?.t || '') + '|' + isTouch, () => {
      const has = !!useNow;
      this.el.pr.hidden = !has || isTouch;
      this.el.bU.hidden = !has;
      if (has) {
        this.el.pr.innerHTML = '<kbd>E</kbd> / <kbd>F</kbd> ';
        this.el.pr.append(useNow.t);
        this.el.bU.textContent = useNow.k === 'eat' ? 'Comer' : 'Areia';
      }
    });

    this._put('cs', !!compass, (v) => {
      this.el.cmp.hidden = !v;
    });
    if (compass) {
      this.el.arw.style.transform = `rotate(${compass.angle}rad)`;
      this._put('ct', compass.label, (v) => {
        this.el.cmt.textContent = v;
      });
    }

    this._put('hu', Math.round(hurtAlpha * 20) / 20, (v) => {
      this.el.hurt.style.opacity = String(v);
    });
  }

  showGameOver({ win, cat, kills, total, time, killsS, killsC, record }) {
    this.el.over.classList.toggle('win', win);
    this.el.ovt.textContent = win ? 'Casa limpa!' : cat.cai;
    this.el.ovp.textContent = win
      ? cat.vence + (record && time >= record ? ` O recorde dela ainda é ${mmss(record)}.` : ' Novo recorde dela!')
      : 'As baratas venceram esta. Esquive das investidas e coma petiscos para recuperar a vida.';
    this.el.stats.innerHTML = [
      ['Baratas', `${kills} / ${total}`],
      ['Tempo', mmss(time)],
      [cat.espN, killsS],
      ['Unhadas', killsC]
    ]
      .map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`)
      .join('');
    this.el.again.textContent = win ? 'Jogar de novo' : 'Tentar de novo';
  }
}

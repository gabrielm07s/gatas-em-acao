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
      tier: document.getElementById('tier'),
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
    const name = tier === 'mobile' ? 'Mobile' : 'Alta';
    this.el.tier.textContent = name;
    this.el.qual.setAttribute('aria-label', 'Alternar qualidade gráfica. Atual ' + name);
  }

  setQualityBusy(nextTier) {
    this.el.qual.disabled = true;
    this.el.tier.textContent = (nextTier === 'mobile' ? 'Mobile' : 'Alta') + '…';
    this.el.qual.setAttribute('aria-label', 'Carregando qualidade ' + this.el.tier.textContent);
  }

  update({ hp, en, kills, floor, zoom, useNow, compass, hurtAlpha }) {
    const last = this.last,
      ui = this.el;
    hp = Math.round(hp);
    en = Math.round(en);
    zoom = ceil(zoom);
    if (last.hp !== hp) {
      last.hp = hp;
      ui.hp.style.transform = 'scaleX(' + hp / 100 + ')';
      ui.hpt.textContent = 'Vida ' + hp;
    }
    if (last.en !== en) {
      last.en = en;
      ui.pn.style.transform = 'scaleX(' + en / 100 + ')';
      ui.pnb.classList.toggle('low', en < 20);
    }
    if (last.k !== kills) ui.k.textContent = String((last.k = kills));
    if (last.floor !== floor) ui.flr.textContent = (last.floor = floor) + 'º andar';
    if (last.zoom !== zoom) {
      last.zoom = zoom;
      ui.buff.hidden = !zoom;
      ui.buff.textContent = 'Zoomies ' + zoom;
    }
    const touch = this.touchCtrl.isTouchUI();
    if (last.action !== useNow?.t || last.touch !== touch) {
      last.action = useNow?.t;
      last.touch = touch;
      ui.pr.hidden = !useNow || touch;
      ui.bU.hidden = !useNow;
      if (useNow) {
        ui.pr.innerHTML = '<kbd>E</kbd> / <kbd>F</kbd> ';
        ui.pr.append(useNow.t);
        ui.bU.textContent = useNow.k === 'eat' ? 'Comer' : 'Areia';
      }
    }
    if (last.compass !== !!compass) {
      last.compass = !!compass;
      ui.cmp.hidden = !compass;
    }
    if (compass) {
      const degrees = Math.round((compass.angle * 180) / Math.PI);
      if (last.deg !== degrees) ui.arw.style.transform = 'rotate(' + (last.deg = degrees) + 'deg)';
      if (last.label !== compass.label) ui.cmt.textContent = last.label = compass.label;
    }
    const alpha = Math.round(hurtAlpha * 20) / 20;
    if (last.alpha !== alpha) ui.hurt.style.opacity = String((last.alpha = alpha));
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

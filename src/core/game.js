import * as THREE from 'three';
import {
  PI,
  R,
  TAU,
  V,
  abs,
  angd,
  atan2,
  clamp,
  cos,
  damp,
  exp,
  floor,
  hypot,
  lerp,
  max,
  min,
  rr,
  sin,
  ss
} from './math.js';
import { AudioEngine } from './audio.js';
import { GRAVITY, PhysicsWorld } from './physics.js';
import { ThirdPersonCamera } from './camera.js';
import { ModelLoader, countTrianglesInObject } from '../loaders/modelLoader.js';
import { LevelManager } from '../levels/levelManager.js';
import { BililiEntity, BILILI_STATS } from '../entities/bilili.js';
import { ZiluzinhaEntity, ZILUZINHA_STATS, COELHO_KICKS, COELHO_STEP } from '../entities/ziluzinha.js';
import { CockroachManager } from '../entities/cockroach.js';
import { ItemManager } from '../entities/items.js';
import { createGlobalUniforms } from '../shaders/materialPatch.js';
import { EffectSystem } from '../shaders/shockwaveShader.js';
import { PostProcessor } from '../shaders/postProcess.js';

const GATAS = {
  bilili: BILILI_STATS,
  zilu: ZILUZINHA_STATS
};

const PARADA = ['eat', 'dig', 'land', 'hurt', 'bote', 'coelho', 'win'];
const INTOCAVEL = ['up', 'down', 'land', 'dig', 'bote', 'coelho', 'solta'];

const SOL_COLOR = new THREE.Color(0xffe0b8);
const LUA_COLOR = new THREE.Color(0x5cdbb2);

const guarda = (k, v) => {
  try {
    if (v === undefined) return localStorage[k];
    localStorage[k] = v;
  } catch {
    return undefined;
  }
  return undefined;
};

export class GatasEmAcaoGame {
  constructor(canvas, ui) {
    this.canvas = canvas;
    this.ui = ui;

    this.isMobileDevice = window.matchMedia('(pointer:coarse)').matches || window.innerWidth <= 820;
    this.calmMotion = window.matchMedia('(prefers-reduced-motion:reduce)').matches;

    const savedQual = guarda('gatasQualidade');
    this.qualityTier = savedQual === 'high' || savedQual === 'mobile' ? savedQual : this.isMobileDevice ? 'mobile' : 'high';
    this.isSwappingQuality = false;

    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: !this.isMobileDevice,
      powerPreference: 'high-performance'
    });
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.NoToneMapping; // PostProcessor applies ACES + sRGB
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(58, 1, 0.05, 90);

    this.G = createGlobalUniforms();
    this.audio = new AudioEngine();
    this.physics = new PhysicsWorld();
    this.camCtrl = new ThirdPersonCamera(this.camera, this.physics);
    this.modelLoader = new ModelLoader(this.G);
    this.levelManager = new LevelManager(this.scene, this.renderer, this.G);
    this.fx = new EffectSystem(this.scene, this.G);
    this.post = new PostProcessor(this.renderer);
    this.roaches = new CockroachManager(this.scene, this.modelLoader, this.G);
    this.items = new ItemManager(this.scene, this.modelLoader);

    this.cats = {};
    this.activeCat = null;
    this.level = null;

    this.mode = 'title';
    this.time = 0;
    this.clock = 0;
    this.kills = 0;
    this.killsS = 0;
    this.killsC = 0;
    this.hitstop = 0;
    this.overTimer = 0;
    this.litterCd = 0;
    this.useNow = null;
    this.sayTimer = 0;

    this.noite = { k: 0, alvo: 0, feito: -1, ac: 0, fx: 1 };

    this.me = {
      ok: V(3.0, 0.02, 3.2),
      p: V(3.0, 0.02, 3.2),
      v: V(0, 0, 0),
      hw: 0.15,
      h: 0.38,
      on: true,
      surf: 'liso',
      sup: null,
      yaw: 1.2,
      dyaw: 0,
      sp: 0,
      ml: 0,
      hp: 100,
      en: 60,
      act: null,
      at: 0,
      did: false,
      inv: 0,
      zoom: 0,
      buf: 0,
      coy: 0,
      cool: 0,
      combo: 0,
      comboT: 0,
      meow: 0,
      chew: 0,
      dead: false,
      face: null,
      alvo: null,
      pr: null,
      bowl: null,
      rs: 1,
      n: 0,
      T: 0.2,
      gira: false,
      g: GATAS.bilili
    };

    this.inp = { x: 0, y: 0, jump: 0, claw: 0, slam: 0, meow: 0, use: 0 };
    this.keys = new Set();

    this._prevTime = 0;
    this._acc = 0;
    this._raf = 0;
    this._boundLoop = (t) => this._loop(t);
    this._boundResize = () => this.resize();
  }

  getActiveTriangleCount() {
    return countTrianglesInObject(this.scene, true);
  }

  async boot() {
    this.audio.attachUnlockListeners();
    this.ui.setLoadingText('Carregando modelos 3D…');

    await this.modelLoader.preloadAll(this.qualityTier, (done, total) => {
      this.ui.setLoadingText(`Carregando modelos 3D (${done}/${total})…`);
    });

    this.ui.setLoadingText('Montando a casa em Araxá…');
    await new Promise((r) => setTimeout(r, 0));

    this.level = this.levelManager.load('level1_casa_araxa', this.qualityTier === 'mobile');
    this.physics.setColliders(this.level.cols, this.level.struct, this.level.meta.bounds);

    // Instantiate the 2 real GLB cat entities
    const bililiClone = this.modelLoader.cloneInstance('bilili', this.qualityTier).scene;
    const ziluClone = this.modelLoader.cloneInstance('ziluzinha', this.qualityTier).scene;
    this.cats.bilili = new BililiEntity(bililiClone);
    this.cats.zilu = new ZiluzinhaEntity(ziluClone);
    this.scene.add(this.cats.bilili.root, this.cats.zilu.root);

    // Instantiate 15 articulated GLB cockroaches and real GLB items
    this.roaches.build(this.level.spawns, this.qualityTier);
    this.items.build(this.level.items, this.qualityTier);

    const savedCat = guarda('bililiGata') === 'zilu' ? 'zilu' : 'bilili';
    this.poePalco(savedCat);
    this.setMode('title');
    this.applyQualitySettings();
    this.resize();
    window.addEventListener('resize', this._boundResize);

    // Restore mute setting
    if (guarda('bililiMudo') === '1') {
      this.setMute(true);
    }

    // Warm up a few frames so lighting/animations settle before revealing
    for (let i = 0; i < 8; i++) this.tick(0.025);

    this.ui.onReady(this.me.g, this.qualityTier);

    // Expose debug/inspection handle
    window.__gatasGame = this;

    this._prevTime = performance.now();
    this._raf = requestAnimationFrame(this._boundLoop);
  }

  applyQualitySettings() {
    const mobile = this.qualityTier === 'mobile';
    this.post.setSamples(mobile ? 2 : 4);
    if (this.level?.lights?.sun) {
      const targetSize = mobile ? 1024 : 2048;
      const sun = this.level.lights.sun;
      if (sun.shadow.mapSize.x !== targetSize) {
        sun.shadow.mapSize.setScalar(targetSize);
        sun.shadow.map?.dispose();
        sun.shadow.map = null;
      }
    }
    this.ui.updateQualityButton(this.qualityTier);
    this.resize();
  }

  async toggleQuality() {
    if (this.isSwappingQuality) return;
    this.isSwappingQuality = true;
    const nextTier = this.qualityTier === 'high' ? 'mobile' : 'high';
    this.ui.setQualityBusy(nextTier);

    try {
      await this.modelLoader.preloadAll(nextTier);
      this.qualityTier = nextTier;
      guarda('gatasQualidade', nextTier);

      // Swap all live GLB instances seamlessly without resetting progress!
      this.cats.bilili.setModel(this.modelLoader.cloneInstance('bilili', nextTier).scene);
      this.cats.zilu.setModel(this.modelLoader.cloneInstance('ziluzinha', nextTier).scene);
      this.roaches.swapQuality(nextTier);
      this.items.swapQuality(nextTier);

      this.applyQualitySettings();
      const tris = this.getActiveTriangleCount();
      this.say(
        `Qualidade ${nextTier === 'mobile' ? 'Mobile' : 'Alta'} (${Math.round(tris / 1000)}k tris)`,
        2.0
      );
    } catch (err) {
      console.error('Erro ao alternar qualidade:', err);
      this.say('Não foi possível alternar a qualidade', 1.8);
    } finally {
      this.isSwappingQuality = false;
      this.ui.updateQualityButton(this.qualityTier);
    }
  }

  resize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (!w || !h) return;
    const maxDpr = this.qualityTier === 'mobile' ? 1.5 : 2;
    const pxr = min(window.devicePixelRatio || 1, maxDpr);
    this.renderer.setPixelRatio(pxr);
    this.renderer.setSize(w, h, false);
    const wp = floor(w * pxr);
    const hp = floor(h * pxr);
    this.post.resize(wp, hp);
    this.camera.aspect = w / h;
    const fov = w < h ? 70 : 58;
    this.camera.fov = fov;
    this.camCtrl.setBaseFov(fov);
    this.camera.updateProjectionMatrix();
    this.G.uH.value = (hp * 0.5) / Math.tan((fov * PI) / 360);
  }

  setMute(muted) {
    this.audio.setMute(muted);
    guarda('bililiMudo', muted ? '1' : '0');
    this.ui.updateMute(muted);
  }

  setMode(m) {
    this.mode = m;
    this.ui.setMode(m);
    if (m !== 'play') {
      this.keys.clear();
      this.inp.x = 0;
      this.inp.y = 0;
      this.ui.resetTouchVisuals();
      this.audio.scurry(0, 0);
    }
  }

  usaGata(id) {
    const g = (this.me.g = GATAS[id] || GATAS.bilili);
    this.me.hw = g.hw;
    this.activeCat = this.cats[id];
    for (const k in this.cats) {
      this.cats[k].root.visible = k === id;
    }
    this.ui.updateCatTheme(g);
    guarda('bililiGata', id);
  }

  poePalco(id) {
    this.usaGata(id);
    this.roaches.reset();
    this.level.resetProps();
    this.items.resetForGame();
    this.items.hideTitleTableTreat();
    for (const o of this.level.props) {
      if (abs(o.o[1] - 0.435) < 0.01) o.m.visible = false;
    }

    document.body.classList.remove('corte');
    this.noite.alvo = id === 'zilu' ? 1 : 0;

    Object.assign(this.me, {
      hp: 100,
      en: 60,
      act: null,
      at: 0,
      inv: 0,
      zoom: 0,
      meow: 0,
      chew: 0,
      yaw: 0.95,
      sp: 0,
      on: true,
      dead: false,
      face: null,
      alvo: null,
      pr: null
    });
    this.me.v.set(0, 0, 0);
    this.me.p.set(...this.level.stagePos);
    this.activeCat.resetAnimState();
    this.activeCat.visY = this.me.p.y;
    this.overTimer = 0;
    this.activeCat.update(0.05, this.me, this.clock, 'title', null, this.G);
  }

  escolhe(id) {
    if (this.mode !== 'title' || this.me.g.id === id || !this.ui.isReady()) return;
    this.audio.init();
    this.audio.troca(id);
    this.poePalco(id);
    this.ui.animateTitleName();
    this.activeCat.triggerSelectPop();
    this.fx.puff(16, this.me.p.x, this.me.p.y + 0.1, this.me.p.z, {
      k: 0,
      sz: 0.1,
      s: 1.1,
      up: 0.7,
      g: 0.2,
      a: 0.45,
      r: 0.14,
      d: 0.7,
      c: id === 'zilu' ? [0.2, 0.42, 0.34] : [0.95, 0.72, 0.76]
    });
    this.fx.puff(9, this.me.p.x, this.me.p.y + 0.2, this.me.p.z, {
      k: 2,
      sz: 0.045,
      s: 1.3,
      up: 1.4,
      g: 3,
      cs: id === 'zilu' ? [[0.3, 1.6, 0.9], [1.9, 1.0, 0.35]] : [[1.9, 0.8, 1.0], [1.8, 1.5, 0.6]]
    });
  }

  startGame() {
    this.audio.init();
    this.newGame();
    this.audio.comeca();
    document.activeElement?.blur();
  }

  goToTitle() {
    this.audio.purr(false);
    this.poePalco(this.me.g.id);
    this.setMode('title');
  }

  newGame() {
    const startPos = this.level.start;
    const startYaw = this.level.startYaw;

    Object.assign(this.me, {
      hp: 100,
      en: 60,
      act: null,
      at: 0,
      did: false,
      inv: 0,
      zoom: 0,
      buf: 0,
      coy: 0,
      cool: 0,
      combo: 0,
      comboT: 0,
      meow: 0,
      chew: 0,
      dead: false,
      yaw: startYaw,
      face: null,
      alvo: null,
      pr: null,
      bowl: null,
      on: true
    });
    this.me.p.set(...startPos);
    this.me.ok.copy(this.me.p);
    this.me.v.set(0, 0, 0);

    this.activeCat.resetAnimState();
    this.activeCat.visY = this.me.p.y;
    this.camCtrl.resetForPlay(startYaw);

    this.time = 0;
    this.kills = 0;
    this.killsS = 0;
    this.killsC = 0;
    this.litterCd = 0;
    this.hitstop = 0;
    this.overTimer = 0;
    this.post.hurt = 0;
    this.post.zoom = 0;
    this.noite.alvo = 0;

    this.roaches.reset();
    this.level.resetProps();
    this.items.resetForGame();
    this.audio.purr(false);
    this.ui.setTotalRoaches(this.roaches.roaches.length);
    this.setMode('play');
    this.updateHud();
    this.say('Encontre todas as baratas da casa!', 2.8);
  }

  say(text, duration = 1.8) {
    this.ui.showBanner(text);
    this.sayTimer = duration;
  }

  _setAct(act) {
    this.me.act = act;
    this.me.at = 0;
    this.me.did = false;
  }

  _nearRoach(radius, filter = () => true) {
    let best = null;
    let m = radius;
    for (const q of this.roaches.roaches) {
      if (q.dead || !filter(q)) continue;
      const d = hypot(q.p.x - this.me.p.x, q.p.z - this.me.p.z);
      if (d < m && abs(q.p.y - this.me.p.y) < 1.3) {
        m = d;
        best = q;
      }
    }
    return best;
  }

  _mira(radius) {
    let best = null;
    let m = radius * 1.35;
    for (const q of this.roaches.roaches) {
      if (q.dead) continue;
      const dx = q.p.x - this.me.p.x;
      const dz = q.p.z - this.me.p.z;
      const d = hypot(dx, dz);
      if (d > radius || abs(q.p.y - this.me.p.y) > 1.2) continue;
      const n = d * (1.35 - 0.35 * cos(angd(this.me.yaw, atan2(dx, dz))));
      if (n < m && this.physics.visivel(this.me.p, q.p)) {
        m = n;
        best = q;
      }
    }
    return best;
  }

  _heal(hpGain, enGain) {
    this.me.hp = min(100, this.me.hp + hpGain);
    this.me.en = min(100, this.me.en + enGain);
    this.fx.puff(6, this.me.p.x, this.me.p.y + 0.4, this.me.p.z, {
      k: 3,
      sz: 0.06,
      s: 0.4,
      up: 0.9,
      g: -0.3,
      c: [1.9, 0.55, 0.75],
      d: 1.1
    });
  }

  _miar() {
    const me = this.me;
    me.meow = 0.95;
    this.audio.meow(me.g.id);
    const p = V(me.p.x + sin(me.yaw) * 0.25, me.p.y + 0.36, me.p.z + cos(me.yaw) * 0.25);
    this.fx.ring(V(me.p.x, me.p.y + 0.03, me.p.z), 7, 0.9, 1, me.g.id === 'zilu' ? [0.35, 1.9, 1.0] : [1.5, 1.8, 0.4]);
    this.fx.ring(
      p,
      1.5,
      0.6,
      1,
      me.g.id === 'zilu' ? [1.9, 1.05, 0.4] : [2, 1.1, 1.3],
      null,
      this.camera.quaternion.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), PI / 2))
    );
    let revealed = 0;
    for (const r of this.roaches.roaches) {
      if (!r.dead && abs(r.p.y - me.p.y) < 1.6 && hypot(r.p.x - me.p.x, r.p.z - me.p.z) < 6.5) {
        r.mark = 4.5;
        revealed++;
        if (r.st === 'hide' || r.st === 'idle') this.roaches.flee(r, 1.4, this.audio);
        else if (!r.brave) this.roaches.flee(r, 1, this.audio);
      }
    }
    if (revealed) setTimeout(() => this.audio.bug(), 220);
  }

  // ---- Especial Bilili: Barrigada ----
  _pancada() {
    const me = this.me;
    this._setAct('up');
    me.on = false;
    me.v.y = me.v.y > 1 ? max(me.v.y, 3.4) : 4.7;
    me.v.x *= 0.75;
    me.v.z *= 0.75;
    this.audio.pulo('bilili');
    this.audio.meow('bilili', 1.5, 0.28);
  }

  _impacto() {
    const me = this.me;
    const F2 = this.level.meta.floor2Y;
    this._setAct('land');
    me.v.x *= 0.15;
    me.v.z *= 0.15;
    this.cats.bilili.triggerImpactBounce();
    this.audio.slam();

    const s =
      me.sup && ((me.sup.y1 > 0.25 && me.sup.y1 < F2 - 0.1) || me.sup.y1 > F2 + 0.25) && !me.sup.step
        ? me.sup
        : null;
    const p = V(me.p.x, me.p.y + 0.016, me.p.z);
    this.fx.ring(p, 3.1, 0.62, 0, [2.3, 1.7, 1.0], s);
    this.post.shockAt(p);
    this.camCtrl.addShake(this.calmMotion ? 0.1 : 0.55);
    this.fx.puff(22, p.x, p.y, p.z, { sz: 0.11, s: 2.6, up: 0.7, g: 0.5, a: 0.4, c: [0.8, 0.72, 0.6], r: 0.15, d: 0.8 });
    this.fx.puff(9, p.x, p.y, p.z, { k: 2, sz: 0.05, s: 2.4, up: 2.0, g: 6, cs: [[1.9, 1.6, 0.7], [1.9, 0.8, 0.9]] });
    navigator.vibrate?.(40);

    let hits = 0;
    for (const r of this.roaches.roaches) {
      if (r.dead) continue;
      const dx = r.p.x - me.p.x;
      const dz = r.p.z - me.p.z;
      const d = hypot(dx, dz);
      if (d < 1.08 + r.hw && abs(r.p.y - me.p.y) < 0.45 && this.physics.visivel(me.p, r.p)) {
        hits++;
        this.bateRoach(r, lerp(75, 32, ss(0.25, 1.08, d)), 'slam', dx / (d || 1), dz / (d || 1), 2.4);
      }
    }
    for (const o of this.level.props) {
      const dx = o.p.x - me.p.x;
      const dz = o.p.z - me.p.z;
      const d = hypot(dx, dz) || 0.01;
      if (d < 1.3 && abs(o.p.y - me.p.y) < 0.5 && this.physics.visivel(me.p, o.p)) {
        const k = 1.3 - d;
        this.level.kickProp(o, (dx / d) * k * 1.7, 1.6 + k * 1.5, (dz / d) * k * 1.7);
        if (o.som === 'clink') this.audio.clink();
      }
    }
    if (hits) this.hitstop = max(this.hitstop, 0.055);
  }

  // ---- Especial Ziluzinha: Coelhinho ----
  _bote(dir) {
    const me = this.me;
    const r = this._mira(2.4);
    this._setAct('bote');
    me.alvo = r;
    me.pr = null;
    me.on = false;
    this.audio.bote();
    me.gira = !r;
    if (r) {
      const dx = r.p.x - me.p.x;
      const dz = r.p.z - me.p.z;
      me.T = clamp(hypot(dx, dz) / 7.5, 0.13, 0.32);
      me.face = atan2(dx, dz);
      me.v.y = clamp((r.p.y - me.p.y) / me.T + GRAVITY * me.T * 0.5 + 0.35, 1.2, 6);
    } else {
      me.en = min(100, me.en + 10);
      me.face = dir;
      me.v.x = sin(dir) * 5.2;
      me.v.z = cos(dir) * 5.2;
      me.v.y = 2.55;
    }
    this.fx.puff(7, me.p.x, me.p.y + 0.04, me.p.z, { sz: 0.06, s: 0.8, up: 0.4, g: 0.2, a: 0.32, c: [0.75, 0.68, 0.58] });
  }

  _noBote() {
    const me = this.me;
    const r = me.alvo;
    if (r && !r.dead) {
      const dx = r.p.x - me.p.x;
      const dz = r.p.z - me.p.z;
      const d = hypot(dx, dz) || 0.01;
      const v = min(9.5, max(0, d - 0.08) / max(0.035, me.T - me.at));
      me.v.x = (dx / d) * v;
      me.v.z = (dz / d) * v;
      me.face = atan2(dx, dz);
      if (d < 0.3 + r.hw && abs(r.p.y - me.p.y) < 0.62 && this.physics.visivel(me.p, r.p)) {
        this._agarra(r);
        return;
      }
      if (me.at > me.T + 0.24) me.alvo = null;
    }
    if ((me.on && me.at > 0.1) || me.at > 0.85) {
      this._setAct(null);
      me.face = null;
    }
  }

  _agarra(r) {
    const me = this.me;
    this._setAct('coelho');
    me.pr = r;
    me.n = 0;
    me.alvo = null;
    Object.assign(r, { st: 'preso', wing: 0, on: false, show: 2, flash: 0.6 });
    r.v.set(0, 0, 0);
    me.rs = abs(angd(me.yaw, this.camCtrl.yaw - PI / 2)) <= abs(angd(me.yaw, this.camCtrl.yaw + PI / 2)) ? 1 : -1;
    me.face = this.camCtrl.yaw - me.rs * (PI / 2);
    me.v.x *= 0.2;
    me.v.z *= 0.2;
    this.hitstop = max(this.hitstop, 0.04);
    this.camCtrl.addShake(0.2);
    this.audio.agarra();
    this.fx.puff(8, r.p.x, r.p.y + 0.08, r.p.z, {
      k: 2,
      sz: 0.045,
      s: 1.4,
      up: 1.2,
      g: 4,
      cs: [[0.4, 1.8, 1.0], [1.9, 1.1, 0.45]]
    });
  }

  _noCoelho(dt) {
    const me = this.me;
    const r = me.pr;
    const f = exp(-9 * dt);
    me.v.x *= f;
    me.v.z *= f;
    if (!r) {
      this._setAct('solta');
      return;
    }
    const c = V(me.p.x + sin(me.yaw) * 0.1, me.p.y + 0.2, me.p.z + cos(me.yaw) * 0.1);
    r.p.set(c.x, me.p.y + 0.1, c.z);
    if (me.at > 0.17 + me.n * COELHO_STEP && me.n < COELHO_KICKS) {
      const i = me.n++;
      r.hp = max(1, r.hp - 8);
      r.flash = 0.28;
      r.show = 2.5;
      this.audio.chute(i);
      this.camCtrl.addShake(this.calmMotion ? 0.05 : 0.15);
      navigator.vibrate?.(9);
      this.fx.puff(3, c.x, c.y, c.z, { k: 1, sz: 0.017, s: 1.5, up: 1.6, g: 7, cs: [[0.28, 0.1, 0.04], [0.5, 0.22, 0.09]], fl: 0.18, d: 0.6 });
      this.fx.puff(3, c.x, c.y, c.z, { k: 2, sz: 0.034, s: 1.9, up: 1.3, g: 3, cs: [[2.1, 1.7, 0.7], [2.0, 1.0, 0.4]], d: 0.32 });
      this.fx.puff(2, me.p.x, me.p.y + 0.16, me.p.z, { k: 0, sz: 0.035, s: 0.7, up: 0.9, g: 0.8, a: 0.8, cs: [[0.03, 0.016, 0.012], [0.1, 0.045, 0.02]], r: 0.14, d: 1.1 });
      this.fx.triggerCoelhoSlash(i, c, this.camera);
    }
    if (me.at > 0.17 + COELHO_KICKS * COELHO_STEP + 0.07) {
      this._nocaute(r);
    }
  }

  _nocaute(r) {
    const me = this.me;
    const F2 = this.level.meta.floor2Y;
    const f = me.yaw + PI + rr(-0.35, 0.35);
    const lado =
      [f, f + 0.9, f - 0.9, f + 1.8, f - 1.8].find((a) => {
        const q = V(r.p.x + sin(a) * 0.7, r.p.y + 0.1, r.p.z + cos(a) * 0.7);
        return this.physics.visivel(me.p, q) && !this.physics.foraDaCasa(q);
      }) ?? f;

    me.pr = null;
    r.p.y = me.p.y + 0.16;
    this.hitstop = max(this.hitstop, 0.1);
    this.camCtrl.addShake(this.calmMotion ? 0.12 : 0.5);
    this.audio.ko();
    this.bateRoach(r, 60, 'coelho', sin(lado), cos(lado), 3.3);
    const s =
      me.sup && ((me.sup.y1 > 0.25 && me.sup.y1 < F2 - 0.1) || me.sup.y1 > F2 + 0.25) && !me.sup.step
        ? me.sup
        : null;
    if (me.on) this.fx.ring(V(me.p.x, me.p.y + 0.016, me.p.z), 1.7, 0.42, 0, [0.7, 2.1, 1.2], s);
    this.fx.puff(12, r.p.x, r.p.y + 0.08, r.p.z, {
      k: 2,
      sz: 0.055,
      s: 2.6,
      up: 2.0,
      g: 5,
      cs: [[0.5, 2.0, 1.1], [2.1, 1.2, 0.45]],
      d: 0.55
    });
    navigator.vibrate?.(35);
    this._setAct('solta');
    me.v.y = 1.75;
    me.on = false;
  }

  _unhada() {
    const me = this.me;
    const fx = sin(me.yaw);
    const fz = cos(me.yaw);
    let any = false;
    for (const r of this.roaches.roaches) {
      if (r.dead || r.st === 'preso') continue;
      const dx = r.p.x - me.p.x;
      const dz = r.p.z - me.p.z;
      const d = hypot(dx, dz) || 0.01;
      if (
        d < 0.74 + r.hw &&
        (dx * fx + dz * fz) / d > 0.1 &&
        r.p.y - me.p.y > -0.35 &&
        r.p.y - me.p.y < 0.75 &&
        this.physics.visivel(me.p, r.p)
      ) {
        any = true;
        this.bateRoach(
          r,
          me.g.unha[me.combo],
          'claw',
          lerp(dx / d, fx, 0.5),
          lerp(dz / d, fz, 0.5),
          me.combo === 2 ? 3.4 : 2
        );
      }
    }
    for (const o of this.level.props) {
      const dx = o.p.x - me.p.x;
      const dz = o.p.z - me.p.z;
      const d = hypot(dx, dz) || 0.01;
      if (d < 0.55 && (dx * fx + dz * fz) / d > 0.2 && abs(o.p.y - me.p.y - 0.1) < 0.3) {
        this.level.kickProp(o, fx * 2.1, 1.3, fz * 2.1);
        if (o.som === 'clink') this.audio.clink();
      }
    }
    if (any) {
      this.hitstop = max(this.hitstop, 0.03);
      this.camCtrl.addShake(0.13);
    }
  }

  bateRoach(r, dmg, kind, dx, dz, f) {
    r.hp -= dmg;
    r.flash = 1;
    r.show = 2.5;
    r.v.x = dx * f;
    r.v.z = dz * f;
    r.v.y = kind === 'slam' ? 2.6 : 1.5;
    r.on = false;
    r.wing = 0;
    this.fx.puff(7, r.p.x, r.p.y + 0.05, r.p.z, {
      k: 1,
      sz: 0.022,
      s: 1.3,
      up: 1.8,
      g: 8,
      cs: [[0.32, 0.11, 0.04], [0.55, 0.24, 0.09], [0.72, 0.66, 0.38]],
      fl: 0.04,
      d: 0.8
    });
    if (r.hp > 0) {
      this.audio.hit();
      r.st = 'stun';
      r.t = 0.4;
      r.brave = r.brave || R() < 0.4;
      return;
    }

    r.dead = true;
    r.kind = kind;
    r.t = 0;
    r.on = false;
    this.kills++;
    if (kind === 'claw') this.killsC++;
    else this.killsS++;
    this.audio.crush();
    r.show = 0.7;
    this.hitstop = max(this.hitstop, kind === 'slam' ? 0.08 : 0.05);
    this.camCtrl.addShake(kind === 'slam' ? (this.calmMotion ? 0.12 : 0.75) : 0.2);

    if (kind === 'slam') {
      r.v.set(0, 0, 0);
      r.p.y = max(r.p.y, this.physics.groundAt(r.p.x, r.p.z, r.p.y, 0.1));
      this.fx.puff(16, r.p.x, r.p.y + 0.03, r.p.z, {
        k: 1,
        sz: 0.03,
        s: 2.2,
        up: 2.6,
        g: 9,
        cs: [[0.34, 0.12, 0.04], [0.6, 0.28, 0.1], [0.78, 0.72, 0.42]],
        fl: 0.02,
        d: 1
      });
      this.post.zoom = this.calmMotion ? 0 : 1;
    } else {
      const k = kind === 'coelho';
      r.v.x = dx * (k ? 3.4 : 4.2);
      r.v.z = dz * (k ? 3.4 : 4.2);
      r.v.y = k ? 3.3 : 2.1;
      r.bq = k ? 3 : 0;
      r.spin = rr(12, 18) * (R() < 0.5 ? -1 : 1);
    }

    this.ui.popCounter();
    const total = this.roaches.roaches.length;
    if (this.kills === total) {
      this.overTimer = 1.5;
    } else if (total - this.kills === 3) {
      this.say('Faltam só 3! Siga a seta', 2.2);
    }
  }

  danoPlayer(n, x, z) {
    const me = this.me;
    if (me.inv > 0 || me.dead || INTOCAVEL.includes(me.act) || this.mode !== 'play') return false;
    me.hp -= n;
    me.inv = 1;
    const k = 3.3 - 0.5 * me.g.peso;
    const dx = me.p.x - x;
    const dz = me.p.z - z;
    const d = hypot(dx, dz) || 1;
    me.v.x = (dx / d) * k;
    me.v.z = (dz / d) * k;
    me.v.y = max(me.v.y, 1.8);
    me.on = false;
    this._setAct('hurt');
    this.audio.hurt(me.g.id);
    this.camCtrl.addShake(0.35);
    this.post.hurt = 1;
    this.ui.pulseHurtPanel();
    navigator.vibrate?.(60);
    if (me.hp <= 0) {
      me.hp = 0;
      me.dead = true;
      this._setAct('faint');
      this.overTimer = 1.9;
      this.audio.lose();
    }
    return true;
  }

  _stepMe(dt) {
    const me = this.me;
    const g = me.g;
    me.at += dt;
    for (const k of ['inv', 'zoom', 'buf', 'coy', 'comboT', 'meow', 'chew', 'cool']) {
      me[k] = max(0, (me[k] || 0) - dt);
    }
    this.litterCd = max(0, this.litterCd - dt);
    me.en = min(100, me.en + dt * (me.zoom ? 14 : 5.5));

    const a = me.act;
    const free = !a || a === 'claw';
    let mx =
      this.inp.x +
      (this.keys.has('KeyD') || this.keys.has('ArrowRight') ? 1 : 0) -
      (this.keys.has('KeyA') || this.keys.has('ArrowLeft') ? 1 : 0);
    let my =
      this.inp.y +
      (this.keys.has('KeyW') || this.keys.has('ArrowUp') ? 1 : 0) -
      (this.keys.has('KeyS') || this.keys.has('ArrowDown') ? 1 : 0);

    if (this.mode !== 'play' || me.dead) mx = my = 0;
    const ml = min(1, hypot(mx, my));
    let wx = 0;
    let wz = 0;
    if (ml > 0.05) {
      const n = hypot(mx, my);
      mx /= n;
      my /= n;
      const s = sin(this.camCtrl.yaw);
      const c = cos(this.camCtrl.yaw);
      wx = -s * my + c * mx;
      wz = -c * my - s * mx;
    }

    if (this.mode === 'play' && !me.dead) {
      if (this.inp.jump) {
        me.buf = 0.14;
        this.inp.jump = 0;
      }
      if (this.inp.meow) {
        this.inp.meow = 0;
        if (me.meow <= 0) this._miar();
      }
      if (this.inp.use) {
        this.inp.use = 0;
        const u = this.items.getUsefulNearby(me, this.litterCd);
        if (u) {
          if (u.k === 'eat') {
            this._setAct('eat');
            me.bowl = u.b;
            me.face = atan2(u.b.x - me.p.x, u.b.z - me.p.z);
          } else {
            this._setAct('dig');
          }
        }
      }
      if (this.inp.slam) {
        this.inp.slam = 0;
        if (free && !me.cool) {
          if (me.en >= 20) {
            me.en -= 20;
            if (g.id === 'zilu') this._bote(ml > 0.05 ? atan2(wx, wz) : me.yaw);
            else this._pancada();
          } else {
            this.say(g.vazio, 1.2);
            me.cool = 0.4;
          }
        }
      }
      if (this.inp.claw) {
        this.inp.claw = 0;
        if (!a || (a === 'claw' && me.at > g.rec)) {
          me.combo = me.comboT > 0 ? (me.combo + 1) % 3 : 0;
          me.comboT = 0.55;
          this._setAct('claw');
          this.audio.claw(me.combo, g.id);
          const r = this._mira(1.15);
          if (r) me.face = atan2(r.p.x - me.p.x, r.p.z - me.p.z);
          const f = me.face ?? me.yaw;
          const k = r ? clamp(hypot(r.p.x - me.p.x, r.p.z - me.p.z) - 0.3, 0, 0.6) * 4.2 : 1.1;
          me.v.x = lerp(me.v.x, sin(f) * k, 0.8);
          me.v.z = lerp(me.v.z, cos(f) * k, 0.8);
          this.fx.triggerClaw(me.combo);
        }
      }
    } else {
      this.inp.jump = this.inp.claw = this.inp.slam = this.inp.meow = this.inp.use = 0;
    }

    if (me.on) me.coy = 0.1;
    if (me.buf && me.coy && free) {
      me.buf = me.coy = 0;
      me.v.y = me.zoom ? g.puloZ : g.pulo;
      me.on = false;
      this.audio.pulo(g.id);
      if (g.peso > 0.8) {
        this.fx.puff(5, me.p.x, me.p.y + 0.02, me.p.z, { sz: 0.05, s: 0.7, up: 0.4, g: 0.3, a: 0.35, c: [0.75, 0.68, 0.58] });
      }
    }

    const top =
      (me.zoom ? g.velZ : g.vel) *
      (a === 'claw' ? 0.45 : 1) *
      (PARADA.includes(a) || me.dead ? 0 : 1) *
      (['up', 'down'].includes(a) ? 0.55 : a === 'solta' ? 0.5 : 1);
    const soft = me.surf === 'macio' || me.surf === 'areia';
    const ac = me.on ? (soft ? g.acM : me.zoom ? g.acZ : g.ac) : g.ar;
    const fr = me.on ? (soft ? g.frM : me.zoom ? g.frZ : g.fr) : 0.8;

    if (ml > 0.05 && top) {
      me.v.x += clamp(wx * top * ml - me.v.x, -ac * dt, ac * dt);
      me.v.z += clamp(wz * top * ml - me.v.z, -ac * dt, ac * dt);
      me.face = null;
    } else {
      const f = exp(-(me.on || a ? fr : g.arS) * dt);
      me.v.x *= f;
      me.v.z *= f;
    }

    const sp = hypot(me.v.x, me.v.z);
    const want = me.face ?? (ml > 0.05 && top ? atan2(wx, wz) : null);
    if (want != null) {
      const d = angd(me.yaw, want);
      me.dyaw = d;
      const rate = a === 'claw' || a === 'bote' ? 26 : a === 'coelho' ? 16 : g.giro;
      me.yaw += clamp(d * rate * dt, -abs(d), abs(d));
    } else {
      me.dyaw = 0;
    }

    if (a === 'up') {
      me.v.y -= GRAVITY * 0.55 * dt;
      if (me.v.y < 0.5 || me.at > 0.42) {
        this._setAct('down');
        me.v.y = -9.5;
        const r = this._nearRoach(1.6, (q) => this.physics.visivel(me.p, q.p));
        if (r) {
          const h = this.physics.groundAt(me.p.x, me.p.z, me.p.y, 0.1);
          const t = max(0.09, (me.p.y - max(h, r.p.y)) / 10.5);
          me.v.x = clamp((r.p.x - me.p.x) / t, -6, 6);
          me.v.z = clamp((r.p.z - me.p.z) / t, -6, 6);
        } else {
          me.v.x *= 0.4;
          me.v.z *= 0.4;
        }
      }
    }
    if (a === 'bote') this._noBote();
    if (a === 'coelho') this._noCoelho(dt);

    const holdJump = this.keys.has('Space') || this.ui.isTouchUI();
    me.v.y -= GRAVITY * (a === 'down' ? 1.6 : me.v.y > 0 && !holdJump && a == null ? 1.35 : 1) * dt;
    me.v.y = max(me.v.y, -14);

    const wasOn = me.on;
    this.physics.moveBody(me, dt, me.on ? 0.21 : g.borda);

    // Nose & rump probes prevent clipping walls
    for (const [o, hw] of g.probes) {
      const b = { p: V(me.p.x + sin(me.yaw) * o, me.p.y + 0.23, me.p.z + cos(me.yaw) * o), v: V(0, 0, 0), hw, h: 0.12 };
      for (const c of this.physics.cols) {
        if (this.physics.over(b, c) && c.y1 - me.p.y > 0.24) {
          const x = b.p.x;
          const z = b.p.z;
          const px = min(b.p.x + hw - c.x0, c.x1 - b.p.x + hw);
          const pz = min(b.p.z + hw - c.z0, c.z1 - b.p.z + hw);
          this.physics.eject(b, c, px < pz ? 'x' : 'z');
          const ox = me.p.x;
          const oz = me.p.z;
          me.p.x += b.p.x - x;
          me.p.z += b.p.z - z;
          if (!this.physics.livre(me)) {
            me.p.x = ox;
            me.p.z = oz;
          }
        }
      }
    }

    if (me.on && !wasOn && me.vy0 < -1.5) {
      const k = clamp(-me.vy0 / 9);
      if (a === 'down') this._impacto();
      else {
        this.audio.pouso(k, g.id);
        this.activeCat.triggerLandBounce(k);
        if (k * g.peso > 0.35) {
          this.fx.puff(floor(4 + k * 8), me.p.x, me.p.y + 0.01, me.p.z, {
            sz: 0.06,
            s: 0.9,
            up: 0.3,
            g: 0.2,
            a: 0.3,
            c: [0.75, 0.68, 0.58]
          });
        }
      }
    } else if (a === 'down' && me.on) {
      this._impacto();
    }

    if (a === 'down' && me.at > 1.6) this._setAct(null);
    if (a === 'claw') {
      if (!me.did && me.at > 0.08) {
        me.did = true;
        this._unhada();
      }
      if (me.at > g.tU) {
        this._setAct(null);
        me.face = null;
      }
    }
    if ((a === 'land' && me.at > 0.3) || (a === 'hurt' && me.at > 0.24) || (a === 'solta' && me.at > 0.32)) {
      this._setAct(null);
      me.face = null;
    }

    if (a === 'eat') {
      if (me.at > 0.3 && floor(me.at / 0.19) !== floor((me.at - dt) / 0.19) && me.at < 1.3) {
        this.audio.crunch();
        this.fx.puff(3, me.bowl.x, me.bowl.y + 0.06, me.bowl.z, {
          k: 1,
          sz: 0.012,
          s: 0.5,
          up: 1.3,
          g: 7,
          cs: [[0.33, 0.15, 0.05], [0.45, 0.24, 0.09]],
          fl: 0.05,
          d: 0.5
        });
      }
      if (me.at > 1.4) {
        this.items.consumeBowl(me.bowl);
        this._heal(40, 55);
        this.audio.cura();
        this.audio.ron(1.1, 0.25);
        this._setAct(null);
        me.face = null;
      }
    }

    if (a === 'dig' && this.items.litter) {
      const lit = this.items.litter;
      me.p.x = damp(me.p.x, lit.x, 9, dt);
      me.p.z = damp(me.p.z, lit.z, 9, dt);
      me.yaw += angd(me.yaw, PI / 2) * min(1, dt * 9);
      if (me.at > 0.25 && me.at < 1.35 && floor(me.at / 0.15) !== floor((me.at - dt) / 0.15)) {
        this.audio.dig();
        this.fx.puff(9, me.p.x + sin(me.yaw) * 0.12, me.p.y + 0.06, me.p.z, {
          k: 1,
          sz: 0.013,
          s: 0.8,
          up: 1.9,
          g: 8,
          vx: -sin(me.yaw) * 0.9,
          cs: [[0.62, 0.54, 0.43], [0.8, 0.72, 0.6]],
          d: 0.8,
          fl: 0.09
        });
      }
      if (me.at > 1.9) {
        me.en = 100;
        me.zoom = 10;
        this.litterCd = 25;
        this._setAct(null);
        this.audio.zoom();
        this.say('Zoomies!', 1.4);
        this.fx.puff(16, me.p.x, me.p.y + 0.2, me.p.z, {
          k: 2,
          sz: 0.05,
          s: 1.6,
          up: 1.6,
          g: 2,
          cs: [[1.6, 1.9, 0.4], [1.9, 0.7, 0.9]]
        });
      }
    }

    if (me.zoom && me.on && sp > 2 && R() < dt * 40) {
      this.fx.puff(1, me.p.x - sin(me.yaw) * 0.25, me.p.y + 0.05 + R() * 0.2, me.p.z - cos(me.yaw) * 0.25, {
        k: 2,
        sz: 0.045,
        s: 0.2,
        up: 0.3,
        g: 0,
        cs: [[1.5, 1.8, 0.35], [1.8, 0.7, 0.9]],
        d: 0.45
      });
    }

    if (this.physics.foraDaCasa(me.p)) {
      me.p.copy(me.ok);
      me.v.set(0, 0, 0);
    } else if (me.on) {
      me.ok.copy(me.p);
    }
    me.sp = sp;
    me.ml = ml;
  }

  _updateLighting(dt) {
    const n = this.noite;
    n.k = damp(n.k, n.alvo, n.alvo ? 4.5 : 3.2, dt);
    if (abs(n.k - n.alvo) < 0.004) n.k = n.alvo;
    const fx = this.me.act === 'win' && this.me.g.id === 'zilu' ? 0.25 : 1;
    if (n.k === n.feito && n.fx === fx) return;

    const k = (n.feito = n.k);
    n.fx = fx;
    const m = (a, b) => lerp(a, b, k);

    this.G.uLuz.value.set(m(1, 0.12), m(1, 0.65));
    this.G.uSky.value.setRGB(m(0.86, 0.4), m(0.94, 0.98), m(1.06, 0.92));
    this.G.uWarm.value.setRGB(m(1.16, 1.62), m(0.9, 0.8), m(0.64, 0.33));
    this.G.uFeixe.value.setRGB(m(0.95, 0.05) * fx, m(0.65, 0.22) * fx, m(0.38, 0.17) * fx);

    // Calibrated Fresnel rim color for Bilili (warm rose/gold) vs Ziluzinha (emerald/amber moonlit)
    this.G.uRimColor.value.setRGB(m(1.0, 0.42), m(0.88, 1.05), m(0.8, 0.78));
    this.G.uRimBoost.value = m(0.85, 1.85);

    const { sun, hemi, fillLight } = this.level.lights;
    sun.intensity = m(5.2, 1.6);
    sun.color.copy(SOL_COLOR).lerp(LUA_COLOR, k);
    hemi.intensity = m(1.35, 0.85);
    fillLight.intensity = m(0.9, 1.15);

    this.level.rua.cy.setRGB(m(2.1, 0.045), m(2.1, 0.125), m(2.05, 0.135));
    this.level.rua.qt.setRGB(m(0.55, 0.02), m(0.62, 0.05), m(0.36, 0.045));
    this.post.fin.u.ex.value = m(1.18, 1.38);
  }

  _ladoLivre() {
    let best = 0;
    let bestYaw = this.me.yaw;
    const o = V(this.me.p.x, this.me.p.y + 0.3, this.me.p.z);
    for (let i = 0; i < 16; i++) {
      const a = this.me.yaw + (i / 16) * TAU;
      const c = a + PI / 2 - 0.18;
      const d = this.physics.rayCols(o, V(sin(c) * 0.9, 0.42, cos(c) * 0.9).normalize(), 2.2, 0.12);
      if (d > best + 0.05) {
        best = d;
        bestYaw = a;
      }
    }
    return bestYaw;
  }

  _vitoria() {
    const me = this.me;
    this._setAct('win');
    me.v.set(0, 0, 0);
    me.face = null;
    me.meow = me.zoom = me.chew = 0;
    me.sp = 0;

    if (me.g.id === 'zilu') {
      const MUR = this.level.mureta;
      me.p.set(MUR.x + 0.035, MUR.h + 0.3, MUR.z - 0.07);
      me.yaw = PI;
      me.on = false;
      me.v.y = 0.5;
      me.sup = null;
      this.activeCat.visY = me.p.y;
      this.activeCat.roll = 0;
      this.camCtrl.yaw = me.yaw + 1.45;
      this.camCtrl.pit = 0.36;
      this.camCtrl.dist = 1.95;
      this.camCtrl.piv.set(me.p.x, me.p.y, me.p.z);
      setTimeout(() => document.body.classList.remove('corte'), 90);
    } else {
      me.yaw = this._ladoLivre();
      this.camCtrl.pit = 0.4;
    }

    this.audio.win();
    this.audio.purr(true);
    this._finish(true);
  }

  _finish(win) {
    this.setMode('over');
    const g = this.me.g;
    const K = g.id === 'zilu' ? 'ziluRecorde' : 'bililiRecorde';
    const rec = +guarda(K) || null;
    if (win && (!rec || this.time < rec)) guarda(K, this.time);

    this.ui.showGameOver({
      win,
      cat: g,
      kills: this.kills,
      total: this.roaches.roaches.length,
      time: this.time,
      killsS: this.killsS,
      killsC: this.killsC,
      record: rec
    });
  }

  updateHud() {
    const me = this.me;
    const F2 = this.level.meta.floor2Y;
    this.useNow = this.mode === 'play' ? this.items.getUsefulNearby(me, this.litterCd) : null;

    const total = this.roaches.roaches.length;
    const left = total - this.kills;
    const showCompass = left > 0 && (left <= 4 || me.meow > 0) && this.mode === 'play';

    let best = null;
    let bd = 1e9;
    let scurryVol = 0;
    let scurryPan = 0;

    for (const r of this.roaches.roaches) {
      if (r.dead) continue;
      const diffFloor = abs(r.p.y - me.p.y) > 1.6;
      const d = hypot(r.p.x - me.p.x, r.p.z - me.p.z) + (diffFloor ? 20 : 0);
      if (d < bd) {
        bd = d;
        best = r;
      }
      if (r.amp >= 0.2) {
        const dist = r.p.distanceTo(me.p);
        const vol = r.amp * clamp(1.2 - dist / (left <= 4 ? 7 : 3.6)) ** 2 * 0.5;
        if (vol > scurryVol) {
          scurryVol = vol;
          const dx = r.p.x - me.p.x;
          const dz = r.p.z - me.p.z;
          scurryPan = (dx * cos(this.camCtrl.yaw) - dz * sin(this.camCtrl.yaw)) / max(0.5, dist);
        }
      }
    }

    this.audio.scurry(this.mode === 'play' ? scurryVol : 0, scurryPan);

    let compass = null;
    if (showCompass && best) {
      const diffFloor = abs(best.p.y - me.p.y) > 1.6;
      const upw = best.p.y > me.p.y;
      let tx = best.p.x;
      let tz = best.p.z;
      if (diffFloor) {
        tx = upw ? 1.3 : 6;
        tz = 0.6;
      }
      const dx = tx - me.p.x;
      const dz = tz - me.p.z;
      const s = sin(this.camCtrl.yaw);
      const c = cos(this.camCtrl.yaw);
      const angle = atan2(dx * c - dz * s, -dx * s - dz * c);
      compass = {
        angle,
        label: diffFloor ? (upw ? 'Suba a escada' : 'Desça a escada') : `${Math.round(hypot(dx, dz))} m`
      };
    }

    this.ui.updateHud({
      hp: me.hp,
      en: me.en,
      kills: this.kills,
      floor: me.p.y > F2 - 0.6 ? 2 : 1,
      zoom: me.zoom,
      useNow: this.useNow,
      compass,
      hurtAlpha: max(this.post.hurt * 0.9, this.mode === 'play' && me.hp < 30 ? 0.35 + 0.15 * sin(this.clock * 5) : 0)
    });
  }

  _stepPhysics(dt) {
    const H = 1 / 120;
    this._acc = min(this._acc + dt, 0.1);
    while (this._acc >= H) {
      this._acc -= H;
      this._stepMe(H);
      this.roaches.step(H, this.me, this.mode, this.clock, this.physics, this.audio, this.fx, {
        onDamagePlayer: (n, x, z) => this.danoPlayer(n, x, z)
      });
      this.level.stepProps(H, this.me, this.audio);
    }
  }

  tick(real) {
    const live = this.mode === 'play' || this.mode === 'over';
    let dt = real;
    if (this.hitstop > 0) {
      this.hitstop -= real;
      dt = real * 0.07;
    }

    this.clock += this.mode === 'paused' ? 0 : dt;
    this.G.uTime.value = this.clock;
    this.G.uCatFlash.value = this.me.inv > 0.75 ? (this.me.inv - 0.75) * 4 : 0;

    if (live) {
      if (this.mode === 'play' && !this.overTimer) this.time += dt;
      this._stepPhysics(dt);
    }

    if (this.overTimer > 0 && this.mode === 'play') {
      this.overTimer -= real;
      if (!this.me.dead && this.me.g.id === 'zilu' && this.overTimer < 0.32) {
        document.body.classList.add('corte');
      }
      if (this.overTimer <= 0) {
        this.overTimer = 0;
        if (this.me.dead) this._finish(false);
        else this._vitoria();
      }
    }

    this._updateLighting(real);

    if (this.mode !== 'paused') {
      this.activeCat.update(dt, this.me, this.clock, this.mode, this.audio, this.G);
      this.fx.update(dt, this.me, this.activeCat.visY);
      this.items.step(dt, this.clock, this.me, this.mode, (t) => {
        this.me.chew = 0.8;
        this.audio.petisco();
        this._heal(15, 30);
        this.fx.puff(8, t.p.x, t.p.y + 0.1, t.p.z, {
          k: 1,
          sz: 0.014,
          s: 0.7,
          up: 1.3,
          g: 6,
          cs: [[0.75, 0.42, 0.14], [0.9, 0.6, 0.25]],
          fl: 0.1
        });
      });
    }

    this.post.update(real);

    if (this.sayTimer > 0 && (this.sayTimer -= real) <= 0) {
      this.ui.hideBanner();
    }

    this.camCtrl.update(this.mode === 'paused' ? 0 : real, {
      mode: this.mode,
      me: this.me,
      visY: this.activeCat.visY,
      clock: this.clock,
      keys: this.keys,
      touchUI: this.ui.isTouchUI(),
      isDragging: this.ui.isDraggingCamera(),
      fichaEl: this.ui.getFichaEl()
    });

    this.roaches.updateVisuals(this.clock, this.me, this.level.meta.floor2Y);
    this.level.shafts.update(this.camera);

    if (this.mode === 'play' || this.mode === 'paused') {
      this.updateHud();
    }
  }

  _loop(t) {
    this._raf = requestAnimationFrame(this._boundLoop);
    const dt = min(0.05, (t - this._prevTime) / 1000 || 0.016);
    this._prevTime = t;
    this.tick(dt);
    this.post.render(this.scene, this.camera);
  }
}

import * as particles from '../shaders/particlePresets.js';
import * as THREE from 'three';
import { PI, R, TAU, V, abs, clamp, cos, damp, floor, hypot, lerp, max, min, rr, sin } from './math.js';
import { FIXED_STEP, loadSimulation } from './wasmSim.js';
import { ViewVolume } from './instances.js';
import { AudioEngine } from './audio.js';
import { heal, stepPlayer } from './player.js';
import { PhysicsWorld } from './physics.js';
import { Resolution } from './resolution.js';
import { ThirdPersonCamera } from './camera.js';
import { ModelLoader, countTrianglesInObject } from '../loaders/modelLoader.js';
import { LevelManager } from '../levels/levelManager.js';
import { BililiEntity, BILILI_STATS } from '../entities/bilili.js';
import { ZiluzinhaEntity, ZILUZINHA_STATS } from '../entities/ziluzinha.js';
import { CockroachManager } from '../entities/cockroach.js';
import { ItemManager } from '../entities/items.js';
import { createGlobalUniforms } from '../shaders/materialPatch.js';
import { WhiskerTrail } from '../shaders/whiskerTrail.js';
import { EffectSystem } from '../shaders/shockwaveShader.js';
import { ContactShadows } from '../shaders/contactShadows.js';
import { PostProcessor } from '../shaders/postProcess.js';

const GATAS = {
  bilili: BILILI_STATS,
  zilu: ZILUZINHA_STATS
};

const TIMERS = ['inv', 'zoom', 'buf', 'coy', 'comboT', 'meow', 'chew', 'cool'];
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
    this.qualityTier =
      savedQual === 'high' || savedQual === 'mobile' ? savedQual : this.isMobileDevice ? 'mobile' : 'high';
    this.isSwappingQuality = false;

    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: false, // O MSAA é aplicado no alvo HDR, antes do passe de tela.
      powerPreference: 'high-performance'
    });
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.NoToneMapping; // PostProcessor applies ACES + sRGB
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.autoUpdate = false;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(58, 1, 0.05, 90);

    this.G = createGlobalUniforms();
    this.audio = new AudioEngine();
    this.physics = new PhysicsWorld();
    this.view = new ViewVolume(this.physics);
    this.camCtrl = new ThirdPersonCamera(this.camera, this.physics);
    this.modelLoader = new ModelLoader(this.G);
    this.levelManager = new LevelManager(this.scene, this.renderer, this.G);
    this.contacts = new ContactShadows(this.scene);
    this.fx = new EffectSystem(this.scene, this.G);
    this.scent = new WhiskerTrail(this.scene);
    this.hudState = {};
    this.post = new PostProcessor(this.renderer);
    this.resolution = new Resolution();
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
      wind: 0,
      travel: 0,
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
    this._pausedFrame = false;
    this._acc = 0;
    this._raf = 0;
    this._boundLoop = (t) => this._loop(t);
    this._boundResize = () => this.resize();
    this.effectPoint = V();
    this.rayDirection = V();
    this.waveRotation = new THREE.Quaternion();
    this.bugReply = 0;
    this._onTreat = (t) => {
      this.me.chew = 0.8;
      this.audio.petisco();
      heal(this, 15, 30);
      this.fx.puff(8, t.p.x, t.p.y + 0.1, t.p.z, particles.treatCrumbs);
    };
    this._callbacks = { onDamagePlayer: (n, x, z) => this.danoPlayer(n, x, z) };
    this._onDrop = (o) => this.roaches.startle(o.p, this.physics, this.audio);
  }

  getActiveTriangleCount() {
    return countTrianglesInObject(this.scene, true);
  }

  async boot() {
    this.audio.attachUnlockListeners();
    this.ui.setLoadingText('Carregando modelos 3D…');

    const simReady = loadSimulation();
    await this.modelLoader.preloadAll(this.qualityTier, (done, total) => {
      this.ui.setLoadingText(`Carregando modelos 3D (${done}/${total})…`);
    });

    this.ui.setLoadingText('Montando a casa em Araxá…');
    await new Promise((r) => setTimeout(r, 0));

    this.level = this.levelManager.load('level1_casa_araxa', this.qualityTier === 'mobile');
    this.physics.sim = await simReady;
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
    window.addEventListener('resize', this._boundResize);

    // Restore mute setting
    if (guarda('bililiMudo') === '1') {
      this.setMute(true);
    }

    // Warm up a few frames so lighting/animations settle before revealing
    for (let i = 0; i < 8; i++) this.tick(0.025);

    this.ui.setLoadingText('Preparando a iluminação…');
    await this._warmup();
    this.ui.onReady(this.me.g, this.qualityTier);

    // Expose debug/inspection handle
    window.__gatasGame = this;

    this._prevTime = performance.now();
    this._raf = requestAnimationFrame(this._boundLoop);
  }

  async _warmup() {
    // O driver pode adiar a primeira compilação nativa até o primeiro draw.
    // Envia também as malhas do andar superior a um alvo fora da tela.
    const renderer = this.renderer;
    const all = { origin: this.camera.position, sees: () => true };
    this.roaches.updateVisuals(this.clock, this.me, this.level.meta.floor2Y, all);
    this.items.updateVisuals(all);
    const hidden = [],
      culled = [],
      empty = [];
    this.scene.traverse((obj) => {
      if (obj === this.level.depth) return;
      const drawable = obj.isMesh || obj.isPoints;
      if (!obj.visible && (drawable || obj.isGroup)) {
        hidden.push(obj);
        obj.visible = true;
      }
      if (drawable && obj.frustumCulled) {
        culled.push(obj);
        obj.frustumCulled = false;
      }
      // Sem uma instância, o driver pula o draw do Faro até o primeiro miado.
      if (obj.isInstancedMesh && obj.count === 0) {
        empty.push(obj);
        obj.count = 1;
      }
    });
    renderer.setRenderTarget(this.post.rt);
    try {
      await renderer.compileAsync(this.scene, this.camera);
      renderer.render(this.scene, this.camera);
    } finally {
      renderer.setRenderTarget(null);
      for (const obj of empty) obj.count = 0;
      for (const obj of hidden) obj.visible = false;
      for (const obj of culled) obj.frustumCulled = true;
    }
    this.tick(0);
    this.post.render(this.scene, this.camera);
  }

  applyQualitySettings() {
    const mobile = this.qualityTier === 'mobile';
    this.post.setSamples(mobile ? 0 : 2);
    this.renderer.shadowMap.needsUpdate = true;
    if (this.level?.lights?.sun) {
      const targetSize = mobile ? 1024 : 2048;
      const sun = this.level.lights.sun;
      sun.shadow.normalBias = mobile ? 0.022 : 0.013;
      this.level.lights.warm.visible = !mobile;
      this.level.shafts.setProfile(mobile);
      this.level.depth.visible = !mobile;
      this.level.mirror.setProfile(mobile);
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
      this.say(`Qualidade ${nextTier === 'mobile' ? 'Mobile' : 'Alta'}`, 2);
    } catch (err) {
      console.error('Erro ao alternar qualidade:', err);
      this.say('Não foi possível alternar a qualidade', 1.8);
    } finally {
      this.isSwappingQuality = false;
      this.ui.updateQualityButton(this.qualityTier);
    }
  }

  resize() {
    this._pausedFrame = false;
    const w = window.innerWidth;
    const h = window.innerHeight;
    if (!w || !h) return;
    const mobile = this.qualityTier === 'mobile';
    const maxDpr = mobile ? 1.25 : 1.75;
    const pxr = min(window.devicePixelRatio || 1, maxDpr, Math.sqrt((mobile ? 875000 : 2304000) / (w * h)));
    this.renderer.setPixelRatio(pxr);
    this.renderer.setSize(w, h, false);
    const wp = floor(w * pxr);
    const hp = floor(h * pxr);
    this.resolution.configure(wp, hp, mobile);
    this.camera.aspect = w / h;
    const fov = w < h ? 70 : 58;
    this.camera.fov = fov;
    this.camCtrl.setBaseFov(fov);
    this.camera.updateProjectionMatrix();
    this._scaleScene();
  }

  _scaleScene() {
    // A tela permanece na resolução de saída. Trocar o tamanho do canvas
    // durante a partida força uma sincronização com a fila da GPU.
    const scale = this.resolution.scale;
    const w = max(1, floor(this.canvas.width * scale)),
      h = max(1, floor(this.canvas.height * scale));
    this.post.resize(w, h);
    this.G.uH.value = (h * 0.5) / Math.tan((this.camCtrl.fovBase * PI) / 360);
  }

  setMute(muted) {
    this.audio.setMute(muted);
    guarda('bililiMudo', muted ? '1' : '0');
    this.ui.updateMute(muted);
  }

  setMode(m) {
    if (m === 'title' || m === 'over') this.bugReply = 0;
    this.mode = m;
    this._pausedFrame = false;
    this.ui.setMode(m);
    if (m !== 'play') {
      this.keys.clear();
      this.inp.x = 0;
      this.inp.y = 0;
      this.inp.jump = this.inp.claw = this.inp.slam = this.inp.meow = this.inp.use = 0;
      this.ui.resetTouchVisuals();
      this.audio.scurry(0, 0, 0, 0);
      this.scent.hide();
    }
  }

  usaGata(id) {
    const g = (this.me.g = GATAS[id] || GATAS.bilili);
    this.me.hw = g.hw;
    this.me.h = g.h;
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
      sup: null,
      dyaw: 0,
      sp: 0,
      wind: 0,
      travel: 0,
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
      cs:
        id === 'zilu'
          ? [
              [0.3, 1.6, 0.9],
              [1.9, 1.0, 0.35]
            ]
          : [
              [1.9, 0.8, 1.0],
              [1.8, 1.5, 0.6]
            ]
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
      dyaw: 0,
      travel: 0,
      wind: 0,
      sp: 0,
      sup: null,
      face: null,
      alvo: null,
      pr: null,
      bowl: null,
      on: true
    });
    this.scent.until = 0;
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
    this._acc = 0;
    this.roaches.reset();
    this.level.resetProps();
    this.items.resetForGame();
    this.audio.purr(false);
    this.ui.setTotalRoaches(this.roaches.roaches.length);
    this.setMode('play');
    this.updateHud();
    this.say('Cace todas as baratas!', 2.6);
  }

  say(text, duration = 1.8) {
    this.ui.showBanner(text);
    this.sayTimer = duration;
  }

  setAction(act) {
    this.me.act = act;
    this.me.at = 0;
    this.me.did = false;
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
    this.fx.puff(7, r.p.x, r.p.y + 0.05, r.p.z, particles.shellHit);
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
    this.hitstop = max(this.hitstop, kind === 'slam' ? 0.07 : 0.05);
    this.camCtrl.addShake(kind === 'slam' ? (this.calmMotion ? 0.12 : 0.75) : 0.2);

    if (kind === 'slam') {
      r.v.set(0, 0, 0);
      r.p.y = max(r.p.y, this.physics.groundAt(r.p.x, r.p.z, r.p.y, 0.1));
      this.fx.puff(16, r.p.x, r.p.y + 0.03, r.p.z, particles.crushedShell);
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
      this.say('Faltam só 3! Siga as pegadas', 2.2);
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
    this.setAction('hurt');
    this.audio.hurt(me.g.id);
    this.camCtrl.addShake(0.35);
    this.post.hurt = 1;
    this.ui.pulseHurtPanel();
    if (navigator.userActivation?.hasBeenActive) navigator.vibrate?.(60);
    if (me.hp <= 0) {
      me.hp = 0;
      me.dead = true;
      this.setAction('faint');
      this.overTimer = 1.9;
      this.audio.lose();
    }
    return true;
  }

  _stepMe(dt) {
    const me = this.me;
    me.at += dt;
    if (this.bugReply > 0) {
      this.bugReply -= dt;
      if (this.bugReply <= 0) this.audio.bug();
    }
    for (const k of TIMERS) {
      me[k] = max(0, (me[k] || 0) - dt);
    }
    this.litterCd = max(0, this.litterCd - dt);
    me.en = min(100, me.en + dt * (me.zoom ? 14 : 5.5));

    stepPlayer(this, dt);
    if (this.physics.foraDaCasa(me.p)) {
      me.p.copy(me.ok);
      me.v.set(0, 0, 0);
    } else if (me.on) {
      me.ok.copy(me.p);
    }
  }

  _updateLighting(dt) {
    const n = this.noite;
    n.k = damp(n.k, n.alvo, n.alvo ? 4.5 : 3.2, dt);
    if (abs(n.k - n.alvo) < 0.004) n.k = n.alvo;
    const fx = this.me.act === 'win' && this.me.g.id === 'zilu' ? 0.25 : 1;
    if (n.k === n.feito && n.fx === fx) return;

    const k = (n.feito = n.k);
    n.fx = fx;

    this.G.uLuz.value.set(lerp(1, 0.12, k), lerp(1, 0.65, k));
    this.G.uSky.value.setRGB(lerp(0.86, 0.4, k), lerp(0.94, 0.98, k), lerp(1.06, 0.92, k));
    this.G.uWarm.value.setRGB(lerp(1.16, 1.62, k), lerp(0.9, 0.8, k), lerp(0.64, 0.33, k));
    this.G.uFeixe.value.setRGB(lerp(0.95, 0.05, k) * fx, lerp(0.65, 0.22, k) * fx, lerp(0.38, 0.17, k) * fx);

    // Calibrated Fresnel rim color for Bilili (warm rose/gold) vs Ziluzinha (emerald/amber moonlit)
    this.G.uRimColor.value.setRGB(lerp(1.0, 0.42, k), lerp(0.88, 1.05, k), lerp(0.8, 0.78, k));
    this.G.uRimBoost.value = lerp(0.82, 1.65, k);

    const { sun, hemi, fillLight } = this.level.lights;
    sun.intensity = lerp(4.95, 1.55, k);
    sun.color.copy(SOL_COLOR).lerp(LUA_COLOR, k);
    hemi.intensity = lerp(1.45, 0.94, k);
    fillLight.intensity = lerp(0.9, 1.15, k);

    this.level.rua.cy.setRGB(lerp(2.1, 0.045, k), lerp(2.1, 0.125, k), lerp(2.05, 0.135, k));
    this.level.rua.qt.setRGB(lerp(0.55, 0.02, k), lerp(0.62, 0.05, k), lerp(0.36, 0.045, k));
    this.post.fin.u.ex.value = lerp(1.135, 1.33, k);
  }

  _ladoLivre() {
    let best = 0;
    let bestYaw = this.me.yaw;
    const o = this.effectPoint.set(this.me.p.x, this.me.p.y + 0.3, this.me.p.z);
    for (let i = 0; i < 16; i++) {
      const a = this.me.yaw + (i / 16) * TAU;
      const c = a + PI / 2 - 0.18;
      const d = this.physics.rayCols(
        o,
        this.rayDirection.set(sin(c) * 0.9, 0.42, cos(c) * 0.9).normalize(),
        2.2,
        0.12
      );
      if (d > best + 0.05) {
        best = d;
        bestYaw = a;
      }
    }
    return bestYaw;
  }

  _vitoria() {
    const me = this.me;
    this.setAction('win');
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
      this.camCtrl.seed = true;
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
    const yaw = this.camCtrl.azimuth.value;
    const s = sin(yaw),
      c = cos(yaw);
    let best = null,
      nearest = Infinity;
    let scurry = 0,
      pan = 0,
      wings = 0,
      wingPan = 0;
    for (let i = 0; i < total; i++) {
      const r = this.roaches.roaches[i];
      if (r.dead || r.st === 'preso') continue;
      const distance = r.p.distanceToSquared(me.p);
      if (distance < nearest) {
        nearest = distance;
        best = r;
      }
      if (r.amp < 0.2 && !r.wing) continue;
      const dist = Math.sqrt(distance);
      const lateral = ((r.p.x - me.p.x) * c - (r.p.z - me.p.z) * s) / max(0.5, dist);
      const muffled = abs(r.p.y - me.p.y) > 1.7 ? 0.15 : 1;
      if (r.wing) {
        const v = r.wing * clamp(1 - dist / 6) ** 2 * muffled;
        if (v > wings) {
          wings = v;
          wingPan = lateral;
        }
      } else {
        const v = r.amp * clamp(1.15 - dist / (left <= 3 ? 6 : 3.9)) ** 2 * 0.5 * muffled;
        if (v > scurry) {
          scurry = v;
          pan = lateral;
        }
      }
    }
    const play = this.mode === 'play';
    this.audio.scurry(play ? scurry : 0, pan, play ? wings : 0, wingPan);
    const state = this.hudState;
    state.hp = me.hp;
    state.en = me.en;
    state.kills = this.kills;
    state.floor = (me.on ? me.p.y : me.ok.y) > F2 - 0.12 ? 2 : 1;
    state.zoom = me.zoom;
    state.useNow = this.useNow;
    state.compass = this.scent.update(this, best, left);
    state.hurtAlpha = max(this.post.hurt * 0.9, play && me.hp < 30 ? 0.35 + 0.15 * sin(this.clock * 5) : 0);
    this.ui.updateHud(state);
  }

  _stepPhysics(dt) {
    const H = FIXED_STEP;
    this._acc = min(this._acc + dt, 0.1);
    while (this._acc >= H) {
      this._acc -= H;
      this._stepMe(H);
      this.roaches.step(H, this.me, this.mode, this.clock, this.physics, this.audio, this.fx, this._callbacks);
      this.level.stepProps(H, this.me, this.audio, this.physics, this._onDrop);
      if (this.hitstop > 0) {
        this._acc = 0;
        break;
      }
    }
  }

  tick(real) {
    const live = this.mode === 'play' || this.mode === 'over';
    if ((this.mode === 'play' || this.mode === 'title') && this.resolution.sample(real)) this._scaleScene();
    let dt = real;
    if (this.hitstop > 0) {
      this.hitstop -= real;
      dt = real * 0.07;
    }

    this.clock += this.mode === 'paused' ? 0 : dt;
    this.G.uTime.value = this.clock;
    this.G.uCatFlash.value = clamp((this.me.inv - 0.75) * 4);
    this.G.uZoomies.value = clamp(this.me.zoom * 2) * (this.calmMotion ? 0.55 : 0.82 + 0.18 * sin(this.clock * 8));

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
      this.items.step(dt, this.clock, this.me, this.mode, this._onTreat);
    }

    this.post.update(real);

    if (this.sayTimer > 0 && (this.sayTimer -= real) <= 0) {
      this.ui.hideBanner();
    }

    this.camCtrl.update(this.mode === 'paused' ? 0 : real, this);

    const eye = this.camera.position;
    this.level.mirror.visible = eye.y > 2.85 && eye.x > 4.56 && eye.x < 7.23 && eye.z > 2.29;
    this.view.update(this.camera);
    this.level.updateFloors(this.view, this.renderer.shadowMap.needsUpdate);
    for (const o of this.level.props) {
      const stage = this.mode === 'title' && abs(o.o[1] - 0.435) < 0.01;
      o.m.visible = !stage && this.view.sees(o.p, o.kind === 'chato' ? 0.32 : o.hy + o.r + 0.03);
    }
    this.roaches.updateVisuals(this.clock, this.me, this.level.meta.floor2Y, this.view);
    this.items.updateVisuals(this.view);
    this.contacts.update(this);
    this.level.shafts.update(this.camera);

    if (this.mode === 'play' || this.mode === 'paused') {
      this.updateHud();
    }
  }

  _loop(t) {
    this._raf = requestAnimationFrame(this._boundLoop);
    const dt = clamp((t - this._prevTime) / 1000, 0, 0.05);
    this._prevTime = t;
    // O menu de pausa é HTML. Só redesenha a cena ao redimensionar ou trocar de perfil.
    if (this._pausedFrame) return;
    this.tick(dt);
    this.post.render(this.scene, this.camera);
    this._pausedFrame = this.mode === 'paused';
  }
}

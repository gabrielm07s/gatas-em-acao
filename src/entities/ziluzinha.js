import * as THREE from 'three';
import { PI, TAU, abs, clamp, cos, damp, lerp, max, sin, ss } from '../core/math.js';

/**
 * Ziluzinha physics: ~31% faster (3.60 vs 2.75 m/s) and ~35% higher jump
 * (6.22² / (2*12.5) = 1.55m vs Bilili's 5.35² / (2*12.5) = 1.15m -> +35.2%).
 */
export const ZILUZINHA_STATS = {
  id: 'zilu',
  modelKey: 'ziluzinha',
  nome: 'Ziluzinha',
  vel: 3.6,
  velZ: 5.6,
  ac: 31,
  acM: 35,
  acZ: 20,
  ar: 12,
  fr: 13,
  frM: 18,
  frZ: 8,
  arS: 5.5,
  giro: 18,
  pulo: 6.22,
  puloZ: 6.75,
  hw: 0.125,
  h: 0.38,
  borda: 0.3,
  peso: 0.45,
  unha: [13, 13, 22],
  tU: 0.21,
  rec: 0.115,
  probes: [
    [0.25, 0.065],
    [-0.17, 0.07]
  ],
  esp: 'Coelhinho',
  espN: 'Coelhinhos',
  barra: 'Coelhinho',
  vazio: 'Sem fôlego: coma ou espere',
  lema: 'Leve, peluda e rápida. Agarra a barata no bote e resolve no chute.',
  attr: [
    ['Peso', 0.34, 'Leve'],
    ['Velocidade', 0.93, 'Alta'],
    ['Pulo', 0.95, 'Alto']
  ],
  espT: 'Coelhinho, o agarrão',
  vence: 'Dona da mureta, dona da casa.',
  cai: 'Ziluzinha desmaiou'
};

export const COELHO_KICKS = 7;
export const COELHO_STEP = 0.092;

const NODE_NAMES = [
  'root',
  'body',
  'head',
  'ear_l',
  'ear_r',
  'tail_base',
  'tail_mid',
  'tail_tip',
  'paw_fl',
  'paw_fr',
  'paw_bl',
  'paw_br'
];

export class ZiluzinhaEntity {
  constructor(modelClone) {
    this.id = 'zilu';
    this.stats = ZILUZINHA_STATS;
    this.root = new THREE.Group();
    this.root.name = 'ziluzinha_entity';
    this.tilt = new THREE.Group();
    this.inner = new THREE.Group();
    this.root.add(this.tilt);
    this.tilt.add(this.inner);

    this.pivY = 0.2;
    this.inner.position.y = -this.pivY;
    this.tilt.position.y = this.pivY;

    this.nodes = {};
    this.restPos = {};
    this.restRot = {};

    this.setModel(modelClone);
    this.resetAnimState();
  }

  setModel(modelClone) {
    while (this.inner.children.length) this.inner.remove(this.inner.children[0]);
    this.model = modelClone;
    this.inner.add(modelClone);

    this.nodes = {};
    this.restPos = {};
    this.restRot = {};
    for (const name of NODE_NAMES) {
      const node = modelClone.getObjectByName(name);
      if (node) {
        this.nodes[name] = node;
        this.restPos[name] = node.position.clone();
        this.restRot[name] = node.rotation.clone();
      }
    }
  }

  resetAnimState() {
    this.phase = 0;
    this.visY = 0;
    this.roll = 0;
    this.pitch = 0;
    this.sq = 1;
    this.sqv = 0;
    this.tailX = [0, 0, 0];
    this.tailY = [0, 0, 0];
    this.tailZ = [0, 0, 0];
    this.lastYaw = 0;
    this.stepIdx = -1;
  }

  triggerLandBounce(strength) {
    this.sqv -= strength * 2.8;
  }

  triggerSelectPop() {
    this.sq = 0.72;
    this.sqv = 2.6;
  }

  _setRot(name, rx, ry, rz) {
    const n = this.nodes[name];
    if (!n) return;
    const r = this.restRot[name];
    n.rotation.set(r.x + rx, r.y + ry, r.z + rz);
  }

  _setPos(name, dx, dy, dz) {
    const n = this.nodes[name];
    if (!n) return;
    const p = this.restPos[name];
    n.position.set(p.x + dx, p.y + dy, p.z + dz);
  }

  update(dt, me, clock, mode, audio, G) {
    const a = me.act;
    const t = me.at;
    const sp = me.sp || 0;
    const w = me.on && !a ? clamp(sp / 2.6) : 0;
    const run = clamp((sp - 2.6) / 2.2);

    this.phase += dt * lerp(2.0, 5.2, clamp(sp / 5.2)) * (w > 0.05 ? 1 : 0);
    if (w > 0.15 && mode === 'play') {
      const si = Math.floor(this.phase * 2);
      if (si !== this.stepIdx) {
        this.stepIdx = si;
        audio?.step(me.surf, 'zilu');
      }
    }

    const dtSafe = max(dt, 0.004);
    const sub = max(1, Math.ceil(dt / 0.008));
    const h = dt / sub;
    for (let i = 0; i < sub; i++) {
      this.sqv += (-380 * (this.sq - 1) - 16 * this.sqv) * h;
      this.sq += this.sqv * h;
    }
    this.sq = clamp(this.sq, 0.65, 1.3);

    let bodyY = 0;
    let bodyPit = 0;
    let bodyYaw = 0;
    let bodyRoll = 0;
    let headPit = 0;
    let headYaw = 0;
    let headRoll = 0;
    let earBack = 0;
    let rollT = 0;
    let tiltPit = 0;
    let tailCurl = 0;

    let tailRaise = 0.45;
    let tailWagAmp = 0.18;
    let tailWagFreq = 2.4;

    let flX = 0, frX = 0, blX = 0, brX = 0;
    let flZ = 0, frZ = 0, blZ = 0, brZ = 0;

    if (w > 0.02) {
      const p = this.phase * TAU;
      const stride = lerp(0.55, 0.98, run) * w;
      flX = sin(p) * stride;
      frX = sin(p + (run > 0.35 ? 0.55 : PI)) * stride;
      blX = sin(p + PI + (run > 0.35 ? 0.4 : 0.15)) * stride;
      brX = sin(p + (run > 0.35 ? PI + 0.95 : 0.15)) * stride;
      bodyY = abs(sin(p)) * 0.022 * w;
      bodyPit = sin(p * 2) * 0.075 * w;
      bodyRoll = cos(p) * 0.045 * w;
      headPit = -bodyPit * 0.6;
      tailRaise = 0.55;
      tailWagAmp = 0.25;
      tailWagFreq = 4.2 + run * 3.0;
    } else {
      bodyY = sin(clock * 2.2) * 0.003;
    }

    if (!me.on && !a) {
      const vy = clamp(me.v.y / 6.5, -1, 1);
      tiltPit = -vy * 0.42;
      flX = -0.6 - vy * 0.25;
      frX = -0.6 - vy * 0.25;
      blX = 0.7 - vy * 0.22;
      brX = 0.7 - vy * 0.22;
      tailRaise = -0.2;
    }

    if (a === 'claw') {
      const s = me.combo % 2 ? 1 : -1;
      const u = clamp(t / (this.stats.tU * 0.85));
      const swing = sin(u * PI);
      bodyYaw = lerp(s * 0.38, -s * 0.5, ss(0.15, 0.85, u));
      bodyPit = -0.16 * swing;
      earBack = 0.65 * swing;
      if (s > 0) {
        flX = -1.35 * swing;
        flZ = -0.32 * swing;
      } else {
        frX = -1.35 * swing;
        frZ = 0.32 * swing;
      }
    } else if (a === 'bote') {
      // Leaping grab pounce
      const u = clamp(t / 0.24);
      tiltPit = lerp(-0.35, 0.25, u);
      if (me.gira) rollT = me.rs ? me.rs * TAU * ss(0.05, 0.45, t) : TAU * ss(0.05, 0.45, t);
      flX = -1.05;
      frX = -1.05;
      blX = 0.95;
      brX = 0.95;
      earBack = 0.7;
      tailRaise = -0.1;
    } else if (a === 'coelho') {
      // Signature Coelhinho: rolls belly-up facing camera, front paws hug roach,
      // hind paws unleash rapid alternating bunny-kicks!
      rollT = (me.rs || 1) * 2.3;
      const k = (max(0, t - 0.12) / COELHO_STEP) * PI;
      const z = ss(0.05, 0.17, t);
      bodyY = -0.02 + 0.008 * sin(k);
      bodyPit = 0.35;
      bodyYaw = 0.11 * sin(k) * z;
      bodyRoll = 0.08 * sin(k * 0.5);
      headPit = 0.45 + 0.06 * sin(k * 0.5);
      headYaw = -0.18 * (me.rs || 1);
      earBack = 0.78;
      // Front paws clutching the cockroach to chest
      flX = -1.15 + 0.16 * sin(k * 1.5);
      frX = -1.15 - 0.16 * sin(k * 1.5);
      flZ = -0.38;
      frZ = 0.38;
      // Hind paws rapid alternating bunny kicks!
      blX = lerp(-1.18, 0.62, 0.5 + 0.5 * cos(k));
      brX = lerp(-1.18, 0.62, 0.5 + 0.5 * cos(k + PI * 0.85));
      blZ = 0.12;
      brZ = -0.12;
      tailRaise = 0.35;
      tailWagAmp = 0.4;
      tailWagFreq = 12;
    } else if (a === 'solta') {
      rollT = (me.rs || 1) * TAU;
      const k = 1 - ss(0.1, 0.3, t);
      flX = -0.35 * k;
      frX = -0.35 * k;
      blX = 0.3 * k;
      brX = 0.3 * k;
      tailRaise = 0.65;
    } else if (a === 'eat') {
      const k = ss(0, 0.22, t) * (1 - ss(1.2, 1.4, t));
      bodyPit = 0.32 * k;
      bodyY = -0.035 * k;
      headPit = 0.62 * k + 0.08 * sin(t * 28);
      tailRaise = -0.15;
    } else if (a === 'dig') {
      if (t < 1.35) {
        const s = t * TAU * 3.6;
        bodyPit = 0.25;
        headPit = 0.45;
        flX = -0.6 + sin(s) * 0.55;
        frX = -0.6 + sin(s + PI) * 0.55;
        tailRaise = 0.45;
      } else {
        bodyY = -0.06;
        bodyPit = -0.25;
        tailRaise = 0.95;
      }
    } else if (a === 'hurt') {
      bodyPit = -0.22;
      headPit = -0.28;
      earBack = 0.85;
      tailRaise = 0.85;
    } else if (a === 'faint') {
      rollT = 1.45;
      headPit = 0.2;
      flX = -0.3;
      frX = -0.2;
      blX = 0.25;
      brX = 0.2;
    } else if (a === 'win') {
      // Ziluzinha victory: tucked "pãozinho" (loaf) on the mureta,
      // fluffy tail curled around body, head turned sideways!
      tailCurl = 1;
      bodyY = -0.092 + 0.003 * sin(clock * 1.9);
      bodyPit = -0.04;
      const look = lerp(0.25, 0.88, ss(-0.35, 0.75, sin(clock * 0.35 + 1.8)));
      headYaw = look * 0.75;
      headPit = -0.06 + 0.03 * sin(clock * 0.5);
      headRoll = 0.07 * look;
      earBack = -0.08;
      // Front paws tucked underneath chest, hind paws folded neatly
      flX = 1.15;
      frX = 1.15;
      flZ = -0.22;
      frZ = 0.22;
      blX = -0.95;
      brX = -0.95;
      blZ = 0.14;
      brZ = -0.14;
    } else if (mode === 'title' && !a) {
      // Poised seated pose on the coffee table, curled fluffy tail
      tailCurl = 0.85;
      bodyY = -0.065 + 0.003 * sin(clock * 2.0);
      bodyPit = -0.34;
      headPit = 0.26;
      headYaw = 0.22 * sin(clock * 0.55);
      flX = 0.32;
      frX = 0.32;
      blX = -0.78;
      brX = -0.78;
    }

    if (me.meow > 0.12 && !['bote', 'coelho', 'solta', 'win', 'faint'].includes(a)) {
      const mk = sin(PI * clamp((0.95 - me.meow) / 0.83));
      headPit -= 0.34 * mk;
      tailRaise += 0.5 * mk;
    }

    if (a !== 'coelho' && a !== 'solta' && abs(this.roll) > PI) {
      this.roll -= Math.sign(this.roll) * TAU;
    }
    this.roll = damp(this.roll, rollT, a === 'coelho' ? 16 : a === 'solta' ? 17 : rollT ? 7 : 12, dt);
    this.pitch = damp(this.pitch, tiltPit, 15, dt);

    this._setPos('body', 0, bodyY, 0);
    this._setRot('body', bodyPit, bodyYaw, bodyRoll);
    this._setRot('head', headPit, headYaw, headRoll);

    const earTwitch = ss(0.985, 1, sin(clock * 1.9)) * sin(clock * 60) * 0.15;
    this._setRot('ear_l', -earBack * 0.45, earBack * 0.35 + earTwitch, -earBack * 0.3);
    this._setRot('ear_r', -earBack * 0.45, -earBack * 0.35, earBack * 0.3);

    this._setRot('paw_fl', flX, 0, flZ);
    this._setRot('paw_fr', frX, 0, frZ);
    this._setRot('paw_bl', blX, 0, blZ);
    this._setRot('paw_br', brX, 0, brZ);

    // 3-segment fluffy tail (curls neatly around body in pãozinho / title pose)
    const dYaw = clamp((me.yaw - this.lastYaw) / dtSafe, -12, 12);
    this.lastYaw = me.yaw;
    const tailNodes = ['tail_base', 'tail_mid', 'tail_tip'];
    const curlTargetY = [0.78, 0.92, 0.85];
    const curlTargetX = [-0.45, -0.18, 0.08];
    const curlTargetZ = [-0.2, -0.15, -0.05];

    for (let i = 0; i < 3; i++) {
      const q = clock * tailWagFreq - i * 0.65;
      let tx = i === 0 ? tailRaise : 0.14 + 0.06 * sin(q * 1.2);
      let ty = tailWagAmp * sin(q) * (0.65 + i * 0.42) - dYaw * 0.032 * (i + 1);
      let tz = 0;
      if (tailCurl > 0.01) {
        const tipFlick = i === 2 ? 0.16 * max(0, sin(clock * 0.7)) * sin(clock * 2.2) : 0;
        tx = lerp(tx, curlTargetX[i], tailCurl);
        ty = lerp(ty, curlTargetY[i] + tipFlick, tailCurl);
        tz = lerp(tz, curlTargetZ[i], tailCurl);
      }
      const rate = lerp(19, 10, i / 2);
      this.tailX[i] = damp(this.tailX[i], tx, rate, dt);
      this.tailY[i] = damp(this.tailY[i], ty, rate, dt);
      this.tailZ[i] = damp(this.tailZ[i], tz, rate, dt);
      this._setRot(tailNodes[i], this.tailX[i], this.tailY[i], this.tailZ[i]);
    }

    if (me.on && abs(me.p.y - this.visY) < 0.3) this.visY = damp(this.visY, me.p.y, 18, dt);
    else this.visY = me.p.y;

    this.root.position.set(me.p.x, this.visY, me.p.z);
    this.root.rotation.y = me.yaw;

    const q = this.sq;
    const rollLift = abs(sin(this.roll)) * 0.038 + max(0, -cos(this.roll)) * 0.05;
    this.tilt.scale.set(1 + (1 - q) * 0.45, q, 1 + (1 - q) * 0.4);
    this.tilt.position.y = this.pivY * q + rollLift;
    this.tilt.rotation.set(this.pitch, 0, this.roll);

    if (G && G.uCat) {
      this.root.updateMatrixWorld(true);
      const U = G.uCat.value;
      const wp = new THREE.Vector3();
      const setSphere = (idx, nodeName, r) => {
        const nd = this.nodes[nodeName] || this.root;
        nd.getWorldPosition(wp);
        U[idx].set(wp.x, wp.y - 0.02, wp.z, r);
      };
      setSphere(0, 'body', 0.1);
      setSphere(1, 'head', 0.075);
      setSphere(2, 'tail_base', 0.075);
      setSphere(3, 'tail_mid', 0.065);
    }
  }
}

import * as THREE from 'three';
import { PI, TAU, abs, clamp, cos, damp, lerp, max, sin, ss } from '../core/math.js';

export const BILILI_STATS = {
  id: 'bilili',
  modelKey: 'bilili',
  nome: 'Bilili',
  vel: 2.75,
  velZ: 4.5,
  ac: 17,
  acM: 24,
  acZ: 11,
  ar: 7,
  fr: 9.5,
  frM: 16,
  frZ: 5.5,
  arS: 3.2,
  giro: 11,
  pulo: 5.35,
  puloZ: 5.9,
  hw: 0.15,
  h: 0.38,
  borda: 0.21,
  peso: 1.0,
  unha: [16, 16, 26],
  tU: 0.27,
  rec: 0.17,
  probes: [
    [0.25, 0.08],
    [-0.17, 0.09]
  ],
  esp: 'Barrigada',
  espN: 'Barrigadas',
  barra: 'Pança',
  vazio: 'Pança vazia: coma ou espere',
  lema: 'Pesada, sem pressa e sem dó. Quando a pança cai, a sala inteira sente.',
  attr: [
    ['Peso', 0.95, 'Alto'],
    ['Velocidade', 0.58, 'Média'],
    ['Pulo', 0.55, 'Médio']
  ],
  espT: 'Barrigada em área',
  vence: 'Pança pra cima, missão cumprida.',
  cai: 'Bilili desmaiou'
};

const NODE_NAMES = [
  'root',
  'body',
  'belly',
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

export class BililiEntity {
  constructor(modelClone) {
    this.id = 'bilili';
    this.stats = BILILI_STATS;
    this.root = new THREE.Group();
    this.root.name = 'bilili_entity';
    this.tilt = new THREE.Group();
    this.inner = new THREE.Group();
    this.root.add(this.tilt);
    this.tilt.add(this.inner);

    this.pivY = 0.19;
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
    this.lie = 0;
    this.sq = 1;
    this.sqv = 0;
    this.by = 0;
    this.bv = 0;
    this.bx = 0;
    this.bvx = 0;
    this.bz = 0;
    this.bvz = 0;
    this.lastV = new THREE.Vector3();
    this.tailX = [0, 0, 0];
    this.tailY = [0, 0, 0];
    this.lastYaw = 0;
    this.stepIdx = -1;
  }

  triggerImpactBounce() {
    this.sq = 0.54;
    this.sqv = 0;
    this.by = -0.04;
    this.bv = 1.65;
  }

  triggerLandBounce(strength) {
    this.sqv -= strength * 6.2;
    this.bv -= strength * 0.9;
  }

  triggerSelectPop() {
    this.sq = 0.62;
    this.sqv = 2.2;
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
    const w = me.on && !a ? clamp(sp / 2.2) : 0;
    const run = clamp((sp - 2.3) / 1.8);

    this.phase += dt * lerp(1.5, 4.0, clamp(sp / 4.2)) * (w > 0.05 ? 1 : 0);
    if (w > 0.15 && mode === 'play') {
      const si = Math.floor(this.phase * 2);
      if (si !== this.stepIdx) {
        this.stepIdx = si;
        audio?.step(me.surf, 'bilili');
      }
    }

    // Spring-damper for squash/stretch and heavy belly sway
    const dtSafe = max(dt, 0.004);
    const sY = sin(me.yaw);
    const cY = cos(me.yaw);
    const ax = clamp((me.v.x - this.lastV.x) / dtSafe, -45, 45);
    const ay = clamp((me.v.y - this.lastV.y) / dtSafe, -60, 60);
    const az = clamp((me.v.z - this.lastV.z) / dtSafe, -45, 45);
    this.lastV.copy(me.v);

    const bobAcc = w * sin(this.phase * TAU * 2) * lerp(5.5, 11.5, run);
    const sub = max(1, Math.ceil(dt / 0.008));
    const h = dt / sub;
    for (let i = 0; i < sub; i++) {
      this.bv += (-320 * this.by - 8.2 * this.bv - (ay * 0.42 + bobAcc)) * h;
      this.by += this.bv * h;
      this.bvx += (-250 * this.bx - 7.4 * this.bvx - ((ax * cY - az * sY) * 0.45 + w * cos(this.phase * TAU) * 5.2)) * h;
      this.bx += this.bvx * h;
      this.bvz += (-290 * this.bz - 8.4 * this.bvz - (ax * sY + az * cY) * 0.34) * h;
      this.bz += this.bvz * h;
      this.sqv += (-340 * (this.sq - 1) - 15 * this.sqv) * h;
      this.sq += this.sqv * h;
    }
    this.by = clamp(this.by, -0.042, 0.042);
    this.bx = clamp(this.bx, -0.036, 0.036);
    this.bz = clamp(this.bz, -0.03, 0.03);
    this.sq = clamp(this.sq, 0.48, 1.32);

    // Target pose parameters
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
    let lieT = 0;
    let tailRaise = 0.28;
    let tailWagAmp = 0.14;
    let tailWagFreq = 2.0;

    let flX = 0, frX = 0, blX = 0, brX = 0;
    let flZ = 0, frZ = 0, blZ = 0, brZ = 0;

    // Locomotion gait
    if (w > 0.02) {
      const p = this.phase * TAU;
      const stride = lerp(0.45, 0.82, run) * w;
      flX = sin(p) * stride;
      brX = sin(p + (run > 0.4 ? 0.35 : 0.2)) * stride;
      frX = sin(p + PI) * stride;
      blX = sin(p + PI + (run > 0.4 ? 0.35 : 0.2)) * stride;
      bodyY = abs(sin(p)) * 0.018 * w;
      bodyPit = sin(p * 2) * 0.05 * w;
      bodyRoll = cos(p) * 0.055 * w;
      headPit = -bodyPit * 0.55;
      tailRaise = 0.42;
      tailWagAmp = 0.22;
      tailWagFreq = 3.5 + run * 2.5;
    } else {
      bodyY = sin(clock * 2.1) * 0.004;
      headYaw = sin(clock * 0.65) * 0.1;
    }

    // Airborne
    if (!me.on && !a) {
      const vy = clamp(me.v.y / 6, -1, 1);
      tiltPit = -vy * 0.34;
      flX = -0.45 - vy * 0.25;
      frX = -0.45 - vy * 0.25;
      blX = 0.55 - vy * 0.2;
      brX = 0.55 - vy * 0.2;
      tailRaise = -0.25;
    }

    // Actions
    if (a === 'claw') {
      const s = me.combo % 2 ? 1 : -1;
      const u = clamp(t / (this.stats.tU * 0.85));
      const swing = sin(u * PI);
      bodyYaw = lerp(s * 0.32, -s * 0.42, ss(0.15, 0.85, u));
      bodyPit = -0.14 * swing;
      earBack = 0.55 * swing;
      if (s > 0) {
        flX = -1.25 * swing;
        flZ = -0.35 * swing;
      } else {
        frX = -1.25 * swing;
        frZ = 0.35 * swing;
      }
      tailRaise = 0.55;
    } else if (a === 'up') {
      const k = ss(0, 0.28, t);
      tiltPit = -0.32 * k;
      flX = -0.65 * k;
      frX = -0.65 * k;
      blX = 0.65 * k;
      brX = 0.65 * k;
      flZ = 0.35 * k;
      frZ = -0.35 * k;
      blZ = 0.35 * k;
      brZ = -0.35 * k;
      earBack = 0.4;
      tailRaise = 0.8;
    } else if (a === 'down') {
      tiltPit = 0.18;
      flX = -0.45;
      frX = -0.45;
      blX = 0.55;
      brX = 0.55;
      flZ = 0.55;
      frZ = -0.55;
      blZ = 0.55;
      brZ = -0.55;
      earBack = 0.7;
      tailRaise = 0.9;
    } else if (a === 'land') {
      const k = 1 - ss(0.05, 0.3, t);
      bodyY = -0.055 * k;
      flZ = 0.45 * k;
      frZ = -0.45 * k;
      blZ = 0.45 * k;
      brZ = -0.45 * k;
      earBack = 0.35 * k;
    } else if (a === 'eat') {
      const k = ss(0, 0.22, t) * (1 - ss(1.2, 1.4, t));
      bodyPit = 0.26 * k;
      bodyY = -0.025 * k;
      headPit = 0.58 * k + 0.08 * sin(t * 26);
      tailRaise = -0.15;
    } else if (a === 'dig') {
      if (t < 1.35) {
        const s = t * TAU * 3.3;
        bodyPit = 0.22;
        headPit = 0.42;
        flX = -0.55 + sin(s) * 0.52;
        frX = -0.55 + sin(s + PI) * 0.52;
        tailRaise = 0.5;
      } else {
        bodyY = -0.04;
        bodyPit = -0.22;
        tailRaise = 0.95;
      }
    } else if (a === 'hurt') {
      bodyPit = -0.22;
      headPit = -0.28;
      earBack = 0.85;
      tailRaise = 0.85;
    } else if (a === 'faint') {
      rollT = 1.48;
      headPit = 0.2;
      flX = -0.35;
      frX = -0.25;
      blX = 0.3;
      brX = 0.2;
      tailRaise = -0.4;
      tailWagAmp = 0.02;
    } else if (a === 'win') {
      // Iconic Bilili victory: lying belly-up, relaxed paws in the air, head turned toward camera
      const sway = sin(clock * 2.4);
      rollT = 2.15 + 0.09 * sway;
      bodyY = -0.03;
      bodyYaw = 0.06 * sway;
      headYaw = -0.45 + 0.14 * sin(clock * 1.3);
      headPit = 0.28;
      headRoll = -0.55;
      flX = -0.55 + 0.14 * sin(clock * 3.1);
      frX = -0.55 - 0.14 * sin(clock * 3.1);
      blX = 0.35 - 0.1 * sin(clock * 2.7);
      brX = 0.35 + 0.1 * sin(clock * 2.7);
      flZ = 0.22;
      frZ = -0.22;
      blZ = 0.28;
      brZ = -0.28;
      tailRaise = -0.15;
      tailWagAmp = 0.32;
      tailWagFreq = 2.3;
    } else if (mode === 'title' && !a) {
      // Cozy loafing/relaxed lounge on the coffee table
      lieT = 1;
      bodyY = -0.065 + 0.004 * sin(clock * 2.0);
      bodyPit = -0.05;
      headYaw = 0.18 * sin(clock * 0.7);
      headPit = -0.04;
      flX = -0.82;
      frX = -0.74;
      blX = 0.75;
      brX = 0.75;
      flZ = 0.18;
      frZ = -0.18;
      tailRaise = -0.3;
      tailWagAmp = 0.24;
      tailWagFreq = 1.2;
    }

    // Meow overlay
    if (me.meow > 0.12 && !['up', 'down', 'land', 'win', 'faint'].includes(a)) {
      const mk = sin(PI * clamp((0.95 - me.meow) / 0.83));
      headPit -= 0.32 * mk;
      earBack -= 0.15 * mk;
      tailRaise += 0.45 * mk;
    }

    this.lie = damp(this.lie, lieT, 5, dt);
    this.roll = damp(this.roll, rollT, rollT ? 7 : 12, dt);
    this.pitch = damp(this.pitch, tiltPit, 14, dt);

    // Apply transforms to GLB nodes
    this._setPos('body', 0, bodyY, 0);
    this._setRot('body', bodyPit, bodyYaw, bodyRoll);

    if (this.nodes.belly) {
      const bellyScale = a === 'win' ? 1.14 + 0.03 * sin(clock * 4.8) : 1 + this.lie * 0.06;
      this._setPos('belly', this.bx, this.by + this.lie * 0.015, this.bz);
      this.nodes.belly.scale.set(
        bellyScale * (1 - this.by * 3.0),
        bellyScale * (1 + this.by * 4.5),
        bellyScale * (1 - this.by * 2.0)
      );
      this._setRot('belly', 0, 0, this.bx * 4.0);
    }

    this._setRot('head', headPit, headYaw, headRoll);
    const earTwitch = ss(0.985, 1, sin(clock * 1.7)) * sin(clock * 55) * 0.14;
    this._setRot('ear_l', -earBack * 0.45, earBack * 0.3 + earTwitch, -earBack * 0.3);
    this._setRot('ear_r', -earBack * 0.45, -earBack * 0.3, earBack * 0.3);

    this._setRot('paw_fl', flX, 0, flZ);
    this._setRot('paw_fr', frX, 0, frZ);
    this._setRot('paw_bl', blX, 0, blZ);
    this._setRot('paw_br', brX, 0, brZ);

    // 3-segment articulated tail with follow-through
    const dYaw = clamp((me.yaw - this.lastYaw) / dtSafe, -10, 10);
    this.lastYaw = me.yaw;
    const tailNodes = ['tail_base', 'tail_mid', 'tail_tip'];
    for (let i = 0; i < 3; i++) {
      const q = clock * tailWagFreq - i * 0.7;
      const targetX = i === 0 ? tailRaise : 0.12 + 0.06 * sin(q * 1.2);
      const targetY = tailWagAmp * sin(q) * (0.6 + i * 0.4) - dYaw * 0.03 * (i + 1);
      const rate = lerp(18, 9, i / 2);
      this.tailX[i] = damp(this.tailX[i], targetX, rate, dt);
      this.tailY[i] = damp(this.tailY[i], targetY, rate, dt);
      this._setRot(tailNodes[i], this.tailX[i], this.tailY[i], 0);
    }

    // Root placement + squash & stretch
    if (me.on && abs(me.p.y - this.visY) < 0.3) this.visY = damp(this.visY, me.p.y, 17, dt);
    else this.visY = me.p.y;

    this.root.position.set(me.p.x, this.visY, me.p.z);
    this.root.rotation.y = me.yaw;

    const q = this.sq;
    const rollLift = abs(sin(this.roll)) * 0.045 + max(0, -cos(this.roll)) * 0.06;
    this.tilt.scale.set(1 + (1 - q) * 0.58, q, 1 + (1 - q) * 0.48);
    this.tilt.position.y = this.pivY * q + rollLift;
    this.tilt.rotation.set(this.pitch, 0, this.roll);

    // Update contact shadow spheres in global uniforms
    if (G && G.uCat) {
      this.root.updateMatrixWorld(true);
      const U = G.uCat.value;
      const wp = new THREE.Vector3();
      const setSphere = (idx, nodeName, r) => {
        const nd = this.nodes[nodeName] || this.root;
        nd.getWorldPosition(wp);
        U[idx].set(wp.x, wp.y - 0.02, wp.z, r);
      };
      setSphere(0, 'belly', 0.13);
      setSphere(1, 'body', 0.13);
      setSphere(2, 'head', 0.09);
      setSphere(3, 'tail_base', 0.08);
    }
  }
}

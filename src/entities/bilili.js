import { CatRig } from './catRig.js';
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

const MUTE_POSES = ['up', 'down', 'land', 'win', 'faint'];

export class BililiEntity extends CatRig {
  constructor(model) {
    super(model, BILILI_STATS, 0.19);
  }

  update(dt, me, clock, mode, audio, G) {
    const a = me.act;
    const t = me.at;
    this.beginPose(dt, me, mode, audio);
    const w = this.walk,
      run = this.gallop;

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
      this.bvx +=
        (-250 * this.bx - 7.4 * this.bvx - ((ax * cY - az * sY) * 0.45 + w * cos(this.phase * TAU) * 5.2)) * h;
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

    let flX = 0,
      frX = 0,
      blX = 0,
      brX = 0;
    let flZ = 0,
      frZ = 0,
      blZ = 0,
      brZ = 0;

    // Locomotion gait
    if (w > 0.02) {
      const p = this.phase * TAU;
      const stride = lerp(0.45, 0.82, run) * w;
      flX = sin(this.pawPhase[0]) * stride;
      frX = sin(this.pawPhase[1]) * stride;
      blX = sin(this.pawPhase[2]) * stride;
      brX = sin(this.pawPhase[3]) * stride;
      bodyY = (abs(sin(p)) * 0.014 - 0.013) * w;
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
      rollT = me.rs * 2.58 * ss(0, 0.178, t);
      tiltPit = -0.29 * k;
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
      rollT = me.rs * 2.58 * (1 - ss(0, 0.043, t));
      tiltPit = 0.16;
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
      rollT = 2.92 + 0.077 * sway;
      bodyY = -0.03;
      bodyYaw = 0.06 * sway;
      headYaw = -0.67 + 0.14 * sin(clock * 1.3);
      headPit = 0.5;
      headRoll = -0.55;
      flX = -0.55 + 0.14 * sin(clock * 3.1);
      frX = -0.55 - 0.14 * sin(clock * 3.1);
      blX = 0.35 - 0.1 * sin(clock * 2.7);
      brX = 0.35 + 0.1 * sin(clock * 2.7);
      flZ = 0.22;
      frZ = -0.22;
      blZ = 0.28;
      brZ = -0.28;
      tailRaise = -0.63;
      tailWagAmp = 0.23;
      tailWagFreq = 1.07;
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
    if (me.meow > 0.12 && !MUTE_POSES.includes(a)) {
      const mk = sin(PI * clamp((0.95 - me.meow) / 0.83));
      headPit -= 0.32 * mk;
      earBack -= 0.15 * mk;
      tailRaise += 0.45 * mk;
    }

    this.lie = damp(this.lie, lieT, 5, dt);
    this.roll = damp(this.roll, rollT, a === 'up' ? 23 : a === 'down' || a === 'land' ? 55 : rollT ? 7 : 13, dt);
    this.pitch = damp(this.pitch, tiltPit, 14, dt);

    // Apply transforms to GLB nodes
    const chew = me.chew > 0 && !a ? ss(0, 0.18, me.chew) : 0;
    bodyY -= 0.019 * chew;
    headPit += chew * (0.43 + 0.095 * sin(clock * 26));
    headRoll += 0.042 * chew * cos(clock * 26);
    bodyPit += 0.06 * this.crouch;
    bodyYaw += this.turn * 0.14;
    headYaw += this.turn * 0.23;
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

    const bite = a === 'eat' ? ss(0, 0.26, t) * (1 - ss(1.18, 1.39, t)) : chew;
    this._setPos('head', 0, -bite * (0.041 + 0.008 * sin(clock * 28)) - (a === 'win' ? 0.036 : 0), bite * 0.016);
    this._setRot('head', headPit, headYaw, headRoll);
    const earTwitch = ss(0.985, 1, sin(clock * 1.7)) * sin(clock * 55) * 0.14;
    this._setRot('ear_l', -earBack * 0.45, earBack * 0.3 + earTwitch, -earBack * 0.3);
    this._setRot(
      'ear_r',
      -earBack * 0.45,
      -earBack * 0.33 + 0.12 * ss(0.965, 1, cos(clock * 1.19)) * sin(clock * 53),
      earBack * 0.3
    );

    this._setRot('paw_fl', flX, 0, flZ);
    this._setRot('paw_fr', frX, 0, frZ);
    this._setRot('paw_bl', blX, 0, blZ);
    this._setRot('paw_br', brX, 0, brZ);

    this.tail(dt, me, clock, tailRaise, tailWagAmp, tailWagFreq);
    this.finishPose(dt, me, clock, mode, G);
  }
}

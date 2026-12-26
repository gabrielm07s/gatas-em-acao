import { CatRig } from './catRig.js';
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

const MUTE_POSES = ['bote', 'coelho', 'solta', 'win', 'faint'];

export class ZiluzinhaEntity extends CatRig {
  constructor(model) {
    super(model, ZILUZINHA_STATS, 0.204);
  }

  update(dt, me, clock, mode, audio, G) {
    const a = me.act;
    const t = me.at;
    this.beginPose(dt, me, mode, audio);
    const w = this.walk,
      run = this.gallop;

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

    let flX = 0,
      frX = 0,
      blX = 0,
      brX = 0;
    let flZ = 0,
      frZ = 0,
      blZ = 0,
      brZ = 0;

    if (w > 0.02) {
      const p = this.phase * TAU;
      const stride = lerp(0.55, 0.98, run) * w;
      flX = sin(this.pawPhase[0]) * stride;
      frX = sin(this.pawPhase[1]) * stride;
      blX = sin(this.pawPhase[2]) * stride;
      brX = sin(this.pawPhase[3]) * stride;
      bodyY = (abs(sin(p)) * 0.014 - 0.013) * w;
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
      rollT = (me.rs || 1) * 2.73;
      const k = (max(0, t - 0.17) / COELHO_STEP) * PI;
      const z = ss(0.05, 0.17, t);
      bodyY = -0.02 + 0.008 * sin(k);
      bodyPit = 0.16;
      bodyYaw = 0.11 * sin(k) * z;
      bodyRoll = 0.08 * sin(k * 0.5);
      headPit = 0.66 + 0.06 * sin(k * 0.5);
      headYaw = -0.18 * (me.rs || 1);
      earBack = 0.78;
      // Front paws clutching the cockroach to chest
      flX = 0.26 + 0.09 * sin(k * 1.5);
      frX = 0.26 - 0.09 * sin(k * 1.5);
      flZ = -0.17;
      frZ = 0.17;
      // Hind paws rapid alternating bunny kicks!
      blX = lerp(-1.18, 0.62, 0.5 + 0.5 * cos(k));
      brX = lerp(-1.18, 0.62, 0.5 + 0.5 * cos(k + PI));
      blZ = 0.12;
      brZ = -0.12;
      tailRaise = -0.75;
      tailWagAmp = 0.24;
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
      flX = 0.78;
      frX = 0.78;
      flZ = -0.22;
      frZ = 0.22;
      blX = -0.75;
      brX = -0.75;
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

    if (me.meow > 0.12 && !MUTE_POSES.includes(a)) {
      const mk = sin(PI * clamp((0.95 - me.meow) / 0.83));
      headPit -= 0.34 * mk;
      tailRaise += 0.5 * mk;
    }

    if (a !== 'coelho' && a !== 'solta' && a !== 'bote' && abs(this.roll) > PI) {
      this.roll -= Math.sign(this.roll) * TAU;
    }
    this.roll = damp(
      this.roll,
      rollT,
      a === 'coelho' ? 16 : a === 'solta' ? 21 : a === 'bote' ? 26 : rollT ? 7 : 12,
      dt
    );
    this.pitch = damp(this.pitch, tiltPit, 15, dt);

    const chew = me.chew > 0 && !a ? ss(0, 0.18, me.chew) : 0;
    bodyY -= 0.019 * chew;
    headPit += chew * (0.43 + 0.095 * sin(clock * 26));
    headRoll += 0.042 * chew * cos(clock * 26);
    bodyPit += 0.06 * this.crouch;
    bodyYaw += this.turn * 0.14;
    headYaw += this.turn * 0.23;
    this._setPos('body', 0, bodyY, 0);
    this._setRot('body', bodyPit, bodyYaw, bodyRoll);
    const bite = a === 'eat' ? ss(0, 0.26, t) * (1 - ss(1.18, 1.39, t)) : chew;
    this._setPos(
      'head',
      0,
      -bite * (0.041 + 0.008 * sin(clock * 28)) - (a === 'coelho' ? 0.039 : 0),
      bite * 0.016
    );
    this._setRot('head', headPit, headYaw, headRoll);

    const earTwitch = ss(0.985, 1, sin(clock * 1.9)) * sin(clock * 60) * 0.15;
    this._setRot('ear_l', -earBack * 0.45, earBack * 0.35 + earTwitch, -earBack * 0.3);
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

    this.tail(dt, me, clock, tailRaise, tailWagAmp, tailWagFreq, tailCurl);
    this.finishPose(dt, me, clock, mode, G);
  }
}

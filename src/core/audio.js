import { TAU, clamp, exp, floor, max, rr, sin } from './math.js';

const VOZ = {
  bilili: {
    d: 0.9,
    f: [
      [0, 392],
      [0.1, 620],
      [0.34, 682],
      [0.68, 500],
      [1, 325]
    ],
    fm: 0.9,
    corpo: 0.62,
    trino: 0,
    vib: [6, 15]
  },
  zilu: {
    d: 1.05,
    f: [
      [0, 600],
      [0.07, 850],
      [0.24, 1010],
      [0.48, 820],
      [0.7, 905],
      [1, 575]
    ],
    fm: 1.2,
    corpo: 0.1,
    trino: 0.15,
    vib: [7.4, 26]
  }
};

export class AudioEngine {
  constructor() {
    this.c = null;
    this.mute = false;
    this.out = null;
    this.nb = null;
    this.rev = null;
    this.sg = null;
    this.sp = null;
    this.pg = null;
    this._unlockBound = () => this.init();
  }

  attachUnlockListeners() {
    for (const evt of ['pointerdown', 'pointerup', 'touchstart', 'touchend', 'keydown']) {
      window.addEventListener(evt, this._unlockBound, { capture: true, passive: true });
    }
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden && this.c) this.init();
    });
  }

  init() {
    if (this.c) {
      if (this.c.state !== 'running') {
        this.c.resume().catch(() => {});
      }
      return;
    }
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'playback';
    } catch {
      // ignore unsupported audioSession
    }
    const c = (this.c = new Ctx({ latencyHint: 'interactive' }));
    // Primeiro gesto do usuário, sem depender de timer ou download no iOS.
    const prime = c.createBufferSource();
    prime.buffer = c.createBuffer(1, 1, c.sampleRate);
    prime.connect(c.destination);
    prime.start();
    c.resume?.().catch(() => {});

    const cp = c.createDynamicsCompressor();
    cp.threshold.value = -14;
    cp.ratio.value = 5;

    this.out = c.createGain();
    this.out.gain.value = this.mute ? 0 : 0.85;
    this.out.connect(cp).connect(c.destination);

    // White noise buffer (2 s)
    const nb = (this.nb = c.createBuffer(1, c.sampleRate * 2, c.sampleRate));
    const nd = nb.getChannelData(0);
    for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;

    // Short room reverb IR
    const ir = c.createBuffer(2, Math.floor(c.sampleRate * 0.7), c.sampleRate);
    for (let k = 0; k < 2; k++) {
      const q = ir.getChannelData(k);
      for (let i = 0; i < q.length; i++) {
        q[i] = (Math.random() * 2 - 1) * exp((-i / c.sampleRate) * 9);
      }
    }
    const cv = (this.rev = c.createConvolver());
    cv.buffer = ir;
    const rg = c.createGain();
    rg.gain.value = 0.22;
    cv.connect(rg).connect(this.out);

    // Looping cockroach scurry buffer with stereo panning
    const sb = c.createBuffer(1, Math.floor(c.sampleRate * 1.5), c.sampleRate);
    const sd = sb.getChannelData(0);
    for (let t = 0; t < 1.5; t += 0.018 + Math.random() * 0.028) {
      const o = floor(t * c.sampleRate);
      const a = 0.3 + Math.random() * 0.7;
      for (let i = 0; i < 150 && o + i < sd.length; i++) {
        sd[o + i] += (Math.random() * 2 - 1) * exp(-i / 22) * a;
      }
    }
    const ns = c.createBufferSource();
    ns.buffer = sb;
    ns.loop = true;
    const f = c.createBiquadFilter();
    f.type = 'bandpass';
    f.frequency.value = 5200;
    f.Q.value = 0.9;
    this.sg = c.createGain();
    this.sg.gain.value = 0;
    this.sp = c.createStereoPanner ? c.createStereoPanner() : c.createGain();
    ns.connect(f).connect(this.sg).connect(this.sp).connect(this.out);
    ns.start();
    // Um único zumbido contínuo por canal, com batimento entre harmônicos próximos.
    this.wg = c.createGain();
    this.wg.gain.value = 0;
    this.wp = c.createStereoPanner ? c.createStereoPanner() : c.createGain();
    const air = c.createBiquadFilter();
    air.type = 'bandpass';
    air.frequency.value = 940;
    air.Q.value = 0.86;
    air.connect(this.wg).connect(this.wp).connect(this.out);
    for (const hz of [107, 113]) {
      const wing = c.createOscillator();
      wing.type = 'sawtooth';
      wing.frequency.value = hz;
      wing.connect(air);
      wing.start();
    }
    this.lastScurry = this.lastWings = this.lastPan = this.lastWingPan = 0;
  }

  setMute(muted) {
    this.mute = !!muted;
    if (this.c && this.out) {
      this.out.gain.setTargetAtTime(this.mute ? 0 : 0.85, this.c.currentTime, 0.02);
    }
  }

  env(g, t, pts) {
    g.gain.setValueAtTime(0.0001, t);
    for (const [dt, v] of pts) {
      g.gain.exponentialRampToValueAtTime(max(0.0001, v), t + dt);
    }
  }

  noise(t, d, type, f0, f1, q, v, at = 0.004, wet = 0.3) {
    const c = this.c;
    if (!c) return;
    t += c.currentTime;
    const s = c.createBufferSource();
    s.buffer = this.nb;
    const f = c.createBiquadFilter();
    f.type = type;
    f.Q.value = q;
    f.frequency.setValueAtTime(f0, t);
    f.frequency.exponentialRampToValueAtTime(max(20, f1), t + d);
    const g = c.createGain();
    this.env(g, t, [
      [at, v],
      [d, 0.0001]
    ]);
    s.connect(f).connect(g);
    g.connect(this.out);
    if (wet) {
      const w = c.createGain();
      w.gain.value = wet;
      g.connect(w).connect(this.rev);
    }
    s.start(t, Math.random());
    s.stop(t + d + 0.05);
  }

  tone(t, d, type, f0, f1, v, at = 0.004, wet = 0.3) {
    const c = this.c;
    if (!c) return;
    t += c.currentTime;
    const o = c.createOscillator();
    o.type = type;
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(max(1, f1), t + d);
    const g = c.createGain();
    this.env(g, t, [
      [at, v],
      [d, 0.0001]
    ]);
    o.connect(g);
    g.connect(this.out);
    if (wet) {
      const w = c.createGain();
      w.gain.value = wet;
      g.connect(w).connect(this.rev);
    }
    o.start(t);
    o.stop(t + d + 0.05);
  }

  meow(g = 'bilili', p = 1, dur, vol = 1) {
    const c = this.c;
    if (!c) return;
    const z = VOZ[g] || VOZ.bilili;
    const d = dur || z.d;
    const t = c.currentTime + 0.005;
    const k = p * rr(0.96, 1.05);
    const o = c.createOscillator();
    const o2 = c.createOscillator();
    const o3 = c.createOscillator();
    const m = c.createGain();
    const mix = c.createGain();
    o.type = 'sawtooth';
    o2.type = 'triangle';
    o3.type = 'sine';
    for (const [q, r] of [
      [o, 1],
      [o2, 1],
      [o3, 0.5]
    ]) {
      z.f.forEach(([x, f], i) =>
        i ? q.frequency.linearRampToValueAtTime(f * k * r, t + x * d) : q.frequency.setValueAtTime(f * k * r, t)
      );
    }
    const l = c.createOscillator();
    const lg = c.createGain();
    l.frequency.value = z.vib[0];
    lg.gain.setValueAtTime(0, t);
    lg.gain.linearRampToValueAtTime(z.vib[1], t + d * 0.7);
    l.connect(lg);
    lg.connect(o.frequency);
    lg.connect(o2.frequency);

    for (const [q, v] of [
      [o, 0.55],
      [o2, 0.5]
    ]) {
      const a = c.createGain();
      a.gain.value = v;
      q.connect(a).connect(mix);
    }
    const sb = c.createGain();
    sb.gain.value = z.corpo * 0.3;
    o3.connect(sb).connect(m);

    let saida = mix;
    const fim = [o, o2, o3, l];
    if (z.trino) {
      const tr = c.createGain();
      const am = c.createOscillator();
      const ag = c.createGain();
      am.type = 'square';
      am.frequency.value = 29;
      ag.gain.setValueAtTime(0.45, t);
      ag.gain.linearRampToValueAtTime(0, t + z.trino * 1.25);
      tr.gain.setValueAtTime(0.55, t);
      tr.gain.linearRampToValueAtTime(1, t + z.trino * 1.25);
      am.connect(ag).connect(tr.gain);
      mix.connect(tr);
      saida = tr;
      fim.push(am);
    }

    const formants = [
      [
        [0, 340],
        [0.22, 820],
        [0.5, 1020],
        [1, 480]
      ],
      [
        [0, 2500],
        [0.25, 2050],
        [0.55, 1420],
        [1, 900]
      ],
      [
        [0, 3500],
        [0.5, 3000],
        [1, 2600]
      ]
    ];
    formants.forEach((F, i) => {
      const flt = c.createBiquadFilter();
      flt.type = 'bandpass';
      flt.Q.value = [5, 8, 9][i];
      F.forEach(([x, v], j) =>
        j ? flt.frequency.linearRampToValueAtTime(v * z.fm, t + x * d) : flt.frequency.setValueAtTime(v * z.fm, t)
      );
      const gg = c.createGain();
      gg.gain.value = [1.5, 1.1, 0.45][i];
      saida.connect(flt).connect(gg).connect(m);
    });

    this.env(m, t, [
      [0.06, 0.32 * vol],
      [d * 0.4, 0.55 * vol],
      [d * 0.75, 0.34 * vol],
      [d, 0.0001]
    ]);
    m.connect(this.out);
    m.connect(this.rev);
    for (const q of fim) {
      q.start(t);
      q.stop(t + d + 0.05);
    }
    this.noise(0.02, d * 0.8, 'bandpass', 2600 * z.fm, 1500 * z.fm, 1.2, 0.03 * vol, 0.1);
  }

  prr(t = 0, d = 0.16, f0 = 560, f1 = 900, v = 0.22) {
    const c = this.c;
    if (!c) return;
    t += c.currentTime;
    const o = c.createOscillator();
    const f = c.createBiquadFilter();
    const g = c.createGain();
    const am = c.createOscillator();
    const ag = c.createGain();
    const tr = c.createGain();
    o.type = 'sawtooth';
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(f1, t + d);
    f.type = 'bandpass';
    f.frequency.value = 1500;
    f.Q.value = 1.6;
    am.type = 'square';
    am.frequency.value = 31;
    ag.gain.value = 0.5;
    tr.gain.value = 0.5;
    am.connect(ag).connect(tr.gain);
    this.env(g, t, [
      [0.02, v],
      [d * 0.7, v * 0.8],
      [d, 0.0001]
    ]);
    o.connect(f).connect(tr).connect(g);
    g.connect(this.out);
    g.connect(this.rev);
    for (const q of [o, am]) {
      q.start(t);
      q.stop(t + d + 0.03);
    }
  }

  slam() {
    const c = this.c;
    if (!c) return;
    const t = c.currentTime;
    const o = c.createOscillator();
    const g = c.createGain();
    const n = 64;
    const F = new Float32Array(n);
    o.type = 'sine';
    for (let i = 0; i < n; i++) {
      const u = i / (n - 1);
      F[i] = 38 + 100 * exp(-5.5 * u) + 34 * exp(-3 * u) * sin(u * TAU * 5.5);
    }
    o.frequency.setValueCurveAtTime(F, t, 0.62);
    this.env(g, t, [
      [0.004, 1],
      [0.18, 0.62],
      [0.62, 0.0001]
    ]);
    o.connect(g);
    g.connect(this.out);
    o.start(t);
    o.stop(t + 0.66);

    this.tone(0, 0.2, 'triangle', 210, 60, 0.5);
    this.noise(0.086, 0.32, 'bandpass', 473, 93, 0.72, 0.31, 0.025, 0.46);
    this.noise(0, 0.28, 'lowpass', 900, 120, 0.7, 0.9);
    this.noise(0.01, 0.09, 'bandpass', 1400, 700, 1.2, 0.5);
    this.tone(0.07, 0.26, 'triangle', 150, 265, 0.13, 0.03, 0.2);
  }

  crush() {
    for (let i = 0; i < 6; i++) {
      this.noise(i * 0.018 + Math.random() * 0.012, 0.045, 'bandpass', rr(1700, 4200), 1500, 3, 0.5, 0.002);
    }
    this.noise(0.05, 0.16, 'lowpass', 1400, 260, 2, 0.45);
  }

  claw(k, g) {
    const p = g === 'zilu' ? 1.25 : 1;
    this.noise(0.028, 0.078 / p, 'bandpass', 700 * p, 1680 * p, 0.66, 0.12, 0.008, 0.18);
    this.noise(0, 0.15 / p, 'highpass', (1800 + k * 500) * p, 7500, 0.8, 0.26, 0.02);
    for (let i = 0; i < 3; i++) {
      this.noise(0.03 + i * 0.014, 0.05, 'bandpass', (4200 + i * 700) * p, 3000, 5, 0.13);
    }
  }

  hit() {
    this.noise(0, 0.08, 'bandpass', 2300, 900, 1.6, 0.55);
    this.tone(0, 0.1, 'triangle', 330, 120, 0.35);
  }

  bote() {
    this.noise(0, 0.19, 'bandpass', 620, 2900, 0.9, 0.26, 0.04);
    this.prr(0.02, 0.15, 620, 1020, 0.2);
  }

  agarra() {
    this.tone(0, 0.1, 'sine', 210, 88, 0.42, 0.003, 0.15);
    this.noise(0, 0.06, 'lowpass', 1100, 260, 0.8, 0.42);
    this.bug();
  }

  chute(i) {
    const u = 1 + i * 0.055 + rr(-0.016, 0.016);
    const p = i % 2 ? 1 : -1;
    this.noise(0, 0.055, 'highpass', 2600 * u, 6400, 0.8, 0.2, 0.012, 0.1);
    for (let k = 0; k < 3; k++) {
      this.noise(0.022 + k * 0.011, 0.028, 'bandpass', (3900 + k * 650) * u, 2700, 5.5, 0.2, 0.002, 0.1);
    }
    this.tone(0.034, 0.085, 'sine', (200 + p * 14) * u, 72, 0.46, 0.002, 0.15);
    this.noise(0.034, 0.045, 'lowpass', 900 * u, 240, 0.9, 0.34, 0.002, 0.1);
  }

  ko() {
    this.noise(0, 0.035, 'highpass', 4200, 7600, 0.7, 0.55, 0.001);
    this.tone(0, 0.17, 'square', 190, 52, 0.2, 0.002);
    this.tone(0, 0.34, 'sine', 150, 44, 0.62, 0.003);
    [784, 1175, 1568].forEach((f, i) =>
      this.tone(0.05 + i * 0.045, 0.22, 'triangle', f, f * 1.01, 0.1, 0.004, 0.6)
    );
  }

  quica(v) {
    this.noise(0, 0.05, 'bandpass', rr(1500, 2300), 900, 2.5, 0.3 * v, 0.002);
    this.tone(0, 0.06, 'triangle', 300, 140, 0.18 * v);
  }

  pulo(g) {
    if (g === 'zilu') {
      this.noise(0, 0.1, 'bandpass', 900, 2100, 0.8, 0.09, 0.02);
      this.tone(0, 0.11, 'sine', 400, 720, 0.085, 0.015);
    } else {
      this.noise(0, 0.13, 'bandpass', 420, 1100, 0.8, 0.17, 0.02);
      this.tone(0, 0.15, 'sine', 185, 350, 0.18, 0.02);
    }
  }

  pouso(v, g, s) {
    const heavy = g === 'bilili',
      k = (0.45 + 0.55 * clamp(v)) * (heavy ? 1 : 0.61);
    const soft = s === 'macio' || s === 'areia';
    this.tone(0, heavy ? 0.145 : 0.085, 'sine', heavy ? 118 : 168, heavy ? 47 : 83, k * (soft ? 0.23 : 0.38));
    this._contact(s, g, k * 1.4, 0);
    this._contact(s, g, k * 0.78, heavy ? 0.061 : 0.038);
  }

  step(s, g) {
    this._contact(s, g, (g === 'zilu' ? 0.37 : 0.62) * rr(0.86, 1.08), 0);
  }

  _contact(s, g, k, t) {
    if (!this.c || this.mute) return;
    const pitch = rr(0.94, 1.08) * (g === 'zilu' ? 1.28 : 1);
    if (s === 'macio' || s === 'areia') {
      this.noise(t, 0.063, 'lowpass', 365 * pitch, 145, 0.72, 0.14 * k, 0.009, 0.05);
      this.noise(
        t + 0.006,
        0.052,
        'bandpass',
        (s === 'areia' ? 2310 : 890) * pitch,
        480,
        0.5,
        0.045 * k,
        0.012,
        0.03
      );
    } else if (s === 'madeira') {
      this.tone(t, 0.067, 'triangle', 262 * pitch, 137 * pitch, 0.082 * k, 0.002, 0.18);
      this.noise(t, 0.043, 'lowpass', 746 * pitch, 210, 0.74, 0.15 * k, 0.003, 0.14);
    } else {
      this.noise(t, 0.036, 'lowpass', 1080 * pitch, 255, 0.82, 0.19 * k, 0.002, 0.25);
      this.noise(t + 0.003, 0.024, 'bandpass', 2820 * pitch, 1380, 2.4, 0.06 * k, 0.001, 0.23);
    }
  }

  crunch(t = 0) {
    for (let i = 0; i < 5; i++) {
      this.noise(
        t + i * 0.017 + Math.random() * 0.009,
        0.028 + Math.random() * 0.022,
        'bandpass',
        rr(1300, 3700),
        rr(800, 1500),
        2.6,
        0.49 * (1 - i * 0.12),
        0.002,
        0.12
      );
    }
    this.tone(t, 0.05, 'triangle', rr(170, 230), 95, 0.26, 0.002, 0.1);
  }

  cura(t = 0) {
    [660, 880, 1175].forEach((f, i) => this.tone(t + i * 0.065, 0.24, 'triangle', f, f, 0.18, 0.006, 0.5));
  }

  petisco() {
    for (let i = 0; i < 3; i++) this.crunch(i * 0.15);
    this.cura(0.46);
    this.ron(0.8, 0.5);
  }

  dig() {
    this.noise(0, 0.16, 'bandpass', 900, 2700, 0.8, 0.47, 0.035, 0.17);
    this.noise(0.1, 0.13, 'highpass', 3400, 6200, 0.7, 0.2, 0.02, 0.15);
    for (let i = 0; i < 8; i++) {
      this.noise(
        0.05 + Math.random() * 0.2,
        0.01 + Math.random() * 0.014,
        'bandpass',
        rr(3000, 8400),
        rr(2400, 6000),
        4,
        rr(0.1, 0.34),
        0.001,
        0.08
      );
    }
  }

  zoom() {
    this.noise(0, 0.42, 'bandpass', 420, 3600, 1.1, 0.2, 0.22);
    [440, 554, 659, 880, 1108, 1318].forEach((f, i) => this.tone(i * 0.055, 0.2, 'triangle', f, f * 1.018, 0.15));
    this.tone(0.36, 0.5, 'triangle', 1760, 1760, 0.1, 0.004, 0.7);
  }

  hurt(g) {
    const p = g === 'zilu' ? 1.35 : 1;
    this.tone(0, 0.26, 'sawtooth', 820 * p, 390 * p, 0.17, 0.01);
    this.noise(0, 0.12, 'bandpass', 1500, 700, 1, 0.3);
  }

  bug() {
    for (let i = 0; i < 4; i++) this.tone(i * 0.035, 0.03, 'square', rr(2600, 3600), 2000, 0.055);
  }

  warnWings(distance) {
    const k = clamp(1 - distance / 5);
    this.noise(0, 0.11, 'bandpass', 1130, 3100, 1.1, 0.23 * k, 0.008);
    this.tone(0.035, 0.13, 'triangle', 342, 582, 0.13 * k, 0.01);
    this.noise(0.135, 0.15, 'bandpass', 1320, 2500, 1, 0.17 * k, 0.009);
  }

  drop(material, weight = 1) {
    const v = 0.25 + weight * 0.75;
    if (material === 'paper') {
      this.noise(0, 0.11, 'bandpass', 2400, 580, 0.45, 0.23 * v, 0.006);
      this.tone(0, 0.08, 'sine', 155, 75, 0.13 * v);
    } else if (material === 'plastic') {
      this.noise(0, 0.045, 'highpass', 2800, 1600, 1, 0.12 * v);
      this.tone(0, 0.074, 'triangle', 720, 318, 0.2 * v);
      this.tone(0.037, 0.04, 'triangle', 560, 290, 0.1 * v);
    } else if (material === 'clink') this.clink(v);
    else this.thud(v);
  }

  clink(v = 1) {
    for (const f of [2100, 3170, 4630]) {
      this.tone(rr(0, 0.01), 0.32, 'sine', f * rr(0.96, 1.04), f * 0.99, 0.1 * v, 0.001, 0.6);
    }
  }

  thud(v = 1) {
    this.noise(0, 0.08, 'lowpass', 500, 180, 0.8, 0.6 * v);
  }

  purr(on) {
    const c = this.c;
    if (!c) return;
    if (!on) {
      this.pg?.gain.cancelScheduledValues(c.currentTime);
      this.pg?.gain.setTargetAtTime(0, c.currentTime, 0.2);
      return;
    }
    if (!this.pg) {
      const s = c.createBufferSource();
      s.buffer = this.nb;
      s.loop = true;
      const f = c.createBiquadFilter();
      f.type = 'lowpass';
      f.frequency.value = 260;
      f.Q.value = 1.5;
      const am = c.createGain();
      am.gain.value = 0.5;
      const o = c.createOscillator();
      o.type = 'sawtooth';
      o.frequency.value = 26;
      const og = c.createGain();
      og.gain.value = 0.5;
      o.connect(og).connect(am.gain);
      const br = c.createOscillator();
      const bg = c.createGain();
      br.frequency.value = 0.42;
      bg.gain.value = 0.25;
      this.pg = c.createGain();
      this.pg.gain.value = 0;
      br.connect(bg).connect(am.gain);
      s.connect(f).connect(am).connect(this.pg).connect(this.out);
      s.start();
      o.start();
      br.start();
    }
    this.pg.gain.cancelScheduledValues(c.currentTime);
    this.pg.gain.setTargetAtTime(1.3, c.currentTime, 0.4);
  }

  ron(d, t = 0) {
    const c = this.c;
    if (!c) return;
    if (!this.pg) {
      this.purr(true);
      this.pg.gain.cancelScheduledValues(c.currentTime);
    }
    const g = this.pg.gain;
    const a = c.currentTime + t;
    g.cancelScheduledValues(a);
    g.setTargetAtTime(1.15, a, 0.09);
    g.setTargetAtTime(0, a + d, 0.16);
  }

  pluck(t, f, v) {
    const c = this.c;
    if (!c) return;
    const sr = c.sampleRate;
    const n = floor(sr * 1.1);
    const b = c.createBuffer(1, n, sr);
    const d = b.getChannelData(0);
    const p = max(2, Math.round(sr / f));
    for (let i = 0; i < n; i++) {
      d[i] = i < p ? Math.random() * 2 - 1 : (d[i - p] + d[i - p + 1]) * 0.4975;
    }
    const s = c.createBufferSource();
    const g = c.createGain();
    s.buffer = b;
    g.gain.value = v;
    s.connect(g);
    g.connect(this.out);
    g.connect(this.rev);
    s.start(c.currentTime + t);
  }

  troca(g) {
    this.noise(0, 0.22, 'bandpass', 500, 2400, 0.8, 0.1, 0.09);
    if (g === 'zilu') {
      this.pluck(0, 587, 0.22);
      this.pluck(0.08, 880, 0.2);
      this.prr(0.1, 0.17, 640, 980, 0.17);
      setTimeout(() => this.meow('zilu', 1.02, 0.62, 0.62), 230);
    } else {
      this.pluck(0, 196, 0.34);
      this.pluck(0.08, 294, 0.26);
      setTimeout(() => this.meow('bilili', 1, 0.6, 0.62), 150);
    }
  }

  comeca() {
    [
      [0, 392],
      [0.07, 494],
      [0.14, 587]
    ].forEach(([t, f]) => this.pluck(t, f, 0.24));
  }

  win() {
    const N = [
      [0, 392],
      [0.17, 392],
      [0.34, 494],
      [0.51, 587],
      [0.68, 784],
      [1.0, 659],
      [1.17, 587],
      [1.34, 784],
      [1.68, 988],
      [2.02, 784]
    ];
    for (const [t, f] of N) {
      this.pluck(t, f, 0.34);
      this.pluck(t + 0.012, f * 1.26, 0.22);
      this.pluck(t + 0.004, f * 2, 0.1);
    }
    for (const [t, f] of [
      [0, 98],
      [0.34, 147],
      [0.68, 98],
      [1.0, 131],
      [1.34, 147],
      [1.68, 98],
      [2.02, 196]
    ]) {
      this.pluck(t, f, 0.42);
    }
    for (let i = 0; i < 13; i++) {
      this.noise(i * 0.17, 0.05, 'highpass', 6000, 8000, 0.7, i % 2 ? 0.05 : 0.09, 0.002);
    }
  }

  lose() {
    [
      [0, 392],
      [0.28, 349],
      [0.56, 311],
      [0.9, 247]
    ].forEach(([t, f]) => this.pluck(t, f, 0.35));
  }

  scurry(v, pan, wings = 0, wingPan = 0) {
    if (!this.c || !this.sg) return;
    const time = this.c.currentTime;
    if (v !== this.lastScurry) this.sg.gain.setTargetAtTime((this.lastScurry = v), time, 0.065);
    if (wings !== this.lastWings) this.wg.gain.setTargetAtTime((this.lastWings = wings) * 0.19, time, 0.042);
    if (this.sp.pan && pan !== this.lastPan)
      this.sp.pan.setTargetAtTime((this.lastPan = clamp(pan, -1, 1)), time, 0.055);
    if (this.wp.pan && wingPan !== this.lastWingPan)
      this.wp.pan.setTargetAtTime((this.lastWingPan = clamp(wingPan, -1, 1)), time, 0.055);
  }
}

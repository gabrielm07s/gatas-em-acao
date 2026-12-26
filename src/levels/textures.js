import * as THREE from 'three';
import { PI, TAU, lerp, ss, setSeed, R, rr, pick, sin, cos, floor } from '../core/math.js';
import { gallery, vegetation } from './paintings.js';
import { makeSurfaceMaps } from './surfaceMaps.js';
const gray = (v, a = 1) => `rgba(${v | 0},${v | 0},${v | 0},${a})`;

function tex(w, h, draw, { srgb = true, rep = 1 } = {}) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.setScalar(rep);
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function speckle(g, w, h, n, lo, hi, a, s = 2) {
  for (let i = 0; i < n; i++) {
    g.fillStyle = gray(rr(lo, hi), a);
    g.fillRect(R() * w, R() * h, rr(0.5, s), rr(0.5, s));
  }
}

function createNoiseTex() {
  const n = 256;
  const d = new Uint8Array(n * n * 4);
  for (let c = 0; c < 4; c++) {
    const L = [16, 32, 64].map((s) => ({ s, g: Float32Array.from({ length: s * s }, R) }));
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        let v = 0;
        L.forEach(({ s, g }, k) => {
          const X = (x / n) * s;
          const Y = (y / n) * s;
          const i = floor(X);
          const j = floor(Y);
          const f = ss(0, 1, X - i);
          const h = ss(0, 1, Y - j);
          const q = (a, b) => g[(a % s) + (b % s) * s];
          v += [0.5, 0.3, 0.2][k] * lerp(lerp(q(i, j), q(i + 1, j), f), lerp(q(i, j + 1), q(i + 1, j + 1), f), h);
        });
        d[(x + y * n) * 4 + c] = v * 255;
      }
    }
  }
  const t = new THREE.DataTexture(d, n, n);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

export function makeTextures(G) {
  const TX = {};
  setSeed(31);
  G.uN.value = createNoiseTex();

  const wood = (base, amp) => (g, w, h) => {
    g.fillStyle = gray(base);
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 420; i++) {
      const y = R() * h;
      const a = rr(0.04, 0.2);
      const p = R() * TAU;
      const k = rr(1, 7);
      g.strokeStyle = gray(base + rr(-amp, amp * 0.6), a);
      g.lineWidth = rr(0.5, 3.2);
      for (const o of [-h, 0, h]) {
        g.beginPath();
        for (let x = 0; x <= w; x += 16) {
          g.lineTo(x, y + o + sin((x / w) * TAU + p) * k + sin((x / w) * TAU * 2 + p * 3) * k * 0.4);
        }
        g.stroke();
      }
    }
    for (let i = 0; i < 3; i++) {
      const x = rr(0.2, 0.8) * w;
      const y = rr(0.2, 0.8) * h;
      for (let r = 11; r > 1; r -= 2) {
        g.strokeStyle = gray(base - amp * (1.4 - r / 12), 0.3);
        g.lineWidth = 1.4;
        g.beginPath();
        g.ellipse(x, y, r * 2.4, r * 0.8, 0, 0, TAU);
        g.stroke();
      }
    }
    speckle(g, w, h, 2500, base - amp * 1.4, base, 0.18, 3);
  };
  setSeed(11);
  TX.wood = tex(512, 512, wood(222, 70));
  setSeed(3);
  TX.weave = tex(
    256,
    256,
    (g, w) => {
      const n = 32;
      const s = w / n;
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) {
          const v = (i + j) % 2;
          const b = rr(150, 190);
          const gr = v
            ? g.createLinearGradient(i * s, 0, i * s + s, 0)
            : g.createLinearGradient(0, j * s, 0, j * s + s);
          gr.addColorStop(0, gray(b - 90));
          gr.addColorStop(0.5, gray(b + 55));
          gr.addColorStop(1, gray(b - 90));
          g.fillStyle = gr;
          g.fillRect(i * s, j * s, s + 1, s + 1);
        }
      }
    },
    { srgb: false, rep: 7 }
  );

  setSeed(5);
  TX.granite = tex(512, 512, (g, w, h) => {
    g.fillStyle = '#8f8a86';
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 9000; i++) {
      g.fillStyle = pick(['#2c2a2b', '#5b5552', '#c9c2bb', '#eee6dc', '#7a625a', '#a89d95']);
      g.globalAlpha = rr(0.3, 0.9);
      g.beginPath();
      g.arc(R() * w, R() * h, rr(0.6, 3.4), 0, TAU);
      g.fill();
    }
    g.globalAlpha = 1;
  });

  TX.rug = tex(512, 512, (g, w, h) => {
    g.fillStyle = '#b14a3c';
    g.fillRect(0, 0, w, h);
    const fr = (m, c, l) => {
      g.strokeStyle = c;
      g.lineWidth = l;
      g.strokeRect(m, m, w - 2 * m, h - 2 * m);
    };
    fr(14, '#ead9b8', 14);
    fr(40, '#3a4c63', 20);
    fr(62, '#ead9b8', 5);
    for (let i = 0; i < 5; i++) {
      for (let j = 0; j < 5; j++) {
        const x = 110 + i * 73;
        const y = 110 + j * 73;
        g.save();
        g.translate(x, y);
        g.rotate(PI / 4);
        g.fillStyle = (i + j) % 2 ? '#ead9b8' : '#d99a4a';
        g.fillRect(-20, -20, 40, 40);
        g.fillStyle = (i + j) % 2 ? '#3a4c63' : '#8a3329';
        g.fillRect(-11, -11, 22, 22);
        g.restore();
      }
    }
    speckle(g, w, h, 26000, 0, 255, 0.1, 2);
  });

  setSeed(21);
  TX.view = tex(2048, 512, (g, w, h) => {
    const s = g.createLinearGradient(0, 0, 0, h * 0.62);
    s.addColorStop(0, '#6fa7d6');
    s.addColorStop(0.6, '#c9dbe0');
    s.addColorStop(1, '#ffe3b5');
    g.fillStyle = s;
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) {
      const x = R() * w;
      const y = rr(0.08, 0.4) * h;
      for (let k = 0; k < 14; k++) {
        g.fillStyle = 'rgba(255,246,232,.13)';
        g.beginPath();
        g.ellipse(x + rr(-80, 80), y + rr(-9, 9), rr(25, 70), rr(7, 16), 0, 0, TAU);
        g.fill();
      }
    }
    [
      ['#9db3b4', 0.5, 26],
      ['#7d9a86', 0.55, 22],
      ['#5f8560', 0.6, 18]
    ].forEach(([c, y, a], q) => {
      g.fillStyle = c;
      g.beginPath();
      g.moveTo(0, h);
      for (let x = 0; x <= w; x += 8) {
        g.lineTo(
          x,
          h * y + sin((x / w) * TAU * (3 + q) + q) * a + sin((x / w) * TAU * (7 + q * 2) + q * 2) * a * 0.4
        );
      }
      g.lineTo(w, h);
      g.fill();
    });
    for (let i = 0; i < 58; i++) {
      const x = (i / 58) * w + rr(-10, 10);
      const y = h * rr(0.66, 0.8);
      const b = rr(46, 84);
      const t = rr(24, 46);
      g.fillStyle = pick(['#efe5d2', '#e6d3b0', '#dfe5e2', '#f0d9c8', '#cfdcdc']);
      g.fillRect(x - b / 2, y, b, h);
      g.fillStyle = pick(['#a9563a', '#b8643f', '#94482f']);
      g.beginPath();
      g.moveTo(x - b * 0.62, y + 3);
      g.lineTo(x - b * 0.4, y - t * 0.5);
      g.lineTo(x + b * 0.4, y - t * 0.5);
      g.lineTo(x + b * 0.62, y + 3);
      g.fill();
      g.fillStyle = '#5d4a3d';
      g.fillRect(x - b * 0.25, y + 14, 11, 15);
      g.fillRect(x + b * 0.12, y + 14, 11, 15);
      if (R() < 0.6) {
        g.fillStyle = pick(['#5d8457', '#3f6640', '#658a4c']);
        for (let k = 0; k < 9; k++) {
          g.beginPath();
          g.arc(x + b * 0.7 + rr(-15, 15), y + rr(-20, 16), rr(8, 16), 0, TAU);
          g.fill();
        }
      }
    }
    vegetation(g, w, h);
    const nev = g.createLinearGradient(0, h * 0.35, 0, h);
    nev.addColorStop(0, 'rgba(255,236,205,.19)');
    nev.addColorStop(1, 'rgba(255,240,220,.12)');
    g.fillStyle = nev;
    g.fillRect(0, h * 0.35, w, h);
  });

  TX.pic = tex(2048, 256, (g, w, h) => {
    g.fillStyle = '#f3b9a4';
    g.fillRect(0, 0, 256, h);
    g.fillStyle = '#1b181d';
    g.beginPath();
    g.moveTo(52, 110);
    g.lineTo(62, 30);
    g.lineTo(108, 66);
    g.lineTo(150, 66);
    g.lineTo(194, 30);
    g.lineTo(204, 110);
    g.bezierCurveTo(220, 250, 36, 250, 52, 110);
    g.fill();
    g.fillStyle = '#fff4e6';
    g.beginPath();
    g.moveTo(128, 80);
    g.bezierCurveTo(134, 130, 180, 140, 176, 180);
    g.bezierCurveTo(160, 232, 96, 232, 80, 180);
    g.bezierCurveTo(76, 140, 122, 130, 128, 80);
    g.fill();
    for (const x of [92, 164]) {
      g.fillStyle = '#cbdc4a';
      g.beginPath();
      g.ellipse(x, 118, 19, 17, 0, 0, TAU);
      g.fill();
      g.fillStyle = '#17141a';
      g.beginPath();
      g.ellipse(x, 118, 5, 15, 0, 0, TAU);
      g.fill();
    }
    g.fillStyle = '#f4738f';
    g.beginPath();
    g.moveTo(116, 148);
    g.lineTo(140, 148);
    g.lineTo(128, 162);
    g.fill();
    g.fillStyle = '#f6d9a0';
    g.fillRect(256, 0, 256, h);
    g.fillStyle = '#e8774d';
    g.beginPath();
    g.arc(430, 86, 30, 0, TAU);
    g.fill();
    ['#8fae9f', '#5f8a70', '#3e6550'].forEach((c, i) => {
      g.fillStyle = c;
      g.beginPath();
      g.moveTo(256, h);
      for (let x = 256; x <= 512; x += 4) g.lineTo(x, 130 + i * 34 + sin(x * 0.021 + i * 2) * (26 - i * 5));
      g.lineTo(512, h);
      g.fill();
    });
    gallery(g);
  });

  setSeed(9);
  TX.flor = tex(
    512,
    512,
    (g, w, h) => {
      g.fillStyle = '#eeb0bd';
      g.fillRect(0, 0, w, h);
      const cor = ['#d02a5e', '#dd4f7f', '#7d46b8', '#9b70d2', '#b7a9cc'];
      const cora = (s) => {
        g.moveTo(0, s * 0.95);
        g.bezierCurveTo(-s * 1.6, -s * 0.05, -s * 0.8, -s * 1.15, 0, -s * 0.38);
        g.bezierCurveTo(s * 0.8, -s * 1.15, s * 1.6, -s * 0.05, 0, s * 0.95);
      };
      for (let i = 0; i < 6; i++) {
        for (let j = 0; j < 6; j++) {
          const x = ((i + 0.5 + (j % 2) * 0.5) * w) / 6 + rr(-9, 9);
          const y = ((j + 0.5) * h) / 6 + rr(-9, 9);
          const r = rr(-0.5, 0.5);
          const flor = (i + j * 2) % 3 === 0;
          const s = flor ? rr(9, 13) : rr(19, 31);
          const c = pick(cor);
          for (const ox of [-w, 0, w]) {
            for (const oy of [-h, 0, h]) {
              g.save();
              g.translate(x + ox, y + oy);
              g.rotate(r);
              g.fillStyle = c;
              g.beginPath();
              if (flor) {
                for (let k = 0; k < 5; k++) {
                  const a = (k / 5) * TAU;
                  g.moveTo(cos(a) * s + s * 0.72, sin(a) * s);
                  g.arc(cos(a) * s, sin(a) * s, s * 0.72, 0, TAU);
                }
                g.fill();
                g.fillStyle = '#f6d7dd';
                g.beginPath();
                g.arc(0, 0, s * 0.42, 0, TAU);
              } else {
                cora(s);
              }
              g.fill();
              g.restore();
            }
          }
        }
      }
      speckle(g, w, h, 9000, 150, 255, 0.16, 3);
    },
    { rep: 2.1 }
  );

  TX.tv = tex(512, 288, (g, w, h) => {
    const s = g.createLinearGradient(0, 0, 0, h);
    s.addColorStop(0, '#49b6c4');
    s.addColorStop(1, '#0d3f63');
    g.fillStyle = s;
    g.fillRect(0, 0, w, h);
    g.fillStyle = '#d9b56b';
    g.fillRect(0, h - 34, w, 34);
    for (let i = 0; i < 9; i++) {
      g.fillStyle = '#2f7d55';
      g.beginPath();
      g.ellipse(30 + i * 58, h - 50, 6, rr(24, 52), rr(-0.2, 0.2), 0, TAU);
      g.fill();
    }
    for (const [x, y, c, r] of [
      [120, 90, '#ff9a3d', 28],
      [330, 140, '#f4738f', 34],
      [230, 200, '#ffe36e', 20],
      [420, 70, '#ffb45c', 18]
    ]) {
      g.fillStyle = c;
      g.beginPath();
      g.ellipse(x, y, r, r * 0.62, 0, 0, TAU);
      g.fill();
      g.beginPath();
      g.moveTo(x - r * 0.8, y);
      g.lineTo(x - r * 1.6, y - r * 0.6);
      g.lineTo(x - r * 1.6, y + r * 0.6);
      g.fill();
      g.fillStyle = '#17141a';
      g.beginPath();
      g.arc(x + r * 0.5, y - 3, 3, 0, TAU);
      g.fill();
    }
  });

  TX.pbr = makeSurfaceMaps(TX);
  delete TX.wood;
  delete TX.granite;
  delete TX.weave;
  return TX;
}

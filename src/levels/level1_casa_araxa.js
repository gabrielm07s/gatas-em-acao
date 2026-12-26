import * as THREE from 'three';
import {
  PI,
  R,
  TAU,
  V,
  abs,
  atan2,
  ceil,
  clamp,
  cos,
  exp,
  floor,
  hypot,
  lerp,
  max,
  min,
  pick,
  rr,
  setSeed,
  sin,
  ss
} from '../core/math.js';
import { GRAVITY } from '../core/physics.js';
import { SUN_DIR, patchMaterial } from '../shaders/materialPatch.js';
import { createSunShafts } from '../shaders/sunShaftShader.js';
import { TILE_GLSL, NWIN, createTileMaterial, createWindowUniforms } from '../shaders/tileShader.js';

export const LEVEL1_META = {
  id: 'level1_casa_araxa',
  nome: 'Fase 1 — Casa de Dois Andares (Araxá)',
  subtitulo: 'Sobrado da Área 2 de Araxá',
  floor2Y: 2.9,
  bounds: { w: 12, d: 7, top: 5.6 }
};

const W = 12;
const D = 7;
const F2 = 2.9;
const TOP = 5.6;
const TH = 0.14;
const STAIR = { x0: 1.6, run: 0.27, rise: F2 / 16, n: 15, z1: 1.15 };

const MAD = 0x6b3f22;
const MAD2 = 0x8a5a34;
const ESC = 0x3a2114;
const CLARO = 0xb98452;

const gray = (v, a = 1) => `rgba(${v | 0},${v | 0},${v | 0},${a})`;
const col3 = (h) => new THREE.Color(h);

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

function makeTextures(G) {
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
  setSeed(11);
  TX.woodB = tex(512, 512, wood(170, 120), { srgb: false });

  setSeed(3);
  TX.weave = tex(
    256,
    256,
    (g, w, h) => {
      const n = 32;
      const s = w / n;
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) {
          const v = (i + j) % 2;
          const b = rr(150, 190);
          const gr = v ? g.createLinearGradient(i * s, 0, i * s + s, 0) : g.createLinearGradient(0, j * s, 0, j * s + s);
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
        g.lineTo(x, h * y + sin((x / w) * TAU * (3 + q) + q) * a + sin((x / w) * TAU * (7 + q * 2) + q * 2) * a * 0.4);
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
    const nev = g.createLinearGradient(0, h * 0.35, 0, h);
    nev.addColorStop(0, 'rgba(255,236,205,.42)');
    nev.addColorStop(1, 'rgba(255,240,220,.30)');
    g.fillStyle = nev;
    g.fillRect(0, h * 0.35, w, h);
  });

  TX.pic = tex(512, 256, (g, w, h) => {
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

  return TX;
}

function rbox(w, h, d, r = 0.012, s = 1) {
  r = min(r, w / 2, h / 2, d / 2);
  const n = s * 2 + 1;
  const g = new THREE.BoxGeometry(1, 1, 1, n, n, n);
  const p = g.attributes.position;
  const N = g.attributes.normal;
  const u = g.attributes.uv;
  const hs = 0.5 / n;
  const v = V();
  const bx = w / 2 - r;
  const by = h / 2 - r;
  const bz = d / 2 - r;
  const alto = h > w && h > d;
  for (let i = 0; i < p.count; i++) {
    const f = [N.getX(i), N.getY(i), N.getZ(i)];
    const sx = Math.sign(p.getX(i));
    const sy = Math.sign(p.getY(i));
    const sz = Math.sign(p.getZ(i));
    v.set(p.getX(i) - sx * hs, p.getY(i) - sy * hs, p.getZ(i) - sz * hs).normalize();
    const X = bx * sx + v.x * r;
    const Y = by * sy + v.y * r;
    const Z = bz * sz + v.z * r;
    p.setXYZ(i, X, Y, Z);
    N.setXYZ(i, v.x, v.y, v.z);
    if (f[1]) u.setXY(i, X, Z);
    else {
      const H_ = f[0] ? Z : X;
      alto ? u.setXY(i, Y, H_) : u.setXY(i, H_, Y);
    }
  }
  return g;
}

function pillow(w, h, d, e = 0.42) {
  const g = new THREE.SphereGeometry(1, 24, 16);
  const p = g.attributes.position;
  const q = (v, ex) => Math.sign(v) * abs(v) ** ex;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const X = q(x, e);
    const Z = q(z, e);
    p.setXYZ(i, (X * w) / 2, (y * h) / 2 * (1 - 0.25 * X * X * Z * Z) + 0.02 * h * sin(X * 7 + Z * 5), (Z * d) / 2);
  }
  g.computeVertexNormals();
  const u = g.attributes.uv;
  for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i), p.getZ(i));
  return g;
}

const lathe = (pts, n = 24) => new THREE.LatheGeometry(pts.map((p) => new THREE.Vector2(p[0], p[1])), n);
const cyl = (r0, r1, h, n = 14) => {
  const g = new THREE.CylinderGeometry(r1, r0, h, n);
  g.translate(0, h / 2, 0);
  return g;
};
const tube = (pts, r, n = 20, s = 8) =>
  new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => V(...p))), n, r, s);

function merge(list) {
  let nv = 0;
  let ni = 0;
  for (const o of list) {
    nv += o.geo.attributes.position.count;
    ni += o.geo.index ? o.geo.index.count : o.geo.attributes.position.count;
  }
  const P = new Float32Array(nv * 3);
  const N = new Float32Array(nv * 3);
  const U = new Float32Array(nv * 2);
  const C = new Float32Array(nv * 3);
  const I = new Uint32Array(ni);
  let v = 0;
  let q = 0;
  const a = V();
  const nm = new THREE.Matrix3();
  const c = new THREE.Color();
  for (const { geo, m, col } of list) {
    const p = geo.attributes.position;
    const n = geo.attributes.normal;
    const u = geo.attributes.uv;
    nm.getNormalMatrix(m);
    c.set(col ?? 0xffffff);
    for (let i = 0; i < p.count; i++) {
      a.fromBufferAttribute(p, i).applyMatrix4(m).toArray(P, (v + i) * 3);
      a.fromBufferAttribute(n, i).applyMatrix3(nm).normalize().toArray(N, (v + i) * 3);
      if (u) {
        U[(v + i) * 2] = u.getX(i);
        U[(v + i) * 2 + 1] = u.getY(i);
      }
      C[(v + i) * 3] = c.r;
      C[(v + i) * 3 + 1] = c.g;
      C[(v + i) * 3 + 2] = c.b;
    }
    if (geo.index) {
      for (let i = 0; i < geo.index.count; i++) I[q++] = v + geo.index.getX(i);
    } else {
      for (let i = 0; i < p.count; i++) I[q++] = v + i;
    }
    v += p.count;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(U, 2));
  g.setAttribute('color', new THREE.BufferAttribute(C, 3));
  g.setIndex(new THREE.BufferAttribute(I, 1));
  return g;
}

function makeMaterials(G, TX, winU) {
  const mats = {};
  const S = (n, p, o = {}) => (mats[n] = patchMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, ...p }), G, o));
  const F = (n, p, o = {}) =>
    (mats[n] = patchMaterial(new THREE.MeshLambertMaterial({ vertexColors: true, ...p }), G, { key: n, ...o }));

  S('paint', { roughness: 0.62, envMapIntensity: 0.5 });
  S('gloss', { roughness: 0.16, envMapIntensity: 1 });
  S('metal', { roughness: 0.28, metalness: 1, envMapIntensity: 1.6 });
  S('mirror', { roughness: 0.03, metalness: 1, envMapIntensity: 2 });
  S('wood', { roughness: 0.5, map: TX.wood, bumpMap: TX.woodB, bumpScale: 0.6, envMapIntensity: 0.6 });
  F('fabric', { bumpMap: TX.weave, bumpScale: 1.6 }, {
    fEnd: 'float rm=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);outgoingLight+=diffuseColor.rgb*rm*.35*(gi.r+gi.g);'
  });

  for (const [n, sulco] of [
    ['plush', ''],
    ['manta', 'diffuseColor.rgb*=.34+.74*pow(abs(sin((vWP.x-2.82)*92.4)),.7);']
  ]) {
    F(n, {}, {
      fPars: 'float pl_;',
      fColor: 'pl_=vn(vWP*330.)*.6+vn(vWP*150.)*.4;diffuseColor.rgb*=.55+.8*pl_;' + sulco,
      fNormal: 'normal=normalize(normal+(vec3(vn(vWP*210.),vn(vWP*210.+9.),vn(vWP*210.+17.))-.5)*.9);',
      fEnd: 'float rm=pow(1.-saturate(dot(normal,normalize(vViewPosition))),2.);outgoingLight+=diffuseColor.rgb*rm*.8*(gi.r+gi.g);'
    });
  }

  S('leather', { roughness: 0.42, envMapIntensity: 0.7 }, {
    fNormal: 'normal=normalize(normal+(vec3(vn(vWP*260.),vn(vWP*260.+9.),vn(vWP*260.+17.))-.5)*.22);'
  });
  S('granite', { roughness: 0.18, map: TX.granite, envMapIntensity: 1 });
  F('mantaF', { map: TX.flor }, {
    fPars: 'float pl_;',
    fColor: 'pl_=vn(vWP*330.)*.6+vn(vWP*150.)*.4;diffuseColor.rgb*=.62+.72*pl_;',
    fNormal: 'normal=normalize(normal+(vec3(vn(vWP*210.),vn(vWP*210.+9.),vn(vWP*210.+17.))-.5)*1.1);',
    fEnd: 'float rm=pow(1.-saturate(dot(normal,normalize(vViewPosition))),2.);outgoingLight+=diffuseColor.rgb*rm*.8*(gi.r+gi.g);'
  });

  F('mureta', {}, {
    fPars: `float ra_,tp_;vec2 mp_;
      float racha(vec2 p){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y),o=h33(vec3(i+g,3.)).xy,d=g+o*.86-f;float l=dot(d,d);if(l<a){b=a;a=l;}else if(l<b)b=l;}return sqrt(b)-sqrt(a);}`,
    fColor: /* glsl */ `
      vec3 gm=abs(normalize(cross(dFdx(vWP),dFdy(vWP))));
      tp_=step(.6,gm.y);
      mp_=tp_>.5?vWP.xz:gm.x>.6?vWP.zy:vWP.xy;
      vec4 n1=texture(uN,mp_*.34),n2=texture(uN,mp_*1.5+.3),n3=texture(uN,mp_*7.);
      ra_=smoothstep(.055,.010,racha(mp_*4.6+(n1.rg-.5)*1.5+(n2.rg-.5)*.95+(n3.rg-.5)*.34))*smoothstep(.36,.50,n1.b*.5+n2.b*.5);
      float des=smoothstep(.535,.575,n1.r*.34+n2.g*.40+n3.r*.26);
      vec3 cal=vec3(.70,.685,.64)*(.80+.34*n3.g),cim=mix(vec3(.34,.33,.30),vec3(.40,.34,.24),n2.r)*(.65+.7*n3.b);
      float esc_=(1.-tp_)*smoothstep(.40,.62,texture(uN,vec2(mp_.x*1.5,mp_.y*.10)).r)*smoothstep(-.1,.75,vWP.y+(n2.g-.5)*.5);
      diffuseColor.rgb=mix(cal,cim,des*.85);diffuseColor.rgb*=1.-.62*esc_;diffuseColor.rgb*=1.-.72*ra_;`,
    fNormal:
      'vec2 mb=(texture(uN,mp_*4.5).ba-.5)*.7;normal=normalize(normal+(viewMatrix*vec4(tp_>.5?vec3(mb.x,0.,mb.y):vec3(mb.x*.5,mb.y,mb.x*.5),0.)).xyz*.6);'
  });

  F('rug', { map: TX.rug, bumpMap: TX.weave, bumpScale: 3 });
  S('pic', { roughness: 0.4, map: TX.pic, envMapIntensity: 0.4 });
  F('leaf', { side: THREE.DoubleSide }, { fEnd: 'outgoingLight+=diffuseColor.rgb*gi.r*.25;' });
  F('sand', {}, {
    fColor: 'float sg=h13(floor(vWP*260.));diffuseColor.rgb*=.62+.6*sg*sg+.12*vn(vWP*60.);',
    fNormal: 'normal=normalize(normal+(h33(floor(vWP*260.))-.5)*1.1);'
  });
  F('glow', {}, { fEnd: 'outgoingLight=diffuseColor.rgb*2.4;' });
  mats.tv = new THREE.MeshBasicMaterial({ map: TX.tv, color: new THREE.Color(1.1, 1.1, 1.1) });

  mats.wall = patchMaterial(
    new THREE.MeshLambertMaterial({ shadowSide: THREE.FrontSide }),
    G,
    {
      fPars: TILE_GLSL + 'float az_;vec3 gW_;vec2 wp2_;',
      fColor: /* glsl */ `
        gW_=normalize(cross(dFdx(vWP),dFdy(vWP)));
        if(dot(gW_,cameraPosition-vWP)<0.)gW_=-gW_;
        vec3 rp=vWP+gW_*.12;
        vec3 c_=vec3(.80,.77,.71);
        if(rp.y<2.8){if(rp.x>6.6)c_=vec3(.83,.74,.55);}
        else if(rp.z>2.4){if(rp.x<4.6)c_=vec3(.80,.66,.58);else if(rp.x>7.3)c_=vec3(.55,.67,.66);else c_=vec3(.82,.84,.84);}
        if(abs(gW_.y)>.6)c_=vec3(.85,.84,.80);
        wp2_=abs(gW_.y)>.6?vWP.xz:abs(gW_.x)>.6?vWP.zy:vWP.xy;
        c_*=.93+.11*texture(uN,wp2_*.13).r+.05*texture(uN,wp2_*2.3).g;
        az_=0.;
        bool ban=rp.y>2.9&&rp.y<4.7&&rp.z>2.4&&rp.x>4.6&&rp.x<7.3;
        bool coz=rp.y>.88&&rp.y<1.5&&rp.x>7.5&&rp.z<3.4&&(rp.z<.4||rp.x>11.6);
        if(abs(gW_.y)<.5&&(ban||coz)){
          az_=1.;
          vec2 tp=abs(gW_.x)>.6?vWP.zy:vWP.xy;
          c_=ban?tile(tp,vec2(.2),.0016,vec3(.72,.83,.84),vec3(.80,.89,.89),vec3(.62)):tile(tp,vec2(.15),.0014,vec3(.86,.84,.77),vec3(.93,.91,.86),vec3(.62));
          if(ban&&vWP.y>4.5)c_=mix(c_,vec3(.10,.24,.36),tG_*step(.5,fract((vWP.x+vWP.z)*5.)));
        }
        diffuseColor.rgb=c_;`,
      fEnd:
        'if(az_>.5){float nv=saturate(dot(normal,normalize(vViewPosition)));outgoingLight+=vec3(1.,1.02,1.05)*tG_*(.03+.45*pow(1.-nv,4.))*(gi.r*2.4+gi.g*.6);}',
      key: 'wall',
      fNormal:
        'vec2 rb=(texture(uN,wp2_*1.9).ba-.5)*(az_>.5?.012:.075);vec3 rn=abs(gW_.y)>.6?vec3(rb.x,0.,rb.y):abs(gW_.x)>.6?vec3(0.,rb.y,rb.x):vec3(rb,0.);normal=normalize(normal+(viewMatrix*vec4(rn,0.)).xyz);'
    }
  );

  mats.t_sala = createTileMaterial(G, winU, 0xa28068, 0xc2a28a, 0x6d5d52, 0.45, 0.45, 0.0022, 0.3);
  mats.t_coz = createTileMaterial(G, winU, 0xb9a284, 0xd6c3a4, 0x8a7b69, 0.4, 0.4, 0.002, 0.24);
  mats.t_ban = createTileMaterial(G, winU, 0x9fb0b2, 0xc4d0d0, 0x7e8686, 0.2, 0.2, 0.0018, 0.22);
  mats.t_quarto = createTileMaterial(G, winU, 0xa88972, 0xc8aa93, 0x766459, 0.45, 0.45, 0.002, 0.34);
  mats.t_deg = createTileMaterial(G, winU, 0xa57a52, 0xc49a70, 0x4f4034, 0.55, 0.182, 0.0016, 0.32);

  S('friso', { roughness: 0.5, envMapIntensity: 0.4 }, {
    fNormal: 'normal=normalize(normal+(viewMatrix*vec4(vec3(sin(vWP.x*1500.)*.35,0.,0.),0.)).xyz);'
  });
  mats.glass = new THREE.MeshStandardMaterial({
    color: 0xcfe6ea,
    transparent: true,
    opacity: 0.06,
    roughness: 0.06,
    envMapIntensity: 0.45,
    depthWrite: false
  });
  mats.cortina = patchMaterial(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }), G, {
    key: 'cort',
    fEnd: 'outgoingLight+=diffuseColor.rgb*gi.r*.55;'
  });

  return mats;
}

function bakeLightVolume(G, cols, struct, lamps) {
  const o = G.uVMin.value;
  const c = 0.15;
  const nx = 84;
  const ny = 42;
  const nz = 51;
  const N = nx * ny * nz;
  const S = new Uint8Array(N);
  const id = (i, j, k) => i + nx * (j + ny * k);
  const h = c * 0.49;

  for (const s of struct) {
    const rng = (a, b, m) => [max(0, ceil((a - h - m) / c - 0.5)), floor((b + h - m) / c - 0.5)];
    const [i0, i1] = rng(s.x0, s.x1, o.x);
    const [j0, j1] = rng(s.y0, s.y1, o.y);
    const [k0, k1] = rng(s.z0, s.z1, o.z);
    for (let k = k0; k <= min(k1, nz - 1); k++) {
      for (let j = j0; j <= min(j1, ny - 1); j++) {
        for (let i = i0; i <= min(i1, nx - 1); i++) S[id(i, j, k)] = 1;
      }
    }
  }

  const L = new Float32Array(N);
  const A = new Float32Array(N);
  const Src = new Float32Array(N);
  const P = (i, a) => o[a] + (i + 0.5) * c;
  const outside = (x, y, z) => x < -0.05 || x > W + 0.05 || z < -0.05 || z > D + 0.05 || y > TOP + 0.1;

  for (let k = 0; k < nz; k++) {
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const q = id(i, j, k);
        if (S[q]) continue;
        const x = P(i, 'x');
        const y = P(j, 'y');
        const z = P(k, 'z');
        if (outside(x, y, z)) {
          S[q] = 2;
          L[q] = 1;
          continue;
        }
        let near = false;
        for (const [a, b, e] of [
          [1, 0, 0],
          [-1, 0, 0],
          [0, 1, 0],
          [0, -1, 0],
          [0, 0, 1],
          [0, 0, -1]
        ]) {
          if (S[id(i + a, j + b, k + e)] === 1) near = true;
        }
        if (near) {
          let hit = 0;
          for (let t = 0.1; t < 9; t += 0.1) {
            const X = x - SUN_DIR.x * t;
            const Y = y - SUN_DIR.y * t;
            const Z = z - SUN_DIR.z * t;
            if (outside(X, Y, Z)) {
              hit = 1;
              break;
            }
            if (S[id(floor((X - o.x) / c), floor((Y - o.y) / c), floor((Z - o.z) / c))] === 1) break;
          }
          if (hit) Src[q] = 0.42;
        }
        for (const l of lamps) {
          const d2 = (x - l[0]) ** 2 + (y - l[1]) ** 2 + (z - l[2]) ** 2;
          if (d2 < 0.09) Src[q] += l[3] * 3.2;
        }
      }
    }
  }

  const al = 0.968;
  const om = 1.62;
  for (let it = 0; it < 44; it++) {
    const f = it & 1;
    for (let a = 0; a < nz - 2; a++) {
      for (let b = 0; b < ny - 2; b++) {
        for (let e = 0; e < nx - 2; e++) {
          const k = f ? nz - 2 - a : a + 1;
          const j = f ? ny - 2 - b : b + 1;
          const i = f ? nx - 2 - e : e + 1;
          const q = id(i, j, k);
          if (S[q]) continue;
          let l = 0;
          let w = 0;
          let n = 0;
          for (const p of [q + 1, q - 1, q + nx, q - nx, q + nx * ny, q - nx * ny]) {
            if (S[p] === 1) n++;
            else {
              l += L[p];
              w += A[p];
            }
          }
          const dn = 6.02 - al * n;
          L[q] += om * (l / dn - L[q]);
          A[q] += om * ((w + Src[q]) / dn - A[q]);
        }
      }
    }
  }

  const B = new Uint8Array(N * 2);
  const enc = (v) => 255 * Math.sqrt(clamp(v));
  for (let k = 0; k < nz; k++) {
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++) {
        const q = id(i, j, k);
        let l = L[q];
        let w = A[q];
        if (S[q] === 1) {
          l = w = 0;
          let n = 0;
          for (let a = -1; a < 2; a++) {
            for (let b = -1; b < 2; b++) {
              for (let e = -1; e < 2; e++) {
                const x = i + a;
                const y = j + b;
                const z = k + e;
                if (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz) continue;
                const p = id(x, y, z);
                if (!S[p]) {
                  l += L[p];
                  w += A[p];
                  n++;
                }
              }
            }
          }
          if (n) {
            l /= n;
            w /= n;
          }
        }
        B[q * 2] = enc(l);
        B[q * 2 + 1] = enc(w);
      }
    }
  }

  const T3 = (d, x, y, z, f) => {
    const t = new THREE.Data3DTexture(d, x, y, z);
    t.format = f;
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.unpackAlignment = 1;
    t.needsUpdate = true;
    return t;
  };
  G.uGI.value = T3(B, nx, ny, nz, THREE.RGFormat);

  // Blurred volumetric AO
  const e = 0.075;
  const ax = 168;
  const ay = 84;
  const az = 102;
  const Oc = new Float32Array(ax * ay * az);
  const io = (i, j, k) => i + ax * (j + ay * k);
  for (const s of cols) {
    if (!s.ao) continue;
    const rng = (a, b, m, n) => [max(0, ceil((a - m) / e - 0.5)), min(n - 1, floor((b - m) / e - 0.5))];
    const [i0, i1] = rng(s.x0, s.x1, o.x, ax);
    const [j0, j1] = rng(s.y0, s.y1, o.y, ay);
    const [k0, k1] = rng(s.z0, s.z1, o.z, az);
    for (let k = k0; k <= k1; k++) {
      for (let j = j0; j <= j1; j++) Oc.fill(1, io(i0, j, k), io(i1, j, k) + 1);
    }
  }

  const line = new Float32Array(170);
  const blur = (n, st, starts) => {
    const r = 2;
    for (const s of starts) {
      let w = 0;
      for (let i = 0; i < n; i++) line[i] = Oc[s + i * st];
      for (let i = -r; i <= r; i++) w += line[clamp(i, 0, n - 1)];
      for (let i = 0; i < n; i++) {
        Oc[s + i * st] = w / (2 * r + 1);
        w += line[min(n - 1, i + r + 1)] - line[max(0, i - r)];
      }
    }
  };
  const sx = [];
  const sy = [];
  const sZ = [];
  for (let k = 0; k < az; k++) for (let j = 0; j < ay; j++) sx.push(io(0, j, k));
  for (let k = 0; k < az; k++) for (let i = 0; i < ax; i++) sy.push(io(i, 0, k));
  for (let j = 0; j < ay; j++) for (let i = 0; i < ax; i++) sZ.push(io(i, j, 0));
  for (let i = 0; i < 2; i++) {
    blur(ax, 1, sx);
    blur(ay, ax, sy);
    blur(az, ax * ay, sZ);
  }
  const O8 = new Uint8Array(Oc.length);
  for (let i = 0; i < O8.length; i++) O8[i] = Oc[i] * 255;
  G.uAO.value = T3(O8, ax, ay, az, THREE.RedFormat);
}

export function buildLevel1CasaAraxa(scene, renderer, G, isMobile) {
  const group = new THREE.Group();
  group.name = 'level1_casa_araxa';
  scene.add(group);

  const TX = makeTextures(G);
  const winU = createWindowUniforms();
  const mats = makeMaterials(G, TX, winU);

  setSeed(77);
  const parts = {};
  const cols = [];
  const struct = [];
  const windows = [];
  const lamps = [];

  let M = new THREE.Matrix4();
  const at = (x, y, z, r, fn) => {
    const o = M;
    M = o.clone().multiply(new THREE.Matrix4().makeRotationY((r * PI) / 2).setPosition(x, y, z));
    fn();
    M = o;
  };
  const add = (mat, geo, col, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1) => {
    const m = new THREE.Matrix4().compose(
      V(x, y, z),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)),
      typeof s === 'number' ? V(s, s, s) : V(...s)
    );
    (parts[mat] ||= []).push({ geo, m: m.premultiply(M), col });
  };
  const bx = (mat, col, x, y, z, w, h, d, r = 0.012, s = 1) => add(mat, rbox(w, h, d, r, s), col, x, y + h / 2, z);
  const solid = (x, y, z, w, h, d, o = {}) => {
    const a = V(x - w / 2, y, z - d / 2).applyMatrix4(M);
    const b = V(x + w / 2, y + h, z + d / 2).applyMatrix4(M);
    const c = {
      x0: min(a.x, b.x),
      y0: a.y,
      z0: min(a.z, b.z),
      x1: max(a.x, b.x),
      y1: b.y,
      z1: max(a.z, b.z),
      surf: 'liso',
      cam: true,
      ao: true,
      ...o
    };
    cols.push(c);
    return c;
  };
  const wallBox = (x, y, z, w, h, d) => {
    add('wall', new THREE.BoxGeometry(w, h, d), 0xffffff, x, y + h / 2, z);
    const c = solid(x, y, z, w, h, d, { wall: true });
    struct.push(c);
    return c;
  };

  function opening(X, at_, y, o) {
    const c = (o.a + o.b) / 2;
    const l = o.b - o.a;
    const h = o.y1 - (o.y0 || 0);
    const yb = y + (o.y0 || 0);
    const F = (mat, col, u, yy, w, hh, d, off = 0) =>
      X ? bx(mat, col, u, yy, at_ + off, w, hh, d, 0.006) : bx(mat, col, at_ + off, yy, u, d, hh, w, 0.006);

    if (o.win) {
      const inn = at_ < 0.1 ? 1 : at_ > (X ? D : W) - 0.1 ? -1 : 1;
      const wh = 0xf3efe6;
      for (const s of [-1, 1]) F('paint', wh, c + s * (l / 2 - 0.02), yb, 0.05, h, 0.1);
      F('paint', wh, c, yb, l, 0.05, 0.1);
      F('paint', wh, c, yb + h - 0.05, l, 0.05, 0.1);
      F('paint', wh, c, yb, 0.04, h, 0.06);
      F('paint', wh, c, yb + h * 0.62, l, 0.03, 0.05);
      F('granite', 0xffffff, c, yb - 0.03, l + 0.1, 0.03, 0.24, inn * 0.04);
      const gm = new THREE.Mesh(new THREE.PlaneGeometry(l, h), mats.glass);
      gm.position.set(X ? c : at_, yb + h / 2, X ? at_ : c);
      if (!X) gm.rotation.y = PI / 2;
      group.add(gm);
      X ? solid(c, yb, at_, l, h, TH, { ao: false }) : solid(at_, yb, c, TH, h, l, { ao: false });

      if (o.cor) {
        for (const s of [-1, 1]) {
          const cw = l * 0.2;
          const cy = yb + h + 0.1;
          const ch = h + 0.32;
          const cg = new THREE.PlaneGeometry(cw, ch, 24, 6);
          const p = cg.attributes.position;
          for (let i = 0; i < p.count; i++) {
            const t = p.getX(i) / cw + 0.5;
            p.setZ(i, sin(t * TAU * 4) * 0.022 * (1.1 - p.getY(i) / ch));
            p.setX(i, p.getX(i) * (1 - 0.1 * cos((p.getY(i) / ch) * PI)));
          }
          cg.computeVertexNormals();
          const u = c + s * (l / 2 + 0.02);
          const of = at_ + inn * (TH / 2 + 0.06);
          add('cortina', cg, o.cor, X ? u : of, cy - ch / 2, X ? of : u, 0, X ? 0 : PI / 2);
        }
        const of = at_ + inn * (TH / 2 + 0.06);
        const r = cyl(0.012, 0.012, l * 1.4, 8);
        add('wood', r, ESC, X ? c - l * 0.7 : of, yb + h + 0.11, X ? of : c + l * 0.7, X ? 0 : -PI / 2, 0, X ? -PI / 2 : 0);
      }
      windows.push({ X, at: at_, c, l, y: yb, h, inn, room: o.room });
    } else {
      for (const s of [-1, 1]) F('wood', MAD, c + s * (l / 2 - 0.015), y, 0.05, o.y1, TH + 0.05);
      F('wood', MAD, c, y + o.y1 - 0.03, l + 0.04, 0.06, TH + 0.05);
    }
  }

  function wall(ax, at_, a, b, y0, y1, ops = []) {
    const X = ax === 'x';
    const W_ = (c, y, l, h) => (X ? wallBox(c, y, at_, l, h, TH) : wallBox(at_, y, c, TH, h, l));
    const piece = (a0, b0, p0, p1) => {
      if (b0 - a0 < 0.01 || p1 - p0 < 0.01) return;
      W_((a0 + b0) / 2, p0, b0 - a0, p1 - p0);
      if (p0 === y0) {
        for (const s of [-1, 1]) {
          const o = at_ + s * (TH / 2 + 0.007);
          const c = (a0 + b0) / 2;
          const l = b0 - a0;
          X ? bx('wood', MAD2, c, y0, o, l, 0.075, 0.014, 0.004) : bx('wood', MAD2, o, y0, c, 0.014, 0.075, l, 0.004);
        }
      }
    };
    let cur = a;
    for (const o of ops) {
      piece(cur, o.a, y0, y1);
      if (o.y0) piece(o.a, o.b, y0, y0 + o.y0);
      piece(o.a, o.b, y0 + o.y1, y1);
      cur = o.b;
      opening(X, at_, y0, o);
    }
    piece(cur, b, y0, y1);
  }

  const legs = (w, d, h, r, col, mat = 'wood') => {
    for (const i of [-1, 1]) {
      for (const j of [-1, 1]) add(mat, cyl(r * 0.75, r, h, 10), col, i * (w / 2 - r * 1.6), 0, j * (d / 2 - r * 1.6));
    }
  };

  function cadeira(x, z, r, y = 0) {
    at(x, y, z, r, () => {
      legs(0.44, 0.44, 0.43, 0.02, MAD);
      bx('wood', MAD2, 0, 0.42, 0, 0.44, 0.035, 0.44, 0.012);
      bx('fabric', 0xc98a4b, 0, 0.452, 0.01, 0.4, 0.03, 0.38, 0.014, 2);
      for (const s of [-1, 1]) add('wood', cyl(0.014, 0.018, 0.5, 8), MAD, s * 0.19, 0.44, -0.2, -0.08);
      for (let i = 0; i < 3; i++) bx('wood', MAD2, 0, 0.58 + i * 0.12, -0.222 - i * 0.01, 0.38, 0.055, 0.018, 0.008);
      solid(0, 0.4, 0, 0.44, 0.082, 0.44, { surf: 'macio', cam: false });
      solid(0, 0.48, -0.215, 0.42, 0.44, 0.04, { cam: false });
    });
  }

  function armario(x, z, r, w, h, d, y, col, portas) {
    at(x, y, z, r, () => {
      bx('wood', col, 0, 0.05, 0, w, h - 0.05, d, 0.012);
      bx('wood', ESC, 0, 0, -0.02, w - 0.06, 0.06, d - 0.06);
      bx('wood', col, 0, h - 0.02, 0.01, w + 0.05, 0.045, d + 0.05, 0.012);
      const pw = w / portas;
      for (let i = 0; i < portas; i++) {
        const px = -w / 2 + pw * (i + 0.5);
        bx('wood', col, px, 0.1, d / 2 + 0.006, pw - 0.02, h - 0.18, 0.02, 0.008);
        for (const [y0, hh] of [
          [0.18, h * 0.42],
          [h * 0.42 + 0.26, h * 0.36]
        ]) {
          bx('wood', col, px, y0, d / 2 + 0.018, pw - 0.16, hh, 0.012, 0.006);
        }
        add('metal', cyl(0.007, 0.007, 0.14, 8), 0xd8c08a, px + (i % 2 ? -1 : 1) * (pw / 2 - 0.05), h * 0.46, d / 2 + 0.035);
      }
      solid(0, 0, 0, w, h, d);
    });
  }

  function comoda(x, z, r, w, h, d, y, col, lin, cl) {
    at(x, y, z, r, () => {
      legs(w, d, 0.08, 0.025, ESC);
      bx('wood', col, 0, 0.06, 0, w, h - 0.08, d, 0.012);
      bx('wood', col, 0, h - 0.03, 0.005, w + 0.04, 0.03, d + 0.03, 0.01);
      const gh = (h - 0.14) / lin;
      const gw = w / cl;
      for (let i = 0; i < lin; i++) {
        for (let j = 0; j < cl; j++) {
          const px = -w / 2 + gw * (j + 0.5);
          const py = 0.085 + gh * i;
          bx('wood', col, px, py, d / 2 + 0.006, gw - 0.03, gh - 0.022, 0.02, 0.007);
          add('metal', new THREE.SphereGeometry(0.015, 10, 8), 0xd8c08a, px, py + gh / 2, d / 2 + 0.03);
        }
      }
      solid(0, 0, 0, w + 0.03, h, d + 0.02);
    });
  }

  function manta(x, y, z, w, d, n = 3) {
    for (let k = 0; k < n; k++) {
      const b = new THREE.BoxGeometry(1, 1, 1, 96, 1, 8);
      const p = b.attributes.position;
      const ww = w - k * 0.03;
      const dd = d - k * 0.02;
      for (let i = 0; i < p.count; i++) {
        const X = p.getX(i);
        const Y = p.getY(i);
        const Z = p.getZ(i);
        const e = 1 - abs(Z * 2) ** 6 * 0.35;
        const r = abs(sin((X * ww * PI) / 0.034)) ** 0.7;
        p.setXYZ(
          i,
          X * ww,
          Y * (0.05 * e + 0.016 * r) + 0.006 * sin(X * 9 + k * 2),
          Z * (dd + 0.016 * r) + 0.01 * sin(X * 5 + k)
        );
      }
      b.computeVertexNormals();
      add('manta', b, 0x8fb5ad, x, y + 0.036 + k * 0.056, z);
    }
  }

  const livro = (x, y, z, c, r = 0) => {
    add('paint', rbox(0.2, 0.028, 0.14, 0.005), c, x, y + 0.014, z, 0, r);
    add('paint', rbox(0.192, 0.02, 0.142, 0.002), 0xf1e8d6, x + 0.006, y + 0.014, z, 0, r);
  };

  function planta(x, y, z, h, col = 0x5a8a45, n = 14, pot = 0xb35f3c) {
    at(x, y, z, 0, () => {
      add('paint', lathe([[0, 0], [0.13, 0], [0.17, 0.24], [0.185, 0.24], [0.185, 0.28], [0.155, 0.28], [0.15, 0.24], [0, 0.24]]), pot);
      add('sand', cyl(0.15, 0.15, 0.01, 18), 0x4a3324, 0, 0.235, 0);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * TAU * 1.618 * 2;
        const l = h * rr(0.55, 1);
        const t = rr(0.25, 0.75);
        const g = new THREE.PlaneGeometry(0.11 * h, l, 4, 8);
        const p = g.attributes.position;
        for (let j = 0; j < p.count; j++) {
          const v = max(0, p.getY(j) / l + 0.5);
          const u = p.getX(j);
          const w = sin(PI * min(1, v * 1.02) ** 0.75) + 0.05;
          p.setXYZ(j, u * w, l * v * cos(v * t * 1.5), l * v * sin(v * t * 1.5) * 0.9 + abs(u * w) * 0.6);
        }
        g.computeVertexNormals();
        const c = col3(col).multiplyScalar(rr(0.75, 1.25));
        add('leaf', g, c, 0, 0.22, 0, 0, a);
      }
      solid(0, 0, 0, 0.3, 0.28, 0.3);
      solid(0, 0.28, 0, 0.1, h * 0.5, 0.1, { cam: false, ao: false });
    });
  }

  function luminaria(x, y, z) {
    add('gloss', lathe([[0, 0], [0.07, 0], [0.075, 0.02], [0.03, 0.05], [0.05, 0.12], [0.02, 0.2], [0.012, 0.24], [0, 0.24]]), 0x7fa9a0, x, y, z);
    add('glow', lathe([[0.12, 0.22], [0.075, 0.38]], 22), 0xffc98a, x, y, z);
    solid(x, y, z, 0.13, 0.36, 0.13, { cam: false });
  }

  const quadro = (x, y, z, ry, w, h, i) => {
    const fx = sin(ry);
    const fz = cos(ry);
    add('wood', rbox(w + 0.06, h + 0.06, 0.025, 0.006), ESC, x, y, z, 0, ry);
    const g = new THREE.PlaneGeometry(w, h);
    const u = g.attributes.uv;
    for (let k = 0; k < 4; k++) u.setX(k, (u.getX(k) + i) / 2);
    add('pic', g, 0xffffff, x + fx * 0.014, y, z + fz * 0.014, 0, ry);
  };

  // ---- Estrutura ----
  const gl = (x0, z0, x1, z1, y, mat) => {
    const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0);
    g.rotateX(-PI / 2);
    add(mat, g, 0xffffff, (x0 + x1) / 2, y, (z0 + z1) / 2);
  };
  gl(0, 0, 6.6, D, 0, 't_sala');
  gl(6.6, 0, W, D, 0, 't_coz');
  struct.push(solid(W / 2, -0.3, D / 2, W + 0.6, 0.3, D + 0.6));

  const hx0 = 1.2;
  const hx1 = STAIR.x0 + STAIR.run * STAIR.n;
  const hz = STAIR.z1;
  const slab = (x0, z0, x1, z1) => {
    add('wall', new THREE.BoxGeometry(x1 - x0, 0.194, z1 - z0), 0xffffff, (x0 + x1) / 2, 2.798, (z0 + z1) / 2);
    struct.push(solid((x0 + x1) / 2, 2.7, (z0 + z1) / 2, x1 - x0, 0.2, z1 - z0));
  };
  slab(-0.07, hz, W + 0.07, D + 0.07);
  slab(-0.07, -0.07, hx0, hz);
  slab(hx1, -0.07, W + 0.07, hz);
  gl(0, hz, W, 2.4, F2, 't_quarto');
  gl(0, 0, hx0, hz, F2, 't_quarto');
  gl(hx1, 0, W, hz, F2, 't_quarto');
  gl(0, 2.4, 4.6, D, F2, 't_quarto');
  gl(4.6, 2.4, 7.3, D, F2, 't_ban');
  gl(7.3, 2.4, W, D, F2, 't_quarto');
  add('wall', new THREE.BoxGeometry(W + 0.4, 0.15, D + 0.4), 0xffffff, W / 2, TOP + 0.075, D / 2);
  struct.push(solid(W / 2, TOP, D / 2, W + 0.4, 0.15, D + 0.4));

  // ---- Paredes externas e janelas ----
  const LIV = [0, 0, 6.6, D];
  const COZ = [6.6, 0, W, D];
  const Q1 = [0, 2.4, 4.6, D];
  const BAN = [4.6, 2.4, 7.3, D];
  const Q2 = [7.3, 2.4, W, D];
  const COR = [0, 0, W, 2.4];
  const J = (a, b, y0, y1, room, cor) => ({ a, b, y0, y1, win: 1, room, cor });
  const X0 = -TH / 2;
  const X1 = W + TH / 2;
  const Z0 = -TH / 2;
  const Z1 = D + TH / 2;
  wall('x', Z0, -TH, W + TH, 0, F2);
  wall('x', Z0, -TH, W + TH, F2, TOP);
  wall('x', Z1, -TH, W + TH, 0, F2, [
    J(1, 2.7, 0.85, 2.15, LIV, 0xe9dcc3),
    J(3.2, 4.55, 0.85, 2.15, LIV, 0xe9dcc3),
    { a: 5.35, b: 6.2, y1: 2.12 },
    J(8.1, 10.1, 0.95, 2.1, COZ, 0xf0c9a0)
  ]);
  wall('x', Z1, -TH, W + TH, F2, TOP, [
    J(1.2, 2.8, 0.95, 2.15, Q1, 0xd9b9a6),
    J(5.7, 6.6, 1.5, 2.15, BAN),
    J(8.5, 10.2, 0.95, 2.15, Q2, 0xa9c4be)
  ]);
  wall('z', X0, 0, D, 0, F2, [J(3.1, 5.1, 0.95, 2.15, LIV, 0xe9dcc3)]);
  wall('z', X0, 0, D, F2, TOP, [J(0.45, 1.6, 0.95, 2.1, COR), J(4.1, 5.8, 0.95, 2.15, Q1, 0xd9b9a6)]);
  wall('z', X1, 0, D, 0, F2, [J(1.3, 2.9, 1.15, 2.1, COZ)]);
  wall('z', X1, 0, D, F2, TOP, [J(0.6, 1.7, 0.95, 2.1, COR)]);

  // Porta da rua
  at(5.775, 0, Z1, 2, () => {
    bx('wood', 0x7a4526, 0, 0, 0, 0.8, 2.08, 0.06);
    for (const i of [-1, 1]) {
      for (const [y, h] of [
        [0.15, 0.7],
        [1, 0.9]
      ]) {
        bx('wood', 0x7a4526, i * 0.19, y, 0.032, 0.3, h, 0.02, 0.01);
      }
    }
    add('metal', new THREE.SphereGeometry(0.03, 14, 10), 0xd8b45a, 0.33, 1, 0.07);
    struct.push(solid(0, 0, 0, 0.86, 2.12, 0.1));
  });

  // Paredes internas
  wall('z', 6.6, 0, D, 0, 2.72, [{ a: 1.4, b: 3.3, y1: 2.3 }]);
  wall('x', 2.4, 0, W, F2, TOP, [
    { a: 2.9, b: 3.85, y1: 2.1 },
    { a: 5.5, b: 6.4, y1: 2.1 },
    { a: 8.5, b: 9.45, y1: 2.1 }
  ]);
  wall('z', 4.6, 2.4 + TH / 2, D, F2, TOP);
  wall('z', 7.3, 2.4 + TH / 2, D, F2, TOP);
  for (const [x, s] of [
    [2.88, -1],
    [6.42, 1],
    [9.47, 1]
  ]) {
    at(x + s * 0.4, F2, 2.4 + TH / 2 + 0.035, 0, () => {
      bx('wood', MAD2, 0, 0.01, 0, 0.8, 2.06, 0.035);
      for (const i of [-1, 1]) bx('wood', MAD2, i * 0.19, 0.2, 0.02, 0.28, 1.65, 0.014);
      add('metal', new THREE.SphereGeometry(0.024, 12, 8), 0xd8c08a, -s * 0.33, 1, 0.045);
      solid(0, 0, 0, 0.8, 2.06, 0.05, { ao: false });
    });
  }

  // ---- Escada de cerâmica marrom-bege com frisos escuros e corrimão de madeira ----
  const { x0, run, rise, n } = STAIR;
  for (let i = 0; i < n; i++) {
    const x = x0 + i * run;
    const h = (i + 1) * rise;
    add('t_deg', new THREE.BoxGeometry(run + 0.001, rise, hz - 0.02), 0xffffff, x + run / 2, h - rise / 2, hz / 2);
    add('wall', new THREE.BoxGeometry(run + 0.001, h, 0.02), 0xffffff, x + run / 2, h / 2, hz - 0.01);
    bx('friso', 0x3f4644, x + 0.028, h - 0.036, hz / 2, 0.066, 0.042, hz + 0.012, 0.008, 2);
    bx('wood', MAD2, x + run / 2, h, 0.012, run + 0.012, 0.11, 0.024, 0.004);
    bx('wood', MAD2, x + 0.006, h - rise, 0.012, 0.014, rise + 0.11, 0.024, 0.004);
    const c = solid(x + run / 2, 0, hz / 2, run, h, hz);
    struct.push({ ...c, y0: 0 });
    c.step = true;
    add('wood', cyl(0.011, 0.013, 0.86, 8), ESC, x + run / 2, h, hz - 0.05);
  }
  const ang = atan2(rise, run);
  const rl = (n * run) / cos(ang);
  add('wood', rbox(rl + 0.1, 0.055, 0.075, 0.02, 2), ESC, x0 + (n * run) / 2 + run / 2, (n * rise) / 2 + rise / 2 + 0.88, hz - 0.05, 0, 0, ang);
  add('wood', rbox(rl + 0.1, 0.1, 0.03, 0.012, 2), ESC, x0 + (n * run) / 2 + run / 2, (n * rise) / 2 + rise / 2 + 0.86, 0.045, 0, 0, ang);
  bx('wood', ESC, x0 + 0.02, 0, hz - 0.05, 0.08, 1.12, 0.08, 0.012);
  add('wood', new THREE.SphereGeometry(0.055, 16, 12), ESC, x0 + 0.02, 1.16, hz - 0.05);

  const rail = (xa, za, xb, zb) => {
    const l = hypot(xb - xa, zb - za);
    const X = abs(xb - xa) > 0.01;
    const k = floor(l / 0.115);
    bx('wood', ESC, (xa + xb) / 2, F2 + 0.84, (za + zb) / 2, X ? l + 0.06 : 0.07, 0.05, X ? 0.07 : l + 0.06, 0.018, 2);
    for (let i = 0; i <= k; i++) add('wood', cyl(0.011, 0.011, 0.84, 7), ESC, lerp(xa, xb, i / k), F2, lerp(za, zb, i / k));
    solid((xa + xb) / 2, F2, (za + zb) / 2, X ? l : 0.05, 0.89, X ? 0.05 : l, { cam: false, ao: false });
  };
  rail(hx0, hz + 0.03, hx1, hz + 0.03);
  rail(hx0 - 0.03, 0.02, hx0 - 0.03, hz);

  // ================= 1º ANDAR: SALA =================
  const MUR = { x: 4.945, z: 6.22, w: 0.46, h: 0.74, d: 1.45 };
  at(0.68, 0, 4.1, 1, () => {
    const c = 0x3f5f78;
    const c2 = 0x4a6d88;
    legs(2.3, 0.86, 0.1, 0.03, ESC);
    bx('fabric', c, 0, 0.09, 0, 2.3, 0.24, 0.92, 0.05, 3);
    for (const i of [-1, 0, 1]) {
      add('fabric', rbox(0.62, 0.17, 0.72, 0.06, 3), c2, i * 0.63, 0.4, 0.09);
      add('fabric', rbox(0.62, 0.44, 0.2, 0.08, 3), c2, i * 0.63, 0.66, -0.27, -0.16);
    }
    bx('fabric', c, 0, 0.2, -0.4, 2.3, 0.62, 0.16, 0.06, 3);
    for (const i of [-1, 1]) bx('fabric', c, i * 1.05, 0.1, 0.02, 0.22, 0.53, 0.9, 0.09, 4);
    solid(0, 0, 0.05, 1.9, 0.485, 0.9, { surf: 'macio' });
    solid(0, 0, -0.36, 2.3, 0.83, 0.24, { surf: 'macio' });
    for (const i of [-1, 1]) solid(i * 1.05, 0, 0.02, 0.22, 0.63, 0.9, { surf: 'macio' });
  });

  at(2.55, 0, 6.05, 2, () => {
    const c = 0x9c6338;
    legs(0.8, 0.8, 0.1, 0.028, ESC);
    bx('leather', c, 0, 0.09, 0, 0.86, 0.26, 0.82, 0.06, 3);
    add('leather', rbox(0.56, 0.16, 0.62, 0.06, 3), c, 0, 0.41, 0.08);
    add('leather', rbox(0.6, 0.6, 0.2, 0.09, 4), c, 0, 0.66, -0.3, -0.18);
    for (const i of [-1, 1]) bx('leather', c, i * 0.36, 0.1, 0.02, 0.16, 0.5, 0.8, 0.07, 4);
    solid(0, 0, 0.05, 0.6, 0.48, 0.76, { surf: 'macio' });
    solid(0, 0, -0.32, 0.84, 0.93, 0.2, { surf: 'macio' });
    for (const i of [-1, 1]) solid(i * 0.36, 0, 0.02, 0.16, 0.61, 0.8, { surf: 'macio' });
  });

  const tp = new THREE.PlaneGeometry(2.6, 1.9);
  tp.rotateX(-PI / 2);
  add('rug', tp, 0xffffff, 2.75, 0.014, 4.1);
  bx('fabric', 0xd8c49c, 2.75, 0, 4.1, 2.66, 0.012, 1.94, 0.004);
  solid(2.75, 0, 4.1, 2.6, 0.013, 1.9, { surf: 'macio', ao: false });

  at(2.45, 0, 4.1, 1, () => {
    legs(1.1, 0.6, 0.4, 0.028, MAD);
    bx('wood', MAD2, 0, 0.39, 0, 1.1, 0.045, 0.6, 0.016, 2);
    bx('wood', MAD2, 0, 0.14, 0, 0.98, 0.02, 0.48, 0.008);
    livro(-0.3, 0.435, 0.06, 0x9c3d33, 0.2);
    livro(-0.31, 0.463, 0.06, 0x2f5d73, -0.12);
    solid(0, 0, 0, 1.1, 0.435, 0.6);
  });

  at(6.28, 0, 4.55, 3, () => {
    bx('wood', MAD2, 0, 0.06, 0, 2.1, 0.44, 0.42, 0.014, 2);
    bx('wood', ESC, 0, 0, 0, 2, 0.07, 0.36);
    for (const i of [-1, 0, 1]) {
      bx('wood', i ? MAD : ESC, i * 0.69, 0.11, 0.206, 0.66, 0.34, 0.018, 0.008);
      if (i) add('metal', cyl(0.007, 0.007, 0.16, 8), 0xd8c08a, i * 0.45, 0.2, 0.225);
    }
    solid(0, 0, 0, 2.1, 0.505, 0.42);
    bx('gloss', 0x141416, 0, 0.5, -0.02, 0.5, 0.02, 0.2);
    bx('gloss', 0x141416, 0, 0.51, -0.03, 0.08, 0.1, 0.05);
    bx('gloss', 0x121214, 0, 0.58, -0.03, 1.28, 0.74, 0.045, 0.01);
    const tvMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.24, 0.7), mats.tv);
    tvMesh.position.set(0, 0.95, -0.003).applyMatrix4(M);
    tvMesh.rotation.y = -PI / 2;
    group.add(tvMesh);
    solid(0, 0.5, -0.03, 1.28, 0.83, 0.08);
  });

  planta(0.38, 0, 6.55, 1.0);
  planta(6.2, 0, 0.45, 0.75, 0x4b7d52);
  at(0.4, 0, 2.55, 1, () => {
    add('metal', lathe([[0, 0], [0.14, 0], [0.14, 0.015], [0.015, 0.03], [0.012, 1.45], [0, 1.45]]), 0x9a8a6a);
    add('glow', lathe([[0.2, 1.36], [0.12, 1.62]], 24), 0xffcf96);
    solid(0, 0, 0, 0.26, 0.03, 0.26, { cam: false });
    solid(0, 0, 0, 0.05, 1.6, 0.05, { cam: false, ao: false });
  });
  lamps.push([0.45, 1.45, 2.55, 0.5]);

  bx('mureta', 0xffffff, MUR.x, 0, MUR.z, MUR.w, MUR.h, MUR.d, 0.014, 2);
  solid(MUR.x, 0, MUR.z, MUR.w, MUR.h, MUR.d);
  quadro(6.52, 1.65, 3.72, -PI / 2, 0.5, 0.5, 1);
  quadro(0.012, 1.7, 1.9, PI / 2, 0.42, 0.42, 0);
  quadro(0.012, 1.62, 5.75, PI / 2, 0.4, 0.4, 1);

  // ================= 1º ANDAR: COZINHA =================
  const BR = 0xe8e2d2;
  const modulo = (x, w) => {
    bx('paint', BR, x, 0.08, 0, w, 0.78, 0.56, 0.006);
    bx('paint', 0x3b3734, x, 0, -0.03, w, 0.09, 0.5);
    bx('paint', BR, x, 0.1, 0.288, w - 0.014, 0.74, 0.02, 0.008);
    bx('paint', 0xd9d1bd, x, 0.16, 0.3, w - 0.13, 0.62, 0.008, 0.004);
    add('metal', cyl(0.006, 0.006, 0.12, 8), 0xb9b9b9, x + w * 0.36, 0.66, 0.315);
  };
  at(0, 0, 0.3, 0, () => {
    for (const x of [7.75, 8.25, 8.75]) modulo(x, 0.5);
    for (const x of [9.9, 10.4, 10.9]) modulo(x, 0.5);
    bx('granite', 0xffffff, 8.24, 0.86, 0, 1.5, 0.04, 0.62, 0.01, 2);
    bx('granite', 0xffffff, 10.825, 0.86, 0, 2.35, 0.04, 0.62, 0.01, 2);
    solid(8.24, 0, 0, 1.5, 0.9, 0.6);
    solid(10.825, 0, 0, 2.35, 0.9, 0.6);

    // Fogão
    bx('gloss', 0xdedfe0, 9.32, 0.02, 0, 0.6, 0.86, 0.58, 0.012);
    bx('gloss', 0x151517, 9.32, 0.2, 0.288, 0.48, 0.42, 0.02, 0.01);
    add('metal', cyl(0.009, 0.009, 0.46, 8), 0xffffff, 9.09, 0.68, 0.335, 0, 0, -PI / 2);
    bx('gloss', 0x1c1c1f, 9.32, 0.88, 0, 0.56, 0.02, 0.52, 0.008);
    for (const i of [-1, 1]) {
      for (const j of [-1, 1]) {
        add('metal', cyl(0.045, 0.04, 0.018, 14), 0x5b5b5f, 9.32 + i * 0.14, 0.895, j * 0.12);
        for (const a of [0, PI / 2]) add('metal', rbox(0.19, 0.008, 0.012, 0.002), 0x222224, 9.32 + i * 0.14, 0.922, j * 0.12, 0, a);
      }
    }
    for (let i = 0; i < 5; i++) add('metal', cyl(0.017, 0.015, 0.02, 12), 0xcfcfcf, 9.12 + i * 0.1, 0.79, 0.29, PI / 2);
    solid(9.32, 0, 0, 0.6, 0.92, 0.6);

    // Geladeira
    bx('gloss', 0xe9ecee, 7.08, 0.03, 0.02, 0.7, 1.72, 0.64, 0.04, 4);
    bx('paint', 0x8f9496, 7.08, 1.18, 0.345, 0.7, 0.012, 0.012, 0.002);
    for (const [y, h] of [
      [1.26, 0.3],
      [0.72, 0.4]
    ]) {
      add('metal', cyl(0.011, 0.011, h, 10), 0xffffff, 6.8, y, 0.385);
    }
    solid(7.08, 0, 0.02, 0.7, 1.75, 0.66);
  });

  for (const [x, w] of [
    [8.05, 0.55],
    [8.62, 0.55],
    [10.0, 0.6],
    [10.62, 0.6],
    [11.24, 0.6]
  ]) {
    bx('paint', BR, x, 1.5, 0.17, w, 0.7, 0.34, 0.008);
    bx('paint', 0xd9d1bd, x, 1.55, 0.345, w - 0.08, 0.6, 0.012, 0.005);
    add('metal', cyl(0.006, 0.006, 0.1, 8), 0xb9b9b9, x + w * 0.36, 1.56, 0.36);
    solid(x, 1.5, 0.17, w + 0.02, 0.7, 0.34);
  }
  add('gloss', lathe([[0.3, 1.52], [0.3, 1.56], [0.1, 1.78], [0.09, 2.7]], 4), 0xcfd2d3, 9.32, 0, 0.24, 0, PI / 4);
  solid(9.32, 1.52, 0.2, 0.5, 0.3, 0.36);

  at(11.7, 0, 0, 3, () => {
    for (const z of [0.92, 1.42, 1.92, 2.42, 2.92]) modulo(z, 0.5);
    bx('granite', 0xffffff, 1.92, 0.86, 0, 2.6, 0.04, 0.62, 0.01, 2);
    solid(1.92, 0, 0, 2.6, 0.9, 0.6);
    bx('metal', 0xd5d7d8, 2.1, 0.893, 0, 0.62, 0.012, 0.42, 0.006);
    bx('paint', 0x55585a, 2.1, 0.899, 0, 0.54, 0.008, 0.34, 0.004);
    add('metal', tube([[2.1, 0.9, -0.23], [2.1, 1.2, -0.23], [2.1, 1.28, -0.14], [2.1, 1.2, -0.05]], 0.012), 0xe5e7e8);
  });

  // Filtro de barro
  at(11.62, 0.9, 0.36, 0, () => {
    add('paint', lathe([[0, 0], [0.12, 0], [0.13, 0.02], [0.13, 0.24], [0.135, 0.26], [0.13, 0.28], [0.13, 0.46], [0.12, 0.48], [0.04, 0.5], [0.03, 0.53], [0, 0.535]]), 0xb5623c);
    add('metal', cyl(0.012, 0.012, 0.05, 8), 0xeeeeee, -0.09, 0.05, 0.1, PI / 2, -0.7);
    solid(0, 0, 0, 0.26, 0.5, 0.26, { cam: false });
  });
  add('gloss', lathe([[0, 0], [0.05, 0], [0.052, 0.2], [0.03, 0.25], [0.03, 0.29], [0, 0.29]]), 0xb8403a, 8.05, 0.9, 0.2);
  solid(8.05, 0.9, 0.2, 0.1, 0.28, 0.1, { cam: false });

  // Mesa de jantar + Queijo Canastra
  at(9.1, 0, 4.55, 0, () => {
    legs(1.7, 0.95, 0.73, 0.035, MAD);
    bx('wood', CLARO, 0, 0.72, 0, 1.75, 0.04, 1.0, 0.018, 2);
    bx('fabric', 0xf0e4cd, 0, 0.7605, 0, 0.42, 0.004, 1.02, 0.002);
    solid(0, 0.7, 0, 1.75, 0.065, 1.0, { ao: true });
    for (const i of [-1, 1]) for (const j of [-1, 1]) solid(i * 0.79, 0, j * 0.42, 0.07, 0.7, 0.07, { cam: false, ao: false });
    bx('wood', MAD2, 0.52, 0.765, -0.05, 0.34, 0.018, 0.24, 0.008, 2);
    add('paint', lathe([[0, 0], [0.085, 0], [0.098, 0.02], [0.098, 0.05], [0.085, 0.068], [0, 0.07]], 26), 0xe9c26a, 0.5, 0.783, -0.05);
    solid(0.52, 0.765, -0.05, 0.22, 0.085, 0.2, { cam: false });
  });
  cadeira(8.65, 3.85, 0);
  cadeira(9.55, 3.82, 0);
  cadeira(8.6, 5.27, 2);
  cadeira(9.5, 5.3, 2);
  cadeira(10.3, 4.55, 3);

  // Tapete dos potes de ração (os modelos tigela.glb são inseridos via ItemManager)
  bx('fabric', 0xc85a6c, 11.45, 0, 5.1, 0.72, 0.008, 0.46, 0.003);
  solid(11.62, 0, 5.1, 0.2, 0.08, 0.2, { cam: false, ao: false });
  solid(11.25, 0, 5.1, 0.2, 0.08, 0.2, { cam: false, ao: false });
  planta(11.55, 0, 6.5, 0.85, 0x5f8f48);
  at(6.95, 0, 6.55, 0, () => {
    add('gloss', lathe([[0, 0], [0.15, 0], [0.17, 0.42], [0.175, 0.44], [0.16, 0.46], [0, 0.5]]), 0xcfd3d4);
    solid(0, 0, 0, 0.32, 0.47, 0.32);
  });
  quadro(6.69, 1.65, 5.0, PI / 2, 0.5, 0.5, 0);

  // ================= 2º ANDAR: CORREDOR =================
  comoda(9.6, 0.24, 0, 1.1, 0.78, 0.36, F2, MAD2, 2, 2);
  add('gloss', lathe([[0, 0], [0.05, 0], [0.09, 0.09], [0.05, 0.2], [0.035, 0.26], [0.05, 0.28]]), 0x4d7f8c, 9.9, F2 + 0.78, 0.24);
  solid(9.9, F2 + 0.78, 0.24, 0.16, 0.28, 0.16, { cam: false });
  bx('fabric', 0x8a3f3a, 8.6, F2, 1.72, 3.4, 0.012, 0.62, 0.003);
  bx('fabric', 0xd9c08c, 8.6, F2 + 0.002, 1.72, 3.3, 0.012, 0.5, 0.003);
  solid(8.6, F2, 1.72, 3.4, 0.013, 0.62, { surf: 'macio', ao: false });
  quadro(8.0, F2 + 1.5, 0.012, 0, 0.45, 0.45, 1);
  quadro(7.35, F2 + 1.5, 0.012, 0, 0.45, 0.45, 0);
  planta(11.6, F2, 2.0, 0.6, 0x4f8350);
  add('glow', new THREE.SphereGeometry(0.1, 18, 12), 0xffd9a6, 7.0, TOP - 0.1, 1.75);
  lamps.push([7, TOP - 0.25, 1.75, 0.55]);

  // ================= 2º ANDAR: QUARTO 1 (CASAL) =================
  at(3.5, F2, 4.85, 3, () => {
    bx('wood', MAD, 0, 0, -1.02, 1.66, 1.1, 0.07, 0.025, 3);
    bx('wood', MAD2, 0, 0.45, -0.98, 1.4, 0.5, 0.03, 0.015);
    bx('wood', MAD, 0, 0.06, 0, 1.6, 0.24, 2.04, 0.02, 2);
    add('fabric', rbox(1.54, 0.24, 1.96, 0.07, 4), 0xf3ede2, 0, 0.4, 0);
    add('fabric', rbox(1.58, 0.1, 1.3, 0.045, 4), 0xb8574b, 0, 0.5, 0.32);
    bx('fabric', 0xf7efe0, 0, 0.515, -0.37, 1.58, 0.05, 0.2, 0.02, 3);
    for (const i of [-1, 1]) add('fabric', pillow(0.6, 0.2, 0.4), i > 0 ? 0xfbf6ec : 0xf1e2cf, i * 0.37, 0.62, -0.72, -0.28);
    solid(0, 0, 0, 1.6, 0.555, 2.04, { surf: 'macio' });
    solid(0, 0, -1.02, 1.66, 1.1, 0.07);
    for (const i of [-1, 1]) solid(i * 0.37, 0.55, -0.75, 0.52, 0.12, 0.3, { surf: 'macio', cam: false, ao: false });
  });
  manta(2.82, F2 + 0.55, 4.85, 0.62, 1.1);
  solid(2.82, F2 + 0.55, 4.85, 0.62, 0.17, 1.1, { surf: 'macio', cam: false });
  comoda(4.3, 3.72, 3, 0.45, 0.5, 0.4, F2, MAD2, 2, 1);
  comoda(4.3, 5.98, 3, 0.45, 0.5, 0.4, F2, MAD2, 2, 1);
  luminaria(4.33, F2 + 0.5, 3.72);
  livro(4.3, F2 + 0.5, 5.98, 0x4d7f8c, 0.4);
  lamps.push([4.2, F2 + 0.8, 3.72, 0.25]);
  armario(1.05, 2.8, 0, 1.9, 2.1, 0.55, F2, CLARO, 4);
  comoda(2.0, 6.74, 2, 1.3, 0.82, 0.44, F2, CLARO, 3, 2);
  bx('fabric', 0xe3d3b4, 1.75, F2, 4.85, 1.1, 0.013, 1.7, 0.004);
  solid(1.75, F2, 4.85, 1.1, 0.014, 1.7, { surf: 'macio', ao: false });
  planta(0.36, F2, 6.6, 0.8, 0x568a4a);
  quadro(4.518, F2 + 1.62, 4.85, -PI / 2, 0.7, 0.7, 1);

  // ================= 2º ANDAR: BANHEIRO (com caixa_areia.glb) =================
  const litterConfig = { x: 6.62, y: F2, z: 5.05, w: 0.57, d: 0.45, scale: 1.25, rotY: -PI / 2 };
  at(4.98, F2, 4.35, 1, () => {
    const l = 0xf4f4f2;
    add('gloss', lathe([[0, 0], [0.12, 0], [0.115, 0.06], [0.095, 0.18], [0.15, 0.33], [0.185, 0.38], [0.185, 0.4], [0, 0.4]], 24), l, 0, 0, 0.12, 0, 0, 0, [1, 1, 1.2]);
    add('gloss', lathe([[0, 0.4], [0.18, 0.4], [0.188, 0.415], [0.18, 0.435], [0, 0.44]], 24), l, 0, 0, 0.12, 0, 0, 0, [1, 1, 1.2]);
    bx('gloss', l, 0, 0.36, -0.2, 0.4, 0.4, 0.17, 0.04, 3);
    add('metal', cyl(0.02, 0.02, 0.012, 14), 0xffffff, 0, 0.76, -0.2);
    solid(0, 0, 0.12, 0.36, 0.44, 0.42);
    solid(0, 0, -0.2, 0.4, 0.765, 0.18);
  });
  at(7.0, F2, 3.35, 3, () => {
    bx('wood', CLARO, 0, 0.1, 0, 0.9, 0.66, 0.42, 0.012);
    for (const i of [-1, 1]) {
      bx('wood', CLARO, i * 0.22, 0.14, 0.215, 0.42, 0.58, 0.016, 0.007);
      add('metal', cyl(0.006, 0.006, 0.1, 8), 0xdedede, i * 0.05, 0.42, 0.235);
    }
    bx('granite', 0xffffff, 0, 0.76, 0, 0.96, 0.035, 0.47, 0.01, 2);
    add('gloss', lathe([[0, 0], [0.13, 0], [0.2, 0.09], [0.21, 0.12], [0.2, 0.12], [0.19, 0.1], [0.12, 0.025], [0, 0.02]], 24), 0xf6f6f4, 0, 0.795, 0.03);
    add('metal', tube([[0, 0.795, -0.16], [0, 1.02, -0.16], [0, 1.05, -0.1], [0, 1.0, -0.04]], 0.012), 0xf0f0f0);
    solid(0, 0, 0, 0.96, 0.795, 0.46);
    solid(0, 0.79, 0.03, 0.36, 0.115, 0.36, { cam: false });
    bx('wood', CLARO, 0, 1.15, -0.215, 0.84, 0.86, 0.02, 0.008);
    add('mirror', new THREE.PlaneGeometry(0.76, 0.78), 0xe8f0f2, 0, 1.58, -0.203);
  });
  at(5.35, F2, 6.25, 0, () => {
    bx('gloss', 0xf0f0ee, 0, 0, 0, 1.36, 0.06, 1.4, 0.02, 2);
    solid(0, 0, 0, 1.36, 0.06, 1.4);
    for (const [x, z, w, d] of [
      [-0.33, -0.69, 0.68, 0.012],
      [0.67, 0.12, 0.012, 1.12]
    ]) {
      const gm = new THREE.Mesh(new THREE.BoxGeometry(w, 1.9, d), mats.glass);
      gm.position.set(x, 1.02, z).applyMatrix4(M);
      group.add(gm);
      solid(x, 0.06, z, max(w, 0.03), 1.9, max(d, 0.03), { ao: false });
    }
    for (const [x, z] of [
      [0.67, -0.69],
      [0, -0.69],
      [-0.67, -0.69],
      [0.67, 0.69]
    ]) {
      bx('metal', 0xdfe2e3, x, 0.05, z, 0.025, 1.95, 0.025, 0.005);
    }
    bx('metal', 0xdfe2e3, 0, 1.98, -0.69, 1.36, 0.025, 0.025, 0.005);
    bx('metal', 0xdfe2e3, 0.67, 1.98, 0, 0.025, 0.025, 1.38, 0.005);
    add('metal', tube([[-0.66, 1.9, 0.3], [-0.5, 1.98, 0.3], [-0.4, 1.92, 0.3]], 0.012), 0xf0f0f0);
    add('metal', cyl(0.09, 0.02, 0.04, 18), 0xf0f0f0, -0.4, 1.87, 0.3);
  });
  bx('plush', 0x7fa9a0, 6.1, F2, 3.4, 0.8, 0.018, 0.5, 0.008, 2);
  solid(6.1, F2, 3.4, 0.8, 0.018, 0.5, { surf: 'macio', ao: false });
  add('glow', new THREE.SphereGeometry(0.09, 18, 12), 0xffe7c4, 6, TOP - 0.09, 4.4);
  lamps.push([6, TOP - 0.25, 4.4, 0.5]);

  // Colisor da caixa de areia rosa (modelo visual vem de public/assets/models/caixa_areia.glb)
  solid(litterConfig.x, litterConfig.y, litterConfig.z, 0.45, 0.09, 0.56, { surf: 'areia', cam: false });

  // ================= 2º ANDAR: QUARTO 2 (SOLTEIRO) =================
  at(11.4, F2, 5.75, 2, () => {
    bx('wood', CLARO, 0, 0, -1.0, 1.04, 0.95, 0.06, 0.025, 3);
    bx('wood', CLARO, 0, 0, 1.0, 1.04, 0.5, 0.05, 0.02, 2);
    bx('wood', CLARO, 0, 0.1, 0, 1.0, 0.22, 1.96, 0.02);
    add('fabric', rbox(0.98, 0.22, 1.9, 0.07, 4), 0xf1ece0, 0, 0.41, 0);
    add('fabric', rbox(1.03, 0.1, 1.4, 0.045, 4), 0x1f443d, 0, 0.488, 0.24);
    for (const x of [-0.26, 0.26]) bx('fabric', 0x17352f, x, 0.534, 0.24, 0.012, 0.006, 1.36, 0.003);
    bx('fabric', 0x17352f, 0, 0.534, 0.24, 0.98, 0.006, 0.012, 0.003);
    add('fabric', pillow(0.6, 0.18, 0.38), 0xb4cba9, 0, 0.6, -0.7, -0.25);
    for (let k = 0; k < 3; k++) {
      add('mantaF', rbox(0.8 - k * 0.02, 0.052, 0.56 - k * 0.015, 0.024, 3), 0xffffff, 0.01 * (k % 2), 0.566 + k * 0.048, 0.6, 0, 0.03 * (k - 1));
    }
    solid(0, 0.535, 0.6, 0.8, 0.155, 0.56, { surf: 'macio', cam: false });
    solid(0, 0, 0, 1.0, 0.535, 1.96, { surf: 'macio' });
    solid(0, 0, -1.0, 1.04, 0.95, 0.06);
    solid(0, 0, 1.0, 1.04, 0.5, 0.05);
    solid(0, 0.53, -0.72, 0.52, 0.11, 0.3, { surf: 'macio', cam: false, ao: false });
  });

  at(7.7, F2, 4.7, 1, () => {
    legs(1.3, 0.6, 0.72, 0.025, ESC);
    bx('wood', MAD2, 0, 0.71, 0, 1.35, 0.035, 0.62, 0.012, 2);
    bx('wood', MAD2, 0.45, 0.3, 0, 0.4, 0.41, 0.52, 0.01);
    for (const y of [0.32, 0.52]) bx('wood', MAD, 0.45, y, 0.265, 0.37, 0.17, 0.014, 0.006);
    solid(0, 0.69, 0, 1.35, 0.057, 0.62);
    solid(0.45, 0.3, 0, 0.4, 0.4, 0.52, { cam: false });
    for (const j of [-1, 1]) solid(-0.6, 0, j * 0.25, 0.05, 0.7, 0.05, { cam: false, ao: false });
    bx('gloss', 0x18181b, 0, 0.745, -0.12, 0.22, 0.012, 0.16);
    bx('gloss', 0x18181b, 0, 0.75, -0.16, 0.04, 0.18, 0.03);
    bx('gloss', 0x141417, 0, 0.88, -0.14, 0.62, 0.36, 0.025, 0.008);
    bx('glow', 0x4d7f8c, 0, 0.895, -0.1255, 0.58, 0.32, 0.002, 0.001);
    solid(0, 0.745, -0.14, 0.62, 0.5, 0.06);
    bx('paint', 0x2b2b30, 0, 0.745, 0.12, 0.42, 0.018, 0.14, 0.006);
  });

  cadeira(8.35, 4.7, 3, F2);
  armario(11.05, 2.8, 0, 1.7, 2.1, 0.55, F2, 0xc9a574, 3);
  comoda(9.35, 6.74, 2, 1.2, 0.78, 0.44, F2, 0xc9a574, 3, 2);
  bx('fabric', 0x35566b, 9.9, F2, 4.9, 1.5, 0.013, 1.5, 0.004);
  bx('fabric', 0xe2a94f, 9.9, F2 + 0.002, 4.9, 1.3, 0.013, 1.3, 0.004);
  bx('fabric', 0x35566b, 9.9, F2 + 0.004, 4.9, 1.1, 0.013, 1.1, 0.004);
  solid(9.9, F2, 4.9, 1.5, 0.015, 1.5, { surf: 'macio', ao: false });

  // Arranhador
  at(7.75, F2, 6.5, 0, () => {
    const p = 0xcdb693;
    bx('plush', p, 0, 0, 0, 0.56, 0.06, 0.5, 0.02, 2);
    solid(0, 0, 0, 0.56, 0.06, 0.5, { surf: 'macio' });
    for (const [x, z, h] of [
      [-0.17, 0.1, 0.5],
      [0.15, -0.1, 1.0]
    ]) {
      add('fabric', cyl(0.042, 0.042, h, 16), 0xc79a62, x, 0.05, z);
      for (let i = 0; i < h / 0.022; i++) add('fabric', new THREE.TorusGeometry(0.043, 0.0085, 5, 16), 0xb98a54, x, 0.07 + i * 0.022, z, PI / 2);
      solid(x, 0.06, z, 0.08, h - 0.06, 0.08, { cam: false, ao: false });
    }
    bx('plush', p, -0.13, 0.55, 0.08, 0.3, 0.05, 0.34, 0.02, 2);
    solid(-0.13, 0.55, 0.08, 0.3, 0.05, 0.34, { surf: 'macio', cam: false });
    bx('plush', p, 0.12, 1.05, -0.05, 0.34, 0.05, 0.38, 0.02, 2);
    solid(0.12, 1.05, -0.05, 0.34, 0.05, 0.38, { surf: 'macio', cam: false });
    add('plush', new THREE.SphereGeometry(0.035, 12, 10), 0xf4738f, -0.2, 0.42, 0.26);
    add('paint', cyl(0.002, 0.002, 0.12, 4), 0xffffff, -0.2, 0.43, 0.26);
  });

  solid(8.0, F2, 3.2, 0.2, 0.08, 0.2, { cam: false, ao: false });
  quadro(11.95, F2 + 1.55, 5.75, -PI / 2, 0.45, 0.45, 0);
  add('glow', new THREE.SphereGeometry(0.09, 18, 12), 0xffe0b0, 9.6, TOP - 0.09, 4.7);
  lamps.push([9.6, TOP - 0.25, 4.7, 0.25]);
  add('glow', new THREE.SphereGeometry(0.1, 18, 12), 0xffdcae, 9.1, 2.6, 2.3);
  lamps.push([9.1, 2.45, 2.3, 0.35]);

  // Meshes finais da casa
  for (const k in parts) {
    const m = new THREE.Mesh(merge(parts[k]), mats[k]);
    m.castShadow = !['glow', 'pic', 'rug', 't_sala', 't_coz', 't_ban', 't_quarto'].includes(k);
    m.receiveShadow = k !== 'glow';
    m.matrixAutoUpdate = false;
    m.name = 'house_' + k;
    group.add(m);
  }

  // Panorama de Araxá + quintal
  const cy = new THREE.Mesh(
    new THREE.CylinderGeometry(34, 34, 30, 48, 1, true),
    new THREE.MeshBasicMaterial({ map: TX.view, side: THREE.BackSide, color: new THREE.Color(2.1, 2.1, 2.05) })
  );
  cy.position.set(6, 8, 3.5);
  group.add(cy);

  const qt = new THREE.Mesh(
    new THREE.PlaneGeometry(90, 90),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.55, 0.62, 0.36) })
  );
  qt.rotation.x = -PI / 2;
  qt.position.set(6, -1.4, 3.5);
  group.add(qt);

  scene.background = new THREE.Color(1.6, 1.9, 2.2);

  windows.forEach((w, i) => {
    if (i >= NWIN) return;
    const r = w.room;
    winU.A[i].set(w.X ? w.c : w.at, w.y + w.h / 2, w.X ? w.at : w.c, w.X ? 1 : 0);
    winU.B[i].set(w.l / 2, w.h / 2, 0, 0);
    winU.R[i].set(r[0], r[1], r[2], r[3]);
  });

  // Bake 3D GI + AO
  bakeLightVolume(G, cols, struct, lamps);

  // Luzes + PMREM calibradas para preservar pelo fosco e asas semitransparentes
  const sun = new THREE.DirectionalLight(0xffe0b8, 5.2);
  const ctr = V(6, 2.8, 3.5);
  sun.position.copy(ctr).addScaledVector(SUN_DIR, -14);
  sun.target.position.copy(ctr);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(isMobile ? 1024 : 2048);
  Object.assign(sun.shadow.camera, { left: -8.2, right: 8.2, top: 6, bottom: -6, near: 2, far: 26 });
  sun.shadow.bias = -0.0005;
  sun.shadow.normalBias = 0.022;
  sun.shadow.radius = 2;

  const hemi = new THREE.HemisphereLight(0xdce8f8, 0x7d6552, 1.35);
  const fillLight = new THREE.DirectionalLight(0xc2d8ee, 0.9);
  fillLight.position.set(1, 5.2, 8.5);
  group.add(sun, sun.target, hemi, fillLight);

  const envScene = new THREE.Scene();
  const addEnvBox = (x, y, z, w, h, d, c) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide }));
    m.position.set(x, y, z);
    envScene.add(m);
  };
  addEnvBox(0, 0, 0, 10, 6, 10, new THREE.Color(0.38, 0.34, 0.3));
  addEnvBox(0, -2.95, 0, 9.8, 0.05, 9.8, new THREE.Color(0.24, 0.18, 0.14));
  addEnvBox(0, 2.95, 0, 9.8, 0.05, 9.8, new THREE.Color(0.6, 0.58, 0.55));
  addEnvBox(-4.9, 0.4, 0, 0.05, 2.4, 3.4, new THREE.Color(5.5, 5.8, 6.2));
  addEnvBox(0, 0.4, 4.9, 3.4, 2.4, 0.05, new THREE.Color(6.2, 5.8, 5.0));
  addEnvBox(4.9, -0.6, -1, 0.05, 1.8, 2, new THREE.Color(0.8, 0.5, 0.35));
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(envScene, 0.02).texture;
  scene.environment = envTex;
  pmrem.dispose();

  // Feixes de sol volumétricos + poeira flutuante
  const shafts = createSunShafts(group, windows, G, F2, isMobile);

  // Objetos soltos com física (canecas, copos, novelos, almofadas)
  const props = [];
  const addProp = (x, y, z, r, hy, kind, som, geos) => {
    const m = new THREE.Mesh(
      merge(geos.map((g) => ({ m: new THREE.Matrix4(), ...g }))),
      mats[geos[0].mat || 'gloss']
    );
    m.castShadow = m.receiveShadow = true;
    group.add(m);
    props.push({
      m,
      o: [x, y, z],
      p: V(x, y + hy, z),
      v: V(0, 0, 0),
      q: m.quaternion,
      w: V(0, 0, 0),
      r,
      hy,
      kind,
      som,
      sleep: true,
      still: 0
    });
  };
  const caneca = (c) => [
    { geo: lathe([[0, 0], [0.034, 0], [0.04, 0.008], [0.042, 0.085], [0.037, 0.085], [0.034, 0.012], [0, 0.01]], 18).translate(0, -0.043, 0), col: c },
    { geo: new THREE.TorusGeometry(0.024, 0.006, 8, 14).translate(0.05, 0, 0), col: c }
  ];
  const copo = (c) => [{ geo: lathe([[0, 0], [0.028, 0], [0.036, 0.1], [0.032, 0.1], [0.026, 0.008], [0, 0.008]], 18).translate(0, -0.05, 0), col: c }];
  const la = (c) => {
    const l = [{ geo: new THREE.SphereGeometry(0.058, 16, 12), col: c, mat: 'fabric' }];
    for (let i = 0; i < 16; i++) {
      const g = new THREE.TorusGeometry(0.057, 0.0042, 5, 22);
      g.rotateX(rr(0, PI));
      g.rotateY(rr(0, PI));
      l.push({ geo: g, col: col3(c).multiplyScalar(rr(0.8, 1.25)) });
    }
    return l;
  };
  const alm = (c) => [{ geo: pillow(0.42, 0.17, 0.42), col: c, mat: 'fabric' }];

  addProp(2.55, 0.435, 3.75, 0.043, 0.043, 'cil', 'clink', caneca(0xf2ead9));
  addProp(2.3, 0.435, 4.45, 0.043, 0.043, 'cil', 'clink', caneca(0x7fa9a0));
  addProp(8.75, 0.765, 4.2, 0.036, 0.05, 'cil', 'clink', copo(0xa9cfd6));
  addProp(9.75, 0.765, 4.85, 0.043, 0.043, 'cil', 'clink', caneca(0xf4738f));
  addProp(8.5, 0.765, 4.8, 0.043, 0.043, 'cil', 'clink', caneca(0xf2ead9));
  addProp(11.65, 0.9, 2.95, 0.036, 0.05, 'cil', 'clink', copo(0xcfe3c0));
  addProp(0.6, 0.485, 3.45, 0.09, 0.085, 'chato', 'thud', alm(0xe2a94f));
  addProp(0.6, 0.485, 4.8, 0.09, 0.085, 'chato', 'thud', alm(0xf1e2cf));
  addProp(4.3, 0, 2.6, 0.06, 0.06, 'bola', 'thud', la(0xf4738f));
  addProp(10.3, F2 + 0.015, 4.3, 0.06, 0.06, 'bola', 'thud', la(0xe2a94f));
  addProp(4.77, F2 + 0.765, 4.35, 0.05, 0.05, 'cil', 'thud', [
    { geo: cyl(0.05, 0.05, 0.1, 18).translate(0, -0.05, 0), col: 0xf7f5ef, mat: 'paint' },
    { geo: cyl(0.019, 0.019, 0.102, 12).translate(0, -0.051, 0), col: 0x9a7a58 }
  ]);
  addProp(7.08, F2 + 0.795, 3.0, 0.032, 0.085, 'cil', 'thud', [
    { geo: lathe([[0, 0], [0.03, 0], [0.032, 0.01], [0.032, 0.12], [0.012, 0.14], [0.012, 0.17], [0, 0.17]], 18).translate(0, -0.085, 0), col: 0x5f8f98 }
  ]);
  addProp(7.62, F2 + 0.747, 5.2, 0.038, 0.05, 'cil', 'clink', [
    { geo: lathe([[0, 0], [0.036, 0], [0.038, 0.1], [0.033, 0.1], [0.031, 0.01], [0, 0.01]], 18).translate(0, -0.05, 0), col: 0xe2a94f },
    ...[0, 1, 2].map((i) => ({
      geo: cyl(0.004, 0.004, 0.15, 6).rotateZ((i - 1) * 0.17).translate((i - 1) * 0.012, -0.04, (i % 2) * 0.01),
      col: [0xb8403a, 0x2f5d73, 0x4d7447][i]
    }))
  ]);
  addProp(1.7, F2 + 0.82, 6.72, 0.06, 0.075, 'cil', 'clink', [
    { geo: lathe([[0, 0], [0.04, 0], [0.06, 0.05], [0.05, 0.1], [0.028, 0.13], [0.034, 0.15]], 18).translate(0, -0.075, 0), col: 0x4d7f8c }
  ]);

  const _ax = V();
  const _tq = new THREE.Quaternion();

  const kickProp = (o, x, y, z) => {
    o.v.x += x;
    o.v.y += y;
    o.v.z += z;
    o.w.set(z * 9, rr(-4, 4), -x * 9);
    o.sleep = false;
    o.still = 0;
  };

  const resetProps = () => {
    for (const o of props) {
      o.p.set(o.o[0], o.o[1] + o.hy, o.o[2]);
      o.v.set(0, 0, 0);
      o.w.set(0, 0, 0);
      o.q.identity();
      o.sleep = true;
      o.m.position.copy(o.p);
      o.m.visible = true;
    }
  };

  const stepProps = (dt, me, audio) => {
    for (const o of props) {
      const dx = o.p.x - me.p.x;
      const dz = o.p.z - me.p.z;
      const d = hypot(dx, dz) || 1e-3;
      const dy = o.p.y - me.p.y;
      const al = me.hw + 0.02 + o.r;
      if (d < al && dy > -0.04 && dy < 0.38) {
        const s = hypot(me.v.x, me.v.z);
        if (s > 0.25 || !o.sleep) {
          const k = max(0.5, s * 0.75) * (0.62 + 0.38 * me.g.peso);
          if (o.sleep && o.som === 'clink' && s > 0.6) audio?.clink();
          o.sleep = false;
          o.still = 0;
          o.v.x = lerp(o.v.x, (dx / d) * k, 0.35);
          o.v.z = lerp(o.v.z, (dz / d) * k, 0.35);
          if (o.v.y < 0.3) o.v.y += 0.25;
        }
        o.p.x = me.p.x + (dx / d) * al;
        o.p.z = me.p.z + (dz / d) * al;
      }
      if (!o.sleep) {
        o.v.y -= GRAVITY * dt;
        o.p.addScaledVector(o.v, dt);
        let ct = false;
        for (const c of cols) {
          const qx = clamp(o.p.x, c.x0, c.x1);
          const qy = clamp(o.p.y, c.y0, c.y1);
          const qz = clamp(o.p.z, c.z0, c.z1);
          let nx = o.p.x - qx;
          let ny = o.p.y - qy;
          let nz = o.p.z - qz;
          let l = hypot(nx, ny, nz);
          if (l >= o.r) continue;
          if (l < 1e-5) {
            ny = 1;
            nx = nz = 0;
            o.p.y = c.y1 + o.r;
            l = 1;
          } else {
            const k = (o.r - l) / l;
            o.p.x += nx * k;
            o.p.y += ny * k;
            o.p.z += nz * k;
          }
          nx /= l;
          ny /= l;
          nz /= l;
          const vn = o.v.x * nx + o.v.y * ny + o.v.z * nz;
          if (vn < 0) {
            if (vn < -1.1) o.som === 'clink' ? audio?.clink() : audio?.thud();
            const e = vn < -0.6 ? (o.kind === 'chato' ? 1.12 : 1.38) : 1;
            o.v.x -= nx * vn * e;
            o.v.y -= ny * vn * e;
            o.v.z -= nz * vn * e;
          }
          if (ny > 0.5) {
            ct = true;
            const f = exp(-dt * (o.kind === 'bola' ? 0.9 : c.surf === 'macio' ? 6 : 2.4));
            o.v.x *= f;
            o.v.z *= f;
            o.w.set(o.v.z / o.r, o.w.y * f, -o.v.x / o.r);
          }
        }
        const wl = o.w.length();
        if (wl > 0.01 && o.kind !== 'chato') {
          _tq.setFromAxisAngle(_ax.copy(o.w).divideScalar(wl), wl * dt);
          o.q.premultiply(_tq).normalize();
        }
        if (ct && o.kind !== 'bola') {
          _ax.set(0, 1, 0).applyQuaternion(o.q);
          const alvo = o.kind === 'cil' ? _ax.clone().setY(0).normalize() : V(0, 1, 0);
          if (alvo.lengthSq() < 0.1) alvo.set(1, 0, 0);
          _tq.setFromUnitVectors(_ax, alvo);
          o.q.premultiply(new THREE.Quaternion().slerp(_tq, 1 - exp(-dt * 9)));
        }
        if (ct && o.v.lengthSq() < 0.004) {
          o.still = (o.still || 0) + dt;
          if (o.still > 0.4) o.sleep = true;
        } else {
          o.still = 0;
        }
        if (o.p.y < -2) {
          o.p.set(o.o[0], o.o[1] + o.hy, o.o[2]);
          o.v.set(0, 0, 0);
        }
      }
      o.m.position.copy(o.p);
    }
  };

  // Spawns das 15 baratas: 12 comuns + 3 aladas (big=1)
  const spawns = [
    [3.6, 0, 5.6, 0, 0],
    [5.75, 0, 3.75, 0, 1],
    [0.75, 0.49, 4.1, 0, 0],
    [2.6, 0, 1.6, 0, 1],
    [8.0, 0, 1.6, 0, 0],
    [9.4, 0.77, 4.6, 0, 0],
    [10.6, 0.91, 0.35, 0, 0],
    [10.9, 0, 6.2, 1, 0],
    [8.4, F2, 1.75, 0, 0],
    [3.7, F2 + 0.56, 4.7, 0, 0],
    [1.4, F2, 5.6, 1, 0],
    [5.15, F2, 5.2, 0, 1],
    [6.0, F2, 3.0, 0, 0],
    [11.35, F2 + 0.55, 5.85, 0, 0],
    [9.3, F2, 5.4, 1, 0]
  ];

  // Itens reais .GLB (caixa_areia.glb, tigela.glb, petisco.glb)
  const items = {
    litter: litterConfig,
    bowls: [
      { x: 11.62, y: 0.008, z: 5.1, scale: 1.15 },
      { x: 11.25, y: 0.008, z: 5.1, scale: 1.15 },
      { x: 8.0, y: F2 + 0.002, z: 3.2, scale: 1.15 }
    ],
    treats: [
      [3.4, 0, 2.2],
      [1.0, 0, 6.6],
      [5.7, 0, 1.9],
      [2.45, 0.435, 4.1],
      [7.4, 0, 5.9],
      [9.1, 0.765, 4.95],
      [8.1, 0.9, 0.35],
      [10.8, 0, 3.3],
      [0.7, F2, 0.9],
      [10.9, F2, 1.7],
      [3.3, F2 + 0.555, 4.4],
      [4.2, F2, 6.6],
      [5.0, F2, 3.0],
      [8.0, F2, 5.7],
      [9.4, F2 + 0.78, 6.74],
      [7.87, F2 + 1.1, 6.45]
    ]
  };

  return {
    meta: LEVEL1_META,
    group,
    cols,
    struct,
    props,
    spawns,
    items,
    start: [3.0, 0.02, 3.2],
    startYaw: 1.2,
    stagePos: [2.45, 0.4351, 4.12],
    mureta: MUR,
    lights: { sun, hemi, fillLight },
    rua: { cy: cy.material.color, qt: qt.material.color },
    shafts,
    envTex,
    kickProp,
    resetProps,
    stepProps,
    dispose() {
      scene.remove(group);
      envTex?.dispose();
    }
  };
}

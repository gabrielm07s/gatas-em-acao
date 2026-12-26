import * as THREE from 'three';
import { PI, TAU, V, lerp, setSeed, rr, sin, cos, abs, min, max, hypot, atan2, floor } from '../core/math.js';
import { drape, quilt, cushion, fringe } from './textiles.js';
import { decorateWalls, handrail, bathroomDetails, bathroomMirror } from './fixtures.js';
import { sink, stove, fridge } from './kitchenDetails.js';
import { createProps } from '../entities/props.js';
import { rbox, pillow, lathe, cyl, tube, merge, depthPrepass, indexFloors } from './geometry.js';
import { SUN_DIR } from '../shaders/materialPatch.js';
import { createSunShafts } from '../shaders/sunShaftShader.js';
import { createWindowUniforms, NWIN } from '../shaders/tileShader.js';
import { makeTextures } from './textures.js';
import { makeMaterials } from './materials.js';
import { bakeLightVolume } from './indirectLighting.js';

export const LEVEL1_META = {
  id: 'level1_casa_araxa',
  nome: 'Fase 1 — Casa de Dois Andares (Araxá)',
  subtitulo: 'Sobrado da Área 2 de Araxá',
  floor2Y: 2.9,
  bounds: { w: 12, d: 7, top: 5.6, floor2Y: 2.9, stairwell: { x0: 1.2, x1: 5.65, z1: 1.15 } }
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

const col3 = (h) => new THREE.Color(h);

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
      X
        ? solid(c, yb, at_, l, h, TH, { ao: false, barrier: true })
        : solid(at_, yb, c, TH, h, l, { ao: false, barrier: true });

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
        add(
          'wood',
          r,
          ESC,
          X ? c - l * 0.7 : of,
          yb + h + 0.11,
          X ? of : c + l * 0.7,
          X ? 0 : -PI / 2,
          0,
          X ? -PI / 2 : 0
        );
      }
      windows.push({ X, at: at_, c, l, y: yb, h, inn, room: o.room });
    } else {
      for (const s of [-1, 1]) {
        F('wood', MAD, c + s * (l / 2 - 0.015), y, 0.05, o.y1, TH + 0.05);
        F('wood', MAD2, c + s * (l / 2 + 0.026), y, 0.048, o.y1 + 0.054, TH + 0.032);
      }
      F('wood', MAD2, c, y + o.y1 + 0.02, l + 0.1, 0.036, TH + 0.031);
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
          if (X && at_ < 0 && y0 === F2 && s > 0) {
            bx('wood', MAD2, hx0 / 2, y0, o, hx0, 0.075, 0.014, 0.004);
            bx('wood', MAD2, (W + hx1) / 2, y0, o, W - hx1, 0.075, 0.014, 0.004);
          } else if (X) bx('wood', MAD2, c, y0, o, l, 0.075, 0.014, 0.004);
          else bx('wood', MAD2, o, y0, c, 0.014, 0.075, l, 0.004);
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
      for (const j of [-1, 1])
        add(mat, cyl(r * 0.75, r, h, 10), col, i * (w / 2 - r * 1.6), 0, j * (d / 2 - r * 1.6));
    }
  };

  const handle = (x, y, z, h) => {
    add(
      'steel',
      tube(
        [
          [x, y, z - 0.008],
          [x, y, z + 0.023],
          [x, y + 0.018, z + 0.031],
          [x, y + h - 0.018, z + 0.031],
          [x, y + h, z + 0.023],
          [x, y + h, z - 0.008]
        ],
        0.007,
        14,
        6
      ),
      0xe1d1af
    );
  };

  function cadeira(x, z, r, y = 0) {
    at(x, y, z, r, () => {
      legs(0.44, 0.44, 0.43, 0.02, MAD);
      bx('wood', MAD2, 0, 0.42, 0, 0.44, 0.035, 0.44, 0.012);
      add('fabric', pillow(0.423, 0.055, 0.389, 0.35), 0xc98a4b, 0, 0.455, 0.008);
      for (const s of [-1, 1]) {
        add('wood', cyl(0.017, 0.022, 0.507, 10), MAD, s * 0.19, 0.44, -0.19, -0.17);
        for (const j of [-1, 1]) solid(s * 0.188, 0, j * 0.188, 0.034, 0.4, 0.034, { cam: false, ao: false });
      }
      for (let i = 0; i < 3; i++) {
        const height = 0.59 + i * 0.127;
        add(
          'wood',
          rbox(0.383, i === 2 ? 0.081 : 0.048, 0.023, 0.01, 2),
          MAD2,
          0,
          height,
          -0.19 - (height - 0.44) * 0.17,
          -0.17
        );
      }
      solid(0, 0.4, 0, 0.44, 0.082, 0.44, { surf: 'macio', cam: false });
      solid(0, 0.48, -0.237, 0.42, 0.46, 0.077, { surf: 'madeira', cam: false });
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
        handle(px + (i % 2 ? -1 : 1) * (pw / 2 - 0.05), h * 0.43, d / 2 + 0.024, 0.21);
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
      solid(0, 0, 0, w + 0.03, h, d + 0.02, { surf: 'madeira' });
    });
  }

  const livro = (x, y, z, c, r = 0) => {
    add('paint', rbox(0.2, 0.028, 0.14, 0.005), c, x, y + 0.014, z, 0, r);
    add('paint', rbox(0.192, 0.02, 0.142, 0.002), 0xf1e8d6, x + 0.006, y + 0.014, z, 0, r);
  };

  function planta(x, y, z, h, col = 0x5a8a45, n = 14, pot = 0xb35f3c) {
    at(x, y, z, 0, () => {
      add(
        'paint',
        lathe([
          [0, 0],
          [0.13, 0],
          [0.17, 0.24],
          [0.185, 0.24],
          [0.185, 0.28],
          [0.155, 0.28],
          [0.15, 0.24],
          [0, 0.24]
        ]),
        pot
      );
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
    add(
      'gloss',
      lathe([
        [0, 0],
        [0.07, 0],
        [0.075, 0.02],
        [0.03, 0.05],
        [0.05, 0.12],
        [0.02, 0.2],
        [0.012, 0.24],
        [0, 0.24]
      ]),
      0x7fa9a0,
      x,
      y,
      z
    );
    add(
      'glow',
      lathe(
        [
          [0.12, 0.22],
          [0.075, 0.38]
        ],
        22
      ),
      0xffc98a,
      x,
      y,
      z
    );
    solid(x, y, z, 0.13, 0.36, 0.13, { cam: false });
  }

  const quadro = (x, y, z, ry, w, h, i) => {
    const fx = sin(ry);
    const fz = cos(ry);
    add('wood', rbox(w + 0.06, h + 0.06, 0.025, 0.006), ESC, x, y, z, 0, ry);
    const g = new THREE.PlaneGeometry(w, h);
    const u = g.attributes.uv;
    for (let k = 0; k < 4; k++) u.setX(k, (0.005 + u.getX(k) * 0.99 + i) / 8);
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

  const hx0 = LEVEL1_META.bounds.stairwell.x0;
  const hx1 = LEVEL1_META.bounds.stairwell.x1;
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
    struct.push(solid(0, 0, 0, 0.9, 2.12, TH, { wall: true }));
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
    add('steel', new THREE.BoxGeometry(0.012, 0.008, hz - 0.04), 0x625748, x + 0.059, h + 0.002, hz / 2);
    bx('wood', MAD2, x + run / 2, h, 0.012, run + 0.012, 0.11, 0.024, 0.004);
    bx('wood', MAD2, x + 0.006, h - rise, 0.012, 0.014, rise + 0.11, 0.024, 0.004);
    const c = solid(x + run / 2, 0, hz / 2, run, h, hz);
    solid(x + run / 2, h, hz - 0.046, run, 0.9, 0.04, { barrier: true, ao: false, cam: false });
    struct.push({ ...c, y0: 0 });
    c.step = true;
    add('wood', cyl(0.011, 0.013, 0.86, 8), ESC, x + run / 2, h, hz - 0.05);
  }
  const ang = atan2(rise, run);
  const rl = (n * run) / cos(ang);
  add(
    'wood',
    rbox(rl + 0.1, 0.055, 0.075, 0.02, 2),
    ESC,
    x0 + (n * run) / 2 + run / 2,
    (n * rise) / 2 + rise / 2 + 0.88,
    hz - 0.05,
    0,
    0,
    ang
  );
  handrail(add, x0, run, rise, n);
  bx('wood', ESC, x0 + 0.02, 0, hz - 0.05, 0.08, 1.12, 0.08, 0.012);
  add('wood', new THREE.SphereGeometry(0.055, 16, 12), ESC, x0 + 0.02, 1.16, hz - 0.05);

  const rail = (xa, za, xb, zb) => {
    const l = hypot(xb - xa, zb - za);
    const X = abs(xb - xa) > 0.01;
    const k = floor(l / 0.115);
    bx(
      'wood',
      ESC,
      (xa + xb) / 2,
      F2 + 0.84,
      (za + zb) / 2,
      X ? l + 0.06 : 0.07,
      0.05,
      X ? 0.07 : l + 0.06,
      0.018,
      2
    );
    for (let i = 0; i <= k; i++)
      add('wood', cyl(0.011, 0.011, 0.84, 7), ESC, lerp(xa, xb, i / k), F2, lerp(za, zb, i / k));
    solid((xa + xb) / 2, F2, (za + zb) / 2, X ? l : 0.05, 0.89, X ? 0.05 : l, {
      cam: false,
      ao: false,
      barrier: true
    });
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
      cushion(add, 'fabric', c2, i * 0.63, 0.39, 0.09, 0.62, 0.15, 0.72);
      cushion(add, 'fabric', c2, i * 0.63, 0.667, -0.25, 0.622, 0.47, 0.21, true);
      for (const s of [-1, 1])
        add('fabric', new THREE.SphereGeometry(0.017, 10, 6), c, i * 0.63 + s * 0.132, 0.69, -0.129);
    }
    bx('fabric', c, 0, 0.2, -0.4, 2.3, 0.62, 0.16, 0.06, 3);
    for (const i of [-1, 1]) bx('fabric', c, i * 1.05, 0.1, 0.02, 0.22, 0.53, 0.9, 0.09, 4);
    add(
      'throw',
      drape(
        0.53,
        [
          [0.61, 0.504],
          [0.85, 0.514],
          [0.919, 0.601],
          [0.994, 0.66],
          [1.09, 0.659],
          [1.163, 0.611],
          [1.183, 0.524],
          [1.19, 0.171]
        ],
        6,
        0.012
      ),
      0xdfa461,
      0,
      0,
      0.15,
      0,
      -PI / 2
    );
    solid(0, 0, 0.05, 1.9, 0.485, 0.9, { surf: 'macio' });
    solid(0, 0, -0.36, 2.3, 0.898, 0.24, { surf: 'macio' });
    for (const i of [-1, 1]) solid(i * 1.05, 0, 0.02, 0.22, 0.63, 0.9, { surf: 'macio' });
  });

  at(2.55, 0, 6.05, 2, () => {
    const c = 0x9c6338;
    legs(0.8, 0.8, 0.1, 0.028, ESC);
    bx('leather', c, 0, 0.09, 0, 0.86, 0.26, 0.82, 0.06, 3);
    cushion(add, 'leather', c, 0, 0.392, 0.08, 0.585, 0.137, 0.62);
    cushion(add, 'leather', c, 0, 0.662, -0.3, 0.63, 0.55, 0.205, true);
    for (const i of [-1, 1]) bx('leather', c, i * 0.36, 0.1, 0.02, 0.16, 0.5, 0.8, 0.07, 4);
    solid(0, 0, 0.05, 0.6, 0.48, 0.76, { surf: 'macio' });
    solid(0, 0, -0.32, 0.84, 0.93, 0.2, { surf: 'macio' });
    for (const i of [-1, 1]) solid(i * 0.36, 0, 0.02, 0.16, 0.61, 0.8, { surf: 'macio' });
  });

  const tp = new THREE.PlaneGeometry(2.6, 1.9);
  tp.rotateX(-PI / 2);
  add('rug', tp, 0xffffff, 2.75, 0.014, 4.1);
  bx('fabric', 0xd8c49c, 2.75, 0, 4.1, 2.66, 0.012, 1.94, 0.004);
  fringe(add, 2.75, 0.004, 4.1, 2.65, 1.92);
  solid(2.75, 0, 4.1, 2.6, 0.013, 1.9, { surf: 'macio', ao: false });

  at(2.45, 0, 4.1, 1, () => {
    legs(1.1, 0.6, 0.4, 0.028, MAD);
    bx('wood', MAD2, 0, 0.39, 0, 1.1, 0.045, 0.6, 0.016, 2);
    bx('wood', MAD2, 0, 0.14, 0, 0.98, 0.02, 0.48, 0.008);
    livro(-0.3, 0.435, 0.06, 0x9c3d33, 0.2);
    livro(-0.31, 0.463, 0.06, 0x2f5d73, -0.12);
    bx('wood', MAD, 0, 0.369, 0, 1.046, 0.028, 0.551, 0.009, 2);
    solid(0, 0, 0, 1.1, 0.435, 0.6, { surf: 'madeira' });
  });

  at(6.28, 0, 4.55, 3, () => {
    bx('wood', MAD2, 0, 0.06, 0, 2.1, 0.44, 0.42, 0.014, 2);
    bx('wood', ESC, 0, 0, 0, 2, 0.07, 0.36);
    for (const i of [-1, 0, 1]) {
      bx('wood', i ? MAD : ESC, i * 0.69, 0.11, 0.206, 0.66, 0.34, 0.018, 0.008);
      if (i) add('metal', cyl(0.007, 0.007, 0.16, 8), 0xd8c08a, i * 0.45, 0.2, 0.225);
    }
    bx('wood', CLARO, 0, 0.48, 0, 2.125, 0.025, 0.434, 0.009, 2);
    solid(0, 0, 0, 2.1, 0.505, 0.42, { surf: 'madeira' });
    for (const i of [-1, 1]) {
      const x = i * 0.84;
      add(
        'gloss',
        lathe(
          [
            [0, 0],
            [0.064, 0],
            [0.087, 0.1],
            [0.063, 0.15],
            [0.064, 0.168],
            [0.054, 0.168],
            [0.052, 0.144],
            [0, 0.143]
          ],
          18
        ),
        i < 0 ? 0x7ba499 : 0xd0a567,
        x,
        0.505,
        0
      );
      for (let j = 0; j < 9; j++) {
        const leaf = pillow(0.04, 0.018, 0.16, 0.83);
        leaf.translate(0, 0, 0.053);
        leaf.rotateX(-0.38 - (0.64 * (j % 3)) / 3);
        add('leaf', leaf, j % 2 ? 0x438555 : 0x77984b, x, 0.655, 0, 0, j * 2.4);
      }
    }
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
    add(
      'metal',
      lathe([
        [0, 0],
        [0.14, 0],
        [0.14, 0.015],
        [0.015, 0.03],
        [0.012, 1.45],
        [0, 1.45]
      ]),
      0x9a8a6a
    );
    add(
      'glow',
      lathe(
        [
          [0.2, 1.36],
          [0.12, 1.62]
        ],
        24
      ),
      0xffcf96
    );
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
    bx('paint', 0x474440, x, 0.08, -0.01, w, 0.595, 0.54, 0.006);
    bx('paint', 0x6b635c, x, 0.675, 0.27, w, 0.19, 0.022, 0.004);
    bx('paint', BR, x, 0.675, -0.27, w, 0.185, 0.031, 0.006);
    bx('paint', 0x3b3734, x, 0, -0.03, w, 0.09, 0.5);
    bx('paint', BR, x, 0.1, 0.288, w - 0.014, 0.74, 0.02, 0.008);
    bx('paint', 0xd9d1bd, x, 0.16, 0.3, w - 0.13, 0.62, 0.008, 0.004);
    handle(x + w * 0.36, 0.61, 0.305, 0.158);
  };
  at(0, 0, 0.3, 0, () => {
    for (const x of [7.75, 8.25, 8.75]) modulo(x, 0.5);
    for (const x of [9.9, 10.4, 10.9]) modulo(x, 0.5);
    bx('granite', 0xffffff, 8.24, 0.86, 0, 1.5, 0.04, 0.62, 0.01, 2);
    bx('granite', 0xffffff, 10.825, 0.86, 0, 2.35, 0.04, 0.62, 0.01, 2);
    solid(8.24, 0, 0, 1.5, 0.9, 0.6);
    solid(10.825, 0, 0, 2.35, 0.9, 0.6);

    stove(add, bx, solid);
    fridge(add, bx, solid, handle);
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
    handle(x + w * 0.36, 1.57, 0.348, 0.14);
    solid(x, 1.5, 0.17, w + 0.02, 0.7, 0.34);
  }
  add(
    'gloss',
    lathe(
      [
        [0.3, 1.52],
        [0.3, 1.56],
        [0.1, 1.78],
        [0.09, 2.7]
      ],
      4
    ),
    0xcfd2d3,
    9.32,
    0,
    0.24,
    0,
    PI / 4
  );
  solid(9.32, 1.52, 0.2, 0.5, 0.3, 0.36);

  at(11.7, 0, 0, 3, () => {
    for (const z of [0.92, 1.42, 1.92, 2.42, 2.92]) modulo(z, 0.5);
    sink(add, bx, solid);
  });

  // Filtro de barro
  at(11.62, 0.9, 0.36, 0, () => {
    add(
      'paint',
      lathe([
        [0, 0],
        [0.12, 0],
        [0.13, 0.02],
        [0.13, 0.24],
        [0.135, 0.26],
        [0.13, 0.28],
        [0.13, 0.46],
        [0.12, 0.48],
        [0.04, 0.5],
        [0.03, 0.53],
        [0, 0.535]
      ]),
      0xb5623c
    );
    add('metal', cyl(0.012, 0.012, 0.05, 8), 0xeeeeee, -0.09, 0.05, 0.1, PI / 2, -0.7);
    solid(0, 0, 0, 0.26, 0.5, 0.26, { cam: false });
  });
  add(
    'gloss',
    lathe([
      [0, 0],
      [0.05, 0],
      [0.052, 0.2],
      [0.03, 0.25],
      [0.03, 0.29],
      [0, 0.29]
    ]),
    0xb8403a,
    8.05,
    0.9,
    0.2
  );
  solid(8.05, 0.9, 0.2, 0.1, 0.28, 0.1, { cam: false });

  // Mesa de jantar + Queijo Canastra
  at(9.1, 0, 4.55, 0, () => {
    legs(1.7, 0.95, 0.73, 0.035, MAD);
    bx('wood', CLARO, 0, 0.72, 0, 1.75, 0.04, 1.0, 0.018, 2);
    bx('fabric', 0xf0e4cd, 0, 0.7605, 0, 0.42, 0.004, 1.02, 0.002);
    bx('wood', MAD2, 0, 0.683, 0, 1.67, 0.042, 0.92, 0.01, 2);
    solid(0, 0.683, 0, 1.75, 0.082, 1, { surf: 'madeira' });
    for (const i of [-1, 1])
      for (const j of [-1, 1]) solid(i * 0.79, 0, j * 0.42, 0.07, 0.7, 0.07, { cam: false, ao: false });
    bx('wood', MAD2, 0.52, 0.765, -0.05, 0.34, 0.018, 0.24, 0.008, 2);
    add(
      'paint',
      lathe(
        [
          [0, 0],
          [0.085, 0],
          [0.098, 0.02],
          [0.098, 0.05],
          [0.085, 0.068],
          [0, 0.07]
        ],
        26
      ),
      0xe9c26a,
      0.5,
      0.783,
      -0.05
    );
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
    add(
      'gloss',
      lathe([
        [0, 0],
        [0.15, 0],
        [0.17, 0.42],
        [0.175, 0.44],
        [0.16, 0.46],
        [0, 0.5]
      ]),
      0xcfd3d4
    );
    solid(0, 0, 0, 0.32, 0.47, 0.32);
  });
  quadro(6.69, 1.65, 5.0, PI / 2, 0.5, 0.5, 0);

  // ================= 2º ANDAR: CORREDOR =================
  comoda(9.6, 0.24, 0, 1.1, 0.78, 0.36, F2, MAD2, 2, 2);
  add(
    'gloss',
    lathe([
      [0, 0],
      [0.05, 0],
      [0.09, 0.09],
      [0.05, 0.2],
      [0.035, 0.26],
      [0.05, 0.28]
    ]),
    0x4d7f8c,
    9.9,
    F2 + 0.78,
    0.24
  );
  solid(9.9, F2 + 0.78, 0.24, 0.16, 0.28, 0.16, { cam: false });
  bx('fabric', 0x8a3f3a, 8.6, F2, 1.72, 3.4, 0.012, 0.62, 0.003);
  bx('fabric', 0xd9c08c, 8.6, F2 + 0.002, 1.72, 3.3, 0.012, 0.5, 0.003);
  solid(8.6, F2, 1.72, 3.4, 0.013, 0.62, { surf: 'macio', ao: false });
  quadro(8.0, F2 + 1.5, 0.012, 0, 0.45, 0.45, 1);
  quadro(7.35, F2 + 1.5, 0.012, 0, 0.45, 0.45, 0);
  planta(11.6, F2, 2.0, 0.6, 0x4f8350);

  // ================= 2º ANDAR: QUARTO 1 (CASAL) =================
  at(3.5, F2, 4.85, 3, () => {
    bx('wood', MAD, 0, 0, -1.02, 1.66, 1.1, 0.07, 0.025, 3);
    bx('wood', MAD2, 0, 0.45, -0.98, 1.4, 0.5, 0.03, 0.015);
    bx('wood', MAD, 0, 0.06, 0, 1.6, 0.24, 2.04, 0.02, 2);
    add('fabric', rbox(1.54, 0.24, 1.96, 0.07, 4), 0xf3ede2, 0, 0.4, 0);
    add('quilt', quilt(1.53, 1.326, 0.24), 0xb76655, 0, 0.556, -0.35);
    add(
      'throw',
      drape(
        1.59,
        [
          [-0.464, 0.557],
          [-0.407, 0.585],
          [-0.28, 0.577],
          [-0.24, 0.568]
        ],
        9,
        0.007
      ),
      0xffe8d4
    );
    add('quilt', quilt(1.575, 0.46, 0.27), 0x86aca2, 0, 0.586, 0.432);
    bx('fabric', 0xf2ebdf, 0, 0.503, -0.648, 1.552, 0.05, 0.587, 0.02, 3);
    for (const i of [-1, 1])
      add('fabric', pillow(0.6, 0.2, 0.4), i > 0 ? 0xfbf6ec : 0xf1e2cf, i * 0.37, 0.62, -0.72, -0.28);
    solid(0, 0, 0, 1.6, 0.555, 2.04, { surf: 'macio' });
    solid(0, 0, -1.02, 1.66, 1.1, 0.07);
    for (const i of [-1, 1])
      solid(i * 0.37, 0.55, -0.75, 0.52, 0.12, 0.3, { surf: 'macio', cam: false, ao: false });
  });
  solid(2.84, F2 + 0.55, 4.85, 0.456, 0.04, 1.6, { surf: 'macio', cam: false });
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
  const litterConfig = { x: 6.62, y: F2 + 0.009, z: 5.05, w: 0.57, d: 0.45, scale: 1.25, rotY: -PI / 2 };
  at(4.98, F2, 4.35, 1, () => {
    const l = 0xf4f4f2;
    add(
      'gloss',
      lathe(
        [
          [0, 0],
          [0.12, 0],
          [0.115, 0.06],
          [0.095, 0.18],
          [0.15, 0.33],
          [0.185, 0.38],
          [0.185, 0.4],
          [0, 0.4]
        ],
        24
      ),
      l,
      0,
      0,
      0.12,
      0,
      0,
      0,
      [1, 1, 1.2]
    );
    add(
      'gloss',
      lathe(
        [
          [0, 0.4],
          [0.18, 0.4],
          [0.188, 0.415],
          [0.18, 0.435],
          [0, 0.44]
        ],
        24
      ),
      l,
      0,
      0,
      0.12,
      0,
      0,
      0,
      [1, 1, 1.2]
    );
    bx('gloss', l, 0, 0.36, -0.2, 0.4, 0.4, 0.17, 0.04, 3);
    add('metal', cyl(0.02, 0.02, 0.012, 14), 0xffffff, 0, 0.76, -0.2);
    bx('gloss', l, 0, 0.13, -0.114, 0.223, 0.281, 0.219, 0.07, 3);
    add('gloss', new THREE.TorusGeometry(0.174, 0.023, 8, 32).scale(1, 1.19, 1), 0xdfddd4, 0, 0.415, 0.12, PI / 2);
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
    add(
      'gloss',
      lathe(
        [
          [0, 0],
          [0.13, 0],
          [0.2, 0.09],
          [0.21, 0.12],
          [0.2, 0.12],
          [0.19, 0.1],
          [0.12, 0.025],
          [0, 0.02]
        ],
        24
      ),
      0xf6f6f4,
      0,
      0.795,
      0.03
    );
    add(
      'metal',
      tube(
        [
          [0, 0.795, -0.16],
          [0, 1.02, -0.16],
          [0, 1.05, -0.1],
          [0, 1.0, -0.04]
        ],
        0.012
      ),
      0xf0f0f0
    );
    solid(0, 0, 0, 0.96, 0.795, 0.46);
    solid(0, 0.79, 0.03, 0.36, 0.115, 0.36, { cam: false });
    bx('wood', CLARO, 0, 1.15, -0.215, 0.84, 0.86, 0.02, 0.008);
    add('mirror', new THREE.PlaneGeometry(0.76, 0.78), 0xe8f0f2, 0, 1.58, -0.203);
    bx('glow', 0xffe9bc, 0, 2.038, -0.173, 0.424, 0.026, 0.054, 0.009);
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
      solid(x, 0.06, z, max(w, 0.03), 1.9, max(d, 0.03), { ao: false, barrier: true });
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
    add(
      'metal',
      tube(
        [
          [-0.66, 1.9, 0.3],
          [-0.5, 1.98, 0.3],
          [-0.4, 1.92, 0.3]
        ],
        0.012
      ),
      0xf0f0f0
    );
    add('metal', cyl(0.09, 0.02, 0.04, 18), 0xf0f0f0, -0.4, 1.87, 0.3);
  });
  bx('plush', 0x7fa9a0, 6.1, F2, 3.4, 0.8, 0.018, 0.5, 0.008, 2);
  solid(6.1, F2, 3.4, 0.8, 0.018, 0.5, { surf: 'macio', ao: false });

  // Colisor da caixa de areia rosa (modelo visual vem de public/assets/models/caixa_areia.glb)
  solid(litterConfig.x, litterConfig.y, litterConfig.z, 0.45, 0.09, 0.56, { surf: 'areia', cam: false });

  // ================= 2º ANDAR: QUARTO 2 (SOLTEIRO) =================
  at(11.4, F2, 5.75, 2, () => {
    bx('wood', CLARO, 0, 0, -1.0, 1.04, 0.95, 0.06, 0.025, 3);
    bx('wood', CLARO, 0, 0, 1.0, 1.04, 0.5, 0.05, 0.02, 2);
    bx('wood', CLARO, 0, 0.1, 0, 1.0, 0.22, 1.96, 0.02);
    add('fabric', rbox(0.98, 0.22, 1.9, 0.07, 4), 0xf1ece0, 0, 0.41, 0);
    add('quilt', quilt(0.926, 1.37, 0.21), 0x3d7368, 0, 0.536, -0.432);
    add('fabric', pillow(0.6, 0.18, 0.38), 0xb4cba9, 0, 0.6, -0.7, -0.25);
    add('mantaF', quilt(0.97, 0.59, 0.24, true), 0xffffff, 0, 0.567, 0.284);
    solid(0, 0.535, 0.58, 0.99, 0.035, 0.59, { surf: 'macio', cam: false });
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
      for (let i = 0; i < h / 0.022; i++)
        add('fabric', new THREE.TorusGeometry(0.043, 0.0085, 5, 16), 0xb98a54, x, 0.07 + i * 0.022, z, PI / 2);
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

  decorateWalls({ add, bx, at, quadro, lamps }, F2, TOP);
  bathroomDetails({ add, bx, at }, F2);
  const mirror = bathroomMirror(group, F2, isMobile);

  // Meshes finais da casa
  for (const k in parts) {
    const m = new THREE.Mesh(merge(parts[k]), mats[k]);
    m.castShadow = ![
      'glow',
      'pic',
      'rug',
      'cortina',
      'ovenGlass',
      't_sala',
      't_coz',
      't_ban',
      't_quarto'
    ].includes(k);
    m.receiveShadow = k !== 'glow';
    m.matrixAutoUpdate = false;
    m.name = 'house_' + k;
    group.add(m);
  }

  const updateFloors = indexFloors(group, F2);
  const depth = depthPrepass(group);
  depth.visible = !isMobile;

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
  bakeLightVolume(G, cols, struct, lamps, LEVEL1_META.bounds);

  // Luzes + PMREM calibradas para preservar pelo fosco e asas semitransparentes
  const sun = new THREE.DirectionalLight(0xffe0b8, 5.2);
  const ctr = V(6, 2.8, 3.5);
  sun.position.copy(ctr).addScaledVector(SUN_DIR, -14);
  sun.target.position.copy(ctr);
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(isMobile ? 1024 : 2048);
  Object.assign(sun.shadow.camera, { left: -8.2, right: 8.2, top: 6, bottom: -6, near: 2, far: 26 });
  sun.shadow.bias = -0.00028;
  sun.shadow.normalBias = 0.013;
  sun.shadow.radius = 2;

  const hemi = new THREE.HemisphereLight(0xdce8f8, 0x7d6552, 1.35);
  const fillLight = new THREE.DirectionalLight(0xc2d8ee, 0.9);
  fillLight.position.set(1, 5.2, 8.5);
  // As outras lâmpadas já entram no volume de iluminação indireta.
  const warm = new THREE.PointLight(0xffbf84, 1.72, 3.9, 2);
  warm.position.set(2.76, 2.37, 4.06);
  group.add(sun, sun.target, hemi, fillLight, warm);

  const envScene = new THREE.Scene();
  const addEnvBox = (x, y, z, w, h, d, c) => {
    const m = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })
    );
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
  const envTarget = pmrem.fromScene(envScene, 0.035);
  const envTex = envTarget.texture;
  envScene.traverse((m) => {
    if (m.isMesh) {
      m.geometry.dispose();
      m.material.dispose();
    }
  });
  scene.environment = envTex;
  pmrem.dispose();

  // Feixes de sol volumétricos + poeira flutuante
  const shafts = createSunShafts(group, windows, G, F2, isMobile);

  const { props, kickProp, resetProps, stepProps } = createProps(group, mats, F2);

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
    depth,
    updateFloors,
    cols,
    struct,
    props,
    spawns,
    items,
    start: [3.0, 0.02, 3.2],
    startYaw: 1.2,
    stagePos: [2.45, 0.4351, 4.12],
    mureta: MUR,
    lights: { sun, hemi, fillLight, warm },
    lamps,
    rua: { cy: cy.material.color, qt: qt.material.color },
    shafts,
    mirror,
    envTex,
    kickProp,
    resetProps,
    stepProps,
    dispose() {
      depth.geometry.dispose();
      depth.material.dispose();
      mirror.dispose();
      scene.remove(group);
      if (scene.environment === envTex) scene.environment = null;
      envTarget.dispose();
    }
  };
}

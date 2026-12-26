import * as THREE from 'three';
import { sin, cos, abs, TAU, PI } from '../core/math.js';
import { rbox, cyl, tube } from './geometry.js';

const steel = 0xdce1de;
const iron = 0x343438;

// Superelipse: abas arredondadas e fundo côncavo com abertura no granito.
function basin() {
  const rings = [
    [0.322, 0.222, 0.899],
    [0.317, 0.217, 0.906],
    [0.285, 0.189, 0.907],
    [0.278, 0.182, 0.898],
    [0.269, 0.173, 0.784],
    [0.254, 0.158, 0.757],
    [0.216, 0.121, 0.745],
    [0.038, 0.038, 0.74],
    [0.033, 0.033, 0.729]
  ];
  const n = 48;
  const g = new THREE.PlaneGeometry(1, 1, n, rings.length - 1);
  const p = g.attributes.position;
  for (let j = 0; j < rings.length; j++) {
    const [w, d, y] = rings[j];
    const e = j > 6 ? 1 : 0.32;
    for (let i = 0; i <= n; i++) {
      const x = cos((TAU * i) / n),
        z = sin((TAU * i) / n);
      p.setXYZ(j * (n + 1) + i, Math.sign(x) * abs(x) ** e * w, y, Math.sign(z) * abs(z) ** e * d);
    }
  }
  g.computeVertexNormals();
  return g;
}

export function sink(add, bx, solid) {
  // As quatro alas têm o mesmo recorte no desenho e no colisor.
  for (const [x, z, w, d] of [
    [1.214, 0, 1.188, 0.62],
    [2.806, 0, 0.828, 0.62],
    [2.1, -0.253, 0.585, 0.114],
    [2.1, 0.253, 0.585, 0.114]
  ]) {
    bx('granite', 0xffffff, x, 0.86, z, w, 0.04, d, 0.005, 2);
    solid(x, 0, z, w, 0.9, d);
  }
  solid(2.1, 0, 0, 0.584, 0.745, 0.392);
  add('steel', basin(), steel, 2.1, 0, 0);
  add('metal', cyl(0.037, 0.037, 0.008, 24), iron, 2.1, 0.73, 0);
  add('steel', new THREE.TorusGeometry(0.034, 0.004, 6, 24), steel, 2.1, 0.741, 0, PI / 2);
  for (let i = -2; i <= 2; i++) bx('metal', steel, 2.1 + i * 0.011, 0.739, 0, 0.003, 0.002, 0.052, 0.001);
  add('steel', cyl(0.037, 0.026, 0.045), steel, 2.1, 0.898, -0.245);
  add(
    'steel',
    tube(
      [
        [2.1, 0.925, -0.245],
        [2.1, 1.165, -0.245],
        [2.1, 1.237, -0.19],
        [2.1, 1.237, -0.092],
        [2.1, 1.172, -0.034]
      ],
      0.014
    ),
    steel
  );
  add('metal', cyl(0.017, 0.019, 0.031), 0xb4b6b4, 2.1, 1.15, -0.03);
  add(
    'steel',
    tube(
      [
        [2.1, 0.958, -0.245],
        [2.156, 0.958, -0.245],
        [2.216, 1.025, -0.245]
      ],
      0.009,
      10
    ),
    steel
  );
  // Ranhuras do escorredor, torneira e frontão.
  for (let i = 0; i < 10; i++) bx('steel', 0xb4afaa, 1.33 + i * 0.044, 0.9, 0, 0.009, 0.003, 0.32, 0.001);
  bx('granite', 0xfaf6e9, 1.92, 0.9, -0.279, 2.6, 0.086, 0.024, 0.006);
}

export function stove(add, bx, solid) {
  const x = 9.32;
  bx('gloss', 0xe2e2df, x, 0.023, 0, 0.606, 0.855, 0.58, 0.024, 3);
  bx('metal', 0x50555a, x, 0.094, 0.288, 0.551, 0.552, 0.024, 0.018);
  bx('gloss', 0x242830, x, 0.131, 0.305, 0.514, 0.437, 0.013, 0.006);
  for (let j = 0; j < 2; j++) {
    bx('steel', 0x929894, x, 0.194 + j * 0.137, 0.313, 0.434, 0.007, 0.004, 0.002);
    for (let i = 0; i < 8; i++)
      bx('steel', 0x616367, x - 0.19 + i * 0.054, 0.149 + j * 0.137, 0.313, 0.003, 0.046, 0.003, 0.001);
  }
  bx('ovenGlass', 0x677784, x, 0.136, 0.323, 0.5, 0.423, 0.006, 0.003);
  add(
    'metal',
    tube(
      [
        [9.096, 0.65, 0.296],
        [9.096, 0.65, 0.35],
        [9.16, 0.65, 0.36],
        [9.48, 0.65, 0.36],
        [9.544, 0.65, 0.35],
        [9.544, 0.65, 0.296]
      ],
      0.014,
      20
    ),
    steel
  );
  bx('gloss', 0x171a1c, x, 0.874, 0, 0.592, 0.02, 0.55, 0.009);
  for (const i of [-1, 1])
    for (const j of [-1, 1]) {
      const cx = x + i * 0.144,
        z = j * 0.123;
      add('steel', cyl(0.056, 0.051, 0.012, 20), steel, cx, 0.892, z);
      add('metal', cyl(0.041, 0.043, 0.008, 18), iron, cx, 0.904, z);
      add('metal', new THREE.TorusGeometry(0.086, 0.006, 6, 24), iron, cx, 0.909, z, PI / 2);
      for (let k = 0; k < 4; k++) {
        const a = (k * PI) / 2;
        add('metal', rbox(0.068, 0.017, 0.01, 0.004), iron, cx + cos(a) * 0.072, 0.919, z - sin(a) * 0.072, 0, a);
      }
    }
  for (let i = 0; i < 5; i++) {
    const cx = x - 0.216 + i * 0.108;
    add('steel', cyl(0.033, 0.025, 0.028, 16), steel, cx, 0.773, 0.29, PI / 2);
    bx('paint', iron, cx, 0.776, 0.318, 0.004, 0.018, 0.004, 0.001);
  }
  solid(x, 0, 0, 0.61, 0.926, 0.64);
}

export function fridge(add, bx, solid, handle) {
  bx('paint', 0x969c9e, 7.08, 0.025, -0.018, 0.699, 1.72, 0.565, 0.032, 3);
  bx('paint', iron, 7.08, 0.074, 0.255, 0.67, 1.648, 0.035, 0.017, 2);
  for (const [y, h] of [
    [0.059, 1.114],
    [1.193, 0.555]
  ]) {
    bx('gloss', 0xe6ebee, 7.08, y, 0.312, 0.693, h, 0.109, 0.038, 4);
  }
  handle(6.81, 0.768, 0.37, 0.34);
  handle(6.81, 1.264, 0.37, 0.303);
  bx('steel', 0xbcc7c7, 7.246, 1.618, 0.369, 0.13, 0.022, 0.006, 0.003);
  for (const [x, y, c] of [
    [7.25, 1.42, 0xa43c32],
    [7.16, 1.39, 0x457f81],
    [7.26, 0.97, 0xd49b39]
  ]) {
    add('gloss', cyl(0.019, 0.018, 0.009, 12), c, x, y, 0.365, PI / 2);
  }
  add('paint', rbox(0.133, 0.159, 0.002, 0.001), 0xffecbc, 7.238, 0.909, 0.368, 0, 0, -0.14);
  for (let i = 0; i < 4; i++)
    add(
      'paint',
      new THREE.BoxGeometry(0.091 - i * 0.009, 0.002, 0.002),
      0x92805e,
      7.24 - i * 0.006,
      0.931 - i * 0.022,
      0.37,
      0,
      0,
      -0.14
    );
  solid(7.08, 0, 0.031, 0.7, 1.75, 0.68);
}

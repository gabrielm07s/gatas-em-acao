import * as THREE from 'three';
import { V, PI, TAU, sin, cos, abs, min, max, ss } from '../core/math.js';

// Curva do tecido no plano YZ. A urdidura segue o comprimento do pano,
// inclusive nas dobras em volta do braço do sofá e do varão da toalha.
export function drape(width, profile, folds = 5, depth = 0.012) {
  const path = new THREE.CatmullRomCurve3(profile.map(([z, y]) => V(0, y, z)));
  const rows = 28,
    cols = 36,
    len = path.getLength();
  const g = new THREE.PlaneGeometry(1, 1, cols, rows);
  const { position: p, uv } = g.attributes;
  for (let j = 0; j <= rows; j++) {
    const t = j / rows,
      c = path.getPointAt(t),
      d = path.getTangentAt(t);
    for (let i = 0; i <= cols; i++) {
      const x = i / cols,
        n = j * (cols + 1) + i;
      const phase = x * TAU * folds + t * 1.7;
      const ripple =
        depth * (0.8 * sin(phase) + 0.36 * sin(phase * 1.8 + t) + 0.18 * sin(phase * 3.5)) * (0.65 + 0.6 * t);
      const hem = ss(0.81, 1, t) * depth * (sin(x * 10) + 0.5 * cos(x * 19));
      p.setXYZ(
        n,
        (x - 0.5) * width * (0.98 + 0.04 * t) + 0.01 * sin(t * 5),
        c.y + d.z * ripple + hem,
        c.z - d.y * ripple
      );
      uv.setXY(n, x * width, (1 - t) * len);
    }
  }
  g.computeVertexNormals();
  return g;
}

// Edredom em uma única superfície contínua. A borda descreve um quarto
// de círculo, depois cai em pregas verticais um pouco irregulares.
export function quilt(width, length, drop, pattern = false) {
  const cols = 52,
    rows = 36;
  const g = new THREE.PlaneGeometry(1, 1, cols, rows);
  const { position: p, uv } = g.attributes;
  const radius = 0.066,
    turn = radius * PI * 0.5;
  for (let j = 0; j <= rows; j++) {
    const v = j / rows,
      z = v * length;
    for (let i = 0; i <= cols; i++) {
      const u = i / cols,
        n = j * (cols + 1) + i;
      const a = (u - 0.5) * (width + 2 * (turn + drop)),
        s = Math.sign(a);
      const edge = max(0, abs(a) - width / 2);
      const fall = min(edge, turn) / radius;
      const x = s * (min(abs(a), width * 0.5) + radius * sin(fall));
      const side = ss(0, turn, edge);
      const puff = sin(PI * u * 9) ** 2 * sin(PI * v * 6) ** 2;
      const wrinkle =
        sin(26 * a + sin(z * 11)) * cos(z * 19 + a * 3) * 0.006 + sin(z * 9 + a * 12) * 0.004 + 0.009 * puff;
      const y = wrinkle - radius * (1 - cos(fall)) - max(0, edge - turn) * (0.91 + 0.075 * sin(z * 14));
      const wave = side * (0.013 * sin(29 * z + u) + 0.019 * sin(13 * z + u * 4));
      p.setXYZ(n, x + s * wave, y, z + 0.013 * cos(a * 12 + v * 3));
      if (pattern) uv.setXY(n, u, 1 - v);
      else uv.setXY(n, a, z);
    }
  }
  g.computeVertexNormals();
  return g;
}

// Enchimento abaulado, com uma costura fina no plano médio.
export function cushion(add, mat, color, x, y, z, w, h, d, back = false) {
  const radius = min(w, h, d) * 0.4;
  const g = new THREE.BoxGeometry(w, h, d, 14, back ? 12 : 5, back ? 5 : 12);
  const p = g.attributes.position,
    uv = g.attributes.uv;
  const inner = V(w / 2 - radius, h / 2 - radius, d / 2 - radius);
  const lo = inner.clone().negate(),
    q = V(),
    c = V();
  for (let i = 0; i < p.count; i++) {
    q.fromBufferAttribute(p, i);
    c.copy(q).clamp(lo, inner);
    q.sub(c).setLength(radius).add(c);
    p.setXYZ(i, q.x, q.y, q.z);
    uv.setXY(i, q.x, back ? q.y : q.z);
    const u = (p.getX(i) * 2) / w;
    const v = back ? (p.getY(i) * 2) / h : (p.getZ(i) * 2) / d;
    const loft = (1 - u * u) * (1 - v * v) * (0.024 + 0.003 * sin(u * 7 + v * 5));
    if (back) p.setZ(i, p.getZ(i) + Math.sign(p.getZ(i)) * loft);
    else p.setY(i, p.getY(i) + Math.sign(p.getY(i)) * loft);
  }
  g.computeVertexNormals();
  add(mat, g, color, x, y, z, back ? -0.17 : 0);
  const pts = [];
  for (let j = 0; j < 32; j++) {
    const a = (j * TAU) / 32;
    const u = Math.sign(cos(a)) * abs(cos(a)) ** 0.29;
    const v = Math.sign(sin(a)) * abs(sin(a)) ** 0.29;
    pts.push(back ? V((u * w) / 2, (v * h) / 2, 0.012) : V((u * w) / 2, 0.007, (v * d) / 2));
  }
  const seam = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 40, 0.004, 4, true);
  add(mat, seam, new THREE.Color(color).multiplyScalar(1.27), x, y, z, back ? -0.17 : 0);
}

// Cada lado da franja compartilha uma malha com os demais tecidos.
export function fringe(add, x, y, z, width, length) {
  const n = Math.floor(length / 0.019);
  for (const side of [-1, 1]) {
    const p = new Float32Array(n * 12),
      uv = new Float32Array(n * 8),
      indices = [];
    for (let i = 0; i < n; i++) {
      const v = (i / n - 0.5) * length;
      const a = side * width * 0.5,
        b = a + side * (0.052 + 0.009 * sin(i * 13));
      const drag = 0.008 * sin(i * 4) + 0.004 * cos(i * 1.6);
      p.set([a, 0.003, v, b, 0, v + drag, a, 0.003, v + 0.013, b, 0, v + drag + 0.006], i * 12);
      uv.set([0, v, 0.05, v, 0, v + 0.013, 0.05, v + 0.006], i * 8);
      const k = i * 4;
      if (side > 0) indices.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
      else indices.push(k, k + 1, k + 2, k + 2, k + 1, k + 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setIndex(indices);
    g.computeVertexNormals();
    add('fabric', g, 0xdfc397, x, y, z);
  }
}

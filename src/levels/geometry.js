import * as THREE from 'three';
import { V, abs, min, sin } from '../core/math.js';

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
    p.setXYZ(
      i,
      (X * w) / 2,
      ((y * h) / 2) * (1 - 0.25 * X * X * Z * Z) + 0.02 * h * sin(X * 7 + Z * 5),
      (Z * d) / 2
    );
  }
  g.computeVertexNormals();
  const u = g.attributes.uv;
  for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i), p.getZ(i));
  return g;
}

const lathe = (pts, n = 24) =>
  new THREE.LatheGeometry(
    pts.map((p) => new THREE.Vector2(p[0], p[1])),
    n
  );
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
      a.fromBufferAttribute(p, i)
        .applyMatrix4(m)
        .toArray(P, (v + i) * 3);
      a.fromBufferAttribute(n, i)
        .applyMatrix3(nm)
        .normalize()
        .toArray(N, (v + i) * 3);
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

// Ordena os índices (térreo, laje, andar superior) sem separar materiais.
// A faixa visível custa no máximo uma chamada por material em qualquer andar.
export function indexFloors(group, floor) {
  const batches = [];
  for (const mesh of group.children) {
    if (!mesh.name.startsWith('house_')) continue;
    const geo = mesh.geometry,
      p = geo.attributes.position,
      index = geo.index.array;
    const low = [],
      slab = [],
      high = [];
    for (let i = 0; i < index.length; i += 3) {
      const a = index[i],
        b = index[i + 1],
        c = index[i + 2];
      const y0 = p.getY(a),
        y1 = p.getY(b),
        y2 = p.getY(c);
      const list = Math.max(y0, y1, y2) < floor - 0.205 ? low : Math.min(y0, y1, y2) > floor + 0.005 ? high : slab;
      list.push(a, b, c);
    }
    index.set(low);
    index.set(slab, low.length);
    index.set(high, low.length + slab.length);
    batches.push({ mesh, geo, first: low.length, second: high.length, len: index.length });
  }
  let last = 0;
  return (view, shadow) => {
    const eye = view.origin.y;
    const mode = shadow || view.throughStairs ? 0 : eye < floor - 0.21 ? 1 : eye > floor ? 2 : 0;
    if (mode === last) return;
    last = mode;
    for (let i = 0; i < batches.length; i++) {
      const b = batches[i];
      const start = mode === 2 ? b.first : 0;
      const count = b.len - start - (mode === 1 ? b.second : 0);
      b.geo.setDrawRange(start, count);
      b.mesh.visible = count > 0;
    }
  };
}

// Preenche o Z antes dos shaders PBR. Usa só faces opacas grandes. As fendas
// e bordas pequenas continuam no passe de cor, com sua geometria original.
export function depthPrepass(group) {
  const vertices = [];
  const a = V(),
    b = V(),
    c = V(),
    edge = V(),
    normal = V();
  for (const m of group.children) {
    if (!/^house_(wall|t_|wood|fabric|paint|granite|plush|metal|rug|quilt|leather|mureta)/.test(m.name)) continue;
    const p = m.geometry.attributes.position,
      index = m.geometry.index;
    for (let i = 0; i < index.count; i += 3) {
      a.fromBufferAttribute(p, index.getX(i));
      b.fromBufferAttribute(p, index.getX(i + 1));
      c.fromBufferAttribute(p, index.getX(i + 2));
      normal.subVectors(b, a).cross(edge.subVectors(c, a));
      if (normal.lengthSq() < 0.000001) continue;
      vertices.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ colorWrite: false }));
  m.name = 'profundidade_da_casa';
  m.renderOrder = -10;
  m.matrixAutoUpdate = false;
  group.add(m);
  return m;
}

export { rbox, pillow, lathe, cyl, tube, merge };

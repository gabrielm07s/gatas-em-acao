import * as THREE from 'three';
import { clamp, min, max, floor, ceil } from '../core/math.js';
import { SUN_DIR } from '../shaders/materialPatch.js';

export function bakeLightVolume(G, cols, struct, lamps, { w: W, d: D, top: TOP }) {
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

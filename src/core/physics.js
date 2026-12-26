import { abs, max, min } from './math.js';

export const GRAVITY = 12.5;

export class PhysicsWorld {
  constructor() {
    this.cols = [];
    this.struct = [];
    this.walls = [];
    this.bounds = { w: 12, d: 7, top: 5.6 };
  }

  setColliders(cols, struct, bounds) {
    this.cols = cols;
    this.struct = struct;
    this.walls = cols.filter((c) => c.wall);
    if (bounds) this.bounds = bounds;
  }

  over(b, c) {
    return (
      b.p.x + b.hw > c.x0 &&
      b.p.x - b.hw < c.x1 &&
      b.p.z + b.hw > c.z0 &&
      b.p.z - b.hw < c.z1 &&
      b.p.y + b.h > c.y0 &&
      b.p.y < c.y1
    );
  }

  livre(b) {
    for (let i = 0; i < this.cols.length; i++) {
      if (this.over(b, this.cols[i])) return false;
    }
    return true;
  }

  degrau(b, step) {
    let t = 0;
    for (const c of this.cols) {
      if (this.over(b, c)) {
        const u = c.y1 - b.p.y;
        if (u > step) return 0;
        t = max(t, u);
      }
    }
    return t;
  }

  eject(b, c, axis) {
    const dl = b.p[axis] + b.hw - c[axis + '0'];
    const dh = c[axis + '1'] - b.p[axis] + b.hw;
    b.p[axis] += dl < dh ? -dl - 1e-4 : dh + 1e-4;
    if (dl < dh ? b.v[axis] > 0 : b.v[axis] < 0) b.v[axis] = 0;
    b.hit = c;
    b.hitA = axis;
  }

  moveBody(b, dt, step = 0) {
    b.hit = null;
    b.vy0 = b.v.y;

    for (const axis of ['x', 'z']) {
      b.p[axis] += b.v[axis] * dt;
      for (const c of this.cols) {
        if (!this.over(b, c)) continue;
        const up = c.y1 - b.p.y;
        if (up <= step && (b.on || b.v.y < 1.5)) {
          const yPrev = b.p.y;
          const t = this.degrau(b, step);
          b.p.y += t + 1e-4;
          if (t && this.livre(b)) {
            b.v.y = max(0, b.v.y);
            continue;
          }
          b.p.y = yPrev;
        }
        this.eject(b, c, axis);
      }
    }

    const y0 = b.p.y;
    const wasOn = b.on;
    b.on = false;
    b.p.y += b.v.y * dt;

    for (const c of this.cols) {
      if (!this.over(b, c)) continue;
      if (b.v.y <= 0 && y0 >= c.y1 - 0.07) {
        b.p.y = c.y1 + 1e-4;
        b.v.y = 0;
        b.on = true;
        b.surf = c.surf;
        b.sup = c;
      } else if (b.v.y > 0 && y0 + b.h <= c.y0 + 0.07) {
        b.p.y = c.y0 - b.h - 1e-4;
        b.v.y = 0;
      } else {
        const px = min(b.p.x + b.hw - c.x0, c.x1 - b.p.x + b.hw);
        const pz = min(b.p.z + b.hw - c.z0, c.z1 - b.p.z + b.hw);
        this.eject(b, c, px < pz ? 'x' : 'z');
      }
    }

    // Stick to steps when walking down stairs
    if (wasOn && !b.on && b.v.y <= 0 && step) {
      let g = null;
      for (const c of this.cols) {
        if (
          b.p.x + b.hw > c.x0 &&
          b.p.x - b.hw < c.x1 &&
          b.p.z + b.hw > c.z0 &&
          b.p.z - b.hw < c.z1 &&
          c.y1 <= b.p.y + 0.001 &&
          c.y1 >= b.p.y - step - 0.02 &&
          (!g || c.y1 > g.y1)
        ) {
          g = c;
        }
      }
      if (g) {
        b.p.y = g.y1 + 1e-4;
        b.on = true;
        b.v.y = 0;
        b.surf = g.surf;
        b.sup = g;
      }
    }
  }

  visivel(a, b) {
    const dx = b.x - a.x;
    const dz = b.z - a.z;
    const y = min(a.y, b.y) + 0.12;
    for (const c of this.walls) {
      if (y < c.y0 || y > c.y1) continue;
      let p = 0;
      let q = 1;
      for (const [o, d, lo, hi] of [
        [a.x, dx, c.x0, c.x1],
        [a.z, dz, c.z0, c.z1]
      ]) {
        if (abs(d) < 1e-6) {
          if (o < lo || o > hi) {
            p = 1;
            q = 0;
          }
          continue;
        }
        let u = (lo - o) / d;
        let v = (hi - o) / d;
        if (u > v) [u, v] = [v, u];
        p = max(p, u);
        q = min(q, v);
      }
      if (p < q) return false;
    }
    return true;
  }

  groundAt(x, z, y, up = 0.22) {
    let g = -9;
    for (const c of this.cols) {
      if (x > c.x0 && x < c.x1 && z > c.z0 && z < c.z1 && c.y1 <= y + up && c.y1 > g) {
        g = c.y1;
      }
    }
    return g;
  }

  rayCols(o, d, len, pad = 0.085) {
    let t = len;
    for (const c of this.cols) {
      if (!c.cam) continue;
      let a = 0;
      let b = t;
      let inside = true;
      for (const k of ['x', 'y', 'z']) {
        const lo = c[k + '0'] - pad;
        const hi = c[k + '1'] + pad;
        if (o[k] < lo || o[k] > hi) inside = false;
        if (abs(d[k]) < 1e-6) {
          if (o[k] < lo || o[k] > hi) {
            a = 1;
            b = 0;
            break;
          }
          continue;
        }
        let p = (lo - o[k]) / d[k];
        let q = (hi - o[k]) / d[k];
        if (p > q) [p, q] = [q, p];
        a = max(a, p);
        b = min(b, q);
      }
      if (a <= b && !inside && a < t) t = a;
    }
    return t;
  }

  foraDaCasa(p) {
    const { w, d, top } = this.bounds;
    return p.x < 0.03 || p.x > w - 0.03 || p.z < 0.03 || p.z > d - 0.03 || p.y < -0.5 || p.y > top;
  }
}

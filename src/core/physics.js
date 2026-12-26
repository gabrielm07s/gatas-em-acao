import { max, min, sin, cos } from './math.js';
import { cellIndex } from './simKernel.js';
import { Simulation } from './wasmSim.js';

export const GRAVITY = 12.5;

// Slabs de Minkowski. Quando a origem só toca a margem, permite afastar
// a câmera, sem ignorar a parede inteira na direção de entrada.
function cast(cols, x, y, z, dx, dy, dz, len, pad) {
  let t = len;
  const ix = 1 / (dx || 1e-12),
    iy = 1 / (dy || 1e-12),
    iz = 1 / (dz || 1e-12);
  for (let i = 0; i < cols.length; ++i) {
    const c = cols[i];
    const a = (c.x0 - pad - x) * ix,
      b = (c.x1 + pad - x) * ix;
    let near = min(a, b),
      far = max(a, b);
    if (near > t || far <= 0) continue;
    const e = (c.z0 - pad - z) * iz,
      f = (c.z1 + pad - z) * iz;
    near = max(near, min(e, f));
    far = min(far, max(e, f));
    if (near > min(t, far) || far <= 0) continue;
    const g = (c.y0 - pad - y) * iy,
      h = (c.y1 + pad - y) * iy;
    near = max(near, min(g, h));
    far = min(far, max(g, h));
    if (near > min(t, far) || far <= 0) continue;
    if (near < 0 && pad > 0) {
      // Pivot junto a um tampo ou parede. Teste a superfície física.
      const ux = (c.x0 - x) * ix,
        vx = (c.x1 - x) * ix;
      const uy = (c.y0 - y) * iy,
        vy = (c.y1 - y) * iy;
      const uz = (c.z0 - z) * iz,
        vz = (c.z1 - z) * iz;
      near = max(min(ux, vx), min(uy, vy), min(uz, vz));
      if (near < 0 || near > min(max(ux, vx), max(uy, vy), max(uz, vz))) continue;
      near = max(0, near - pad);
    }
    t = min(t, max(0, near));
  }
  return t;
}

export class PhysicsWorld {
  constructor(sim = null) {
    this.sim = sim;
    this.cols = [];
    this.walls = [];
    this.cameraCols = [];
    this.bounds = { w: 12, d: 7, top: 5.6 };
  }

  setColliders(cols, struct, bounds) {
    this.cols = cols;
    this.struct = struct;
    this.walls = cols.filter((c) => c.wall || c.barrier);
    this.cameraCols = cols.filter((c) => c.cam !== false);
    if (bounds) this.bounds = bounds;
    this.sim ??= new Simulation();
    this.sim.setColliders(cols);
  }

  moveBody(body, dt, step = 0, gravity = 0) {
    this.sim.move(body, dt, step, gravity);
  }

  moveRoach(body, dt, speed, blend, avoid, gravity) {
    this.sim.move(body, dt, 0.03, gravity, 1, speed, blend, avoid);
  }

  moveProp(body, dt) {
    this.sim.move(body, dt, 0, GRAVITY, 2);
  }

  freeAt(x, y, z, r, h) {
    const cells = this.sim.cells,
      start = cellIndex(x, z),
      end = start + cells[start];
    for (let k = start + 1; k <= end; ++k) {
      const c = this.cols[cells[k]];
      // Tolerância de 1 µm para as faces convertidas para Float32.
      if (
        x + r > c.x0 + 1e-6 &&
        x - r < c.x1 - 1e-6 &&
        z + r > c.z0 + 1e-6 &&
        z - r < c.z1 - 1e-6 &&
        y + h > c.y0 + 1e-6 &&
        y < c.y1 - 1e-6
      )
        return false;
    }
    return true;
  }

  // O focinho e a garupa não podem empurrar o centro através de outro sólido.
  fitCat(me) {
    const p = me.p,
      probes = me.g.probes,
      sx = sin(me.yaw),
      sz = cos(me.yaw),
      cells = this.sim.cells;
    for (let i = 0; i < probes.length; ++i) {
      const o = probes[i][0],
        hw = probes[i][1];
      const start = cellIndex(p.x + sx * o, p.z + sz * o),
        end = start + cells[start];
      for (let k = start + 1; k <= end; ++k) {
        const c = this.cols[cells[k]];
        if (c.y1 <= p.y + 0.24 || c.y0 >= p.y + 0.35 || c.step) continue;
        const x = p.x + sx * o,
          z = p.z + sz * o;
        const dl = x + hw - c.x0,
          dr = c.x1 - x + hw,
          db = z + hw - c.z0,
          df = c.z1 - z + hw;
        if (min(dl, dr, db, df) <= 0) continue;
        let nx = p.x,
          nz = p.z;
        if (min(dl, dr) < min(db, df)) nx += dl < dr ? -dl - 0.0001 : dr + 0.0001;
        else nz += db < df ? -db - 0.0001 : df + 0.0001;
        if (this.freeAt(nx, p.y, nz, me.hw, me.h)) {
          p.x = nx;
          p.z = nz;
        }
      }
    }
  }

  visivel(a, b) {
    return cast(this.walls, a.x, a.y + 0.12, a.z, b.x - a.x, b.y - a.y, b.z - a.z, 1, 0) >= 1;
  }

  supportAt(x, z, y, up = 0.22) {
    const cells = this.sim.cells,
      start = cellIndex(x, z),
      end = start + cells[start];
    let surface = null;
    for (let k = start + 1; k <= end; ++k) {
      const c = this.cols[cells[k]];
      if (x > c.x0 && x < c.x1 && z > c.z0 && z < c.z1 && c.y1 <= y + up && (!surface || c.y1 > surface.y1))
        surface = c;
    }
    return surface;
  }

  groundAt(x, z, y, up = 0.22) {
    return this.supportAt(x, z, y, up)?.y1 ?? -9;
  }

  rayCols(o, d, len, pad = 0.085) {
    return cast(this.cameraCols, o.x, o.y, o.z, d.x, d.y, d.z, len, pad);
  }

  foraDaCasa(p) {
    const { w, d, top } = this.bounds;
    return p.x < 0.03 || p.x > w - 0.03 || p.z < 0.03 || p.z > d - 0.03 || p.y < -0.5 || p.y > top;
  }
}

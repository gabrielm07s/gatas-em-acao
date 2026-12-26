import * as K from './simKernel.js';

export const FIXED_STEP = 1 / 120;
const MARGIN = 0.5; // maior semieixo + deslocamento em um passo
const cellCount = K.ROW * K.ROWS * K.CELL;

// Mesma grade e mesmo bloco de trabalho para os dois backends. Não há
// postMessage, crescimento de memória ou criação de views dentro do passo.
export class Simulation {
  constructor(exports = null) {
    if (exports && exports.abi() !== 1) throw Error('ABI de simulação incompatível');
    this.backend = exports ? 'wasm' : 'js';
    const n = K.MAX_COLS * K.STRIDE;
    const memory = exports?.memory.buffer;
    this.boxes = exports ? new Float32Array(memory, exports.colliders(), n) : new Float32Array(n);
    this.cells = exports ? new Uint16Array(memory, exports.grid(), cellCount) : new Uint16Array(cellCount);
    this.state = exports
      ? new Float32Array(memory, exports.state(), K.STATE_SIZE)
      : new Float32Array(K.STATE_SIZE);
    this.step = exports?.step ?? K.jsKernel(this.boxes, this.cells, this.state);
    this.cols = [];
  }

  setColliders(cols) {
    if (cols.length > K.MAX_COLS) throw RangeError('Limite de colisores da simulação excedido');
    this.cols = cols;
    const a = this.boxes,
      cells = this.cells;
    cells.fill(0);
    for (let i = 0; i < cols.length; ++i) {
      const c = cols[i],
        k = i * K.STRIDE;
      a[k] = c.x0;
      a[k + 1] = c.y0;
      a[k + 2] = c.z0;
      a[k + 3] = c.x1;
      a[k + 4] = c.y1;
      a[k + 5] = c.z1;
      a[k + 6] = +(c.surf === 'macio' || c.surf === 'areia');
      a[k + 7] = +(!!c.wall || !!c.barrier);
      for (let z = 0; z < K.ROWS; ++z) {
        if (z < c.z0 - MARGIN || z - 1 > c.z1 + MARGIN) continue;
        for (let x = 0; x < K.ROW; ++x) {
          if (x < c.x0 - MARGIN || x - 1 > c.x1 + MARGIN) continue;
          const p = (z * K.ROW + x) * K.CELL;
          if (cells[p] >= K.CELL - 1) throw RangeError('Célula cheia na grade de colisão');
          cells[p + ++cells[p]] = i;
        }
      }
    }
  }

  // kind 0 = corpo livre, 1 = IA, 2 = objeto com restituição e atrito.
  move(body, dt, step, gravity, kind = 0, speed = 0, blend = 0, avoid = false) {
    const s = this.state,
      p = body.p,
      v = body.v;
    const half = kind === 2 ? body.half : 0;
    s[K.X] = p.x;
    s[K.Y] = p.y - half;
    s[K.Z] = p.z;
    s[K.VX] = v.x;
    s[K.VY] = v.y;
    s[K.VZ] = v.z;
    s[K.R] = body.hw;
    s[K.H] = body.h;
    s[K.ON] = body.on ? 1 : 0;
    s[K.STEP] = step;
    s[K.DT] = dt;
    s[K.GRAVITY] = gravity;
    s[K.KIND] = kind;
    if (kind === 1) {
      s[K.DIR_X] = Math.sin(body.yaw);
      s[K.DIR_Z] = Math.cos(body.yaw);
      s[K.SPEED] = speed;
      s[K.BLEND] = blend;
      s[K.AVOID] = +avoid;
      s[K.SIDE] = body.side;
    } else if (kind === 2) {
      s[K.BOUNCE] = body.bounce;
      s[K.DRAG] = body.drag;
    }
    this.step();
    p.set(s[K.X], s[K.Y] + half, s[K.Z]);
    v.set(s[K.VX], s[K.VY], s[K.VZ]);
    body.vy0 = s[K.VY0];
    body.on = !!s[K.ON];
    body.sup = s[K.SUPPORT] >= 0 ? this.cols[s[K.SUPPORT]] : null;
    if (body.sup) body.surf = body.sup.surf;
    body.hit = s[K.HIT] >= 0 ? this.cols[s[K.HIT]] : null;
    body.hitA = s[K.AXIS] === 1 ? 'x' : s[K.AXIS] === 2 ? 'z' : null;
    if (kind === 1 && (s[K.TURN_X] || s[K.TURN_Z])) {
      body.par = Math.atan2(s[K.TURN_X], s[K.TURN_Z]);
      body.want = body.yaw = body.par;
      body.rt = 0.33;
    } else if (kind === 2) {
      body.contact = !!s[K.CONTACT];
      body.impact = s[K.IMPACT];
    }
  }
}

export async function loadSimulation(url = `${import.meta.env.BASE_URL}wasm/sim_core.wasm`) {
  try {
    if (typeof WebAssembly === 'undefined') return new Simulation();
    const response = await fetch(url);
    if (!response.ok) throw Error(`HTTP ${response.status}`);
    const { instance } = await WebAssembly.instantiate(await response.arrayBuffer());
    return new Simulation(instance.exports);
  } catch (error) {
    const fallback = new Simulation();
    fallback.reason = error.message;
    return fallback;
  }
}

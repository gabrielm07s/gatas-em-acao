// Espelho de sim_core.cpp. Entradas e saídas são arredondadas em Float32 nos
// mesmos pontos. O estado temporário é emprestado a um corpo por vez.
export const MAX_COLS = 384,
  ROW = 16,
  ROWS = 12,
  CELL = 128,
  STRIDE = 8,
  STATE_SIZE = 29;
export const X = 0,
  Y = 1,
  Z = 2,
  VX = 3,
  VY = 4,
  VZ = 5,
  R = 6,
  H = 7,
  ON = 8,
  STEP = 9,
  DT = 10,
  GRAVITY = 11,
  KIND = 12,
  DIR_X = 13,
  DIR_Z = 14,
  SPEED = 15,
  BLEND = 16,
  AVOID = 17,
  SIDE = 18,
  BOUNCE = 19,
  DRAG = 20,
  SUPPORT = 21,
  HIT = 22,
  AXIS = 23,
  VY0 = 24,
  TURN_X = 25,
  TURN_Z = 26,
  IMPACT = 27,
  CONTACT = 28;

const EPS = 0.0001;
export const cellIndex = (x, z) =>
  CELL * (Math.min(ROW - 1, Math.max(0, (x + 1) | 0)) + ROW * Math.min(ROWS - 1, Math.max(0, (z + 1) | 0)));

export function jsKernel(boxes, cells, b) {
  function inside(i, x, z, r) {
    return x + r > boxes[i] && x - r < boxes[i + 3] && z + r > boxes[i + 2] && z - r < boxes[i + 5];
  }
  function overlaps(i, y) {
    return inside(i, b[X], b[Z], b[R]) && y + b[H] > boxes[i + 1] && y < boxes[i + 4];
  }
  function walkable(x, z) {
    const start = cellIndex(x, z),
      end = start + cells[start],
      y = b[Y];
    let floor = false;
    for (let k = start + 1; k <= end; ++k) {
      const i = cells[k] * STRIDE;
      if (inside(i, x, z, 0) && boxes[i + 4] >= y - 0.09 && boxes[i + 4] <= y + 0.03 && !boxes[i + 7])
        floor = true;
      if (inside(i, x, z, b[R] + 0.012) && y + 0.18 > boxes[i + 1] && y + 0.03 < boxes[i + 4]) return false;
    }
    return floor;
  }
  function steer() {
    let x = b[DIR_X],
      z = b[DIR_Z];
    if (b[AVOID] && b[ON] && b[SPEED] > 0) {
      const d = 0.13 + b[SPEED] * 0.055;
      if (!walkable(b[X] + x * d, b[Z] + z * d)) {
        let tx = z * b[SIDE],
          tz = -x * b[SIDE];
        if (!walkable(b[X] + tx * d, b[Z] + tz * d)) {
          tx = -tx;
          tz = -tz;
          if (!walkable(b[X] + tx * d, b[Z] + tz * d)) {
            tx = -x;
            tz = -z;
          }
        }
        x = b[TURN_X] = tx;
        z = b[TURN_Z] = tz;
        b[VX] *= 0.35;
        b[VZ] *= 0.35;
      }
    }
    b[VX] += (x * b[SPEED] - b[VX]) * b[BLEND];
    b[VZ] += (z * b[SPEED] - b[VZ]) * b[BLEND];
  }
  function climb(start, end) {
    let top = b[Y];
    for (let k = start + 1; k <= end; ++k) {
      const i = cells[k] * STRIDE;
      if (!overlaps(i, b[Y])) continue;
      if (boxes[i + 4] - b[Y] > b[STEP] || boxes[i + 7]) return false;
      top = Math.max(top, boxes[i + 4]);
    }
    for (let k = start + 1; k <= end; ++k) if (overlaps(cells[k] * STRIDE, top + EPS)) return false;
    b[Y] = top + EPS;
    if (b[VY] < 0) b[VY] = 0;
    return true;
  }
  function horizontal(axis) {
    const v = axis + VX;
    b[axis] += b[v] * b[DT];
    const start = cellIndex(b[X], b[Z]),
      end = start + cells[start];
    for (let k = start + 1; k <= end; ++k) {
      const i = cells[k] * STRIDE;
      if (!overlaps(i, b[Y])) continue;
      if (b[STEP] > 0 && (b[ON] || b[VY] <= 0) && climb(start, end)) break;
      const lo = boxes[i + axis],
        hi = boxes[i + axis + 3],
        lower = b[axis] - lo < hi - b[axis];
      b[axis] = lower ? lo - b[R] - EPS : hi + b[R] + EPS;
      if (lower ? b[v] > 0 : b[v] < 0) {
        if (b[KIND] === 2) {
          b[IMPACT] = Math.max(b[IMPACT], Math.abs(b[v]));
          b[v] *= -0.32;
        } else b[v] = 0;
      }
      b[HIT] = cells[k];
      b[AXIS] = axis === Z ? 2 : 1;
    }
  }
  function vertical() {
    const from = b[Y],
      dest = from + b[VY] * b[DT],
      snap = b[ON] && b[VY] <= 0 ? b[STEP] + 0.001 : 0;
    const start = cellIndex(b[X], b[Z]),
      end = start + cells[start];
    let to = dest,
      support = -1,
      top = -100;
    for (let k = start + 1; k <= end; ++k) {
      const i = cells[k] * STRIDE;
      if (!inside(i, b[X], b[Z], b[R])) continue;
      const lo = boxes[i + 1],
        hi = boxes[i + 4];
      if (b[VY] <= 0 && from >= hi - EPS && to - snap <= hi + EPS && hi > top) {
        top = hi;
        support = cells[k];
      } else if (b[VY] > 0 && from + b[H] <= lo + EPS && to + b[H] >= lo) {
        to = lo - b[H] - EPS;
      }
    }
    b[ON] = 0;
    if (support >= 0) {
      to = top + EPS;
      b[SUPPORT] = support;
      b[CONTACT] = 1;
      b[VY] = 0;
      b[ON] = 1;
      if (b[KIND] === 2) {
        const hit = -b[VY0];
        b[IMPACT] = Math.max(b[IMPACT], hit);
        if (hit > 0.65) {
          b[VY] = hit * b[BOUNCE];
          b[ON] = 0;
        }
        const f = 1 / (1 + (boxes[support * STRIDE + 6] ? 7 : b[DRAG]) * b[DT]);
        b[VX] *= f;
        b[VZ] *= f;
      }
    } else if (b[VY] > 0 && to < dest) b[VY] = 0;
    b[Y] = to;
  }
  return function step() {
    b[SUPPORT] = b[HIT] = -1;
    b[AXIS] = b[TURN_X] = b[TURN_Z] = b[IMPACT] = b[CONTACT] = 0;
    if (b[KIND] === 1) steer();
    b[VY] -= b[GRAVITY] * b[DT];
    if (b[VY] < -14) b[VY] = -14;
    b[VY0] = b[VY];
    horizontal(X);
    horizontal(Z);
    vertical();
  };
}

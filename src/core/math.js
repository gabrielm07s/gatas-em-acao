import { Vector3 } from 'three';

export const PI = Math.PI;
export const TAU = PI * 2;
export const { sin, cos, abs, min, max, sqrt, hypot, atan2, floor, ceil, exp } = Math;

export const V = (x = 0, y = 0, z = 0) => new Vector3(x, y, z);

export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
export const damp = (a, b, k, dt) => lerp(a, b, 1 - exp(-k * dt));
export const angd = (a, b) => {
  let d = (b - a) % TAU;
  if (d > PI) d -= TAU;
  if (d < -PI) d += TAU;
  return d;
};

let seed = 1;
export function setSeed(s) {
  seed = s >>> 0 || 1;
}
export function R() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}
export const rr = (a, b) => a + (b - a) * R();
export const pick = (arr) => arr[floor(R() * arr.length)];
export const mmss = (t) => `${floor(t / 60)}:${String(floor(t % 60)).padStart(2, '0')}`;

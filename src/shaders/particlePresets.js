// Os emissores leem estas configurações compartilhadas e reutilizam os vetores de cor no pool.
export const treatCrumbs = {
  k: 1,
  sz: 0.014,
  s: 0.7,
  up: 1.3,
  g: 6,
  cs: [
    [0.75, 0.42, 0.14],
    [0.9, 0.6, 0.25]
  ],
  fl: 0.1
};
export const shellHit = {
  k: 1,
  sz: 0.022,
  s: 1.3,
  up: 1.8,
  g: 8,
  cs: [
    [0.32, 0.11, 0.04],
    [0.55, 0.24, 0.09],
    [0.72, 0.66, 0.38]
  ],
  fl: 0.04,
  d: 0.8
};
export const crushedShell = {
  k: 1,
  sz: 0.03,
  s: 2.2,
  up: 2.6,
  g: 9,
  cs: [
    [0.34, 0.12, 0.04],
    [0.6, 0.28, 0.1],
    [0.78, 0.72, 0.42]
  ],
  fl: 0.02,
  d: 1
};
export const slamDust = { sz: 0.11, s: 2.6, up: 0.7, g: 0.5, a: 0.4, c: [0.8, 0.72, 0.6], r: 0.15, d: 0.8 };
export const slamSpark = {
  k: 2,
  sz: 0.05,
  s: 2.4,
  up: 2,
  g: 6,
  cs: [
    [1.9, 1.6, 0.7],
    [1.9, 0.8, 0.9]
  ]
};
export const pounceDust = { sz: 0.06, s: 0.8, up: 0.4, g: 0.2, a: 0.32, c: [0.75, 0.68, 0.58] };
export const grab = {
  k: 2,
  sz: 0.045,
  s: 1.4,
  up: 1.2,
  g: 4,
  cs: [
    [0.4, 1.8, 1],
    [1.9, 1.1, 0.45]
  ]
};
export const kickChips = {
  k: 1,
  sz: 0.017,
  s: 1.5,
  up: 1.6,
  g: 7,
  cs: [
    [0.28, 0.1, 0.04],
    [0.5, 0.22, 0.09]
  ],
  fl: 0.18,
  d: 0.6
};
export const kickSpark = {
  k: 2,
  sz: 0.034,
  s: 1.9,
  up: 1.3,
  g: 3,
  cs: [
    [2.1, 1.7, 0.7],
    [2, 1, 0.4]
  ],
  d: 0.32
};
export const fur = {
  k: 0,
  sz: 0.035,
  s: 0.7,
  up: 0.9,
  g: 0.8,
  a: 0.8,
  cs: [
    [0.03, 0.016, 0.012],
    [0.1, 0.045, 0.02]
  ],
  r: 0.14,
  d: 1.1
};
export const knockout = {
  k: 2,
  sz: 0.055,
  s: 2.6,
  up: 2,
  g: 5,
  cs: [
    [0.5, 2, 1.1],
    [2.1, 1.2, 0.45]
  ],
  d: 0.55
};
export const heal = { k: 3, sz: 0.06, s: 0.4, up: 0.9, g: -0.3, c: [1.9, 0.55, 0.75], d: 1.1 };
export const jump = { sz: 0.05, s: 0.7, up: 0.4, g: 0.3, a: 0.35, c: [0.75, 0.68, 0.58] };
export const landing = { sz: 0.06, s: 0.9, up: 0.3, g: 0.2, a: 0.3, c: [0.75, 0.68, 0.58] };
export const crunch = {
  k: 1,
  sz: 0.012,
  s: 0.5,
  up: 1.3,
  g: 7,
  cs: [
    [0.33, 0.15, 0.05],
    [0.45, 0.24, 0.09]
  ],
  fl: 0.05,
  d: 0.5
};
export const dig = {
  k: 1,
  sz: 0.013,
  s: 0.8,
  up: 1.9,
  g: 8,
  cs: [
    [0.62, 0.54, 0.43],
    [0.8, 0.72, 0.6]
  ],
  d: 0.8,
  fl: 0.09
};
export const zoom = {
  k: 2,
  sz: 0.05,
  s: 1.6,
  up: 1.6,
  g: 2,
  cs: [
    [1.6, 1.9, 0.4],
    [1.9, 0.7, 0.9]
  ]
};
export const roachDust = { sz: 0.05, s: 0.7, up: 0.5, g: 0.3, a: 0.35, c: [0.75, 0.68, 0.58] };

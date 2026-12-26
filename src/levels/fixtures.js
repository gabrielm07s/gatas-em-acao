import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { PI, sin, cos } from '../core/math.js';
import { cyl, lathe, rbox, tube } from './geometry.js';
import { drape } from './textiles.js';

export function decorateWalls({ add, bx, at, quadro, lamps }, floor, top) {
  // Espelhos de tomada 4x2 com dois pinos e terra. Os superiores são teclas.
  for (const [x, y, z, r, light] of [
    [1.2, 0.33, 0.012, 0],
    [0.013, 0.3, 2.85, 1],
    [6.516, 1.11, 1.24, 3, 1],
    [6.516, 0.32, 3.43, 3],
    [5.21, 1.13, 6.984, 2, 1],
    [8.77, 1.1, 0.014, 0],
    [10.06, 1.11, 0.014, 0],
    [11.986, 1.12, 3.28, 3],
    [7.85, 0.32, 6.987, 2],
    [2.685, floor + 1.08, 2.314, 2, 1],
    [5.34, floor + 1.1, 2.314, 2, 1],
    [8.338, floor + 1.09, 2.314, 2, 1],
    [4.512, floor + 0.84, 3.88, 3],
    [7.218, floor + 1.01, 3.7, 3],
    [7.384, floor + 0.91, 5.45, 1],
    [10.1, floor + 0.33, 0.012, 0]
  ])
    at(x, y, z, r, () => {
      bx('gloss', 0xf4efe3, 0, -0.056, 0, 0.078, 0.112, 0.013, 0.006, 2);
      if (light) {
        add('paint', rbox(0.054, 0.06, 0.016, 0.005), 0xfcf9ef, 0, 0, 0.008, 0.145);
        bx('glow', 0xadd4b7, 0, -0.041, 0.009, 0.021, 0.004, 0.004, 0.001);
      } else {
        bx('paint', 0xdfdbd0, 0, -0.021, 0.006, 0.061, 0.042, 0.005, 0.002);
        for (const i of [-1, 0, 1])
          add('paint', cyl(0.0038, 0.0038, 0.004, 8), 0x413932, i * 0.016, i ? -0.005 : 0.007, 0.008, PI / 2);
      }
    });

  // Porta-retratos com passe-partout e pequenos pregos na parede da escada.
  for (const [x, y, k] of [
    [2.04, 1.61, 3],
    [2.58, 1.95, 0],
    [3.12, 2.31, 4],
    [3.66, 2.67, 2],
    [4.2, 3.02, 5]
  ]) {
    bx('wood', 0x563722, x, y - 0.246, 0.023, 0.392, 0.493, 0.026, 0.007);
    bx('paint', 0xf7efe0, x, y - 0.224, 0.039, 0.355, 0.451, 0.013, 0.004);
    quadro(x, y + 0.028, 0.046, 0, 0.278, 0.27, k);
    add('metal', cyl(0.007, 0.007, 0.008, 8), 0xb48551, x, y - 0.17, 0.047, PI / 2);
  }
  quadro(1.4, floor + 1.43, 2.318, PI, 0.42, 0.42, 0);
  quadro(1.94, floor + 1.5, 2.318, PI, 0.38, 0.38, 2);
  quadro(10.56, floor + 1.55, 2.318, PI, 0.5, 0.5, 7);
  quadro(10.69, floor + 1.63, 6.981, PI, 0.36, 0.36, 1);

  // Plafons de vidro leitoso com aro de latão e canopla de madeira.
  for (const [x, y, z, drop, power] of [
    [2.76, 2.7, 4.06, 0.1, 0.28],
    [9.1, 2.7, 3.55, 0.25, 0.46],
    [7, top, 1.75, 0.085, 0.44],
    [2.24, top, 4.7, 0.12, 0.26],
    [6, top, 4.4, 0.07, 0.49],
    [9.6, top, 4.7, 0.13, 0.32]
  ]) {
    add('wood', cyl(0.095, 0.105, 0.034, 22), 0x69452e, x, y - 0.034, z);
    add('metal', cyl(0.012, 0.016, drop, 10), 0xa97c48, x, y - drop - 0.012, z);
    add(
      'metal',
      lathe(
        [
          [0.174, 0],
          [0.178, 0.016],
          [0.129, 0.048],
          [0.035, 0.061],
          [0.012, 0.076]
        ],
        24
      ),
      0xb48f61,
      x,
      y - drop - 0.069,
      z
    );
    add(
      'glow',
      lathe(
        [
          [0, 0],
          [0.056, 0.005],
          [0.123, 0.024],
          [0.162, 0.055],
          [0.169, 0.084]
        ],
        24
      ),
      0xffdeb0,
      x,
      y - drop - 0.142,
      z
    );
    lamps.push([x, y - drop - 0.228, z, power]);
  }
}

export function handrail(add, x0, run, rise, n) {
  const a = Math.atan2(rise, run);
  const length = (run * n) / cos(a);
  const x = x0 + (run * (n + 1)) / 2,
    y = (rise * (n + 1)) / 2 + 0.88;
  add('wood', rbox(length + 0.11, 0.071, 0.064, 0.029, 3), 0x553121, x, y, 0.104, 0, 0, a);
  for (let i = 0; i < 5; i++) {
    const t = (i + 0.2) / 4.4 - 0.5;
    const px = x + cos(a) * length * t,
      py = y + sin(a) * length * t;
    add('steel', cyl(0.043, 0.037, 0.014), 0x967451, px, py - 0.128, 0.002, PI / 2);
    add(
      'steel',
      tube(
        [
          [px, py - 0.128, 0.014],
          [px, py - 0.128, 0.085],
          [px, py - 0.106, 0.105],
          [px, py - 0.021, 0.105]
        ],
        0.011,
        10,
        6
      ),
      0x987448
    );
  }
}

export function bathroomDetails({ add, bx, at }, floor) {
  at(7.211, floor, 4.278, 3, () => {
    for (const i of [-1, 1]) add('steel', cyl(0.019, 0.012, 0.081), 0xd7d4c6, i * 0.315, 1.293, 0, PI / 2);
    add('steel', cyl(0.012, 0.012, 0.655), 0xfdf6df, -0.328, 1.293, 0.078, 0, 0, -PI / 2);
    add(
      'throw',
      drape(
        0.456,
        [
          [0.049, 0.883],
          [0.052, 1.24],
          [0.066, 1.303],
          [0.097, 1.295],
          [0.113, 1.17],
          [0.132, 0.675]
        ],
        5,
        0.013
      ),
      0x71b3ad
    );
  });
  // Ducha com registro, ralo e puxador no vidro.
  at(5.35, floor, 6.25, 0, () => {
    add('steel', cyl(0.057, 0.046, 0.026), 0xe7eded, -0.664, 1.19, 0.16, 0, 0, -PI / 2);
    add('metal', cyl(0.024, 0.022, 0.065), 0xbfc4c5, -0.656, 1.19, 0.16, 0, 0, -PI / 2);
    bx('steel', 0x817f7d, -0.35, 0.06, 0.42, 0.138, 0.006, 0.138, 0.003);
    for (let i = -3; i <= 3; i++)
      bx('paint', 0x3b3835, -0.35 + i * 0.016, 0.066, 0.42, 0.005, 0.002, 0.112, 0.001);
    add(
      'steel',
      tube(
        [
          [-0.081, 0.88, -0.69],
          [-0.081, 0.88, -0.751],
          [-0.081, 1.07, -0.751],
          [-0.081, 1.07, -0.69]
        ],
        0.011,
        12
      ),
      0xd9d1b8
    );
    for (let j = 0; j < 12; j++)
      add(
        'metal',
        cyl(0.005, 0.005, 0.007, 6),
        0x46555c,
        -0.4 + cos((j * PI) / 6) * 0.062,
        1.864,
        0.3 + sin((j * PI) / 6) * 0.062
      );
  });
  // Estrado da caixinha, sem invadir a passagem da porta.
  bx('fabric', 0xcf9b8d, 6.62, floor, 5.05, 0.627, 0.009, 0.741, 0.004, 2);
  for (const z of [4.74, 5.36]) bx('fabric', 0xf0ddbf, 6.62, floor + 0.009, z, 0.613, 0.002, 0.012, 0.001);
}

// O espelho só desenha uma segunda vista quando a câmera está no banheiro.
export function bathroomMirror(group, floor, mobile) {
  const mirror = new Reflector(new THREE.PlaneGeometry(0.751, 0.772), {
    textureWidth: mobile ? 224 : 384,
    textureHeight: mobile ? 224 : 384,
    color: 0xbac3c9,
    clipBias: 0.002,
    multisample: 0
  });
  mirror.position.set(7.195, floor + 1.58, 3.35);
  mirror.rotation.y = -PI / 2;
  mirror.name = 'espelho_banheiro';
  // Um espelho pequeno não precisa redesenhar a casa a cada quadro do HUD.
  // Descarta o cache na troca de perfil e em movimentos rápidos de câmera.
  const draw = mirror.onBeforeRender;
  const eye = new THREE.Vector3();
  const rotation = new THREE.Quaternion();
  let last = -Infinity;
  mirror.setProfile = (simple) => {
    const size = simple ? 224 : 384;
    mirror.getRenderTarget().setSize(size, size);
    mobile = simple;
    last = -Infinity;
  };
  mirror.onBeforeRender = function (renderer, scene, camera) {
    const now = performance.now();
    if (
      now - last < (mobile ? 63 : 42) &&
      eye.distanceToSquared(camera.position) < 0.0144 &&
      Math.abs(rotation.dot(camera.quaternion)) > 0.997
    )
      return;
    eye.copy(camera.position);
    rotation.copy(camera.quaternion);
    last = now;
    draw.call(this, renderer, scene, camera);
  };
  group.add(mirror);
  return mirror;
}

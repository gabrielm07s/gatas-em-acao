import * as THREE from 'three';
import { ss, TAU } from '../core/math.js';

// R = relevo, G = rugosidade. As duas leituras partilham um único mapa
// linear. Só o albedo recebe a transformação de cor sRGB.
function texture(canvas, repeat, color) {
  const t = new THREE.CanvasTexture(canvas);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.setScalar(repeat);
  t.anisotropy = 4;
  if (color) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function surface(size, repeat, draw, source = null) {
  const a = document.createElement('canvas'),
    b = document.createElement('canvas');
  a.width = a.height = b.width = b.height = size;
  const ac = a.getContext('2d'),
    bc = b.getContext('2d');
  if (source) ac.drawImage(source.image, 0, 0, size, size);
  const albedo = ac.getImageData(0, 0, size, size);
  const packed = bc.createImageData(size, size);
  let seed = 4527;
  function noise() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296 - 0.5;
  }
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (x + y * size) * 4;
      draw(albedo.data, packed.data, i, x / size, y / size, noise());
      packed.data[i + 3] = albedo.data[i + 3] = 255;
    }
  }
  ac.putImageData(albedo, 0, 0);
  bc.putImageData(packed, 0, 0);
  const rm = texture(b, repeat, false);
  return { map: texture(a, repeat, true), roughnessMap: rm, bumpMap: rm };
}

function ceramic(glaze) {
  return surface(512, 1, (a, b, i, u, v, grain) => {
    const x = u * 4,
      y = v * 4,
      ix = Math.floor(x),
      iy = Math.floor(y);
    const edge = Math.min(x - ix, 1 - x + ix, y - iy, 1 - y + iy);
    const bevel = ss(0.001, 0.016, edge);
    const varPiece = Math.sin((ix + 2) * 31 + iy * 61);
    const swirls = Math.sin(TAU * (x + y + Math.sin(x * TAU) * 0.28)) * Math.sin(TAU * (x * 0.75 - y * 1.5));
    const tone = glaze ? 248 + swirls * 2 + varPiece * 3 : 245 + swirls * 3 + varPiece * 4;
    a[i] = a[i + 1] = a[i + 2] = tone + grain * 6 - (1 - bevel) * (glaze ? 12 : 18);
    b[i] = 72 + bevel * 74 + swirls * 4 + grain * 6;
    b[i + 1] = 252 - bevel * (glaze ? 73 : 51) + swirls * 10 + varPiece * 9 + grain * 12;
  });
}

export function makeSurfaceMaps(tx) {
  const wood = surface(
    512,
    1,
    (a, b, i, u, v, n) => {
      const pore = (a[i] - 222) * 1.65;
      const grain = Math.sin(TAU * (v * 105 + 0.45 * Math.sin(u * TAU * 2 + v * TAU * 3)));
      const light = 233 + pore + grain * 4 + n * 6;
      a[i] = light;
      a[i + 1] = light - 2;
      a[i + 2] = light - 6;
      b[i] = 147 + pore + grain * 9 + n * 9;
      b[i + 1] = 190 - pore * 0.65 + grain * 6 + n * 21;
    },
    tx.wood
  );
  const fabric = surface(
    256,
    6,
    (a, b, i, u, v, n) => {
      const weave = a[i];
      a[i] = a[i + 1] = a[i + 2] = 226 + 0.115 * weave + n * 14;
      b[i] = weave + n * 24;
      b[i + 1] = 254 - weave * 0.12 + n * 15;
    },
    tx.weave
  );
  const granite = surface(
    512,
    1.3,
    (a, b, i, u, v, n) => {
      const fleck = (a[i] + a[i + 1] + a[i + 2]) / 3;
      const vein = Math.sin(TAU * (2 * u + 4 * v + 0.23 * Math.sin(TAU * 3 * u) + 0.2 * Math.sin(TAU * 8 * v)));
      const tint = vein * 10 + n * 18 + 8;
      a[i] += tint;
      a[i + 1] += tint;
      a[i + 2] += tint;
      b[i] = 120 + fleck * 0.09 + n * 15;
      b[i + 1] = 225 - fleck * 0.42 + n * 23;
    },
    tx.granite
  );
  const plaster = surface(256, 1.7, (a, b, i, u, v, n) => {
    const paint = Math.sin(u * TAU * 6 + Math.sin(v * TAU * 5)) * Math.cos(v * TAU * 3);
    a[i] = a[i + 1] = a[i + 2] = 248 + paint * 3 + n * 12;
    b[i] = 134 + paint * 16 + n * 66;
    b[i + 1] = 228 + n * 32;
  });
  return { wood, fabric, granite, plaster, ceramic: ceramic(false), tile: ceramic(true) };
}

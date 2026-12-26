import * as THREE from 'three';
import { V, PI, rr, hypot, max, min, lerp, exp } from '../core/math.js';
import { rbox, pillow, lathe, cyl, merge } from '../levels/geometry.js';

const col3 = (h) => new THREE.Color(h);

export function createProps(group, mats, F2) {
  const props = [];
  const addProp = (x, y, z, r, hy, kind, som, geos) => {
    const m = new THREE.Mesh(
      merge(geos.map((g) => ({ m: new THREE.Matrix4(), ...g }))),
      mats[geos[0].mat || 'gloss']
    );
    m.receiveShadow = true;
    group.add(m);
    props.push({
      m,
      o: [x, y, z],
      p: V(x, y + hy, z),
      v: V(0, 0, 0),
      q: m.quaternion,
      w: V(0, 0, 0),
      r,
      hy,
      kind,
      som,
      hw: r,
      h: hy * 2,
      half: hy,
      bounce: kind === 'chato' ? 0.13 : kind === 'bola' ? 0.46 : 0.34,
      drag: kind === 'bola' ? 0.95 : kind === 'chato' ? 5 : 2.5,
      cooldown: 0,
      contact: false,
      on: false,
      impact: 0,
      sleep: true,
      still: 0
    });
  };
  const caneca = (c) => [
    {
      geo: lathe(
        [
          [0, 0],
          [0.034, 0],
          [0.04, 0.008],
          [0.042, 0.085],
          [0.037, 0.085],
          [0.034, 0.012],
          [0, 0.01]
        ],
        18
      ).translate(0, -0.043, 0),
      col: c
    },
    { geo: new THREE.TorusGeometry(0.024, 0.006, 8, 14).translate(0.05, 0, 0), col: c }
  ];
  const copo = (c) => [
    {
      geo: lathe(
        [
          [0, 0],
          [0.028, 0],
          [0.036, 0.1],
          [0.032, 0.1],
          [0.026, 0.008],
          [0, 0.008]
        ],
        18
      ).translate(0, -0.05, 0),
      col: c
    }
  ];
  const la = (c) => {
    const l = [{ geo: new THREE.SphereGeometry(0.058, 16, 12), col: c, mat: 'fabric' }];
    for (let i = 0; i < 16; i++) {
      const g = new THREE.TorusGeometry(0.057, 0.0042, 5, 22);
      g.rotateX(rr(0, PI));
      g.rotateY(rr(0, PI));
      l.push({ geo: g, col: col3(c).multiplyScalar(rr(0.8, 1.25)) });
    }
    return l;
  };
  const alm = (c) => [{ geo: pillow(0.42, 0.17, 0.42), col: c, mat: 'fabric' }];

  addProp(2.55, 0.435, 3.75, 0.043, 0.043, 'cil', 'clink', caneca(0xf2ead9));
  addProp(2.3, 0.435, 4.45, 0.043, 0.043, 'cil', 'clink', caneca(0x7fa9a0));
  addProp(8.75, 0.765, 4.2, 0.036, 0.05, 'cil', 'clink', copo(0xa9cfd6));
  addProp(9.75, 0.765, 4.85, 0.043, 0.043, 'cil', 'clink', caneca(0xf4738f));
  addProp(8.5, 0.765, 4.8, 0.043, 0.043, 'cil', 'clink', caneca(0xf2ead9));
  addProp(11.65, 0.9, 2.95, 0.036, 0.05, 'cil', 'clink', copo(0xcfe3c0));
  addProp(0.6, 0.485, 3.45, 0.09, 0.085, 'chato', 'thud', alm(0xe2a94f));
  addProp(0.6, 0.485, 4.8, 0.09, 0.085, 'chato', 'thud', alm(0xf1e2cf));
  addProp(4.3, 0, 2.6, 0.06, 0.06, 'bola', 'thud', la(0xf4738f));
  addProp(10.3, F2 + 0.015, 4.3, 0.06, 0.06, 'bola', 'thud', la(0xe2a94f));
  addProp(4.77, F2 + 0.765, 4.35, 0.05, 0.05, 'cil', 'paper', [
    { geo: cyl(0.05, 0.05, 0.1, 18).translate(0, -0.05, 0), col: 0xf7f5ef, mat: 'paint' },
    { geo: cyl(0.019, 0.019, 0.102, 12).translate(0, -0.051, 0), col: 0x9a7a58 }
  ]);
  addProp(7.08, F2 + 0.795, 3.0, 0.032, 0.085, 'cil', 'plastic', [
    {
      geo: lathe(
        [
          [0, 0],
          [0.03, 0],
          [0.032, 0.01],
          [0.032, 0.12],
          [0.012, 0.14],
          [0.012, 0.17],
          [0, 0.17]
        ],
        18
      ).translate(0, -0.085, 0),
      col: 0x5f8f98
    }
  ]);
  addProp(7.62, F2 + 0.747, 5.2, 0.038, 0.05, 'cil', 'clink', [
    {
      geo: lathe(
        [
          [0, 0],
          [0.036, 0],
          [0.038, 0.1],
          [0.033, 0.1],
          [0.031, 0.01],
          [0, 0.01]
        ],
        18
      ).translate(0, -0.05, 0),
      col: 0xe2a94f
    },
    ...[0, 1, 2].map((i) => ({
      geo: cyl(0.004, 0.004, 0.15, 6)
        .rotateZ((i - 1) * 0.17)
        .translate((i - 1) * 0.012, -0.04, (i % 2) * 0.01),
      col: [0xb8403a, 0x2f5d73, 0x4d7447][i]
    }))
  ]);
  addProp(1.7, F2 + 0.82, 6.72, 0.06, 0.075, 'cil', 'clink', [
    {
      geo: lathe(
        [
          [0, 0],
          [0.04, 0],
          [0.06, 0.05],
          [0.05, 0.1],
          [0.028, 0.13],
          [0.034, 0.15]
        ],
        18
      ).translate(0, -0.075, 0),
      col: 0x4d7f8c
    }
  ]);

  // Controle com direcional, teclas e LED. Livro com lombada e miolo.
  const remote = [{ geo: rbox(0.061, 0.021, 0.175, 0.009, 2), col: 0x252732, mat: 'paint' }];
  for (let i = 0; i < 12; i++)
    remote.push({
      geo: cyl(0.004, 0.004, 0.003, 8).translate(((i % 3) - 1) * 0.016, 0.01, 0.012 + Math.floor(i / 3) * 0.015),
      col: i === 9 ? 0xdb574b : 0xb8bbc5
    });
  remote.push({ geo: cyl(0.018, 0.018, 0.004).translate(0, 0.011, -0.033), col: 0x484a56 });
  remote.push({ geo: cyl(0.009, 0.009, 0.005).translate(0, 0.011, -0.033), col: 0xadaeb6 });
  addProp(0.91, 0.485, 4.25, 0.045, 0.011, 'chato', 'plastic', remote);
  addProp(9.31, F2 + 0.78, 0.29, 0.078, 0.018, 'chato', 'paper', [
    { geo: rbox(0.143, 0.03, 0.191, 0.005), col: 0xf9e9bc, mat: 'paint' },
    { geo: rbox(0.015, 0.036, 0.2, 0.006).translate(-0.071, 0, 0), col: 0x76372c },
    ...[-1, 1].map((i) => ({ geo: rbox(0.15, 0.005, 0.2, 0.002).translate(0, i * 0.016, 0), col: 0xb7533a })),
    { geo: rbox(0.074, 0.002, 0.038, 0.0008).translate(0.005, 0.019, -0.044), col: 0xe5bd79 }
  ]);

  const _ax = V();
  const _tq = new THREE.Quaternion();

  const kickProp = (o, x, y, z) => {
    o.v.x += x;
    o.v.y += y;
    o.v.z += z;
    o.w.set(z * 9, rr(-4, 4), -x * 9);
    o.sleep = false;
    o.still = 0;
  };

  const resetProps = () => {
    for (const o of props) {
      o.p.set(o.o[0], o.o[1] + o.hy, o.o[2]);
      o.v.set(0, 0, 0);
      o.w.set(0, 0, 0);
      o.q.identity();
      o.half = o.hy;
      o.h = o.hy * 2;
      o.still = o.cooldown = 0;
      o.on = o.contact = false;
      o.sup = o.hit = null;
      o.impact = 0;
      o.sleep = true;
      o.m.position.copy(o.p);
      o.m.visible = true;
    }
  };

  const target = V();
  const correction = new THREE.Quaternion();

  function stepProps(dt, me, audio, physics, onDrop) {
    const speed = hypot(me.v.x, me.v.z);
    for (let i = 0; i < props.length; i++) {
      const o = props[i],
        p = o.p,
        v = o.v;
      const dx = p.x - me.p.x,
        dz = p.z - me.p.z,
        dy = p.y - me.p.y;
      const reach = me.hw + 0.02 + o.r;
      if (
        dy > -0.04 &&
        dy < 0.38 &&
        dx * dx + dz * dz < reach * reach &&
        speed > 0.25 &&
        physics.visivel(me.p, p)
      ) {
        const d = hypot(dx, dz);
        const k = max(0.65, speed * 0.88) * (0.62 + 0.38 * me.g.peso);
        const nx = d > 0.001 ? dx / d : me.v.x / speed,
          nz = d > 0.001 ? dz / d : me.v.z / speed;
        if (o.sleep) {
          o.w.set(nz * 8, rr(-3, 3), -nx * 8);
          v.y = 0.38;
        }
        o.sleep = false;
        o.still = 0;
        v.x = lerp(v.x, nx * k, 0.38);
        v.z = lerp(v.z, nz * k, 0.38);
      }
      if (o.sleep) continue;
      o.cooldown = max(0, o.cooldown - dt);
      physics.moveProp(o, dt);
      if (o.contact && o.vy0 < -1.2) onDrop(o);
      if (o.impact > 1 && !o.cooldown) {
        audio?.drop(o.som, min(1, o.impact / 3.5));
        o.cooldown = 0.105;
      }
      if (o.contact) {
        o.w.set(v.z / o.r, o.w.y * 0.96, -v.x / o.r);
        if (o.kind === 'cil') {
          // Um cilindro deitado apoia-se no raio, não na meia altura.
          const half = lerp(o.half, o.r, 1 - exp(-dt * 12));
          p.y += half - o.half;
          o.half = half;
          o.h = 2 * half;
        }
      }
      const wl = o.w.length();
      if (o.kind === 'chato' && Math.abs(o.w.y) > 0.01) {
        _tq.setFromAxisAngle(_ax.set(0, 1, 0), o.w.y * dt);
        o.q.premultiply(_tq).normalize();
      } else if (wl > 0.01 && o.kind !== 'chato') {
        _tq.setFromAxisAngle(_ax.copy(o.w).divideScalar(wl), wl * dt);
        o.q.premultiply(_tq).normalize();
      }
      if (o.contact && o.kind === 'cil') {
        _ax.set(0, 1, 0).applyQuaternion(o.q);
        target.copy(_ax).setY(0).normalize();
        if (target.lengthSq() < 0.1) target.set(1, 0, 0);
        _tq.setFromUnitVectors(_ax, target);
        o.q.premultiply(correction.identity().slerp(_tq, 1 - exp(-dt * 10)));
      }
      o.still = o.contact && v.lengthSq() < 0.004 ? o.still + dt : 0;
      if (o.still > 0.4) {
        o.sleep = true;
        v.set(0, 0, 0);
      }
      if (physics.foraDaCasa(p)) {
        p.set(o.o[0], o.o[1] + o.hy, o.o[2]);
        v.set(0, 0, 0);
        o.q.identity();
        o.half = o.hy;
        o.sup = o.hit = null;
        o.on = o.contact = false;
        o.h = 2 * o.hy;
        o.sleep = true;
      }
      o.m.position.copy(p);
    }
  }
  return { props, kickProp, resetProps, stepProps };
}

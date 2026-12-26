// Fixture injetada só pelo Playwright. O cliente publicado não contém atalhos de teste.
export function installFixtures() {
  const g = window.__gatasGame,
    me = g.me,
    list = g.roaches.roaches;
  const check = (ok, text) => {
    if (!ok) throw Error(text);
  };
  const tick = (n = 1, dt = 1 / 120) => {
    for (let i = 0; i < n; i++) g.tick(dt);
  };
  function place(x, y, z, yaw = Math.PI) {
    me.p.set(x, y, z);
    me.ok.copy(me.p);
    me.v.set(0, 0, 0);
    Object.assign(me, {
      on: true,
      act: null,
      at: 0,
      yaw,
      sp: 0,
      face: null,
      sup: null,
      inv: 0,
      wind: 0,
      coy: 0,
      travel: 0
    });
    g.keys.clear();
    g.camCtrl.resetForPlay(yaw);
    g.activeCat.visY = y;
    g._acc = 0;
  }
  function isolate() {
    g.newGame();
    for (const r of list) {
      r.st = 'hide';
      r.p.set(10.47, 0.001, 6.16);
      r.v.set(0, 0, 0);
    }
    g.sayTimer = 0;
    g.ui.hideBanner();
  }
  function enemy(x, y, z, big = false) {
    const r = list.find((q) => !!q.big === big && !q.dead);
    Object.assign(r, { st: 'stun', t: 4, on: true });
    r.p.set(x, y, z);
    r.v.set(0, 0, 0);
    return r;
  }
  function valid(body = me) {
    const p = body.p;
    return !g.physics.foraDaCasa(p) && g.physics.freeAt(p.x, p.y, p.z, body.hw, body.h);
  }
  function cameraSafe() {
    const eye = g.camera.position,
      pivot = g.camCtrl.anchor;
    check(!g.physics.foraDaCasa(eye), 'Câmera externa');
    const d = eye.clone().sub(pivot),
      len = d.length();
    check(g.physics.rayCols(pivot, d.normalize(), len, 0) >= len - 0.001, 'Vista obstruída');
    check(
      !g.physics.cameraCols.some(
        (c) => eye.x > c.x0 && eye.x < c.x1 && eye.y > c.y0 && eye.y < c.y1 && eye.z > c.z0 && eye.z < c.z1
      ),
      'Câmera dentro de sólido'
    );
  }
  function stairs(dir) {
    isolate();
    place(dir > 0 ? 0.61 : 6.67, dir > 0 ? 0.0001 : 2.9001, 0.58, (Math.PI * dir) / 2);
    const ys = new Set();
    g.keys.add('KeyW');
    for (let i = 0; i < (me.g.id === 'zilu' ? 180 : 230); i++) {
      tick(1, 1 / 90);
      ys.add(me.p.y.toFixed(3));
      check(valid(), 'Colisão na escada');
      cameraSafe();
    }
    g.keys.clear();
    check(ys.size === 17 && Math.abs(me.p.y - (dir > 0 ? 2.9 : 0)) < 0.002, 'Degrau omitido ' + [...ys].join(' '));
  }
  function landings() {
    isolate();
    for (const [label, x, z, y, drop = 0.41] of [
      ['sofá', 0.81, 4.06, 0.485],
      ['mesinha', 2.53, 4.04, 0.435],
      ['rack', 6.12, 4.49, 0.505],
      ['mesa', 9.13, 4.2, 0.765],
      ['cadeira', 8.65, 3.81, 0.482],
      ['bancada', 10.33, 0.42, 0.9, 0.125],
      ['fogão', 9.32, 0.52, 0.926, 0.1],
      ['cama casal', 3.51, 4.88, 3.455],
      ['cama solteiro', 11.4, 5.75, 3.435],
      ['manta', 11.4, 5.36, 3.47],
      ['cômoda', 9.32, 0.329, 3.68],
      ['cuba', 7.02, 3.11, 3.805],
      ['areia', 6.62, 5.05, 2.999]
    ]) {
      place(x, y + drop, z);
      me.on = false;
      for (let i = 0; i < 62; i++) g._stepMe(1 / 120);
      check(valid() && me.on && Math.abs(me.p.y - y) < 0.002, label + ' ' + me.p.toArray());
    }
    for (const [x, y, z] of [
      [0.36, 0, 0.33],
      [0.81, 0.485, 4.06],
      [8.65, 0.482, 3.81],
      [11.4, 3.435, 5.75],
      [5.68, 2.9, 0.58],
      [11.13, 0, 6.59]
    ]) {
      place(x, y + 0.001, z);
      tick(10);
      check(valid(), 'Ponto de órbita inválido');
      for (let i = 0; i < 135; i++) {
        g.camCtrl.turn(-0.059, Math.sin(i * 0.14) * 0.028, 1);
        if (i % 15 === 0) g.camCtrl.addShake(0.72);
        tick(1, 1 / 60);
        cameraSafe();
      }
    }
  }
  function roachRun() {
    g.newGame();
    const last = list.map((r) => r.p.clone()),
      rest = new Uint16Array(list.length);
    for (let i = 0; i < 120 * 120; i++) {
      g.roaches.step(1 / 120, me, 'over', i / 120, g.physics, null, null, g._callbacks);
      for (const r of list) {
        const d = r.p.distanceTo(last[r.i]);
        check(valid(r) && d < 0.12, 'IA em posição inválida ' + r.i + ' ' + r.p.toArray());
        rest[r.i] = r.st === 'walk' && d < 0.00032 ? rest[r.i] + 1 : 0;
        check(rest[r.i] < 120, 'IA sem avanço ' + r.i);
        last[r.i].copy(r.p);
      }
    }
  }
  window.fixture = {
    g,
    me,
    list,
    check,
    tick,
    place,
    isolate,
    enemy,
    valid,
    stairs,
    landings,
    cameraSafe,
    roachRun
  };
}

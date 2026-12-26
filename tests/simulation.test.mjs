import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { V, setSeed, rr } from '../src/core/math.js';
import { Simulation, FIXED_STEP as dt, loadSimulation } from '../src/core/wasmSim.js';
import { PhysicsWorld, GRAVITY } from '../src/core/physics.js';

const bytes = await readFile(new URL('../public/wasm/sim_core.wasm', import.meta.url));
const url = 'data:application/wasm;base64,' + bytes.toString('base64');
const box = (x0, y0, z0, x1, y1, z1, opts = {}) => ({ x0, y0, z0, x1, y1, z1, cam: true, surf: 'liso', ...opts });
const floor = box(0, -0.15, 0, 12, 0, 7);
const steps = Array.from({ length: 15 }, (_, i) =>
  box(1.6 + i * 0.27, 0, 0, 1.6 + (i + 1) * 0.27, ((i + 1) * 2.9) / 16, 1.15, { step: true })
);
const cols = [
  floor,
  ...steps,
  box(5.65, 2.76, 0, 12, 2.9, 1.15),
  box(0, 0, -0.15, 12, 5.6, 0, { wall: true }),
  box(4, 0, 2, 4.12, 2.9, 6, { wall: true }),
  box(5, 0.69, 2, 7, 0.765, 4, { surf: 'madeira' }),
  box(7, 0, 4, 8, 0.56, 6, { surf: 'macio' })
];
const body = (x, y, z) => ({
  p: V(x, y, z),
  v: V(),
  h: 0.38,
  hw: 0.15,
  on: true,
  half: 0.045,
  bounce: 0.38,
  drag: 2.5,
  side: 1,
  yaw: 0
});

test('WASM sem imports, ABI íntegra e fallback quando o download é inválido', async () => {
  assert.equal(WebAssembly.Module.imports(await WebAssembly.compile(bytes)).length, 0);
  assert.equal((await loadSimulation(url)).backend, 'wasm');
  assert.equal((await loadSimulation('data:application/wasm,invalido')).backend, 'js');
});

test('paridade exata dos buffers C++ e JS, incluindo quinas, obstáculos e quique', async () => {
  const js = new Simulation(),
    wasm = await loadSimulation(url);
  js.setColliders(cols);
  wasm.setColliders(cols);
  setSeed(4200);
  const memory = wasm.state.buffer;
  const run = js.step;
  js.input = new Float32Array(js.state.length);
  js.step = () => {
    js.input.set(js.state);
    run();
  };
  for (let j = 0; j < 24000; j++) {
    const kind = j % 3,
      b = body(rr(0.1, 11.8), j % 5 ? rr(0, 4) : 0.0001, rr(0.05, 6.95));
    b.v.set(rr(-5, 5), rr(-12, 6), rr(-5, 5));
    b.yaw = rr(-3.14, 3.14);
    b.side = j % 2 ? 1 : -1;
    b.on = j % 4 !== 0;
    js.move(b, dt, kind === 2 ? 0 : 0.21, GRAVITY, kind, 1.4, 0.13, true);
    // Reproduz a mesma entrada usando uma cópia anterior às integrações.
    wasm.state.set(js.input);
    wasm.step();
    for (let i = 0; i < wasm.state.length; i++)
      assert.equal(wasm.state[i], js.state[i], `passo ${j}, índice ${i}`);
  }
  assert.equal(wasm.state.buffer, memory);
});

for (const backend of ['js', 'wasm']) {
  test(backend + ' | 15 degraus nos dois sentidos, parede, vão livre e aterrissagem', async () => {
    const physics = new PhysicsWorld(backend === 'js' ? new Simulation() : await loadSimulation(url));
    physics.setColliders(cols, []);
    for (const dir of [1, -1]) {
      const cat = body(dir > 0 ? 1 : 6.3, dir > 0 ? 0.0001 : 2.9001, 0.56);
      const heights = new Set();
      cat.v.x = dir * 3.6;
      for (let i = 0; i < 176; i++) {
        physics.moveBody(cat, dt, 0.21, GRAVITY);
        heights.add(Math.round(cat.p.y * 100));
        assert.ok(cat.on);
        assert.ok(
          physics.freeAt(cat.p.x, cat.p.y, cat.p.z, cat.hw, cat.h),
          JSON.stringify({ i, dir, p: cat.p, sup: cat.sup })
        );
      }
      assert.equal(heights.size, 17);
      assert.ok(Math.abs(cat.p.y - (dir > 0 ? 2.9 : 0)) < 0.001);
    }
    const cat = body(3.4, 0, 3);
    cat.v.x = 6;
    for (let i = 0; i < 30; i++) physics.moveBody(cat, dt, 0.21, GRAVITY);
    assert.ok(Math.abs(cat.p.x - 3.85) < 0.001);
    assert.equal(physics.visivel(cat.p, V(5, 0, 3)), false);
    assert.ok(Math.abs(physics.rayCols(cat.p, V(1, 0, 0), 3, 0.1) - 0.05) < 0.001);
    cat.p.set(6, 1.3, 3);
    cat.on = false;
    for (let i = 0; i < 70; i++) physics.moveBody(cat, dt, 0.21, GRAVITY);
    assert.equal(cat.surf, 'madeira');
    assert.ok(Math.abs(cat.p.y - 0.765) < 0.001);
    cat.p.set(6, 0, 3);
    cat.v.y = 6;
    cat.on = false;
    for (let i = 0; i < 12; i++) {
      physics.moveBody(cat, dt, 0.21, GRAVITY);
      assert.ok(cat.p.y + cat.h < 0.69);
    }
  });
  test(backend + ' | desvio de beirada e prop com restituição e repouso', async () => {
    const p = new PhysicsWorld(backend === 'js' ? new Simulation() : await loadSimulation(url));
    p.setColliders(cols, []);
    const r = body(6, 0.7651, 3.91);
    r.hw = 0.07;
    r.h = 0.06;
    p.moveRoach(r, dt, 1.4, 0.9, true, GRAVITY);
    assert.ok(Math.abs(r.v.x) > 1);
    assert.equal(r.v.z, 0);
    const o = body(2, 1, 4);
    o.h = 0.09;
    o.hw = 0.045;
    o.on = false;
    let bounced = false;
    for (let i = 0; i < 350; i++) {
      p.moveProp(o, dt);
      if (o.impact > 2 && o.v.y > 0) bounced = true;
    }
    assert.ok(bounced && o.on && o.v.lengthSq() < 0.001);
    assert.ok(Math.abs(o.p.y - o.half) < 0.001);
  });
}

import test from 'node:test';
import assert from 'node:assert/strict';
import { Resolution } from '../src/core/resolution.js';

function run(profile, fps, seconds) {
  let changes = 0;
  for (let i = 0; i < fps * seconds; i++) if (profile.sample(1 / fps)) changes++;
  return changes;
}

test('Um quadro lento ou a volta de uma aba não reduz a resolução', () => {
  const r = new Resolution();
  r.configure(1920, 1080, false);
  run(r, 60, 1);
  assert.equal(r.sample(0), false);
  assert.equal(r.sample(3), false);
  assert.equal(run(r, 60, 3), 0);
  assert.equal(r.scale, 1);
});

test('A fila de comandos do início não mascara a queda ao esperar a GPU', () => {
  const r = new Resolution();
  r.configure(1920, 1080, false);
  run(r, 500, 0.2);
  run(r, 32, 0.7);
  assert.ok(r.scale < 0.7);
});

test('Carga sustentada reduz a resolução e a recuperação exige margem por várias janelas', () => {
  const r = new Resolution();
  r.configure(1920, 1080, false);
  assert.ok(run(r, 30, 4) > 0);
  assert.equal(r.scale, r.min);
  assert.ok(1920 * 1080 * r.scale * r.scale >= 719999);
  assert.equal(run(r, 60, 8), 0);
  assert.equal(run(r, 90, 1), 0);
  assert.ok(run(r, 90, 25) > 0);
  assert.equal(r.scale, 1);
});

test('Mobile tem orçamento próprio e preserva telas pequenas', () => {
  const r = new Resolution();
  r.configure(1055, 487, true);
  assert.equal(run(r, 45, 5), 0);
  assert.ok(run(r, 25, 3) > 0);
  assert.equal(r.scale, r.min);
  r.configure(320, 640, true);
  assert.equal(run(r, 20, 3), 0);
  assert.equal(r.scale, 1);
});

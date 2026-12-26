import { interactions } from '../tests/browser/interactions.mjs';
import { combat } from '../tests/browser/combat.mjs';
import assert from 'node:assert/strict';
import { profiles, withBrowser, openGame } from '../tests/browser/harness.mjs';
import { installFixtures } from '../tests/browser/fixtures.mjs';

async function testProfile(browser, profile) {
  const { page, press, frame, finish, mobile } = await openGame(browser, profile);
  const action = async (button, key) => (mobile ? press(button) : page.keyboard.press(key));
  await page.evaluate(installFixtures);
  await frame(80, 'titulo-bilili');
  await press('[data-g="zilu"]');
  await frame(220, 'titulo-zilu');
  await page.evaluate(() => {
    const { g, me, check, tick } = window.fixture;
    check(me.g.id === 'zilu' && g.cats.zilu.root.visible && !g.cats.bilili.root.visible, 'Seleção da Ziluzinha');
    const x = g.camera.position.x;
    tick(42);
    check(g.camera.position.x !== x && g.noite.k > 0.9, 'Câmera do título');
  });
  await page.waitForFunction(() => window.__gatasGame.audio.c?.state === 'running');
  await press('#mute');
  assert.equal(await page.locator('#mute').getAttribute('aria-pressed'), 'true');
  await press('#mute');
  await press('[data-g="bilili"]');
  await frame(100);
  await press('#go');
  await frame(52, 'sala');
  // Inclui o resultado do shader, antes do HUD, mesmo sem salvar capturas.
  // A parede de reboco entre a televisão e a porta deve estar iluminada.
  await page.evaluate(() => {
    const { g, check } = window.fixture;
    g.post.render(g.scene, g.camera);
    const c = document.createElement('canvas');
    c.width = c.height = 8;
    const ctx = c.getContext('2d');
    const { width: w, height: h } = g.canvas;
    ctx.drawImage(g.canvas, 0.599 * w, 0.108 * h, 0.032 * w, 0.04 * h, 0, 0, 8, 8);
    const pixels = ctx.getImageData(0, 0, 8, 8).data;
    let sum = 0;
    for (let i = 1; i < pixels.length; i += 4) sum += pixels[i];
    check(sum / 64 > 70 && sum / 64 < 250, 'Luz na parede da sala fora da faixa ' + sum / 64);
  });
  await press('#pz');
  await page.evaluate(() => {
    const { g, check } = window.fixture;
    const t = g.time;
    check(g.mode === 'paused', 'Pausa');
    // O loop prepara um quadro de pausa e depois preserva o canvas.
    g._loop(g._prevTime + 16);
    cancelAnimationFrame(g._raf);
    const n = g.renderer.info.render.frame;
    g._loop(g._prevTime + 16);
    cancelAnimationFrame(g._raf);
    check(t === g.time && n === g.renderer.info.render.frame, 'Simulação ou redesenho durante a pausa');
  });
  await press('#res');
  await action('#bJ', 'Space');
  await page.evaluate(() => {
    const { me, tick, check } = window.fixture;
    tick(2);
    check(me.wind > 0, 'Impulso do pulo');
    tick(25);
    check(!me.on && me.p.y > 0.3, 'Pulo');
    tick(120);
    check(me.on, 'Pouso');
  });
  await action('#bM', 'm');
  await frame(79, 'faro');
  await page.evaluate(() => {
    const { g, check, tick } = window.fixture;
    check(g.scent.active && g.scent.mesh.visible && !document.querySelector('#cmp').hidden, 'Faro por miado');
    tick(500);
    check(!g.scent.active, 'Duração do faro');
  });
  await page.evaluate(() => {
    const { stairs, landings, roachRun } = window.fixture;
    stairs(1);
    stairs(-1);
    landings();
    roachRun();
  });
  console.log(profile.tier, 'controles, escada, pousos, IA e câmera OK');
  await interactions({ page, frame, action, press });
  await combat({ page, frame, action, press });
  await finish();
  console.log(profile.tier, 'interações, combate, vitórias e rede OK');
}

await withBrowser(async (browser) => {
  for (const profile of profiles) await testProfile(browser, profile);
  const { page, finish, frame, press } = await openGame(
    browser,
    { ...profiles[1], width: 390, height: 844 },
    { fallback: true }
  );
  await page.evaluate(installFixtures);
  await frame(70, 'retrato-titulo');
  await press('#go');
  await frame(48);
  await press('#bM');
  for (const [width, height] of [
    [390, 844],
    [320, 640],
    [568, 320],
    [640, 360]
  ]) {
    await page.setViewportSize({ width, height });
    await page.waitForFunction(
      () => Math.abs(window.__gatasGame.camera.aspect - window.innerWidth / window.innerHeight) < 0.001
    );
    await frame(16, 'toque-' + width);
    await page.evaluate(() => {
      const { check } = window.fixture;
      const box = (sel) => document.querySelector(sel).getBoundingClientRect();
      const clear = (a, b) => a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom;
      const buttons = box('#sub div');
      for (const [a, b] of [
        ['#vit', '#cnt'],
        ['#cmp', '#vit'],
        ['#cmp', '#cnt'],
        ['#cmp', '#msg']
      ]) {
        check(clear(box(a), box(b)), 'Sobreposição entre ' + a + ' e ' + b + ' em ' + window.innerWidth);
      }
      for (const selector of ['#msg', '#cmp', '#bM', '#bS', '#bJ']) {
        const r = box(selector);
        check(
          r.width > 0 &&
            r.left >= 0 &&
            r.right <= window.innerWidth &&
            r.bottom <= window.innerHeight &&
            r.top >= 0,
          'Fora da tela ' + selector
        );
        check(clear(buttons, r), 'Sobreposição com os ajustes ' + selector + ' em ' + window.innerWidth);
      }
    });
  }
  await page.evaluate(() => {
    const { stairs, landings } = window.fixture;
    stairs(1);
    stairs(-1);
    landings();
  });
  await finish();
  console.log('Fallback JS com resposta WASM inválida OK');
});

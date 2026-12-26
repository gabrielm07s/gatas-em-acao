import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import { chromium } from 'playwright-core';

export const profiles = [
  { tier: 'high', width: 1280, height: 720, dpr: 1 },
  { tier: 'mobile', width: 844, height: 390, dpr: 2 }
];

export async function withBrowser(fn) {
  const browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || 'chrome',
    headless: true,
    args: [
      '--enable-gpu',
      '--ignore-gpu-blocklist',
      '--disable-background-timer-throttling',
      '--disable-frame-rate-limit',
      '--disable-gpu-vsync'
    ]
  });
  try {
    await fn(browser);
  } finally {
    await browser.close();
  }
}

export async function openGame(browser, profile, { fallback = false } = {}) {
  const base = new URL(process.argv[2] || 'http://localhost:5173/');
  const mobile = profile.tier === 'mobile';
  const page = await browser.newPage({
    viewport: { width: profile.width, height: profile.height },
    isMobile: mobile,
    hasTouch: mobile,
    deviceScaleFactor: profile.dpr
  });
  const requests = new Set(),
    issues = [];
  page.on('pageerror', (e) => issues.push(String(e.stack || e)));
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') issues.push(m.text().slice(0, 600));
  });
  page.on('requestfailed', (r) => issues.push(r.url() + ' ' + r.failure()?.errorText));
  page.on('response', (r) => {
    if (r.status() >= 400) issues.push(r.status() + ' ' + r.url());
    const u = new URL(r.url());
    if (u.protocol === base.protocol && u.origin === base.origin) {
      if (!u.pathname.startsWith(base.pathname)) issues.push('Fora da base ' + u.pathname);
      requests.add(u.pathname.slice(base.pathname.length));
    }
  });
  if (fallback)
    await page.route('**/sim_core.wasm', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/wasm',
        body: 'invalid'
      })
    );
  await page.goto(base.href, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.__gatasGame || document.querySelector('#err'), undefined, {
    timeout: 90000
  });
  const state = await page.evaluate(async () => {
    const g = window.__gatasGame;
    if (!g) throw Error(document.querySelector('#err')?.textContent);
    cancelAnimationFrame(g._raf);
    await document.fonts.ready;
    for (const sel of ['link[rel="manifest"]', 'link[rel="icon"]']) {
      const response = await fetch(document.querySelector(sel).href);
      if (!response.ok) throw Error(response.url);
    }
    return [g.qualityTier, g.physics.sim.backend, g.mode];
  });
  assert.deepEqual(state, [profile.tier, fallback ? 'js' : 'wasm', 'title']);
  assert(requests.has('wasm/sim_core.wasm'));
  for (const name of ['bilili', 'ziluzinha', 'barata_alada', 'barata_comum', 'caixa_areia', 'tigela', 'petisco']) {
    const path = 'assets/models/' + (mobile ? 'mobile/' : '') + name + '.glb';
    assert(requests.has(path), 'Falta ' + path);
  }
  const press = async (selector) => (mobile ? page.locator(selector).tap() : page.locator(selector).click());
  const frame = async (count = 1, name = '') => {
    await page.evaluate((n) => {
      const g = window.__gatasGame;
      for (let i = 0; i < n; i++) g.tick(1 / 120);
      g.post.render(g.scene, g.camera);
    }, count);
    if (name && process.env.SHOTS) {
      if (name.includes('titulo') || name === 'sala' || name === 'toque-390') {
        await page.waitForFunction(
          () => Number(window.getComputedStyle(window.__gatasGame.canvas).opacity) > 0.98
        );
        await page.evaluate(() =>
          Promise.all(
            document
              .getAnimations()
              .filter((a) => a.transitionProperty === 'opacity')
              .map((a) => a.finished.catch(() => {}))
          )
        );
      }
      await mkdir(process.env.SHOTS, { recursive: true });
      await page.screenshot({
        path: process.env.SHOTS + '/' + profile.tier + '-' + name + '.jpg',
        scale: 'css',
        quality: 94
      });
    }
  };
  const finish = async () => {
    await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => resolve(true))));
    await page.close();
    assert.deepEqual(issues, []);
  };
  return { page, frame, press, mobile, finish };
}

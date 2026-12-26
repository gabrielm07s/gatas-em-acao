import { withBrowser, profiles, openGame } from '../tests/browser/harness.mjs';
import { installFixtures } from '../tests/browser/fixtures.mjs';

// Conta do primeiro passe de profundidade ao último quad, inclusive reflexos e sombras.
// O limite de apresentação fica desativado no Chrome de teste. A simulação continua a 120 Hz.
async function measure(placeName) {
  const { g, place } = window.fixture;
  const { me, renderer } = g,
    info = renderer.info,
    gl = renderer.getContext();
  const extension = gl.getExtension('WEBGL_debug_renderer_info');
  info.autoReset = false;
  g.newGame();
  if (placeName === 'escada') place(0.61, 0.0001, 0.58, Math.PI / 2);
  if (placeName === 'quarto') place(8.77, 2.901, 3.57, 0.97);
  if (placeName === 'banheiro') place(6.27, 2.901, 3.51, 1.88);
  const movement = placeName === 'escada';
  const maxFrames = movement ? 1600 : 300;
  const times = new Float64Array(maxFrames);
  let n = 0,
    last = 0,
    calls = 0,
    triangles = 0,
    mirrors = 0;
  let warm = 72;
  return new Promise((resolve, reject) => {
    function draw(t) {
      try {
        const delta = t - last;
        last = t;
        if (warm === 0 && movement) g.keys.add('KeyW');
        info.reset();
        g.tick(Math.min(0.05, delta / 1000 || 1 / 60));
        g.post.render(g.scene, g.camera);
        if (warm > 0) warm--;
        else {
          times[n++] = delta;
          calls += info.render.calls;
          triangles += info.render.triangles;
          if (g.level.mirror.visible) mirrors++;
        }
        if (n < maxFrames && !(movement && me.p.x >= 6.5)) {
          requestAnimationFrame(draw);
          return;
        }
        g.keys.clear();
        if (movement && me.p.y < 2.88) throw Error('Não chegou ao patamar');
        if (placeName === 'banheiro' && !mirrors) throw Error('Espelho fora da vista');
        const sample = times.subarray(0, n).sort();
        resolve({
          quality: g.qualityTier,
          place: placeName,
          size: window.innerWidth + '×' + window.innerHeight,
          internal: g.post.rt.width + '×' + g.post.rt.height,
          frames: n,
          fps: +((1000 * n) / sample.reduce((a, b) => a + b)).toFixed(1),
          calls: +(calls / n).toFixed(1),
          triangles: Math.round(triangles / n),
          maxms: +sample[n - 1].toFixed(1),
          p95ms: +sample[Math.floor(n * 0.95)].toFixed(2),
          mirror: mirrors > 0,
          backend: g.physics.sim.backend,
          gpu: extension ? gl.getParameter(extension.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
        });
      } catch (error) {
        reject(error);
      }
    }
    requestAnimationFrame(draw);
  });
}

await withBrowser(async (browser) => {
  const rows = [];
  for (const profile of profiles) {
    const view =
      process.env.FULL_HD && profile.tier === 'high' ? { ...profile, width: 1920, height: 1080 } : profile;
    const { page, press, finish } = await openGame(browser, view);
    await page.evaluate(installFixtures);
    await press('#go');
    for (const name of ['sala', 'escada', 'quarto', 'banheiro']) {
      const { gpu, ...data } = await page.evaluate(measure, name);
      if (!rows.length) console.log(gpu);
      rows.push(data);
      console.log(JSON.stringify(data));
    }
    await finish();
  }
});

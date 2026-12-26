export async function combat({ page, frame, action, press }) {
  for (const cat of ['bilili', 'zilu']) {
    if (cat === 'zilu') {
      await press('#sel2');
      await press('[data-g="zilu"]');
      await press('#go');
      await page.evaluate(() => {
        const { stairs, landings } = window.fixture;
        stairs(1);
        stairs(-1);
        landings();
      });
    }
    await page.evaluate((id) => {
      const { g, me, place, check, tick, isolate, enemy } = window.fixture;
      isolate();
      check(me.g.id === id, 'Gata incorreta');
      place(3.84, 0.0131, 3.68);
      tick(70);
      const target = enemy(3.84, 0.001, 2.76, id === 'zilu');
      window.fixture.energy = me.en;
      window.fixture.target = target;
      g.camCtrl.idle = 0;
    }, cat);
    await action('#bS', 'k');
    if (cat === 'bilili') {
      await frame(22, 'barrigada-ar');
      await page.evaluate(() => {
        const { g, me, tick, check } = window.fixture;
        check(
          me.act === 'up' &&
            Math.abs(g.activeCat.roll) > 1.4 &&
            Math.abs(me.en - (window.fixture.energy - 20 + (22 * 5.5) / 120)) < 0.06,
          'Impulso da Barrigada'
        );
        for (let i = 0; i < 90 && me.act !== 'land'; i++) tick();
        const shock = g.fx.rings.find((r) => r.m.visible && r.m.material.uniforms.uM.value === 0);
        check(me.act === 'land' && g.hitstop >= 0.065 && g.camCtrl.shake > 0, 'Impacto da Barrigada');
        check(shock && Math.abs(shock.m.position.y - me.sup.y1 - 0.004) < 0.0001, 'Onda acima do chão');
      });
      await frame(22, 'barrigada-impacto');
      await page.evaluate(() => {
        const { g, check, tick, target } = window.fixture;
        check(target.dead && target.kind === 'slam' && target.flat < 0.3 && g.camCtrl.recoil > 0.1, 'Esmagamento');
        tick(77);
        check(Math.abs(target.roll) > 2.9, 'Capotamento');
      });
    } else {
      await frame(8, 'bote');
      await page.evaluate(() => {
        const { g, me, check, tick, target } = window.fixture;
        for (let i = 0; i < 44 && me.act !== 'coelho'; i++) tick();
        check(me.pr === target && target.st === 'preso', 'Bote não agarrou a alada');
        tick(43);
        check(g.camCtrl.camZ > 0.8 && target.p.distanceTo(g.activeCat.chest) < 0.001, 'Agarrão fora do peito');
      });
      await frame(8, 'coelhinho');
      await page.evaluate(() => {
        const { g, me, check, tick, target } = window.fixture;
        let min = Infinity,
          max = -Infinity;
        for (let i = 0; i < 160 && me.act === 'coelho'; i++) {
          tick();
          const legs = g.activeCat.nodes;
          const angle = legs.paw_bl.rotation.x - legs.paw_br.rotation.x;
          min = Math.min(min, angle);
          max = Math.max(max, angle);
        }
        check(max > 0.6 && min < -0.6 && me.n === 7, 'Alternância dos chutes');
        check(me.act === 'solta' && !me.pr && target.dead && target.kind === 'coelho', 'Nocaute');
      });
      await frame(22, 'soltura');
      await page.evaluate(() => {
        const { g, me, tick, check } = window.fixture;
        tick(75);
        check(me.on && me.act === null && Math.abs(g.activeCat.roll) < 0.08, 'Retorno às quatro patas');
      });
    }
    await page.evaluate(() => {
      const { g, me, list, tick, check } = window.fixture;
      // Encurta a caça. A última baixa ainda percorre o fluxo real do jogo.
      for (const r of list) if (!r.dead) g.bateRoach(r, 100, 'claw', 0, 1, 1);
      tick(500);
      check(g.mode === 'over' && g.kills === 15 && me.act === 'win' && me.on, 'Fim de fase');
      const pose = me.g.id === 'bilili' ? Math.abs(g.activeCat.roll) > 2.7 : g.activeCat.fold > 0.95;
      check(pose && document.querySelector('#over.win'), 'Pose de vitória');
    });
    await page.waitForFunction(() => !document.body.classList.contains('corte'));
    if (process.env.SHOTS)
      await page.waitForFunction(
        () => Number(window.getComputedStyle(document.querySelector('#hud')).opacity) < 0.02
      );
    await frame(4, 'vitoria-' + cat);
  }
}

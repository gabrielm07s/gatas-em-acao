export async function interactions({ page, frame, action, press }) {
  await page.evaluate(() => {
    const { g, me, check, tick, isolate, place } = window.fixture;
    isolate();
    place(3.4, 0.0001, 2.2);
    me.hp = 30;
    me.en = 12;
    tick(2);
    check(!g.items.treats[0].on && me.hp === 45 && me.en >= 42 && me.chew > 0, 'Petisco');
    place(10.91, 0.001, 5.1, Math.PI / 2);
    tick(7);
    check(g.useNow?.k === 'eat', 'Tigela inacessível');
  });
  await action('#bU', 'e');
  await frame(93, 'racao');
  await page.evaluate(() => {
    const { g, me, check, tick, place } = window.fixture;
    check(me.act === 'eat' && g.activeCat.nodes.head.rotation.x > 0.38, 'Mastigação');
    tick(90);
    check(me.hp === 85 && me.en === 100 && g.items.bowls[1].t > 30, 'Cura e recarga');
    place(6.11, 2.901, 5.05, Math.PI / 2);
    tick(12);
    check(g.useNow?.k === 'dig', 'Areia inacessível');
  });
  await action('#bU', 'f');
  await frame(91, 'areia');
  await page.evaluate(() => {
    const { g, me, tick, check } = window.fixture;
    check(me.act === 'dig' && me.p.distanceTo(g.items.litterModel.position) < 0.13, 'Entrada na caixa');
    tick(150);
    check(me.zoom > 9 && g.G.uZoomies.value > 0.5 && g.litterCd > 24 && me.en === 100, 'Zoomies');
  });
  await frame(7, 'zoomies');

  await page.evaluate(() => {
    const { g, isolate, place, list, tick } = window.fixture;
    isolate();
    place(2.55, 0.4351, 4.11);
    list[1].p.set(3.49, 0.0001, 2.65);
    tick(12);
    window.fixture.drops = 0;
    const callback = g._onDrop;
    g._onDrop = (o) => {
      window.fixture.drops++;
      callback(o);
    };
  });
  await action('#bC', 'j');
  await frame(57, 'unhada');
  await page.evaluate(() => {
    const { g, me, list, tick, check, isolate, place } = window.fixture;
    const mug = g.level.props[0];
    check(!mug.sleep && mug.p.z < 3.5, 'Unhada na caneca');
    tick(138);
    check(
      window.fixture.drops && mug.p.y < 0.14 && list[1].mark > 0 && list[1].st !== 'hide',
      'Revelação por queda'
    );
    isolate();
    const remote = g.level.props.find((o) => o.som === 'plastic' && o.kind === 'chato');
    place(0.75, 0.4851, 4.25, Math.PI / 2);
    me.v.x = 1.3;
    g.keys.add('KeyW');
    tick(32);
    g.keys.clear();
    check(!remote.sleep && remote.p.x > 1, 'Empurrão com o corpo');
    tick(148);
    check(remote.p.y < 0.12, 'Controle ficou no sofá');
  });
  await frame(1, 'controle');
  await page.evaluate(() => {
    const { g, list, isolate, place, tick, check } = window.fixture;
    isolate();
    place(3.84, 0.0131, 3.68);
    for (let i = 0; i < 11; i++) list[i].dead = true;
    g.kills = 11;
    tick(4);
    check(!g.scent.active, 'Faro deve começar com três restantes');
    list[11].dead = true;
    g.kills = 12;
    list[12].p.set(3.72, 2.901, 3.87);
    tick(75);
    check(g.scent.direction === 1 && g.scent.active, 'Faro deve indicar o andar de cima');
    place(1.26, 0.001, 0.58, Math.PI / 2);
    g.scent.meow(g.clock);
    tick(74);
    const { mesh } = g.scent,
      matrices = mesh.instanceMatrix.array;
    check(mesh.visible && mesh.count === 5 && g.scent.direction === 1, 'Pegadas na entrada da escada');
    for (let i = 0; i < mesh.count; i++) {
      const offset = i * 16 + 12;
      const y = matrices[offset + 1];
      const support = g.physics.supportAt(matrices[offset], matrices[offset + 2], y, 0);
      const ground = support.y1;
      if (support.step)
        check(Math.abs(matrices[offset] - (support.x0 + support.x1) * 0.5) < 0.001, 'Pegada na quina do degrau');
      check(y > ground && y - ground < 0.05, 'Pegada sem apoio');
    }
    check(matrices[(mesh.count - 1) * 16 + 13] - matrices[13] > 0.5, 'O Faro não acompanha a subida');
  });
  await frame(1, 'faro-escada');
  await page.evaluate(() => {
    const { g, list, place, tick, check } = window.fixture;
    list[12].p.set(4.25, 0.001, 2.71);
    g.scent.meow(g.clock);
    place(3.71, 3.456, 4.81);
    tick(59);
    check(g.scent.direction === -1 && g.scent.active, 'Faro deve indicar o térreo');
  });
  await frame(1, 'faro-andar');
  await page.evaluate(() => {
    const { g, me, isolate, place, tick, check, enemy } = window.fixture;
    isolate();
    place(3.84, 0.0131, 3.68);
    const r = enemy(3.84, 0.001, 2.63, true);
    r.st = 'chase';
    r.t = 1;
    tick(42);
    check(r.st === 'aim' && r.wing > 0.4 && me.hp === 100 && g.audio.lastWings > 0, 'Aviso antes da investida');
  });
  await frame(1, 'asas');
  await page.evaluate(() => {
    const { g, me, list, check, tick } = window.fixture;
    const r = list.find((r) => r.st === 'aim');
    tick(40);
    check(r.st === 'fly' || r.st === 'lunge', 'Contra-ataque');
    r.st = 'lunge';
    r.p.set(me.p.x, me.p.y, me.p.z - 0.18);
    r.dir = 0;
    r.t = 0.3;
    r.got = false;
    tick(2);
    check(me.hp < 100 && me.inv > 0 && me.v.z > 0, 'Recuo após dano');
    g.bateRoach(r, 13, 'claw', 0, -1, 1);
    tick(4);
    check(r.hp === 62 && g.roaches.hpMesh.visible, 'Vida da alada');
  });
  await frame(1, 'vida');
  const before = await page.evaluate(() => window.__gatasGame.qualityTier);
  for (const expected of [before === 'mobile' ? 'high' : 'mobile', before]) {
    await press('#qual');
    await page.waitForFunction(() => !window.__gatasGame.isSwappingQuality);
    await frame(2);
    await page.evaluate((tier) => {
      const { g, check } = window.fixture;
      check(
        g.qualityTier === tier && g.level.lights.sun.shadow.mapSize.x === (tier === 'mobile' ? 1024 : 2048),
        'Perfil de qualidade'
      );
    }, expected);
  }
  await page.evaluate(() => {
    const { g, me, check } = window.fixture;
    check(me.hp < 100 && g.mode === 'play' && g.items.treats.length === 16, 'Troca de qualidade reiniciou a fase');
  });
}

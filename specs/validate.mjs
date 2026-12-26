// Valida specs/data/*.json: parse, referências cruzadas e regras de design. Uso: node specs/validate.mjs
import { existsSync, readFileSync } from 'node:fs';

const errors = [];
const ok = (cond, msg) => cond || errors.push(msg);
const load = (name) => {
  try {
    return JSON.parse(readFileSync(new URL(`./data/${name}.json`, import.meta.url), 'utf8'));
  } catch (e) {
    console.error(`FALHA ${name}.json: ${e.message}`);
    process.exit(1);
  }
};
const [C, E, L, D] = ['characters', 'enemies', 'levels', 'dialogues'].map(load);
const unique = (list, where) => {
  const ids = list.map((x) => x.id);
  ok(new Set(ids).size === ids.length, `${where}: id repetido`);
  return new Set(ids);
};
const model = (file, where) => {
  const planned = ['barata_cascuda.glb', 'barata_entocada.glb', 'barata_toxica.glb', 'dona_baratona.glb'];
  const at = (dir) => existsSync(new URL(`../${dir}/${file}`, import.meta.url));
  ok(at('public/assets/models') || at('v2/game/enemies') || planned.includes(file), `${where}: modelo ${file} não existe nem está planejado`);
};

// Personagens
const damageTypes = Object.keys(C.damage_types);
const cats = unique(C.characters, 'characters');
const abilitiesOf = {};
const damageOf = {};
for (const c of C.characters) {
  const all = [...C.shared_abilities, ...c.abilities];
  abilitiesOf[c.id] = new Set(all);
  damageOf[c.id] = new Set(all.map((a) => C.abilities[a]?.damage_type).filter(Boolean));
  for (const a of all) {
    const ab = C.abilities[a];
    if (!ab) { errors.push(`${c.id}: habilidade ${a} não definida`); continue; }
    ok(ab.damage_type === null || damageTypes.includes(ab.damage_type), `${a}: damage_type inválido`);
    for (const clip of ab.clips) ok(c.animation_clips.includes(clip), `${c.id}: ${a} usa clip ${clip} fora da lista`);
  }
  for (const clip of c.animation_clips) ok(C.animation_clips[clip], `${c.id}: clip ${clip} não catalogado`);
  for (const clip of c.animation_clips)
    for (const ev of C.animation_clips[clip]?.events ?? []) {
      const at = c.clip_events?.[clip]?.[ev];
      ok(at?.length && at.every((t) => t >= 0 && t <= C.animation_clips[clip].duration_s), `${c.id}: evento ${clip}.${ev} sem segundo válido em clip_events`);
    }
  for (const clip of ['idle', 'walk', 'run', 'jump_start', 'jump_air', 'jump_land', 'basic_attack', 'special_attack',
    'interact_eat', 'interact_litter', 'meow', 'hurt', 'dialogue_talk', 'victory'])
    ok(c.animation_clips.includes(clip), `${c.id}: falta o clip obrigatório ${clip}`);
  model(c.model, c.id);
}
for (const a of Object.keys(C.abilities))
  ok(Object.values(abilitiesOf).some((s) => s.has(a)), `habilidade ${a} sem dona`);
const zilu = C.characters.find((c) => c.id === 'ziluzinha').stats;
const bili = C.characters.find((c) => c.id === 'bilili').stats;
const speedGain = zilu.speed_mps / bili.speed_mps - 1;
const jumpGain = zilu.jump_height_m / bili.jump_height_m - 1;
ok(Math.abs(speedGain - 0.3) < 0.02, `velocidade da Zilu ${speedGain} fora de ~30%`);
ok(Math.abs(jumpGain - 0.4) < 0.02, `pulo da Zilu ${jumpGain} fora de ~40%`);
ok(bili.hp > zilu.hp && bili.mass_kg > zilu.mass_kg, 'Belinha precisa ter mais HP e massa');

// Diálogos
const speakers = unique(D.speakers, 'speakers');
const portraits = new Set();
const checkLine = (l, where) => {
  ok(speakers.has(l.speaker), `${where}: falante ${l.speaker} não existe`);
  ok(D.emotions.includes(l.emotion), `${where}: emoção ${l.emotion} não existe`);
  ok(l.text?.length > 0 && l.text.length <= D.rules.max_chars_per_line, `${where}: texto vazio ou longo (${l.text?.length})`);
  portraits.add(`${D.speakers.find((s) => s.id === l.speaker)?.portrait_set}_${l.emotion}`);
};
for (const [id, s] of Object.entries(D.scenes)) s.lines.forEach((l, i) => checkLine(l, `${id}.${i}`));
for (const [id, b] of Object.entries(D.barks)) b.variants.flat().forEach((l, i) => checkLine(l, `${id}.${i}`));
for (const [id, c] of Object.entries(D.cutscenes))
  c.steps.filter((s) => s.type === 'dialogue').forEach((l, i) => checkLine(l, `${id}.${i}`));
for (const p of portraits) {
  const file = new URL(`../v2/game/portraits/${p}.webp`, import.meta.url);
  if (!existsSync(file)) { errors.push(`falta o retrato ${p}.webp`); continue; }
  const b = readFileSync(file); // cabeçalho VP8X: bit de transparência e tamanho
  ok(b.toString('latin1', 12, 16) === 'VP8X' && b[20] & 0x10 && b.readUIntLE(24, 3) === 511 && b.readUIntLE(27, 3) === 511, `${p}.webp: precisa ter 512 x 512 e transparência`);
}
const swaps = D.barks.troca_para_ziluzinha.variants.length + D.barks.troca_para_bilili.variants.length;
ok(swaps >= 10, `só ${swaps} falas de troca`);

// Inimigos: todo estado alcançável precisa oferecer, a cada gata, um caminho até causar dano
const levelEvents = new Set(['gata_proxima', 'barulho_de_objeto', 'luz_acesa', 'emboscada_errou',
  'investida_bateu_no_caixote', 'lustre_derrubado', 'dueto_sonico']);
const checkStates = (o, where) => {
  const S = o.defense_states;
  ok(S[o.initial_defense_state], `${where}: estado inicial inválido`);
  for (const [name, s] of Object.entries(S)) {
    ok(damageTypes.every((t) => typeof s.multipliers[t] === 'number') &&
      Object.keys(s.multipliers).length === damageTypes.length, `${where}.${name}: tabela de multiplicadores incompleta`);
    ok(s.next === null || S[s.next], `${where}.${name}: next inválido`);
    ok((s.duration_s === null) === (s.next === null), `${where}.${name}: duration_s e next precisam andar juntos`);
    for (const t of s.transitions) {
      ok(S[t.to], `${where}.${name}: transição para estado inexistente ${t.to}`);
      ok(t.on_hit ? damageTypes.includes(t.on_hit) : levelEvents.has(t.on_event), `${where}.${name}: gatilho inválido`);
    }
    for (const cat of cats) {
      const seen = new Set([name]);
      for (const n of seen) {
        if (S[n].next) seen.add(S[n].next);
        for (const t of S[n].transitions) if (t.on_event || damageOf[cat].has(t.on_hit)) seen.add(t.to);
      }
      const hurts = [...seen].some((n) => [...damageOf[cat]].some((t) => t !== 'sonic' && S[n].multipliers[t] >= 0.5));
      ok(hurts, `${where}.${name}: ${cat} fica sem saída`);
    }
  }
};
unique([...E.enemies, ...E.bosses], 'enemies');
const enemies = new Set(E.enemies.map((e) => e.id));
const bosses = new Set(E.bosses.map((b) => b.id));
for (const e of E.enemies) {
  checkStates(e, e.id);
  ok(D.barks[e.hint_dialogue], `${e.id}: dica ${e.hint_dialogue} não existe`);
  for (const r of e.retaliation)
    ok(e.defense_states[r.in_state] && r.on_hit.every((t) => damageTypes.includes(t)), `${e.id}: retaliação inválida`);
  model(e.model, e.id);
  for (const clip of e.animation_clips) ok(E.animation_clips[clip], `${e.id}: clip ${clip} não catalogado`);
}
// Barrigada e Coelhinho não podem resolver tudo sozinhos
for (const t of ['slam', 'grab_kick']) {
  const resist = E.enemies.filter((e) => e.defense_states[e.initial_defense_state].multipliers[t] <= 0.25).length;
  ok(resist >= 3, `${t} é eficaz de cara contra arquétipos demais (${resist} resistem)`);
}
for (const b of E.bosses) {
  model(b.model, b.id);
  const clips = { ...E.animation_clips, ...b.clip_overrides };
  for (const clip of b.animation_clips) ok(clips[clip], `${b.id}: clip ${clip} não catalogado`);
  for (const a of b.stages.flatMap((s) => s.attacks))
    ok(a.clips?.length && a.clips.every((c) => b.animation_clips.includes(c)), `${b.id}: ataque ${a.id} sem clip na lista`);
  ok(b.stages.length === 3 && b.hud.segments === 3, `${b.id}: precisa de 3 estágios`);
  ok(b.stages.reduce((s, x) => s + x.hp, 0) === b.hp_total, `${b.id}: soma dos estágios difere de hp_total`);
  ok(D.cutscenes[b.intro_cutscene] && D.scenes[b.defeat_dialogue], `${b.id}: cutscene ou derrota sem roteiro`);
  for (const s of b.stages) {
    checkStates(s, `${b.id}.estagio${s.stage}`);
    ok(!s.start_dialogue || D.scenes[s.start_dialogue], `${b.id}: diálogo ${s.start_dialogue} não existe`);
    for (const m of s.summons) ok(enemies.has(m.enemy_id), `${b.id}: invoca ${m.enemy_id} inexistente`);
  }
  for (const st of D.cutscenes[b.intro_cutscene].steps.filter((x) => x.type === 'animation'))
    ok(b.animation_clips.includes(st.clip), `${b.id}: clip ${st.clip} da cutscene não existe`);
  model(b.model, b.id);
}

// Fases
const usedDialogues = new Set([...E.bosses.flatMap((b) => [b.defeat_dialogue, ...b.stages.map((s) => s.start_dialogue)])]);
const usedEnemies = new Set();
const levelIds = unique(L.levels, 'levels');
const reach = (cat) => cat.jump_height_m - C.world.climb_margin_m;
ok(L.levels.length >= 5 && L.extension.next_order === L.levels.length + 1, 'quantidade de fases ou next_order incoerente');
L.levels.forEach((lv, i) => {
  const at = lv.id;
  const rooms = unique(lv.rooms, `${at}.rooms`);
  const room = Object.fromEntries(lv.rooms.map((r) => [r.id, r]));
  const surf = unique(lv.climbables, `${at}.climbables`);
  const surface = Object.fromEntries(lv.climbables.map((c) => [c.id, c]));
  const puzzles = unique(lv.puzzles, `${at}.puzzles`);
  ok(lv.order === i + 1 && lv.extensible === true, `${at}: order ou extensible`);
  ok(i === 0 ? lv.unlock_after === null : lv.unlock_after === L.levels[i - 1].id && levelIds.has(lv.unlock_after), `${at}: unlock_after`);
  ok([lv.map_node.x, lv.map_node.y].every((v) => v >= 0 && v <= 1), `${at}: map_node fora do mapa`);
  ok(L.extension.level_kinds.includes(lv.kind), `${at}: kind`);
  for (const r of lv.rooms) {
    const [x0, z0, x1, z1] = r.bounds_m;
    ok(x0 >= 0 && z0 >= 0 && x1 <= lv.footprint_m.width && z1 <= lv.footprint_m.depth && x0 < x1 && z0 < z1, `${at}.${r.id}: fora da planta`);
    ok(lv.floors.some((f) => f.floor_y === r.floor_y), `${at}.${r.id}: piso ${r.floor_y} não existe`);
    for (const o of lv.rooms) {
      if (o.id <= r.id || o.floor_y !== r.floor_y) continue;
      const [a0, b0, a1, b1] = o.bounds_m;
      ok(x0 >= a1 || a0 >= x1 || z0 >= b1 || b0 >= z1, `${at}: ${r.id} e ${o.id} se sobrepõem`);
    }
  }
  const inRoom = (o, what) => {
    ok(rooms.has(o.room), `${at}: ${what} em cômodo inexistente ${o.room}`);
    if (o.on && o.on !== 'chao') ok(surf.has(o.on) && surface[o.on].room === o.room, `${at}: ${what} apoiado em ${o.on}, que não está em ${o.room}`);
    for (const p of [o.position, ...(o.positions ?? [])].filter(Boolean)) {
      const r = room[o.room];
      const [x0, z0, x1, z1] = r.bounds_m;
      ok(p[0] >= x0 && p[0] <= x1 && p[2] >= z0 && p[2] <= z1 && p[1] >= r.floor_y - 0.01 && p[1] < r.floor_y + 2.7, `${at}: ${what} fora de ${o.room} (${p})`);
      if (o.on && o.on !== 'chao') ok(Math.abs(p[1] - r.floor_y - surface[o.on].top_m) < 0.03, `${at}: ${what} não encosta em ${o.on}`);
    }
  };
  // Cada gata chega a todos os cômodos? Fresta é só da Zilu.
  for (const cat of cats) {
    const seen = new Set([lv.start.room]);
    for (const n of seen) for (const c of lv.connections)
      if (c.access === 'ambas' || c.access === cat) { if (c.from === n) seen.add(c.to); if (c.to === n) seen.add(c.from); }
    ok(rooms.size === seen.size, `${at}: ${cat} não alcança todos os cômodos`);
  }
  for (const c of lv.connections) {
    ok(rooms.has(c.from) && rooms.has(c.to), `${at}: conexão ${c.from} -> ${c.to}`);
    ok(c.access === 'ambas' || cats.has(c.access), `${at}: acesso ${c.access}`);
    ok(!c.opened_by || puzzles.has(c.opened_by), `${at}: conexão aberta por puzzle inexistente ${c.opened_by}`);
  }
  for (const c of lv.climbables) {
    ok(rooms.has(c.room), `${at}.${c.id}: cômodo`);
    ok(c.from === 'chao' || (surf.has(c.from) && surface[c.from].room === c.room), `${at}.${c.id}: apoio ${c.from}`);
    const rise = c.top_m - (c.from === 'chao' ? 0 : surface[c.from].top_m);
    if (c.access === 'ambas') ok(rise <= reach(bili), `${at}.${c.id}: Belinha não alcança (${rise.toFixed(2)} m)`);
    else ok(c.access === 'ziluzinha' && rise > reach(bili) && rise <= reach(zilu), `${at}.${c.id}: não é exclusivo da Zilu (${rise.toFixed(2)} m)`);
  }
  unique(lv.props, `${at}.props`);
  for (const p of lv.props) { ok(L.prop_types[p.type], `${at}.${p.id}: tipo ${p.type}`); inRoom(p, p.id); }
  let total = 0;
  for (const e of lv.enemies) {
    ok(enemies.has(e.enemy_id) || bosses.has(e.enemy_id), `${at}: inimigo ${e.enemy_id} não existe em enemies.json`);
    ok(!e.positions || e.positions.length === e.count, `${at}: ${e.enemy_id} em ${e.room} com posições de menos`);
    inRoom(e, e.enemy_id);
    usedEnemies.add(e.enemy_id);
    total += e.count;
  }
  ok(total === lv.enemy_total, `${at}: enemy_total ${lv.enemy_total}, soma ${total}`);
  ok(lv.kind === 'chefao' ? bosses.has(lv.boss) && lv.enemies.every((e) => bosses.has(e.enemy_id)) : lv.boss === null, `${at}: chefão`);
  const goal = lv.petiscos[0].goal.match(/\d+/);
  ok(!goal || +goal[0] === lv.enemy_total, `${at}: meta do Petisco 1 difere de enemy_total`);
  for (const p of lv.puzzles) {
    ok(rooms.has(p.room), `${at}.${p.id}: cômodo`);
    for (const s of p.steps) ok(abilitiesOf[s.character]?.has(s.ability), `${at}.${p.id}: ${s.character} não tem ${s.ability}`);
    ok(new Set(p.steps.map((s) => s.character)).size === cats.size, `${at}.${p.id}: não exige as duas gatas`);
  }
  for (const h of lv.hazards) { inRoom(h, h.id); for (const r of h.route ?? []) ok(rooms.has(r), `${at}.${h.id}: rota ${r}`); }
  for (const s of lv.lighting?.switches ?? []) { inRoom(s, s.id); for (const r of s.lights) ok(rooms.has(r), `${at}.${s.id}: luz ${r}`); }
  for (const it of [...lv.items.caixa_de_areia, ...lv.items.tigelas, lv.start]) inRoom(it, 'item ou início');
  for (const r of lv.checkpoints) ok(rooms.has(r), `${at}: checkpoint ${r}`);
  for (const [cat, v] of Object.entries(lv.victory_spots)) { ok(cats.has(cat), `${at}: vitória de ${cat}`); inRoom(v, `vitória de ${cat}`); }
  const [p1, p2, p3] = lv.petiscos;
  ok(lv.petiscos.length === 3 && p1.type === 'conclusao' && p2.type === 'tempo_alvo' && p2.max_seconds > 0 && p3.any_of?.length === 2, `${at}: petiscos`);
  ok(p3.any_of.find((x) => x.type === 'dano_maximo')?.max_damage_taken > 0, `${at}: limite de dano`);
  const gold = p3.any_of.find((x) => x.type === 'petisco_dourado');
  ok(gold, `${at}: petisco dourado`);
  if (gold) inRoom(gold, 'petisco dourado');
  const dl = lv.dialogues;
  for (const d of [dl.intro, dl.outro, ...dl.events]) { ok(D.scenes[d], `${at}: diálogo ${d} não existe em dialogues.json`); usedDialogues.add(d); }
  for (const c of dl.cutscenes ?? []) ok(D.cutscenes[c], `${at}: cutscene ${c} não existe`);
  const names = [...lv.climbables, ...lv.props].flatMap((x) => [x.id, x.name ?? '']).join(' ').toLowerCase();
  for (const f of lv.forbidden_names) ok(!names.includes(f), `${at}: elemento proibido "${f}" voltou`);
});
ok(L.levels[0].removed_elements.some((r) => r.id === 'pilar_pedra_interno' && r.mandatory), 'Fase 1: remoção do pilar de pedra não está marcada');
for (const id of [...enemies, ...bosses]) ok(usedEnemies.has(id), `inimigo ${id} não aparece em nenhuma fase`);
for (const id of Object.keys(D.scenes)) ok(usedDialogues.has(id), `cena ${id} nunca é chamada`);
for (const [id, s] of Object.entries({ ...D.scenes, ...D.barks })) {
  const [event, target] = s.trigger.split(':');
  if (event === 'puzzle_visto') ok(L.levels.some((l) => l.puzzles.some((p) => p.id === target)), `${id}: puzzle ${target}`);
  if (event === 'primeiro_encontro') ok(enemies.has(target), `${id}: inimigo ${target}`);
  if (['troca_de_personagem', 'objeto_derrubado', 'caixa_de_areia'].includes(event)) ok(cats.has(target), `${id}: gata ${target}`);
}

if (errors.length) {
  console.error(`${errors.length} erro(s):\n- ${errors.join('\n- ')}`);
  process.exit(1);
}
console.log(`OK: 4 JSONs válidos.
Gatas ${cats.size} (Zilu +${(speedGain * 100).toFixed(1)}% velocidade, +${(jumpGain * 100).toFixed(1)}% pulo), habilidades ${Object.keys(C.abilities).length}, clips ${Object.keys(C.animation_clips).length}
Inimigos ${enemies.size} + chefão ${bosses.size}, fases ${L.levels.length}, cômodos ${L.levels.reduce((s, l) => s + l.rooms.length, 0)}, baratas ${L.levels.map((l) => l.enemy_total).join('/')}
Cenas ${Object.keys(D.scenes).length}, cutscenes ${Object.keys(D.cutscenes).length}, variações de troca ${swaps}, falas ${Object.values(D.scenes).flatMap((s) => s.lines).length + Object.values(D.barks).flatMap((b) => b.variants.flat()).length + Object.values(D.cutscenes).flatMap((c) => c.steps.filter((s) => s.type === 'dialogue')).length}
Referências cruzadas, alcance de pulo, saída de combate para cada gata e puzzles: sem erros.`);

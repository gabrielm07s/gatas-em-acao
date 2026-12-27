extends SceneTree
# Testes headless do núcleo lógico em C++ (CombatResolver, BossStateMachine, ProgressManager).
# Run: godot_console --headless --path v2/game --script res://tests/test_cpp_logic.gd

const EXTENSION := "res://bin/gatas_core.gdextension"
const SAVE := "user://test_cpp_logic_save.json"
const GOLPES := ["ataque_basico", "barrigada", "coelhinho", "bote_aereo", "miado_sonico", "empurrao", "objeto_arremessado"]
const TYPES := {
	"ataque_basico": "scratch", "barrigada": "slam", "coelhinho": "grab_kick", "bote_aereo": "pounce",
	"miado_sonico": "sonic", "empurrao": "push", "objeto_arremessado": "prop_impact",
}
# Base com o primeiro personagem que tem o golpe: arranhão 13, barrigada 75, coelhinho 7x8+60, bote 28, miado 4, empurrão 10, metal 20.
const BASE := {
	"ataque_basico": 13.0, "barrigada": 75.0, "coelhinho": 116.0, "bote_aereo": 28.0,
	"miado_sonico": 4.0, "empurrao": 10.0, "objeto_arremessado": 20.0,
}

var _failures := 0
var _checks := 0
var _db: RefCounted
var _resolver: RefCounted
var _events: Array = []


func _init() -> void:
	if not ClassDB.class_exists("SpecDatabase"):
		GDExtensionManager.load_extension(EXTENSION)
	for name in ["SpecDatabase", "CombatResolver", "BossStateMachine", "ProgressManager"]:
		if not ClassDB.class_exists(name):
			printerr("FAIL: %s is not registered" % name)
			quit(1)
			return

	_db = ClassDB.instantiate("SpecDatabase")
	_check(_db.load_from(ProjectSettings.globalize_path("res://").path_join("../../specs/data").simplify_path()), "spec loads")
	_resolver = ClassDB.instantiate("CombatResolver")
	_check(_resolver.setup(_db), "resolver setup")

	for suite in [_matrix, _comum, _cascuda, _voadora, _entocada, _toxica, _golpes, _boss_fight, _boss_timing, _petiscos, _save]:
		var before := _failures
		suite.call()
		print("%s %s" % ["ok  " if before == _failures else "FAIL", suite.get_method().trim_prefix("_")])

	print("RESULT: %s (%d checks, %d failures)" % ["OK" if _failures == 0 else "FAIL", _checks, _failures])
	quit(1 if _failures else 0)


func _check(condition: bool, label: String) -> void:
	_checks += 1
	if not condition:
		_failures += 1
		print("  FAIL " + label)


func _near(a: float, b: float) -> bool:
	return absf(a - b) < 0.001


func _target(enemy: String, state := "", stage := 1) -> Dictionary:
	var target: Dictionary = _resolver.make_target(enemy, stage)
	if state != "":
		target.state = state
	return target


func _hit(golpe: String, extra := {}) -> Dictionary:
	var hit := {"golpe": golpe}
	if golpe == "objeto_arremessado":
		hit.prop_type = "metal"
	hit.merge(extra, true)
	return hit


func _resolve(golpe: String, enemy: String, state := "", extra := {}) -> Dictionary:
	return _resolver.resolve(_hit(golpe, extra), _target(enemy, state))


# Todos os inimigos, estados e golpes batem com os multiplicadores do JSON (SPEC_V2 9).
func _matrix() -> void:
	var defs: Array = []
	for enemy in _db.get_enemies():
		defs.append([enemy.id, 1, enemy.defense_states])
	for boss in _db.get_bosses():
		for stage in boss.stages:
			defs.append([boss.id, int(stage.stage), stage.defense_states])
	_check(defs.size() == 8, "5 enemies and 3 boss stages")
	for def in defs:
		for state in def[2]:
			for golpe in GOLPES:
				var at := "%s#%d %s %s" % [def[0], def[1], state, golpe]
				var result: Dictionary = _resolver.resolve(_hit(golpe), _target(def[0], state, def[1]))
				var mult: float = def[2][state].multipliers[TYPES[golpe]]
				_check(result.valido, at + " valid: " + str(result.get("erro", "")))
				if result.valido:
					_check(_near(result.dano_aplicado, BASE[golpe] * mult), at + " damage %f" % result.dano_aplicado)
					_check(result.bloqueado == (mult == 0.0), at + " blocked")


func _comum() -> void:
	var r := _resolve("ataque_basico", "barata_comum")
	_check(r.valido and not r.bloqueado and _near(r.hp, 17.0) and not r.morreu, "scratch hurts")
	_check(r.evento_som == "unhada_arranhao" and r.evento_vfx == "arranhao", "scratch events")
	_check(_resolve("barrigada", "barata_comum").morreu, "slam kills")
	_check(_resolve("coelhinho", "barata_comum").morreu, "coelhinho kills")
	var thrown := _resolve("objeto_arremessado", "barata_comum")
	_check(thrown.morreu and thrown.evento_som == "prop_clang" and _near(thrown.hp, 0.0), "can kills")


func _cascuda() -> void:
	for golpe in ["ataque_basico", "coelhinho", "bote_aereo"]:
		var r := _resolve(golpe, "barata_cascuda")
		_check(r.bloqueado and r.dano_aplicado == 0.0 and r.estado_novo == "blindada" and not r.carapaca_quebrou, golpe + " slides off shell")
		_check(r.evento_som == "bloqueio_carapaca" and r.evento_vfx == "bloqueio_carapaca", golpe + " block events")
	var grab := _resolve("coelhinho", "barata_cascuda")
	_check(grab.retaliacao.effect == "solta_agarrao" and grab.retaliacao.damage == 6.0 and not grab.repelido_por_toxina, "shell retaliates, no toxin")

	var slam := _resolve("barrigada", "barata_cascuda")
	_check(slam.carapaca_quebrou and slam.estado_novo == "casco_quebrado" and _near(slam.dano_aplicado, 18.75), "barrigada breaks")
	_check(not slam.atordoado and not slam.bloqueado, "broken shell is not stunned")
	var weak := _resolve("objeto_arremessado", "barata_cascuda", "", {"prop_type": "", "impact_damage": 11.9})
	_check(not weak.carapaca_quebrou and weak.estado_novo == "blindada", "11.9 does not break")
	var edge := _resolve("objeto_arremessado", "barata_cascuda", "", {"prop_type": "", "impact_damage": 12.0})
	_check(edge.carapaca_quebrou and edge.estado_novo == "casco_quebrado", "12 breaks")
	_check(_resolve("objeto_arremessado", "barata_cascuda", "", {"prop_type": "vidro"}).carapaca_quebrou, "glass (12) breaks")
	_check(not _resolve("objeto_arremessado", "barata_cascuda", "", {"prop_type": "plastico"}).carapaca_quebrou, "plastic (6) does not")

	var push := _resolve("empurrao", "barata_cascuda")
	_check(push.estado_novo == "virada" and push.atordoado and not push.carapaca_quebrou and _near(push.duracao_estado_s, 3.5), "push flips")
	var flipped := _resolve("coelhinho", "barata_cascuda", "virada")
	_check(not flipped.bloqueado and flipped.morreu, "coelhinho finishes the flipped one")
	_check(_resolve("ataque_basico", "barata_cascuda", "casco_quebrado").dano_aplicado == 13.0, "cracked shell takes scratches")


func _voadora() -> void:
	var dodge := _resolve("barrigada", "barata_voadora", "voando")
	_check(dodge.bloqueado and dodge.estado_novo == "voando" and not dodge.derrubado_do_ar, "dodges barrigada")
	# enemies.json manda: Coelhinho exige alvo no chão (multiplicador 0 e sem transição no voo).
	var grab := _resolve("coelhinho", "barata_voadora", "voando")
	_check(grab.bloqueado and grab.estado_novo == "voando", "coelhinho needs a grounded target")
	for golpe in ["bote_aereo", "miado_sonico", "objeto_arremessado"]:
		var r := _resolve(golpe, "barata_voadora", "voando")
		_check(r.estado_novo == "no_chao" and r.derrubado_do_ar and r.atordoado and _near(r.duracao_estado_s, 3.0), golpe + " knocks down")
	_check(_near(_resolve("bote_aereo", "barata_voadora", "voando").dano_aplicado, 56.0), "pounce x2")
	var perched := _resolve("barrigada", "barata_voadora")
	_check(perched.estado_novo == "no_chao" and not perched.derrubado_do_ar, "shake dislodges the perched one")
	var takeoff: Dictionary = _resolver.resolve({"event": "gata_proxima"}, _target("barata_voadora"))
	_check(takeoff.estado_novo == "voando" and not takeoff.atordoado and takeoff.dano_aplicado == 0.0 and not takeoff.bloqueado, "takes off")


func _entocada() -> void:
	for golpe in ["ataque_basico", "barrigada", "coelhinho", "bote_aereo", "empurrao"]:
		var r := _resolve(golpe, "barata_entocada")
		_check(r.bloqueado and r.estado_novo == "entocada", golpe + " cannot reach the burrow")
	var sonic := _resolve("miado_sonico", "barata_entocada")
	_check(sonic.estado_novo == "exposta" and sonic.atordoado and _near(sonic.duracao_estado_s, 4.0), "sonic exposes")
	var noise := _resolve("objeto_arremessado", "barata_entocada")
	_check(noise.estado_novo == "exposta" and noise.bloqueado, "noise exposes without damage")
	var light: Dictionary = _resolver.resolve({"event": "luz_acesa"}, _target("barata_entocada"))
	_check(light.estado_novo == "exposta", "light exposes")
	var back := _resolve("barrigada", "barata_entocada", "exposta")
	_check(back.estado_novo == "entocada" and not back.atordoado, "barrigada sends it back")


func _toxica() -> void:
	var scratch := _resolve("ataque_basico", "barata_toxica")
	_check(scratch.repelido_por_toxina and scratch.retaliacao.effect == "respingo" and _near(scratch.dano_aplicado, 6.5), "scratch splashes")
	var grab := _resolve("coelhinho", "barata_toxica")
	_check(grab.repelido_por_toxina and grab.bloqueado and grab.retaliacao.damage == 18.0, "grab poisons")
	var slam := _resolve("barrigada", "barata_toxica")
	_check(slam.repelido_por_toxina and slam.retaliacao.effect == "nuvem_toxica" and slam.evento_vfx == "barrigada", "slam bursts the cloud")

	for golpe in ["ataque_basico", "coelhinho", "barrigada", "bote_aereo"]:
		var plain := _resolve(golpe, "barata_toxica")
		var zoom := _resolve(golpe, "barata_toxica", "", {"zoomies": true})
		_check(not zoom.repelido_por_toxina and zoom.retaliacao.is_empty(), golpe + " zoomies ignores toxin")
		_check(zoom.dano_aplicado == plain.dano_aplicado and zoom.bloqueado == plain.bloqueado, golpe + " zoomies keeps the table")

	var thrown := _resolve("objeto_arremessado", "barata_toxica")
	_check(not thrown.repelido_por_toxina and thrown.retaliacao.is_empty() and thrown.morreu and _near(thrown.dano_aplicado, 60.0), "thrown can is safe")
	var sonic := _resolve("miado_sonico", "barata_toxica")
	_check(sonic.estado_novo == "murcha" and _near(sonic.duracao_estado_s, 5.0), "sonic withers")
	_check(_near(_resolve("dueto_sonico", "barata_toxica").duracao_estado_s, 10.0), "duet doubles the effect")
	_check(_near(_resolve("dueto_sonico", "barata_toxica", "murcha").duracao_estado_s, 10.0), "duet renews wither")
	_check(_near(_resolve("dueto_sonico", "barata_entocada", "exposta").duracao_estado_s, 8.0), "duet renews exposure")
	_check(not _resolve("coelhinho", "barata_toxica", "murcha").repelido_por_toxina, "withered is safe to touch")


func _golpes() -> void:
	_check(_near(_resolve("ataque_basico", "barata_comum", "", {"attacker": "bilili"}).dano_aplicado, 16.0), "attacker picks the basic")
	_check(_near(_resolve("ataque_basico", "barata_comum", "", {"combo": 2}).dano_aplicado, 22.0), "third combo hit")
	_check(_near(_resolve("coelhinho", "barata_comum", "", {"combo": 0}).dano_aplicado, 8.0), "single kick")
	_check(_near(_resolve("coelhinho", "barata_comum", "", {"combo": 7}).dano_aplicado, 60.0), "finisher")
	_check(not _resolver.resolve({"golpe": "coelhinho", "combo": 8}, _resolver.make_target("barata_comum", 1)).valido, "no repeated finisher")
	_check(_near(_resolve("barrigada", "barata_comum", "", {"distance_m": 1.08}).dano_aplicado, 32.0), "edge of barrigada")
	_check(_near(_resolve("barrigada", "barata_comum", "", {"distance_m": 0.25}).dano_aplicado, 75.0), "full damage radius")
	_check(_resolve("barrigada_sismica", "barata_comum").dano_aplicado == 75.0, "ability id works too")
	_check(_resolve("miado_sonico", "barata_comum", "", {"attacker": "bilili"}).evento_vfx == "miado_sonico_grave", "grave meow vfx")
	_check(not _resolver.resolve(_hit("ataque_basico"), {"enemy_id": "nada"}).valido, "unknown enemy")
	_check(not _resolve("laser", "barata_comum").valido, "unknown golpe")
	_check(not _resolve("ataque_basico", "barata_comum", "nada").valido, "unknown state")
	_check(not _resolve("objeto_arremessado", "barata_comum", "", {"prop_type": "nada"}).valido, "unknown prop")
	_check(_resolver.make_target("nada", 1).is_empty(), "no target for unknown enemy")


func _boss() -> RefCounted:
	var boss: RefCounted = ClassDB.instantiate("BossStateMachine")
	_check(boss.setup(_db, "dona_baratona"), "boss setup")
	_events = []
	boss.boss_event.connect(func(event: Dictionary) -> void: _events.append(event))
	return boss


func _last(type: String) -> Dictionary:
	for i in range(_events.size() - 1, -1, -1):
		if _events[i].type == type:
			return _events[i]
	return {}


func _strike(boss: RefCounted, golpe: String) -> bool:
	return boss.apply_result(_resolver.resolve(_hit(golpe), boss.get_target()))


func _signal(boss: RefCounted, event: String) -> bool:
	return boss.apply_result(_resolver.resolve({"event": event}, boss.get_target()))


func _finish_stage(boss: RefCounted, golpe: String) -> void:
	var stage: int = boss.get_stage()
	for i in 200:
		if boss.get_stage() != stage or boss.get_phase() != "combat":
			return
		_strike(boss, golpe)


func _boss_fight() -> void:
	var boss := _boss()
	boss.start()
	_check(boss.get_phase() == "intro" and _last("intro_started").cutscene == "chefao_apresentacao", "intro")
	_check(not _strike(boss, "barrigada"), "no damage during the cutscene")
	boss.step(100.0)
	_check(boss.get_phase() == "intro", "cutscene waits for finish_intro")
	boss.finish_intro()
	_check(boss.get_stage() == 1 and boss.get_state() == "carapaca" and boss.get_hp() == 750.0 and boss.get_total_hp() == 2400.0, "stage 1")
	_check(_last("attack_telegraph").attack_id == "investida", "first attack")
	boss.step(0.9)
	_check(_last("attack_hit").attack_id == "investida" and _last("attack_hit").damage == 20.0, "charge lands")
	boss.step(5.0)
	_check(_last("attack_telegraph").attack_id == "pisao", "rotation")
	boss.step(15.0)
	var summon := _last("summon")
	_check(summon.enemy_id == "barata_comum" and summon.count == 3 and summon.max_alive == 4, "summon after 20 s")

	_check(_strike(boss, "coelhinho") and boss.get_hp() == 750.0 and not _last("blocked").is_empty(), "armor blocks")
	_strike(boss, "barrigada")
	_check(boss.get_state() == "carapaca" and _near(boss.get_hp(), 731.25), "one slam is not enough")
	_strike(boss, "barrigada")
	_check(boss.get_state() == "rachada" and _last("state_changed").carapaca_quebrou, "two slams crack it")
	_check(_near(_last("window_opened").duration_s, 6.0), "6 s window")
	_events = []
	boss.step(5.9)
	_check(_last("attack_telegraph").is_empty() and boss.get_state() == "rachada", "no attacks during the window")
	boss.step(0.2)
	_check(boss.get_state() == "carapaca" and not _last("window_closed").is_empty(), "window closes")
	_check(not _last("attack_telegraph").is_empty(), "attacks resume")
	_signal(boss, "investida_bateu_no_caixote")
	_check(boss.get_state() == "rachada", "crate cracks it")

	var stale: Dictionary = _resolver.resolve(_hit("ataque_basico"), _target("dona_baratona", "carapaca"))
	_check(not boss.apply_result(stale), "stale result rejected")

	_finish_stage(boss, "coelhinho")
	_check(boss.get_phase() == "transition" and _last("stage_broken").stage == 1, "stage 1 broken")
	_check(_last("stage_broken").heals_cats_hp == 30.0 and _last("stage_broken").checkpoint, "heal and checkpoint")
	_check(not _strike(boss, "coelhinho"), "invulnerable")
	boss.step(2.9)
	_check(boss.get_phase() == "transition", "still invulnerable")
	boss.step(0.2)
	_check(boss.get_stage() == 2 and boss.get_state() == "voando" and boss.get_hp() == 800.0 and boss.get_total_hp() == 1650.0, "stage 2")
	_check(_last("stage_started").dialogue == "chefao_estagio_2", "stage 2 dialogue")

	_strike(boss, "bote_aereo")
	_strike(boss, "bote_aereo")
	_check(boss.get_state() == "caida" and _last("state_changed").derrubado_do_ar, "two pounces")
	boss.step(6.1)
	_check(boss.get_state() == "voando", "flies again")
	_strike(boss, "objeto_arremessado")
	_strike(boss, "objeto_arremessado")
	_check(boss.get_state() == "voando", "two cans are not enough")
	_strike(boss, "objeto_arremessado")
	_check(boss.get_state() == "caida", "three cans")
	boss.step(6.1)
	_signal(boss, "lustre_derrubado")
	_check(boss.get_state() == "caida", "chandelier")
	_finish_stage(boss, "coelhinho")
	boss.step(3.1)
	_check(boss.get_stage() == 3 and boss.get_state() == "furiosa" and boss.get_hp() == 850.0, "stage 3")
	_check(_last("stage_started").dialogue == "chefao_estagio_3", "stage 3 dialogue")

	_strike(boss, "miado_sonico")
	_strike(boss, "miado_sonico")
	_check(boss.get_state() == "sem_folego", "two meows")
	boss.step(7.1)
	_strike(boss, "dueto_sonico")
	_check(boss.get_state() == "sem_folego" and _near(_last("window_opened").duration_s, 7.0), "duet")
	_finish_stage(boss, "coelhinho")
	_check(boss.get_phase() == "defeated" and _last("defeated").dialogue == "chefao_derrota", "defeated")
	_check(boss.get_total_hp() == 0.0, "no health left")
	_events = []
	boss.step(60.0)
	_check(not _strike(boss, "coelhinho") and _events.is_empty(), "nothing after defeat")


# Mesma sequência de eventos com um passo grande ou em quadros de 60 Hz.
func _boss_timing() -> void:
	var runs: Array = []
	for frames in [1, 1800]:
		var boss := _boss()
		boss.start()
		boss.finish_intro()
		for i in frames:
			boss.step(30.005 / frames)
		runs.append(_events.map(func(e: Dictionary) -> String: return e.type + str(e.get("attack_id", ""))))
	_check(runs[0].size() > 5 and runs[0] == runs[1], "frame rate independent")
	var other := _boss()
	_check(not other.setup(_db, "nada"), "unknown boss")


func _manager() -> RefCounted:
	var manager: RefCounted = ClassDB.instantiate("ProgressManager")
	_check(manager.setup(_db), "progress setup")
	return manager


func _run(completed: bool, time_s: float, damage: float, golden := false) -> Dictionary:
	return {"completed": completed, "time_s": time_s, "damage_taken": damage, "golden_found": golden}


func _petiscos() -> void:
	var manager := _manager()
	for level in _db.get_levels():
		var slots: Array = level.petiscos
		var time: float = slots[1].max_seconds
		var damage: float = slots[2].any_of[0].max_damage_taken
		var cases := [
			[_run(false, 1.0, 0.0, true), [false, false, false]],
			[_run(true, time + 0.1, damage + 1), [true, false, false]],
			[_run(true, time, damage + 1), [true, true, false]],
			[_run(true, time, damage), [true, true, true]],
			[_run(true, time + 0.1, damage + 1, true), [true, false, true]],
		]
		for case in cases:
			var r: Dictionary = manager.evaluate(level.id, case[0])
			_check(r.valido and r.petiscos == case[1] and r.total == case[1].count(true), "%s %s" % [level.id, r])
	_check(not manager.evaluate("nada", _run(true, 1.0, 0.0)).valido, "unknown level")
	var empty: Dictionary = manager.evaluate("fase1_casa_araxa", {"completed": true})
	_check(empty.petiscos == [true, false, false], "missing numbers earn nothing")

	var ids: Array = _db.get_levels().map(func(l: Dictionary) -> String: return l.id)
	_check(manager.is_unlocked(ids[0]) and not manager.is_unlocked(ids[1]), "only the first is open")
	for i in ids.size():
		_check(manager.is_unlocked(ids[i]), "level %d open" % i)
		if i + 1 < ids.size():
			_check(not manager.is_unlocked(ids[i + 1]), "level %d locked" % (i + 1))
		manager.record(ids[i], _run(true, 9999.0, 9999.0))
	_check(not manager.is_unlocked("nada"), "unknown level locked")

	manager.record(ids[0], _run(true, 1.0, 9999.0))
	manager.record(ids[0], _run(true, 9999.0, 0.0))
	manager.record(ids[0], _run(false, 9999.0, 9999.0))
	_check(manager.get_petisco_count(ids[0]) == 3, "replay never removes a petisco")


func _save() -> void:
	var ids: Array = _db.get_levels().map(func(l: Dictionary) -> String: return l.id)
	DirAccess.remove_absolute(SAVE)
	var manager := _manager()
	_check(not manager.load_save(SAVE), "no save yet")
	manager.record(ids[0], _run(true, 1.0, 9999.0))
	_check(manager.save(SAVE), "save")
	manager.record(ids[1], _run(true, 1.0, 0.0))
	_check(manager.save(SAVE), "save over an existing file")
	_check(not FileAccess.file_exists(SAVE + ".tmp"), "no temp file left")

	var other := _manager()
	_check(other.load_save(SAVE), "load")
	_check(other.get_petiscos(ids[0]) == [true, true, false] and other.get_petiscos(ids[1]) == [true, true, true], "same petiscos")
	_check(other.get_petiscos(ids[2]) == [false, false, false] and other.is_unlocked(ids[2]), "same unlocks")
	_check(other.to_json() == manager.to_json(), "round trip")

	for bad in ["", "{\"version\": 1, \"levels\": {", "[]", "{\"version\": 9, \"levels\": {}}",
			"{\"version\": 1, \"levels\": {\"x\": {\"petiscos\": [true]}}}", "{\"version\": 1, \"levels\": {\"x\": 3}}"]:
		var file := FileAccess.open(SAVE, FileAccess.WRITE)
		file.store_string(bad)
		file.close()
		_check(not other.load_save(SAVE), "rejects " + bad)
		_check(other.get_petisco_count(ids[1]) == 3, "keeps progress after " + bad)
		# A gravação seguinte não pode destruir o arquivo que não deu para ler.
		_check(FileAccess.get_file_as_string(SAVE + ".bak") == bad, "backup of " + bad)
	DirAccess.remove_absolute(SAVE + ".bak")
	DirAccess.remove_absolute(SAVE)

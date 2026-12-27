extends SceneTree
# Teste ponta a ponta da Fase 1 (fase1_casa_araxa) simulando fluxo real de jogador (PC + botões touch).
# Execução: godot_console --headless --path v2/game --fixed-fps 60 -s res://tests/test_phase1_e2e.gd

const App := preload("res://bootstrap.tscn")


class Errors extends Logger:
	var scripts: Array[String] = []
	func _log_error(_function: String, file: String, line: int, code: String, why: String, _notify: bool, type: int, _traces: Array[ScriptBacktrace]) -> void:
		if type == ERROR_TYPE_SCRIPT:
			scripts.append("%s:%d %s %s" % [file, line, code, why])


var app
var stage
var fight
var bel
var zilu
var sounds: Array[String] = []
var log_errors := Errors.new()
var checks := 0
var failures := 0
var save := "user://test_p1_e2e_%d.json" % Time.get_ticks_usec()


func _initialize() -> void:
	OS.add_logger(log_errors)
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", what)


func frames(count: int) -> void:
	for i in count:
		await physics_frame


func place(actor, pos: Vector3, yaw := 0.0) -> void:
	actor.global_position = pos
	actor.rotation.y = yaw
	actor.velocity = Vector3.ZERO
	actor.reset_physics_interpolation()
	stage.ai.reset()


func only(cat) -> void:
	if stage.active != cat:
		stage.swap_left = 0
		stage.swap()


func tap_touch(action: StringName, hold_frames := 3) -> void:
	var pad = stage.hud.toque
	var btn: Control = pad.visuais[action]
	var center: Vector2 = btn.get_global_rect().get_center()
	var down := InputEventScreenTouch.new()
	down.index = 7
	down.position = center
	down.pressed = true
	root.push_input(down, true)
	await frames(hold_frames)
	var up := InputEventScreenTouch.new()
	up.index = 7
	up.position = center
	up.pressed = false
	root.push_input(up, true)
	await frames(3)


func walk_to(cat, goal: Vector3, yaw := PI, max_frames := 240) -> bool:
	only(cat)
	stage.rig.yaw = yaw
	for i in max_frames:
		var delta: Vector3 = goal - cat.global_position
		if Vector2(delta.x, delta.z).length() < 0.14:
			break
		var world_dir := Vector2(delta.x, delta.z).normalized()
		var local_move := world_dir.rotated(yaw)
		for pair in [["move_right", local_move.x], ["move_left", -local_move.x], ["move_back", local_move.y], ["move_forward", -local_move.y]]:
			if pair[1] > 0.15:
				Input.action_press(pair[0], clampf(pair[1], 0.4, 1.0))
			else:
				Input.action_release(pair[0])
		await physics_frame
	for action in ["move_right", "move_left", "move_back", "move_forward"]:
		Input.action_release(action)
	await frames(3)
	return Vector2(goal.x - cat.global_position.x, goal.z - cat.global_position.z).length() < 0.28


func _cascuda_meshes(enemy) -> Dictionary:
	var out := {}
	for m: MeshInstance3D in enemy.model.find_children("*", "MeshInstance3D", true, false):
		out[str(m.name)] = m.visible
	return out


func run() -> void:
	seed(7)
	app = App.instantiate()
	app.save_path = save
	root.add_child(app)
	await process_frame
	app.set_touch(true)
	app.play("fase1_casa_araxa")
	await frames(5)
	stage = app.stage
	fight = stage.combat
	bel = stage.active
	zilu = stage.partner
	stage.fx.sound_played.connect(func(id: String): sounds.append(id))
	stage.dialogue.box.pular()
	await frames(5)

	check(stage.hud.toque_ativo, "controles touch ativos")
	check(fight.enemies.size() == 15, "15 baratas iniciais na Fase 1 (%d)" % fight.enemies.size())
	var counts := {}
	for e in fight.enemies:
		counts[e.sheet.id] = counts.get(e.sheet.id, 0) + 1
	check(counts.get("barata_comum", 0) == 9 and counts.get("barata_entocada", 0) == 3 and counts.get("barata_voadora", 0) == 3,
		"composição Fase 1: %s" % [counts])

	# --- 1) Teste explícito de Barata Cascuda (Barrigada + finalização E Empurrão Pesado via touch) ---
	await test_cascuda_slam()
	await test_cascuda_push_touch()
	check(fight.enemies.size() == 15, "voltam a restar exatamente as 15 baratas da Fase 1 (%d)" % fight.enemies.size())

	# --- 2) Teste real da porta do banheiro (Ziluzinha deslocada + câmera rotacionada -> Belinha touch -> Caixa de Areia) ---
	await test_bathroom_door_and_litter()

	# --- 3) Derrotar TODAS as 15 baratas reais da Fase 1 ---
	await defeat_all_phase1_enemies()

	# --- 4) Conclusão sem softlock ---
	check(stage.finished and fight.enemies.is_empty(), "Fase 1 concluída sem softlock")
	check(fight.defeated == 17, "total de abates inclui as 15 da fase + 2 Cascudas testadas (%d)" % fight.defeated)
	await frames(90)
	check(zilu.animation.current_animation == "victory", "pose de vitória da Ziluzinha")
	stage.dialogue.box.pular()
	await frames(5)
	check(app.results != null and app.progress.get_petiscos("fase1_casa_araxa")[0], "resultados e Petisco 1 salvos")
	check(log_errors.scripts.is_empty(), "zero SCRIPT ERROR: %s" % [log_errors.scripts.slice(0, 3)])

	app.queue_free()
	await process_frame
	OS.delay_msec(150)
	await process_frame
	DirAccess.remove_absolute(ProjectSettings.globalize_path(save))
	print("P1_E2E: %d verificações, %d falhas" % [checks, failures])
	quit(1 if failures else 0)


func test_cascuda_slam() -> void:
	only(bel)
	var spot := Vector3(3.6, 0.02, 2.0)
	place(bel, spot)
	place(zilu, Vector3(11.0, 0.02, 5.5))
	bel.energy = 100.0
	bel.cooldown.clear()
	var c = fight.spawn("barata_cascuda", spot + Vector3(0, -0.01, 0.95))
	c.sheet = c.sheet.duplicate()
	c.sheet.perception_m = 0.0
	c.sheet.contact_damage = 0
	await frames(4)
	var m_before := _cascuda_meshes(c)
	check(c.target.state == "blindada" and m_before.get("casca_inteira", false) and not m_before.get("casca_rachada", true),
		"Cascuda inicia blindada com casca_inteira")
	sounds.clear()
	await tap_touch(&"special", 3)
	await frames(45)
	var m_after := _cascuda_meshes(c)
	check(c.target.state == "casco_quebrado", "Barrigada via touch racha a Cascuda a 0.95m (state=%s)" % c.target.state)
	check(not m_after.get("casca_inteira", true) and m_after.get("casca_rachada", false),
		"malhas trocam para casca_rachada (%s)" % [m_after])
	check("barrigada_sismica" in sounds and "prop_crash" in sounds, "sons da Barrigada e quebra da casca: %s" % [sounds])
	# Finalização após rachar (validando que dano pós-quebra funciona e mata)
	bel.action = ""
	bel.cooldown.clear()
	var hp_cracked: float = c.target.hp
	check(hp_cracked < 60.0, "Barrigada causou dano na quebra (hp=%.2f)" % hp_cracked)
	place(bel, c.global_position + Vector3(0, 0.01, -0.35), 0.0)
	await frames(2)
	bel.rotation.y = 0.0
	await tap_touch(&"attack", 3)
	await frames(35)
	check(c.target.hp < hp_cracked, "dano pós-quebra aplicado (%.2f -> %.2f)" % [hp_cracked, c.target.hp])
	only(zilu)
	place(zilu, c.global_position + Vector3(0, 0.01, -0.5), 0.0)
	zilu.energy = 100.0
	zilu.cooldown.clear()
	await frames(3)
	await tap_touch(&"special", 3)
	await frames(60)
	check(not is_instance_valid(c) or c.dead, "Cascuda rachada finalizada no Coelhinho")


func test_cascuda_push_touch() -> void:
	only(bel)
	var spot := Vector3(3.6, 0.02, 2.0)
	place(bel, spot)
	place(zilu, Vector3(11.0, 0.02, 5.5))
	bel.action = ""
	bel.cooldown.clear()
	bel.energy = 100.0
	var c = fight.spawn("barata_cascuda", spot + Vector3(0, -0.01, 0.68))
	c.sheet = c.sheet.duplicate()
	c.sheet.perception_m = 0.0
	c.sheet.contact_damage = 0
	await frames(4)
	check(stage.hud.toque._botoes[&"interact"].visible, "botão Interagir touch aparece perto de Cascuda blindada (0.68m)")
	check(stage.hud.toque.visuais[&"interact"].texto == "Virar", "rótulo touch vira 'Virar' (%s)" % stage.hud.toque.visuais[&"interact"].texto)
	sounds.clear()
	await tap_touch(&"interact", 3)
	await frames(6)
	check(c.target.state == "virada", "toque curto no Interagir vira a Cascuda a 0.68m (state=%s)" % c.target.state)
	check("empurrao_pesado" in sounds and "prop_thud" in sounds, "sons de Empurrão Pesado e virada: %s" % [sounds])
	# Troca para Ziluzinha pelo botão touch e finaliza no Coelhinho
	stage.swap_left = 0.0
	await tap_touch(&"swap", 3)
	await frames(3)
	check(stage.active == zilu, "troca via touch para Ziluzinha")
	place(zilu, c.global_position + Vector3(0, 0.01, -0.5), 0.0)
	zilu.energy = 100.0
	zilu.cooldown.clear()
	await frames(3)
	await tap_touch(&"special", 3)
	await frames(45)
	check(not is_instance_valid(c) or c.dead, "Cascuda virada finalizada no Coelhinho via touch")


func test_bathroom_door_and_litter() -> void:
	var world = stage.world
	# Congela apenas baratas do corredor/banheiro durante o teste da porta para não empurrar as gatas.
	for e in fight.enemies:
		if e.global_position.y > 2.5:
			e.set_meta("orig_perception", e.sheet.perception_m)
			e.sheet = e.sheet.duplicate()
			e.sheet.perception_m = 0.0
			e.sheet.contact_damage = 0
	check(not world.unlocked and not world.opened, "porta do banheiro inicia trancada")
	only(zilu)
	place(bel, Vector3(6.10, 2.915, 1.45))
	place(zilu, Vector3(5.72, 2.915, 1.75))
	await frames(4)
	sounds.clear()
	# Caminha com câmera rotacionada (yaw = 160 graus) partindo deslocada do eixo central!
	stage.rig.yaw = deg_to_rad(160.0)
	Input.action_press("move_forward")
	var crawled := false
	for i in 70:
		await physics_frame
		if zilu.crawling:
			crawled = true
		if world.unlocked:
			break
	Input.action_release("move_forward")
	await frames(4)
	check(crawled, "Ziluzinha agacha mesmo deslocada (x=5.72) e com câmera rotacionada (160°)")
	check(world.unlocked, "Ziluzinha atravessa a fresta e destranca o trinco (%s)" % zilu.global_position)
	check("prop_clang" in sounds, "som audível quando o trinco solta")
	check(world._door_hint != null and world._door_hint.visible and "EMPURRE" in world._door_hint.text.to_upper(),
		"dica visual clara após destrancar (%s)" % (world._door_hint.text if world._door_hint else "null"))

	# Belinha se aproxima fora do centro (x=5.60, z=1.55) e abre com o botão touch Interagir.
	only(bel)
	place(bel, Vector3(5.60, 2.915, 1.55))
	await frames(4)
	check(stage.hud.toque._botoes[&"interact"].visible, "botão Interagir touch aparece para Belinha empurrar a porta")
	check(stage.hud.toque.visuais[&"interact"].texto == "Empurrar", "rótulo touch vira 'Empurrar'")
	await tap_touch(&"interact", 3)
	await frames(60)
	check(world.opened, "porta do banheiro aberta pelo botão touch")
	var basket := stage.get_node("House/objetos/cesto_roupa") as RigidBody3D
	check(not basket.freeze, "cesto_roupa liberado e empurrado")
	check(absf(world.door.rotation.y - deg_to_rad(-97)) < 0.05, "folha da porta girou para -97°")

	# Valida acesso real ao banheiro e à caixa de areia rosa
	var walked := await walk_to(bel, Vector3(5.95, 2.915, 3.3), PI, 200)
	check(walked and bel.global_position.z > 2.9, "Belinha entra no banheiro pela porta aberta (%s)" % bel.global_position)
	var litter_pos: Vector3 = stage.get_node("House/marcadores/itens/caixa_de_areia").global_position
	var at_litter := await walk_to(bel, litter_pos + Vector3(-0.35, 0, 0), PI, 200)
	check(at_litter, "Belinha chega à caixa de areia rosa (%s)" % bel.global_position)
	check(world.can_interact(bel), "Interagir disponível na caixa de areia rosa")
	await tap_touch(&"interact", 3)
	await frames(130)
	check(bel.zoomies > 8.5, "Zoomies ativado na caixa de areia rosa (%.2f)" % bel.zoomies)
	bel.clear_buffs()
	# Restaura percepção das baratas do andar de cima
	for e in fight.enemies:
		if e.has_meta("orig_perception"):
			e.sheet.perception_m = e.get_meta("orig_perception")


func defeat_all_phase1_enemies() -> void:
	var saw_burrowed := 0
	var saw_flying := 0
	var saw_common := 0
	for enemy in fight.enemies.duplicate():
		if not is_instance_valid(enemy) or enemy.dead:
			continue
		var kind: String = enemy.sheet.id
		if kind == "barata_entocada":
			saw_burrowed += 1
			check(enemy.target.state == "entocada", "Entocada inicia protegida")
			var blocked: Dictionary = fight.resolve(enemy, {"golpe": "arranhao_veloz"}, zilu)
			check(blocked.bloqueado, "Entocada bloqueia arranhão")
			only(bel)
			place(bel, enemy.global_position + Vector3(0, 0.02, -0.6))
			bel.rotation.y = 0.0
			await frames(2)
			fight.resolve(enemy, {"golpe": "miado_sonico_grave"}, bel)
			check(enemy.target.state == "exposta", "Entocada exposta pelo Miado Sônico")
			fight.resolve(enemy, {"golpe": "coelhinho"}, zilu)
			check(enemy.dead, "Entocada derrotada")
		elif kind == "barata_voadora":
			saw_flying += 1
			fight.resolve(enemy, {"event": "gata_proxima"}, zilu)
			check(enemy.target.state == "voando", "Voadora decola")
			fight.resolve(enemy, {"golpe": "bote_aereo"}, zilu)
			check(enemy.target.state == "no_chao" or enemy.dead, "Voadora derrubada pelo Bote Aéreo")
			if not enemy.dead:
				fight.resolve(enemy, {"golpe": "coelhinho"}, zilu)
			check(enemy.dead, "Voadora derrotada")
		else:
			saw_common += 1
			only(bel)
			place(bel, enemy.global_position + Vector3(0, 0.02, -0.45))
			bel.rotation.y = 0.0
			bel.action = ""
			bel.cooldown.clear()
			bel.energy = 100.0
			await frames(2)
			if saw_common % 2 == 1:
				fight.resolve(enemy, {"golpe": "barrigada_sismica", "distance_m": 0.45}, bel)
			else:
				fight.resolve(enemy, {"golpe": "coelhinho"}, zilu)
			check(enemy.dead, "Comum derrotada (%d)" % saw_common)
		await frames(1)
	check(saw_burrowed == 3 and saw_flying == 3 and saw_common == 9,
		"todos os tipos da Fase 1 derrotados (ent=%d voa=%d com=%d)" % [saw_burrowed, saw_flying, saw_common])

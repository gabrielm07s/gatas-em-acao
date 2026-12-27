extends SceneTree
# Godot 4.8 --headless --path v2/game --fixed-fps 60 -s res://tests/test_d2_loop.gd
const App := preload("res://bootstrap.tscn")
var app
var checks := 0
var failures := 0
var save := "user://test_d2_%d.json" % Time.get_ticks_usec()
var sounds := []


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", what)


func frames(count: int) -> void:
	for i in count:
		await physics_frame


func start() -> void:
	app = App.instantiate()
	app.save_path = save
	root.add_child(app)
	await process_frame


func run() -> void:
	await start()
	check(app.db.get_dialogue_line_count() == 120, "falas")
	check(app.audio.current == "menu_mapa" and app.audio.music.playing, "música do menu")
	app.screen.botao_solo.pressed.emit()
	await process_frame
	check(app.screen.desbloqueada(0) and not app.screen.desbloqueada(1), "mapa inicial")
	app.screen.joga()
	await frames(4)
	var stage = app.stage
	var fight = stage.combat
	stage.fx.sound_played.connect(func(id): sounds.append(id))
	check(stage.locked and stage.elapsed == 0 and fight.enemies.size() == 15, "abertura e relógio")
	stage.dialogue.box.pular()
	await frames(6)
	check(not stage.locked and stage.elapsed > 0, "jogável")
	check(app.audio.ambience.playing, "ambiente")
	check(NavigationServer3D.map_get_iteration_id(fight.enemies.front().agent.get_navigation_map()) > 0, "navegação")
	check(stage.dialogue.bark("combo_da_dupla") and stage.dialogue.box.modo == "banter", "balão")
	stage.dialogue.box.pular()
	app.options()
	check(paused and app.pause.visible and app.pause.sliders.size() == 6, "pausa")
	app.pause.sliders.Music.value = 35
	check(absf(db_to_linear(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music"))) - 0.35) < 0.01, "volume")
	app.pause.perfil_escolhido.emit("mobile")
	app.pause.toque_alterado.emit(true)
	check(stage.hud.toque_ativo and app.profile == "mobile", "opções")
	app.resume()
	app.set_touch(false)
	stage.active.activate_zoomies()
	await frames(2)
	check(app.audio.zooming, "tema Zoomies")
	stage.active.zoomies = 0.01
	await frames(3)
	check(not app.audio.zooming, "retorno da música")
	# Real animation events, including the immunity/exposure step for hidden enemies.
	var bel = stage.active
	var zilu = stage.partner
	var roach = fight.enemies[0]
	roach.position = bel.position + bel.basis.z * 0.4
	Input.action_press("attack")
	await frames(3)
	Input.action_release("attack")
	await frames(62)
	check(roach not in fight.enemies, "combo pelo controle")
	for enemy in fight.enemies.duplicate():
		var state: String = enemy.target.state
		if state == "entocada":
			fight.resolve(enemy, {"golpe":"miado_sonico_grave"}, bel)
			check(enemy.target.state == "exposta", "exposição")
		if state == "pousada":
			fight.resolve(enemy, {"event":"gata_proxima"}, zilu)
			fight.resolve(enemy, {"golpe":"miado_sonico_agudo"}, zilu)
			check(enemy.target.state == "no_chao", "queda")
		fight.resolve(enemy, {"golpe":"coelhinho"}, zilu)
	check(stage.finished and fight.defeated == 15 and stage.hud._restantes == 0, "15 abates")
	check(sounds.count("barata_abate") == 15, "sons de abate")
	await frames(85)
	check(zilu.animation.current_animation == "victory", "pose")
	stage.dialogue.box.pular()
	await frames(4)
	check(app.results != null and app.progress.get_petisco_count(stage.level_id) == 3, "resultados")
	check(FileAccess.file_exists(save), "save")
	app.results.pula_animacao()
	app.results.proxima_pedida.emit()
	await frames(3)
	check(app.screen.desbloqueada(1), "Fase 2 liberada")
	app.queue_free()
	await process_frame
	await start()
	app.world_map()
	check(app.screen.petiscos("fase1_casa_araxa") == [true,true,true], "persistência")
	app.play("fase2_casa_da_vo")
	await frames(4)
	check(app.stage.combat.enemies.size() == 18, "Casa da Vó")
	app.stage.dialogue.box.pular()
	await test_defenses()
	app.progress.record("fase2_casa_da_vo", {"completed":true})
	app.play("fase3_apartamento_moderno")
	check(app.stage.combat.enemies.size() == 21, "Apartamento")
	for actor in app.stage.combat.enemies:
		for clip in actor.sheet.animation_clips:
			check(actor.anim.has_animation(clip), actor.sheet.id + " " + clip)
	app.progress.record("fase3_apartamento_moderno", {"completed":true})
	app.world_map()
	app.play("fase4_casarao_antigo")
	check(app.notice.visible and app.stage == null, "casa indisponível")
	app.notice.hide()
	await test_boss()
	app.queue_free()
	await process_frame
	OS.delay_msec(180)
	await process_frame
	DirAccess.remove_absolute(ProjectSettings.globalize_path(save))
	print("D2: %d verificações, %d falhas" % [checks, failures])
	quit(1 if failures else 0)


func test_defenses() -> void:
	var stage = app.stage
	var fight = stage.combat
	var bel = stage.active
	var zilu = stage.partner
	# A swept segment must catch a fast moving prop, at most once per launch.
	var shot_target = fight.spawn("barata_cascuda", bel.position + Vector3.RIGHT * 0.8)
	var prop: RigidBody3D = stage.get_node("House/objetos").get_child(0)
	prop.set_meta("prop_type", "metal")
	prop.position = bel.position + Vector3(0.2, 0.08, 0)
	stage.world._launch(bel, prop, 9.0, false)
	prop.linear_velocity = Vector3.RIGHT * 9
	prop.position.x += 0.8
	fight._projectiles(0.1)
	check(shot_target.target.state == "casco_quebrado" and shot_target.target.hp == 50, "objeto cruzou a casca")
	fight._projectiles(0.01)
	check(shot_target.target.hp == 50, "sem impacto duplicado")
	var armor = fight.spawn("barata_cascuda", bel.position + Vector3.RIGHT)
	stage.fx.sound_played.connect(func(id): sounds.append(id))
	fight.resolve(armor, {"golpe":"coelhinho"}, zilu)
	check(armor.target.hp == 60 and "bloqueio_carapaca" in sounds, "bloqueio da Cascuda")
	fight.resolve(armor, {"golpe":"barrigada_sismica"}, bel)
	check(armor.target.state == "casco_quebrado" and armor.anim.current_animation == "flipped", "quebra")
	fight.resolve(armor, {"golpe":"coelhinho"}, zilu)
	check(armor.dead, "finalização")
	armor = fight.spawn("barata_cascuda", bel.position + Vector3.RIGHT)
	fight.resolve(armor, {"golpe":"objeto_arremessado","prop_type":"ceramica_leve"}, bel)
	check(armor.target.state == "casco_quebrado", "objeto de impacto 12")
	var toxic = fight.spawn("barata_toxica", bel.position + Vector3.RIGHT * 0.4)
	var result = fight.resolve(toxic, {"golpe":"arranhao_veloz"}, zilu)
	check(result.repelido_por_toxina and fight.clouds.size() == 1, "retaliação da Tóxica")
	zilu.activate_zoomies()
	result = fight.resolve(toxic, {"golpe":"coelhinho"}, zilu)
	check(result.bloqueado and not result.repelido_por_toxina, "Zoomies preserva a imunidade")
	await frames(5)


func test_boss() -> void:
	app.arena()
	await frames(5)
	var stage = app.stage
	var fight = stage.combat
	var boss = fight.boss
	var sm = boss.machine
	var bel = stage.active
	var zilu = stage.partner
	stage.fx.sound_played.connect(func(id): sounds.append(id))
	stage.dialogue.box.pular()
	check(sm.get_phase() == "intro" and boss.intro.current, "apresentação")
	await frames(470)
	check(stage.dialogue.box.esta_tocando() and stage.locked, "diálogo da chefona")
	stage.dialogue.box.pular()
	check(sm.get_phase() == "combat" and boss.bar.vida == 2400, "barra")
	for clip in boss.sheet.animation_clips:
		check(boss.anim.has_animation(clip), "Baratona " + clip)
	for number in [1, 2, 3]:
		check(sm.get_stage() == number, "estágio %d" % number)
		# Let the C++ scheduler telegraph and land both attacks before opening the window.
		for i in 100:
			fight.boss.advance(0.1)
		for attack in boss.sheet.stages[number - 1].attacks:
			check("baratona_" + attack.id in sounds, attack.id)
		match number:
			1:
				for i in 2:
					fight.resolve(boss, {"golpe":"barrigada_sismica"}, bel)
			2:
				for i in 2:
					fight.resolve(boss, {"golpe":"bote_aereo"}, zilu)
			3:
				fight.resolve(boss, {"golpe":"dueto_sonico"}, bel)
		check(sm.get_state() == ["rachada","caida","sem_folego"][number-1], "janela %d" % number)
		for i in 20:
			if sm.get_phase() != "combat":
				break
			fight.resolve(boss, {"golpe":"coelhinho"}, zilu)
		if number < 3:
			check(sm.get_phase() == "transition", "transição")
			await frames(186)
			stage.dialogue.box.pular()
	check(sm.get_phase() == "defeated" and boss.bar.vida == 0, "Dona Baratona derrotada")
	stage.dialogue.box.pular()
	await frames(86)
	stage.dialogue.box.pular()
	check(app.results != null and app.progress.get_petisco_count(stage.level_id) == 0, "arena não altera campanha")

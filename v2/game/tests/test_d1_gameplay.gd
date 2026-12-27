extends SceneTree
# godot_console --headless --path v2/game --script res://tests/test_d1_gameplay.gd

var stage
var bel
var zilu
var sounds: Array[String] = []
var checks := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label)


func frames(count: int) -> void:
	for i in count:
		await physics_frame


func place(cat, pos: Vector3) -> void:
	cat.global_position = pos
	cat.velocity = Vector3.ZERO
	cat.reset_physics_interpolation()
	stage.ai.reset()


func drive(key: String, ticks: int) -> void:
	Input.action_press(key)
	await frames(ticks)
	Input.action_release(key)


func jump_height(cat) -> float:
	var base: float = cat.position.y
	var top := base
	Input.action_press("jump")
	for i in 72:
		await physics_frame
		top = maxf(top, cat.position.y)
	Input.action_release("jump")
	check(cat.is_on_floor(), "pouso " + cat.id)
	return top - base


func touch(index: int, pos: Vector2, pressed: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = pos
	event.pressed = pressed
	root.push_input(event, true)
	await frames(3)


func extra_actions() -> void:
	place(zilu, Vector3(3.4, 0.02, 2.2))
	place(bel, Vector3(11.4, 2.92, 5.7))
	await frames(28)
	check(zilu.position.distance_to(bel.position) < 2, "IA recuperada fora do quadro")
	zilu.hp = 30
	await drive("interact", 2)
	await frames(76)
	check(zilu.hp == 45, "petisquinho")
	await drive("meow", 5)
	await frames(45)
	check("miado_ziluzinha" in sounds and stage.hud._faro > 0, "Faro")
	await drive("meow", 34)
	await frames(47)
	check("miado_sonico_agudo" in sounds, "Miado Sônico")
	await drive("special", 2)
	await frames(70)
	check("coelhinho" in sounds and zilu.cooldown.coelhinho > 1.0, "Coelhinho e recarga")
	Input.action_press("jump")
	await frames(9)
	await drive("attack", 2)
	Input.action_release("jump")
	await frames(70)
	check("bote_aereo" in sounds, "Bote Aéreo")


func controls() -> void:
	stage.hud.toque_ativo = true
	await frames(4)
	var start = stage.active
	var pad = stage.hud.toque
	var button: Vector2 = pad.visuais[&"swap"].get_global_rect().get_center()
	await touch(1, button, true)
	await touch(1, button, false)
	check(stage.active != start, "troca por toque")
	var origin: Vector2 = pad.joystick.get_global_rect().get_center()
	await touch(2, origin, true)
	var drag := InputEventScreenDrag.new()
	drag.index = 2
	drag.relative = Vector2(96, 0)
	drag.position = origin + drag.relative
	root.push_input(drag, true)
	await frames(8)
	check(Input.get_action_strength("move_right") > 0.5, "analógico virtual")
	await touch(2, drag.position, false)
	origin = Vector2(735, 360)
	var old_yaw: float = stage.rig.yaw
	await touch(3, origin, true)
	drag = InputEventScreenDrag.new()
	drag.index = 3
	drag.relative = Vector2(72, 40)
	drag.position = origin + drag.relative
	root.push_input(drag, true)
	await touch(3, drag.position, false)
	check(absf(stage.rig.yaw - old_yaw) > 0.2, "órbita por toque")
	stage.hud.toque_ativo = false
	stage.rig.yaw = 0
	await frames(25)
	for code in [KEY_R, KEY_TAB]:
		start = stage.active
		for pressed in [true, false]:
			var event := InputEventKey.new()
			event.physical_keycode = code
			event.pressed = pressed
			Input.parse_input_event(event)
			await frames(2)
		check(stage.active != start, "tecla " + OS.get_keycode_string(code))
		await frames(25)


func prop_sounds() -> void:
	var levels: Dictionary = stage.Kit.spec("levels.json")
	for body: RigidBody3D in stage.get_node("House/objetos").get_children():
		var entry: Dictionary = levels.prop_types[body.get_meta("prop_type")]
		var expected: String = "prop_" + entry.sound
		body.freeze = true
		body.linear_velocity = Vector3.ZERO
		sounds.clear()
		stage.world._launch(bel, body, 3.5, true)
		check(not body.freeze and sounds == [expected], str(body.name) + " " + expected)
	await frames(8)


func landings() -> void:
	# Clear loose props from the contact patches only for this isolated drop test.
	for body in stage.get_node("House/objetos").get_children():
		body.collision_layer = 0
	var targets := {
		"sofa_assento": Vector2(0.8, 3.9), "sofa_encosto": Vector2(0.32, 4),
		"poltrona": Vector2(2.55, 6.38), "mesa_centro": Vector2(2.45, 4),
		"rack_tv": Vector2(6.26, 3.68), "tv_topo": Vector2(6.312, 4.5),
		"mesa_jantar": Vector2(8.7, 4.5), "bancada": Vector2(8.6, 0.49),
		"geladeira": Vector2(7, 0.34), "armario_aereo": Vector2(8, 0.17),
		"comoda_corredor": Vector2(9.5, 0.24), "cama_casal": Vector2(3, 5),
		"comoda_quarto": Vector2(2, 6.7), "cadeira_quarto": Vector2(0.36, 3.45),
		"guarda_roupa": Vector2(1.4, 2.84), "vaso_caixa": Vector2(4.76, 4.35),
		"pia_banheiro": Vector2(7, 3.65), "cama_solteiro": Vector2(11.5, 5.5),
		"escrivaninha": Vector2(7.8, 4.7), "arranhador_baixo": Vector2(7.56, 6.65),
		"arranhador_alto": Vector2(7.85, 6.42),
	}
	var level: Dictionary = stage.Kit.spec("levels.json").levels[0]
	check(level.climbables.size() == targets.size(), "todos os móveis")
	for item in level.climbables:
		var point: Vector2 = targets[item.id]
		var height: float = item.top_m + (0 if item.room in ["sala", "cozinha"] else 2.9)
		for cat in [zilu, bel]:
			if item.access != "ambas" and item.access != cat.id:
				continue
			if stage.active != cat:
				stage.swap()
			place(cat, Vector3(point.x, height + 0.105, point.y))
			await frames(26)
			check(cat.is_on_floor() and absf(cat.position.y - height) < 0.02,
				"pouso %s %s %s" % [cat.id, item.id, cat.position])


func _run() -> void:
	stage = load("res://gameplay/stage_d1.tscn").instantiate()
	root.add_child(stage)
	stage.rig.yaw = 0
	stage.fx.sound_played.connect(func(event): sounds.append(event))
	bel = stage.active
	zilu = stage.partner
	await frames(15)
	check(bel.id == "bilili" and zilu.id == "ziluzinha", "dupla")
	check(bel.hp > zilu.hp and bel.stats.mass_kg > zilu.stats.mass_kg, "assimetria")
	for cat in [bel, zilu]:
		for clip in ["idle", "walk", "run", "jump_air", "victory"]:
			check(cat.animation.get_animation(clip).loop_mode == Animation.LOOP_LINEAR, cat.id + clip)
		place(cat, Vector3(3.8, 0.02, 2))
		await frames(10)
		var h := await jump_height(cat)
		check(absf(h - cat.stats.jump_height_m) <= 0.02, "%s pulo %.3f" % [cat.id, h])
		await drive("move_right", 25)
		check(absf(cat.velocity.x - cat.stats.speed_mps) < 0.02, "velocidade " + cat.id + str(cat.velocity))
		await frames(20)
		var before: Vector3 = stage.partner.position
		await drive("swap", 1)
		await frames(1)
		check(stage.active != cat and stage.hud.gata_ativa == stage.active.id, "troca/HUD")
		check(stage.active.position.distance_to(before) < 0.14, "troca preserva posição")
		await frames(25)

	place(bel, Vector3(1.1, 0.01, 0.6))
	place(zilu, Vector3(0.6, 0.01, 0.6))
	await frames(10)
	await drive("move_right", 133)
	await frames(45)
	check(bel.position.y > 2.88, "subida " + str(bel.position))
	check(zilu.position.y > 2.5 and zilu.position.distance_to(bel.position) < 1.6, "IA subiu " + str(zilu.position))
	await drive("move_left", 132)
	await frames(45)
	check(bel.position.y < 0.2 and zilu.position.y < 1, "descida " + str([bel.position, zilu.position]))

	place(bel, Vector3(2.33, 0.03, 3.35))
	await frames(12)
	var cup = stage.get_node("House/objetos/caneca_creme")
	check(cup.freeze and cup.get_parent().get_child_count() == 17, "objetos")
	await drive("attack", 1)
	await frames(95)
	check(not cup.freeze and cup.position.y < 0.4 and "prop_clink" in sounds, "queda da caneca " + str(cup.position))
	place(bel, Vector3(4, 0.01, 2))
	await frames(10)
	var top := 0.0
	Input.action_press("special")
	for i in 33:
		await physics_frame
		top = maxf(top, bel.position.y)
	Input.action_release("special")
	check(not "barrigada_sismica" in sounds and absf(top - 0.9) < 0.025, "altura barrigada %.3f" % top)
	await frames(1)
	check("barrigada_sismica" in sounds and bel.position.y < 0.02, "impacto a 0,55 s")
	await frames(40)

	place(bel, Vector3(5.95, 2.915, 1.9))
	place(zilu, Vector3(6.45, 2.915, 1.65))
	bel.activate_zoomies()
	await frames(10)
	await drive("move_back", 30)
	check(bel.position.z < 2.4, "Belinha bloqueada com Zoomies")
	place(bel, Vector3(0.36, 3.66, 3.4))
	await frames(10)
	Input.action_press("jump")
	await frames(12)
	await drive("move_forward", 35)
	Input.action_release("jump")
	await frames(30)
	check(bel.position.z >= 3.1, "guarda-roupa exclusivo " + str(bel.position))
	place(bel, Vector3(6.1, 2.915, 1.94))
	place(zilu, Vector3(5.95, 2.915, 1.98))
	stage.swap()
	await frames(10)
	await drive("move_back", 25)
	await frames(10)
	check(zilu.position.z > 2.6 and stage.world.unlocked, "portinha e trinco " + str(zilu.position))
	stage.swap()
	await drive("interact", 2)
	await frames(60)
	check(stage.world.opened and not stage.get_node("House/objetos/cesto_roupa").freeze, "porta e cesto")
	place(bel, Vector3(11.62, 0.015, 4.72))
	bel.hp = 50
	await frames(10)
	await drive("interact", 1)
	await frames(75)
	check(bel.hp == 90 and "comer_tigela" in sounds, "tigela")
	place(bel, Vector3(6.25, 2.915, 5.05))
	await frames(12)
	await drive("interact", 2)
	await frames(15)
	check(bel.animation.current_animation == "interact_litter" and "cavar_areia" in sounds, "cavar")
	await frames(100)
	check(bel.zoomies > 9.9 and stage.hud._zoomies > 9.8, "10 s de Zoomies " + str(bel.zoomies))
	await drive("move_forward", 25)
	check(absf(bel.velocity.z + 4.5) < 0.05, "velocidade Zoomies " + str(bel.velocity))
	stage.swap()
	check(stage.hud._zoomies == 0 and bel.zoomies > 9, "buff individual")
	place(zilu, Vector3(4, 0.01, 2))
	place(bel, Vector3(3, 0.01, 2))
	for i in 100:
		await frames(25)
		if i % 10 == 0:
			await drive("jump", 1)
		elif i % 10 == 4:
			await drive("attack", 1)
		check(stage.swap(), "troca %d" % i)
	check(bel.zoomies == 0 and bel.is_on_floor() and zilu.is_on_floor(), "fim do buff e estabilidade")
	await frames(32)
	await extra_actions()
	await controls()
	await prop_sounds()
	await landings()
	print("D1: %d verificações, %d falhas" % [checks, failures])
	stage.queue_free()
	await process_frame
	OS.delay_msec(150)
	await process_frame
	quit(1 if failures else 0)

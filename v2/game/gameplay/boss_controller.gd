extends "res://gameplay/enemy_actor.gd"

signal acted(event: Dictionary)

const HUD := preload("res://ui/boss/boss_hud.tscn")
var machine := BossStateMachine.new()
var bar
var intro: Camera3D
var pan: Tween
var presenting := false
var aim := Vector3.ZERO
var warning: MeshInstance3D
var speed := 0.0
var action_time := 0.0
var rush := 0.0
var charging := false
var stance := "" ## defense state, also known by a co-op guest


func start(host, db: SpecDatabase, config: Dictionary) -> void:
	combat = host
	sheet = config
	var stage = combat.stage
	var point = stage.get_node_or_null("House/marcadores/baratas/dona_baratona")
	if not point:
		point = stage.get_node_or_null("House/marcadores/chefao")
	if point:
		position = point.global_position
	else:
		var room: Dictionary = stage.Kit.por_id(stage.level.rooms, "salao_do_trono")
		var bounds: Array = room.bounds_m
		position = Vector3((bounds[0] + bounds[2]) / 2, room.floor_y, (bounds[1] + bounds[3]) / 2)
	spawn = position
	load_model()
	parts("carapaca", 1)
	bar = HUD.instantiate()
	stage.get_node("Overlay").add_child(bar)
	stage.hud.modo_chefao(true)
	stage.get_node("Overlay").move_child(stage.dialogue.box, -1)
	machine.setup(db, sheet.id)
	if not combat.guest:
		machine.boss_event.connect(_event)
		machine.start()


func present() -> void:
	combat.stage.freeze_controls(true)
	presenting = true
	play("idle")
	intro = Camera3D.new()
	add_child(intro)
	_frame(Vector3(1.6, 1.35, 3.2))
	intro.make_current()
	var script_data: Dictionary = combat.stage.Kit.spec("dialogues.json")
	var steps: Array = script_data.cutscenes[sheet.intro_cutscene].steps
	pan = intro.create_tween().set_trans(Tween.TRANS_SINE)
	for step in steps:
		if step.type != "camera":
			continue
		match step.shot:
			"plano_geral":
				pan.tween_method(_frame, intro.position, Vector3(0.65, 0.12, 1.7), step.duration_s)
			"travelling_baixo":
				pan.tween_method(_frame, Vector3(0.65, 0.12, 1.7), Vector3(0.2, 0.8, 1.7), step.duration_s)
			"zoom_seco":
				pan.tween_property(intro, "fov", 50.0, step.duration_s)
	pan.tween_callback(_banner)


func _frame(point: Vector3) -> void:
	intro.position = point
	intro.look_at(global_position + Vector3.UP * 0.42)


func _banner() -> void:
	play("roar")
	combat.fx.sound("baratona_rugido", position)
	bar.apresentacao_terminada.connect(_conversation, CONNECT_ONE_SHOT)
	bar.mostra_banner()


func _conversation() -> void:
	if not presenting:
		return
	presenting = false
	combat.stage.freeze_controls(true)
	_frame(Vector3(0.55, 0.55, 2.35))
	play("dialogue_talk")
	combat.stage.dialogue.scene(sheet.intro_cutscene)


func _unhandled_input(event: InputEvent) -> void:
	if not presenting:
		return
	if event.is_action_pressed("ui_accept") or event.is_action_pressed("ui_cancel") or (event is InputEventScreenTouch and event.pressed):
		get_viewport().set_input_as_handled()
		if pan.is_running():
			combat.stage.dialogue.skip_intro()


func hurry() -> void:
	if presenting:
		pan.kill()
		_conversation()


func finish_intro() -> void:
	if intro:
		intro.queue_free()
	combat.stage.rig.camera.make_current()
	bar.mostra_barra()
	if not combat.guest:
		machine.finish_intro()


func accept(result: Dictionary) -> void:
	if machine.apply_result(result) and machine.get_phase() == "combat":
		for key in result.hits:
			bar.define_golpes(key, result.hits[key])
		acted.emit({"type": "hits", "hits": result.hits})


func _event(event: Dictionary) -> void:
	var stage = combat.stage
	match event.type:
		"stage_started":
			speed = event.speed_mps
			stance = event.state
			parts(event.state, event.stage)
			bar.define_defesa(event.state)
			if event.dialogue:
				stage.dialogue.scene(event.dialogue)
		"damaged":
			bar.define_vida(event.hp_total)
		"state_changed":
			stance = event.to
			parts(event.to, event.stage)
			bar.define_defesa(event.to)
		"window_opened":
			_clear_attack()
			play("fall" if stance == "caida" else "flipped")
		"window_closed":
			play("idle")
		"stage_broken", "defeated":
			_clear_attack()
			combat.fx.sound("baratona_quebra_estagio", position)
			combat.fx.effect("baratona_quebra_estagio", self)
			if event.type == "defeated":
				dead = true
				play("defeat")
				stage.dialogue.scene(event.dialogue)
			else:
				play("hurt")
				for cat in [stage.active, stage.partner]:
					cat.hp = minf(cat.stats.hp, cat.hp + event.heals_cats_hp)
				if event.stage == 1:
					var file := "dona_baratona_carapaca_solta"
					if OS.has_feature("mobile"):
						file += "_mobile"
					var shell = load("res://enemies/" + file + ".glb").instantiate()
					combat.add_child(shell)
					shell.position = position
		"attack_telegraph":
			aim = event.get("aim", combat.quarry(position).position)
			event.aim = aim
			var dir: Vector3 = aim - position
			rotation.y = atan2(dir.x, dir.z)
			action_time = event.telegraph_s
			play(event.clips[0])
			_warn(event.attack_id)
		"attack_hit":
			_attack(event)
		"summon":
			play("summon")
			if combat.guest:
				return
			var alive: int = combat.enemies.filter(func(e): return e.sheet.id == event.enemy_id).size()
			for i in mini(event.count, event.max_alive - alive):
				combat.spawn(event.enemy_id, position + Vector3.RIGHT.rotated(Vector3.UP, i * 2.1))
		"hits":
			for key in event.hits:
				bar.define_golpes(key, event.hits[key])
	acted.emit(event)


func _clear_attack() -> void:
	action_time = 0
	rush = 0
	charging = false
	if is_instance_valid(warning):
		warning.queue_free()


func _warn(id: String) -> void:
	warning = MeshInstance3D.new()
	var disk := CylinderMesh.new()
	disk.height = 0.015
	disk.top_radius = 1.1 if id in ["investida", "rasante", "chuva_de_tampinhas"] else 2.6
	disk.bottom_radius = disk.top_radius
	var mat := StandardMaterial3D.new()
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1, 0.14, 0.03, 0.38)
	disk.material = mat
	warning.mesh = disk
	combat.add_child(warning)
	warning.position = aim if disk.top_radius < 2 else position
	warning.position.y = spawn.y + 0.035


func _attack(event: Dictionary) -> void:
	_clear_attack()
	var id: String = event.attack_id
	combat.fx.sound("baratona_" + id, position)
	if id == "gas_condominial":
		combat.cloud(position, 2.6, 4.0, event.damage)
		return
	if id in ["investida", "rasante"]:
		rush = 0.42
		charging = id == "investida"
		play("run" if id == "investida" else "fly_attack")
	if id == "chuva_de_tampinhas":
		for i in 3:
			_cap(aim + Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 3) * 0.52)
	for cat in [combat.stage.active, combat.stage.partner]:
		var struck: bool = cat.position.distance_to(aim) < 1.1
		if id in ["pisao", "chilique"]:
			struck = cat.is_on_floor() and cat.position.distance_to(position) < 2.6 and cat.position.y < spawn.y + 0.35
		if struck:
			combat.hurt(cat, event.damage)


func advance(dt: float) -> void:
	machine.step(dt)
	if machine.get_phase() != "combat":
		return
	action_time -= dt
	rush -= dt
	var flying := machine.get_state() == "voando"
	var exposed := machine.get_state() in ["rachada", "caida", "sem_folego"]
	var direction: Vector3 = combat.quarry(position).position - position
	velocity = Vector3.ZERO
	if not exposed and action_time <= 0:
		if rush > 0:
			velocity = basis.z * 5
		elif direction.length() > 1.2:
			velocity = direction.slide(Vector3.UP).normalized() * speed
			rotation.y = atan2(velocity.x, velocity.z)
			play("fly" if flying else "walk")
		else:
			play("fly" if flying else "idle")
	elif exposed and not anim.is_playing():
		play("stunned")
	velocity.y = clampf((spawn.y + (0.85 if flying and rush <= 0 else 0.0) - position.y) * 6, -4, 3)
	move_and_slide()
	if rush > 0 and charging:
		for index in get_slide_collision_count():
			var body = get_slide_collision(index).get_collider()
			if body.is_in_group("boss_crate") or str(body.name).begins_with("caixote"):
				combat.resolve(self, {"event": "investida_bateu_no_caixote"}, combat.stage.active)
				break


func _cap(point: Vector3) -> void:
	var item := RigidBody3D.new()
	item.set_meta("prop_type", "metal")
	item.mass = 0.18
	item.position = point + Vector3.UP * 1.8
	var shape := CollisionShape3D.new()
	var disk := CylinderShape3D.new()
	disk.radius = 0.09
	disk.height = 0.048
	shape.shape = disk
	item.add_child(shape)
	var visual := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = disk.radius
	mesh.bottom_radius = disk.radius
	mesh.height = disk.height
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("eb5031")
	mat.metallic = 0.35
	mesh.material = mat
	visual.mesh = mesh
	item.add_child(visual)
	combat.stage.get_node("House/objetos").add_child(item)
	combat.stage.world.track(item)
	item.get_tree().create_timer(25, false).timeout.connect(item.queue_free)

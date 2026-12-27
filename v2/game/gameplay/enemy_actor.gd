extends CharacterBody3D

var polish := preload("res://gameplay/actor_feedback.gd").new()
var sheet: Dictionary
var target: Dictionary
var spawn: Vector3
var model: Node3D
var anim: AnimationPlayer
var state_left := 0.0
var stunned := 0.0
var attack_left := 0.0
var windup := 0.0
var flee := 0.0
var patrol := 0.0
var route := Vector3.ZERO
var retarget := 0.0
var noise: AudioStreamPlayer3D
var dead := false
var combat
var captor: CharacterBody3D
var _layer: int
var _mask: int
var marker: Label3D
var net_id := 0
@onready var agent: NavigationAgent3D = $Agent


func setup(host, data: Dictionary, pos: Vector3) -> void:
	combat = host
	sheet = data
	target = combat.resolver.make_target(sheet.id, 1)
	spawn = pos
	global_position = pos
	load_model()
	_set_state(target.state, 0.0)
	noise = AudioStreamPlayer3D.new()
	add_child(noise)
	noise.max_distance = 3.0
	noise.bus = "SFX"
	marker = Label3D.new()
	marker.text = "◆"
	marker.font_size = 48
	marker.position.y = 0.32
	marker.modulate = Color("ffe77d")
	marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	marker.no_depth_test = true
	marker.hide()
	add_child(marker)


func load_model() -> void:
	var file: String = sheet.model
	if OS.has_feature("mobile"):
		file = file.replace(".glb", "_mobile.glb")
	model = load("res://enemies/" + file).instantiate()
	add_child(model)
	polish.setup(self, model, 0.28 if sheet.has("speed_mps") else 1.1)
	anim = model.find_children("*", "AnimationPlayer", true, false).front()
	for clip in sheet.animation_clips:
		if clip in ["idle", "run", "walk", "fly", "flipped", "stunned", "held"]:
			anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	play("idle")


func play(clip: String) -> void:
	anim.speed_scale = 1.0
	if anim.current_animation != clip:
		anim.play(clip, 0.06)


func parts(state: String, stage := 0) -> void:
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var key := str(mesh.name)
		if key.begins_with("casca_inteira"):
			mesh.visible = state != "casco_quebrado"
		elif key.begins_with("casca_rachada"):
			mesh.visible = state == "casco_quebrado"
		elif key.begins_with("carapaca_inteira"):
			mesh.visible = state == "carapaca"
		elif key.begins_with("carapaca_rachada"):
			mesh.visible = state == "rachada"
		elif stage > 0 and key.begins_with("asas"):
			mesh.visible = stage >= 2
		var index := mesh.find_blend_shape_by_name("inflada")
		if index >= 0:
			mesh.set_blend_shape_value(index, 1.0 if state in ["inflada", "furiosa"] else 0.0)


func _set_state(state: String, duration: float) -> void:
	target.state = state
	state_left = duration
	windup = 0
	parts(state)
	if state == "voando":
		play("takeoff")
	elif state == "no_chao":
		play("land")
	elif state == "entocada":
		global_position = spawn
		velocity = Vector3.ZERO


func accept(result: Dictionary) -> void:
	target.hp = result.hp
	target.hits = result.hits
	if result.morreu:
		fade()
		combat.killed(self)
	elif result.estado_novo == result.estado_anterior and result.duracao_estado_s > 0:
		state_left = result.duracao_estado_s
	elif result.estado_novo != result.estado_anterior:
		_set_state(result.estado_novo, result.duracao_estado_s)
		if result.carapaca_quebrou:
			stunned = 1.1
			play("flipped")


## Co-op guest: draws what the host simulated.
func mirror(pose: Transform3D, clip: String) -> void:
	var travel := (pose.origin - global_position).slide(Vector3.UP).length()
	var moving := travel > 0.002
	global_transform = pose
	play(clip)
	if clip in ["walk", "run"]:
		var base: float = sheet.speed_mps.patrol if clip == "walk" else sheet.speed_mps.chase
		anim.speed_scale = clampf(travel / maxf(0.001, get_physics_process_delta_time() * base), 0.7, 2.2)
	_sound(target.state == "voando", moving or target.state == "voando")


func mirror_state(hp: float, state: String) -> void:
	target.hp = hp
	if state != target.state:
		_set_state(state, 0.0)


func fade() -> void:
	release()
	dead = true
	noise.stop()
	marker.hide()
	play("die")
	get_tree().create_timer(0.85, false).timeout.connect(queue_free)


func _route(goal: Vector3, dt: float) -> Vector3:
	retarget -= dt
	if NavigationServer3D.map_get_iteration_id(agent.get_navigation_map()) > 0:
		if retarget <= 0:
			agent.target_position = goal
			retarget = 0.25
		if not agent.is_navigation_finished():
			var point := agent.get_next_path_position()
			if agent.is_target_reachable():
				goal = point
	return (goal - global_position).slide(Vector3.UP).normalized()


func _sound(flying: bool, moving: bool) -> void:
	if not moving:
		noise.stop()
		return
	var cue := "barata_asas" if flying else "barata_patinhas"
	if noise.name != cue:
		var entry: Dictionary = combat.fx.sounds[cue]
		noise.name = cue
		noise.stream = combat.fx._asset(entry.files[0])
		noise.volume_db = entry.volume_db
	if not noise.playing:
		noise.play()


func grab(cat: CharacterBody3D) -> void:
	captor = cat
	_layer = collision_layer
	_mask = collision_mask
	collision_layer = 0
	collision_mask = 0
	velocity = Vector3.ZERO
	windup = 0
	noise.stop()
	marker.hide()
	play("held")
	_follow_paws()


func _follow_paws() -> void:
	global_transform = captor.global_transform.translated_local(Vector3(0, 0.21, 0.055))


func release() -> void:
	if not captor:
		return
	collision_layer = _layer
	collision_mask = _mask
	global_position = captor.to_global(Vector3(0, 0.01, 0.12))
	velocity = Vector3.ZERO
	captor = null
	retarget = 0
	reset_physics_interpolation()


func tick(dt: float, cat, can_attack: bool) -> void:
	if captor:
		_follow_paws()
		return
	if polish.pause_left > 0:
		var pause := minf(polish.pause_left, dt)
		polish.pause_left -= pause
		dt -= pause
		if dt <= 0:
			anim.speed_scale = 0
			return
	if state_left > 0:
		state_left -= dt
		if state_left <= 0:
			var next: String = sheet.defense_states[target.state].next
			_set_state(next, float(sheet.defense_states[next].duration_s) if sheet.defense_states[next].duration_s != null else 0.0)
	var diff: Vector3 = cat.global_position - global_position
	var distance := diff.length()
	if target.state == "pousada" and distance < 1.2:
		combat.resolve(self, {"event": "gata_proxima"}, cat)
	var flying: bool = target.state == "voando"
	var speed: Dictionary = sheet.speed_mps
	attack_left -= dt
	stunned -= dt
	flee -= dt
	var direction := Vector3.ZERO
	var clip := "idle"
	var rate := 0.0
	if stunned > 0 or target.state == "virada":
		clip = "held" if anim.current_animation == "held" else "flipped"
	elif target.state == "no_chao":
		clip = "stunned"
	elif target.state in ["pousada", "entocada"]:
		pass
	elif windup > 0:
		clip = "attack"
		windup -= dt
		if windup <= 0:
			if distance < 0.85 and combat.visible_to(self, cat):
				combat.hurt(cat, sheet.contact_damage)
				if target.state == "inflada":
					combat.cloud(global_position, 1.4, 4.0)
			attack_left = 2.0
			flee = 0.5
	elif flee > 0:
		direction = -diff.slide(Vector3.UP).normalized()
		rate = speed.flee
		clip = "run"
	elif distance < sheet.perception_m and absf(diff.y) < 1.65 and combat.visible_to(self, cat):
		var planar := diff.slide(Vector3.UP).length()
		if planar < 0.25:
			direction = -diff.slide(Vector3.UP).normalized()
			rate = speed.flee
			clip = "walk"
		elif can_attack and distance < 0.68 and attack_left <= 0:
			windup = 0.59 if flying else 0.34
			clip = "attack"
		elif planar > 0.5:
			direction = _route(cat.global_position, dt)
			rate = speed.fly if flying else (1.5 if target.state == "casco_quebrado" else speed.chase)
			clip = "run"
	else:
		patrol -= dt
		if patrol <= 0:
			patrol = randf_range(1.1, 2.4)
			route = spawn + Vector3(randf_range(-0.6, 0.6), 0, randf_range(-0.6, 0.6))
		if global_position.distance_to(route) > 0.14:
			direction = _route(route, dt)
			rate = speed.patrol
			clip = "walk"
	if flying and clip != "attack":
		clip = "fly"
	if anim.current_animation not in ["takeoff", "land"] or not anim.is_playing():
		play(clip)
	_sound(flying, rate > 0 or flying)
	velocity.x = direction.x * rate
	velocity.z = direction.z * rate
	if flying:
		var altitude: float = cat.position.y + (0.22 if windup > 0 else 0.62)
		velocity.y = clampf((clampf(altitude, spawn.y + 0.18, spawn.y + 0.95) - position.y) * 5, -3, 3)
	else:
		velocity.y = 0 if is_on_floor() else minf(0, velocity.y) - 12.5 * dt
	if rate > 0:
		rotation.y = lerp_angle(rotation.y, atan2(direction.x, direction.z), 1 - exp(-12 * dt))
	move_and_slide()
	if anim.current_animation in ["walk", "run"]:
		var base_clip_speed: float = speed.patrol if anim.current_animation == "walk" else speed.chase
		anim.speed_scale = clampf(get_real_velocity().slide(Vector3.UP).length() / maxf(0.1, base_clip_speed), 0.7, 2.2)

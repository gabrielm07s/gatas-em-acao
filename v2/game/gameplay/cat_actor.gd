extends PetController

signal boosted(id: String)
signal impact(cat, ability: String, beat: String)
signal cast(cat, ability: String)

const JUMP := 1
const RELEASE := 2
const SLAM := 4

var id: String
var data: Dictionary
var sheet: Dictionary
var stats: Dictionary
var down := 0.0
var hp: float
var energy: float
var zoomies := 0.0
var cooldown := {}
var animation: AnimationPlayer
var fx
var action := ""
var crawling := false
var _elapsed := 0.0
var _clip := ""
var _beats := {}
var _slam := false
var casts := 0
var guest := false ## co-op guest: the host grants and ends the Zoomies
var _jump_clip := 0.0
var _stride := 0.0
var _air_time := 0.0
var _surface := ""
var polish := preload("res://gameplay/actor_feedback.gd").new()
var _sand: Node3D
var _aura
var _model: Node3D


func setup(character: Dictionary, spec: Dictionary, feedback: Node3D) -> void:
	id = character.id
	name = id
	data = spec
	sheet = character
	stats = character.stats
	hp = stats.hp
	energy = data.world.energy.start
	fx = feedback
	configure(sheet, data)
	var capsule := CapsuleShape3D.new()
	capsule.radius = stats.collider_half_width_m
	capsule.height = stats.collider_height_m
	$Body.shape = capsule
	$Body.position.y = capsule.height / 2
	var file := id + "_mobile.glb" if OS.has_feature("mobile") else str(sheet.model)
	_model = load("res://characters/%s/%s" % [id, file]).instantiate()
	add_child(_model)
	polish.setup(self, _model, 0.62, id == "ziluzinha")
	animation = _model.find_children("*", "AnimationPlayer", true, false).front()
	for clip in sheet.animation_clips:
		var anim := animation.get_animation(clip)
		if data.animation_clips[clip].loop or clip == "victory":
			anim.loop_mode = Animation.LOOP_LINEAR
	animation.play("idle")


func ability_for(input: String) -> String:
	for key in sheet.abilities:
		if data.abilities[key].input == input:
			return key
	return ""


func set_crawl(enabled: bool) -> void:
	if enabled == crawling:
		return
	crawling = enabled
	var shape: CapsuleShape3D = $Body.shape
	var gap: Dictionary = data.abilities.passagem_estreita.params
	shape.radius = minf(stats.collider_half_width_m, gap.min_gap_height_m * 0.48) if enabled else stats.collider_half_width_m
	shape.height = gap.min_gap_height_m - 0.002 if enabled else stats.collider_height_m
	$Body.position.y = shape.height * 0.5


func clear_buffs() -> void:
	zoomies = 0.0
	for effect in [_aura, _sand]:
		if is_instance_valid(effect):
			effect.stop()
	_aura = null
	_sand = null


func activate_zoomies() -> void:
	zoomies = data.status_effects.zoomies.duration_s
	boosted.emit(id)
	if is_instance_valid(_aura):
		_aura.stop()
	_aura = fx.effect("zoomies_aura", self, true)
	fx.sound("zoomies", global_position)


## Co-op guest: follows the host's timer.
func mirror_zoomies(left: float) -> void:
	if left > 0 and zoomies <= 0:
		_aura = fx.effect("zoomies_aura", self, true)
	elif left <= 0 and zoomies > 0 and is_instance_valid(_aura):
		_aura.stop()
	zoomies = left


func perform(key: String) -> bool:
	if down > 0 or key == "" or action != "" or crawling or cooldown.get(key, 0.0) > 0:
		return false
	if key not in sheet.abilities and key not in data.shared_abilities:
		return false
	var skill: Dictionary = data.abilities[key]
	if energy < skill.energy_cost or (not is_on_floor() and key != "bote_aereo"):
		return false
	energy -= skill.energy_cost
	cooldown[key] = skill.cooldown_s
	action = key
	casts = (casts + 1) & 255
	_elapsed = 0.0
	_clip = skill.clips[0]
	_beats = sheet.clip_events.get(_clip, {})
	_slam = key == "barrigada_sismica"
	animation.speed_scale = 1.0
	animation.play(_clip, 0.06)
	if key == "cavar_areia":
		fx.sound(key, global_position)
		_sand = fx.effect("areia_cavar", self, true)
	elif key == "empurrao_pesado":
		fx.sound(key, global_position)
		impact.emit(self, key, "push")
	elif key == "bote_aereo":
		fx.sound(key, global_position)
	cast.emit(self, key)
	return true


func _advance_action(dt: float) -> void:
	if action == "":
		return
	var before := _elapsed
	_elapsed += dt
	for beat in _beats:
		var time: float = _beats[beat][0]
		if before + 0.000001 < time and time <= _elapsed + 0.000001:
			impact.emit(self, action, beat)
	var duration: float = data.animation_clips[_clip].duration_s
	if action == "cavar_areia":
		duration = data.abilities[action].params.duration_s
	if _elapsed + 0.000001 >= duration:
		if action == "cavar_areia" and not guest:
			activate_zoomies()
		action = ""


func tick(move: Vector2, yaw: float, buttons: int, dt: float) -> void:
	if down > 0:
		return
	if polish.pause_left > 0:
		var pause := minf(polish.pause_left, dt)
		polish.pause_left -= pause
		dt -= pause
		if dt <= 0:
			animation.speed_scale = 0.0
			return
	animation.speed_scale = 1.0
	for key in cooldown:
		cooldown[key] = maxf(0, cooldown[key] - dt)
	if zoomies > 0:
		zoomies = maxf(0, zoomies - dt)
		if zoomies < 0.00001:
			zoomies = 0
			if is_instance_valid(_aura):
				_aura.stop()
	var power: Dictionary = data.world.energy
	energy = minf(power.max, energy + dt * (power.regen_zoomies_per_s if zoomies > 0 else power.regen_per_s))
	if action != "":
		buttons = SLAM if _slam else 0
		_slam = false
		move = Vector2.ZERO
		velocity.x = 0
		velocity.z = 0
	elif crawling:
		buttons = 0
	var scale_speed: float = data.abilities.passagem_estreita.params.speed_multiplier if crawling else 1.0
	velocity = step(move, yaw, buttons, zoomies > 0, scale_speed, dt)
	if action == "bote_aereo" and _elapsed < sheet.clip_events.pounce.impact[0]:
		var dash := basis.z * float(data.abilities.bote_aereo.params.dash_speed_mps)
		velocity.x = dash.x
		velocity.z = dash.z
	var plan := Vector2(velocity.x, velocity.z)
	if plan.length_squared() > 0.01:
		rotation.y = lerp_angle(rotation.y, atan2(plan.x, plan.y), 1 - exp(-stats.turn_rate * dt))
	move_and_slide()
	_advance_action(dt)
	_locomotion(dt)


func _locomotion(dt: float) -> void:
	_jump_clip -= dt
	var speed := get_real_velocity().slide(Vector3.UP).length()
	if not is_on_floor():
		_air_time += dt
	else:
		if _air_time > 0.08:
			fx.sound("pouso", global_position)
			if action == "":
				_play("jump_land")
				_jump_clip = 0.12
		_air_time = 0
		for i in get_slide_collision_count():
			var collision := get_slide_collision(i)
			if collision.get_normal().y > 0.65:
				_surface = collision.get_collider().name
		if speed > 0.1:
			_stride += speed * dt
			if _stride >= 0.44:
				_stride = 0
				fx.sound(_footstep(), global_position)
	if action != "" or (animation.current_animation == "hurt" and animation.is_playing()):
		return
	if did_jump():
		_jump_clip = 0.13
		_play("jump_start")
		fx.sound("pulo", global_position)
	elif _jump_clip <= 0:
		if crawling:
			_play("crawl")
		elif not is_on_floor():
			_play("jump_air")
		elif speed < 0.1:
			_play("idle")
		else:
			var running := speed > 2.25
			_play("run" if running else "walk")
			var base_clip_speed: float = stats.speed_mps if running else 1.65
			animation.speed_scale = clampf(speed / base_clip_speed, 0.7, 2.2)


func _footstep() -> String:
	for prefix in ["tapete", "passadeira", "sofa", "poltrona", "cama", "arranhador"]:
		if _surface.begins_with(prefix):
			return "passo_tapete_sofa"
	for prefix in ["mesa", "rack", "comoda", "cadeira", "armario", "guarda_roupa", "escrivaninha"]:
		if _surface.begins_with(prefix):
			return "passo_madeira"
	if _surface == "pisos" and position.y > 2.85 and not (position.z > 2.4 and position.x > 4.6 and position.x < 7.3):
		return "passo_madeira"
	return "passo_ceramica"


func _play(clip: String) -> void:
	if animation.current_animation != clip:
		animation.play(clip, 0.085)

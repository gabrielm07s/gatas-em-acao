extends Node3D

var target: CharacterBody3D
var yaw := PI / 2.0
var pitch := -0.31
var arm := SpringArm3D.new()
var camera := Camera3D.new()
var _finger := -1
var _velocity := Vector3.ZERO
var _frequency := 20.0
var touch_controls: Control
var _ignore: Array[RID] = []
var _distance := 1.78
var shake_left := 0.0


func _ready() -> void:
	arm.spring_length = 1.78
	arm.margin = 0.05
	arm.collision_mask = 1
	var sphere := SphereShape3D.new()
	sphere.radius = 0.095
	arm.shape = sphere
	add_child(arm)
	camera.near = 0.025
	camera.fov = 68
	# Only the probe is allowed to snap. The actual camera follows its measured length.
	add_child(camera)
	camera.position.z = _distance
	camera.make_current()


func ignore_prop(body: RigidBody3D) -> void:
	var rid := body.get_rid()
	arm.add_excluded_object(rid)
	_ignore.append(rid)
	body.tree_exiting.connect(func():
		_ignore.erase(rid)
		arm.remove_excluded_object(rid))


func follow(cat: CharacterBody3D, seconds: float) -> void:
	if target == null:
		global_position = cat.global_position + Vector3.UP * 0.41
		rotation = Vector3(pitch, yaw, 0)
	target = cat
	_frequency = 5.8 / seconds


func _physics_process(dt: float) -> void:
	var top := target.global_position + Vector3.UP * 0.18
	var overhead := PhysicsRayQueryParameters3D.create(top, top + Vector3.UP * 0.72, 1, _ignore)
	var low := not get_world_3d().direct_space_state.intersect_ray(overhead).is_empty()
	var goal := target.global_position + Vector3.UP * (0.23 if low else 0.41)
	# Shorten the arm in narrow approaches before a trailing cat fills the frame.
	var incline := absf(target.get_floor_normal().y) if target.is_on_floor() else 1.0
	var length := 1.28 if incline < 0.95 else 1.78
	arm.spring_length = lerpf(arm.spring_length, length, 1 - exp(-8.0 * dt))
	# Critically damped spring, integrated analytically even on a long frame.
	var offset := global_position - goal
	var decay := exp(-_frequency * dt)
	var linear := _velocity + _frequency * offset
	var next := goal + (offset + linear * dt) * decay
	_velocity = (_velocity - _frequency * linear * dt) * decay
	# Keep the pivot on the cat's side of a wall during a swap.
	var ray := PhysicsRayQueryParameters3D.create(target.global_position + Vector3.UP * 0.16, next, 1, _ignore)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	if hit:
		next = hit.position + hit.normal * 0.1
		_velocity = Vector3.ZERO
	global_position = next
	var length_hit := clampf(arm.get_hit_length(), 0.1, arm.spring_length)
	var desired_pitch := pitch
	if low:
		desired_pitch = maxf(-0.075, pitch)
	elif length_hit < 0.85:
		desired_pitch = lerpf(pitch, -0.95, 1.0 - length_hit / 0.85)
	rotation = Vector3(lerpf(rotation.x, desired_pitch, 1 - exp(-10.0 * dt)), yaw, 0)
	var speed := 9.0 if length_hit < _distance else 4.2
	_distance = move_toward(_distance, length_hit, speed * dt)
	camera.position.z = _distance
	shake_left = maxf(0, shake_left - dt)
	camera.v_offset = shake_left * 0.14 * sin(shake_left * 105.0)


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if not event.pressed and event.index == _finger:
			_finger = -1
		elif event.pressed and _finger == -1 and event.position.x > get_viewport().get_visible_rect().size.x / 2:
			for area in touch_controls.areas():
				if area.has_point(event.position):
					return
			_finger = event.index
	elif event is InputEventScreenDrag and event.index == _finger:
		_orbit(event.relative * 0.005)
	elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_orbit(event.screen_relative * 0.003)
	elif event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed and not touch_controls.visible:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _orbit(amount: Vector2) -> void:
	yaw = wrapf(yaw - amount.x, -PI, PI)
	pitch = clampf(pitch - amount.y, -1.05, 0.36)
